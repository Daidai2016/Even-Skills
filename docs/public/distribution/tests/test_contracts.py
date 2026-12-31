"""Shared signatures let each repository check drift with no sibling checkout."""
import json
from unittest.mock import patch

from c6_support import LocalCase, kit
import build
import standards


class Contracts(LocalCase):
    def test_shared_files_are_frozen(self):
        digests = json.loads((kit.HERE / "tests" / "common-c6.json").read_bytes())
        for name, digest in digests.items():
            with self.subTest(name=name):
                raw = kit.local(kit.HERE / name).read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(kit.sha(raw), digest)

    def test_all_commands_and_no_publisher(self):
        names = build.parser().distribution_commands
        self.assertEqual(standards.check(self.entries, names)["components"], len(self.entries))
        self.assertFalse({"publish", "upload", "install", "push"} & set(names))
        with self.assertRaises(ValueError):
            standards.check(self.entries, names[:-1])

    def test_read_only_and_strict_exit(self):
        with patch("builtins.print"):
            for args in (["standards"], ["lifecycle"], ["rights"], ["versions"], ["test-plan", self.key], ["risk"], ["dependencies"],
                         ["snapshot-list"], ["evidence-status"], ["test-status"]):
                build.main(args)
            for args in (["license-check", self.held], ["evidence-check", self.key],
                         ["release-check", self.key], ["snapshot-check", self.key]):
                with self.assertRaises(ValueError):
                    build.main(args)
        for name in ("validations", "snapshots", "test-sessions", "deliveries", "trials", "compliance", "rights-review", "rebuilds"):
            self.assertFalse((kit.OUT / name).exists())
