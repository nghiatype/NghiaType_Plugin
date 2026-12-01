"""Beta 25 UI and module-scoped locale regressions (no FontLab runtime)."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
ui=load('variable_ui','modules/variable/VariableUI.py')
lang=load('live_language','ui/LiveLanguage.py')
cats={l:json.loads((ROOT/'locales'/f'{l}.json').read_text()) for l in ('en','vi')}
class VariableLocalePolish(unittest.TestCase):
    def test_join_retranslates_checks(self):
        live=lang.LiveLanguage(cats,'vi')
        with patch.dict(sys.__dict__,{'_nghiatype_live_language':live}):
            text=ui.join_text(', ',[ui.tr('Curve Smoothness'),ui.tr('Glyph Consistency')])
            self.assertIsInstance(text,lang.LiveText)
            self.assertEqual(live.render(text.expression,'en'),'Curve Smoothness, Glyph Consistency')
            self.assertEqual(live.render(text.expression,'vi'),str(text))
    def test_prefix_error_retranslates_and_keeps_name(self):
        live=lang.LiveLanguage(cats,'vi')
        with patch.dict(sys.__dict__,{'_nghiatype_live_language':live}):
            text=ui.tr_message(ValueError('Component glyph not found: Aacute'))
            self.assertEqual(str(text),'Không tìm thấy glyph của component: Aacute')
            self.assertEqual(live.render(text.expression,'en'),'Component glyph not found: Aacute')
    def test_scoped_keys_and_formats(self):
        keys={l:{k for k in cats[l]['messages'] if k.startswith('variable.')} for l in cats}
        self.assertEqual(keys['en'],keys['vi'])
        for l in cats:
            for k in keys[l]:
                fmt=lambda x:re.findall(r'%[sdgfi]',x)
                self.assertEqual(fmt(k),fmt(cats[l]['messages'][k]),k)
        self.assertEqual(cats['en']['messages']['variable.Designspace'],'Axes Profile')
    def test_ui_polish_source(self):
        s=(ROOT/'modules/variable/VariableUI.py').read_text()
        g=(ROOT/'modules/glyph/GlyphUI.py').read_text()
        self.assertNotIn("small_label('Preview coordinate'",s)
        self.assertIn('reload_pair.setFixedHeight(comp.ACTION)',s)
        self.assertIn('class MapGuides',s)
        self.assertIn('QtCore.Qt.DashLine',s)
        self.assertIn('self.rows_badge.setFixedHeight(28)',g)
        self.assertIn('self.master_strip.setFixedHeight(48)',g)
