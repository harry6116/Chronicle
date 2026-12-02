import os
import subprocess
import sys
import tempfile
import types
import unittest
import zipfile

from chronicle_app.services.exporters import (
    dispatch_save,
    save_docx,
    save_epub,
    save_pdf,
    should_reject_transformed_content,
)


class ExportersTest(unittest.TestCase):
    def test_save_pdf_falls_back_to_plain_text_when_html_write_fails(self):
        events = []

        class FakePdf:
            def add_page(self):
                events.append("add_page")

            def set_auto_page_break(self, auto=True, margin=15):
                events.append(("page_break", auto, margin))

            def set_font(self, family, size=11):
                events.append(("font", family, size))

            def set_title(self, value):
                events.append(("title", value))

            def set_author(self, value):
                events.append(("author", value))

            def set_creator(self, value):
                events.append(("creator", value))

            def set_subject(self, value):
                events.append(("subject", value))

            def set_keywords(self, value):
                events.append(("keywords", value))

            def write_html(self, _content):
                raise RuntimeError("html unsupported")

            def multi_cell(self, width, height, text=""):
                events.append(("multi_cell", width, height, text))

            def output(self, path):
                events.append(("output", path))

        save_pdf(
            "/tmp/out.pdf",
            "Body",
            large_print=True,
            fpdf_cls=FakePdf,
            sanitize_latin1_fn=lambda text: f"safe:{text}",
            title="Sample PDF",
        )

        self.assertIn(("font", "Helvetica", 18), events)
        self.assertIn(("title", "Sample PDF"), events)
        self.assertIn(("author", "Chronicle"), events)
        self.assertTrue(any(event[0] == "subject" and "Untagged PDF output" in event[1] for event in events))
        self.assertIn(("multi_cell", 0, 16, "safe:Body"), events)

    def test_save_docx_maps_headings_and_bullets(self):
        class FakeDoc:
            def __init__(self):
                self.calls = []

            def add_heading(self, text, level=1):
                self.calls.append(("heading", level, text))

            def add_paragraph(self, text, style=None):
                self.calls.append(("paragraph", style, text))

            def save(self, path):
                self.calls.append(("save", path))

        fake_doc = FakeDoc()
        fake_docx = types.SimpleNamespace(Document=lambda *args, **kwargs: fake_doc)

        save_docx("/tmp/out.docx", "# Title\n- Bullet\nPlain", docx_module=fake_docx)

        self.assertIn(("heading", 1, "Title"), fake_doc.calls)
        self.assertIn(("paragraph", "List Bullet", "Bullet"), fake_doc.calls)
        self.assertIn(("paragraph", None, "Plain"), fake_doc.calls)

    def test_save_docx_maps_numbered_lists_and_pipe_tables(self):
        class FakeCell:
            def __init__(self):
                self.text = ""

        class FakeTable:
            def __init__(self, rows, cols, calls):
                self._cells = [[FakeCell() for _ in range(cols)] for _ in range(rows)]
                calls.append(("table", rows, cols))

            def cell(self, row, col):
                return self._cells[row][col]

        class FakeDoc:
            def __init__(self):
                self.calls = []

            def add_paragraph(self, text, style=None):
                self.calls.append(("paragraph", style, text))

            def add_table(self, rows, cols):
                return FakeTable(rows, cols, self.calls)

            def save(self, path):
                self.calls.append(("save", path))

        fake_doc = FakeDoc()
        fake_docx = types.SimpleNamespace(Document=lambda *args, **kwargs: fake_doc)

        save_docx(
            "/tmp/out.docx",
            "1. First\n| Name | Value |\n| --- | --- |\n| Alpha | Beta |",
            docx_module=fake_docx,
        )

        self.assertIn(("paragraph", "List Number", "First"), fake_doc.calls)
        self.assertIn(("table", 2, 2), fake_doc.calls)

    def test_save_docx_honors_page_break_marker(self):
        class FakeDoc:
            def __init__(self):
                self.calls = []

            def add_heading(self, text, level=1):
                self.calls.append(("heading", level, text))

            def add_page_break(self):
                self.calls.append(("page_break",))

            def add_paragraph(self, text, style=None):
                self.calls.append(("paragraph", style, text))

            def save(self, path):
                self.calls.append(("save", path))

        fake_doc = FakeDoc()
        fake_docx = types.SimpleNamespace(Document=lambda *args, **kwargs: fake_doc)

        save_docx("/tmp/out.docx", "# Title\n[[PAGE BREAK]]\nPlain", docx_module=fake_docx)

        self.assertIn(("page_break",), fake_doc.calls)
        self.assertIn(("paragraph", None, "Plain"), fake_doc.calls)

    def test_save_epub_creates_chapters_from_h2_breaks(self):
        written = {}

        class FakeBook:
            def __init__(self):
                self.items = []
                self.spine = []

            def set_identifier(self, value):
                self.identifier = value

            def set_title(self, value):
                self.title = value

            def set_language(self, value):
                self.language = value

            def add_item(self, item):
                self.items.append(item)

        class FakeHtml:
            def __init__(self, title, file_name, lang):
                self.title = title
                self.file_name = file_name
                self.lang = lang
                self.content = ""

        fake_epub = types.SimpleNamespace(
            EpubBook=FakeBook,
            EpubHtml=FakeHtml,
            EpubNcx=lambda: "ncx",
            EpubNav=lambda: "nav",
            write_epub=lambda path, book, opts: written.update({"path": path, "book": book, "opts": opts}),
        )

        save_epub(
            "/tmp/out.epub",
            "Book",
            "<h2>One</h2><p>A</p><h2>Two</h2><p>B</p>",
            lang_code="en",
            text_dir="ltr",
            epub_module=fake_epub,
            time_module=types.SimpleNamespace(time=lambda: 1000),
        )

        self.assertEqual(written["path"], "/tmp/out.epub")
        html_items = [item for item in written["book"].items if isinstance(item, FakeHtml)]
        self.assertEqual(len(html_items), 2)
        self.assertEqual(html_items[0].title, "One")
        self.assertEqual(html_items[1].title, "Two")

    def test_epub_preserves_table_captions_and_links_across_chapters(self):
        from lxml import etree

        content = (
            '<main><section id="article"><h2>Article</h2>'
            '<p><a href="#notes">See notes</a></p>'
            '<table><caption>Arrivals</caption><tr><td>Canberra</td></tr></table></section>'
            '<section id="notes"><h2>Notes</h2><p id="source">Harbour register</p>'
            '<p><a href="#article">Back to article</a></p></section></main>'
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "book.epub")
            result = subprocess.run(
                [sys.executable, "-c",
                 "import sys; from ebooklib import epub; "
                 "from chronicle_core import sanitize_model_output; "
                 "from chronicle_app.services.exporters import save_epub; "
                 "save_epub(sys.argv[1], 'Shipping news', "
                 "sanitize_model_output(sys.argv[2], 'epub'), epub_module=epub)",
                 path, content],
                capture_output=True, text=True, timeout=20,
            )
            if "No module named 'ebooklib'" in result.stderr:
                self.skipTest("EbookLib is required for EPUB export")
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(path) as book:
                chapters = sorted(name for name in book.namelist() if "/chap_" in name)
                self.assertEqual(len(chapters), 2)
                first, second = (etree.fromstring(book.read(name)) for name in chapters)

        namespace = {"x": "http://www.w3.org/1999/xhtml"}
        self.assertEqual(first.xpath("string(.//x:caption)", namespaces=namespace), "Arrivals")
        self.assertEqual(first.xpath("string(.//x:td)", namespaces=namespace), "Canberra")
        self.assertEqual(first.xpath("string(.//x:a/@href)", namespaces=namespace), "chap_2.xhtml#notes")
        self.assertEqual(second.xpath("string(.//x:a/@href)", namespaces=namespace), "chap_1.xhtml#article")
        self.assertTrue(first.xpath(".//*[@id='article']"))
        self.assertTrue(second.xpath(".//*[@id='notes']"))

    def test_dispatch_save_writes_json_and_csv_formats(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = os.path.join(tmpdir, "out.json")
            csv_path = os.path.join(tmpdir, "out.csv")
            base_cfg = {
                "modernize_punctuation": False,
                "unit_conversion": False,
                "abbrev_expansion": False,
                "merge_files": False,
            }

            dispatch_save(
                {**base_cfg, "format_type": "json"},
                json_path,
                ['```json\n{"a":1}\n```'],
                "Title",
                sanitize_model_output_fn=lambda content, fmt, *_args: content,
                apply_modern_punctuation_fn=lambda content: content,
                apply_modern_currency_fn=lambda content: content,
                apply_expanded_abbreviations_fn=lambda content: content,
                strip_synthetic_page_filename_headings_fn=lambda content, fmt: content,
                get_output_lang_code_fn=lambda cfg: "en",
                get_output_text_direction_fn=lambda cfg: "ltr",
                save_docx_fn=lambda *args, **kwargs: None,
                save_pdf_fn=lambda *args, **kwargs: None,
                save_epub_fn=lambda *args, **kwargs: None,
            )

            dispatch_save(
                {**base_cfg, "format_type": "csv"},
                csv_path,
                ["```csv\nA,B\n1,2\n```"],
                "Title",
                sanitize_model_output_fn=lambda content, fmt, *_args: content,
                apply_modern_punctuation_fn=lambda content: content,
                apply_modern_currency_fn=lambda content: content,
                apply_expanded_abbreviations_fn=lambda content: content,
                strip_synthetic_page_filename_headings_fn=lambda content, fmt: content,
                get_output_lang_code_fn=lambda cfg: "en",
                get_output_text_direction_fn=lambda cfg: "ltr",
                save_docx_fn=lambda *args, **kwargs: None,
                save_pdf_fn=lambda *args, **kwargs: None,
                save_epub_fn=lambda *args, **kwargs: None,
            )

            with open(json_path, "r", encoding="utf-8") as fh:
                json_content = fh.read()
            with open(csv_path, "r", encoding="utf-8") as fh:
                csv_content = fh.read()
            self.assertIn('"a": 1', json_content)
            self.assertEqual(csv_content, "A,B\n1,2")

    def test_dispatch_save_preserves_raw_content_when_transform_shrinks_too_far(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            txt_path = os.path.join(tmpdir, "out.txt")
            raw = ("alpha beta gamma delta\n" * 4000).strip()

            dispatch_save(
                {"format_type": "csv", "modernize_punctuation": False, "unit_conversion": False, "abbrev_expansion": False, "merge_files": False},
                txt_path,
                [raw],
                "Title",
                sanitize_model_output_fn=lambda content, fmt, *_args: "tiny",
                apply_modern_punctuation_fn=lambda content: content,
                apply_modern_currency_fn=lambda content: content,
                apply_expanded_abbreviations_fn=lambda content: content,
                strip_synthetic_page_filename_headings_fn=lambda content, fmt: content,
                get_output_lang_code_fn=lambda cfg: "en",
                get_output_text_direction_fn=lambda cfg: "ltr",
                save_docx_fn=lambda *args, **kwargs: None,
                save_pdf_fn=lambda *args, **kwargs: None,
                save_epub_fn=lambda *args, **kwargs: None,
            )

            with open(txt_path, "r", encoding="utf-8") as fh:
                content = fh.read()
            self.assertEqual(content, raw)

    def test_cleanup_detects_a_small_table_row_or_caption_loss(self):
        body = '<p>Most of the article survives unchanged.</p>' * 30
        table = '<table><tr><th>Destination</th><th>Fare</th></tr><tr><td>Perth</td><td>£18</td></tr></table>'
        figure = '<figure><img alt="Aircraft over the coast"><figcaption>Perth air service.</figcaption></figure>'
        footer = '<footer>Authorised Version C2025C00041</footer>'
        original = body + table + figure + footer
        self.assertTrue(should_reject_transformed_content(original, original.replace('<td>£18</td>', '<td></td>'), fmt='html'))
        self.assertTrue(should_reject_transformed_content(original, original.replace(figure, ''), fmt='epub'))
        self.assertTrue(should_reject_transformed_content(original, original.replace(footer, ''), fmt='html'))
        self.assertFalse(should_reject_transformed_content(original, original.replace('><tr>', '>\n<tr>'), fmt='html'))

    def test_cleanup_detects_small_losses_in_every_output_format(self):
        cases = {
            "html": ("<p>Keep this.</p><p>Return by Friday.</p>", "<p>Keep this.</p>"),
            "epub": ("<p>Keep this.</p><p>Return by Friday.</p>", "<p>Keep this.</p>"),
            "docx": ("## Report\nKeep this.\nReturn by Friday.", "## Report\nKeep this."),
            "pdf": ("<p>Keep this.</p><p>Return by Friday.</p>", "<p>Keep this.</p>"),
            "md": ("## Report\nKeep this.\nReturn by Friday.", "## Report\nKeep this."),
            "txt": ("Keep this.\nReturn by Friday.", "Keep this."),
            "csv": ("Name,Amount\nRae,7\nKai,9", "Name,Amount\nRae,7"),
            "json": ('{"paid": false, "due": 0}', '{"paid": false}'),
        }
        for fmt, (original, shortened) in cases.items():
            with self.subTest(fmt=fmt):
                self.assertTrue(should_reject_transformed_content(original, shortened, fmt=fmt))

    def test_cleanup_allows_formatting_and_additions_without_loss(self):
        cases = {
            "html": ("<p>First &amp; last.</p>", "<section><p>First &amp; last.</p><p>Added.</p></section>"),
            "md": ("**Text.**", "Text."),
            "csv": ('Name,Amount\nRae,7', '"Name","Amount"\r\n"Rae",7'),
            "json": ('{"paid":false,"due":0}', '{\n"due":0, "paid":false\n}'),
        }
        for fmt, (original, changed) in cases.items():
            with self.subTest(fmt=fmt):
                self.assertFalse(should_reject_transformed_content(original, changed, fmt=fmt))

    def test_should_reject_transformed_content_flags_large_visible_text_drop(self):
        raw = ("alpha beta gamma delta\n" * 4000).strip()
        self.assertTrue(should_reject_transformed_content(raw, "tiny", fmt="csv"))


if __name__ == "__main__":
    unittest.main()
