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
