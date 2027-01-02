"""Original and regression candidates. No host or external repository."""
from unittest.mock import patch

from c6_support import LocalCase, kit
import delivery
import host_review
import lifecycle
import provenance
import release_check
import standards
import verify_delivery
import verify_handoff
import versions


class IndependentCandidate(LocalCase):
    key_id = "large-format-preflight"
    ref = "v0.1.0-r1"
    sha256 = "57918890c2f76685dc41dec73c5124449d8f81cfdb9066c0bb00be7a89ea2fdc"
    source = "b4d828810f25b4e6cb3c4ee5c7adc6c6d348ee23"

    def test_regression_candidate_and_original_are_separate(self):
        key = self.key_id
        current = "v0.1.2-r1"
        previous = "v0.1.1-r1"
        row = versions.current(self.entries, key)
        self.assertEqual(row["candidate"], current)
        self.assertIsNone(row["stable"])
        self.assertIsNone(row["rollback"])
        self.assertEqual(set(row["history"]), {self.ref, previous, current})
        prior_name, prior_zip, _ = versions.rebuild(key, previous)
        self.assertEqual(kit.sha(prior_zip), "48911e82fe1e8bbfdd2de98433dd1be9ce98c74bd33c0b95ac91db27582a9890")
        self.assertEqual(verify_delivery.inspect(prior_zip, prior_name)["sourceCommit"],
                         "a6292b9c4db71c1a5d1fb420a8e98349ca55586b")
        self.assertEqual(len({pin["recipeSHA256"] for pin in row["history"].values()}), 3)
        name, payload, files = versions.rebuild(key, current)
        self.assertEqual(kit.sha(payload), "b03c54f5aaa930689646b771da10f9cbef0632759498e9d3f98440e1324c90aa")
        meta = verify_delivery.inspect(payload, name)
        self.assertEqual(meta["sourceCommit"], "8bc0145ed10ed9336dfb59a3f6e3d8547619570a")
        self.assertEqual(meta["entry"], "large-format-preflight/SKILL.md")
        self.assertEqual(meta["licenseStatus"], "pending")
        self.assertFalse(meta["publish"])
        self.assertEqual(meta["recipeSHA256"], row["history"][current]["recipeSHA256"])
        self.assertNotEqual(meta["recipeSHA256"], row["history"][self.ref]["recipeSHA256"])
        guide = files["README.md"].decode()
        self.assertIn("## 复核练习", guide)
        self.assertIn("目标 ICC", guide)
        self.assertIn("已登记 v0.1.2-r1", files["CHANGELOG.md"].decode())
        self.assertNotIn("AI_Skills/", guide)
        self.assertIn("文件实际嵌入状态", files[meta["entry"]].decode())
        self.assertIn("版式比例不能推定位图放大倍数", files[meta["entry"]].decode())
        self.assertIn("ICC 嵌入要求", files["large-format-preflight/references/report-template.md"].decode())
        self.assertEqual(kit.sha(versions.rebuild(key, self.ref)[1]), self.sha256)

    def test_regression_cases_and_rights_are_bound_to_new_input(self):
        key = self.key_id
        cases = host_review.cases(self.entries, standards.plan(self.entries, key))
        self.assertEqual(cases["version"], 3)
        self.assertEqual((len(cases["cases"]), len(host_review.runs(cases))), (16, 34))
        self.assertIn("文件实际嵌入状态", cases["cases"][10]["expected"])
        self.assertIn("目标 ICC", cases["cases"][10]["expected"])
        review = standards.registry("provenance/rights")[key]
        self.assertEqual(review["reviewRef"], "r3")
        self.assertEqual(len(review["uses"]), 6)
        self.assertEqual(review["sourceCommit"], self.entries[key]["sourceCommit"])
        self.assertEqual(set(review["uses"].values()), {"pending"})
        self.assertEqual(review["recipeSHA256"], kit.sha(kit.encode(self.entries[key])))

    def test_first_revision_rebuilds_from_frozen_inputs(self):
        commit, entries = versions.frozen(self.key_id, self.ref)
        self.assertEqual(commit, self.source)
        self.assertEqual(set(entries), {self.key_id})
        name, payload, files = versions.rebuild(self.key_id, self.ref)
        self.assertEqual(kit.sha(payload), self.sha256)
        meta = verify_delivery.inspect(payload, name)
        self.assertEqual((meta["packageFormat"], meta["builderVersion"]), (2, "1.4.0"))
        self.assertFalse(meta["publish"])
        self.assertEqual(meta["licenseStatus"], "pending")
        self.assertEqual(meta["recipeSHA256"], kit.sha(kit.encode(entries[self.key_id])))
        self.assertEqual(set(files), {"README.md", "PACKAGE.json", "CHANGELOG.md", "THIRD_PARTY.md",
                                      "checksums.sha256", "large-format-preflight/SKILL.md",
                                      "large-format-preflight/agents/openai.yaml",
                                      "large-format-preflight/references/production-checklist.md",
                                      "large-format-preflight/references/report-template.md",
                                      "large-format-preflight/references/resolution.md",
                                      "large-format-preflight/references/size-and-scale.md"})
        self.assertNotIn("未登记", files["README.md"].decode())
        self.assertNotIn("开发验证", files["README.md"].decode())
        self.assertNotIn("开发与验收", files["README.md"].decode())
        self.assertIn("ARTBOARD-AUDIT/1", (files["README.md"] + files.get("EXAMPLE.md", b"")).decode())

    def test_guide_rejects_wrong_sections_and_unapproved_rules(self):
        item = versions.recipe(self.key_id, self.ref)[0]
        data = "## Use\n\n练习\n\n## Tests\n\n开发\n".encode()
        for titles in ([], ["missing"], ["Use", "Use"], [""]):
            with self.subTest(titles=titles), self.assertRaises(ValueError):
                kit.offline_guide(dict(item, guideSections=titles), data)
        version = dict(item, guideSections=["Use"])
        for bad in (data + b"\n## Use\n\nagain", b"## Use\n\n## Tests\n\nx"):
            with self.assertRaises(ValueError):
                kit.offline_guide(version, bad)
        with self.assertRaises(ValueError):
            kit.offline_guide(dict(version, buildRules="1.2.0"), data)

    def test_guide_keeps_fenced_headings_literal(self):
        item = dict(versions.recipe(self.key_id, self.ref)[0], guideSections=["Use"])
        for marker in (b"~~~", b"````"):
            sample = marker + b"text\n## Use\n### Example\n```\n" + marker
            data = b"## Use\n\n" + sample + b"\n### More\nKeep\n  ## Tests\nSkip"
            self.assertEqual(kit.offline_guide(item, data, nested=True),
                             "### Use\n\n" + sample.decode() + "\n#### More\nKeep")
            for bad in (sample, b"## Use\n" + marker + b"\nexample"):
                with self.assertRaises(ValueError):
                    kit.offline_guide(item, bad)

    def test_source_export_rebuild_and_tamper(self):
        commit, entries = versions.frozen(self.key_id, self.ref)
        item = entries[self.key_id]
        root = kit.OUT / "source-copy"
        for path, raw in kit.inputs(commit, item).items():
            copy = root / path
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(raw)
        with patch.object(kit, "ROOT", root), patch.object(kit, "git", side_effect=AssertionError):
            self.assertEqual(kit.sha(kit.archive(commit, entries, self.key_id)[1]), self.sha256)
            (root / item["entry"]).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                kit.archive(commit, entries, self.key_id)

    def test_plan_and_handoff_are_component_specific(self):
        key = self.key_id
        plan = standards.plan(self.entries, key)
        self.assertEqual(plan["risk"], "medium")
        self.assertEqual(set(plan["checks"]), {"normal", "failure", "recovery", "isolation"})
        self.assertIn("60 PPI", plan["checks"]["normal"])
        self.assertNotIn("撤销后", plan["checks"]["recovery"])
        self.assertNotIn("缺图时", plan["checks"]["failure"])
        self.save(key)
        folder = delivery.prepare(self.commit, self.entries, key)
        checked = verify_handoff.verify(folder, kit.sha((folder / "DELIVERY.json").read_bytes()))
        self.assertEqual(checked["id"], key)
        self.assertFalse(checked["publish"])

    def test_isolation_and_approval(self):
        key = self.key_id
        self.assertEqual(lifecycle.entry(self.entries, key)["scope"], "independent")
        self.assertNotIn(key, self.entries[self.bundle]["members"])
        self.assertFalse(provenance.assess(self.entries, key)["publish"])
        result = release_check.collect(self.commit, self.entries, key)[0][key]
        self.assertFalse(result["publish"])
        self.assertNotEqual(result["state"], "ready-for-approval")
