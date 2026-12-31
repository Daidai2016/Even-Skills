import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
from profiles import video_tool as video


class Portable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pin, entries = kit.load()
        cls.item = entries[video.ID]
        cls.files = kit.archive(pin, entries, video.ID)[2]

    def test_inventory_and_permission(self):
        meta = json.loads(self.files["PACKAGE.json"])
        self.assertEqual(meta["networkPolicy"], "offline")
        self.assertEqual(meta["outputPolicy"], "new-only")
        self.assertFalse(meta["publish"])
        self.assertEqual(meta["builderVersion"], "1.3.0")
        self.assertFalse(any(p.endswith((".bin", ".pt", ".cmd", ".safetensors")) for p in self.files))
        for field, value in [("networkPolicy", "online"), ("outputPolicy", "replace")]:
            with self.assertRaises(ValueError):
                kit.validate_declaration(dict(self.item, **{field: value}), False)

    def test_reject_drift(self):
        with self.assertRaises(ValueError):
            video.adapt(b"changed", kit.require)
        with self.assertRaises(ValueError):
            kit.validate_item(dict(self.item, inputs={**self.item["inputs"], "extra.cmd": "0"*64}))

    def test_both_cli_paths_protect_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in self.files.items():
                target = root / name
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(data)
            scripts = root / video.ID / "scripts"
            for filename in ("convert_video.py", "run_conversion.py"):
                cli = [sys.executable, "-IB", scripts / filename]
                help_text = subprocess.check_output(cli + ["--help"], cwd=root)
                self.assertNotIn(b"allow-model-download", help_text)
                result = subprocess.run(cli + ["missing.mp4", "--depth-model", ".", "--pose-model",
                                               "missing.pt", "--output-dir", "."], cwd=root, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"ValueError", result.stderr)
            self.assertEqual((root / "PACKAGE.json").read_bytes(), self.files["PACKAGE.json"])
