"""Unit tests for cost_model_4opt.py.

ALL NUMBERS BELOW ARE SYNTHETIC test values chosen for easy arithmetic. They are not prices, rates or measurements,
are never written to results/, and must not be quoted anywhere.

  python tests/test_cost_model_4opt.py        (plain unittest; pytest not required)
"""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cost_model_4opt as cm  # noqa: E402  (import has no side effects: main() is guarded)


class TestDepreciation(unittest.TestCase):
    def test_straight_line(self):
        # synthetic: capex 120000, 10% salvage, 3 years -> 120000 * 0.9 / 36 = 3000 per month
        self.assertAlmostEqual(cm.straight_line_monthly(120000.0, 3, 0.10), 3000.0)
        self.assertAlmostEqual(cm.straight_line_monthly(60000.0, 5), 1000.0)

    def test_annuity(self):
        # synthetic: capex 100000, 12%/yr, 36 months -> 100000 * 0.01 / (1 - 1.01^-36)
        expected = 100000.0 * 0.01 / (1 - 1.01 ** -36)
        self.assertAlmostEqual(cm.annuity_monthly(100000.0, 3, 0.12), expected, places=6)
        self.assertAlmostEqual(expected, 3321.43, places=1)
        # annuity exceeds straight line when r > 0 and tends to it as r -> 0
        self.assertGreater(cm.annuity_monthly(100000.0, 3, 0.12), cm.straight_line_monthly(100000.0, 3))
        self.assertAlmostEqual(cm.annuity_monthly(100000.0, 3, 1e-9), cm.straight_line_monthly(100000.0, 3), places=3)

    def test_annuity_with_salvage(self):
        # salvage reduces the charge by its present value
        r, n = 0.12 / 12, 36
        exp = (100000.0 - 20000.0 / (1 + r) ** n) * r / (1 - (1 + r) ** -n)
        self.assertAlmostEqual(cm.annuity_monthly(100000.0, 3, 0.12, 0.20), exp, places=6)

    def test_v_propagation_in_depreciation(self):
        capex = cm.V(None, ("synthetic:capex",))
        out = cm.straight_line_monthly(capex, cm.V(3.0), cm.V(0.0))
        self.assertFalse(out.ok)
        self.assertEqual(out.miss, frozenset({"synthetic:capex"}))
        ok = cm.straight_line_monthly(cm.V(36000.0, (), ("EXAMPLE",)), cm.V(3.0, (), ("ASSUMPTION",)), cm.V(0.0))
        self.assertAlmostEqual(ok.v, 1000.0)
        self.assertEqual(cm.weakest(ok.st), "EXAMPLE")


class TestCapacityAndCrossover(unittest.TestCase):
    def test_capacity_and_boxes(self):
        # synthetic: 2 s per task, utilisation cap 0.7 -> 3600 * 730 * 0.7 / 2 = 919800 tasks per month per box
        cap = cm.capacity_per_month(2.0, 0.7)
        self.assertAlmostEqual(cap, 919800.0)
        self.assertEqual(cm.boxes_needed(2_000_000, cap), 3)
        self.assertEqual(cm.boxes_needed(919800, cap), 1)
        self.assertEqual(cm.boxes_needed(919801, cap), 2)

    def test_finish_boxes_step_costs(self):
        core = {"option": "C", "cap": cm.V(100.0), "f_box": cm.V(50.0), "f_site": cm.V(10.0), "c_var": cm.V(1.0),
                "pass_": cm.V(0.5), "tokens": cm.V(10.0), "energy_cost": cm.V(2.0), "text_only": None}
        fin = cm.finish(core, cm.V(250.0))  # 3 boxes
        self.assertEqual(fin["boxes"].v, 3.0)
        self.assertAlmostEqual(fin["total"].v, 3 * 50 + 10 + 250 * 1.0)
        self.assertAlmostEqual(fin["cpt"].v, 410.0 / 250.0)
        self.assertAlmostEqual(fin["cps"].v, 410.0 / 250.0 / 0.5)
        full = cm.finish(core, None)  # full load = one box at capacity
        self.assertEqual(full["boxes"].v, 1.0)
        self.assertAlmostEqual(full["cpt"].v, (50 + 10 + 100) / 100)

    def test_crossover(self):
        # synthetic: i has fixed 1000/month and 1 per task; j has 0 fixed and 3 per task -> Q* = 500
        self.assertAlmostEqual(cm.crossover_volume(1000.0, 1.0, 0.0, 3.0), 500.0)
        self.assertLess(cm.crossover_volume(1000.0, 3.0, 0.0, 1.0), 0)  # i dearer on both counts: no valid crossover
        self.assertIsNone(cm.crossover_volume(1000.0, 2.0, 0.0, 2.0))   # parallel lines

    def test_npv_sanity(self):
        # zero tax and zero discount: NPV = -capex + years * saving + salvage
        npv = cm.npv_with_tax_shield([(1000.0, 0.25)], 400.0, 0.0, 0.0, 3, 0.1)
        self.assertAlmostEqual(npv, -1000 + 3 * 400 + 100)
        # with tax, the WDV shield adds t * sum(depreciation)
        npv_t = cm.npv_with_tax_shield([(1000.0, 0.25)], 400.0, 0.3, 0.0, 2, 0.0)
        dep = 250.0 + 187.5
        self.assertAlmostEqual(npv_t, -1000 + 2 * 400 * 0.7 + 0.3 * dep)


