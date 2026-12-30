"""Neutral synthetic quality-contract tests: feedback polarity, locale parity, EOL provenance.

Only invented fixtures and the Python standard library are used.
"""
import hashlib
import json
import unittest

LOCALES = ("en", "fr", "es")
PASS_MARK = "PASS:"
FAIL_MARK = "FAIL:"


def feedback_is_aligned(question):
    """Check an in-range answer index against per-option feedback polarity.

    The neutral fixture convention marks the intended correct option's
    feedback with PASS: and every distractor's feedback with FAIL:.
    An in-range index is not sufficient when feedback contradicts it.
    """
    options = question.get("options")
    feedback = question.get("feedback")
    index = question.get("correct_index")
    if not isinstance(options, list) or not 2 <= len(options) <= 4:
        return False
    if not all(isinstance(o, str) and o.strip() for o in options):
        return False
    if not isinstance(feedback, list) or len(feedback) != len(options):
        return False
    if type(index) is not int or not 0 <= index < len(options):
        return False
    flags = []
    for text in feedback:
        if not isinstance(text, str) or not text.strip():
            return False
        if text.startswith(PASS_MARK):
            flags.append(True)
        elif text.startswith(FAIL_MARK):
            flags.append(False)
        else:
            return False
    return flags == [i == index for i in range(len(options))]


def locale_answer_keys_match(variants, expected_locales=LOCALES):
    """Require identical MCQ counts and correct_index sequences across locales."""
    if set(variants) != set(expected_locales):
        return False
    keys = []
    for loc in expected_locales:
        mcqs = variants[loc]
        if not isinstance(mcqs, list) or not mcqs:
            return False
        if not all(feedback_is_aligned(q) for q in mcqs):
            return False
        keys.append([q["correct_index"] for q in mcqs])
    return len(set(map(tuple, keys))) == 1


def synthetic_question(index=1):
    labels = ["alpha", "beta", "gamma"]
    return {
        "question": "Choose the invented token " + labels[index],
        "options": labels,
        "correct_index": index,
        "feedback": [
            ("PASS: " if i == index else "FAIL: ") + labels[i] +
            (" is the named token" if i == index else " is not the named token")
            for i in range(len(labels))
        ],
    }


def synthetic_multilocale_quiz(indexes=(1, 0, 2)):
    return {
        loc: [dict(synthetic_question(idx), question="Choose token " + loc.upper() + " " + str(idx))
              for idx in indexes]
        for loc in LOCALES
    }


def git_blob_sha1(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def canonical_json_digest(obj):
    encoded = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class FeedbackSemantics(unittest.TestCase):
    def test_in_range_index_with_contradictory_feedback_fails(self):
        q = synthetic_question(1)
        q["feedback"] = ["FAIL: alpha", "FAIL: beta marked wrong", "PASS: gamma is right"]
        self.assertTrue(0 <= q["correct_index"] < len(q["options"]))
        self.assertFalse(feedback_is_aligned(q))

    def test_affirmative_feedback_on_distractor_fails(self):
        q = synthetic_question(1)
        q["feedback"][2] = "PASS: gamma also accepted"
        self.assertFalse(feedback_is_aligned(q))

    def test_aligned_feedback_passes(self):
        self.assertTrue(feedback_is_aligned(synthetic_question(1)))

    def test_unknown_feedback_marker_fails(self):
        q = synthetic_question(1)
        q["feedback"][1] = "Maybe correct"
        self.assertFalse(feedback_is_aligned(q))


class LocaleAnswerParity(unittest.TestCase):
    def test_matching_answer_keys_across_locales(self):
        self.assertTrue(locale_answer_keys_match(synthetic_multilocale_quiz()))

    def test_single_locale_key_shift_fails(self):
        variants = synthetic_multilocale_quiz()
        variants["fr"][0]["correct_index"] = 2
        self.assertFalse(locale_answer_keys_match(variants))

    def test_missing_locale_fails(self):
        variants = synthetic_multilocale_quiz()
        del variants["es"]
        self.assertFalse(locale_answer_keys_match(variants))


class ProvenanceNormalization(unittest.TestCase):
    def setUp(self):
        self.obj = {"schema": "synthetic.provenance/1", "id": "fixture-1", "title": "Invented example"}
        self.lf = (json.dumps(self.obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.crlf = self.lf.replace(b"\n", b"\r\n")

    def test_crlf_and_lf_have_distinct_raw_hashes(self):
        self.assertNotEqual(hashlib.sha256(self.lf).hexdigest(), hashlib.sha256(self.crlf).hexdigest())
        self.assertNotEqual(git_blob_sha1(self.lf), git_blob_sha1(self.crlf))

    def test_eol_normalization_restores_identical_blob_and_semantics(self):
        normalized = self.crlf.replace(b"\r\n", b"\n")
        self.assertEqual(normalized, self.lf)
        self.assertEqual(git_blob_sha1(normalized), git_blob_sha1(self.lf))
        self.assertEqual(canonical_json_digest(json.loads(normalized.decode("utf-8"))),
                         canonical_json_digest(json.loads(self.lf.decode("utf-8"))))

    def test_bom_is_distinct_until_stripped(self):
        bom = b"\xef\xbb\xbf" + self.lf
        self.assertNotEqual(git_blob_sha1(bom), git_blob_sha1(self.lf))
        self.assertEqual(git_blob_sha1(bom.removeprefix(b"\xef\xbb\xbf")), git_blob_sha1(self.lf))


if __name__ == "__main__":
    unittest.main()
