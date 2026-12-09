import subprocess
import sys
import tempfile
import unittest


class PhotoDetailTests(unittest.TestCase):
    def test_small_writing_gets_a_close_up_without_replacing_the_photo(self):
        # Native dependencies must be loaded independently of the GUI stubs.
        with tempfile.TemporaryDirectory() as root:
            run = subprocess.run([sys.executable, "-c", """
from io import BytesIO
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
from chronicle_app.services.document_processors import process_img
from chronicle_app.services.photo_details import build_photo_detail_views

folder = Path(sys.argv[1])
fine = folder / "small.jpg"
photo = Image.new("RGB", (2400, 1800), (236, 228, 210))
draw = ImageDraw.Draw(photo)
draw.text((1700, 1230), "Reference 8475. Fold here.", font=ImageFont.load_default(size=17), fill=(27, 36, 83))
draw.text((1700, 1270), "Keep this small note intact.", font=ImageFont.load_default(size=17), fill=(27, 36, 83))
photo.save(fine)
before = fine.read_bytes()
views = build_photo_detail_views(fine)
assert 1 <= len(views) <= 3, len(views)
label, data = views[0]
assert "same photo" in label.lower() and "lower right" in label.lower(), label
with Image.open(BytesIO(data)) as zoom:
    assert zoom.mode == "RGB" and max(zoom.size) <= 1200
    assert zoom.width > 400
assert fine.read_bytes() == before

def scan(prompt, mode):
    def build_payload(model, instruction, path=None, mime=None, file_bytes=None):
        if path:
            with Image.open(path) as full:
                assert full.size == photo.size
                return [{"kind":"overview", "instruction":instruction}]
        return [{"kind":"detail", "instruction":instruction, "data":file_bytes}]
    payloads = []
    keys = []
    process_img(None, str(fine), "reading.html", "html", prompt, "gpt",
                None, [], lambda _: None, enhance_image_fn=lambda path: path,
                build_payload_fn=build_payload, build_request_cache_key_fn=lambda *args: keys.append(args) or args,
                sha256_file_fn=lambda path: "fixed-source-hash",
                stream_with_cache_fn=lambda key, request, *args, **kwargs: request(),
                generate_retry_fn=lambda client, model, payload, **kwargs: payloads.append(payload),
                photo_processing=mode)
    assert len(payloads) == 1 and payloads[0][0]["kind"] == "overview"
    return payloads[0], keys[0]

for profile in ("General document", "HANDWRITTEN PAGE RULES:", "REPORT RULES:", "MILITARY RULES:"):
    automatic, auto_key = scan(profile, "auto")
    explicit, explicit_key = scan(profile, "colour")
    assert len(automatic) == 1 + len(views) and all(part["kind"] == "detail" for part in automatic[1:])
    assert len(explicit) == 1 and auto_key != explicit_key

for name, size, position, font_size, first, second, expected in (
    ("report", (2800, 2100), (1000, 1550), 19, "Appendix 5237", "Confirmed copies retained", "lower centre"),
    ("label", (2100, 2800), (245, 430), 18, "Box number 4079", "Contents checked today", "upper left"),
):
    sample = folder / f"{name}.jpg"
    sample_photo = Image.new("RGB", size, (236, 228, 210))
    sample_draw = ImageDraw.Draw(sample_photo)
    sample_draw.text((220, 140), f"{name.title()} overview", fill="#141E30", font=ImageFont.load_default(size=86))
    x, y = position
    font = ImageFont.load_default(size=font_size)
    sample_draw.text((x,y), first, font=font, fill="#3F4D69")
    sample_draw.text((x,y+font_size*2), second, font=font, fill="#3F4D69")
    sample_photo.save(sample)
    assert any(expected in label for label, _ in build_photo_detail_views(sample)), name

plain = folder / "plain.jpg"
photo = Image.new("RGB", (2400, 1800), "white")
draw = ImageDraw.Draw(photo)
draw.text((300, 400), "Large print", font=ImageFont.load_default(size=112), fill="black")
for y in range(750, 1500, 115):
    draw.line((200,y,2000,y), fill="black", width=5)
photo.save(plain)
assert build_photo_detail_views(plain) == []
""", root], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
