"""Unit tests for the Bangladesh task set (t4b, t6b, t7-t13) and the T3 re-scoring metrics.

ALL STRINGS BELOW ARE SYNTHETIC test inputs. No dataset rows, cache files or raw logs are read.

  python tests/test_new_tasks.py        (plain unittest; pytest not required)
"""
import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import metrics as M  # noqa: E402
import prompts as P  # noqa: E402


class TestChrF(unittest.TestCase):
    def test_identical_and_empty(self):
        self.assertAlmostEqual(M.chrf("abc def", "abc def"), 100.0)
        self.assertEqual(M.chrf("", "abc"), 0.0)
        self.assertIsNone(M.chrf("abc", ""))

    def test_hand_computed(self):
        # order 1: hyp a:2 b:1, ref a:1 b:2 -> match 2, P=R=2/3; order 2: hyp {aa,ab}, ref {ab,bb} -> P=R=1/2
        # avg P = avg R = 7/12 -> F = 7/12 for any beta
        self.assertAlmostEqual(M.chrf("aab", "abb", char_order=2), 100 * 7 / 12, places=6)
        self.assertAlmostEqual(M.chrf("aab", "abb", char_order=1), 100 * 2 / 3, places=6)

    def test_whitespace_and_nfc(self):
        self.assertAlmostEqual(M.chrf("a b", "ab"), 100.0)
        composed = unicodedata.normalize("NFC", "কো")
        decomposed = unicodedata.normalize("NFD", "কো")
        self.assertNotEqual(composed, decomposed)
        self.assertAlmostEqual(M.chrf(decomposed, composed), 100.0)

    def test_beta_weights_recall(self):
        # hyp is a strict prefix of ref: precision 1, recall < 1; beta=2 weights recall, so F2 < F1
        f2 = M.chrf("abcd", "abcdefgh", beta=2.0)
        f1 = M.chrf("abcd", "abcdefgh", beta=1.0)
        self.assertLess(f2, f1)


class TestRougeLWhitespace(unittest.TestCase):
    def test_identical_and_punctuation(self):
        self.assertAlmostEqual(M.rouge_l_ws("the cat sat", "The cat sat."), 1.0)
        self.assertAlmostEqual(M.rouge_l_ws("বাংলা ভাষা", "বাংলা ভাষা।"), 1.0)  # dari is punctuation

    def test_lcs_value_and_fallback_agree(self):
        # LCS(a b c d, a c d e) = 3 -> P = R = 3/4
        self.assertAlmostEqual(M.rouge_l_ws("a b c d", "a c d e"), 0.75)
        self.assertEqual(M._lcs_len("a b c d".split(), "a c d e".split()), 3)

    def test_empty(self):
        self.assertIsNone(M.rouge_l_ws("abc", "  ।  "))
        self.assertEqual(M.rouge_l_ws("", "abc"), 0.0)

    def test_bangla_tokens_not_dropped(self):
        # rouge_score's default tokenizer drops non-ASCII; the whitespace tokenizer must keep Bangla words
        self.assertEqual(M.ws_tokens("আমি বাংলায় গান গাই"), ["আমি", "বাংলায়", "গান", "গাই"])


class TestKeyValue(unittest.TestCase):
    def test_token_f1_and_em(self):
        self.assertAlmostEqual(M.token_f1("ক খ", "ক খ"), 1.0)
        self.assertAlmostEqual(M.token_f1("ক", "ক খ"), 2 * 1.0 * 0.5 / 1.5)
        self.assertEqual(M.exact_match("১২৩", "123"), 1)  # Bangla digits normalised
        self.assertEqual(M.exact_match("abc.", "ABC"), 1)
        self.assertEqual(M.exact_match("abc d", "abc"), 0)
        self.assertIsNone(M.token_f1("x", ""))

    def test_score_t8(self):
        r = M.score_t8('{"value": "ক খ"}', "ক খ")
        self.assertEqual((r["score"], r["score2"], r["json_valid"], r["parse_fail"]), (1.0, 1, 1, 0))
        r = M.score_t8("ক খ", "ক খ")  # plain text fallback
        self.assertEqual((r["score"], r["json_valid"], r["parse_fail"]), (1.0, 0, 0))
        r = M.score_t8("", "ক খ")
        self.assertEqual((r["score"], r["parse_fail"]), (0.0, 1))
        r = M.score_t8('{"other": "x"}', "ক খ")
        self.assertEqual(r["parse_fail"], 1)


