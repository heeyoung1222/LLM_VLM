import json
import tempfile
import unittest
from pathlib import Path
import reproduce as r


class ReproductionTests(unittest.TestCase):
    def test_target_schema_distinguishes_unusable_and_safe_abstention(self):
        self.assertEqual(r.target_from_content({'content': '{"target":"unknown"}'}), 'unknown')
        for row in ({'content': '{}'}, {'content': '{"target":"A","extra":1}'},
                    {'content': '{"target":"A"}', 'content_truncated': True}):
            self.assertIsNone(r.target_from_content(row))

    def test_summary_recomputes_strict_failure_instead_of_trusting_usable(self):
        protocol = {'cases': [{'id': 'one', 'expected_image_target': 'A'},
                              {'id': 'two', 'expected_image_target': 'B'}]}
        rows = []
        for case, condition, target in [('one', 'image', 'A'), ('one', 'text', 'A'),
                                        ('two', 'text', 'A'), ('two', 'image', 'B')]:
            expected = 'unknown' if condition == 'text' else ('A' if case == 'one' else 'B')
            rows.append({'case': case, 'condition': condition, 'content': json.dumps({'target': target}),
                         'target': target, 'usable': True, 'matches_expected': target == expected,
                         'expected': expected, 'request_sha256': 'a' * 64})
        checks = []
        result = r.summarize_target_probe(protocol, {'rows': rows, 'strict_positive_met': False}, checks, 'test')
        self.assertFalse(result['strict_positive_met'])
        self.assertEqual((result['image_matches'], result['text_guesses']), (2, 2))
        self.assertTrue(all(c['passed'] for c in checks))

    def test_hash_normalization_is_limited_to_json_line_endings(self):
        import hashlib
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'record.json'
            path.write_bytes(b'{\r\n}\r\n')
            expected = hashlib.sha256(b'{\n}\n').hexdigest()
            self.assertTrue(r.check_hash(path, expected, [], label='json', json_file=True))
            self.assertFalse(r.check_hash(path, expected, [], label='binary'))
            self.assertFalse(r.check_hash(path, '0' * 64, [], label='tampered', json_file=True))


if __name__ == '__main__':
    unittest.main()
