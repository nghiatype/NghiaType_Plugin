"""Regression coverage for append-only OT synchronization and panel sizing."""
import ast
from pathlib import Path
from unittest import TestCase
from modules.kerning import Crosscheck, SyncPreview, Preflight, KernReader


def preview(native, text, issues=()):
    classes, parse_issues = KernReader.parse_classes(text)
    report = Crosscheck.compare_kerning(native, classes,
                                        KernReader.pair_roles(text),
                                        list(parse_issues) + list(issues))
    result = SyncPreview.build_ot_sync_preview(report)
    result['source_mode'] = 'LIVE_CROSSCHECK_SNAPSHOT'
    return result


def preflight(plan, native, text, selected):
    glyphs = set(g for members, _ in native.values() for g in members)
    glyphs.update(g for _, members in KernReader.parse_classes(text)[0] for g in members)
    return Preflight.prepare_ot_preflight(
        plan, selected, text, text, KernReader, native, native, glyphs, glyphs,
        '', '', 'font.vfc', 'font.vfc', 'Regular', 'Regular', 8,
        original_master_count=1, live_master_count=1)


class OTSyncConflictScope(TestCase):
    def test_designer_counts_and_preflight(self):
        common = ['a'] + ['base%d' % i for i in range(25)]
        additions = 'abreveacute abrevedotbelow abrevegrave abrevehoi abrevetilde acircumflexacute acircumflexdotbelow acircumflexgrave acircumflexhoi acircumflextilde adotbelow ahoi'.split()
        extras = ['adieresis', 'amacron', 'aring']
        native = {'a2': (common + additions, 'KernRight')}
        text = '@_a = [%s];\npos V @_a -30;' % ' '.join(common + extras)
        p = preview(native, text)
        g = p['groups'][0]
        self.assertEqual(g['status'], 'READY')
        self.assertEqual(set(g['proposed']), set(additions))
        self.assertEqual(g['ot_only'], extras)
        self.assertEqual(g['blocked'], [])
        self.assertIn('OT_HAS_UNMATCHED_MEMBERS', g['warnings'])
        chosen = [('_a', a) for a in additions]
        report = preflight(p, native, text, chosen)
        self.assertEqual(report['blockers'], [])
        after = dict(KernReader.parse_classes(report['proposed_kern'])[0])['_a']
        self.assertEqual(after[:29], common + extras)
        self.assertEqual(len(after), 41)
        self.assertEqual(KernReader.pos_lines(text), KernReader.pos_lines(report['proposed_kern']))
        after_plan = preview(native, report['proposed_kern'])
        self.assertEqual(after_plan['candidate_unique_memberships'], 0)
        self.assertEqual(after_plan['groups'][0]['status'], 'REVIEW')

    def test_same_side_conflict_against_unmapped_class(self):
        native = {'a2': (['a', 'ahoi', 'adotbelow'], 'KernRight')}
        text = '@_a = [a aring];\n@_other = [b ahoi];\npos V @_a -30;\npos V @_other -20;'
        p = preview(native, text)
        g = p['groups'][0]
        self.assertEqual(g['proposed'], ['adotbelow'])
        self.assertEqual(g['blocked'], ['ahoi'])
        self.assertIn('@_other', g['blocked_reasons']['ahoi'][0])
        self.assertFalse(preflight(p, native, text, [('_a', 'adotbelow')])['blockers'])
        self.assertIn('SELECTION_NOT_IN_VERIFIED_PLAN', preflight(p, native, text, [('_a', 'ahoi')])['blockers'])

    def test_opposite_side_overlap_allowed(self):
        native = {'a2': (['a', 'ahoi'], 'KernRight')}
        text = '@_a = [a aring];\n@_other = [b ahoi];\npos V @_a -30;\npos @_other V -20;'
        p = preview(native, text)
        self.assertEqual(p['groups'][0]['proposed'], ['ahoi'])
        self.assertFalse(preflight(p, native, text, [('_a', 'ahoi')])['blockers'])

    def test_shared_both_sides_only_intersection(self):
        native = {'a': (['a', 'ahoi', 'adotbelow'], 'KernLeft'),
                  'a2': (['a', 'ahoi'], 'KernRight')}
        text = '@_a = [a aring];\npos V @_a -30;\npos @_a V -20;'
        p = preview(native, text); g = p['groups'][0]
        self.assertEqual(g['proposed'], ['ahoi']); self.assertEqual(g['blocked'], ['adotbelow'])
        self.assertFalse(preflight(p, native, text, [('_a', 'ahoi')])['blockers'])

    def test_missing_shared_side_still_blocks(self):
        native = {'a2': (['a', 'ahoi'], 'KernRight')}
        text = '@_a = [a aring];\npos V @_a -30;\npos @_a V -20;'
        g = preview(native, text)['groups'][0]
        self.assertEqual(g['proposed'], []); self.assertIn('UNVERIFIED_OT_SIDE', g['blocking_warnings'])

    def test_parser_warning_still_blocks(self):
        native = {'a2': (['a', 'ahoi'], 'KernRight')}
        text = '@_a = [a aring];\npos V @_a -30;'
        g = preview(native, text, ['parse issue'])['groups'][0]
        self.assertEqual(g['proposed'], []); self.assertIn('OT_PARSE_WARNINGS', g['blocking_warnings'])

    def test_simultaneous_candidate_collision(self):
        native = {'a2': (['a', 'ahoi', 'adotbelow'], 'KernRight'),
                  'b2': (['b', 'ahoi'], 'KernRight')}
        text = '@_a = [a];\n@_b = [b];\npos V @_a -30;\npos V @_b -20;'
        p = preview(native, text); groups = {g['ot_class']:g for g in p['groups']}
        self.assertEqual(groups['_a']['proposed'], ['adotbelow'])
        self.assertEqual(groups['_a']['blocked'], ['ahoi']); self.assertEqual(groups['_b']['blocked'], ['ahoi'])
        self.assertFalse(preflight(p, native, text, [('_a', 'adotbelow')])['blockers'])

    def test_panel_no_fixed_height(self):
        source = (Path(__file__).resolve().parents[1]/'NghiaType.py').read_text(encoding='utf-8')
        ast.parse(source)
        self.assertNotIn('ot_audit_glyph_table.setFixedHeight', source)
        self.assertIn('inspector_body_col.addWidget(self.ot_audit_glyph_table, 1)', source)
        self.assertNotIn('size_ot_audit_glyph_table', source)
