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
        opts.setdefault("seconds", 1200)
        opts.setdefault("cell_timeout", 90)
    ports = opts.get("ports", {})
    opts.setdefault("local_port", ports.get("local", 18890))
    opts.setdefault("remote_port", ports.get("remote", 18880))
    opts.setdefault("span", 100)
    return cfg