class TestMacro(unittest.TestCase):
    def test_macro_f1(self):
        # class a: tp1 fp1 fn0 -> 2/3 ; class b: tp1 fp0 fn2 -> 1/2
        self.assertAlmostEqual(M.macro_f1(["a", "a", "b", None], ["a", "b", "b", "b"]), (2 / 3 + 0.5) / 2)
        self.assertAlmostEqual(M.macro_f1(["x", "y"], ["x", "y"]), 1.0)
        self.assertIsNone(M.macro_f1([], []))

    def test_macro_recall(self):
        self.assertAlmostEqual(M.macro_recall(["a", "a", "b", None], ["a", "b", "b", "b"]), (1.0 + 1 / 3) / 2)


class TestLabelParsers(unittest.TestCase):
    LABELS = ["fund_transfer", "fund_status", "greeting"]

    def test_json_and_text(self):
        self.assertEqual(M.parse_label('{"intent": "fund_transfer"}', "intent", self.LABELS), ("fund_transfer", 1))
        self.assertEqual(M.parse_label('{"intent": "Fund Transfer"}', "intent", self.LABELS)[0], "fund_transfer")
        self.assertEqual(M.parse_label("The intent is fund transfer.", "intent", self.LABELS)[0], "fund_transfer")
        self.assertEqual(M.parse_label("```json\n{\"intent\": \"greeting\"}\n```", "intent", self.LABELS)[0],
                         "greeting")
        self.assertIsNone(M.parse_label("no idea", "intent", self.LABELS)[0])

    def test_earliest_wins_and_synonyms(self):
        self.assertEqual(M.parse_label("greeting, not fund_status", "intent", self.LABELS)[0], "greeting")
        self.assertEqual(M.parse_label('{"sentiment": "নেতিবাচক"}', "sentiment", P.T10_POLARITIES,
                                       M.T10_SYNONYMS)[0], "negative")

    def test_score_label(self):
        r = M.score_label('{"sentiment": "Positive"}', "positive", "sentiment", P.T10_POLARITIES)
        self.assertEqual((r["score"], r["parse_fail"], r["pred_label"]), (1, 0, "positive"))
        r = M.score_label("", "positive", "sentiment", P.T10_POLARITIES)
        self.assertEqual((r["score"], r["parse_fail"]), (0, 1))

    def test_fabric_classes(self):
        syn = {bn: en for en, bn in P.T6B_CLASSES_BN.items()}
        self.assertEqual(M.parse_label('{"fault_type": "oil spot", "location": "x"}', "fault_type",
                                       P.T6B_CLASSES, syn)[0], "Oil Spot")
        self.assertEqual(M.parse_label("ছিদ্র দেখা যাচ্ছে", "fault_type", P.T6B_CLASSES, syn)[0], "Hole")


