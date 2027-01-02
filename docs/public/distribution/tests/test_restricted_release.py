"""Format 3 is exercised only with temporary synthetic records. No host or real grant."""
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
import inspect
import json
import subprocess
import sys

from c6_support import LocalCase, kit
from test_delivery import packed
import test_host_review as host
import build
import provenance
import release_approval as approval
import release_check
import release_manifest as release
import release_policy as policy
import rights
import rights_profile
import snapshot
import standards
import trial
import verify_delivery as verifier
import verify_handoff
import versions


class RestrictedRelease(LocalCase):
    start = host.HostCases.start
    fill = host.HostCases.fill
    check = host.HostCases.check
    bind = host.HostCases.bind

    def redirect(self, module, name, value):
        handle = patch.object(module, name, value)
        handle.start()
        self.addCleanup(handle.stop)

    def setUp(self):
        super().setUp()
        self.key = key = "large-format-preflight" if kit.SKILLS else "artboard-audit"
        self.item = item = self.entries[key]
        self.model = "personal-projects" if kit.SKILLS else "personal-noncommercial"
        self.args = self.commit, self.entries, key
        self.today = datetime.now(timezone.utc).date()
        self.terms = ("synthetic terms 1.0.0 " + self.model + " perpetual 未授权不得转发").encode()
        self.notice = b"fixture contributor - synthetic test only"
        public = dict(model=self.model, termsSHA256=kit.sha(self.terms), validUntil="perpetual",
                      contractSHA256=rights_profile.CONTRACT)
        self.info = dict(public, noticeSHA256=kit.sha(self.notice), author="fixture",
                         attribution="fixture contributor", policy=policy.POLICY, termsVersion="1.0.0")
        item.pop("releaseDocuments", None)  # Exercise the original source-commit path.
        item.update(packageFormat=3, buildRules="1.9.0", status="release-candidate", licenseStatus="restricted",
                    release=self.info, revision=987, notice="Synthetic test only", licenseFiles=["LICENSE.txt", "NOTICE.txt"])
        kit.validate_declaration(item, False)
        kit.validate_item(item)
        original = kit.inputs

        def inputs(commit, part):
            if "id" in part:
                return original(commit, part)
            self.assertEqual(commit, item["sourceCommit"])
            blobs = {"LICENSE.txt": self.terms, "NOTICE.txt": self.notice}
            self.assertEqual(len(part["inputs"]), 2)
            return {n: blobs[n.split("/")[-1]] for n in part["inputs"]}

        self.redirect(kit, "inputs", inputs)
        self.redirect(kit, "load", lambda: (self.commit, self.entries))
        self.archive = kit.archive(*self.args)
        kit.save(self.archive)
        registry = standards.registry
        tables = {n: registry(n) for n in ("provenance/components", "provenance/rights",
                                           "provenance/notices", "registry/versions")}
        digest = kit.sha(kit.encode(item))
        self.source = tables["provenance/components"][key]
        self.source.update(recipeSHA256=digest, author=self.info["author"], attribution=self.info["attribution"],
                           license="fixture", licenseFiles=item["licenseFiles"], reviewStatus="confirmed",
                           redistribution="confirmed")
        tables["provenance/notices"][key]["retain"] = ["THIRD_PARTY.md", *item["licenseFiles"]]
        self.row_policy = tables["provenance/rights"][key]
        self.row_policy.update(recipeSHA256=digest, reviewRef="r987", uses=dict.fromkeys(rights.USES, "restricted"),
                               profile=dict(public, issuer=dict.fromkeys(rights_profile.contract()["issuerChecks"],
                                                                        "confirmed")))
        ref = versions.label(item)
        table = tables["registry/versions"][key]
        pin = dict(recipeSHA256=digest, sourceCommit=item["sourceCommit"], templateCommit=item["sourceCommit"],
                   members={}, artifacts={p.name: kit.sha(b) for p, b in kit.artifacts(self.archive).items()})
        table["candidate"] = ref
        table["history"][ref] = pin
        read = versions.read_json

        def lookup(name):
            return tables[name] if name in tables else registry(name)

        self.redirect(standards, "registry", lookup)
        self.redirect(provenance, "registry", lookup)
        self.redirect(versions, "read_json", lambda path, limit: item if path.stem == ref else read(path, limit))
        self.subject = self.row()
        self.assertEqual(self.subject["state"], "current")

    def grant(self):
        self.review = rights.init(self.entries, self.key)
        files = {"TERMS.md": self.terms, "proof.txt": b"independent fixture only"}
        for name, data in files.items():
            (self.review / "evidence" / name).write_bytes(data)
        for name in rights.NOTES:
            (self.review / name).write_bytes(b"synthetic note")
        self.change(self.review / "REVIEW.json", reviewedOn=date.today().isoformat(),
                    uses=self.row_policy["uses"], profile=self.row_policy["profile"],
                    evidence={name: kit.sha(data) for name, data in files.items()})

    def complete(self):
        handoff = self.prepare()
        self.assertEqual(host.read(handoff / "DELIVERY.json")["schemaVersion"], 2)
        trial.start(self.commit, self.entries, {self.key: self.subject}, self.key)
        self.cases = self.fill(self.start())
        self.grant()
        for stage in self.subject["required"]:
            self.bind(stage)
        self.assertEqual(release_check.collect(*self.args)[0][self.key]["state"], "blocked")
        results, details = release_check.collect(*self.args, policy.POLICY)
        self.assertEqual(results[self.key]["blockers"], ["snapshot-missing"])
        self.assertEqual(len(results[self.key]["strictBlockers"]), 12)
        self.data = details[self.key]
        snapshot.save(self.data)
        self.form = approval.init(*self.args) / "APPROVAL.json"

    def approve(self):
        self.change(self.form, reviewerRef="reviewer-test", decision="approved", decidedOn=self.today.isoformat(),
                    expiresOn=(self.today + timedelta(days=2)).isoformat(),
                    confirmations=dict.fromkeys(host.read(self.form)["confirmations"], True))

    def test_byte_identity_and_independent_verification(self):
        self.assertEqual(versions.rebuild(self.key, versions.label(self.item)), self.archive)
        self.assertEqual(inspect.getsource(verifier.release_fields), inspect.getsource(verify_handoff.release_fields))
        self.complete()
        self.assertEqual(approval.check(*self.args)["state"], "pending")
        with self.assertRaises(ValueError):
            release.prepare(*self.args)
        self.approve()
        preview = release.prepare(*self.args)
        self.assertFalse((kit.OUT / "releases").exists())
        self.assertFalse(preview["publish"])
        self.assertEqual(preview, release.prepare(*self.args, save=True))
        self.assertEqual(preview, release.prepare(*self.args, verify=True))
        with patch("builtins.print"):
            for action in ("approval-check", "release-verify"):
                build.main([action, self.key, "--policy", policy.POLICY])
        target = kit.OUT / "releases" / self.key / versions.label(self.item)
        archive = target / (self.archive[0] + ".zip")
        record = target / "release-manifest.json"
        self.assertEqual(archive.read_bytes(), self.archive[1])
        self.assertNotIn(b"reviewer-test", record.read_bytes())
        self.assertNotIn(b"evidence", record.read_bytes())
        verifier.verify_manifest(archive, record, preview["manifestSHA256"])
        result = subprocess.run([sys.executable, "-IB", kit.HERE / "verify_delivery.py", archive,
                                 "--manifest", record, "--manifest-sha256", preview["manifestSHA256"]],
                                cwd=kit.OUT, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.assertRaises(ValueError):
            verifier.verify_manifest(archive, record, "0" * 64)
        with self.assertRaises(ValueError):
            release.prepare(*self.args, save=True)
        self.change(record, extra=True)
        with self.assertRaises(ValueError):
            verifier.verify_manifest(archive, record, kit.sha(record.read_bytes()))
        record.write_bytes(kit.encode(preview["manifest"]))
        archive.write_bytes(b"replaced")
        with self.assertRaises(ValueError):
            release.prepare(*self.args, verify=True)

    def test_rejection_revocation_mismatch_expiry_and_snapshot_rotation(self):
        self.complete()
        for decision in ("rejected", "revoked"):
            self.change(self.form, reviewerRef="reviewer-test", decision=decision, decidedOn=self.today.isoformat())
            self.assertEqual(approval.check(*self.args)["state"], decision)
            with self.assertRaises(ValueError):
                release.prepare(*self.args)
        self.approve()
        original = host.read(self.form)
        for changes in (dict(expiresOn=(self.today - timedelta(days=1)).isoformat()),
                        dict(decidedOn=(self.today + timedelta(days=1)).isoformat()),
                        dict(basis=dict(original["basis"], digest="0"*64)), dict(publish=True),
                        dict(confirmations=dict.fromkeys(original["confirmations"], 1))):
            self.form.write_bytes(kit.encode(dict(original, **changes)))
            with self.assertRaises(ValueError):
                approval.check(*self.args)
        self.form.write_bytes(kit.encode(original))
        snapshot.save(self.data)
        with self.assertRaises(ValueError):
            approval.check(*self.args)

    def test_host_pending_and_changed_evidence_invalidate_approval(self):
        self.complete()
        self.approve()
        evidence = self.review / "evidence" / "TERMS.md"
        evidence.write_bytes(self.terms + b"!")
        with self.assertRaises(ValueError):
            release.prepare(*self.args)
        evidence.write_bytes(self.terms)
        runs = host.read(self.cases)["runs"]
        runs["sk-04-1" if kit.SKILLS else "ai-16-1"]["result"] = "pending"
        self.change(self.cases, runs=runs)
        with self.assertRaises(ValueError):
            release.prepare(*self.args)

    def test_scope_alone_and_legacy_paths_never_authorize(self):
        self.grant()
        self.assertEqual(policy.assess(self.entries, self.key)["scope"]["state"], "scope-verified")
        for args in (["approval-init", self.key], ["approval-init", self.key, "--policy", policy.POLICY],
                     ["release-manifest", self.key, "--policy", policy.POLICY, "--save"],
                     ["release-check", "--policy", policy.POLICY]):
            with self.assertRaises(ValueError):
                build.main(args)
        self.assertFalse((kit.OUT / "release-approvals").exists())
        self.assertFalse((kit.OUT / "releases").exists())
        with self.assertRaises(ValueError):
            policy.assess(self.entries, self.bundle)
        self.source["attribution"] = "different"
        with self.assertRaises(ValueError):
            policy.assess(self.entries, self.key)

    def test_incomplete_issuer_or_wrong_end_user_matrix(self):
        self.grant()
        for field in self.row_policy["profile"]["issuer"]:
            with patch.dict(self.row_policy["profile"]["issuer"], {field: "pending"}):
                with self.assertRaises(ValueError):
                    policy.assess(self.entries, self.key)
        for use in rights.USES:
            for state in ("confirmed", "pending", "prohibited"):
                with patch.dict(self.row_policy["uses"], {use: state}):
                    with self.assertRaises(ValueError):
                        policy.assess(self.entries, self.key)

    def test_rehashed_mismatches_are_rejected_by_both_verifiers(self):
        stem, _, files = self.archive

        def rejected(changed):
            payload = packed(stem, changed)
            for module in (verifier, verify_handoff):
                with self.subTest(module=module.__name__), self.assertRaises(ValueError):
                    module.inspect(payload, stem)

        for old, new in (("1.0.0", "11.0.0"), ("1.0.0", "1.0.0.1"),
                         (self.model, self.model + "-other"), ("perpetual", "nonperpetual")):
            altered = self.terms.replace(old.encode(), new.encode())
            meta = dict(json.loads(files["PACKAGE.json"]), release=dict(self.info, termsSHA256=kit.sha(altered)))
            rejected(dict(files, **{"PACKAGE.json": kit.encode(meta), "LICENSE.txt": altered}))
        incomplete = files.copy()
        if kit.SKILLS:
            del incomplete[next(n for n in files if "/references/" in n)]
        else:
            incomplete["EXAMPLE.md"] = b"  "
        rejected(incomplete)
        meta = json.loads(files["PACKAGE.json"])
        meta["inputs"]["undeclared.md"] = "0" * 64
        rejected(dict(files, **{"PACKAGE.json": kit.encode(meta)}))

    def test_explicit_source_commit_keeps_the_original_guide(self):
        item = dict(self.item, releaseDocuments="source-commit")
        files = kit.archive(self.commit, dict(self.entries, **{self.key: item}), self.key)[2]
        self.assertEqual(files["README.md"], self.archive[2]["README.md"])

    def test_format_and_terms_mutation(self):
        stem, raw, files = self.archive
        self.assertEqual(verifier.inspect(raw, stem)["status"], "release-candidate")
        for name in ("LICENSE.txt", "NOTICE.txt", "approval.json", "evidence.txt"):
            with self.assertRaises(ValueError):
                verifier.inspect(packed(stem, dict(files, **{name: b"substituted"})), stem)
        for update in (dict(packageFormat=2), dict(id=self.bundle), dict(status="release"),
                       dict(licenseFiles=[]), dict(buildRules="1.4.0"),
                       dict(release=dict(self.info, model="custom"))):
            with self.assertRaises(ValueError):
                kit.validate_declaration(dict(self.item, **update), False)
