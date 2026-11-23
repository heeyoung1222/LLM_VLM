"""Verify two OCR-grounded control regions; never use a whole-screen fuzzy hash."""
import base64
import io
from PIL import Image, ImageChops


def anchors_match(before, after, boxes):
    if not isinstance(boxes, list) or not 2 <= len(boxes) <= 4:
        return False
    if any(not isinstance(box, list) or len(box) != 4 or
           not all(type(v) is int and 0 <= v <= 1000 for v in box) for box in boxes):
        return False
    if len({tuple(box) for box in boxes}) != len(boxes):
        return False
    try:
        with Image.open(io.BytesIO(base64.b64decode(before, validate=True))) as old_file, Image.open(io.BytesIO(base64.b64decode(after, validate=True))) as new_file:
            if old_file.size != new_file.size:
                return False
            old, new = old_file.convert('RGB'), new_file.convert('RGB')
            width, height = old.size
            for box in boxes:
                if (not isinstance(box, list) or len(box) != 4 or
                    not all(type(v) is int and 0 <= v <= 1000 for v in box) or
                    box[2] - box[0] < 12 or box[3] - box[1] < 10):
                    return False
                crop = (max(0, int(box[0] * width / 1000)),
                        max(0, int(box[1] * height / 1000)),
                        min(width, int(box[2] * width / 1000)),
                        min(height, int(box[3] * height / 1000)))
                histogram = ImageChops.difference(old.crop(crop), new.crop(crop)).histogram()
                samples = sum(histogram)
                mean = sum((index % 256) * count for index, count in enumerate(histogram)) / samples
                large = sum(count for index, count in enumerate(histogram) if index % 256 > 12) / samples
                if mean > 1.5 or large > 0.005:
                    return False
            return True
    except Exception:
        return False
