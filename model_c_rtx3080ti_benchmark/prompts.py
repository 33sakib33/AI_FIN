"""Prompt templates and JSON schemas for Layer 2/3. Templates are shared with the tokenizer study so the
fixed (instruction + schema) overhead is measured on exactly what is sent.

Content placeholders are filled from sampled rows; `template_only()` renders with empty content so its
token count is the fixed overhead.
"""
from __future__ import annotations

import json

from bench_common import LANG_LABELS

T1_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "integer", "enum": [1, 2, 3, 4]}, "triage_summary": {"type": "string"}},
    "required": ["answer", "triage_summary"],
}
T5_SCHEMA = {
    "type": "object",
    "properties": {
        "menu": {"type": "array", "items": {"type": "object", "properties": {
            "nm": {"type": "string"}, "cnt": {"type": "string"}, "price": {"type": "string"}},
            "required": ["nm", "cnt", "price"]}},
        "sub_total": {"type": "object", "properties": {
            "subtotal_price": {"type": "string"}, "tax_price": {"type": "string"}}},
        "total": {"type": "object", "properties": {"total_price": {"type": "string"}}},
    },
    "required": ["menu", "sub_total", "total"],
}
T6_SCHEMA = {
    "type": "object",
    "properties": {"defect": {"type": "boolean"}, "defect_type": {"type": "string"},
                   "location": {"type": "string"}, "report": {"type": "string"}},
    "required": ["defect", "defect_type", "location", "report"],
}

T1_TEMPLATE = (
    "You are a public-service triage assistant. Read the passage and answer the multiple-choice question.\n"
    "The passage is in {lang_label}.\n"
    "Respond ONLY with JSON: {{\"answer\": <1-4>, \"triage_summary\": \"<one sentence summary of the passage, "
    "in the same language as the passage>\"}}\n\n"
    "Passage:\n{passage}\n\nQuestion: {question}\n1. {o1}\n2. {o2}\n3. {o3}\n4. {o4}\n"
)

# T2 is zero-shot, single letter. Kept deliberately close to common published MMLU harness wording.
T2_TEMPLATE = (
    "The following is a multiple choice question. Answer with only the letter (A, B, C, or D) of the correct "
    "option.\n\nQuestion: {question}\nA. {a}\nB. {b}\nC. {c}\nD. {d}\nAnswer:"
)

T3_TEMPLATE = (
    "Summarise the following {kind} in {lang_label}, in at most two sentences. Output only the summary.\n\n"
    "{text}\n"
)

T4_TEMPLATE = "Transcribe all text in this image exactly as written, preserving line breaks. Output only the text."

T5_TEMPLATE = (
    "Extract the receipt contents from this image into JSON with this exact schema: "
    + json.dumps({"menu": [{"nm": "item name", "cnt": "quantity", "price": "line price"}],
                  "sub_total": {"subtotal_price": "", "tax_price": ""}, "total": {"total_price": ""}})
    + ". Copy text and numbers exactly as printed. Use \"\" for fields that are absent. Output only JSON."
)

T6_TEMPLATE = {
    "en": ("You are a quality-control inspector in a textile/leather factory. Inspect the product surface in this "
           "image for defects (cuts, holes, stains, folds, colour changes, broken or bent threads, contamination). "
           "Return a QC report as JSON: {\"defect\": true|false, \"defect_type\": \"...\", \"location\": \"...\", "
           "\"report\": \"one sentence in English\"}. Output only JSON."),
    "bn": ("আপনি একটি টেক্সটাইল/চামড়া কারখানার মান নিয়ন্ত্রণ পরিদর্শক। এই ছবির পণ্যের পৃষ্ঠে কোনো ত্রুটি "
           "(কাটা, ছিদ্র, দাগ, ভাঁজ, রঙের পরিবর্তন, ছেঁড়া বা বাঁকা সুতা, ময়লা) আছে কিনা পরীক্ষা করুন। "
           "JSON আকারে একটি মান নিয়ন্ত্রণ প্রতিবেদন দিন: {\"defect\": true|false, \"defect_type\": \"...\", "
           "\"location\": \"...\", \"report\": \"বাংলায় এক বাক্যে\"}। শুধু JSON দিন।"),
}

