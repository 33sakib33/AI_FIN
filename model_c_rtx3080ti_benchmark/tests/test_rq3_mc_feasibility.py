"""Unit tests for the RQ3 additions: staff_multiplier, the volume Monte Carlo outputs, the break-even and the
required-throughput formulas, and the feasibility-map winner rule.

ALL NUMBERS BELOW ARE SYNTHETIC test values chosen for easy arithmetic. They are not prices, rates or measurements,
are never written to results/, and must not be quoted anywhere.

  python tests/test_rq3_mc_feasibility.py        (plain unittest; pytest not required)
"""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cost_model_4opt as cm  # noqa: E402
import feasibility_maps as fm  # noqa: E402  (import has no side effects: main() is guarded)


def _synthetic_ctx():
    """Ctx reading the input templates, with two synthetic hardware profiles in place of hardware_profiles.yaml."""
    ctx = cm.Ctx(cm.ROOT)
    comp = {"included": {"value": True, "status": "EXAMPLE"}, "bd_retail_bdt": {"value": 1200.0, "status": "EXAMPLE"}}
    common = {"life_years": {"value": 1, "status": "EXAMPLE"}, "salvage_share": {"value": 0.0, "status": "EXAMPLE"},
              "maintenance_share_per_year": {"value": 0.0, "status": "EXAMPLE"}, "pue": {"value": 1.0, "status": "EXAMPLE"},
              "components": {"box": comp}}
    ctx.hw = {"profiles": {
        "C_syn": {"option": "C", "staff_bdt_per_month": {"value": 100.0, "status": "EXAMPLE"}, **common},
        "B_syn": {"option": "B", "staff_bdt_per_month": {"value": 400.0, "status": "EXAMPLE"}, **common},
        "B_null": {"option": "B", "staff_bdt_per_month": {"value": None, "status": "OPEN"}, **common}}}
    g = {"lending": cm.V(0.0), "wdv": {}, "capex_cif_econ": cm.V(None, ("synthetic:cif",)),
         "tti_econ": cm.V(None, ("synthetic:tti",))}
    return ctx, g


class TestStaffMultiplier(unittest.TestCase):
    def test_mc_map_entry(self):
        self.assertEqual(cm.MC_MAP["staff_multiplier"], ("ov", "staff_multiplier"))
        self.assertEqual(cm.MC_MAP["staff_bdt_per_month"], ("ov", "staff"))   # absolute override kept

    def test_scales_each_profile_own_staff(self):
        ctx, g = _synthetic_ctx()
        base = cm.Scen(sid="t", fx=cm.V(100.0))
        self.assertAlmostEqual(cm.capital(ctx, g, "C_syn", base)["staff"].v, 100.0)
        self.assertAlmostEqual(cm.capital(ctx, g, "B_syn", base)["staff"].v, 400.0)
        sc = cm.Scen(sid="t", fx=cm.V(100.0))
        sc.ov = {"staff_multiplier": cm.V(1.5, (), ("SCENARIO",))}
        c, b = cm.capital(ctx, g, "C_syn", sc)["staff"], cm.capital(ctx, g, "B_syn", sc)["staff"]
        self.assertAlmostEqual(c.v, 150.0)        # each profile keeps its own level: B and C differ
        self.assertAlmostEqual(b.v, 600.0)
        self.assertIn("SCENARIO", c.st)

    def test_vector_multiplier_and_absolute_override(self):
        ctx, g = _synthetic_ctx()
        sc = cm.Scen(sid="t", fx=cm.V(100.0))
        sc.ov = {"staff_multiplier": cm.V(np.array([0.5, 1.0, 1.5]))}
        np.testing.assert_allclose(cm.capital(ctx, g, "B_syn", sc)["staff"].v, [200.0, 400.0, 600.0])
        sc2 = cm.Scen(sid="t", fx=cm.V(100.0))
        sc2.ov = {"staff": cm.V(250.0), "staff_multiplier": cm.V(2.0)}   # absolute first, then the multiplier
        self.assertAlmostEqual(cm.capital(ctx, g, "C_syn", sc2)["staff"].v, 500.0)
        self.assertAlmostEqual(cm.capital(ctx, g, "B_syn", sc2)["staff"].v, 500.0)

    def test_unknown_staff_stays_na(self):
        ctx, g = _synthetic_ctx()
        sc = cm.Scen(sid="t", fx=cm.V(100.0))
        sc.ov = {"staff_multiplier": cm.V(1.2)}
        s = cm.capital(ctx, g, "B_null", sc)["staff"]
        self.assertFalse(s.ok)
        self.assertIn(f"{cm.F_HW}:B_null.staff_bdt_per_month", s.miss)


