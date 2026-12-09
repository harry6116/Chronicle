# Chronicle

Chronicle is an accessibility-first document recovery tool for difficult real-world material: archival scans, war diaries, laws and regulations, academic journals, tables, handwriting, newspapers, forms, office reports, government records, long-form books, comics, manga, graphic novels, and mixed-format batches.

Last Updated: November 8, 2026

## Getting Started

Download the Mac or Windows app from the [Chronicle release page](https://github.com/harry6116/Chronicle/releases/latest). The normal app download does not require Python.

Open **File > API Keys...** to set up an online provider, or follow the [Private Offline Mode guide](PRIVATE_OFFLINE_MODE.md). Add a file, choose a document preset and output format, then press **Start Reading**. Try a few pages first when the source is difficult.

## Updating Chronicle

Choose **Help > Check for Updates** (or press **Shift+F1**) to read about the latest version. In the installed Mac or Windows app, **Install and Restart Now** downloads and installs it while keeping your settings and API keys. **Remind Me Later** keeps the app open and adds a quiet reminder at the next launch. Updates start only when you choose to install them.

Use **Go to Release** for the download page and **Help > Version History** for release notes. Press **F1** for help with the current control, or choose **Help > Open User Guide** for the full guide.

## What Chronicle Does

Chronicle reads source documents and restructures them into accessible output formats while preserving fidelity to the original material.

When a source file is structurally poor but still readable, Chronicle aims to produce something better in return: a more accessible equivalent with clearer headings, lists, tables, and reading order, while still preserving the source meaning and visible content.

Chronicle is strongest when the source is messy, inconsistent, or simply unpleasant to work with:

- degraded scans that need careful visual recovery rather than blind OCR dumping
- books and long-form prose where paragraph continuity matters
- historical or archival pages with repeated furniture, folios, damage, or marginal noise
- mixed-format queues where a human operator wants to tune behavior rather than accept a one-size-fits-all pass

Chronicle is designed for better recovery on hard documents, not just faster output on easy ones. Its advantage is control: specialist document presets, transparent progress, queue workflow, and fidelity-first recovery for hard real-world material.

## What Users Should Expect

Chronicle prioritizes quality, structural fidelity, and accessibility over raw speed, especially on difficult scans.

- Straightforward office files may move quickly.
- Difficult PDFs, newspapers, war diaries, and long-form book scans can take substantially longer.
- Book-quality extraction in particular may run for a long time because Chronicle is deliberately trying to preserve paragraph continuity, suppress scan junk, and avoid misleading truncation or false structure.
- Some options, such as punctuation modernization, abbreviation expansion, and transcription-style printed page references, can add extra work to the run.

If your priority is "recover the hard document as faithfully and accessibly as possible," Chronicle is designed for that. If your priority is "finish as quickly as possible regardless of edge-case quality," you may prefer lighter settings or a lighter source profile.

Chronicle aims to produce review-ready output and reduce manual cleanup, but human review is still required before final reliance.

### Rough Processing Time Guide

The timings below are only estimates. They vary with internet upload speed, provider load, API quota, local disk speed, page size, scan quality, output format, selected preset, and optional cleanup settings.

| Source type | Why it changes runtime | Rough expectation |
| --- | --- | --- |
| Clean office files, TXT/MD/CSV, simple DOCX | Chronicle can usually use existing structure or text | Often seconds to a few minutes |
| Clean born-digital PDFs | Embedded text is available, but tables and headings may still need repair | Usually a few minutes for short files; longer for large reports |
| Degraded scanned PDFs | Pages may need visual reading instead of simple text extraction | Several minutes for short files; longer if every page is hard |
| War diaries, archival records, forms, ledgers | Stamps, marginalia, repeated headers, handwriting, tables, and page damage add work | Short files can take minutes; large batches can take much longer |
| Books and long-form prose scans | Chronicle tries to preserve paragraph continuity and avoid false breaks | Large books can run for a long time, especially from poor scans |
| Comics, manga, and graphic novels | Chronicle reads panel order, balloons, captions, visible sound effects, and meaningful visual context | Usually slower than plain OCR on the same page count |
| Historical newspapers | Large broadsheet pages, dense columns, ads, and degraded OCR may require page strips | Dense newspaper issues can take 10-15+ minutes even at modest page counts |

For example, a 14-page historical newspaper PDF may behave more like a much larger document if each page is a full broadsheet with thousands of words, advertisements, and many narrow columns. Chronicle may split those pages into visual strips and send them through deeper model reading so the final output is reviewable rather than a raw OCR dump.

When Chronicle release notes mention NLA newspaper fixes, NLA means the [National Library of Australia](https://www.nla.gov.au/). Many Australian historical newspaper examples come from [Trove](https://trove.nla.gov.au/), which is created and maintained by the National Library of Australia.

For a short product summary focused specifically on hard-document workflows, see [WHY_CHRONICLE.md](../public/WHY_CHRONICLE.md).

It is designed for:

- ordinary office documents, Word exports, and messy HTML reports
- government reports, annexes, appendices, and public records
- historical archives and handwritten correspondence
- military records, war diaries, dispatches, and telegrams
- intelligence cables and routing-heavy documents
- newspapers and multi-column print layouts
- comics, manga, graphic novels, and comic strips
- technical manuals and structured forms
- laws, regulations, and contracts
- academic journals with citations, notes, and mathematical content
- museum labels, exhibit cards, and provenance notes
- spreadsheets, slide decks, and mixed office-document batches

## Core Capabilities

### Input Support

Chronicle accepts:

- PDF
- DOCX
- TXT
- MD
- RTF
- CSV
- XLSX / XLS
- PPTX / PPT
- EPUB
- JPG / JPEG / PNG / BMP / TIFF / TIF / WEBP

### Reading scanned PDFs

Chronicle can read PDF pages as images when the existing text is missing or unreliable. This helps with scans, handwriting and complex layouts, although damaged pages still need careful review.

### Output Support

Chronicle can export to:

- HTML
- TXT
- DOCX
- Markdown
- PDF
- JSON
- CSV
- EPUB

DOCX output notes:

- Chronicle maps heading markers, list structure, and plain-text tables into Word-friendly structure.
- Headings and major section breaks make Word exports easier to navigate and edit.
- During processing, Chronicle keeps temporary recovery text while it prepares the final Word file. Recovery files are normally hidden and removed after a successful save.
- For the strongest assistive-technology reading experience, HTML is still the preferred final reading format; DOCX remains the best editing/review format.
- Chronicle is designed to help users reach review-ready output more quickly, not to replace human verification.

### AI Provider Support

Chronicle supports multiple providers. On the main screen, the selected document profile chooses the reading engine automatically, and Chronicle can start easier PDFs on the faster Gemini path while keeping or escalating hard pages to the deeper path. Manual engine overrides remain available in Preferences when you want to force a specific provider/model yourself.

Supported providers/models in the current GUI:

- Google Gemini
  - `Gemini 3.8 Flash`
  - `Gemini 3.1 Pro Preview`
- Anthropic
  - `Claude Sonnet 4.6`
- OpenAI
  - `GPT-4o`

Gemini 2.5 Flash and Gemini 2.5 Pro remain available as manual compatibility options. Automatic selection uses the newer models. Gemini 3.1 Pro is a preview model whose availability can change; provider charges and processing time can differ from the older models.

Handwritten Notes / Personal Diaries and Comics / Manga / Graphic Novels use Gemini 3.8 Flash automatically. Military Records uses Gemini 3.1 Pro Preview. Other profiles retain the fast/deep routing appropriate to their document type.

Current provider guidance:

- Gemini remains Chronicle's strongest general-purpose PDF path.
- With `Engine Override` left on `Automatic`, Chronicle can start cleaner PDFs on `Gemini 3.8 Flash` first and keep `Gemini 3.1 Pro Preview` in reserve for hard pages or harder whole-document cases.
- Claude is another option for reading PDFs when you have a Claude API key.
- OpenAI is also available, but its PDF support in Chronicle is more limited. Try Gemini or Claude first for difficult PDFs.
- Automatic engine selection now skips providers whose API keys are missing instead of trying to use them anyway.
- Live-provider note: Chronicle depends on online AI providers, so occasional provider-side demand spikes can still cause temporary `503`, `UNAVAILABLE`, quota, or retry events even when Chronicle itself is behaving correctly. When that happens, rerunning later is often the right first check before treating the result as a Chronicle regression.

### Private Offline Mode

Private Offline Mode is Chronicle's local-only fallback for sensitive documents and internet outages. Install and open Ollama, then make the recommended local model available with `ollama pull qwen2.5vl:7b`.

Users who already run Ollama can instead choose **File > Use Existing Ollama**. Chronicle checks the local Ollama service and looks for the required model, `qwen2.5vl:7b`. If the model is missing, Chronicle shows the exact command:

```bash
ollama pull qwen2.5vl:7b
```

When the Ollama command-line tool is available, Chronicle can also ask Ollama to pull the model from inside the app.

Use Private Offline Mode when a document should stay on the computer or when an emergency scan is better than no scan at all. It works best on clear modern typed material:

- clean modern typed PDFs
- bank statements, transaction summaries, invoices, receipts, and account notices
- typed medical forms and claim forms
- typed legal forms, contracts, notices, and regulations
- government forms with clear labels and checkboxes
- tax records and identity-like forms
- simple product manuals, operation guides, letters, memos, and short reports

Use extra care offline with moderately complex tables, dense legal numbering, medical/insurance forms, simple academic articles, and manuals with light diagrams. Verify numbers, names, dates, totals, checkbox states, and table relationships before relying on the result.

Avoid offline mode when the document needs the strongest visual reasoning: degraded handwriting, faded or damaged scans, historical newspapers, magazines, comics, manga, graphic novels, long books, equation-heavy papers, complex charts, maps, technical diagrams, and public accessibility-remediation work that requires final compliance sign-off.

Advantages:

- documents stay local
- no internet connection is required
- provider quotas and outages do not block emergency extraction
- Private Offline Mode uses the user's local Ollama installation
- users can enable offline processing by installing Ollama and running `ollama pull qwen2.5vl:7b`
- Chronicle still applies accessibility cleanup, semantic HTML wrapping, form-control normalization, and prompt/reasoning leakage safeguards

Disadvantages:

- offline accuracy is not equal to the best online Gemini path on hard documents
- it uses local RAM, disk, and CPU/GPU resources
- it is not the right default for difficult scans or complex visual layouts
- human review is required before legal, medical, financial, or accessibility reliance

Tests with a small set of sample documents found offline mode most useful for clear typed pages. Results vary, so check important text against the original.

Other local model candidates were checked. `qwen3-vl:8b` is similarly sized but was slower and unreliable at Chronicle's normal offline output budget. Larger 12B-class candidates did not improve the grade enough to justify the package footprint, and an 11B Llama vision candidate did not load reliably in the local Ollama runtime path. See the full offline guide in `docs/user/PRIVATE_OFFLINE_MODE.md`.

### Accessibility-First GUI Features

Chronicle's GUI is designed to be workable with screen readers, including NVDA, JAWS, and VoiceOver.

Current accessibility-oriented GUI behavior includes:

- native picker-driven controls for multi-choice settings
- queue-first workflow so every queued file is eligible to run without requiring manual highlight selection
- saved processing log export for offline review
- contextual tooltips and accessible control names
- keyboard shortcuts for the most common menu actions
- reduced-noise engine logging designed to be informative without being excessively chatty
- semantic HTML output with language and direction metadata for downstream assistive reading
- provider capability, resume, support-bundle, and output-comparison tools under the File menu

### Queue and Run Control Features

Chronicle includes:

- add files
- add folders
- recursive folder scanning
- remove selected rows
- select all / deselect all
- row-level application of current reading settings
- start reading now
- run document preflight before extraction
- prepare a first 5 pages PDF trial before committing to a full run
- schedule extraction for a chosen local date/time
- pause / resume / stop controls
- session recovery support
- merge mode for seamless combined outputs
- row-level page or slide scope controls for PDF/PPTX files

### Device and Page-Import Features

Chronicle includes page-import workflow support in the GUI:

- `File > Find Connected Devices...`
- `File > Scan via NAPS2...`
- Windows device lookup fallback when NAPS2 device lookup is unavailable
- macOS device lookup fallback when NAPS2 device lookup is unavailable
- auto-add of imported pages back into the Chronicle queue
- saved last-used input-device preferences

### Document Profiles

Chronicle includes document presets tuned for different source classes:

- Miscellaneous / Mixed Files
- Letters / Correspondence
- Business / Government Reports
- Legal / Contracts / Laws
- Forms / Checklists
- Tables / Spreadsheets
- Manuals / Procedures
- Slides / Presentations
- Flyers / Brochures / Catalogues
- Modern Newspapers / E-Papers
- Magazines / Periodicals
- Comics / Manga / Graphic Novels
- Books / Novels
- Historical Newspapers
- Academic / Research
- Scripts / Dialogue / Transcripts
- Poetry / Verse
- Handwritten Notes / Personal Diaries
- Archives / Historical
- Medical Records / Clinical Handwriting
- Unit War Diaries / Military Records
- Intelligence / Cables
- Museum Labels / Captions

These presets pre-fill recommended behavior and automatically select the most suitable reading engine behind the scenes. When automatic routing is active, Chronicle can keep easier PDFs moving on the faster engine while still escalating hard pages or hard documents when needed.

### Choose a preset for an everyday PDF or webpage printout

Start with **Miscellaneous / Mixed Files** when a document fits several categories, when you are unsure about its type, or when you want the full content of a webpage printout. The general preset preserves wording and recovers accessible headings and reading order where the source supports them. Preferences lets you control punctuation cleanup, abbreviation expansion, and source page references.

For a PDF exported from a news or magazine website, select the file and run **Preflight**. If Chronicle identifies a supported webpage capture, choose **Use article only** to create a local HTML or EPUB reading copy with the headline, byline and body headings. Chronicle omits recognised navigation, sidebar promotions and related links. Choose **Use full extraction** to keep the wider capture or if the PDF has no usable embedded text or unclear article boundaries. Some captures need manual review.


Use **Unit War Diaries / Military Records** for official unit diaries and logs. Use **Handwritten Notes / Personal Diaries** for personal writing. Saved jobs and preferences that use an older report, flyer or brochure preset display that name as a saved preset. To switch, choose and apply a current preset.

### Magazines and Periodicals

The Magazines / Periodicals preset is for modern dense layouts such as magazines, reviews, columns, features, interviews, sidebars, captions, pull quotes, score boxes, and advertisements.

Use it when a source behaves like a designed periodical rather than a classic newspaper. Chronicle attempts to keep article and review boundaries clear, keep captions and callouts near the material they support, preserve useful issue/page metadata, and suppress repeated section furniture that would otherwise pollute the body or table of contents.

This profile uses the deep reading engine by default and preserves original page references, because review workflows often need to trace article text back to the printed page.

### Comics, Manga, and Graphic Novels

The Comics / Manga / Graphic Novels preset is for panel-based visual storytelling: comic books, comic strips, manga pages, and graphic novels.

Use it when the goal is an accessible, reviewable reading script rather than a replacement visual comic. Chronicle attempts to preserve:

- page and panel order
- speech balloons and thought balloons
- captions, narrator boxes, signs, and labels
- visible sound effects as `SFX: ...`
- meaningful action, expression, setting, and scene-change descriptions
- right-to-left manga flow when the page visibly follows that order

This profile uses one-page PDF slices by default because panel order, page furniture, and image descriptions are easy to confuse when unrelated pages are processed together. It also enables image descriptions, original page references, and merge mode by default so page-image sequences can become one continuous accessible reading result.

This is a built-in but still young profile. Human review is especially important because speaker attribution, manga flow, and silent/action-only panels can be ambiguous.

### In-Progress Recovery Files

Chronicle keeps temporary working files while reading. For Word, PDF, e-book and data outputs, it can also keep a hidden text recovery file beside the intended result. For example, `My Document.docx` may have a temporary companion called `.chronicle_progress_My Document.docx.txt.tmp`.

These files help preserve text after an interruption. Chronicle normally removes them after a successful save and can recover some completed results on the next launch. Older visible files ending in `.progress.txt.tmp` are also recognised. Do not treat a temporary file as the finished document; review it before using recovered text.

PDF progress counts pages, presentations count slides and other text documents count sections of text.

### Original Page Number References

Chronicle now includes an `Original Page Numbers` setting in the main Extraction Settings and Preferences.

- `Suppress original page numbers`: removes standalone printed folios/page numbers when they are just page furniture.
- `Preserve original page-number references`: keeps visible page numbers as explicit references in the output so readers can track back to the source pagination.
- For novels and long-form prose, the default remains suppression, because mechanical folios usually hurt narrative flow more than they help.
- This setting is especially useful for transcription, proofreading, citation, and source cross-checking workflows. For screen-reader-first leisure reading, suppression is usually the better default.

### Seamless Merge in the Main Window

Chronicle's main Extraction Settings now include a `Seamless Merge` control.

- `Save each source as its own output`: normal one-file-per-source behavior.
- `Merge selected sources into one continuous output`: combine queued files or page images into a single continuous reading result.
- This is especially useful for multi-page photo captures, sequential scan folders, books split into many images, or any document where many source files really belong to one output.
- In merge mode, Chronicle also applies sequence lock for `page 01`, `page 02`, and similar filename patterns so the combined output stays in reading order.

### Extraction Safeguards and Fidelity Controls

Chronicle enforces strict fidelity-oriented behavior.

Key protections include:

- zero-guessing / anti-hallucination posture
- no broad spelling correction beyond narrow column-splicing and obvious print-artifact repair
- accessibility remediation for malformed but recoverable source structure, including broken HTML, duplicated OCR layers, damaged paragraph wrapping, broken list structure, and weak table text
- punctuation-only modernization when enabled
- reading may take a bit longer when modern punctuation or abbreviation expansion is enabled, because Chronicle has to correct punctuation and expand abbreviations
- hardcoded archaic-dash spacing repair prevents cleaned `.-` and `,-` sequences from jamming adjacent words together
- intelligent column splicing and print artifact correction for multi-column and damaged print layouts
- novel-mode corruption containment keeps source text corruption from poisoning otherwise readable paragraphs; damaged spans should be isolated instead of merged into fluent prose
- book-mode paragraph continuity rules now explicitly suppress fake hard returns from wrapped scan lines unless the visible prose clearly supports a true paragraph or dialogue break
- book-mode quote disambiguation now explicitly distinguishes apostrophes inside words from dialogue quotation marks and can normalize dialogue-style single quotes into double quotation marks when the page evidence clearly supports that reading
- tabular profile can produce a single semantic HTML5 table with narrated summaries, row headers, filtered empty columns, and marked subtotal rows for screen-reader review
- deterministic cleanup for non-HTML outputs
- HTML wrapper normalization for streamed HTML
- bounded chunking defaults for stability
- academic PDF downshift to one-page chunking where needed
- dense scanned newspaper PDFs can automatically downshift to one-page slices when file weight per page suggests a heavy short scan
- dense magazine and periodical PDFs can use the same conservative slicing policy when file weight per page suggests a heavy designed layout
- sequential merge cleanup and synthetic filename heading removal
- output QA checks can flag empty headings, leaked wrappers, placeholder image tokens, empty image sources, non-HTML tag leakage, and legal heading shapes that deserve review
- per-file resilience so one bad item does not abort the whole queue
- temporary-file saving strategy to reduce corrupted partial outputs
- DOCX structure mapping for headings, bullets, numbered lists, pipe tables, and major section page breaks

### Preferences and Advanced Controls

#### Photo Processing

- **Automatic (look for small writing)** works across document presets. Chronicle looks for small writing and can use up to three close-ups along with the full photo. It keeps colour and camera orientation when using close-ups and when reading military photos.
- **Preserve colour and original resolution** uses the full photo in colour at its original size, with the camera orientation applied.
- **Use standard image processing** uses Chronicle's usual photo processing for your reading engine.

Close-ups give the reader a larger view of the area. Review any words it marks as unclear. Chronicle prepares temporary images and leaves the original file intact during preparation.


Chronicle exposes detailed behavior controls through Preferences, including:

- default document profile
- engine override (`Automatic`, Gemini 3.8 Flash, Gemini 3.1 Pro Preview, Claude Sonnet 4.6, or GPT-4o)
- translation mode
- translation target language
- legacy punctuation mode
- historical units and currency mode
- abbreviation expansion mode
- image description mode
- large-print PDF mode
- merge mode
- academic footnote mode
- academic annotation mode
- custom prompt additions
- custom command/rule text
- PDF text-layer omission audit
- page confidence scoring
- low-memory mode
- file collision behavior
- delete-source-file behavior

When `Engine Override` is left on `Automatic`, Chronicle follows the document preset recommendation, can start easier PDFs on the faster Gemini path, and then falls back only to providers that actually have configured API keys. If you force a specific engine in Preferences, Chronicle stays on that manual choice instead of using the adaptive fast-first routing.

File handling behavior in Preferences:

- `File Collision Mode: Skip` leaves an existing output untouched and marks the new run as skipped.
- `File Collision Mode: Overwrite` replaces the existing output with the newly completed run.
- `File Collision Mode: Auto-Number` preserves the older file and writes the new output using an incremented filename.
- `Delete Source File` removes the source only after a successful output write. It does not delete a source file after a failed or interrupted run.

### Provider-Specific PDF Notes

- Gemini: recommended default for degraded scans, archival material, and complex PDF layouts.
- Gemini automatic routing: for supported profiles, clean born-digital PDFs can start on `Gemini 3.8 Flash` first while `Gemini 3.1 Pro Preview` remains available for escalation on hard pages.
- Claude: recommended non-Gemini PDF alternative. Chronicle now prefers Claude Files API uploads for PDF slices, which reduces inline encoding overhead when that route is available locally.
- OpenAI: still useful for general multimodal fallback, but Chronicle's current OpenAI integration is not yet the preferred PDF route. If OpenAI PDF handling cannot continue on the direct path, Chronicle now logs that reason and falls back to PDF text-layer recovery.
- Historical Newspapers: dense short scans can trigger a file-size heuristic that shrinks PDF slicing to one page at a time, and Chronicle logs that decision so slow upload waits are easier to interpret.

### Diagnostics and QA Features

Select a queued PDF and choose **Run Preflight** for a local inspection. Chronicle reports which pages and regions it inspected, suggests a preset based on the evidence, and shows which data may be sent to a provider. Use **Estimate token charge** with your expected input and output token counts and the model's prices. The report can queue a representative trial. The next run processes queued trials first, leaving the full documents for a separate run.

For a text-backed webpage PDF, choose **Use article only** from preflight or set the default in Preferences. This creates a local reading copy and removes recognizable webpage furniture. A PDF with an uncertain headline or competing article columns may need **Full extraction**. Choose **File > Review Workbench** to open saved review links, queue flagged pages, or apply a continuous HTML, chapter-based EPUB, or source reference export to a queued item.

Use **File > Save Collection Project** to checkpoint the current queue, per-file settings and review links to a project file. Open it later with **File > Open Collection Project**. Keep source and output files at the locations used by the project.

Chronicle includes:

- processing log export
- support bundle export with redacted configuration, queue, session, provider status, and processing-log data
- Provider Models with an optional model-list check for configured Gemini, Claude, and OpenAI keys
- resume center summary for saved recoverable sessions
- output comparison helper for checking two Chronicle outputs from the same source
- PDF text-layer omission audit
- output QA warnings after finalization for common structural artifacts
- optional page confidence scoring

Chronicle is particularly well suited to iterative review workflows:

- run a difficult source
- inspect the structured output or `.progress.txt.tmp` sidecar
- adjust preset/toggles
- rerun only the sections or files that need another pass

That makes Chronicle a strong fit for archivists, accessibility reviewers, transcription-heavy projects, and anyone working through genuinely difficult scan quality rather than clean born-digital inputs.

### Intelligent Column Splicing and Print Artifact Correction

Chronicle now includes Intelligent Column Splicing and Print Artifact Correction for difficult printed layouts. The Vision prompt can rejoin words broken across line or column boundaries, suppress false punctuation caused by physical layout artifacts, and correct minor optical print defects when the intended reading is clearly recoverable.

This keeps the reading flow more seamless for screen reader users while preserving historical accuracy at the factual level.

## Project Layout

Chronicle now uses a modularized application package while preserving root launch/build commands.

Key paths:

- `chronicle_gui.py`: primary GUI entrypoint
- `chronicle_runtime.py`: shared prompt and processing logic
- `chronicle_core.py`: shared cleanup and output-normalization helpers
- `chronicle_app/config.py`: profile and model configuration maps
- `chronicle_app/services/`: shared prompting, runtime policy, and scanner-discovery services
- `chronicle_app/ui/dialogs.py`: Preferences and API key dialogs
- `chronicle_app/ui/menus.py`: menu bar wiring
- `chronicle_app/ui/queue_panel.py`: queue UI panel
- `Mac/`: macOS helper scripts

## Installation and Runtime Modes

Chronicle can be used in two main ways:

- frozen app mode
- source mode

## System Requirements

Chronicle currently supports 64-bit desktop builds on macOS 12+ and Windows 10+.

Practical guidance:

- Online minimum: 8 GB RAM, dual-core CPU, stable internet, and 5 GB free storage
- Online recommended: 16 GB RAM or more, modern 4+ core CPU, SSD storage, and 20 GB free space
- Private Offline Mode constrained/emergency floor: 8 GB RAM may work for very small clean documents, but users should expect slower performance or swapping
- Private Offline Mode recommended: 16 GB RAM or more, modern 4+ core CPU, SSD storage, and 20 GB free space
- Heavy workloads: 16-32 GB RAM is strongly recommended for large PDFs, long sessions, and merge-heavy runs

See the full requirements guide in `docs/user/SYSTEM_REQUIREMENTS.md`.

### Frozen App Mode

Frozen builds bundle runtime dependencies and are the preferred path for end users.

Expected outputs:

- macOS: `Chronicle.app`
- Windows: `Chronicle.exe`

Frozen app users do not need to install Python separately.

### Source Mode

Source mode is intended for development, testing, and local builds.

Requirements:

- Python 3.11 or compatible local build environment used by the project scripts
- dependencies from `requirements.txt`
- write access to local output/config locations

Run from source:

```bash
python chronicle_gui.py
```

## Build and Packaging

### macOS Build

Use:

```bash
./build.command
```

The build flow resolves project resources from the current workspace and is intended to remain portable when the repo moves to a new path or machine.

### Windows Build

Use:

```bat
build_windows.bat
```

`build_windows.bat` launches `build_windows.ps1`, which performs dependency preflight and PyInstaller packaging.

### Staged Windows Bundle Workflow

When preparing a Windows build on another machine, use the staged bundle workflow.

On the source machine:

1. Run `./stage_windows_bundle.command`
2. Copy `dist_windows_bundle/Chronicle_Windows_Bundle` to the Windows machine

On the Windows machine:

1. Open `Chronicle_Windows_Bundle`
2. Run `build_windows.bat`
3. If the build fails, inspect `%APPDATA%\Chronicle\logs\windows_build_YYYYMMDD_HHMMSS.log`

Minimum staged bundle contents now include:

- `build_windows.bat`
- `build_windows.ps1`
- `run_a11y_harness.bat`
- `chronicle_gui.py`
- `chronicle_runtime.py`
- `chronicle_core.py`
- `chronicle_app/`
- `requirements.txt`
- `LICENSE`
- `assets/`
- `docs/`

Recommended Windows bundle destination:

- a normal user-writable folder such as `C:\Users\<you>\Documents\Chronicle_Windows_Bundle`

Avoid:

- `Program Files`
- the drive root
- admin-protected folders
- read-only cloud-synced paths when possible

## API Keys and Provider Boundary

Open **File > API Keys...** (shortcut **Alt+K**) and paste the key into its labelled provider field:

- **Google Gemini:** create an API key in [Google AI Studio](https://aistudio.google.com/api-keys). New authorisation keys, usually beginning with `AQ.`, are supported alongside older `AIza` keys. Google now creates authorisation keys by default; see [Google’s API-key guide](https://aistudio.google.com/docs/api-key). Choose the Google Cloud project with the API billing or credits you intend to use.
- **Anthropic Claude:** create an API key in the [Claude Console](https://platform.claude.com/settings/keys), scoped to the workspace you will use. This lets Chronicle select the workspace using the key alone. Claude chat access is separate from API access.
- **OpenAI:** use an API key from the [OpenAI developer platform](https://platform.openai.com/api-keys), including a project key. ChatGPT access is separate from API access.

Google One AI credits are separate from Gemini API billing and do not fund Chronicle’s API requests. Check the billing account linked to your key’s project in Google AI Studio. See [Google’s plan and credit explanation](https://aistudio.google.com/docs/google-ai-plans).

Paste only the key, without quotes or an HTTP header such as `Authorization: Bearer`. Chronicle removes surrounding whitespace and checks for unsupported characters, without requiring a fixed prefix or length. Leave unused provider fields blank; all three may be blank for Private Offline Mode.

Use **Show API keys** when you need to verify the text. **Save API Keys** saves to macOS Keychain or Windows Credential Manager. To reuse a compatible generic entry, choose **Import from system credential store**, identify the entry, and save. The operating system may ask for access. Saving uses the local credential store. In **File > Provider Models**, select a provider to check its model list and get recommendations for your API plan. The check sends no documents and cannot confirm billing or quota.

Chronicle supports API keys for Gemini, Claude, and OpenAI models.

Provider key mapping:

| Vault key | Required for |
| --- | --- |
| `gemini` | Gemini models |
| `claude` | Claude models |
| `openai` | OpenAI models |

Important behavior:

- The first launch after the secure-storage update asks you to remove API keys previously saved by Chronicle. Confirm to clear Chronicle’s vault entries and legacy key files. Then enter the keys you want to use in **File > API Keys**. Choose **Later** to continue offline and return to **API Keys** to complete the reset. If cleanup fails, follow the vault prompt and retry before using online providers.
- Backups made with older versions may still contain legacy key files. Rotating a key in the provider’s console invalidates its old copies.
- Chronicle does not maintain a local document-content database.
- Document content is transmitted to the selected AI provider for processing.
- Chronicle cannot override provider retention, training, or confidentiality policies.

Current provider billing/access notes:

- Google Gemini keys created in Google AI Studio can work on Google's free API tier, subject to current free-tier quotas, rate limits, and region availability.
- Google documents separate Free and Paid tiers for the Gemini API, and some Gemini models are explicitly listed as free of charge on the free tier.
- In practice, a Gemini API key may be enough for Chronicle testing before enabling provider billing.
- Anthropic Claude API access is separate from the consumer Claude.ai chat plans. A Claude free account does not include API access, and Claude chat subscriptions do not include Claude Console/API usage automatically.
- Anthropic's current help center says Claude Console/API usage requires Console access plus billing or credits on the Console side.
- In practice, treat Claude API access for Chronicle as a separate developer setup, not as part of a normal Claude chat subscription.

If confidentiality matters:

- verify the provider's current terms yourself
- use plans/settings that meet your privacy and compliance requirements
- avoid free tiers for sensitive or regulated material unless the provider explicitly guarantees the needed protections

## Preflight, review and collection projects

- Run **Preflight** on a selected PDF to check the pages inspected, usable source text, reading layout and the evidence behind any suggested preset. You choose whether to apply the suggestion. A workload estimate is based on the selected pages. For online jobs, **Estimate token charge** uses the token counts and prices you enter. Chronicle does not know your remaining quota.
- Use **Queue suggested pages as trial** or **Choose trial pages** to test part of a long PDF. The next run processes queued trials first and saves separately named results. Review the trial before extracting the full document.
- Open **File > Review Workbench** to review warnings and follow available source page links. Choose continuous HTML for uninterrupted reading, chaptered EPUB for navigation in an ebook reader, or source-reference HTML for reading alongside the original.
- Use **File > Save Collection Project** and **Open Collection Project** to return to a queue with its saved settings and progress. Keep the original files available at their saved locations.
- Open **Preferences** with **Command+Comma** on macOS or **Alt+P** on Windows. Use Tab to move through each setting, then Save or Cancel.

## Recommended Workflow

A practical Chronicle workflow is:

1. Save provider keys in `File > API Keys...`
2. Set default model/output format/profile
3. Add files or a folder
4. Review queue rows and any per-row settings
5. Use `Start Reading` or `Schedule Reading...`
6. Review outputs in HTML first when accessibility is the priority
7. Save the processing log when you need troubleshooting information

### PDF Page Scoping

Chronicle now supports per-job PDF page scoping from the main window through the `PDF Pages` field. You can enter values such as `1,3,5-7` to read only those pages, or leave the field blank to process the full document.

Benefits:
- Faster testing when you only need to validate a few pages from a long PDF.
- Lower API cost for spot checks, prompt tuning, and regression testing.
- Safer partial reruns when one difficult section needs attention but the rest of the document is already confirmed.
- More truthful progress reporting, because Chronicle now counts only the selected PDF pages as work units for that job.

Important behavior:
- The page scope is stored with the queued row, so different PDFs can use different page selections in the same queue.
- Page scope affects PDF files only; other file types ignore it.
- Chronicle validates the requested pages before a run starts and will stop with a clear message if the scope exceeds the PDF length.

## Screen Reader Validation Guidance

Chronicle is intended to be workable with NVDA and JAWS on Windows, but real-host validation remains essential before calling a build release-ready.

Recommended Windows validation areas:

- app launch and initial focus landing
- menu bar access with Alt shortcuts
- queue review and row announcements
- Preferences dialog traversal
- API Keys dialog traversal and masked/unmasked key entry
- status updates during queue runs
- saved processing log export
- connected-device lookup messaging
- NAPS2 import dialog traversal and results returning to queue
- HTML output review in browser with NVDA/JAWS heading, landmark, and table navigation

Recommended menu shortcut checks:

- `F1`: help for the current control; `Escape` closes it and returns focus
- **Command–Comma**: Settings on macOS. **Alt+P**: Preferences on Windows.
- `Alt+K`: API Keys
- `Alt+S`: Find Connected Devices
- `Alt+N`: Scan via NAPS2
- `Alt+L`: Save Processing Log

## Documentation Map

Main docs worth reading:

- `docs/user/chronicle_help.html`
- `docs/reference/Chronicle_Accessibility_Compliance_Statement.md`
- `docs/user/SYSTEM_REQUIREMENTS.md`
- `docs/policies/DISCLAIMER.md`
- `docs/policies/SECURITY.md`
- `docs/reference/CHANGELOG.md`
- `PLATFORM_LAYOUT.md`

## License

Chronicle is licensed under the GNU Affero General Public License v3.0.

See the top-level `LICENSE` file.

## Legal and Safety Reminder

Chronicle is an AI-assisted document-reading and restructuring tool, not a substitute for professional review or qualified advice.

Do not rely on Chronicle output as the sole basis for:

- medical decisions
- legal advice or court filing conclusions
- financial decisions
- safety-critical decisions
- compliance or evidentiary conclusions without human verification

Always verify important outputs against the original source documents.

## Support the Project

If Chronicle helps your work and you want to support ongoing development, community support is appreciated.

- [GitHub Sponsors](https://github.com/sponsors/harry6116)
- [Make a one-time contribution](https://github.com/sponsors/harry6116?frequency=one-time) — no monthly commitment.

Support is optional. On GitHub Sponsors, choose **One-time** for a single payment or **Monthly** for recurring support. GitHub requires sign-in to sponsor.

- [Buy Me a Coffee](https://buymeacoffee.com/thevoiceguy)
- [Donate via PayPal](https://paypal.me/MarshallVoiceovers)