class TestA1AndFeasibility(unittest.TestCase):
    def test_a1_cost(self):
        # synthetic: 1000 in, 500 out, 2 / 8 USD per 1M, FX 100, gamma 1.1 -> 0.006 USD -> 0.66 BDT
        self.assertAlmostEqual(cm.a1_cost_per_task_bdt(1000, 500, 2.0, 8.0, 100.0, 1.1), 0.66)
        # thinking billed as output: multiplier 3 on T_out
        self.assertAlmostEqual(cm.a1_cost_per_task_bdt(1000, 500, 2.0, 8.0, 100.0, 1.0, think_multiplier=3.0),
                               (2000 + 12000) / 1e6 * 100)

    def test_a1_null_price_is_traced(self):
        p_in = cm.V(None, ("synthetic:api_prices.p_in",))
        out = cm.a1_cost_per_task_bdt(cm.V(1000.0), cm.V(500.0), p_in, cm.V(8.0), cm.V(100.0), cm.V(1.0))
        self.assertFalse(out.ok)
        self.assertIn("synthetic:api_prices.p_in", out.miss)

    def test_quality_feasibility(self):
        self.assertFalse(cm.quality_feasible(0.80, 0.90))   # below threshold: infeasible regardless of cost
        self.assertTrue(cm.quality_feasible(0.95, 0.90))
        self.assertTrue(cm.quality_feasible(0.90, 0.90))
        self.assertIsNone(cm.quality_feasible(None, 0.90))
        self.assertIsNone(cm.quality_feasible(0.95, None))
        self.assertFalse(cm.tv_and(cm.quality_feasible(0.5, 0.9), True))

    def test_residency_filter(self):
        self.assertFalse(cm.residency_feasible("A1", True))
        self.assertFalse(cm.residency_feasible("A2", True))
        self.assertTrue(cm.residency_feasible("B", True))
        self.assertTrue(cm.residency_feasible("C", True))
        self.assertTrue(cm.residency_feasible("A1", False))
        self.assertIsNone(cm.residency_feasible("A2", None))

    def test_t_blended_alpha_zero_needs_no_generator(self):
        g = {"diesel": cm.V(None, ("synthetic:diesel",)), "sfc": cm.V(None, ("synthetic:sfc",)),
             "om": cm.V(None, ("synthetic:om",))}
        sc = cm.Scen(tariff_category="x", tariff=cm.V(10.0), alpha=cm.V(0.0))
        self.assertAlmostEqual(cm.t_blended(g, sc).v, 10.0)
        sc2 = cm.Scen(tariff_category="x", tariff=cm.V(10.0), alpha=cm.V(0.2))
        out = cm.t_blended(g, sc2)
        self.assertFalse(out.ok)
        self.assertTrue({"synthetic:sfc", "synthetic:om"} <= out.miss)
        g3 = {"diesel": cm.V(100.0), "sfc": cm.V(0.3), "om": cm.V(5.0)}  # generator cost 35 per kWh
        self.assertAlmostEqual(cm.t_blended(g3, sc2).v, 0.8 * 10 + 0.2 * 35)

    def test_gamma_components(self):
        def b(x):
            return (x, "synthetic:bool")
        g = {"friction": {"reverse_charge_vat_rate": cm.V(0.1), "withholding_rate_nonresident": cm.V(0.2),
                          "bank_fx_spread": cm.V(0.01), "card_fee": cm.V(0.02),
                          "vat_reclaimable_if_registered": b(True), "payer_grosses_up_withholding": b(True)}}
        reg = cm.gamma_components(g, True).v
        notreg = cm.gamma_components(g, False).v
        self.assertAlmostEqual(reg, 1.01 * 1.02 / 0.8)
        self.assertAlmostEqual(notreg, 1.01 * 1.02 * 1.1 / 0.8)
        self.assertFalse(cm.gamma_components(g, None, "synthetic:vat_registered").ok)


