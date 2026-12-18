"""Produce untracked project instructions without starting any service."""
from pathlib import Path
import shlex
import subprocess


def write(project, path, config):
    folder = project/"jupyter"
    if folder.is_symlink():
        raise ValueError("unsafe guide folder")
    names = ["JUPYTER_START.md","JUPYTER_START.zh-CN.md"]
    files = [folder/name for name in names]
    if (project/".git").exists():
        for file in files+[project/"config/project.yaml"]:
            subprocess.run(["git","check-ignore","-q","--",file],cwd=project,check=True)
    if any(file.exists() for file in files):
        raise FileExistsError("review existing guides; no replacement")
    opts = config["jupyter"]
    values = dict(IDLE=opts.get("idle_timeout","see validate"),ID=config["project"]["id"],MODE=opts["strategy"],
                  MACHINE=config["remote"]["machine_profile"],CWD=config["remote"]["project_root"],
                  SPEC=opts["kernel"]["kernelspec_name"],SECONDS=opts["seconds"],WAIT=opts["cell_timeout"],
                  PROJECT=shlex.quote(str(project)),NOTEBOOK=shlex.quote(str(path.relative_to(project))))
    folder.mkdir(exist_ok=True)
    for file in files:
        text = (Path(__file__).resolve().parents[1]/"assets/managed"/file.name).read_text()
        for key, value in values.items():
            text = text.replace("@"+key+"@",str(value))
        with file.open("x") as stream:
            stream.write(text)
    return {"guides": names}