class TestVolumeMonteCarlo(unittest.TestCase):
    def test_crossover_one_box(self):
        # synthetic: F_box 100, F_site 50, capacity 1000, c 0.1, pass 0.5, A1 1.0 per success
        # margin d = 0.5 x 1.0 - 0.1 = 0.4 -> Q* = (100 + 50) / 0.4 = 375 (one box)
        q, nox, k = cm.crossover_with_steps(100.0, 50.0, 1000.0, 0.1, 0.5, 1.0)
        self.assertAlmostEqual(float(q), 375.0)
        self.assertFalse(bool(nox))
        self.assertEqual(float(k), 1.0)
        core = {"option": "C", "cap": cm.V(1000.0), "f_box": cm.V(100.0), "f_site": cm.V(50.0), "c_var": cm.V(0.1),
                "pass_": cm.V(0.5), "tokens": None, "energy_cost": None, "text_only": None}
        self.assertAlmostEqual(cm.finish(core, cm.V(375.0))["cps"].v, 1.0)   # C equals A1 at Q*

    def test_crossover_needs_several_boxes(self):
        # synthetic: F_box 380 vs margin 0.4 x 1000 per full box: 5 boxes before the site cost is recovered
        q, nox, k = cm.crossover_with_steps(380.0, 100.0, 1000.0, 0.1, 0.5, 1.0)
        self.assertEqual(float(k), 5.0)
        self.assertAlmostEqual(float(q), (5 * 380.0 + 100.0) / 0.4)
        # brute force: first grid volume where the step-cost C cost per success <= A1
        core = {"option": "C", "cap": cm.V(1000.0), "f_box": cm.V(380.0), "f_site": cm.V(100.0), "c_var": cm.V(0.1),
                "pass_": cm.V(0.5), "tokens": None, "energy_cost": None, "text_only": None}
        grid = np.arange(1.0, 8001.0)
        cps = cm.finish(core, cm.V(grid))["cps"].v
        first = grid[np.argmax(cps <= 1.0 + 1e-12)]
        self.assertAlmostEqual(first, float(q), delta=1.0)

    def test_no_crossover_and_unknown(self):
        q, nox, _ = cm.crossover_with_steps(100.0, 50.0, 1000.0, 0.1, 0.5, 0.1)   # d = 0.05 - 0.1 < 0
        self.assertTrue(bool(nox))
        self.assertTrue(math.isnan(float(q)))
        q, nox, _ = cm.crossover_with_steps(500.0, 50.0, 1000.0, 0.1, 0.5, 1.0)   # 0.4 x 1000 < F_box 500
        self.assertTrue(bool(nox))
        q, nox, _ = cm.crossover_with_steps(100.0, 50.0, np.nan, 0.1, 0.5, 1.0)   # unknown input: not "no crossover"
        self.assertFalse(bool(nox))
        self.assertTrue(math.isnan(float(q)))

    def test_crossover_vectorised(self):
        # site cost 50 with 20 per full box -> k = ceil(50 / 20) = 3 boxes for the second entry
        q, nox, k = cm.crossover_with_steps(np.array([100.0, 380.0, 500.0]), 50.0, 1000.0, 0.1, 0.5, 1.0)
        np.testing.assert_allclose(q[:2], [150.0 / 0.4, (3 * 380.0 + 50.0) / 0.4])
        np.testing.assert_array_equal(nox, [False, False, True])
        self.assertEqual(k[1], 3.0)
        self.assertTrue(2000.0 < q[1] <= 3000.0)       # within the third box's range

    def test_prob_le(self):
        p, n = cm.prob_le(np.array([1.0, 2.0, 3.0, np.nan]), np.array([2.0, 2.0, 2.0, 2.0]))
        self.assertEqual(n, 3)
        self.assertAlmostEqual(p, 2 / 3)
        self.assertEqual(cm.prob_le(np.array([np.nan]), np.array([1.0])), (None, 0))

    def test_volume_cost_with_sampled_capacity(self):
        # synthetic per-draw capacity 100 and 50: Q = 250 needs ceil(250 / cap) = 3 and 5 boxes
        core = {"option": "C", "cap": cm.V(np.array([100.0, 50.0])), "f_box": cm.V(50.0), "f_site": cm.V(10.0),
                "c_var": cm.V(1.0), "pass_": cm.V(0.5), "tokens": None, "energy_cost": None, "text_only": None}
        fin = cm.finish(core, cm.V(250.0))
        np.testing.assert_array_equal(fin["boxes"].v, [3.0, 5.0])
        np.testing.assert_allclose(fin["cps"].v, [(3 * 50 + 10 + 250) / 250 / 0.5, (5 * 50 + 10 + 250) / 250 / 0.5])

    def test_sobol_targets_log_ratio(self):
        o = {("A1_cheapest", "band_low"): cm.V(np.array([1.0, 2.0])), ("A1_bls", "band_low"): cm.V(np.array([2.0, 4.0])),
             ("C_base", "full"): cm.V(np.array([4.0, 4.0])), ("C_base", 100.0): cm.V(np.array([8.0, 8.0]))}
        t = cm._sobol_targets(o, "band_low", 100.0)
        np.testing.assert_allclose(t["log_C_base_over_A1_bls_full"].v, np.log([2.0, 1.0]))
        np.testing.assert_allclose(t["C_base_cps_Q"].v, [8.0, 8.0])
        self.assertFalse(cm._sobol_targets(o, "band_low", None)["C_base_cps_Q"].ok)   # no Sobol volume -> NA


