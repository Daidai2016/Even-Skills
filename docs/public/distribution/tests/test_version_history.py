from unittest.mock import patch

from c6_support import LocalCase, kit
import build
import standards
import versions


class History(LocalCase):
    def test_all_rebuild_without_writing(self):
        for key in self.entries:
            row = versions.check(self.entries, key)
            self.assertFalse(row["publish"])
            if self.entries[key].get("hold"):
                self.assertIsNone(row["candidate"])
        self.assertFalse((kit.OUT / "rebuilds").exists())

    def test_invalid_version_and_unknown_recipe(self):
        for ref in ("../bad", "v0.1.0-r0", "v9999999-r1"):
            with self.assertRaises(ValueError):
                versions.rebuild(self.key, ref)
        with self.assertRaises(ValueError):
            build.main(["rebuild", self.held, "v33-r1"])

    def test_saved_copy_never_overwrites(self):
        ref = versions.inventory(self.key)["candidate"]
        versions.rebuild(self.key, ref, True)
        root = kit.OUT / "rebuilds" / self.key / ref
        archive, = root.glob("*.zip")
        archive.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            versions.rebuild(self.key, ref, True)
        self.assertEqual(archive.read_bytes(), b"keep")

    def test_reject_corrupted_recipe_and_member_pin(self):
        row = versions.inventory(self.key)
        ref = row["candidate"]
        item = versions.recipe(self.key, ref)[0]
        item["revision"] += 1
        with patch.object(versions, "read_json", return_value=item), self.assertRaises(ValueError):
            versions.rebuild(self.key, ref)
        rows = standards.registry("registry/versions")
        bundle = rows[self.bundle]
        bundle["history"][bundle["candidate"]]["members"][self.key] = "v99-r1"
        with patch.object(standards, "registry", return_value=rows), self.assertRaises(ValueError):
            versions.rebuild(self.bundle, bundle["candidate"])

    def test_reject_forged_artifacts_and_pointers(self):
        rows = standards.registry("registry/versions")
        row = rows[self.key]
        pin = row["history"][row["candidate"]]
        files = pin["artifacts"]
        files[next(iter(files))] = "0" * 64
        with patch.object(standards, "registry", return_value=rows):
            with self.assertRaises(ValueError):
                versions.rebuild(self.key, row["candidate"])
            row["rollback"] = "v99-r1"
            with self.assertRaises(ValueError):
                versions.inventory(self.key)

    def test_template_changes_use_only_pinned_bytes(self):
        if not (kit.ROOT / ".git").exists():
            self.skipTest("历史模板回取需要本地 Git 对象")
        key = next(k for k, v in self.entries.items() if v.get("templates") and not v.get("hold"))
        ref = versions.inventory(key)["candidate"]
        path = kit.HERE / "templates" / next(iter(self.entries[key]["templates"]))
        reader = type(path).read_bytes

        def changed(file):
            return b"new template" if file == path else reader(file)

        with patch.object(type(path), "read_bytes", changed):
            with self.assertRaises(ValueError):
                kit.archive(self.commit, self.entries, key)
            versions.rebuild(key, ref)
            self.assertIsNone(kit.TEMPLATE_COMMIT.get())
