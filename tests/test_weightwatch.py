import unittest

from weightwatch import audit, cosine, simulate
from weightwatch.report import render_html


class TestAudit(unittest.TestCase):
    def test_honest_is_healthy(self):
        r = audit(simulate("honest"))
        self.assertLess(r.risk_score, 30)
        self.assertEqual(r.metrics["copy_pairs_ge_threshold"], 0)

    def test_weight_copying_detected(self):
        r = audit(simulate("weight-copying"))
        codes = [f.code for f in r.findings]
        self.assertIn("WEIGHT_COPYING", codes)
        self.assertGreaterEqual(r.risk_score, 30)

    def test_collusion_cluster_detected(self):
        r = audit(simulate("collusion"))
        codes = [f.code for f in r.findings]
        self.assertIn("COLLUSION_CLUSTER", codes)

    def test_sybil_detected(self):
        r = audit(simulate("sybil"))
        self.assertGreaterEqual(r.metrics["largest_similarity_cluster"], 10)

    def test_whale_detected(self):
        r = audit(simulate("whale"))
        codes = [f.code for f in r.findings]
        self.assertIn("STAKE_DOMINANCE", codes)

    def test_deterministic(self):
        a = audit(simulate("collusion", seed=3)).to_dict()
        b = audit(simulate("collusion", seed=3)).to_dict()
        self.assertEqual(a, b)

    def test_cosine_basics(self):
        self.assertAlmostEqual(cosine({"1": 1}, {"1": 2}), 1.0)
        self.assertAlmostEqual(cosine({"1": 1}, {"2": 1}), 0.0)

    def test_empty_snapshot_rejected(self):
        with self.assertRaises(ValueError):
            audit({"validators": []})

    def test_report_renders(self):
        html = render_html(audit(simulate("collusion")))
        self.assertIn("COLLUSION_CLUSTER", html)
        self.assertIn("WeightWatch", html)


if __name__ == "__main__":
    unittest.main()
