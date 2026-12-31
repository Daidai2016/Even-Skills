"""C6 local-only fixtures. No real approvals or host integrations."""
import json
import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import delivery
import readiness


class LocalCase(unittest.TestCase):
    def setUp(self):
        root = kit.local(kit.ROOT / "work")
        root.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=kit.extended(root))
        self.addCleanup(temp.cleanup)
        redirect = patch.object(kit, "OUT", root / Path(temp.name).name)
        redirect.start()
        self.addCleanup(redirect.stop)
        self.commit, self.entries = kit.load()
        self.bundle = next(k for k, item in self.entries.items() if "members" in item)
        self.key = self.entries[self.bundle]["members"][0]
        self.item = self.entries[self.key]
        self.held = next(k for k, item in self.entries.items() if item.get("hold"))
        self.save(self.key)

    def save(self, key):
        return kit.save(kit.archive(self.commit, self.entries, key))

    def row(self, key=None):
        return readiness.collect(self.commit, self.entries, key or self.key)[0]

    def prepare(self):
        return delivery.prepare(self.commit, self.entries, self.key)

    def change(self, path, **updates):
        obj = json.loads(path.read_bytes())
        obj.update(updates)
        path.write_bytes(kit.encode(obj))