class TestBreakevenAndThroughput(unittest.TestCase):
    def test_breakeven_multiplier(self):
        # synthetic: C 2.0 per success at full load, A1 0.5 -> A1 must rise 4x for C to match
        self.assertAlmostEqual(cm.breakeven_multiplier(2.0, 0.5), 4.0)
        v = cm.breakeven_multiplier(cm.V(2.0, (), ("DERIVED",)), cm.V(0.5, (), ("SCENARIO",)))
        self.assertAlmostEqual(v.v, 4.0)
        self.assertEqual(cm.weakest(v.st), "SCENARIO")
        na_ = cm.breakeven_multiplier(cm.V(2.0), cm.V(None, ("synthetic:a1_price",)))
        self.assertFalse(na_.ok)
        self.assertIn("synthetic:a1_price", na_.miss)
        self.assertIn("code:div0", cm.breakeven_multiplier(cm.V(2.0), cm.V(0.0)).miss)

    def test_b_required_throughput(self):
        # synthetic: F_B 36000 per month, A1 0.01 per task, 100 h, u_cap 0.5 -> 36000 / (0.01 x 3600 x 100 x 0.5) = 20
        tps = cm.b_required_tasks_per_s(36000.0, 0.01, 100.0, 0.5)
        self.assertAlmostEqual(tps, 20.0)
        self.assertAlmostEqual(36000.0 / (tps * 3600 * 100 * 0.5), 0.01)    # fixed cost per task = A1 cost per task
        v = cm.b_required_tasks_per_s(cm.V(None, ("synthetic:F_B",)), cm.V(0.01), cm.V(100.0), cm.V(0.5))
        self.assertFalse(v.ok)
        self.assertIn("synthetic:F_B", v.miss)

    def test_a2_required_throughput(self):
        # synthetic: 2 USD per GPU-hour x gamma 1.5 x FX 100 = 300 per hour; A1 0.5 per task -> 600 tasks/h = 1/6 per s
        tps = cm.a2_required_tasks_per_s(2.0, 1.5, 100.0, 0.5)
        self.assertAlmostEqual(tps, 1 / 6)
        self.assertAlmostEqual(2.0 * 1.5 * 100.0 / (tps * 3600), 0.5)
        v = cm.a2_required_tasks_per_s(cm.V(2.0), cm.V(1.5), cm.V(100.0), cm.V(None, ("synthetic:tokens",)))
        self.assertFalse(v.ok)


class TestBestPassRuleAndFlags(unittest.TestCase):
    @staticmethod
    def _ev(name, p, cps, cpt=1.0):
        return ({"cfg": name}, {"pass_": cm.V(p, ("synthetic:pass",))}, {"cps": cm.V(cps), "cpt": cm.V(cpt)})

    def test_best_pass_then_cheaper(self):
        # synthetic: model a is cheapest per success but has the lower pass rate; b and c tie on pass, c is cheaper
        ev = [self._ev("a", 0.60, 2.0), self._ev("b", 0.80, 5.0), self._ev("c", 0.80, 4.0)]
        (it, core, _), basis = cm.pick_best_pass(ev)
        self.assertEqual(it["cfg"], "c")
        self.assertAlmostEqual(core["pass_"].v, 0.80)     # C pass = best local pass = A1 band_low pass
        self.assertTrue(basis.startswith("best_pass"))
        (it2, _, _), _ = cm._cheapest(ev)                 # sensitivity rule picks the cheapest per success
        self.assertEqual(it2["cfg"], "a")

    def test_best_pass_ignores_unknown_and_falls_back(self):
        ev = [self._ev("x", None, None, 3.0), self._ev("y", 0.50, 9.0)]
        self.assertEqual(cm.pick_best_pass(ev)[0][0]["cfg"], "y")     # an unknown pass rate never wins
        ev2 = [self._ev("x", None, None, 3.0), self._ev("z", None, None, 2.0)]
        (it, _, _), basis = cm.pick_best_pass(ev2)                     # generative task: no pass rate at all
        self.assertEqual(it["cfg"], "z")
        self.assertEqual(basis, "no_pass_rate;cpt")

    def test_quality_flag(self):
        self.assertEqual(cm.quality_flag(cm.V(0.04), 0.50), "quality_limited")
        self.assertEqual(cm.quality_flag(cm.V(0.50), 0.50), "ok")
        self.assertEqual(cm.quality_flag(cm.V(0.90), 0.50), "ok")
        self.assertEqual(cm.quality_flag(cm.V(None, ("synthetic:pass",)), 0.50), "NA")
        self.assertEqual(cm.quality_flag(cm.V(0.30), None), "NA")

    def test_a2_rented_24_7_column(self):
        # synthetic: 2 USD/GPU-h x 1.5 x 100 = 300 per hour, A1 0.5 per task, u_cap 0.5
        lb = cm.a2_required_tasks_per_s(2.0, 1.5, 100.0, 0.5)               # matched to load: 1/6 tasks/s
        full = cm.a2_required_tasks_per_s(2.0, 1.5, 100.0, 0.5, 0.5)        # rented 24/7: busy half the paid hours
        self.assertAlmostEqual(lb, 1 / 6)
        self.assertAlmostEqual(full, 1 / 3)
        self.assertAlmostEqual(full * 0.5, lb)                               # lower bound = 24/7 value x u_cap
        # same shape as B: paid 730 h, useful work in u_cap of them -> cost per task equals A1 at that throughput
        self.assertAlmostEqual(300.0 * 730 / (full * 3600 * 730 * 0.5), 0.5)
        v = cm.a2_required_tasks_per_s(cm.V(2.0), cm.V(1.5), cm.V(100.0), cm.V(0.5), cm.V(None, ("synthetic:u_cap",)))
        self.assertFalse(v.ok)
        self.assertIn("synthetic:u_cap", v.miss)


