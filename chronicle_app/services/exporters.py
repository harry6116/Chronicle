import csv
import io
import json
from collections import Counter
from html import escape, unescape
import os
import re
import time
from unicodedata import normalize
from urllib.parse import unquote


def strip_export_fence(content, fmt):
    match = re.fullmatch(
        rf"\s*```(?:{re.escape(fmt)})?[ \t]*\r?\n(.*?)\r?\n```\s*",
        str(content or ""), re.IGNORECASE | re.DOTALL,
    )
    return match.group(1) if match else str(content or "")


def _approx_visible_text(content, *, fmt):
    text = strip_export_fence(content, fmt)
    if fmt in {"html", "epub", "pdf"}:
        text = re.sub(r"<(script|style|head)\b[^>]*>.*?</\1>", " ", text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = unescape(text)
    return " ".join(text.split())


def protected_html_content_changed(raw_content, transformed_content, *, fmt):
    """Detect dropped or altered content that a document-length check can miss."""
    if fmt not in {"html", "epub", "pdf"} or raw_content == transformed_content or not raw_content:
        return False
    if not re.search(r"<(?:table|caption|figure|figcaption|img|footer|cite|a)\b|doc-footnote", raw_content, re.IGNORECASE):
        return False
    from lxml import html

    def clean(value):
        return " ".join(value.translate(str.maketrans("‘’“”–—", "''\"\"--")).split())

    def inventory(content):
        root = html.fragment_fromstring(content or "", create_parent="div")
        protected = Counter()
        for row in root.xpath(".//table//tr"):
            cells = tuple((clean(cell.text_content()), cell.get("rowspan", "1"), cell.get("colspan", "1"))
                          for cell in row.xpath("./th|./td"))
            if cells:
                protected[("row", cells)] += 1
        for block in root.xpath(".//caption|.//figcaption|.//footer|.//cite|.//*[@role='doc-footnote']"):
            text = clean(block.text_content())
            if text:
                protected[(block.tag, text)] += 1
        for image in root.xpath(".//img[@alt]|.//*[@role='img' and @aria-label]"):
            alt = clean(image.get("alt") or image.get("aria-label", ""))
            if alt:
                protected[("alternative text", alt)] += 1
        targets = set(root.xpath(".//*[@id]/@id"))
        for link in root.xpath(".//a[@href and not(ancestor::nav)]"):
            href = link.get("href").strip()
            if href and not link.get("class", "").startswith("skip-link"):
                protected[("link", href, clean(link.text_content()))] += 1
                if href.startswith("#") and unquote(href[1:]) in targets:
                    protected[("link target", unquote(href[1:]))] += 1
        return protected

    return bool(inventory(raw_content) - inventory(transformed_content))


def _structured_content(content, fmt):
    text = strip_export_fence(content, fmt).strip()
    if fmt == "json":
        return json.dumps(json.loads(text), sort_keys=True, ensure_ascii=False)
    return tuple(tuple(row) for row in csv.reader(io.StringIO(text), strict=True) if row)


def assess_transformed_content(raw_content, transformed_content, *, fmt, min_visible_ratio=0.72, min_raw_visible_chars=12000):
    raw_visible = _approx_visible_text(raw_content, fmt=fmt)
    new_visible = _approx_visible_text(transformed_content, fmt=fmt)
    raw_len = len(raw_visible)
    new_len = len(new_visible)
    ratio = new_len / raw_len if raw_len else 1.0
    changed = False
    if raw_content != transformed_content:
        if fmt in {"csv", "json"}:
            try:
                changed = _structured_content(raw_content, fmt) != _structured_content(transformed_content, fmt)
            except (ValueError, csv.Error):
                changed = True
        else:
            def tokens(text):
                return Counter(re.findall(
                    r"(?<!\w)[+−-](?=\d)|\w+|[^\w\s.,;:!?\"'’‘“”*#_`~<>–—()\[\]-]",
                    normalize("NFC", text),
                ))

            changed = bool(tokens(raw_visible) - tokens(new_visible))
            changed = changed or protected_html_content_changed(raw_content, transformed_content, fmt=fmt)
    return changed or (raw_len >= min_raw_visible_chars and ratio < min_visible_ratio), {
        "raw_visible_chars": raw_len,
        "cleaned_visible_chars": new_len,
        "visible_ratio": ratio,
        "protected_content_changed": changed,
    }


def should_reject_transformed_content(raw_content, transformed_content, *, fmt, min_visible_ratio=0.72, min_raw_visible_chars=12000):
    reject, _ = assess_transformed_content(
        raw_content, transformed_content, fmt=fmt,
        min_visible_ratio=min_visible_ratio, min_raw_visible_chars=min_raw_visible_chars,
    )
    return reject


def _set_pdf_metadata(pdf, *, title="Chronicle PDF Output"):
    metadata = {
        "set_title": title,
        "set_author": "Chronicle",
        "set_creator": "Chronicle",
        "set_subject": "Untagged PDF output. For best accessibility, use Chronicle HTML, DOCX, or EPUB output.",
        "set_keywords": "untagged PDF, accessibility review, Chronicle",
    }
    for method_name, value in metadata.items():
        method = getattr(pdf, method_name, None)
        if callable(method):
            try:
                method(value)
            except Exception:
                pass


def save_pdf(path, content, large_print=False, *, fpdf_cls, sanitize_latin1_fn, title="Chronicle PDF Output"):
    def new_pdf():
        document = fpdf_cls()
        document.add_page()
        document.set_auto_page_break(auto=True, margin=15)
        document.set_font("Helvetica", size=18 if large_print else 11)
        _set_pdf_metadata(document, title=title)
        return document

    pdf = new_pdf()
    try:
        pdf.write_html(content)
        pdf.output(path)
    except Exception:
        content.encode("latin-1")  # Let finalization preserve unsupported text in its UTF-8 fallback.
        fallback = new_pdf()
        fallback.multi_cell(0, 16 if large_print else 10, text=sanitize_latin1_fn(content))
        fallback.output(path)


def save_docx(path, content, *, docx_module):
    def is_pipe_table_line(line):
        stripped = line.strip()
        return stripped.count("|") >= 2 and stripped.startswith("|") and stripped.endswith("|")

    def parse_pipe_row(line):
        return [cell.strip() for cell in line.strip().strip("|").split("|")]

    def is_markdown_table_separator(line):
        cells = parse_pipe_row(line)
        if not cells:
            return False
        return all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)

    def add_pipe_table(doc, lines):
        rows = [parse_pipe_row(line) for line in lines if line.strip()]
        if not rows:
            return
        if len(rows) > 1 and is_markdown_table_separator(lines[1]):
            rows.pop(1)
        if not rows:
            return
        if hasattr(doc, "add_table"):
            table = doc.add_table(rows=len(rows), cols=max(len(row) for row in rows))
            for row_idx, row in enumerate(rows):
                for col_idx, cell in enumerate(row):
                    table.cell(row_idx, col_idx).text = cell
        else:
            for row in rows:
                doc.add_paragraph(" | ".join(row))

    doc = docx_module.Document(path) if os.path.exists(path) else docx_module.Document()
    lines = content.split("\n")
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        clean_line = line.strip()
        if clean_line == "[[PAGE BREAK]]":
            if hasattr(doc, "add_page_break"):
                doc.add_page_break()
            else:
                doc.add_paragraph("")
            idx += 1
            continue
        if is_pipe_table_line(line):
            table_lines = []
            while idx < len(lines) and is_pipe_table_line(lines[idx]):
                table_lines.append(lines[idx])
                idx += 1
            add_pipe_table(doc, table_lines)
            continue
        if clean_line.startswith("### "):
            doc.add_heading(clean_line[4:], level=3)
        elif clean_line.startswith("## "):
            doc.add_heading(clean_line[3:], level=2)
        elif clean_line.startswith("# "):
            doc.add_heading(clean_line[2:], level=1)
        elif re.match(r"^\d+\.\s+", clean_line):
            doc.add_paragraph(re.sub(r"^\d+\.\s+", "", clean_line), style="List Number")
        elif clean_line.startswith("- ") or clean_line.startswith("* "):
            doc.add_paragraph(clean_line[2:], style="List Bullet")
        elif clean_line != "":
            doc.add_paragraph(clean_line)
        idx += 1
    doc.save(path)


