"""All positive decisions here are synthetic and use a disposable output root."""
from contextlib import contextmanager
from datetime import date, timedelta
import json
from unittest.mock import patch

from c6_support import LocalCase, kit
import acceptance_summary
import build
import host_review
import provenance
import release_check
import rights
import rights_profile as profiles
import standards


class LimitedRights(LocalCase):
    def setUp(self):
        super().setUp()
        self.assertNotEqual(kit.OUT, kit.ROOT / "work" / "distribution")
        self.key = "large-format-preflight" if kit.SKILLS else "artboard-audit"
        self.model = "personal-projects" if kit.SKILLS else "personal-noncommercial"
        self.other = "personal-noncommercial" if kit.SKILLS else "personal-projects"

    def profile(self, example=False):
        return profiles.report(self.entries, self.key, example)

    @contextmanager
    def policies(self, until="perpetual"):
        registry = standards.registry
        tables = {k: registry(k) for k in ("provenance/components", "provenance/rights")}
        source = tables["provenance/components"][self.key]
        source.update(author="fixture", attribution="fixture", license="fixture terms",
                      reviewStatus="confirmed", redistribution="confirmed")
        row = tables["provenance/rights"][self.key]
        self.terms = b"synthetic exercise: example conditions"
        profile = dict(model=self.model, termsSHA256=kit.sha(self.terms), validUntil=until,
                       issuer=dict.fromkeys(profiles.contract()["issuerChecks"], "confirmed"),
                       contractSHA256=profiles.CONTRACT)
        row.update(reviewRef="r987", profile=profile, uses=dict.fromkeys(rights.USES, "restricted"))

        def lookup(name):
            return tables[name] if name in tables else registry(name)

        with patch.object(standards, "registry", lookup), patch.object(provenance, "registry", lookup):
            yield row, source

    def complete(self, row, *, include_proof=True):
        root = rights.init(self.entries, self.key)
        form = root / "REVIEW.json"
        self.assertIsNone(json.loads(form.read_bytes())["profile"])
        self.assertEqual(self.profile()["localState"], "pending")
        proof = b"synthetic internal reference"
        for name in rights.NOTES:
            (root / name).write_bytes(proof)
        attachments = {profiles.TERMS: self.terms}
        if include_proof:
            attachments["private-proof.txt"] = proof
        for name, body in attachments.items():
            (root / "evidence" / name).write_bytes(body)
        term = row["profile"]["validUntil"]
        self.change(form, profile=row["profile"], uses=row["uses"],
                    expiresOn=None if term == "perpetual" else term,
                    reviewedOn=(date.today() - timedelta(days=5)).isoformat(),
                    evidence={key: kit.sha(body) for key, body in attachments.items()})
        return form

    def test_preview_has_no_side_effects_and_is_not_a_decision(self):
        self.assertEqual(self.profile()["state"], "not-configured")
        example = self.profile(True)
        self.assertEqual(example["state"], "example-only")
        self.assertFalse(example["registered"] or example["publish"])
        self.assertNotIn("id", example)
        with patch("builtins.print"):
            build.main(["rights-profile", self.key, "--example"])
            build.main(["rights-profile", self.key])
            with self.assertRaises(ValueError):
                build.main(["rights-profile-check", self.key])
        self.assertFalse((kit.OUT / "rights-review").exists())
        self.assertNotIn("limited", rights.overview(self.entries, self.key))

    def test_use_matrix_has_no_implicit_reuse(self):
        preview = self.profile(True)
        self.assertEqual(preview["model"], self.model)
        self.assertEqual(preview["channel"], "original-repository")
        self.assertTrue(preview["shareLink"])
        permissions = preview["permissions"]
        self.assertEqual(set(permissions), set(rights.USES))
        allowed = {"personalUse", "personalModification", "readDocumentation"}
        credit = set()
        if kit.SKILLS:
            allowed.update({"paidProjects", "clientDeliverables", "clientReports"})
            credit.update({"internalTraining", "adaptDocumentation"})
        flat = {k: v for group in permissions.values() for k, v in group.items()}
        self.assertEqual({k for k, v in flat.items() if v == "allowed"}, allowed)
        self.assertEqual({k for k, v in flat.items() if v == "credit-and-source"}, credit)
        for k in ("teamUse", "reusableTemplates", "publicReprint", "paidChecks", "onlineService",
                  "paidIntegration", "forwardOriginal", "forwardModified", "forwardPackage", "mirror", "bundle"):
            self.assertEqual(flat[k], "separate-permission")
        self.assertEqual(len(flat), 19)

    def test_verified_scope_cannot_pass_existing_gates(self):
        self.save(self.key)
        with self.policies() as (row, _):
            self.complete(row)
            result = self.profile()
            self.assertEqual(result["state"], "scope-verified")
            self.assertTrue(result["strictBlockers"])
            self.assertFalse(result["releaseApproved"] or result["publish"])
            with patch("builtins.print"):
                build.main(["rights-profile-check", self.key])
                for cmd in ("rights-check", "license-check", "release-check"):
                    with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                        build.main([cmd, self.key])
            with self.assertRaises(ValueError):
                host_review.link(self.entries, self.row(), "licenseReview")
            self.assertEqual(release_check.collect(self.commit, self.entries, self.key)[0][self.key]["state"],
                             "blocked")
            summary = acceptance_summary.summary(self.commit, self.entries, self.key)
            self.assertEqual(summary["authorization"]["limited"]["state"], "scope-verified")
            self.assertTrue(summary["authorization"]["needsNewRevision"])
            self.assertEqual(summary["authorization"]["expiry"], "perpetual")
            self.assertFalse(summary["publish"])
            acceptance_summary.save(summary)
            saved = kit.OUT / "acceptance-summary" / self.key
            output = str(result) + "".join(p.read_text("utf8") for p in saved.iterdir())
            for private in ("private-proof.txt", "synthetic internal", "synthetic exercise", str(kit.OUT)):
                self.assertNotIn(private, output)

    def test_not_enough_to_restrict_six_fields_or_assert_authority(self):
        with self.policies() as (row, _):
            self.assertIn("evidence-missing", self.profile()["blockers"])
            del row["profile"]
            self.assertEqual(self.profile()["state"], "not-configured")
            self.assertTrue(rights.status(self.entries, self.key)["blockers"])

    def test_issuer_conditions_are_independent(self):
        with self.policies() as (row, _):
            row["profile"]["issuer"]["aiTerms"] = "pending"
            row["profile"]["issuer"]["packagePublication"] = "prohibited"
            self.complete(row)
            view = self.profile()
            self.assertEqual(view["state"], "blocked")
            self.assertIn("issuer-aiTerms-pending", view["blockers"])
            self.assertIn("issuer-packagePublication-prohibited", view["blockers"])

    def test_unverified_credit_or_source_blocks_even_with_proof(self):
        with self.policies() as (row, source):
            source.update(attribution="待核", redistribution="restricted", reviewStatus="pending")
            self.complete(row)
            result = self.profile()
            self.assertIn("source-attribution-unverified", result["blockers"])
            self.assertIn("source-redistribution-restricted", result["blockers"])
            self.assertIn("source-reviewStatus-pending", result["blockers"])

    def test_reject_invalid_profile_or_changed_model(self):
        with self.policies() as (row, _):
            valid = row["profile"]
            for patch_data in (dict(model=self.other), dict(issuer={}), dict(validUntil=None),
                               dict(termsSHA256="bad"), dict(contractSHA256="0"*64), dict(publish=True)):
                row["profile"] = dict(valid, **patch_data)
                with self.subTest(fields=list(patch_data)), self.assertRaises(ValueError):
                    self.profile()
            row["profile"] = valid
            for value in ("confirmed", "pending", "prohibited"):
                row["uses"]["commercialUse"] = value
                with self.assertRaises(ValueError):
                    self.profile()

    def test_cannot_apply_to_other_sources_or_bundles(self):
        for key in (self.held, self.bundle):
            with self.assertRaises(ValueError):
                profiles.report(self.entries, key, True)
        with self.policies() as (_, source):
            source["origin"] = "mixed"
            with self.assertRaises(ValueError):
                self.profile(True)

    def test_tampered_contract_is_rejected(self):
        changed = profiles.contract()
        changed["models"][self.model]["allowed"].append("forwardPackage")
        with patch.object(standards, "config", return_value=changed), self.assertRaises(ValueError):
            profiles.contract()

    def test_local_terms_and_evidence_are_both_required(self):
        with self.policies() as (row, _):
            self.complete(row, include_proof=False)
            self.assertEqual(self.profile()["localState"], "invalid")

    def test_placeholder_or_reformatted_terms_do_not_count_as_proof(self):
        with self.policies() as (row, _):
            form = self.complete(row)
            proof = form.parent / "evidence/private-proof.txt"
            files = json.loads(form.read_bytes())["evidence"]
            for body in (b" \r\n", b" PENDING ", "待核".encode(), self.terms,
                         b"\xef\xbb\xbf" + self.terms + b"\r\n",
                         self.terms.replace(b" ", b"\r\n"), self.terms.decode().encode("utf-16")):
                with self.subTest(body=body):
                    proof.write_bytes(body)
                    files[proof.name] = kit.sha(body)
                    self.change(form, evidence=files)
                    self.assertEqual(self.profile()["localState"], "invalid")
                    with patch("builtins.print"), self.assertRaises(ValueError):
                        build.main(["rights-profile-check", self.key])

    def test_notes_cannot_be_placeholder_text(self):
        with self.policies() as (row, _):
            form = self.complete(row)
            for name, heading in rights.NOTES.items():
                note = form.parent / name
                original = note.read_bytes()
                note.write_bytes((heading + "待确认\n").encode())
                self.assertEqual(self.profile()["state"], "blocked")
                note.write_bytes(original)
            self.assertEqual(self.profile()["state"], "scope-verified")

    def test_binary_evidence_still_requires_its_original_digest(self):
        with self.policies() as (row, _):
            form = self.complete(row, include_proof=False)
            path = form.parent / "evidence/attachment.bin"
            path.write_bytes(b"\x80\xff\x01")
            files = json.loads(form.read_bytes())["evidence"]
            files[path.name] = kit.sha(path.read_bytes())
            self.change(form, evidence=files)
            self.assertEqual(self.profile()["state"], "scope-verified")
            path.write_bytes(b"\x80\xff\x02")
            self.assertEqual(self.profile()["state"], "blocked")

    def test_local_terms_digest_cannot_be_replaced(self):
        with self.policies() as (row, _):
            form = self.complete(row)
            altered = b"different terms"
            (form.parent / "evidence" / profiles.TERMS).write_bytes(altered)
            files = json.loads(form.read_bytes())["evidence"]
            files[profiles.TERMS] = kit.sha(altered)
            self.change(form, evidence=files)
            self.assertEqual(self.profile()["localState"], "invalid")

    def test_local_change_or_expiry_mismatch_fails_closed(self):
        with self.policies(date.today().isoformat()) as (row, _):
            form = self.complete(row)
            self.assertEqual(self.profile()["state"], "scope-verified")
            for altered in (dict(expiresOn=None), dict(uses=dict.fromkeys(rights.USES, "confirmed")),
                            dict(profile=dict(row["profile"], model=self.other))):
                baseline = json.loads(form.read_bytes())
                self.change(form, **altered)
                self.assertEqual(self.profile()["localState"], "invalid")
                form.write_bytes(kit.encode(baseline))

    def test_expired_terms(self):
        with self.policies((date.today() - timedelta(days=1)).isoformat()) as (row, _):
            self.complete(row)
            self.assertIn("terms-expired", self.profile()["blockers"])
            self.assertEqual(self.profile()["localState"], "expired")

    def test_same_proof_cannot_be_used_after_a_model_or_review_change(self):
        with self.policies() as (row, _):
            self.complete(row)
            earlier = row["reviewRef"]
            row["reviewRef"] = "r988"
            row["profile"]["validUntil"] = date.today().isoformat()
            self.assertEqual(self.profile()["localState"], "missing")
            self.complete(row)
            comparison = rights.overview(self.entries, self.key, earlier)
            self.assertIn("profile", comparison["changes"]["changed"])
            self.assertNotIn("private-proof", str(comparison))

    def test_proof_change_is_bound_to_the_existing_snapshot_mechanism(self):
        self.save(self.key)
        with self.policies() as (row, _):
            form = self.complete(row)
            def snapshot_digest():
                return release_check.collect(self.commit, self.entries, self.key)[0][self.key]["digest"]
            before = snapshot_digest()
            self.assertTrue(before)
            (form.parent / "DECISION.md").write_bytes(b"revised synthetic scope")
            self.assertNotEqual(before, snapshot_digest())
            self.assertTrue(self.profile()["strictBlockers"])

    def test_public_revision_invalidates_private_proof(self):
        with self.policies() as (row, source):
            self.complete(row)
            before = rights.status(self.entries, self.key)["summary"]
            for block, field in ((source, "attribution"), (row["profile"], "termsSHA256")):
                original = block[field]
                block[field] = "a" * 64
                self.assertEqual(self.profile()["localState"], "stale")
                self.assertNotEqual(before, rights.status(self.entries, self.key)["summary"])
                block[field] = original