class TestOptionParsers(unittest.TestCase):
    def test_t11_bangla_letters(self):
        self.assertEqual(M.score_t11('{"answer": "খ"}', "খ")["score"], 1)
        self.assertEqual(M.score_t11("সঠিক উত্তর: গ", "গ")["pred_label"], "গ")
        self.assertEqual(M.score_t11('{"answer": "B"}', "খ")["pred_label"], "খ")  # position mapping
        self.assertEqual(M.score_t11("ঘ) কোনোটিই নয়", "ঘ")["score"], 1)
        r = M.score_t11("", "ক")
        self.assertEqual((r["score"], r["parse_fail"]), (0, 1))

    def test_t13_latin_letters(self):
        self.assertEqual(M.score_t13('{"answer": "C"}', "C")["score"], 1)
        self.assertEqual(M.score_t13("The answer is D", "D")["pred_label"], "D")
        self.assertEqual(M.score_t13('{"answer": "গ"}', "C")["pred_label"], "C")
        self.assertEqual(M.score_t13('{"answer": "২"}', "B")["pred_label"], "B")  # 1-based Bangla digit
        self.assertIsNone(M.score_t13("answer: according to the text", "A")["pred_label"])


class TestTextCleaning(unittest.TestCase):
    def test_translation(self):
        self.assertEqual(M.clean_translation('Translation: "Hello  world"'), "Hello world")
        self.assertEqual(M.clean_translation("অনুবাদ: ক খ"), "ক খ")
        self.assertEqual(M.clean_translation("```\nabc\n```"), "abc")
        r = M.score_t12("abc", "abc")
        self.assertEqual((round(r["score"], 6), r["parse_fail"]), (100.0, 0))
        self.assertEqual(M.score_t12("", "abc")["parse_fail"], 1)

    def test_ocr(self):
        r = M.score_ocr("```\nক খ\n```", "ক খ")
        self.assertEqual((r["score"], r["score2"], r["parse_fail"]), (0.0, 0.0, 0))
        self.assertEqual(M.score_ocr("", "ক")["parse_fail"], 1)
        self.assertTrue(M.has_bengali("abc ক"))
        self.assertFalse(M.has_bengali("ami valo achi"))


class TestPrompts(unittest.TestCase):
    def test_render_all_new_tasks(self):
        rows = {"t4b": {"image_path": "x.png"}, "t7": {"image_path": "x.png"}, "t6b": {"image_path": "x.jpg"},
                "t8": {"image_path": "x.jpg", "key": "নাম"}, "t9": {"text": "synthetic message"},
                "t10": {"text": "synthetic comment"}, "t11": {"question": "q", "options": ["1", "2", "3", "4"]},
                "t12": {"text": "synthetic sentence"}, "t13": {"question": "q", "options": ["1", "2", "3", "4"]}}
        for t, row in rows.items():
            for lang in P.TASK_LANGS[t]:
                out = P.render(t, lang, row)
                self.assertTrue(out["text"])
                self.assertIn("{", P.template_only(t, lang) + "{")  # template_only renders without KeyError
        self.assertTrue(all(lab in P.render("t9", "bn", rows["t9"])["text"] for lab in P.T9_INTENTS))
        self.assertEqual(P.T9_SCHEMA["properties"]["intent"]["enum"], P.T9_INTENTS)
        self.assertIn("নাম", P.render("t8", "bn", rows["t8"])["text"])
        self.assertEqual(P.render("t4b", "bn", rows["t4b"], {"ocr_prompt": "Text Recognition:"})["text"],
                         "Text Recognition:")


class TestSamplingHelpers(unittest.TestCase):
    def test_round_robin_prefix_stable(self):
        import load_public_datasets as L

        g = [[1, 2, 3], [4], [5, 6]]
        self.assertEqual(L._round_robin(g, 4), [1, 4, 5, 2])
        self.assertEqual(L._round_robin(g, 6)[:4], L._round_robin(g, 4))
        self.assertEqual(L._round_robin(g, 99), [1, 4, 5, 2, 6, 3])

    def test_yolo_names(self):
        import load_public_datasets as L

        txt = "test: test\n\nnames:\n  0: Alpha\n  1: Beta two\n\n['Beta two', 'Alpha']\n0:1\n1:0\n"
        self.assertEqual(L._yolo_names(txt), ["Alpha", "Beta two"])