def save_epub(path, title, content, lang_code="en", text_dir="ltr", *, epub_module, time_module=time):
    from lxml import etree, html

    book = epub_module.EpubBook()
    book.set_identifier(f"chron_{int(time_module.time())}")
    book.set_title(title)
    book.set_language(lang_code)
    root = html.fragment_fromstring(content or "", create_parent="div")
    chapters = []
    current = []
    pending_anchors = []
    chapter_title = title
    heading_present = False

    def nodes(container):
        if container.text:
            yield container.text
        for node in container:
            if node.tag in {"main", "article", "section", "div"} and node.find(".//h2") is not None:
                if node.get("id"):
                    yield (node.get("id"),)
                yield from nodes(node)
                if node.tail:
                    yield node.tail
            else:
                yield node

    def append_chapter():
        if not "".join(current).strip():
            return
        heading = "" if heading_present else f"<h1>{escape(chapter_title)}</h1>"
        chapter = epub_module.EpubHtml(
            title=chapter_title, file_name=f"chap_{len(chapters) + 1}.xhtml", lang=lang_code,
        )
        chapter.content = f'<div dir="{escape(text_dir, quote=True)}">{heading}{"".join(current)}</div>'
        chapters.append(chapter)

    def append_pending_anchors():
        for anchor_id in pending_anchors:
            anchor = etree.Element("span", id=anchor_id)
            current.append(etree.tostring(anchor, encoding="unicode", method="xml"))
        pending_anchors.clear()

    for node in nodes(root):
        if isinstance(node, tuple):
            pending_anchors.append(node[0])
            continue
        if isinstance(node, str):
            if node.strip():
                append_pending_anchors()
            current.append(escape(node))
            continue
        if node.tag == "h2":
            append_chapter()
            current = []
            chapter_title = " ".join(node.text_content().split()) or title
            node.tag = "h1"
            heading_present = True
        elif node.tag == "h1" and not heading_present:
            chapter_title = " ".join(node.text_content().split()) or title
            heading_present = True
        append_pending_anchors()
        current.append(etree.tostring(node, encoding="unicode", method="xml"))
    append_pending_anchors()
    append_chapter()
    epub_chapters = chapters
    chapter_trees = [html.fragment_fromstring(chapter.content) for chapter in epub_chapters]
    targets = {}
    for chapter, tree in zip(epub_chapters, chapter_trees):
        for element in tree.xpath(".//*[@id]"):
            targets.setdefault(element.get("id"), chapter.file_name)
    for chapter, tree in zip(epub_chapters, chapter_trees):
        for link in tree.xpath(".//a[starts-with(@href, '#')]"):
            href = link.get("href")
            target = targets.get(unquote(href[1:]))
            if target and target != chapter.file_name:
                link.set("href", target + href)
        chapter.content = etree.tostring(tree, encoding="unicode", method="xml")
    for chapter in epub_chapters:
        book.add_item(chapter)
    book.spine = ["nav"] + epub_chapters
    book.toc = tuple(epub_chapters)
    book.add_item(epub_module.EpubNcx())
    book.add_item(epub_module.EpubNav())
    epub_module.write_epub(path, book, {})


