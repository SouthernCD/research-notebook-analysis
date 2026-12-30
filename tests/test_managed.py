"""Readiness and output preservation checks for isolated validation notebooks."""
from pathlib import Path
import tempfile
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import guides


class ProjectGuideTest(unittest.TestCase):
    def test_private_instructions(self):
        config = dict(project=dict(id="example"),
                      remote=dict(machine_profile="demo",project_root="/example/project"),
                      jupyter=dict(strategy="direct",seconds=300,cell_timeout=60,
                                   kernel=dict(kernelspec_name="analysis")))
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            path = folder/"a notebook.ipynb"
            files = guides.write(folder,path,config)["guides"]
            self.assertEqual(len(files),2)
            for name in files:
                body=(folder/"jupyter"/name).read_text()
                self.assertNotIn("@MODE@",body)
                self.assertIn("nb='a notebook.ipynb'",body)
            with self.assertRaises(FileExistsError):
                guides.write(folder,path,config)

    def test_failure_guard(self):
        source=(ROOT/"scripts/notebookctl").read_text()
        self.assertIn("exec timeout --signal=TERM --kill-after=15s 3585s",source)
        self.assertNotIn("while true",source)

    def test_lock(self):
        requirements=(ROOT/"scripts/client.lock").read_text().replace("\\\n","").splitlines()
        for package in requirements:
            self.assertIn("==",package)
            self.assertIn("--hash=sha256:",package)
        self.assertTrue(any(s.startswith("mcp==") for s in requirements))


class LegacyTest(unittest.TestCase):
    def test_legacy_direct(self):
        from project_settings import normalize
        env = dict(name="sample",activation_script="/example/activate.sh")
        cfg=dict(project=dict(name="legacy"),
                 resources=dict(interactive=dict(execution_mode="direct")),
                 jupyter=dict(server=dict(node_role="direct-interactive-compute",environment=env),
                              kernel=dict(environment=env,kernelspec="python3"),
                              same_environment=True,ports=dict(local=8910,remote=8911)))
        result=normalize(cfg)
        self.assertNotIn("id",cfg["project"])
        self.assertEqual(result["project"]["id"],"legacy")
        self.assertEqual(result["jupyter"]["environment"],"sample")
        self.assertEqual(result["jupyter"]["remote_port"],8911)
        cfg["resources"]["interactive"]["execution_mode"]="scheduler"
        with self.assertRaises(ValueError):
            normalize(cfg)

    def test_preserve_fixed_port_and_workspace(self):
        from project_settings import normalize
        cfg=dict(workspace=dict(mode="shared_local"), jupyter=dict(strategy="sge",span=1))
        result=normalize(cfg)
        self.assertEqual(result["workspace"],cfg["workspace"])
        self.assertEqual(result["jupyter"]["span"],1)


class ProjectLimits(unittest.TestCase):
    def test_preserve_explicit_project_limits(self):
        from project_settings import normalize
        settings = dict(strategy="direct",seconds=1200,cell_timeout=90,output_bytes=2048,idle_timeout=600)
        opts = normalize(dict(jupyter=settings))["jupyter"]
        for key,value in settings.items():
            self.assertEqual(opts[key],value)

    def test_inherit_machine_limits(self):
        from project_settings import normalize
        opts = normalize(dict(jupyter=dict(strategy="sge")))["jupyter"]
        self.assertNotIn("seconds",opts)
        self.assertNotIn("cell_timeout",opts)


