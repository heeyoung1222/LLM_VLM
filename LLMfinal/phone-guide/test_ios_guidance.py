"""Mock OCR/model contract checks, not real-iPhone accuracy measurements."""
import unittest
from unittest.mock import patch
import ios_guidance as ios

EDIT_PAGE_LABELS = [('취소', [56, 72, 177, 116]), ('완료', [822, 72, 941, 115]),
                    ('상태메시지를 입력해 주세요', [20, 554, 455, 592]),
                    ('배경편집', [430, 613, 609, 654])]
PHOTO_MENU_LABELS = [('프로필 사진 설정', [350, 610, 650, 635]),
                     ('앨범에서 사진/동영상 선택', [150, 655, 850, 690]),
                     ('커스텀 프로필 만들기', [220, 720, 780, 755]),
                     ('취소', [430, 825, 570, 860])]
PHOTO_PICKER_LABELS = [('사진 선택', [100, 60, 400, 120]),
                       ('최근 항목', [100, 150, 400, 220])]


class IOSGuidanceTests(unittest.TestCase):
    def test_observed_titleless_photo_preview_only_confirms_current_photo(self):
        labels = [('확인', [818, 71, 943, 116]), ('12:30', [30, 20, 160, 45])]
        for previous in ('point:profile_album', 'wait:photo', 'confirm:profile_photo_preview'):
            with self.subTest(previous=previous), \
                    patch.object(ios, 'recognize', return_value=labels), \
                    patch.object(ios, 'infer_raw') as model:
                result = ios.analyze_ios('프사', previous, 'mock-image')
                self.assertEqual(result['mode'], 'wait')
                self.assertNotIn('box', result)
                self.assertEqual(result['step'], 'confirm:profile_photo_preview')
                self.assertNotIn('완료', result['text'])
                model.assert_not_called()
        for invalid in (labels + [labels[0]], labels + [('비밀번호', [20, 400, 300, 450])],
                        labels + [('완료', [600, 400, 800, 450])]):
            self.assertNotIn('box', self.evaluate({'mode': 'unclear'}, invalid, 'wait:photo'))
        self.assertNotIn('box', self.evaluate({'mode': 'unclear'}, labels, 'wait:profile_camera'))

    def test_edit_page_camera_instruction_has_no_invented_target(self):
        labels = [('취소', [56, 72, 177, 116]), ('완료', [822, 72, 941, 115]),
                  ('상태메시지를 입력해 주세요', [20, 554, 455, 592]),
                  ('배경편집', [430, 613, 609, 654])]
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', 'point:프로필 편집', 'image')
            self.assertEqual(result['step'], 'wait:profile_camera')
            self.assertEqual(result['mode'], 'wait')
            self.assertNotIn('box', result)
            self.assertNotIn('visual_anchors', result)
            self.assertIn('카메라', result['text'])
            model.assert_not_called()
        for incomplete in (labels[:2], labels[:3], labels + [labels[0]]):
            self.assertEqual(self.evaluate({'mode': 'unclear'}, incomplete)['mode'], 'unclear')
        returned = self.evaluate({'mode': 'unclear'}, labels, 'wait:photo')
        self.assertEqual(returned['step'], 'confirm:profile_save')
        self.assertEqual(returned['mode'], 'point')
        self.assertEqual(returned['box'], labels[1][1])
        self.assertIn('원하는 사진이면', returned['text'])

    def test_observed_photo_menu_precedes_visible_edit_background(self):
        for previous in ('wait:profile_camera', 'point:profile_album', 'wait:photo'):
            with self.subTest(previous=previous), \
                    patch.object(ios, 'recognize', return_value=EDIT_PAGE_LABELS + PHOTO_MENU_LABELS), \
                    patch.object(ios, 'infer_raw') as model:
                result = ios.analyze_ios('프사', previous, 'mock-image')
                self.assertEqual(result['mode'], 'point')
                self.assertEqual(result['step'], 'point:profile_album')
                self.assertEqual(result['observed_step'], 'point:profile_album')
                self.assertEqual(result['box'], PHOTO_MENU_LABELS[1][1])
                self.assertNotIn('visual_anchors', result)
                model.assert_not_called()

    def test_observed_basic_image_row_can_ground_menu_when_custom_row_is_missing(self):
        labels = [('프로필 사진 설정', [335, 358, 662, 400]),
                  ('앨범에서 사진/동영상 선택', [255, 421, 742, 465]),
                  ('기본 이미지 적용', [337, 552, 662, 595]),
                  ('취소', [436, 616, 563, 663]), ('취소', [56, 72, 177, 116])]
        result = self.evaluate({}, labels, 'wait:profile_camera')
        self.assertEqual(result['box'], labels[1][1])
        self.assertEqual(result['observed_step'], 'point:profile_album')
        for invalid in (labels + [labels[2]], labels[:3] + labels[4:]):
            self.assertNotIn('box', self.evaluate({}, invalid, 'wait:profile_camera'))

    def test_menu_prefers_unique_custom_when_both_custom_and_basic_are_visible(self):
        basic = ('기본 이미지 적용', [337, 770, 662, 805])
        labels = PHOTO_MENU_LABELS + [basic]
        result = self.evaluate({}, labels, 'wait:profile_camera')
        self.assertEqual(result['box'], PHOTO_MENU_LABELS[1][1])
        self.assertEqual(result['observed_step'], 'point:profile_album')
        duplicate_custom = labels + [PHOTO_MENU_LABELS[2]]
        self.assertNotIn('box', self.evaluate({}, duplicate_custom, 'wait:profile_camera'))

    def test_observed_three_anchor_menu_does_not_require_an_optional_row(self):
        labels = [('프로필 사진 설정', [335, 390, 662, 433]),
                  ('앨범에서 사진/동영상 선택', [257, 455, 742, 496]),
                  ('취소', [434, 584, 563, 631]), ('취소', [56, 72, 177, 116])]
        result = self.evaluate({}, labels, 'wait:profile_camera')
        self.assertEqual(result['box'], labels[1][1])
        self.assertEqual(result['observed_step'], 'point:profile_album')
        for invalid in (labels + [labels[2]], labels[:2] + labels[3:],
                        [labels[0], ('앨범에서 사진/동영상 선택', [20, 455, 350, 496])] + labels[2:]):
            self.assertNotIn('box', self.evaluate({}, invalid, 'wait:profile_camera'))

    def test_ambiguous_menu_never_reissues_background_camera_or_guesses_target(self):
        misordered = [PHOTO_MENU_LABELS[0],
                      ('앨범에서 사진/동영상 선택', [150, 760, 850, 795]),
                      PHOTO_MENU_LABELS[2], PHOTO_MENU_LABELS[3]]
        for menu in (PHOTO_MENU_LABELS[:2], PHOTO_MENU_LABELS + [PHOTO_MENU_LABELS[1]],
                     misordered):
            with self.subTest(menu=menu), \
                    patch.object(ios, 'recognize', return_value=EDIT_PAGE_LABELS + menu), \
                    patch.object(ios, 'infer_raw') as model:
                result = ios.analyze_ios('프사', 'wait:profile_camera', 'mock-image')
                self.assertEqual(result['mode'], 'wait')
                self.assertNotIn('box', result)
                self.assertNotIn('카메라 버튼', result['text'])
                model.assert_not_called()

    def test_menu_picker_and_returned_editor_keep_distinct_steps(self):
        menu = self.evaluate({}, PHOTO_MENU_LABELS, 'wait:profile_camera')
        picker = self.evaluate({}, PHOTO_PICKER_LABELS, menu['step'])
        returned = self.evaluate({}, EDIT_PAGE_LABELS, picker['step'])
        self.assertEqual(menu['step'], 'point:profile_album')
        self.assertEqual(picker['step'], 'wait:photo')
        self.assertEqual(picker['observed_step'], 'wait:photo')
        self.assertNotIn('box', picker)
        self.assertEqual(returned['mode'], 'point')
        self.assertEqual(returned['box'], EDIT_PAGE_LABELS[1][1])
        self.assertEqual(returned['step'], 'confirm:profile_save')
        self.assertIn('원하는 사진이면', returned['text'])
        self.assertNotIn('카메라', returned['text'])
        self.assertNotIn('다르면', returned['text'])
        self.assertNotIn('저장됐', returned['text'])

    def test_unobserved_picker_confirmation_is_not_invented_and_history_survives(self):
        labels = [('사진', [400, 50, 550, 100]), ('완료', [800, 50, 950, 100])]
        result = self.evaluate({'mode': 'confirm', 'label': '완료'}, labels, 'wait:photo')
        self.assertEqual(result['step'], 'wait:photo')
        self.assertNotIn('box', result)
        sparse = self.evaluate({}, [], 'point:profile_album')
        self.assertEqual(sparse['step'], 'point:profile_album')
        self.assertNotIn('box', sparse)

    def test_identical_editor_without_observed_menu_only_requests_camera(self):
        result = self.evaluate({}, EDIT_PAGE_LABELS, 'wait:profile_camera')
        self.assertEqual(result['mode'], 'wait')
        self.assertNotIn('box', result)
        self.assertIn('카메라 버튼', result['text'])
        self.assertNotIn('완료', result['text'])
        self.assertNotIn('저장', result['text'])
        self.assertNotIn('visual_anchors', result)
        sparse = self.evaluate({}, [], result['step'])
        self.assertEqual(sparse['step'], 'wait:profile_camera')
        self.assertNotIn('box', sparse)

    def test_observed_menu_can_reach_conditional_save_when_picker_transition_was_missed(self):
        menu = self.evaluate({}, PHOTO_MENU_LABELS, 'wait:profile_camera')
        with patch.object(ios, 'recognize', return_value=EDIT_PAGE_LABELS), \
                patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', menu['step'], 'mock-image')
            self.assertEqual(result['mode'], 'point')
            self.assertEqual(result['box'], EDIT_PAGE_LABELS[1][1])
            self.assertEqual(result['step'], 'confirm:profile_save')
            self.assertIn('원하는 사진이면', result['text'])
            self.assertNotIn('카메라', result['text'])
            self.assertNotIn('저장됐', result['text'])
            model.assert_not_called()
        diagnostics = ios.get_diagnostics()
        self.assertEqual(diagnostics['previous_step'], 'point:profile_album')
        self.assertEqual(diagnostics['result_step'], 'confirm:profile_save')

    def test_step_diagnostics_never_expose_arbitrary_input_or_result(self):
        with patch.object(ios, '_analyze_ios', return_value={
                'mode': 'wait', 'step': 'PRIVATE_RESULT', 'text': 'private-caption'}):
            ios.analyze_ios('프사', 'PRIVATE_PREVIOUS', 'mock-image')
        diagnostics = ios.get_diagnostics()
        self.assertEqual(diagnostics['previous_step'], 'other')
        self.assertEqual(diagnostics['result_step'], 'other')
        self.assertNotIn('PRIVATE', str(diagnostics))
        self.assertNotIn('private-caption', str(diagnostics))

    def test_only_explicit_unique_ocr_fastpaths_publish_observed_history(self):
        duplicate_picker = PHOTO_PICKER_LABELS + [PHOTO_PICKER_LABELS[0]]
        invalid_picker = [('사진 선택', None), PHOTO_PICKER_LABELS[1]]
        for labels in (duplicate_picker, invalid_picker):
            with self.subTest(labels=labels):
                result = self.evaluate({}, labels, 'point:profile_album')
                self.assertEqual(result['step'], 'wait:photo')
                self.assertNotIn('observed_step', result)
        inferred = self.evaluate({'mode': 'wait', 'choice': 'photo'})
        self.assertEqual(inferred['step'], 'wait:photo')
        self.assertNotIn('observed_step', inferred)
        camera = self.evaluate({}, EDIT_PAGE_LABELS, 'wait:profile_camera')
        self.assertNotIn('observed_step', camera)

    def test_save_review_never_reports_model_or_visual_completion(self):
        result = self.evaluate({'mode': 'done'}, [], 'confirm:profile_save')
        self.assertEqual(result['mode'], 'wait')
        self.assertEqual(result['step'], 'confirm:profile_save')
        self.assertNotIn('box', result)
        self.assertIn('확인해주세요', result['text'])
        self.assertNotIn('저장됐', result['text'])
        profile = [('프로필 편집', [567, 73, 795, 115]),
                   ('AI 프로필 꾸미기', [326, 598, 677, 639])]
        returned = self.evaluate({'mode': 'done'}, profile, 'confirm:profile_save')
        self.assertEqual(returned['mode'], 'wait')
        self.assertEqual(returned['step'], 'wait:profile_returned')
        self.assertNotIn('box', returned)
        self.assertIn('확인해주세요', returned['text'])
        self.assertNotIn('저장됐', returned['text'])

    def test_profile_return_does_not_restart_editing_or_claim_save(self):
        profile = [('프로필 편집', [550, 73, 820, 120]),
                   ('AI 프로필 꾸미기', [324, 250, 677, 290])]
        for previous in ('wait:profile_camera', 'point:profile_album', 'wait:photo',
                         'confirm:profile_photo_preview', 'confirm:profile_save',
                         'wait:profile_returned'):
            with self.subTest(previous=previous):
                result = self.evaluate({}, profile, previous)
                self.assertEqual(result['step'], 'wait:profile_returned')
                self.assertNotIn('box', result)
                self.assertNotIn('편집’을', result['text'])
                self.assertNotIn('저장됐', result['text'])
        self.assertEqual(self.evaluate({}, profile)['step'], 'point:프로필 편집')

    def test_observed_star_ocr_syllable_preserves_exact_profile_controls(self):
        edit = ('프로필편집', [567, 73, 795, 115])
        with patch.object(ios, 'recognize', return_value=[edit, ('스 AI 프로필 꾸미기', [324, 597, 677, 639])]), patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', '', 'image')
            self.assertEqual(result['box'], edit[1])
            self.assertEqual(len(result['visual_anchors']), 2)
            model.assert_not_called()
        for text in ('스스 AI 프로필 꾸미기', '뉴스 AI 프로필 꾸미기', '스 AI 프로필 꾸미기 안내'):
            self.assertEqual(self.evaluate({'mode': 'unclear'}, [edit, (text, [324, 597, 677, 639])])['mode'], 'unclear')

    def test_pip_occluded_action_row_requires_unique_decoration_control(self):
        labels = [('프로필편집', [567, 73, 795, 115]),
                  ('>AI 프로필 꾸미기', [326, 598, 677, 639])]
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', '', 'image')
            self.assertEqual(result['box'], labels[0][1])
            self.assertEqual(len(result['visual_anchors']), 2)
            model.assert_not_called()
        for invalid in (labels[:1], labels + [labels[1]],
                        [labels[0], ('AI 프로필 꾸미기', [326, 50, 677, 90])]):
            self.assertEqual(self.evaluate({'mode': 'unclear'}, invalid)['mode'], 'unclear')

    def evaluate(self, raw, labels=None, previous=""):
        if labels is None:
            labels = [("카카오톡", [0, 0, 100, 50]), ("프로필 편집", [20, 100, 200, 160])]
        with patch.object(ios, "recognize", return_value=labels), patch.object(ios, "infer_raw", return_value=raw) as model:
            result = ios.analyze_ios("카카오톡 프로필 사진 변경", previous, "mock-jpeg")
            if model.called:
                self.assertEqual(model.call_args.kwargs["platform"], "실제 iPhone iOS 카카오톡")
            return result

    def test_unique_visible_label_uses_ocr_box(self):
        result = self.evaluate({"mode": "point", "label": "프로필 편집"})
        self.assertEqual(result["box"], [20, 100, 200, 160])

    def test_model_cannot_invent_coordinates(self):
        self.assertEqual(self.evaluate({"mode": "point", "label": "앨범", "box": [1, 2, 3, 4]})["mode"], "unclear")

    def test_duplicate_label_is_unclear(self):
        labels = [("프로필 편집", [0, 0, 100, 50]), ("프로필 편집", [200, 300, 400, 350])]
        self.assertEqual(self.evaluate({"mode": "point", "label": "프로필 편집"}, labels)["mode"], "unclear")

    def test_wait_never_returns_target(self):
        result = self.evaluate({"mode": "wait", "choice": "photo"})
        self.assertEqual(result["mode"], "wait")
        self.assertNotIn("box", result)
        self.assertEqual(self.evaluate({"mode": "point", "label": "프로필 편집"}, previous="wait:photo")["mode"], "wait")

    def test_final_button_requires_preview_context(self):
        labels = [("카카오톡", [0, 0, 100, 50]), ("완료", [20, 100, 200, 160])]
        self.assertEqual(self.evaluate({"mode": "confirm", "label": "완료"}, labels)["mode"], "unclear")

    def test_model_done_is_not_verified_completion(self):
        self.assertEqual(self.evaluate({"mode": "done"})["mode"], "unclear")

    def test_missing_or_sparse_ocr_does_not_call_model(self):
        for labels in ([], [('카카오톡', [0, 0, 100, 50])]):
            with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
                self.assertEqual(ios.analyze_ios('프사', '', 'image')['mode'], 'unclear')
                model.assert_not_called()

    def test_malformed_model_is_safe(self):
        for raw in (None, [], {}, {'mode': 'wait'}, {'mode': 'wait', 'choice': 'pay'},
                    {'mode': 'point', 'label': None}, {'mode': 'point', 'label': []}):
            with self.subTest(raw=raw):
                result = self.evaluate(raw)
                self.assertEqual(result['mode'], 'unclear')
                self.assertNotIn('box', result)

    def test_confirm_preview_and_invalid_ocr_boxes(self):
        labels = [('사진 미리보기', [0, 0, 100, 50]), ('완료', [800, 100, 950, 150])]
        self.assertEqual(self.evaluate({'mode': 'confirm', 'label': '완료'}, labels)['box'], [800, 100, 950, 150])
        for box in ([True, 0, 100, 100], [-1, 0, 100, 100], [0, 0, 1000, 1000], [100, 0, 0, 100]):
            self.assertEqual(self.evaluate({'mode': 'point', 'label': '프로필 편집'}, [('카카오톡', [0, 0, 100, 50]), ('프로필 편집', box)])['mode'], 'unclear')

    def test_photo_wait_survives_sparse_screen_and_provider_failure(self):
        self.assertEqual(self.evaluate({}, labels=[], previous='wait:photo')['step'], 'wait:photo')
        with patch.object(ios, 'recognize', side_effect=RuntimeError('OCR unavailable')):
            self.assertEqual(ios.analyze_ios('프사', 'wait:photo', 'image')['step'], 'wait:photo')
        with patch.object(ios, 'recognize', return_value=[('카카오톡', [0, 0, 100, 50]), ('앨범', [100, 100, 200, 150])]), patch.object(ios, 'infer_raw', side_effect=TimeoutError()):
            self.assertEqual(ios.analyze_ios('프사', 'wait:photo', 'image')['step'], 'wait:photo')

    def test_self_profile_wait_only_exits_on_unique_edit(self):
        self.assertEqual(self.evaluate({'mode': 'point', 'label': '프로필 편집'}, previous='wait:self_profile')['mode'], 'point')
        labels = [('카카오톡', [0, 0, 100, 50]), ('앨범', [100, 100, 200, 150])]
        self.assertEqual(self.evaluate({'mode': 'point', 'label': '앨범'}, labels, 'wait:self_profile')['mode'], 'wait')

    def test_photo_wait_exits_only_on_preview_confirm(self):
        labels = [('사진 미리보기', [0, 0, 100, 50]), ('완료', [800, 100, 950, 150])]
        self.assertEqual(self.evaluate({'mode': 'confirm', 'label': '완료'}, labels, 'wait:photo')['mode'], 'point')

    def test_titleless_self_profile_bottom_actions_skip_model(self):
        labels = [('나와의 채팅', [90, 850, 310, 900]), ('프로필 편집', [390, 850, 620, 900])]
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', '', 'no-image-stored')
            self.assertEqual(result['box'], [390, 850, 620, 900])
            self.assertEqual(result['visual_anchors'], [[390, 850, 620, 900], [90, 850, 310, 900]])
            model.assert_not_called()
        diag = ios.get_diagnostics()
        self.assertEqual(diag['reason'], 'profile_action_row')
        self.assertEqual(diag['ocr_count'], 2)
        self.assertTrue(diag['edit'] and diag['self_chat'])
        self.assertFalse(diag['explicit_profile'])
        self.assertNotIn('나와의 채팅', str(diag))

    def test_titleless_actions_require_unique_bottom_row_and_no_security(self):
        good = [('나와의 채팅', [90, 850, 310, 900]), ('프로필 편집', [390, 850, 620, 900])]
        cases = [good + [('프로필 편집', [400, 700, 620, 750])],
                 good + [('나와의 채팅', [90, 700, 310, 750])],
                 [('나와의 채팅', [90, 150, 310, 200]), ('프로필 편집', [390, 150, 620, 200])],
                 [('나와의 채팅', [90, 600, 310, 650]), good[1]],
                 [good[0], ('프로필 편집', None)],
                 good + [('비밀번호', [0, 0, 200, 80])]]
        for labels in cases:
            with self.subTest(labels=labels):
                self.assertNotIn('box', self.evaluate({}, labels))

    def test_timeout_diagnostics_contains_no_provider_exception(self):
        labels = [('카카오톡', [0, 0, 100, 50]), ('앨범', [100, 100, 200, 150])]
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw', side_effect=TimeoutError('private-provider-detail')):
            result = ios.analyze_ios('프사', '', 'private-image')
        self.assertEqual(result['mode'], 'unclear')
        self.assertEqual(ios.get_diagnostics()['reason'], 'model_timeout')
        self.assertNotIn('private', str(ios.get_diagnostics()))

    def test_current_top_edit_layout_accepts_chat_icon_ocr_prefix(self):
        labels = [('프로필 편집', [567, 73, 794, 115]),
                  ('ㅇ 나와의 채팅', [135, 652, 409, 693]),
                  ('새게시물', [665, 652, 851, 693])]
        with patch.object(ios, 'recognize', return_value=labels), patch.object(ios, 'infer_raw') as model:
            result = ios.analyze_ios('프사', '', 'fixture')
            self.assertEqual(result['box'], labels[0][1])
            self.assertEqual(len(result['visual_anchors']), 3)
            model.assert_not_called()
        self.assertEqual(ios.get_diagnostics()['reason'], 'profile_top_edit_layout')
        # A chat message or wrong row must not establish the actual control set.
        for changed in [labels[:2], labels + [labels[0]],
                        [labels[0], ('ㅇ 나와의 채팅', [135, 250, 409, 290]), labels[2]]]:
            with self.subTest(labels=changed):
                self.assertNotIn('box', self.evaluate({}, changed))

    def test_picker_transition_wait_never_reuses_header_anchors(self):
        labels = [('사진 선택', (100, 60, 400, 120)), ('최근 항목', (100, 150, 400, 220))]
        result = self.evaluate({}, labels)
        self.assertEqual(result['mode'], 'wait')
        self.assertNotIn('visual_anchors', result)
        self.assertNotIn('box', result)


if __name__ == "__main__":
    unittest.main()
