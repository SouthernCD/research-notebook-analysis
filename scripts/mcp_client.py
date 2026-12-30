"""Bounded stdio client. Reopen only after an explicit pre-dispatch refusal."""
import json
from pathlib import Path
import subprocess
from contextlib import contextmanager, ExitStack, suppress


@contextmanager
def connection(project, notebook):
    cmd = [Path(__file__).resolve().with_name("notebookctl"), "mcp", project, notebook]
    with subprocess.Popen(cmd, stdin=-1, stdout=-1, text=True) as p, ExitStack() as cleanup:
        # Closing a dead subprocess can flush a failed write a second time.
        # Guard only that final close, never a live execute call.
        def close_input():
            with suppress(BrokenPipeError):
                p.stdin.close()
        cleanup.callback(close_input)

        def rpc(method, params, request_id=None):
            message = dict(jsonrpc="2.0", method=method, params=params)
            if request_id is not None:
                message["id"] = request_id
            print(json.dumps(message), file=p.stdin, flush=True)
            if request_id is not None:
                for line in p.stdout:
                    response = json.loads(line)
                    if response.get("id") == request_id:
                        if "error" in response:
                            raise SystemExit("MCP protocol failure. Inspect run before retry.")
                        return response["result"]
                raise EOFError("MCP ended. Inspect run before retry.")

        rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                               clientInfo=dict(name="notebookctl", version="1")), 1)
        rpc("notifications/initialized", {})
        counter = 1

        def call(name, args):
            nonlocal counter
            counter += 1
            result = rpc("tools/call", dict(name=name, arguments=args), counter)
            if result.get("isError"):
                raise SystemExit(result["content"][0]["text"])
            return result.get("structuredContent") or json.loads(result["content"][0]["text"])
        yield call


def reconnectable(result):
    return result.get("failure") == "mcp_budget" and result.get("dispatched") is False


class Client:
    """Optional owner of one reusable supervised process. No background daemon."""
    def __init__(self, project, notebook):
        self.project, self.notebook = project, notebook
        self.stack = ExitStack()
        self.call = None

    def close(self):
        self.call = None
        self.stack.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def invoke(self, tool, args):
        @contextmanager
        def session():
            if self.call is None:
                self.call = self.stack.enter_context(connection(self.project, self.notebook))
            yield self.call

        return invoke(session, tool, args, self.close)


def invoke(open_session, tool, args, reset=lambda: None):
    """One logical operation, at most two non-overlapping MCP lifetimes."""
    if tool not in ("check", "execute"):
        raise ValueError("unknown tool")
    bound = args.get("run_id")
    options = {k: args[k] for k in ("timeout",) if k in args}
    for attempt in range(2):
        if attempt:
            reset()
        with ExitStack() as active:
            try:
                call = active.enter_context(open_session())
                state = call("check", options)
            except (BrokenPipeError, EOFError):
                # Only initialize/check was attempted. Never retry a transport
                # exception from execute, even when no response arrived.
                if attempt:
                    return dict(failure="check_transport", dispatched=False)
                continue
            if reconnectable(state):
                continue
            if "failure" in state:
                return state
            if bound is not None and state["run"] != bound:
                return dict(failure="run_changed", dispatched=False)
            bound = state["run"]
            if not state["mcp_ok"] and attempt == 0:
                continue
            if tool == "check":
                return dict(state, reconnected=bool(attempt))
            if any(state[k] != args[k] for k in ("sha256", "kernel_id")):
                return dict(failure="input_or_kernel_changed", dispatched=False)
            if not state["service_ok"]:
                fixed = not state.get("per_call_timeout") and state["timeout"] != state["cell_limit"]
                reason = "old_service" if fixed else "service_budget"
                return dict(state, failure=reason, dispatched=False)
            if not state["mcp_ok"]:
                break
            try:
                result = call("execute", dict(args, run_id=bound))
            except (BrokenPipeError, EOFError):
                return dict(failure="execution_unknown", run=bound)
            if not reconnectable(result):
                return dict(result, reconnected=bool(attempt))
    return dict(failure="mcp_budget", dispatched=False, reconnected=True)
