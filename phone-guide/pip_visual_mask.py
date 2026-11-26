"""Mask only a four-sided PiP marker before OCR; preserve screen coordinates."""
import base64
import io
import cv2
import numpy as np
from PIL import Image, ImageDraw


def mask_guidance_window(encoded):
    image = Image.open(io.BytesIO(base64.b64decode(encoded, validate=True))).convert('RGB')
    pixels = np.asarray(image)
    red, green, blue = (pixels[:, :, i].astype(np.int16) for i in range(3))
    marker = ((red < 85) & (green > 140) & (blue > 100)
              & (green - blue > 10) & (green - blue < 85)
              & (green - red > 90)).astype(np.uint8)
    contours, _ = cv2.findContours(marker, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    width, height = image.size
    boxes = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if not (max(40, width*.18) <= w < width*.99 and height*.08 <= h < height*.75
                and 1.15 <= w/h <= 1.55):
            continue
        region = marker[y:y+h, x:x+w]
        band = max(2, round(min(w, h)*.07))
        # Thin colored border on every side, not a solid photo or a lone stripe.
        sides = [region[:band, :].any(axis=0).mean(), region[-band:, :].any(axis=0).mean(),
                 region[:, :band].any(axis=1).mean(), region[:, -band:].any(axis=1).mean()]
        if min(sides) < .2 or sum(side >= .65 for side in sides) < 3 or region.mean() > .45:
            continue
        pad = max(3, round(min(w, h)*.025))
        boxes.append([max(0, x-pad), max(0, y-pad), min(width, x+w+pad), min(height, y+h+pad)])
    if not boxes:
        return encoded, []
    draw = ImageDraw.Draw(image)
    for box in boxes:
        draw.rectangle(box, fill=(20, 20, 20))
    output = io.BytesIO()
    image.save(output, 'JPEG', quality=94)
    return base64.b64encode(output.getvalue()).decode('ascii'), boxes