class TestPassRulesAndTiming(unittest.TestCase):
    def test_parse_and_apply_rules(self):
        self.assertIsNone(cm.parse_rule("none"))
        self.assertIsNone(cm.parse_rule(""))
        self.assertEqual(cm.parse_rule("correct"), ("correct", None, None))
        self.assertEqual(cm.parse_rule("cer<=0.10"), ("cer", "<=", 0.10))
        self.assertEqual(cm.parse_rule("field_f1>=0.80"), ("field_f1", ">=", 0.80))
        with self.assertRaises(ValueError):
            cm.parse_rule("cer about 0.1")
        # synthetic item scores
        self.assertTrue(cm.item_success(cm.parse_rule("correct"), 1.0))
        self.assertFalse(cm.item_success(cm.parse_rule("correct"), 0.0))
        self.assertTrue(cm.item_success(cm.parse_rule("cer<=0.10"), 0.10))
        self.assertFalse(cm.item_success(cm.parse_rule("cer<=0.10"), 0.11))
        self.assertTrue(cm.item_success(cm.parse_rule("field_f1>=0.80"), 0.80))
        self.assertFalse(cm.item_success(cm.parse_rule("field_f1>=0.80"), 0.79))

    def test_rule_variants(self):
        ocr = {"success_rule": "cer<=0.10", "success_sensitivity": "0.05;0.20"}
        self.assertEqual(cm.rule_variants(ocr), [("base", "cer<=0.10"), ("sens1", "cer<=0.05"), ("sens2", "cer<=0.20")])
        self.assertEqual(cm.rule_variants({"success_rule": "correct", "success_sensitivity": ""}), [("base", "correct")])
        self.assertEqual(cm.rule_variants({"success_rule": "none", "success_sensitivity": ""}), [])

    def test_pass_rate_from_synthetic_items(self):
        scores = [0.02, 0.08, 0.10, 0.15, 0.40]  # synthetic CERs
        rule = cm.parse_rule("cer<=0.10")
        self.assertAlmostEqual(sum(cm.item_success(rule, s) for s in scores) / len(scores), 3 / 5)

    def test_seconds_per_task(self):
        # synthetic: 1000 prompt tokens at 2000 tok/s + 100 output tokens at 50 tok/s + 0.1 s overhead = 2.6 s
        self.assertAlmostEqual(cm.seconds_per_task(1000, 100, 2000.0, 50.0, 0.1), 2.6)
        self.assertAlmostEqual(cm.capacity_per_month(cm.seconds_per_task(1000, 100, 2000.0, 50.0, 0.1), 0.7),
                               3600 * 730 * 0.7 / 2.6)
        v = cm.seconds_per_task(cm.V(1000.0), cm.V(100.0), cm.V(2000.0), cm.V(50.0), cm.V(None, ("code:x",)))
        self.assertFalse(v.ok)
        self.assertIn("code:x", v.miss)

    def test_energy_floor(self):
        # synthetic: c0 = -16.9 J with 2 output tokens gives a negative fit; floor = 25 W x 0.5 s = 12.5 J
        fit = -16.9 + 0.05 * 100 + 2.0 * 2
        e, binds = cm.energy_floor(fit, 25.0 * 0.5)
        self.assertTrue(binds)
        self.assertAlmostEqual(e, 12.5)
        e2, binds2 = cm.energy_floor(300.0, 12.5)   # normal case: fit above idle draw
        self.assertFalse(binds2)
        self.assertAlmostEqual(e2, 300.0)
        ev, bv = cm.energy_floor(cm.V(fit), cm.V(25.0) * cm.V(0.5))
        self.assertTrue(bv)
        self.assertAlmostEqual(ev.v, 12.5)
        en, bn = cm.energy_floor(cm.V(fit), cm.V(None, ("code:l2_wait",)))  # unknown floor -> unknown energy
        self.assertFalse(en.ok)
        self.assertIn("code:l2_wait", en.miss)

    def test_codes(self):
        tr = cm.Tracer()
        tr.row("f.csv", "C", {"a": cm.V(None, ("inputs/x.yaml:k2",)), "b": cm.V(None, ("code:no_item_pass_rule",)),
                              "c": cm.V(None, ("inputs/x.yaml:k1",))})
        codes = tr.codes()
        self.assertEqual(codes["inputs/x.yaml:k1"], "M1")
        self.assertEqual(codes["inputs/x.yaml:k2"], "M2")
        self.assertEqual(codes["code:no_item_pass_rule"], "no_item_pass_rule")


