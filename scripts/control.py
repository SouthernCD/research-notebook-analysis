import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

import psutil
import httpx
import nbformat
import yaml

HERE = Path(__file__).resolve().parent
HOME = Path.home()
DRIVE = HOME/"GoogleDrive"
STATE = HOME/".local/state/research-jupyter"
sys.path.insert(0, str(Path(os.getenv("HPC_SKILL", HOME/".agents/skills/remote-hpc-operator"))/"scripts"))
from notebook_host import Host, require, cell_budget


def digest(data):
    return hashlib.sha256(data).hexdigest()


def guard(path):
    require(DRIVE.is_mount() and path.is_relative_to(DRIVE), "Drive unavailable")


def document(content, options):
    with tempfile.TemporaryDirectory(dir=STATE) as private:
        folder = Path(private)
        (folder/"work.ipynb").write_bytes(content)
        credential = secrets.token_hex(32)
        env = dict(os.environ, JUPYTER_RUNTIME_DIR=private+"/runtime",
                   JUPYTER_CONFIG_DIR=private+"/config", JUPYTER_DATA_DIR=private+"/data")
        env["JUPYTER_TOKEN"] = credential
        preferred = options["local_port"]
        require(1024 <= preferred <= 65535, "invalid port")
        for port in range(preferred, min(65536,preferred+options["span"])):
            with (STATE/("port-"+str(port))).open("a") as lease:
                try:
                    fcntl.flock(lease,fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                with socket.socket() as probe:
                    try:
                        probe.bind(("127.0.0.1", port))
                    except OSError:
                        continue
                p = subprocess.Popen([sys.executable,"-Es",str(HERE/"document.py"),str(port)],
                                     cwd=private, env=env, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    with httpx.Client(base_url=f"http://127.0.0.1:{port}",trust_env=False) as client:
                        for _ in range(100):
                            if p.poll() is not None:
                                break
                            time.sleep(.15)
                            if not (folder/f"runtime/jpserver-{p.pid}.json").exists():
                                continue
                            try:
                                require(any(c.status=="LISTEN" and c.laddr==("127.0.0.1",port) for c in psutil.Process(p.pid).net_connections("inet")), "listener mismatch")
                                require(client.get("/api/kernels").status_code in (401,403), "anonymous access")
                                client.headers["Authorization"]="token "+credential
                                require(client.get("/api/kernels").json()==[], "unexpected kernel")
                                result = client.get("/api/contents/work.ipynb").raise_for_status().json()
                                original = nbformat.reads(content.decode(),as_version=4)
                                for actual, saved in zip(result["content"]["cells"], original.cells, strict=True):
                                    require(all(actual.get(k)==saved.get(k) for k in ("cell_type","id","source")), "document mismatch")
                                return result["content"], port
                            except httpx.ConnectError:
                                continue
                finally:
                    if p.poll() is None:
                        p.terminate()
                        try:
                            p.wait(4)
                        except subprocess.TimeoutExpired:
                            p.kill()
                            p.wait()
    raise RuntimeError("document endpoint unavailable")


def mcp_remaining():
    start = os.environ.get("NOTEBOOK_MCP_START")
    return int(3585 - (time.monotonic() - float(start))) if start else None


def dispatch(action, project, notebook, *args, timeout=None, run_id=None):
    project = Path(project).resolve(strict=True)
    guard(project)
    path = (project/notebook).resolve(strict=True)
    require(path.is_relative_to(project) and path.suffix==".ipynb", "notebook outside project")
    config_file = (project/"config/project.yaml").resolve(strict=True)
    require(config_file.is_relative_to(project), "unsafe configuration path")
    settings = config_file.read_bytes()
    from project_settings import normalize
    cfg = normalize(yaml.safe_load(settings))
    require(cfg["workspace"]["mode"]=="independent_agent", "independent mode only")
    host = Host(cfg, checkout=project)
    limits = host.settings
    cfg["jupyter"].update(seconds=limits["seconds"],cell_timeout=limits["wait"],
                          idle_timeout=limits["idle_timeout"])
    if action == "validate":
        window = limits["seconds"] - limits["wait"] - 10
        return dict(project=cfg["project"]["id"], strategy=host.mode, **host.settings,
                    start_window=window, warnings=["short service start window"]
                    if window < limits["seconds"]/4 else [])
    if action == "guides":
        cfg["jupyter"].setdefault("kernel", {})["kernelspec_name"] = host.settings["spec"]
        from guides import write
        guard(project)
        return write(project,path,cfg)
    if action not in ("status","disconnect","stop-remote"):
        require(cfg["jupyter"].get("mcp",{}).get("enabled",True) is True,"MCP disabled")
    if action == "status":
        return host.status()
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    require(STATE.stat().st_mode & 0o077 == 0, "insecure state")
    scope = str(path) if action in ("execute","check","connect") else host.base
    with (STATE/digest(scope.encode())).open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX if action=="start-remote" else fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "start-remote":
            return host.start(*args)
        if action == "stop-remote":
            host.stop(*args)
            return {"state":"stop requested"}
        if action == "disconnect":
            return {"lease":"released at end of each call"}
        require(action in ("execute","check","connect"), "unknown action")
        try:
            budget = cell_budget(limits["wait"], timeout)
        except ValueError:
            return dict(failure="invalid_timeout", dispatched=False, minimum=10, maximum=limits["wait"])
        require(path.stat().st_size<=limits["notebook_bytes"], "compact the notebook before opening")
        content = path.read_bytes()
        sha = digest(content)
        require(len(content)<=limits["notebook_bytes"], "compact the notebook before opening")
        raw = json.loads(content)
        ids = [c["id"] for c in raw["cells"]]
        require(len(ids)==len(set(ids)), "duplicate cell IDs")
        doc, port = document(content,cfg["jupyter"])
        request = dict(notebook=str(path.relative_to(project)),action="check")
        if action != "execute":
            info = host.request(request)
            left = mcp_remaining()
            from project_settings import time_budget
            info.update(sha256=sha, document_port=port,
                        **time_budget(info, limits["wait"], budget, left))
            return info
        cell_id, expected, kid = args
        require(sha==expected, "stale input")
        cell, = [c for c in doc["cells"] if c.get("id")==cell_id and c["cell_type"]=="code"]
        request.update(action="execute",cell=cell_id,source=sha,kernel_id=kid,code=cell["source"])
        guard(project)
        require(content==path.read_bytes() and settings==config_file.read_bytes(),"input changed")
        request["output_budget"] = max(1024, limits["notebook_bytes"] - len(content) - 4096)
        if mcp_remaining() <= budget + 150:
            return dict(failure="mcp_budget", dispatched=False, timeout=budget)
        request["timeout"] = budget
        if run_id is not None:
            request["run"] = run_id
        result = host.request(request)
        if "failure" in result:
            return result
        cell["outputs"] = result.pop("outputs")
        cell["execution_count"] = result["count"]
        staged = STATE/(secrets.token_hex(16)+".ipynb")
        staged.write_text(json.dumps(doc,ensure_ascii=False))
        nbformat.validate(nbformat.from_dict(doc))
        guard(project)
        if path.read_bytes()!=content or settings!=config_file.read_bytes():
            return dict(result, conflict=str(staged))
        idx = next(i for i,c in enumerate(doc["cells"]) if c is cell)
        raw["cells"][idx].update(outputs=cell["outputs"],execution_count=cell["execution_count"])
        data = (json.dumps(raw,ensure_ascii=False,indent=1)+"\n").encode()
        if len(data)>limits["notebook_bytes"]:
            return dict(result, conflict=str(staged), reason="notebook size limit; original preserved")
        tmp = path.with_name("."+secrets.token_hex(16)+".tmp")
        with tmp.open("xb") as stream:
            stream.write(data)
        guard(project)
        if path.read_bytes()!=content:
            tmp.unlink()
            return dict(result, conflict=str(staged))
        tmp.replace(path)
        guard(project)
        require(path.read_bytes()==data, "readback failed, staged at "+str(staged))
        staged.unlink()
        return dict(result, sha256=digest(data), document_port=port)


if __name__ == "__main__":
    require(sys.argv[1]!="execute","use MCP for execution")
    print(json.dumps(dispatch(*sys.argv[1:])))
