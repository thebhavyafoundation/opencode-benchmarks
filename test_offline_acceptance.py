"""Generic synthetic acceptance tests for offline quiz, localization and persistence.

All fixtures are invented examples; the reference implementation uses only the
Python standard library and touches no product code or external services.
"""
import json
import os
import tempfile
import unittest

LOCALES = ("en", "hi", "hg")


def validate_quiz_bank(bank):
    """Validate a single-answer synthetic quiz bank with localized prompts."""
    if not isinstance(bank, list) or not bank:
        return False
    seen = set()
    for q in bank:
        if not isinstance(q, dict):
            return False
        qid = q.get("id")
        if not isinstance(qid, str) or not qid.strip() or qid in seen:
            return False
        seen.add(qid)
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            return False
        if not all(isinstance(opt, str) and opt.strip() for opt in options):
            return False
        if type(q.get("answer")) is not int or not 0 <= q["answer"] < len(options):
            return False
        prompts = q.get("prompt")
        if not isinstance(prompts, dict):
            return False
        if any(not isinstance(prompts.get(loc), str) or not prompts[loc].strip() for loc in LOCALES):
            return False
    return True


def grade_quiz(bank, submissions):
    """Grade a synthetic quiz; return (score, per-question correctness).

    Unknown question IDs and out-of-range option indices are rejected;
    omitted questions are scored as incorrect.
    """
    if not validate_quiz_bank(bank):
        raise ValueError("invalid quiz bank")
    if not isinstance(submissions, dict):
        raise ValueError("invalid submissions")
    by_id = {q["id"]: q for q in bank}
    for qid, choice in submissions.items():
        if qid not in by_id:
            raise KeyError(qid)
        if type(choice) is not int or not 0 <= choice < len(by_id[qid]["options"]):
            raise ValueError("answer index out of range")
    details = {q["id"]: submissions.get(q["id"]) == q["answer"] for q in bank}
    return sum(details.values()), details


def validate_catalog(catalog):
    """Require a non-blank, well-formed string for every key in every locale."""
    if not isinstance(catalog, dict) or not catalog:
        return False
    for key, values in catalog.items():
        if not isinstance(key, str) or not key.strip() or not isinstance(values, dict):
            return False
        for loc in LOCALES:
            text = values.get(loc)
            if not isinstance(text, str) or not text.strip() or "\ufffd" in text:
                return False
    return True


def lookup(catalog, key, locale, fallback="en"):
    """Resolve a localized string with deterministic fallback."""
    if locale not in LOCALES or fallback not in LOCALES:
        raise ValueError("unsupported locale")
    if key not in catalog:
        raise KeyError(key)
    values = catalog[key]
    return values.get(locale) or values.get(fallback)


def save_state(path, state):
    """Atomically write JSON state as UTF-8 with deterministic key ordering."""
    encoded = json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".state-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(encoded)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def load_state(path):
    """Read JSON state; return an empty default state when the file is absent."""
    if not os.path.exists(path):
        return {"version": 1, "locale": "en", "answers": {}, "scores": {}}
    with open(path, "r", encoding="utf-8") as handle:
        state = json.load(handle)
    if not isinstance(state, dict):
        raise ValueError("state root must be an object")
    return state


def synthetic_quiz_bank():
    return [
        {"id": "q1",
         "prompt": {"en": "Pick alpha", "hi": "अल्फ़ा चुनें", "hg": "alpha chuno"},
         "options": ["alpha", "beta", "gamma"], "answer": 0},
        {"id": "q2",
         "prompt": {"en": "Pick delta", "hi": "डेल्टा चुनें", "hg": "delta chuno"},
         "options": ["beta", "delta"], "answer": 1},
        {"id": "q3",
         "prompt": {"en": "Pick omega", "hi": "ओमेगा चुनें", "hg": "omega chuno"},
         "options": ["gamma", "omega", "theta"], "answer": 1},
    ]


def synthetic_catalog():
    return {
        "greeting": {"en": "Hello", "hi": "नमस्ते", "hg": "namaste"},
        "offline": {"en": "Offline ready", "hi": "ऑफ़लाइन तैयार", "hg": "offline taiyaar"},
    }


