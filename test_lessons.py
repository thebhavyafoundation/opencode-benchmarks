import unittest

def validate_lessons(lessons):
    ids = set()
    mods = ('learn', 'example', 'lab', 'quiz', 'coaching', 'revision')
    for l in lessons:
        if l.get('id') in ids or not all(isinstance(l.get(k), str) and l.get(k).strip() for k in ('id', 'en', 'hi', 'hg') + mods):
            return False
        ids.add(l['id'])
    return True

class T(unittest.TestCase):
    def test_valid_hindi_unicode(self):
        d = [{'id': 'l1', 'en': 'Hello', 'hi': 'नमस्ते', 'hg': 'namaste', 'learn': 'a', 'example': 'b', 'lab': 'c', 'quiz': 'd', 'coaching': 'e', 'revision': 'f'}]
        self.assertTrue(validate_lessons(d))
    def test_missing_module(self):
        d = [{'id': 'l1', 'en': 'Hello', 'hi': 'नमस्ते', 'hg': 'namaste', 'learn': 'a', 'example': 'b', 'lab': 'c', 'quiz': 'd', 'coaching': 'e'}]
        self.assertFalse(validate_lessons(d))
    def test_duplicate_id(self):
        b = {'id': 'l1', 'en': 'Hi', 'hi': 'नमस्ते', 'hg': 'namaste', 'learn': 'a', 'example': 'b', 'lab': 'c', 'quiz': 'd', 'coaching': 'e', 'revision': 'f'}
        self.assertFalse(validate_lessons([b, dict(b)]))
    def test_blank_translation(self):
        d = [{'id': 'l1', 'en': 'Hello', 'hi': ' ', 'hg': 'namaste', 'learn': 'a', 'example': 'b', 'lab': 'c', 'quiz': 'd', 'coaching': 'e', 'revision': 'f'}]
        self.assertFalse(validate_lessons(d))

if __name__ == '__main__':
    unittest.main()