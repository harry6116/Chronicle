# Chronicle 2.0.1

- Saving and optional cleanup now check for missing content across document types. If cleanup would lose text or details such as table rows, captions, footnotes, or source links, Chronicle keeps the original extraction.
- EPUB links to notes and other chapters now work across chapter breaks.
- Chronicle makes extra checks on dense newspaper pages to recover easily missed advertisement indexes and shipping columns. If a page still looks incomplete, Chronicle keeps the original and flags it for review.