class TestQualityAndLabels(unittest.TestCase):
    def test_macro_f1(self):
        # synthetic labels: class a: tp 2, fn 1 -> F1 0.8 ; class b: tp 1, fp 1 -> F1 2/3 ; missing pred counts as error
        pairs = [("a", "a"), ("a", "a"), (None, "a"), ("b", "b"), ("b", "a") if False else ("b", "c"), ("c", "c")]
        # a: tp2 fn1 fp0 -> 0.8 ; b: tp1 fp1 fn0 -> 2/3 ; c: tp1 fn1 fp0 -> 2/3
        self.assertAlmostEqual(cm.macro_f1(pairs), (0.8 + 2 / 3 + 2 / 3) / 3)
        self.assertIsNone(cm.macro_f1([("a", None), ("b", "")]))
        self.assertAlmostEqual(cm.macro_f1([("x", "x"), ("y", "y")]), 1.0)

    def test_pick_quality_rows(self):
        import pandas as pd
        tq = pd.DataFrame([
            {"model": "m", "task": "t3", "subgroup": "all", "language": "en", "think": False, "metric": "rougeL_en", "mean": 0.2},
            {"model": "m", "task": "t3", "subgroup": "all", "language": "en", "think": False, "metric": "rougeL_ws_en", "mean": 0.3},
            {"model": "m", "task": "t3", "subgroup": "all", "language": "en", "think": False, "metric": "chrf_en", "mean": 45.0},
            {"model": "m", "task": "t2", "subgroup": "all", "language": "bn", "think": False, "metric": "accuracy", "mean": 0.5}])
        treg = {"t3": {"quality_metric": "rougeL_ws;rougeL", "quality_metric_2": "chrf"},
                "t2": {"quality_metric": "accuracy", "quality_metric_2": ""}}
        picked, st = cm.pick_quality_rows(tq, treg)
        self.assertEqual(len(picked), 2)
        self.assertEqual(st["multi_metric_keys"], 1)
        self.assertEqual(st["ambiguous_keys"], 0)
        main, second = [p for p in picked if p[0]["task"] == "t3"][0]
        self.assertEqual(main["metric"], "rougeL_ws_en")
        self.assertEqual(second["metric"], "chrf_en")

    def test_engine_smoke_on_synthetic_summaries(self):
        """Real loader and row builder on synthetic in-memory summary tables (nothing is written)."""
        import pandas as pd
        fake = {
            "task_quality.csv": pd.DataFrame([
                {"model": "m1", "task": "t3", "language": "en", "think": False, "subgroup": "all", "metric": m, "n": 10,
                 "mean": v, "mean_eval_count": 40.0, "mean_prompt_eval_count": 300.0, "mean_e2e_s": 9.9}
                for m, v in (("rougeL_en", 0.2), ("rougeL_ws_en", 0.3), ("chrf_en", 45.0))]
                + [{"model": "m1", "task": "t2", "language": "bn", "think": False, "subgroup": "all", "metric": "accuracy",
                    "n": 10, "mean": 0.5, "mean_eval_count": 2.0, "mean_prompt_eval_count": 50.0, "mean_e2e_s": 9.9}]),
            "energy_calibration_fits.csv": pd.DataFrame([{"model": "m1", "concurrency": 1, "fit_kind": "length_grid_ols",
                                                          "c0": -20.0, "e_pre": 0.01, "e_dec": 1.0,
                                                          "run_id": "L2-20261101T000000-x"}]),
            "model_c_parameters.csv": pd.DataFrame([{"model": "m1", "concurrency": 1, "P_idle_loaded_w": 30.0,
                                                     "prefill_tps": 2000.0, "decode_tps": 100.0, "hardware": "X"}]),
            "energy_calibration_cells.csv": pd.DataFrame([
                {"model": "m1", "task": f"L2_len_in{i}_out{o}", "concurrency": 1, "think": False,
                 "prompt_eval_count_mean": float(i), "eval_count_mean": float(o), "prefill_tps_mean": 2000.0,
                 "decode_tps_mean": 100.0, "e2e_s_mean": i / 2000 + o / 100 + 0.1} for i, o in ((256, 64), (1200, 400))]),
            "task_pass_rates.csv": pd.DataFrame([{"model": "m1", "task": "t2", "subgroup": "all", "language": "bn",
                                                  "rule_role": "base", "success_rule": "correct", "pass_rate": 0.5,
                                                  "macro_f1": None, "l3_e2e_postfix_mean_s": None}]),
        }
        ctx = cm.Ctx(cm.ROOT)                     # reads the input templates only
        ctx.res_csv = lambda name, usecols=None: fake.get(name)
        g = cm.load_globals(ctx)
        g["wait_fixed_date"] = "2026-10-31"
        treg = cm.load_task_registry(ctx)
        prs = cm.PassRates(ctx)
        items = cm.load_c_items(ctx, g, treg, prs)
        n_c = sum(1 for p in (ctx.hw.get("profiles") or {}).values() if p.get("option") == "C") or 1
        self.assertEqual(len(items), 2 * n_c)     # t3 metric rows collapsed to one key, one item per C box profile
        t3 = [i for i in items if i["task"] == "t3"][0]
        self.assertEqual(t3["metric"], "rougeL_ws_en")
        self.assertAlmostEqual(t3["kd"]["quality2"].v, 45.0)
        eng = cm.Engine(ctx, g, cm.build_cobases(g), cm.build_variants(ctx, g, treg))
        rows = cm.four_option_rows(eng, items, cm.Tracer())
        t2 = [r for r in rows if r["task"] == "t2" and r["scenario_id"] == "base"]
        self.assertTrue(t2 and all("energy_floor" in r["flags"] for r in t2))
        s = 50 / 2000 + 2 / 100 + 0.1             # synthetic seconds per task (overhead 0.1 s from the L2 residual)
        exp = 30.0 * s / 3600                     # floor binds: P_idle x s (CSV values carry 6 significant digits)
        self.assertLess(abs(float(t2[0]["energy_wh_per_task"]) / exp - 1), 1e-5)
        t3r = [r for r in rows if r["task"] == "t3" and r["scenario_id"] == "base"]
        self.assertTrue(all(r["quality_metric_2"].startswith("chrf") and float(r["quality_score_2"]) == 45.0 for r in t3r))
        self.assertTrue(all("no_item_pass_rule" in {k[5:] for k in r["missing"] if k.startswith("code:")} for r in t3r))


