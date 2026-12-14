"""Synthetic echo exclusion; actual PiP scaling/controls still need a device test."""
import base64
import io
import unittest
from PIL import Image, ImageDraw
from pip_visual_mask import mask_guidance_window


def encode(image):
    data = io.BytesIO(); image.save(data, 'JPEG', quality=85)
    return base64.b64encode(data.getvalue()).decode('ascii')


class PiPMaskTests(unittest.TestCase):
    def test_native_corner_clipping_leaves_four_separate_edges(self):
        screen=Image.new('RGB',(472,1024),(120,130,140))
        d=ImageDraw.Draw(screen);color=(100,216,182)
        d.rectangle((72,680,459,970),fill=(25,25,25))
        for a,b,w in [((88,684),(443,684),9),((89,966),(442,966),9),
                      ((76,696),(76,954),9),((454,697),(454,954),10)]:
            d.line((a,b),fill=color,width=w)
        _,boxes=mask_guidance_window(encode(screen))
        self.assertEqual(len(boxes),1)
        self.assertLessEqual(boxes[0][0],72)
        self.assertGreaterEqual(boxes[0][2],459)

    def test_ios_composited_border_color_survives_resize_and_jpeg(self):
        for color in ((100,216,182),(110,210,180)):
            screen = Image.new('RGB', (1179,2556), (120,130,140))
            d=ImageDraw.Draw(screen)
            d.rounded_rectangle((180,1698,1147,2425),radius=85,
                                fill=(25,25,25),outline=color,width=24)
            screen.thumbnail((1024,1024))
            result, boxes = mask_guidance_window(encode(screen))
            self.assertEqual(len(boxes),1)
            image=Image.open(io.BytesIO(base64.b64decode(result)))
            self.assertLess(sum(image.getpixel((200,800))),90)

    def test_relocated_scaled_window_is_masked_without_moving_original_controls(self):
        for box in ((50, 620, 450, 920), (180, 200, 420, 380), (10, 700, 210, 850)):
            with self.subTest(box=box):
                screen = Image.new('RGB', (480, 1040), (110, 120, 130))
                draw = ImageDraw.Draw(screen)
                draw.rectangle((280, 70, 380, 110), fill='white')
                draw.rectangle(box, fill=(20, 20, 20), outline=(0, 220, 180), width=8)
                draw.text((box[0]+20, box[1]+35), 'PROFILE EDIT', fill='white')
                result, boxes = mask_guidance_window(encode(screen))
                self.assertEqual(len(boxes), 1)
                actual = Image.open(io.BytesIO(base64.b64decode(result)))
                self.assertLess(sum(actual.getpixel((box[0]+25, box[1]+40))), 90)
                self.assertGreater(min(actual.getpixel((320, 90))), 240)
                self.assertEqual(actual.size, screen.size)

    def test_no_marker_solid_photo_or_single_stripe_does_not_mask(self):
        for shape in ('none', 'solid', 'stripe'):
            screen = Image.new('RGB', (480, 1040), (110, 120, 130))
            draw = ImageDraw.Draw(screen)
            if shape == 'solid':draw.rectangle((50, 620, 450, 920), fill=(0, 220, 180))
            if shape == 'stripe':draw.line((50, 620, 450, 620), fill=(0, 220, 180), width=8)
            encoded = encode(screen)
            self.assertEqual(mask_guidance_window(encoded), (encoded, []))

    def test_partial_playback_controls_leave_three_sides_and_partial_fourth(self):
        screen = Image.new('RGB', (480, 1040), (110, 120, 130))
        draw = ImageDraw.Draw(screen)
        draw.rounded_rectangle((50, 620, 450, 920), radius=12, fill=(20, 20, 20), outline=(0, 220, 180), width=8)
        draw.rectangle((150, 615, 340, 640), fill='black')
        self.assertEqual(len(mask_guidance_window(encode(screen))[1]), 1)


if __name__ == '__main__':unittest.main()