L2_TEMPLATE = "[{nonce}] Continue the following text in the same language. Write as much as you can.\n\n{text}"

# ---------------------------------------------------------------------------------------------------------------
# Bangladesh task set (1 Nov 2026). Instructions are in the task language (bn -> Bangla; en -> English). Banglish
# (bl) strata use English instructions (romanised Bangla has no standard instruction register; T1 bn_latn does the
# same). OCR prompts stay in English like T4 (comparability; glm-ocr uses its fixed "Text Recognition:" prompt) and
# state the expected script. Label tasks use a JSON schema with an enum (`format`), as T1 does.
# ---------------------------------------------------------------------------------------------------------------
T9_INTENTS = ["account_issue", "account_opening", "agent_request", "balance_inquiry", "branch_atm_info", "card_issue",
              "charges_fees", "complaint", "fund_transfer", "goodbye", "greeting", "loan_inquiry", "login_issue",
              "out_of_scope", "thanks", "transaction_failed", "transaction_history"]   # Badhon/BankChatIntent (17)
T10_POLARITIES = ["positive", "negative", "neutral"]
T6B_CLASSES = ["Miss loop", "Needle mark", "Setup", "Oil Spot", "Hole", "Contamination", "Yarn missing"]  # data.yml 0-6
T6B_CLASSES_BN = {"Miss loop": "লুপ বাদ পড়া", "Needle mark": "সুঁইয়ের দাগ", "Setup": "সেটআপ ত্রুটি",
                  "Oil Spot": "তেলের দাগ", "Hole": "ছিদ্র", "Contamination": "ময়লা/দূষণ", "Yarn missing": "সুতা বাদ পড়া"}
BN_OPTION_LETTERS = ["ক", "খ", "গ", "ঘ"]


def _enum_schema(key: str, values: list[str], extra: dict | None = None) -> dict:
    props = {key: {"type": "string", "enum": list(values)}}
    props.update(extra or {})
    return {"type": "object", "properties": props, "required": list(props)}


T6B_SCHEMA = _enum_schema("fault_type", T6B_CLASSES, {"location": {"type": "string"}})
T8_SCHEMA = {"type": "object", "properties": {"value": {"type": "string"}}, "required": ["value"]}
T9_SCHEMA = _enum_schema("intent", T9_INTENTS)
T10_SCHEMA = _enum_schema("sentiment", T10_POLARITIES)
T11_SCHEMA = _enum_schema("answer", BN_OPTION_LETTERS)
T13_SCHEMA = _enum_schema("answer", ["A", "B", "C", "D"])

T4B_TEMPLATE = ("Transcribe all printed Bangla text in this image exactly as written, in Bengali script, preserving "
                "line breaks. Output only the text.")
T7_TEMPLATE = ("This image shows one line of handwritten Bangla text. Transcribe it exactly as written, in Bengali "
               "script. Output only the text.")

T6B_TEMPLATE = {
    "en": ("You are a quality-control inspector in a knit-fabric mill. This image shows a knit fabric surface with "
           "exactly one type of fault. Identify the fault type from this list: " + ", ".join(T6B_CLASSES) + ". "
           "Respond ONLY with JSON: {\"fault_type\": \"<one name from the list>\", \"location\": \"<where in the "
           "image, a few words>\"}"),
    "bn": ("আপনি একটি নিট কাপড় কারখানার মান নিয়ন্ত্রণ পরিদর্শক। এই ছবিতে নিট কাপড়ের পৃষ্ঠে ঠিক এক ধরনের ত্রুটি "
           "আছে। নিচের তালিকা থেকে ত্রুটির ধরন নির্ণয় করুন: "
           + ", ".join(f"{c} ({T6B_CLASSES_BN[c]})" for c in T6B_CLASSES) + "। "
           "শুধু JSON দিন: {\"fault_type\": \"<তালিকার একটি ইংরেজি নাম>\", \"location\": \"<ছবির কোথায়, কয়েক "
           "শব্দে>\"}"),
}

