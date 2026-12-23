"""Regression checks for the fictional transfer and its simulated fix."""
import unittest

from AccessTrace import replay


class PayrollTransfer(unittest.TestCase):
    def setUp(self):
        self.db = replay()
        self.addCleanup(self.db.close)

    def reads(self, phase):
        rows = self.db.execute(
            "SELECT employee, resource, observed FROM checks WHERE phase = ?", (phase,)
        )
        return {(user, resource): result for user, resource, result in rows}

    def test_indirect_access_after_removal(self):
        groups = self.db.execute(
            "SELECT team FROM memberships WHERE phase='ticket' AND employee='Maya'"
        )
        self.assertEqual({name for name, in groups}, {"Marketing", "Reporting"})
        paths = self.db.execute(
            "SELECT path FROM access_paths WHERE phase='ticket' "
            "AND employee='Maya' AND resource='payroll'"
        )
        self.assertEqual(paths.fetchall(), [("Maya -> Reporting -> Finance -> payroll",)])

    def test_only_one_initial_exception(self):
        results = self.db.execute(
            "SELECT employee, resource, expected, observed FROM findings WHERE phase='ticket'"
        )
        self.assertEqual(results.fetchall(), [("Maya", "payroll", "DENY", "ALLOW")])

    def test_all_six_post_fix_reads(self):
        self.assertEqual(self.reads("fix"), {
            ("Maya", "payroll"): "DENY", ("Maya", "campaigns"): "ALLOW",
            ("Leo", "payroll"): "ALLOW", ("Leo", "campaigns"): "DENY",
            ("Nina", "payroll"): "DENY", ("Nina", "campaigns"): "ALLOW",
        })

    def test_no_unrelated_changes(self):
        before, after = self.reads("ticket"), self.reads("fix")
        self.assertEqual(before.keys(), after.keys())
        changed = {key for key in before if before[key] != after[key]}
        self.assertEqual(changed, {("Maya", "payroll")})


if __name__ == "__main__":
    unittest.main()
