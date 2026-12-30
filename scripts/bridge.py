"""On-demand MCP. No connections or kernels at discovery time."""
import sys
import os
import time

started = time.monotonic()
from mcp.server.mcpserver import MCPServer

app = MCPServer("project-notebook")

def invoke(action, *args, **options):
    if len(sys.argv) != 3:
        return {"failure": "Need an absolute project path and a relative notebook path."}
    if time.monotonic()-started >= 3500:
        return {"failure": "mcp_budget", "dispatched": False}
    os.environ["NOTEBOOK_MCP_START"] = str(started)
    import control
    try:
        return control.dispatch(action, *sys.argv[1:], *args, **options)
    except BlockingIOError:
        return {"failure": "Another client holds the lock. Check status."}
    except (OSError, ValueError, RuntimeError, KeyError, TimeoutError):
        return {"failure": "Check status, inputs, configuration and private run records. Never retry ambiguous execution."}


@app.tool()
def check(timeout: int | None = None) -> dict:
    """Verify authenticated endpoints and report notebook hash and current kernel."""
    return invoke("check", timeout=timeout)

@app.tool()
def execute(cell_id: str, sha256: str, kernel_id: str, timeout: int | None = None, run_id: str | None = None) -> dict:
    """Run one explicitly approved cell using the checked hash and kernel (new if absent)."""
    return invoke("execute", cell_id, sha256, kernel_id, timeout=timeout, run_id=run_id)

if __name__ == "__main__":
    app.run(transport="stdio")
