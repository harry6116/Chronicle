import html
import re


NEWSPAPER_LISTINGS_WARNING = "advertisement or listings heading has no entries"
NEWSPAPER_UNREADABLE_BLOCK_WARNING = "newspaper text was replaced with a bulk unreadable marker"
COMIC_PANEL_ORDER_WARNING = "comic panel numbering skips or repeats a panel"
COVERAGE_WARNINGS = (NEWSPAPER_LISTINGS_WARNING, NEWSPAPER_UNREADABLE_BLOCK_WARNING, COMIC_PANEL_ORDER_WARNING)
NEWSPAPER_PROFILES = {"newspaper", "modern_newspaper"}
_NEWSPAPER_LISTINGS_HEADING = re.compile(
    r"(?:index\s+(?:to|of)\s+advertisements|advertisements(?:\s+index)?|classified(?:\s+advertisements|s)|public notices)",
    re.IGNORECASE,
)


def has_empty_newspaper_listings(content):
    headings = list(re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1\s*>", content, re.IGNORECASE | re.DOTALL))
    for index, heading in enumerate(headings):
        title = html.unescape(re.sub(r"<[^>]+>", "", heading[2])).strip().rstrip(".:").rstrip()
        if not _NEWSPAPER_LISTINGS_HEADING.fullmatch(title):
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(content)
        body, *closing = re.split(r"</(?:section|article|aside|main)\s*>", content[heading.end():end], maxsplit=1, flags=re.IGNORECASE)
        body = re.sub(r"<!--.*?-->|<[^>]+>", "", body, flags=re.DOTALL)
        has_subheading = not closing and index + 1 < len(headings) and headings[index + 1][1] > heading[1]
        if not has_subheading and not html.unescape(body).strip():
            return True
    return False


def newspaper_coverage_warnings(content, *, fmt):
    warnings = []
    text = str(content or "")
    if fmt in {"html", "epub"}:
        if has_empty_newspaper_listings(text):
            warnings.append(NEWSPAPER_LISTINGS_WARNING)
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
    if re.search(
        r"\[(?:illegible|unreadable|unclear)\b[^\]]{0,140}?"
        r"(?:\b(?:entire|whole)\s+(?:block|section|column|table)\b|\b(?:[2-9]|[1-9]\d+)\s+(?:words|lines|entries|rows)\b)[^\]]*\]",
        text, flags=re.IGNORECASE,
    ):
        warnings.append(NEWSPAPER_UNREADABLE_BLOCK_WARNING)
    return warnings


def page_coverage_warnings(content, *, fmt, doc_profile):
    if doc_profile in NEWSPAPER_PROFILES:
        return newspaper_coverage_warnings(content, fmt=fmt)
    if doc_profile == "comic" and fmt in {"html", "epub"}:
        panels = [int(value) for value in re.findall(
            r"<h[1-6]\b[^>]*>\s*Panel\s+(\d{1,4})(?=\s|[:.\-–—]|<)",
            str(content or ""), flags=re.IGNORECASE,
        )]
        if any(current != 1 and current != previous + 1 for previous, current in zip([0] + panels, panels)):
            return [COMIC_PANEL_ORDER_WARNING]
    return []


def _count(pattern, text, flags=re.IGNORECASE):
    return len(re.findall(pattern, text or "", flags))


def analyze_output_quality(content, *, fmt, doc_profile="standard"):
    text = str(content or "")
    fmt = str(fmt or "").lower()
    profile = str(doc_profile or "standard").lower()
    warnings = page_coverage_warnings(text, fmt=fmt, doc_profile=profile)

    if fmt in {"html", "epub"}:
        if _count(r"<h[1-6][^>]*>\s*</h[1-6]>", text):
            warnings.append("empty heading")
        if any(_count(pattern, text) > 1 for pattern in (r"<!doctype\s+html", r"<html\b", r"<head\b", r"<body\b")):
            warnings.append("nested document wrapper")
        if _count(r"<title\b", text) > 1:
            warnings.append("multiple document titles")
        if _count(r"<h1\b", text) > 1 and profile == "standard":
            warnings.append("multiple top-level headings")
        if _count(r"\bIMAGE_(?:URL|PLACEHOLDER)\b", text):
            warnings.append("image placeholder token")
        if _count(r"<img\b[^>]*(?:src=[\"']\s*[\"']|src=[\"']about:blank)", text):
            warnings.append("empty image source")
        if _count(r"^\s{0,3}#{1,6}\s+\S", text, re.MULTILINE):
            warnings.append("markdown heading leaked into HTML")
        heading_texts = [
            re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match)).strip().lower()
            for match in re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", text, re.IGNORECASE | re.DOTALL)
        ]
        adjacent_duplicates = sum(
            1 for prev, cur in zip(heading_texts, heading_texts[1:]) if prev and prev == cur
        )
        if adjacent_duplicates:
            warnings.append("adjacent duplicate heading")
        if profile == "legal":
            for heading in heading_texts:
                if re.fullmatch(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}\.?", heading):
                    warnings.append("date-only legal heading")
                    break
                if re.fullmatch(r"(?:part|chapter|division|section)\s+\d+\s+of\s+.+", heading):
                    warnings.append("legal cross-reference promoted as heading")
                    break
    else:
        if _count(r"<(?:html|body|figure|table|tr|td|th|h[1-6])\b", text):
            warnings.append("HTML tag leaked into non-HTML output")
        if _count(r"data:image/[^;\s]+;base64,", text):
            warnings.append("base64 image payload")

    return {
        "ok": not warnings,
        "warnings": warnings,
        "summary": "Output QA passed." if not warnings else "Output QA flagged: " + "; ".join(warnings),
    }


def build_run_health_summary(*, file_name, output_path, fmt, doc_profile, engine_label, total_units=None, resumed_units=0, qa_report=None):
    units = int(total_units or 0)
    recovered = int(resumed_units or 0)
    lines = [
        f"File: {file_name}",
        f"Output: {output_path}",
        f"Format: {str(fmt or '').upper()}",
        f"Preset: {doc_profile}",
        f"Engine: {engine_label}",
    ]
    if units:
        lines.append(f"Work units: {units}")
    if recovered:
        lines.append(f"Recovered from previous session: {recovered}")
    if qa_report:
        lines.append(qa_report.get("summary", "Output QA unavailable."))
    return "\n".join(lines)
