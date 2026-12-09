"""Supplement document photographs with bounded views of likely small writing."""

import hashlib
import io
from collections import Counter, defaultdict

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover - optional in lightweight environments
    cv2 = None
    np = None


def _rank_regions(preview):
    gray = cv2.cvtColor(np.asarray(preview), cv2.COLOR_RGB2GRAY)
    # Local dark strokes are more useful than an absolute ink threshold on
    # unevenly lit paper. Restrict evidence to small, repeated marks.
    strokes = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, np.ones((13, 13), dtype=np.uint8))
    mask = cv2.threshold(strokes, 23, 255, cv2.THRESH_BINARY)[1]
    _, _, stats, centres = cv2.connectedComponentsWithStats(mask, connectivity=8)
    regions = defaultdict(list)
    for (_, _, width, height, area), (x, y) in zip(stats[1:], centres[1:]):
        if 2 <= width <= 18 and 4 <= height <= 13 and 5 <= area <= 115:
            region = (min(2, int(y * 3 / preview.height)), min(2, int(x * 3 / preview.width)))
            regions[region].append(int(y))
    def score_line_groups(positions):
        # Offset the bins as well as using the regular grid so a line
        # straddling a boundary can still count as one cluster.
        scores = []
        for shift in (0, 6):
            bins = Counter((y + shift) // 12 for y in positions)
            scores.append(sum(count for count in bins.values() if count >= 3))
        return max(scores)

    scores = {region: score_line_groups(positions) for region, positions in regions.items()}
    ranked = sorted(scores, key=lambda region: (-scores[region], region))
    return sorted(region for region in ranked[:3] if scores[region] >= 7)


def build_photo_detail_views(path):
    """Use the original pixels for crops, keeping the overview available."""
    if cv2 is None:
        return []
    try:
        from PIL import Image, ImageOps

        with Image.open(path) as source:
            if max(source.size) < 640:
                return []
            image = ImageOps.exif_transpose(source).convert("RGB")
    except (ImportError, OSError):
        return []
    preview = image.copy()
    preview.thumbnail((1600, 1600))
    padding = 0.035
    rows = ("upper", "middle", "lower")
    columns = ("left", "centre", "right")
    views = []
    for row, column in _rank_regions(preview):
        start_x = max(0, round(image.width * (column / 3 - padding)))
        end_x = min(image.width, round(image.width * ((column + 1) / 3 + padding)))
        start_y = max(0, round(image.height * (row / 3 - padding)))
        end_y = min(image.height, round(image.height * ((row + 1) / 3 + padding)))
        detail = image.crop((start_x, start_y, end_x, end_y))
        scale = min(2.0, 1200 / max(detail.size))
        size = (max(1, round(detail.width * scale)), max(1, round(detail.height * scale)))
        detail = detail.resize(size, Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        detail.save(buffer, "JPEG", quality=88, subsampling=0)
        label = (
            f"Close-up of the {rows[row]} {columns[column]} of the same photo. "
            "Use it to read small writing and use the overview for reading order. "
            "Transcribe each entry once and mark uncertain characters."
        )
        views.append((label, buffer.getvalue()))
    return views


def photo_detail_fingerprint(source_hash, views):
    if not views:
        return source_hash
    digest = hashlib.sha256(source_hash.encode("ascii"))
    for label, content in views:
        digest.update(hashlib.sha256(label.encode("utf-8")).digest())
        digest.update(hashlib.sha256(content).digest())
    return digest.hexdigest()


def append_photo_detail_views(contents, views, model, build_payload_fn):
    for label, content in views:
        if "claude" in model or "gpt" in model:
            contents.extend(build_payload_fn(model, label, file_bytes=content, mime="image/jpeg"))
        else:
            from google.genai import types
            contents.extend([label, types.Part.from_bytes(data=content, mime_type="image/jpeg")])
    return contents
