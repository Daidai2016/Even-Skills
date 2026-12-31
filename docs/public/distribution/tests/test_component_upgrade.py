import copy
import json
from unittest.mock import patch

from c6_support import LocalCase, kit
import build
import lifecycle
import versions


class Development(LocalCase):
    def test_local_sandbox_is_empty_and_never_reused(self):
        with patch.object(lifecycle, "SANDBOX", kit.OUT / "component-tests"):
            root = lifecycle.sandbox(self.entries, self.key)
            self.assertFalse(list((root / "candidate").iterdir()))
            self.assertFalse(list((root / "cases").iterdir()))
            self.assertEqual(json.loads((root / "ISOLATION.json").read_bytes())["state"], "experimental")
            with self.assertRaises(ValueError):
                lifecycle.sandbox(self.entries, self.key)
            with patch("builtins.print"):
                build.main(["sandbox", "new-component", "--kind", kit.profiles.DEFAULT])
            self.assertNotIn("new-component", kit.load()[1])
            for name in (self.held, self.bundle, "../bad", "nul", "untagged"):
                with self.assertRaises(ValueError):
                    lifecycle.sandbox(self.entries, name)

    def test_member_upgrade_requires_collection_revision(self):
        old = versions.current(self.entries, self.bundle)["candidate"]
        self.item["revision"] += 1
        for key in (self.key, self.bundle):
            with self.assertRaises(ValueError):
                versions.current(self.entries, key)
        group = versions.frozen(self.bundle, old)[1]
        self.assertNotEqual(group[self.key]["revision"], self.item["revision"])
        self.assertIn(self.bundle, lifecycle.impact(self.entries, self.key)["collections"])
        if kit.SKILLS:
            impact = lifecycle.impact(self.entries, "promote-creative-workflow")
            self.assertIn("codex-design-workflows", impact["sharedSources"])

    def test_draft_is_local_only(self):
        with self.assertRaises(ValueError):
            versions.draft(self.commit, self.entries, self.key)
        self.item["revision"] += 1
        label = versions.label(self.item)
        with patch.object(kit, "ROOT", kit.OUT), patch.object(kit, "git", side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, "Git"):
                versions.draft(self.commit, self.entries, self.key)
        if not (kit.ROOT / ".git").exists():
            return
        root = versions.draft(self.commit, self.entries, self.key)
        self.assertIn(label, json.loads((root / "PIN.json").read_bytes()))
        with self.assertRaises(ValueError):
            versions.draft(self.commit, self.entries, self.key)
        self.assertNotIn(label, versions.inventory(self.key)["history"])

    def test_same_label_changed_recipe_is_rejected(self):
        entries = copy.deepcopy(self.entries)
        entries[self.key]["name"] += " changed"
        with self.assertRaises(ValueError):
            versions.current(entries, self.key)

    def test_two_revisions_of_one_component_remain_independent(self):
        import standards
        self.item["revision"] += 1
        ref = versions.label(self.item)
        data = kit.archive(self.commit, self.entries, self.key)
        rows = standards.registry("registry/versions")
        row = rows[self.key]
        before = row["candidate"]
        pin = dict(row["history"][before], recipeSHA256=kit.sha(kit.encode(self.item)),
                   artifacts={p.name: kit.sha(b) for p, b in kit.artifacts(data).items()})
        row["history"][ref] = pin
        row.update(candidate=ref, stable=before)
        reader = versions.read_json

        def lookup(path, limit):
            return self.item if path.stem == ref and path.parent.name == self.key else reader(path, limit)

        with patch.object(standards, "registry", return_value=rows), patch.object(versions, "read_json", lookup):
            versions.current(self.entries, self.key)
            self.assertEqual(versions.rebuild(self.key, ref)[1], data[1])
            self.assertNotEqual(versions.rebuild(self.key, before)[1], data[1])
