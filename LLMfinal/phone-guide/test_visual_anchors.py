import base64
import io
import threading
import unittest
from PIL import Image, ImageDraw
from iphone_relay_state import RelayState
from test_iphone_relay import settled
from visual_anchors import anchors_match

BOXES = [[100, 700, 400, 800], [600, 700, 900, 800]]


def frame(background='white', changed=False):
    canvas = Image.new('RGB', (300, 600), background)
    draw = ImageDraw.Draw(canvas)
    for index, box in enumerate(BOXES):
        crop = tuple(round(v * (300 if i % 2 == 0 else 600) / 1000) for i, v in enumerate(box))
        draw.rectangle(crop, fill='white', outline='black', width=4)
        if changed and index == 0:
            draw.rectangle((crop[0]+5,crop[1]+5,crop[2]-5,crop[3]-5),fill='black')
    output = io.BytesIO(); canvas.save(output,'JPEG',quality=95)
    return base64.b64encode(output.getvalue()).decode()


class AnchorTests(unittest.TestCase):
    def test_background_change_keeps_two_unchanged_controls(self):
        self.assertTrue(anchors_match(frame(), frame('#ddddee'), BOXES))
        self.assertFalse(anchors_match(frame(), frame(changed=True), BOXES))
        self.assertFalse(anchors_match(frame(), frame(), [BOXES[0]]))
        self.assertFalse(anchors_match(frame(), frame(), [[[1]], BOXES[0]]))

    def test_delayed_result_revalidated_and_kept_until_control_changes(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set(); release.wait(1)
            return {'mode':'point','box':BOXES[0],'visual_anchors':BOXES,'text':'edit'}
        state = RelayState(analyze)
        state.submit(1,'프사',frame()); self.assertTrue(started.wait(1))
        state.submit(2,'프사',frame('#ddddee')); release.set()
        first = settled(state); self.assertEqual(first['action'],'move')
        state.submit(3,'프사',frame('#eeeeff'))
        self.assertEqual(state.current()['command_id'],first['command_id'])
        self.assertEqual(state.current()['frame_id'],3)
        self.assertEqual(state.anchor_reuses,1)
        # Hold the next analysis so the immediate cancellation can be observed.
        release.clear(); state.submit(4,'프사',frame(changed=True))
        self.assertEqual(state.current()['action'],'clear'); release.set(); settled(state)

    def test_stop_discards_even_identical_visual_controls(self):
        started, release = threading.Event(), threading.Event()
        def analyze(*args):
            started.set(); release.wait(1)
            return {'mode':'point','box':BOXES[0],'visual_anchors':BOXES}
        state = RelayState(analyze)
        state.submit(1,'프사',frame()); self.assertTrue(started.wait(1))
        state.stop(); release.set()
        self.assertEqual(settled(state)['action'],'clear')


if __name__=='__main__':
    unittest.main()
