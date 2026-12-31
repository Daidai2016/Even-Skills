"""Frozen C5 package, report and five-file handoff hashes."""
import json
from c6_support import LocalCase, kit
import delivery
import versions
import verify_handoff


class Baseline(LocalCase):
    def test_existing_artifacts_and_handoffs(self):
        baseline = json.loads((kit.HERE / "tests" / "baseline-c5.json").read_bytes())
        for key, expected in baseline.items():
            with self.subTest(key=key):
                ref = versions.label(expected)
                commit, entries = versions.frozen(key, ref)
                candidate = versions.rebuild(key, ref)
                kit.save(candidate)
                files = candidate[2]
                meta = json.loads(files["PACKAGE.json"])
                with versions.templates(key, ref):
                    prepared = delivery.prepare(commit, entries, key)
                actual = dict(version=meta["version"], revision=meta["revision"], source=meta["sourceCommit"],
                              count=len(files), paths=kit.sha(kit.encode(sorted(files))),
                              artifacts={p.name: kit.sha(b) for p, b in kit.artifacts(candidate).items()},
                              delivery={p.name: kit.sha(p.read_bytes()) for p in prepared.iterdir()})
                self.assertEqual(actual, expected)
                checked = verify_handoff.verify(prepared, expected["delivery"]["DELIVERY.json"])
                self.assertEqual(checked["id"], key)