T8_TEMPLATE = {
    "en": ("This is a page of a Bangladeshi government or institutional form. Return the value written in the field "
           "labelled \"{key}\", copied exactly as it appears on the form. Respond ONLY with JSON: "
           "{{\"value\": \"...\"}}. Use \"\" if the field is empty."),
    "bn": ("এটি একটি বাংলাদেশি সরকারি বা প্রাতিষ্ঠানিক ফরমের একটি পৃষ্ঠা। ফরমে \"{key}\" ঘরে যে মান লেখা আছে, তা "
           "ফরমে যেমন লেখা আছে হুবহু তেমনভাবে দিন। শুধু JSON দিন: {{\"value\": \"...\"}}। ঘরটি ফাঁকা থাকলে \"\" দিন।"),
}

_T9_EN = ("You are a customer-service routing assistant for a bank in Bangladesh. Classify the customer's message into "
          "exactly one intent from this list: {labels}.{script_note}\n"
          "Respond ONLY with JSON: {{\"intent\": \"<one label from the list>\"}}\n\nMessage: {text}\n")
T9_TEMPLATE = {
    "en": _T9_EN.replace("{script_note}", ""),
    "bl": _T9_EN.replace("{script_note}", " The message is written in Banglish (Bangla in Latin script, often mixed "
                                          "with English)."),
    "bn": ("আপনি বাংলাদেশের একটি ব্যাংকের গ্রাহকসেবা রাউটিং সহকারী। গ্রাহকের বার্তাটিকে নিচের তালিকা থেকে ঠিক একটি "
           "অভিপ্রায় (intent) হিসেবে শ্রেণিবদ্ধ করুন: {labels}।\n"
           "শুধু JSON দিন: {{\"intent\": \"<তালিকার একটি লেবেল>\"}}\n\nবার্তা: {text}\n"),
}

T10_TEMPLATE = {
    "bl": ("Classify the sentiment of this customer comment as positive, negative or neutral. The comment is written "
           "in Banglish (Bangla in Latin script, often mixed with English).\n"
           "Respond ONLY with JSON: {{\"sentiment\": \"positive\" | \"negative\" | \"neutral\"}}\n\nComment: {text}\n"),
    "bn": ("এই গ্রাহক মন্তব্যটির অনুভূতি (sentiment) positive, negative অথবা neutral হিসেবে শ্রেণিবদ্ধ করুন।\n"
           "শুধু JSON দিন: {{\"sentiment\": \"positive\" | \"negative\" | \"neutral\"}}\n\nমন্তব্য: {text}\n"),
}

T11_TEMPLATE = ("নিচের প্রশ্নটি বাংলাদেশ বার কাউন্সিলের আইনজীবী তালিকাভুক্তি পরীক্ষার একটি বহুনির্বাচনী প্রশ্ন। সঠিক "
                "উত্তরের বিকল্পের অক্ষরটি দিন।\n"
                "শুধু JSON দিন: {{\"answer\": \"ক\" | \"খ\" | \"গ\" | \"ঘ\"}}\n\n"
                "প্রশ্ন: {question}\nক. {o1}\nখ. {o2}\nগ. {o3}\nঘ. {o4}\n")

T12_TEMPLATE = {
    "en2bn": "Translate the following English text into Bangla. Output only the translation.\n\n{text}\n",
    "bn2en": "নিচের বাংলা লেখাটি ইংরেজিতে অনুবাদ করুন। শুধু অনুবাদটি দিন।\n\n{text}\n",
}

T13_TEMPLATE = ("নিচের বহুনির্বাচনী প্রশ্নটির সঠিক উত্তরের অক্ষর (A, B, C অথবা D) দিন।\n"
                "শুধু JSON দিন: {{\"answer\": \"A\" | \"B\" | \"C\" | \"D\"}}\n\n"
                "প্রশ্ন: {question}\nA. {a}\nB. {b}\nC. {c}\nD. {d}\n")


