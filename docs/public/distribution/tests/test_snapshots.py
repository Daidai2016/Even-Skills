from unittest.mock import patch

from c6_support import LocalCase, kit
import acceptance
import release_check
import snapshot


class Snapshots(LocalCase):
    def setUp(self):
        super().setUp()
        self.prepare()
        self.data = release_check.evaluate(self.commit, self.entries, self.row(), {})

    def test_append_only_and_stale_after_record(self):
        first = snapshot.save(self.data)
        second = snapshot.save(self.data)
        self.assertNotEqual(first, second)
        self.assertEqual(snapshot.check(self.data)["state"], "current")
        acceptance.record(self.row(), "structure", "passed", "fixture")
        decisions, updated = release_check.collect(self.commit, self.entries, self.key)
        self.assertEqual(decisions[self.key]["state"], "stale")
        self.assertEqual(snapshot.check(updated[self.key], first.name)["state"], "stale")
        self.assertEqual(len(snapshot.inventory(self.key)), 2)

    def test_prior_tool_versions_keep_their_original_snapshot_identity(self):
        for version in ("1.5.0", "1.6.0", "1.6.1", "1.7.0"):
            with self.subTest(version=version):
                with patch.object(kit, "VERSION", version):
                    path = snapshot.save(self.data)
                original = (path / "SNAPSHOT.json").read_bytes()
                self.assertEqual(snapshot.check(self.data, path.name)["state"], "current")
                changed = dict(self.data, change="updated fixture")
                self.assertEqual(snapshot.check(changed, path.name)["state"], "stale")
                self.assertEqual((path / "SNAPSHOT.json").read_bytes(), original)

    def test_unknown_tool_is_not_assumed_compatible(self):
        with patch.object(kit, "VERSION", "99.0.0"):
            path = snapshot.save(self.data)
        with self.assertRaises(ValueError):
            snapshot.check(self.data, path.name)

    def test_refuse_corrupt_or_outside_snapshot(self):
        path = snapshot.save(self.data)
        (path / "BLOCKERS.md").write_bytes(b"changed")
        self.assertEqual(snapshot.inventory(self.key)[0]["integrity"], "invalid")
        self.assertEqual(release_check.collect(self.commit, self.entries, self.key)[0][self.key]["state"], "blocked")
        with self.assertRaises(ValueError):
            snapshot.load(self.key, "../invalid")

    def test_snapshot_contains_only_summaries(self):
        path = snapshot.save(self.data)
        self.assertEqual({p.name for p in path.iterdir()}, snapshot.FILES | {"SNAPSHOT.json"})
        for p in path.iterdir():
            raw = p.read_text("utf-8")
            self.assertNotIn(str(path.parent), raw)
            self.assertNotIn("result.txt", raw)