def dispatch_save(
    cfg,
    path,
    memory,
    title,
    *,
    sanitize_model_output_fn,
    apply_modern_punctuation_fn,
    apply_modern_currency_fn,
    apply_expanded_abbreviations_fn,
    strip_synthetic_page_filename_headings_fn,
    get_output_lang_code_fn,
    get_output_text_direction_fn,
    save_docx_fn,
    save_pdf_fn,
    save_epub_fn,
):
    if hasattr(memory, "read_all_text"):
        content = memory.read_all_text()
    else:
        content = "".join(memory)
    if not content:
        return
    fmt = cfg.get("format_type", "html")
    raw_content = content
    content = sanitize_model_output_fn(
        content,
        fmt,
        cfg.get("doc_profile"),
        cfg.get("preserve_original_page_numbers", False),
    )
    if cfg.get("modernize_punctuation"):
        content = apply_modern_punctuation_fn(content)
    if cfg.get("unit_conversion"):
        content = apply_modern_currency_fn(content)
    if cfg.get("abbrev_expansion"):
        try:
            content = apply_expanded_abbreviations_fn(content, cfg.get("doc_profile"))
        except TypeError:
            content = apply_expanded_abbreviations_fn(content)
    if should_reject_transformed_content(raw_content, content, fmt=fmt):
        content = raw_content
    if cfg.get("merge_files", False):
        content = strip_synthetic_page_filename_headings_fn(content, fmt)
    if fmt == "docx":
        save_docx_fn(path, content)
    elif fmt == "pdf":
        save_pdf_fn(path, content, cfg.get("large_print", False), title=title)
    elif fmt == "json":
        cleaned = strip_export_fence(content, fmt).strip()
        try:
            payload = json.loads(cleaned)
        except Exception:
            payload = {"extracted_content": cleaned}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=4)
    elif fmt == "csv":
        cleaned = strip_export_fence(content, fmt).strip()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(cleaned)
    elif fmt == "epub":
        save_epub_fn(path, title, content, get_output_lang_code_fn(cfg), get_output_text_direction_fn(cfg))