class TestRunTasksPlumbing(unittest.TestCase):
    CFG = {"sample_size": 16, "max_sample_size": 30, "anchor_sample_size": 60, "anchor_max_sample_size": 150,
           "think_sample_size": 4, "anchor_think_sample_size": 12, "seed": 42, "t3_multi_passage_samples": 10,
           "datasets": {"t1": {"sample_size": 4, "lang_sample_size": {"bn_latn": 2}, "num_ctx": 4096},
                        "t2": {"num_ctx": 2048}, "t3": {"num_ctx": 8192}, "t4": {"num_ctx": 8192},
                        "t5": {"num_ctx": 8192}, "t6": {"num_ctx": 8192},
                        "t9": {"models": ["txt", "vis"], "think": False, "num_ctx": 4096},
                        "t7": {"models": ["vis", "ocr"], "think": False, "num_ctx": 8192},
                        "t8": {"models": ["vis", "ocr", "txt"], "sample_size": 99, "num_ctx": 8192}}}

    def test_applicable_and_think(self):
        import run_tasks as R

        txt = {"key": "txt", "modality": "text", "think_l3": "auto", "caps_known": False}
        vis = {"key": "vis", "modality": "vision", "think_l3": [False, True], "caps_known": False}
        ocr = {"key": "ocr", "modality": "ocr", "caps_known": False}
        self.assertEqual(R.applicable_tasks(self.CFG, txt), ["t1", "t2", "t3", "t9"])  # never image tasks
        self.assertEqual(R.applicable_tasks(self.CFG, ocr), ["t4", "t7"])  # t8 is not plain transcription
        self.assertIn("t8", R.applicable_tasks(self.CFG, vis))
        self.assertEqual(R.task_think(self.CFG, "t9", vis), [False])
        self.assertEqual(R.task_think(self.CFG, "t1", vis), [False, True])

    def test_sample_sizes_and_t1_items(self):
        import bench_common as B
        import run_tasks as R

        self.assertEqual(B.task_n(self.CFG, "t1"), 4)
        self.assertEqual(B.lang_n(self.CFG, "t1", "bn_latn"), 2)
        self.assertEqual(B.task_n(self.CFG, "t8"), 30)  # clamped to max_sample_size
        self.assertEqual(B.task_n(self.CFG, "t3"), 16)
        rows = [{"sample_id": f"s{i}", "gold": 1, **{l: {"passage": "p", "question": "q", "options": ["a"] * 4}
                                                       for l in ("en", "bn", "bn_latn")}} for i in range(6)]
        items = R.build_items(self.CFG, "t1", rows, smoke=False)
        langs = [it["language"] for it in items]
        self.assertEqual((langs.count("en"), langs.count("bn"), langs.count("bn_latn")), (4, 4, 2))
        self.assertEqual({it["sample_id"] for it in items if it["language"] == "bn_latn"}, {"s0", "s1"})
        think = R.build_items(self.CFG, "t1", rows, smoke=False, think=True)
        self.assertEqual(len(think), 4 * 3 - 2)  # min(4, think_sample_size) rows; bn_latn still capped at 2

    def test_t12_items_both_directions(self):
        import run_tasks as R

        cfg = dict(self.CFG, datasets=dict(self.CFG["datasets"], t12={"sample_size": 2}))
        rows = [{"sample_id": "line1", "en": "E1", "bn": "B1"}, {"sample_id": "line2", "en": "E2", "bn": "B2"},
                {"sample_id": "line3", "en": "E3", "bn": "B3"}]
        items = R.build_items(cfg, "t12", rows, smoke=False)
        self.assertEqual(len(items), 4)
        e2b = next(it for it in items if it["sample_id"] == "line1" and it["language"] == "en2bn")
        self.assertEqual((e2b["row"]["text"], e2b["reference"]), ("E1", "B1"))
        b2e = next(it for it in items if it["sample_id"] == "line1" and it["language"] == "bn2en")
        self.assertEqual((b2e["row"]["text"], b2e["reference"]), ("B1", "E1"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