class TestThinkFilter(unittest.TestCase):
    def test_think_false_only_band_low_and_candidates(self):
        # synthetic C items: the thinking run has the best pass rate (0.9); the best thinking-off run has 0.6
        def c_item(model, think, p):
            return {"option": "C", "model": model, "think": think, "task": "tX", "language": "bn",
                    "kd": {"pass": {"base": cm.V(p, (), ("DERIVED",))}}}
        items = [c_item("m1", False, 0.6), c_item("m2", True, 0.9), c_item("m3", False, 0.4)]
        with_think = cm.best_local_pass(items)[("tX", "bn")]
        think_off = cm.best_local_pass([it for it in items if not it["think"]])[("tX", "bn")]
        self.assertAlmostEqual(with_think[0].v, 0.9)
        self.assertEqual(think_off[1], "m1")
        self.assertAlmostEqual(think_off[0].v, 0.6)
        # A1 band_low is re-based on the thinking-off best; an A1 item without a band (published score) is untouched
        a1 = {"option": "A1", "task": "tX", "language": "bn", "pass_low": with_think[0], "pass_low_model": "m2"}
        a1_new = cm._a1_band_low_from(a1, {("tX", "bn"): think_off})
        self.assertAlmostEqual(a1_new["pass_low"].v, 0.6)
        self.assertEqual(a1_new["pass_low_model"], "m1")
        self.assertAlmostEqual(a1["pass_low"].v, 0.9)                     # the engine's own item is not modified
        published = {"option": "A1", "task": "tX", "language": "bn", "pass_low": None}
        self.assertIs(cm._a1_band_low_from(published, {("tX", "bn"): think_off}), published)
        gone = cm._a1_band_low_from(a1, {})                               # no thinking-off local run: NA, traced
        self.assertFalse(gone["pass_low"].ok)
        self.assertTrue(any("think=false" in k for k in gone["pass_low"].miss))
        self.assertEqual(cm.THINK_BASES[0], "think_false_only")          # main case


class TestFeasibilityWinner(unittest.TestCase):
    def test_cheapest_and_residency(self):
        e = frozenset()
        vals = {"A1_cheapest": (1.0, e), "A1_bls": (2.0, e), "C_base": (3.0, e), "C_low": (None, frozenset({"code:no_config"}))}
        self.assertEqual(fm.pick_winner(vals, fm.OPTS)[:2], ("A1_cheapest", 1.0))
        self.assertEqual(fm.pick_winner(vals, fm.C_OPTS)[:2], ("C_base", 3.0))   # no_config option left out

    def test_unknown_option_makes_cell_na(self):
        vals = {"A1_cheapest": (1.0, frozenset()), "A1_bls": (None, frozenset({"synthetic:price"})),
                "C_base": (3.0, frozenset()), "C_low": (4.0, frozenset())}
        w, v, m = fm.pick_winner(vals, fm.OPTS)
        self.assertEqual((w, v), ("NA", None))
        self.assertEqual(m, {"synthetic:price"})
        self.assertEqual(fm.pick_winner(vals, fm.C_OPTS)[0], "C_base")           # residency: A1 not considered


if __name__ == "__main__":
    unittest.main(verbosity=2)
