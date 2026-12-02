import unittest

from secstab.pilot_text_qa import choose_span, compare, extract_blocks


class PilotTextQATests(unittest.TestCase):
    def fixture(self):
        paras = [f'Risk {i} involves a material operating uncertainty which could affect the ability of '
                 'the issuer to perform under its obligations over time.' for i in range(5)]
        opening, following = 'Item 1A. Risk Factors', 'Item 1B. Unresolved Staff Comments'
        body = ''.join(f'<p>{p}</p>' for p in paras)
        raw = (f'<html><p>{opening}</p><p>{following}</p>'
               f'<p>{opening}</p><div hidden><p>hidden</p></div>'
               f'<p>Table of Contents</p>{body}<p>{following}</p></html>').encode()
        mapping = dict(retained_lines=[{'line_index': 2, 'text': opening}], boundary={'heading_end_line': 2},
                       removed_lines=[{'text': 'Table of Contents', 'reason': 'navigation_label'}],
                       following_heading=following, last_retained_line=paras[-1])
        return raw, '\n\n'.join([opening, *paras]), mapping

    def test_stream_discards_toc_and_verifies_body_text_and_artifacts(self):
        raw, exact, mapping = self.fixture()
        result = compare(raw, exact, mapping, 'synthetic')
        self.assertEqual((result['stream_start'], result['stream_item_1b']), (2, 9))
        self.assertEqual(result['removals'], {'navigation_label': 1})
        with self.assertRaisesRegex(ValueError, 'retained_disclosure_differs'):
            compare(raw, exact.replace('Risk 2', 'Risk 3'), mapping, 'synthetic')
        with self.assertRaisesRegex(ValueError, 'page_furniture_sequence_differs'):
            compare(raw, exact, dict(mapping, removed_lines=[]), 'synthetic')
        with self.assertRaisesRegex(ValueError, 'following_item_1b_differs'):
            compare(raw, exact, dict(mapping, following_heading='Item 2'), 'synthetic')

    def test_ambiguous_long_sections_are_excluded(self):
        raw, _, _ = self.fixture()
        with self.assertRaisesRegex(ValueError, 'stream_boundary_ambiguous:2'):
            choose_span(extract_blocks(raw+raw))

    def test_stream_distinguishes_decoded_references_from_literal_dashes(self):
        self.assertEqual(extract_blocks(b'<p>A&#150;B&#x97;C</p>')[0], ('A–B—C', [(150, '–'), (151, '—')]))
