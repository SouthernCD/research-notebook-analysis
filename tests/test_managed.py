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
