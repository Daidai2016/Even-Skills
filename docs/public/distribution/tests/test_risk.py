from unittest.mock import patch

from c6_support import LocalCase
import standards


class Risk(LocalCase):
    def test_all_plans_and_maximum(self):
        for k, item in self.entries.items():
            plan = standards.plan(self.entries, k)
            self.assertIn(plan["risk"], standards.LEVELS)
            self.assertEqual(plan["restricted"], bool(item.get("hold")))
            self.assertFalse(plan["publish"])
            if item.get("hold"):
                self.assertEqual(list(plan["checks"]), ["staticOnly"])
        table = standards.registry("policies/risk-v1")
        table[self.key]["risk"] = "high"
        with patch.object(standards, "registry", return_value=table):
            self.assertEqual(standards.risk(self.entries, self.bundle)["risk"], "high")

    def test_missing_policy_blocks_readiness(self):
        with patch.object(standards, "registry", return_value={}):
            self.assertEqual(self.row()["readiness"], "blocked")

    def test_no_downgrade(self):
        table = standards.registry("policies/risk-v1")
        key = next(k for k, v in self.entries.items() if v.get("riskLevel") == "high")
        table[key]["risk"] = "low"
        with patch.object(standards, "registry", return_value=table), self.assertRaises(ValueError):
            standards.plan(self.entries, key)