class QuizAcceptance(unittest.TestCase):
    def test_valid_bank_and_exact_grading(self):
        bank = synthetic_quiz_bank()
        self.assertTrue(validate_quiz_bank(bank))
        score, details = grade_quiz(bank, {"q1": 0, "q2": 0, "q3": 1})
        self.assertEqual(score, 2)
        self.assertEqual(details, {"q1": True, "q2": False, "q3": True})

    def test_missing_submission_scores_incorrect(self):
        bank = synthetic_quiz_bank()
        score, details = grade_quiz(bank, {})
        self.assertEqual(score, 0)
        self.assertEqual(set(details), {"q1", "q2", "q3"})
        self.assertFalse(any(details.values()))

    def test_duplicate_question_id_rejected(self):
        bank = synthetic_quiz_bank()
        bank.append(dict(bank[0]))
        self.assertFalse(validate_quiz_bank(bank))

    def test_blank_option_rejected(self):
        bank = synthetic_quiz_bank()
        bank[0] = dict(bank[0], options=["alpha", "  "])
        self.assertFalse(validate_quiz_bank(bank))

    def test_out_of_range_answer_rejected(self):
        with self.assertRaises(ValueError):
            grade_quiz(synthetic_quiz_bank(), {"q1": 99})

    def test_unknown_question_rejected(self):
        with self.assertRaises(KeyError):
            grade_quiz(synthetic_quiz_bank(), {"unknown": 0})


class LocalizationAcceptance(unittest.TestCase):
    def test_catalog_has_locale_parity(self):
        self.assertTrue(validate_catalog(synthetic_catalog()))

    def test_missing_translation_breaks_parity(self):
        catalog = synthetic_catalog()
        del catalog["offline"]["hi"]
        self.assertFalse(validate_catalog(catalog))

    def test_lookup_prefers_requested_locale(self):
        catalog = synthetic_catalog()
        self.assertEqual(lookup(catalog, "greeting", "hi"), "नमस्ते")
        self.assertEqual(lookup(catalog, "greeting", "hg"), "namaste")

    def test_lookup_falls_back_to_default_locale(self):
        self.assertEqual(lookup({"only_en": {"en": "Fallback text"}}, "only_en", "hi"), "Fallback text")

    def test_lookup_rejects_unknown_key_or_locale(self):
        catalog = synthetic_catalog()
        with self.assertRaises(KeyError):
            lookup(catalog, "missing", "en")
        with self.assertRaises(ValueError):
            lookup(catalog, "greeting", "xx")

    def test_utf8_json_roundtrip_preserves_unicode(self):
        catalog = synthetic_catalog()
        blob = json.dumps(catalog, ensure_ascii=False).encode("utf-8")
        self.assertEqual(json.loads(blob.decode("utf-8")), catalog)


class PersistenceAcceptance(unittest.TestCase):
    def test_default_state_when_file_absent(self):
        with tempfile.TemporaryDirectory() as folder:
            state = load_state(os.path.join(folder, "progress.json"))
            self.assertEqual(state["answers"], {})
            self.assertEqual(state["locale"], "en")

    def test_state_roundtrip_and_idempotent_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "progress.json")
            state = {"version": 1, "locale": "hi", "answers": {"q1": 0}, "scores": {"quiz1": 1}}
            save_state(path, state)
            with open(path, "rb") as handle:
                first = handle.read()
            self.assertEqual(load_state(path), state)
            save_state(path, state)
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(), first)
            self.assertEqual(os.listdir(folder), ["progress.json"])

    def test_quiz_result_survives_reload(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "progress.json")
            bank = synthetic_quiz_bank()
            answers = {"q1": 0, "q2": 1, "q3": 1}
            score, _ = grade_quiz(bank, answers)
            save_state(path, {"version": 1, "locale": "hg", "answers": answers, "scores": {"synthetic": score}})
            restored = load_state(path)
            replay_score, _ = grade_quiz(bank, restored["answers"])
            self.assertEqual(score, 3)
            self.assertEqual(replay_score, restored["scores"]["synthetic"])

    def test_corrupt_state_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "progress.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not valid json")
            with self.assertRaises(json.JSONDecodeError):
                load_state(path)


if __name__ == "__main__":
    unittest.main()
