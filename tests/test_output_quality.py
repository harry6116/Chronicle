import unittest

from chronicle_app.services.output_quality import analyze_output_quality, build_run_health_summary


class OutputQualityTest(unittest.TestCase):
    def test_column_layout_declines_to_split_printed_blocks_across_gutters(self):
        from types import SimpleNamespace
        from chronicle_app.services.newspaper_recovery import newspaper_column_regions

        words = [(left+x, y, left+x+34, y+7, 'Text', 0, 0, 0)
                 for left in (0, 200, 400, 600) for y in range(140, 900, 20) for x in (10, 44, 78, 112, 146)]
        rect = SimpleNamespace(x0=0, y0=0, x1=800, y1=1000, width=800, height=1000)
        page = SimpleNamespace(rect=rect, get_text=lambda kind: words if kind == 'words' else [])
        self.assertEqual(len(newspaper_column_regions(page)[1]), 4)
        page.get_text = lambda kind: words if kind == 'words' else [(340, 420, 520, 431, 'Printed headline spanning two columns', 0, 0)]
        self.assertIsNone(newspaper_column_regions(page))

    def test_column_read_is_atomic_and_keeps_source_citation(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from chronicle_app.services.newspaper_recovery import assemble_newspaper_columns

        original = '<p>Some text</p><footer><cite>Source library</cite></footer>'
        page = SimpleNamespace(get_text=lambda _: [])
        layout = ((0, 0, 100, 20), [(0, 20, 50, 100), (50, 20, 100, 100)])
        data = '<p>A readable fragment with at least eight printed words.</p>'
        with patch('chronicle_app.services.newspaper_recovery.newspaper_column_regions', return_value=layout):
            self.assertEqual(assemble_newspaper_columns(original, page, lambda _, n: data if n < 2 else ''), '')
            combined = assemble_newspaper_columns(original, page, lambda _, n: f'```html\n{data}\n```')
        self.assertIn('<section aria-label="Column 2">', combined)
        self.assertIn('<footer><cite>Source library</cite></footer>', combined)
        self.assertNotIn('```', combined)

    def test_newspaper_crops_require_a_unique_source_heading(self):
        from types import SimpleNamespace
        from chronicle_app.services.newspaper_recovery import newspaper_section_clips

        heading = (630, 970, 720, 983, 'INDEX\nTO\nADVERTISEMENTS.', 0, 0)
        rect = SimpleNamespace(x0=0, y0=0, x1=800, y1=1200, width=800, height=1200)
        page = SimpleNamespace(rect=rect, get_text=lambda _: [heading])
        [(left, top, right, bottom)] = newspaper_section_clips(page, 'index')
        self.assertLess(left, heading[0])
        self.assertGreater(right, heading[2])
        self.assertLess(top, heading[1])
        self.assertGreater(bottom, heading[3])
        page.get_text = lambda _: [heading, heading]
        self.assertEqual(newspaper_section_clips(page, 'index'), [])

    def test_targeted_newspaper_recovery_preserves_existing_ads_and_rejects_incomplete_readings(self):
        from chronicle_app.services.newspaper_recovery import recover_newspaper_sections

        draft = ('<section><h2>Index to Advertisements.</h2></section>'
                 '<aside><h2>To Perth by Air</h2><p>Fare £18</p></aside>'
                 '<section><h2>Inter-State Shipping Sailings.</h2>'
                 '<p>[Illegible Micro-text: approx 700 words covering shipping.]</p></section>')
        index = ('<table><tr><th scope="col">Category</th><th scope="col">Page</th></tr>'
                 '<tr><td>Auctions</td><td>2</td></tr><tr><td>Shipping</td><td>1</td></tr>'
                 '<tr><td>Business Notices</td><td>1</td></tr></table>')
        calls = []

        def read(section):
            calls.append(section)
            return index if section == 'index' else '<p>Only a few shipping words.</p>'

        recovered = recover_newspaper_sections(draft, read)
        self.assertEqual(calls, ['index', 'shipping'])
        self.assertIn('<td>Auctions</td><td>2</td>', recovered)
        self.assertEqual(recovered.count('Fare £18'), 1)
        self.assertIn('approx 700 words', recovered)
        self.assertNotIn('Only a few shipping words', recovered)

    def test_comic_panel_gaps_are_flagged_and_per_page_numbering_can_reset(self):
        from chronicle_app.services.output_quality import COMIC_PANEL_ORDER_WARNING

        bad = '<h2>Panel 1</h2><h2>Panel 2</h2><h2>Panel 4</h2>'
        good = '<h2>Panel 1</h2><h2>Panel 2</h2><h2>Page 2</h2><h2>Panel 1</h2><h2>Panel 2</h2>'
        self.assertIn(COMIC_PANEL_ORDER_WARNING, analyze_output_quality(bad, fmt='html', doc_profile='comic')['warnings'])
        self.assertNotIn(COMIC_PANEL_ORDER_WARNING, analyze_output_quality(good, fmt='html', doc_profile='comic')['warnings'])

    def test_newspaper_flags_a_bulk_unreadable_placeholder_but_not_a_single_unclear_word(self):
        from chronicle_app.services.output_quality import NEWSPAPER_UNREADABLE_BLOCK_WARNING

        marker = '[Illegible Micro-text: approx 700 words covering shipping arrivals.]'
        for fmt in ('html', 'txt'):
            with self.subTest(fmt=fmt):
                report = analyze_output_quality(marker, fmt=fmt, doc_profile='newspaper')
                self.assertIn(NEWSPAPER_UNREADABLE_BLOCK_WARNING, report['warnings'])
                report = analyze_output_quality('A boat named [Illegible Word: C—].', fmt=fmt, doc_profile='newspaper')
                self.assertNotIn(NEWSPAPER_UNREADABLE_BLOCK_WARNING, report['warnings'])

    def test_newspaper_flags_heading_without_its_index_entries(self):
        empty = '<section aria-label="Index"><h2>INDEX TO <em>ADVERTISEMENTS</em>.</h2><p>&nbsp;</p></section>'
        next_section = '<aside><h2>To Perth by air</h2><p>Fare £18</p></aside>'
        for profile in ('newspaper', 'modern_newspaper'):
            with self.subTest(profile=profile):
                report = analyze_output_quality(empty + next_section, fmt='html', doc_profile=profile)
                self.assertIn('advertisement or listings heading has no entries', report['warnings'])
                complete = empty.replace('&nbsp;', '<strong>Shipping</strong> (page 8)')
                self.assertTrue(analyze_output_quality(complete + next_section, fmt='html', doc_profile=profile)['ok'])

    def test_analyze_output_quality_flags_html_artifacts(self):
        report = analyze_output_quality(
            "<html><body><h2></h2><p>IMAGE_PLACEHOLDER</p><img src=''></body></html>",
            fmt="html",
            doc_profile="magazine",
        )

        self.assertFalse(report["ok"])
        self.assertIn("empty heading", report["warnings"])
        self.assertIn("image placeholder token", report["warnings"])
        self.assertIn("empty image source", report["warnings"])

    def test_analyze_output_quality_flags_legal_false_headings(self):
        report = analyze_output_quality(
            "<html><body><h3>31 January 2029.</h3></body></html>",
            fmt="html",
            doc_profile="legal",
        )

        self.assertFalse(report["ok"])
        self.assertIn("date-only legal heading", report["warnings"])

    def test_analyze_output_quality_flags_html_leak_in_text(self):
        report = analyze_output_quality("<figure>chart</figure>", fmt="txt")

        self.assertFalse(report["ok"])
        self.assertIn("HTML tag leaked into non-HTML output", report["warnings"])

    def test_build_run_health_summary_includes_qa_summary(self):
        summary = build_run_health_summary(
            file_name="source.pdf",
            output_path="/tmp/source.html",
            fmt="html",
            doc_profile="magazine",
            engine_label="gemini-2.5-pro",
            total_units=12,
            resumed_units=3,
            qa_report={"summary": "Output QA passed."},
        )

        self.assertIn("File: source.pdf", summary)
        self.assertIn("Recovered from previous session: 3", summary)
        self.assertIn("Output QA passed.", summary)


if __name__ == "__main__":
    unittest.main()
