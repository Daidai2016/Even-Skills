"""Contract checks and registration proposals with no registry writes."""
import copy
import json
import tempfile
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit
import acceptance as acc
import build
import readiness
import registration as reg
import verify_delivery as vd


def contract(name):
    return json.loads((kit.HERE / "contracts" / (name + ".json")).read_bytes())


class Contracts(unittest.TestCase):
    def test_v2(self):
        data = contract("distribution-v2")
        self.assertEqual(kit.VERSION, data["toolVersion"])
        catalog = json.loads((kit.HERE / "packages.json").read_bytes())
        self.assertEqual(catalog["schemaVersion"], data["schemaVersion"])
        self.assertEqual(data["packageFormats"], [1, 2, 3])
        self.assertEqual(data["newRules"][kit.REPOSITORY], kit.profiles.DEFAULT)
        cli = build.parser()
        self.assertEqual(set(data["commands"]), set(cli._subparsers._group_actions[0].choices))
        commit, entries = kit.load()
        for item in entries.values():
            fields = "bundleRequired" if "members" in item else "componentRequired"
            self.assertTrue(set(data[fields]) <= item.keys())
            self.assertIs(item["publish"], False)
            self.assertIn(item["packageFormat"], data["packageFormats"])
            self.assertIn(item.get("buildRules", kit.FORMAT2_DEFAULT), data["builders"])

    def test_record_and_archive_contracts(self):
        validation = contract("validation-v1")
        self.assertEqual(list(acc.STAGES), validation["stages"])
        self.assertEqual(list(acc.RESULTS), validation["results"])
        self.assertEqual(set(readiness.PROOF), set(readiness.POLICY["summary"]))
        limits = contract("delivery-v1")["zip"]
        self.assertEqual(limits["maxEntries"], vd.MAX_ENTRIES)
        self.assertEqual(limits["maxBytes"], vd.MAX_BYTES)
        self.assertEqual(limits["maxPayload"], kit.LIMIT)
        self.assertEqual(limits["maxPayload"], vd.MAX_PAYLOAD)
        self.assertEqual(set(limits["manifests"]), vd.MANIFESTS)
        for name in vd.MANIFESTS:
            self.assertEqual(kit.profiles.is_manifest(name, False), kit.SKILLS)

    def test_new_rules_do_not_reclassify_legacy_ids(self):
        _, entries = kit.load()
        item = copy.deepcopy(next(i for i in entries.values() if i["profile"] == kit.profiles.DEFAULT))
        item.update(buildRules="1.4.0", packageFormat=2, riskLevel="medium", sourceVersion=item["version"],
                    sideEffects=["write"], conflicts=["name"], sharedDependencies=[])
        item["verification"].update(structure="pending", simulation="pending")
        with self.assertRaises(ValueError):
            kit.validate_declaration(item, False)
        item = json.loads(json.dumps(item).replace(item["id"], "new-item")
                          .replace(item["id"].replace("-", "_"), "new_item"))
        kit.validate_declaration(item, False)
        kit.validate_item(item)
        item["profile"] = "unknown"
        with self.assertRaises(ValueError):
            kit.validate_declaration(item, False)


class Proposals(unittest.TestCase):
    def setUp(self):
        base = kit.local(kit.ROOT / "work")
        base.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        redirect = patch.object(kit, "OUT", Path(temp.name).resolve())
        redirect.start()
        self.addCleanup(redirect.stop)
        self.commit, self.entries = kit.load()
        self.kind = kit.profiles.DEFAULT

    def test_types_do_not_register_or_overwrite(self):
        for kind in reg.TYPES:
            root = reg.init(self.entries, kind, "sample-" + kind)
            self.assertTrue((root / "VALIDATION.md").exists())
            draft = json.loads((root / "component.json").read_bytes())
            self.assertFalse(draft["publish"] or draft["registered"])
            self.assertEqual(readiness.collect(self.commit, self.entries, draft["id"])[0]["readiness"], "draft")
            with self.assertRaises(ValueError):
                reg.init(self.entries, kind, draft["id"])
        self.assertEqual(kit.load()[1], self.entries)

    def test_no_traversal_or_reserved_id(self):
        for bad in ("../test", "nul", "a/b", "Test", "a" * 65, next(iter(self.entries))):
            with self.assertRaises(ValueError):
                reg.init(self.entries, self.kind, bad)
        root = reg.init(self.entries, self.kind, "test-item")
        path = root / "component.json"
        draft = json.loads(path.read_bytes())
        draft.update(sources=["work/private.md"], entry="work/private.md")
        path.write_bytes(kit.encode(draft))
        with patch.object(kit, "git") as git, self.assertRaises(ValueError):
            reg.inspect(self.entries, draft["id"])
        git.assert_not_called()

    def test_wrong_entry_is_rejected_before_git(self):
        for kind in reg.TYPES:
            key = "entry-" + kind
            path = reg.init(self.entries, kind, key) / "component.json"
            draft = json.loads(path.read_bytes())
            if kind == "general-script":
                draft["sources"].append(f"scripts/common/{key}/README.md")
            elif kind == "plugin":
                draft["sources"].append(f"plugins/{key}/NOTES.md")
            draft["entry"] = draft["sources"][-1]
            path.write_bytes(kit.encode(draft))
            with patch.object(kit, "git") as git, self.assertRaises(ValueError):
                reg.inspect(self.entries, key)
            git.assert_not_called()
        if not kit.SKILLS:
            with self.assertRaises(ValueError):
                reg.init(self.entries, "general-script", "distribution")

    def test_inspect_committed_bytes_only(self):
        if not (kit.ROOT / ".git").exists():
            self.skipTest("Git required for registration")
        key = next(k for k, i in self.entries.items() if i["profile"] == self.kind)
        root = reg.init({}, self.kind, key)
        draft = json.loads((root / "component.json").read_bytes())
        draft["sources"] = list(self.entries[key]["inputs"])
        draft["entry"] = self.entries[key]["entry"]
        draft["version"] = self.entries[key]["version"]
        draft["sources"].append(str(Path(draft["entry"]).parent.as_posix()) + "/missing.md")
        if not kit.SKILLS:
            draft["sources"][-1] = draft["entry"].split("_v")[0] + "_v9999.jsx"
        (root / "component.json").write_bytes(kit.encode(draft))
        folder = reg.inspect({}, key)
        data = json.loads((folder / "registration-preview.json").read_bytes())
        self.assertIn("missing", data["files"][-1]["issues"])
        self.assertTrue(data["files"][0]["sha256"])
        self.assertFalse(data["registered"] or data["publish"])
        self.assertIn("external-or-parent-link", reg.scan("[doc](../file.md)", "x.md", []))
        self.assertIn("write-risk", reg.scan("doc.saveAs()", "x.jsx", []))
