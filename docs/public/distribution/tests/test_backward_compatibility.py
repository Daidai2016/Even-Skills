"""Frozen C4 outputs. Do not regenerate these fixtures during ordinary tests."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit


class Legacy(unittest.TestCase):
    def test_all_c4_outputs(self):
        records = json.loads(Path(__file__).with_name("baseline-c4.json").read_bytes())
        commit, items = kit.load()
        self.assertTrue(records.keys() <= items.keys())
        with patch.object(kit, "VERSION", "9.9.9"):
            for name, expected in records.items():
                with self.subTest(name=name):
                    candidate = kit.archive(commit, items, name)
                    files = candidate[2]
                    meta = json.loads(files["PACKAGE.json"])
                    actual = dict(version=meta["version"], revision=meta["revision"],
                                  source=meta["sourceCommit"], count=len(files),
                                  paths=kit.sha(kit.encode(sorted(files))),
                                  artifacts={p.name: kit.sha(b) for p, b in kit.artifacts(candidate).items()})
                    self.assertEqual(actual, expected)
