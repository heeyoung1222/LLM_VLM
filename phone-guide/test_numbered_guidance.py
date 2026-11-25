"""Synthetic geometry regression tests; no real Voice Control detection tested."""
import unittest
from numbered_guidance import NumberedGuideSession, select_number_candidate

TARGET = [500, 50, 850, 180]
TAGS = [{'number': 4, 'box': [600, 80, 635, 115]},
        {'number': 8, 'box': [100, 500, 135, 535]}]


class NumberMatchingTests(unittest.TestCase):
    def test_unique_contained_tag_is_only_a_candidate(self):
        answer = select_number_candidate(TAGS, TARGET)
        self.assertEqual((answer['mode'], answer['number']), ('candidate', 4))
        self.assertFalse(answer['automatic_action'])
        self.assertEqual(answer['verification'], 'supplied_geometry_only')

    def test_number_strings_are_canonical_not_guessed_ocr(self):
        self.assertEqual(select_number_candidate([dict(TAGS[0], number='4')], TARGET)['number'], 4)
        for value in [True, 0, -1, 1000, '04', ' 4', '4 ', 'O', '４', '4번', 4.0, None]:
            with self.subTest(value=value):
                self.assertEqual(select_number_candidate([dict(TAGS[0], number=value)], TARGET)['mode'], 'wait')

    def test_duplicate_number_elsewhere_invalidates_mapping(self):
        duplicate = [TAGS[0], dict(TAGS[1], number='4')]
        self.assertEqual(select_number_candidate(duplicate, TARGET)['reason'], 'duplicate_number')

    def test_multiple_overlapping_tags_cannot_be_resolved_by_distance(self):
        extra = {'number': 5, 'box': [830, 150, 875, 190]}
        self.assertEqual(select_number_candidate([TAGS[0], extra], TARGET)['reason'], 'ambiguous_overlap')

    def test_nearby_or_edge_touching_tags_are_not_associated(self):
        for box in [[465, 80, 499, 115], [465, 80, 500, 115], [850, 80, 885, 115]]:
            with self.subTest(box=box):
                self.assertEqual(select_number_candidate([{'number': 4, 'box': box}], TARGET)['reason'], 'no_overlapping_tag')

    def test_partial_overlap_is_insufficient(self):
        result = select_number_candidate([{'number': 4, 'box': [480, 80, 530, 115]}], TARGET)
        self.assertEqual(result['reason'], 'tag_not_contained')

    def test_invalid_normalized_boxes_fail_closed(self):
        for box in [[True, 50, 850, 180], [500, 50, 1001, 180], [-1, 50, 850, 180],
                    [500, 50, 500, 180], [500, 180, 850, 50], [500, 50, 850],
                    [500.0, 50, 850, 180], None]:
            with self.subTest(box=box):
                self.assertEqual(select_number_candidate(TAGS, box)['mode'], 'wait')
                self.assertEqual(select_number_candidate([{'number': 4, 'box': box}], TARGET)['mode'], 'wait')

    def test_unknown_fields_and_unbounded_input_are_rejected(self):
        for tags in [[], None, TAGS * 101, [dict(TAGS[0], text='private text')], ['4']]:
            with self.subTest(tags_type=type(tags)):
                self.assertEqual(select_number_candidate(tags, TARGET)['mode'], 'wait')

    def test_returned_boxes_do_not_alias_inputs(self):
        tags = [{'number': 4, 'box': [600, 80, 635, 115]}]
        target = list(TARGET)
        result = select_number_candidate(tags, target)
        tags[0]['box'][0] = 1; target[0] = 1
        self.assertEqual(result['tag_box'], [600, 80, 635, 115])
        self.assertEqual(result['target_box'], TARGET)


class SessionTests(unittest.TestCase):
    def test_number_relocation_invalidates_previous_answer(self):
        session = NumberedGuideSession('session-a')
        old = session.submit('session-a', 1, TAGS, TARGET)
        self.assertTrue(session.is_current(old))
        moved = [{'number': 4, 'box': [100, 500, 135, 535]}]
        new = session.submit('session-a', 2, moved, TARGET)
        self.assertEqual(new['mode'], 'wait')
        self.assertFalse(session.is_current(old))

    def test_newer_frame_requires_new_answer_even_when_geometry_matches(self):
        session = NumberedGuideSession('session-a')
        old = session.submit('session-a', 1, TAGS, TARGET)
        current = session.submit('session-a', 2, TAGS, TARGET)
        self.assertFalse(session.is_current(old))
        self.assertTrue(session.is_current(current))

    def test_out_of_order_frame_and_old_session_cannot_replace_current(self):
        session = NumberedGuideSession('session-a')
        current = session.submit('session-a', 5, TAGS, TARGET)
        self.assertEqual(session.submit('session-a', 4, [], TARGET)['reason'], 'stale_frame')
        self.assertEqual(session.submit('other', 999, [], TARGET)['reason'], 'session_mismatch')
        self.assertTrue(session.is_current(current))
        session.reset('session-b')
        self.assertFalse(session.is_current(current))
        self.assertEqual(session.submit('session-a', 1000, TAGS, TARGET)['reason'], 'session_mismatch')
        self.assertEqual(session.submit('session-b', 0, TAGS, TARGET)['mode'], 'candidate')

    def test_malformed_new_frame_invalidates_old_candidate(self):
        session = NumberedGuideSession('session-a')
        old = session.submit('session-a', 1, TAGS, TARGET)
        session.submit('session-a', 2, TAGS, [1, 1, 1, 1])
        self.assertFalse(session.is_current(old))
        new = session.submit('session-a', 3, TAGS, TARGET)
        session.submit('session-a', True, TAGS, TARGET)
        self.assertFalse(session.is_current(new))

    def test_current_returns_a_copy_and_forged_answers_are_rejected(self):
        session = NumberedGuideSession('session-a')
        answer = session.submit('session-a', 1, TAGS, TARGET)
        answer['number'] = 999
        self.assertFalse(session.is_current(answer))
        copy = session.current(); copy['tag_box'][0] = 0
        self.assertEqual(session.current()['tag_box'], [600, 80, 635, 115])
        self.assertFalse(session.is_current(None))

    def test_bool_and_integer_equality_cannot_forge_current_answer(self):
        session = NumberedGuideSession('session-a')
        tags = [dict(TAGS[0], number=1)]
        answer = session.submit('session-a', 1, tags, TARGET)
        for edits in [{'number': True}, {'frame_id': True}, {'revision': True},
                      {'automatic_action': 0}]:
            with self.subTest(edits=edits):
                self.assertFalse(session.is_current(dict(answer, **edits)))

    def test_session_ids_must_be_new_and_bounded(self):
        for value in ['', None, 'x' * 129]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError): NumberedGuideSession(value)
        session = NumberedGuideSession('session-a')
        with self.assertRaises(ValueError): session.reset('session-a')


if __name__ == '__main__': unittest.main()
