import html
import re


BOUNDARY_FORMATS = {"html", "epub", "md", "txt", "docx", "pdf"}
_LEGAL_PUBLICATION_LINE = re.compile(
    r"(?:Compilation\s+(?:No\.?\s*\d+|date\s*:\s*\d\S*(?:\s+\S+){0,2})|"
    r"Authori[sz]ed\s+Version\s+[A-Z0-9][A-Z0-9-]*\s+registered\s+\d\S*(?:\s+\S+){0,2})",
    re.IGNORECASE,
)
_LEGAL_PUBLICATION_TITLE = re.compile(r".{1,150}\b(?:Act|Bill|Rules|Regulations)\s+\d{4}", re.IGNORECASE)


def extract_legal_publication_footer(page):
    rect = page.rect
    clip = (rect.x0, rect.y1 - 0.25 * rect.height, rect.x1, rect.y1)
    lines = [line.strip() for line in page.get_text("text", clip=clip).splitlines() if line.strip()]
    metadata = []
    for index, line in enumerate(lines):
        if not _LEGAL_PUBLICATION_LINE.fullmatch(line):
            continue
        if index >= 2 and lines[index - 1].isdigit() and _LEGAL_PUBLICATION_TITLE.fullmatch(lines[index - 2]):
            metadata.append(lines[index - 2])
        metadata.append(line)
    return tuple(dict.fromkeys(metadata))


def append_legal_publication_footer(content, source_lines, *, fmt):
    if not content or not content.strip() or not source_lines or not output_format_keeps_page_boundaries(fmt):
        return content

    def normalize(text):
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).casefold().split())

    visible = normalize(content)
    if not visible:
        return content
    missing = [line for line in source_lines if not re.search(rf"(?<!\w){re.escape(normalize(line))}(?!\w)", visible)]
    if not missing:
        return content
    if fmt in {"html", "epub"}:
        footer = "<footer>" + "".join(f"<p>{html.escape(line)}</p>" for line in missing) + "</footer>"
        return content.rstrip() + "\n" + footer + "\n"
    return content.rstrip() + "\n\n" + "\n".join(missing) + "\n"


def output_format_keeps_page_boundaries(fmt):
    return str(fmt or "").lower() in BOUNDARY_FORMATS


def ensure_source_page_boundary(text, source_page, *, fmt):
    if not output_format_keeps_page_boundaries(fmt):
        return text

    content = "" if text is None else str(text)
    fmt_key = str(fmt or "").lower()
    page_label = f"Page {source_page}"

    if fmt_key in {"html", "epub"}:
        heading_re = (
            r"<h[1-6]\b[^>]*>\s*(?:Source\s+)?Page\s+"
            + re.escape(str(source_page))
            + r"\s*</h[1-6]>"
        )
        if re.search(heading_re, content, flags=re.IGNORECASE):
            return content

        stripped = content.lstrip()
        leading_ws = content[: len(content) - len(stripped)]
        if re.match(r"<section\b[^>]*>", stripped, flags=re.IGNORECASE):
            return leading_ws + re.sub(
                r"(<section\b[^>]*>\s*)",
                r"\1" + f"<h2>{html.escape(page_label)}</h2>\n",
                stripped,
                count=1,
                flags=re.IGNORECASE,
            )
        return f"<section>\n<h2>{html.escape(page_label)}</h2>\n{content.rstrip()}\n</section>\n"

    line_re = r"(?im)^\s*(?:Source\s+)?Page\s+" + re.escape(str(source_page)) + r"\s*$"
    if re.search(line_re, content):
        return content
    return f"{page_label}\n\n{content.lstrip()}"