class TestImageTokens(unittest.TestCase):
    def test_formulas_match_provider_worked_examples(self):
        # worked examples printed in planning/web_inputs/api_image_tokens.csv (provider documentation arithmetic)
        f = cm.image_tokens
        self.assertEqual(f("anthropic_28px", 824, 739), 810)
        self.assertEqual(f("anthropic_28px", 1600, 1200), 2494)
        self.assertEqual(f("openai_patch32_x1.2", 824, 739), 749)
        self.assertEqual(f("openai_patch32_x1.2", 1024, 1024), 1229)
        self.assertEqual(f("openai_patch32_x1.2", 740, 1130), 1037)
        self.assertEqual(f("qwen_32px_plus2", 824, 739), 600)
        self.assertEqual(f("qwen_32px_plus2", 1600, 1200), 1902)
        self.assertEqual(f("qwen_32px_plus2", 448, 448), 198)
        self.assertEqual(f("gemini_fixed_1120", 448, 448), 1120)
        self.assertEqual(f("gemini_legacy_tile_768", 740, 1130), 1548)
        self.assertEqual(f("gemini_legacy_tile_768", 824, 739), 1032)
        self.assertEqual(f("gemini_legacy_tile_768", 300, 200), 258)
        self.assertIsNone(f("unknown_rule", 100, 100))

    def test_capital_charge_with_lending_rate(self):
        # synthetic: annuity used when a lending rate exists; payback-style arithmetic on V
        a = cm.annuity_monthly(cm.V(393549.0), cm.V(3.0), cm.V(0.12))
        self.assertAlmostEqual(a.v, 393549.0 * 0.01 / (1 - 1.01 ** -36), places=6)


