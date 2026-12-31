from argparse import Namespace
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adapters/video_depth_pose"))
import runtime_paths as paths


class Output(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.target = self.root / "new result"
        self.input = self.root / "input.mp4"
        self.input.write_bytes(b"original")
        (self.root / "depth").mkdir()
        (self.root / "pose.pt").write_bytes(b"test")

    def args(self):
        return Namespace(input=self.input, output_dir=self.target, cache_dir=None,
                         depth_model=self.root / "depth", pose_model=self.root / "pose.pt")

    @staticmethod
    def produce(args):
        dest = args.output_dir
        dest.mkdir()
        for name in paths.FILES[:-1]:
            (dest / name).write_bytes(b"mock")
        info = {"success": True, "metrics": {}, "source": {"path": "PRIVATE", "width": 12},
                "settings": {}, "models": {"pose": "PRIVATE"},
                "output_checks": {name: {"readable": True} for name in paths.VIDEOS}}
        (dest / paths.FILES[-1]).write_bytes(json.dumps(info).encode())
        return 0

    def test_new_only_and_redaction(self):
        paths.convert(self.args(), self.produce)
        self.assertEqual(set(p.name for p in self.target.iterdir()), set(paths.FILES))
        self.assertNotIn(b"PRIVATE", (self.target / paths.FILES[-1]).read_bytes())
        with self.assertRaises(ValueError):
            paths.convert(self.args(), self.produce)
        with self.assertRaises(ValueError):
            paths.check_output(self.input)
        self.assertEqual(self.input.read_bytes(), b"original")

    def test_interrupted_or_incomplete(self):
        before = Path.cwd()
        def cancel(args):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            paths.convert(self.args(), cancel)
        for code in (0, 2):
            with self.assertRaises(ValueError):
                paths.convert(self.args(), lambda args: code)
        self.assertFalse(self.target.exists())
        self.assertEqual(before, Path.cwd())

    def test_conflict_during_conversion(self):
        def concurrent(args):
            self.produce(args)
            self.target.mkdir()
            (self.target / "depth.mp4").write_bytes(b"user data")
        with self.assertRaises(ValueError):
            paths.convert(self.args(), concurrent)
        self.assertEqual((self.target / "depth.mp4").read_bytes(), b"user data")