class ReconnectTests(unittest.TestCase):
    def setUp(self):
        self.args = dict(cell_id="example", sha256="hash", kernel_id="kernel", timeout=30)
        self.check = dict(run="r", sha256="hash", kernel_id="kernel", mcp_ok=True,
                          service_ok=True, timeout=30, cell_limit=90, per_call_timeout=True)
        self.expired = dict(failure="mcp_budget", dispatched=False)
        self.calls = []

    def run_calls(self, *responses):
        from contextlib import nullcontext
        from mcp_client import invoke
        replies = iter(responses)
        def call(name, args):
            self.calls.append((name, args))
            return next(replies)
        return invoke(lambda: nullcontext(call), "execute", self.args)

    def test_check_rotation(self):
        result = self.run_calls(dict(self.check, mcp_ok=False), self.check, dict(status="ok"))
        self.assertTrue(result["reconnected"])
        self.assertEqual([c[0] for c in self.calls], ["check","check","execute"])
        self.assertEqual(self.calls[-1][1]["run_id"], "r")

    def test_never_retry_uncertain(self):
        for reason in (dict(failure="mcp_budget"), dict(failure="lost"), dict(conflict="staged")):
            self.assertFalse(self.run_calls(self.check, reason)["reconnected"])

    def test_recheck(self):
        for key in ("run", "sha256", "kernel_id"):
            result = self.run_calls(self.check, self.expired, dict(self.check, **{key:"changed"}))
            self.assertFalse(result["dispatched"])
        self.assertEqual(self.run_calls(self.expired, self.expired)["failure"], "mcp_budget")
        self.assertEqual(self.run_calls(dict(self.check, service_ok=False))["failure"], "service_budget")

    def test_reuse_and_dead_transport(self):
        from contextlib import contextmanager
        from unittest.mock import Mock, patch
        from mcp_client import Client
        first = Mock(side_effect=[self.check, EOFError()])
        second = Mock(side_effect=[self.check, EOFError()])
        opened = []
        @contextmanager
        def connect(*args):
            self.assertFalse(opened)
            opened.append(first if not first.called else second)
            try:
                yield opened[0]
            finally:
                opened.clear()
        with patch("mcp_client.connection", connect), Client("root","file") as client:
            self.assertTrue(client.invoke("check", {})["service_ok"])
            self.assertEqual(client.invoke("execute", self.args)["failure"], "execution_unknown")
        self.assertFalse(opened)
        self.assertEqual(first.call_count, 2)
        self.assertEqual(second.call_count, 2)


class PreflightTests(unittest.TestCase):
    def test_deadlines(self):
        from project_settings import time_budget
        ready = dict(remaining=70, per_call_timeout=True)
        result = time_budget(ready, 1200, 60, 210)
        self.assertFalse(result["service_ok"])
        self.assertFalse(result["mcp_ok"])
        self.assertEqual(result["max_service_timeout"], 59)
        ready["remaining"] += 1
        result = time_budget(ready, 1200, 60, 211)
        self.assertTrue(result["service_ok"] and result["mcp_ok"])

    def test_older_server(self):
        from project_settings import time_budget
        self.assertFalse(time_budget(dict(remaining=300), 90, 30, None)["service_ok"])
        self.assertTrue(time_budget(dict(remaining=300), 90, 90, None)["service_ok"])
        self.assertEqual(time_budget(dict(remaining=60), 90, 30, None)["max_service_timeout"], 0)


class PipeCleanupTests(unittest.TestCase):
    def test_dead_stdio_closes_before_reconnect(self):
        from unittest.mock import patch
        from mcp_client import Client
        with tempfile.TemporaryDirectory() as directory:
            launcher = Path(directory)/"notebookctl"
            launcher.write_text("""#!/usr/bin/env python3
import json, sys
for raw in sys.stdin:
    msg = json.loads(raw)
    if 'id' not in msg:
        continue
    result = {}
    if msg['method']=='tools/call':
        result = {'structuredContent':{'run':'same','mcp_ok':True}}
    print(json.dumps({'id':msg['id'],'result':result}), flush=True)
    if result:
        break
""")
            launcher.chmod(0o700)
            import subprocess
            processes = []
            popen = subprocess.Popen
            def track(*args, **kwargs):
                processes.append(popen(*args, **kwargs))
                return processes[-1]
            with patch("mcp_client.__file__", str(launcher)), patch("mcp_client.subprocess.Popen", track):
                with Client(directory, "a.ipynb") as client:
                    self.assertFalse(client.invoke("check", {})["reconnected"])
                    processes[0].wait(timeout=5)
                    self.assertTrue(client.invoke("check", {})["reconnected"])
                    self.assertEqual(len(processes), 2)
