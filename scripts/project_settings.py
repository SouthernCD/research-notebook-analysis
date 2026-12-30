"""Read-only compatibility for managed v1 and legacy direct Python notebooks."""
from copy import deepcopy


def normalize(config):
    cfg = deepcopy(config)
    opts = cfg["jupyter"]
    if "strategy" not in opts:
        # This specific layout already declares direct access and a single
        # environment. Do not guess a route for any other legacy format.
        server, kernel = opts["server"], opts["kernel"]
        if not (cfg.get("resources", {}).get("interactive", {}).get("execution_mode") == "direct"
                and server.get("node_role") == "direct-interactive-compute"
                and opts.get("same_environment") is True
                and server.get("environment") == kernel.get("environment")
                and server.get("environment", {}).get("name")
                and kernel.get("kernelspec")):
            raise ValueError("unsupported legacy configuration; keep the existing launcher")
        opts["strategy"] = "direct"
        name = server["environment"]["name"]
        if opts.setdefault("environment", name) != name:
            raise ValueError("conflicting environment names")
        if kernel.setdefault("kernelspec_name", kernel["kernelspec"]) != kernel["kernelspec"]:
            raise ValueError("conflicting kernelspecs")
        cfg["project"].setdefault("id", cfg["project"]["name"])
        cfg.setdefault("workspace", {"mode": "independent_agent"})
    ports = opts.get("ports", {})
    opts.setdefault("local_port", ports.get("local", 18890))
    opts.setdefault("remote_port", ports.get("remote", 18880))
    opts.setdefault("span", 100)
    return cfg


def time_budget(info, limit, timeout, mcp_remaining):
    """Conservative integer budgets. A running v1 broker only accepts its full limit."""
    adjustable = bool(info.get("per_call_timeout"))
    maximum = min(limit, info["remaining"] - 11)
    if maximum < 10 or (not adjustable and maximum < limit):
        maximum = 0
    return dict(timeout=timeout, cell_limit=limit, mcp_remaining=mcp_remaining,
                max_service_timeout=maximum,
                service_ok=timeout <= maximum and (timeout == limit or adjustable),
                mcp_ok=mcp_remaining is None or mcp_remaining > timeout + 150)
