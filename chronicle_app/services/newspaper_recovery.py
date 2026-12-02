"""Re-read identifiable newspaper sections from the page image before saving."""

import math
import re

from bs4 import BeautifulSoup, Comment, Tag

from chronicle_app.services.generation_completion import require_complete_generation
from chronicle_app.services.output_quality import newspaper_coverage_warnings
from chronicle_app.services.prompting import SOURCE_FIDELITY_RULES


_SECTION_HEADINGS = {
    "index": "index to advertisements",
    "shipping": "inter state shipping sailings",
}
_HEADINGS = [f"h{level}" for level in range(1, 7)]
_BULK_SHIPPING = re.compile(r"\[(?:illegible|unreadable|unclear)[^\]]*?\b(\d+)\s+words\b[^\]]*\]", re.I)
_TAGS = {"p", "ul", "ol", "li", "table", "caption", "thead", "tbody", "tr", "th", "td", "br", "strong", "em",
         "section", "article", "aside", "figure", "figcaption", "cite", "h3", "h4"}
NEWSPAPER_COLUMN_REVIEW = "newspaper was read in separate columns; compare with the source page"
NEWSPAPER_SECTION_REVIEW = "newspaper sections were re-read; compare with the source page"


def _words(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def _is_empty_after_heading(heading):
    for sibling in heading.next_siblings:
        if isinstance(sibling, Comment):
            continue
        if isinstance(sibling, Tag):
            if sibling.name in _HEADINGS:
                break
            if sibling.get_text(strip=True):
                return False
        elif sibling.strip():
            return False
    return True


def _section_fragment(raw, section, minimum_words):
    if not raw or newspaper_coverage_warnings(raw, fmt="html"):
        return []
    raw = re.sub(r"^\s*```(?:html)?\s*|\s*```\s*$", "", raw, flags=re.IGNORECASE)
    reply = BeautifulSoup(raw, "html.parser")
    for tag in reply.find_all(["script", "style", "iframe", "object", "img"]):
        tag.decompose()
    for tag in reply.find_all(True):
        if tag.parent is None:
            continue
        if tag.name in _HEADINGS:
            if section in _SECTION_HEADINGS and _words(tag.get_text(" ")) == _SECTION_HEADINGS[section]:
                tag.decompose()
                continue
            tag.name = "h4" if section == "shipping" else "h3"
        if tag.name not in _TAGS:
            tag.unwrap()
        else:
            attributes = {key: tag[key] for key in ("scope", "colspan", "rowspan") if tag.name in {"td", "th"} and key in tag.attrs}
            tag.attrs = attributes
    if section == "index":
        tables = [table for table in reply.find_all("table") if sum(
            len(cells) == 2 and bool(re.search(r"\d", cells[1].get_text()))
            for cells in (row.find_all("td", recursive=False) for row in table.find_all("tr"))
        ) >= 3]
        return tables[:1]
    if len(_words(reply.get_text(" ")).split()) < minimum_words:
        return []
    fragments = []
    for child in list(reply.children):
        if isinstance(child, Tag):
            fragments.append(child)
        elif not isinstance(child, Comment) and child.strip():
            paragraph = reply.new_tag("p")
            paragraph.string = child.strip()
            fragments.append(paragraph)
    return fragments


def recover_newspaper_sections(draft, read_section):
    """Replace only confirmed gaps, leaving the rest of the selected page intact."""
    if not newspaper_coverage_warnings(draft, fmt="html"):
        return draft
    page = BeautifulSoup(draft, "html.parser")
    changed = False
    for section, text in _SECTION_HEADINGS.items():
        headings = [tag for tag in page.find_all(_HEADINGS) if _words(tag.get_text(" ")) == text]
        if len(headings) != 1:
            continue
        heading = headings[0]
        if section == "index":
            if not _is_empty_after_heading(heading):
                continue
            anchor = heading
            minimum_words = 0
        else:
            anchor = heading.find_next_sibling()
            if anchor is None or anchor.name != "p":
                continue
            marker = _BULK_SHIPPING.fullmatch(anchor.get_text(" ", strip=True))
            if marker is None:
                continue
            minimum_words = min(500, max(30, int(marker[1]) // 2))
        fragments = _section_fragment(read_section(section), section, minimum_words)
        if not fragments:
            continue
        for fragment in reversed(fragments):
            anchor.insert_after(fragment)
        if section == "shipping":
            anchor.decompose()
        changed = True
    return str(page) if changed else draft


def newspaper_section_clips(page, section):
    """Use embedded OCR only to locate a printed heading, never as recovered text."""
    heading = _SECTION_HEADINGS[section]
    matches = [b for b in page.get_text("blocks") if heading in _words(b[4])]
    if len(matches) != 1:
        return []
    x0, y0, x1, y1, *_ = matches[0]
    rect = page.rect
    width = x1 - x0
    if not 0.045 * rect.width <= width <= 0.23 * rect.width:
        return []
    left = max(rect.x0, x0 - 0.12 * width)
    right = min(rect.x1, x1 + 0.14 * width)
    top = max(rect.y0, y0 - max(3, y1 - y0))
    bottom = min(rect.y1, y1 + 0.16 * rect.height) if section == "index" else rect.y1
    count = min(4, math.ceil((bottom - top) / (4.0 * (right - left))))
    step = (bottom - top) / count
    overlap = 0.025 * step
    return [(left, max(top, top + i * step - overlap), right, min(bottom, top + (i + 1) * step + overlap))
            for i in range(count)]


def read_newspaper_section(client, page, model, section):
    clips = newspaper_section_clips(page, section)
    if not clips:
        return ""
    instructions = (
        "Read only the advertisement index. Return one HTML table with two columns, Category and Page. "
        "The printed index has separate side-by-side lists. Read the entire left list, then the entire right list. "
        "Include each printed row and page reference. Exclude the advertisement below and surrounding articles."
        if section == "index" else
        "Read the entire newspaper column beginning at INTER-STATE SHIPPING SAILINGS through the bottom of the column. "
        "Transcribe every legible sailing, timetable row, contact, rate and related shipping advertisement. "
        "Preserve each listing in source order as HTML paragraphs, headings or tables. Ignore content in neighbouring columns. "
        "Consecutive images show overlapping parts of this one column. Join continuations and transcribe overlap only once."
    )
    prompt = SOURCE_FIDELITY_RULES + instructions + " Return only the requested HTML fragment with no wrapper or source heading."
    return _read_crops(client, page, model, clips, prompt)


def _read_crops(client, page, model, clips, prompt):
    from google.genai import types

    parts = [types.Part.from_bytes(data=page.get_pixmap(clip=clip, dpi=288, alpha=False).tobytes("png"), mime_type="image/png")
             for clip in clips]
    config = {"max_output_tokens": 8192, "http_options": {"timeout": 120_000}}
    if model.startswith(("gemini-4-", "gemini-3.8-", "gemini-3.5-flash-lite")):
        config["thinking_config"] = {"thinking_level": "LOW"}
    response = client.models.generate_content(model=model, contents=[*parts, prompt], config=config)
    require_complete_generation(response)
    return response.text or ""


def newspaper_column_regions(page):
    """Locate sustained gutters in the PDF's text positions."""
    rect = page.rect
    body_top = rect.y0 + rect.height * 0.10
    body_end = rect.y1 - rect.height * 0.04
    words = [word for word in page.get_text("words") if word[3] - word[1] <= rect.height * 0.02
             and 0 < word[2] - word[0] < rect.width * 0.12 and any(c.isalnum() for c in word[4])]
    body = [word for word in words if body_top <= word[1] < body_end]
    if len(body) < 300:
        return None
    bins = 192
    band_height = rect.height / 29
    occupancy = [set() for _ in range(bins)]
    for x0, y0, x1, _, *_ in body:
        start = max(0, int((x0 - rect.x0) / rect.width * bins + 0.5))
        end = min(bins, int((x1 - rect.x0) / rect.width * bins + 0.5))
        for index in range(start, end):
            occupancy[index].add(int((y0 - rect.y0) / band_height))
    counts = [len(value) for value in occupancy]
    peak = max(counts)
    if peak < 12:
        return None
    present = [i for i, n in enumerate(counts) if n >= peak * 0.65]
    edges = [present[0]]
    gap_start = None
    for i in range(present[0] + 1, present[-1] + 1):
        if counts[i] <= peak * 0.37:
            if gap_start is None:
                gap_start = i
        elif gap_start is not None:
            edges.append((gap_start + i - 1) / 2)
            gap_start = None
    edges.append(present[-1])
    widths = [right - left for left, right in zip(edges, edges[1:])]
    if not 3 <= len(widths) <= 9 or max(widths) > 1.65 * min(widths):
        return None
    boundaries = [rect.x0] + [rect.x0 + (i + 0.5) / bins * rect.width for i in edges[1:-1]] + [rect.x1]
    lanes = list(zip(boundaries, boundaries[1:]))
    step = rect.height / 160
    body_y = None
    for i in range(36):
        start_y = rect.y0 + i * step
        if sum(sum(start_y <= w[1] < start_y + step * 1.5 and left <= (w[0] + w[2]) / 2 < right for w in words) >= 3
               for left, right in lanes) * 2 >= len(lanes):
            body_y = start_y
            break
    if body_y is None or body_y < rect.y0 + 3 * step:
        return None
    gutter_margin = rect.width * 0.022
    for x0, y0, x1, _, text, *_ in page.get_text("blocks"):
        if y0 < body_y or len(_words(text).split()) < 3:
            continue
        if (y0 > rect.y1 - rect.height * 0.05 and "national library of australia" in text.casefold()
                and "nla.gov.au" in text.casefold()):
            continue
        if any(x0 + gutter_margin < gutter < x1 - gutter_margin for gutter in boundaries[1:-1]):
            return None
    top = (rect.x0, rect.y0, rect.x1, body_y)
    columns = [(left, body_y, right, rect.y1) for left, right in lanes]
    return top, columns


def read_newspaper_column(client, page, model, region, *, masthead=False):
    left, top, right, bottom = region
    if masthead:
        clips = [region]
        instructions = "Transcribe the newspaper masthead, issue details, and every readable headline, label or advertisement above the body columns."
    else:
        count = min(4, math.ceil((bottom - top) / (3.7 * (right - left))))
        step = (bottom - top) / count
        overlap = 0.045 * step
        clips = [(left, max(top, top + index * step - overlap), right, min(bottom, top + (index + 1) * step + overlap))
                 for index in range(count)]
        instructions = (
            "Read one physical newspaper column from top to bottom. The overlapping crops show consecutive parts of this column. "
            "Return each printed item once. Preserve relevant continuation text, names, times, rates, addresses, advertisements, index entries, "
            "and every readable row and page number. Use HTML headings, paragraphs and tables. Keep two distinct source lists in their reading order. "
            "If a fragment is illegible, mark only that fragment. Transcribe the readable text around it, never a summary or estimated count."
        )
    return _read_crops(client, page, model, clips, SOURCE_FIDELITY_RULES + instructions + " Return only an HTML fragment.")


def assemble_newspaper_columns(draft, page, read_column):
    """Assemble a second reading only if every identified region was read."""
    layout = newspaper_column_regions(page)
    if layout is None:
        return ""
    masthead, columns = layout
    source_word_boxes = page.get_text("words")
    parts = []
    for number, region in enumerate([masthead, *columns]):
        left, top, right, bottom = region
        expected = sum(left <= (x0+x1)/2 < right and top <= (y0+y1)/2 < bottom and any(ch.isalnum() for ch in word)
                       for x0, y0, x1, y1, word, *_ in source_word_boxes)
        fragment = _section_fragment(read_column(region, number), "column", max(8, int(expected * 0.58)))
        if not fragment:
            return ""
        label = "Masthead" if number == 0 else f"Column {number}"
        parts.append(f'<section aria-label="{label}"><h2>{label}</h2>\n' + "\n".join(str(tag) for tag in fragment) + "</section>")
    reading = "\n".join(parts)
    original_text = _words(BeautifulSoup(draft, "html.parser").get_text(" "))
    reading_text = _words(BeautifulSoup(reading, "html.parser").get_text(" "))
    if len(reading_text.split()) < len(original_text.split()):
        return ""
    for heading in _SECTION_HEADINGS.values():
        if heading in original_text and heading not in reading_text:
            return ""
    if newspaper_coverage_warnings(reading, fmt="html"):
        return ""
    # Keep source attribution that is already available, without repeating it between columns.
    for footer in BeautifulSoup(draft, "html.parser").find_all("footer"):
        if footer.find("cite") and _words(footer.get_text(" ")) not in reading_text:
            reading += "\n" + str(footer)
    return reading


def supports_newspaper_recovery(client, model):
    return model.startswith("gemini-") and callable(getattr(getattr(client, "models", None), "generate_content", None))


def recover_newspaper_page(draft, *, client, page, model, log_cb, pause_cb=None, allow_columns=False):
    if not supports_newspaper_recovery(client, model):
        return draft, None

    def read_column(region, number):
        if pause_cb:
            pause_cb()
        label = "masthead" if number == 0 else f"column {number}"
        log_cb(f"[Newspaper recovery] Re-reading the {label} from the page image.")
        try:
            return read_newspaper_column(client, page, model, region, masthead=number == 0)
        except InterruptedError:
            raise
        except Exception as error:
            log_cb(f"[Newspaper recovery] The {label} read did not complete ({type(error).__name__}).")
            return ""

    if allow_columns and len(_BULK_SHIPPING.findall(draft or "")) >= 4:
        assembled = assemble_newspaper_columns(draft, page, read_column)
        if pause_cb:
            pause_cb()
        if assembled:
            log_cb(f"[Review] {NEWSPAPER_COLUMN_REVIEW}.")
            return assembled, NEWSPAPER_COLUMN_REVIEW

    def read(section):
        if pause_cb:
            pause_cb()
        log_cb(f"[Newspaper recovery] Re-reading the {section} section from the page image.")
        try:
            recovered = read_newspaper_section(client, page, model, section)
        except InterruptedError:
            raise
        except Exception as error:
            log_cb(f"[Newspaper recovery] The {section} retry did not complete ({type(error).__name__}).")
            return ""
        if pause_cb:
            pause_cb()
        return recovered

    recovered = recover_newspaper_sections(draft, read)
    if recovered != draft:
        log_cb(f"[Review] {NEWSPAPER_SECTION_REVIEW}.")
        return recovered, NEWSPAPER_SECTION_REVIEW
    return draft, None
