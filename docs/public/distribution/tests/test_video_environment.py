from argparse import Namespace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters/video_depth_pose"))
import check_environment as checks


class Environment(unittest.TestCase):
    def test_local_paths_and_optional_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = Namespace(depth_model=root, pose_model=root / "local.pt", keep_audio=False, device="cpu")
            req = root / "requirements.txt"
            req.write_bytes(b"sample>=1.1")
            with patch.object(checks.metadata, "version", return_value="1.10"), patch.object(
                    checks.shutil, "which", return_value=None):
                self.assertFalse(checks.inspect_environment(args, req)["ready"])
                for name in ("config.json", "preprocessor_config.json", "model.safetensors", "local.pt"):
                    (root / name).write_bytes(b"{}")
                self.assertTrue(checks.inspect_environment(args, req)["ready"])
                args.keep_audio = True
                self.assertFalse(checks.inspect_environment(args, req)["ready"])
                args.keep_audio = False
                with patch.object(checks.metadata, "version", return_value="1.0"):
                    self.assertFalse(checks.inspect_environment(args, req)["ready"])
                (root / "config.json").write_bytes(b"broken")
                self.assertFalse(checks.inspect_environment(args, req)["ready"])