def render(task: str, lang: str, row: dict, model: dict | None = None) -> dict:
    """Return {'text': prompt, 'images': [paths], 'format': schema-or-None}."""
    if task == "t1":
        return {"text": T1_TEMPLATE.format(lang_label=LANG_LABELS[lang], passage=row["passage"],
                                           question=row["question"], o1=row["options"][0], o2=row["options"][1],
                                           o3=row["options"][2], o4=row["options"][3]),
                "images": [], "format": T1_SCHEMA}
    if task == "t2":
        return {"text": T2_TEMPLATE.format(question=row["question"], a=row["options"][0], b=row["options"][1],
                                           c=row["options"][2], d=row["options"][3]),
                "images": [], "format": None}
    if task == "t3":
        kind = "set of news articles" if row.get("mode") == "multi" else "news article"
        return {"text": T3_TEMPLATE.format(kind=kind, lang_label=LANG_LABELS[lang], text=row["text"]),
                "images": [], "format": None}
    if task == "t4":
        prompt = (model or {}).get("ocr_prompt") or T4_TEMPLATE
        return {"text": prompt, "images": [row["image_path"]], "format": None}
    if task == "t5":
        return {"text": T5_TEMPLATE, "images": [row["image_path"]], "format": T5_SCHEMA}
    if task == "t6":
        return {"text": T6_TEMPLATE[lang], "images": [row["image_path"]], "format": T6_SCHEMA}
    if task in ("t4b", "t7"):
        prompt = (model or {}).get("ocr_prompt") or (T4B_TEMPLATE if task == "t4b" else T7_TEMPLATE)
        return {"text": prompt, "images": [row["image_path"]], "format": None}
    if task == "t6b":
        return {"text": T6B_TEMPLATE[lang], "images": [row["image_path"]], "format": T6B_SCHEMA}
    if task == "t8":
        return {"text": T8_TEMPLATE[lang].format(key=row["key"]), "images": [row["image_path"]], "format": T8_SCHEMA}
    if task == "t9":
        return {"text": T9_TEMPLATE[lang].format(labels=", ".join(T9_INTENTS), text=row["text"]), "images": [],
                "format": T9_SCHEMA}
    if task == "t10":
        return {"text": T10_TEMPLATE[lang].format(text=row["text"]), "images": [], "format": T10_SCHEMA}
    if task == "t11":
        o = row["options"]
        return {"text": T11_TEMPLATE.format(question=row["question"], o1=o[0], o2=o[1], o3=o[2], o4=o[3]),
                "images": [], "format": T11_SCHEMA}
    if task == "t12":
        return {"text": T12_TEMPLATE[lang].format(text=row["text"]), "images": [], "format": None}
    if task == "t13":
        o = row["options"]
        return {"text": T13_TEMPLATE.format(question=row["question"], a=o[0], b=o[1], c=o[2], d=o[3]),
                "images": [], "format": T13_SCHEMA}
    raise ValueError(task)


def template_only(task: str, lang: str) -> str:
    """Prompt with all content slots empty: its token count is the fixed instruction/schema overhead."""
    empty = {"passage": "", "question": "", "options": ["", "", "", ""], "text": "", "mode": "single",
             "image_path": "", "key": ""}
    text = render(task, lang, empty)["text"]
    fmt = render(task, lang, empty)["format"]
    # The JSON schema passed via `format` is also part of what the model is conditioned on.
    return text + ("\n" + json.dumps(fmt, ensure_ascii=False) if fmt else "")


TASK_LANGS = {"t1": ["en", "bn", "bn_latn"], "t2": ["en", "bn"], "t3": ["en", "bn"], "t4": ["bn"],
              "t5": ["en"], "t6": ["en", "bn"],
              # Bangladesh task set: bl = Banglish stratum; t12 languages are translation directions
              "t4b": ["bn"], "t6b": ["en", "bn"], "t7": ["bn"], "t8": ["bn", "en"], "t9": ["bn", "bl", "en"],
              "t10": ["bl", "bn"], "t11": ["bn"], "t12": ["en2bn", "bn2en"], "t13": ["bn"]}