class TestSobol(unittest.TestCase):
    def test_additive_function(self):
        # Y = 1*X1 + 2*X2 + 3*X3, X ~ U(0,1) independent: S_i = ST_i = a_i^2 / sum(a^2) = 1/14, 4/14, 9/14
        rng = np.random.default_rng(42)
        a_, b_, abs_ = cm.saltelli_matrices(2 ** 14, 3, rng)
        coef = np.array([1.0, 2.0, 3.0])
        f = lambda x: x @ coef  # noqa: E731
        res = cm.sobol_indices(f(a_), f(b_), [f(m) for m in abs_], n_boot=100, rng=np.random.default_rng(1))
        expected = coef ** 2 / np.sum(coef ** 2)
        np.testing.assert_allclose(res["S1"], expected, atol=0.03)
        np.testing.assert_allclose(res["ST"], expected, atol=0.03)
        self.assertTrue(np.all(res["S1_lo"] <= res["S1_hi"]))

    def test_inactive_parameter(self):
        rng = np.random.default_rng(7)
        a_, b_, abs_ = cm.saltelli_matrices(4096, 2, rng)
        f = lambda x: 5.0 * x[:, 0]  # noqa: E731  (X2 has no effect)
        res = cm.sobol_indices(f(a_), f(b_), [f(m) for m in abs_], n_boot=0)
        self.assertAlmostEqual(res["ST"][1], 0.0, places=6)
        self.assertAlmostEqual(res["S1"][0], 1.0, delta=0.05)

    def test_sampling_transforms(self):
        u = np.array([0.0, 0.5, 0.999999])
        np.testing.assert_allclose(cm.sample_from_u({"dist": "uniform", "params": {"low": 2, "high": 4}}, u)[:2], [2, 3])
        d = cm.sample_from_u({"dist": "discrete", "params": {"values": [3, 5, 6], "probs": [1, 1, 1]}},
                             np.array([0.1, 0.5, 0.9]))
        np.testing.assert_allclose(d, [3, 5, 6])
        self.assertTrue(cm.valid_dist({"dist": "normal", "params": {"mean": 1, "sd": 0.1}}))
        self.assertFalse(cm.valid_dist({"dist": None, "params": None}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
