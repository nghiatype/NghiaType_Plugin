"""Beta 24: independent status filters and shared table toolbar."""
import ast
import importlib.util
from pathlib import Path
import unittest
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'modules/variable/VariableUI.py'
spec=importlib.util.spec_from_file_location('filter_model',ROOT/'modules/variable/WorkspaceModel.py')
model=importlib.util.module_from_spec(spec); spec.loader.exec_module(model)
class FindingsFilter(unittest.TestCase):
    def test_severity_selection_is_exclusive_and_repeatable(self):
        tree=ast.parse(SOURCE.read_text()); create=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='create_tab'); fn=next(n for n in create.body if isinstance(n,ast.FunctionDef) and n.name=='set_severity')
        values=[]; ns={'sev':SimpleNamespace(setCurrentIndex=lambda i:values.append(('index',i))), 'severity_buttons':[], 'sync_segments':lambda bs,i:values.append(('selected',i))}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),str(SOURCE),'exec'),ns)
        for i in (0,1,2,2,0): ns['set_severity'](i)
        self.assertEqual(values,[(kind,i) for i in (0,1,2,2,0) for kind in ('index','selected')])
    def test_combined_deduplicated_and_review_first(self):
        r=(0,'Light','Native compatibility review','x','Review'); i=(0,'Light','Nested component','y','Info')
        index={'A':[i],'Z':[r,i],'B':[r]}
        self.assertEqual(model.matching(index,[0],'All'),[('B',[r]),('Z',[r,i]),('A',[i])])
        self.assertEqual(model.matching(index,[0],'Review'),[('B',[r]),('Z',[r])])
        self.assertEqual(model.matching(index,[0],'Info'),[('A',[i]),('Z',[i])])
        self.assertFalse(model.matching(index,[0],'All',master='Black'))
    def test_toolbar_and_default(self):
        source=SOURCE.read_text(); self.assertIn("compact_segments(filters,('All','Review','Info')",source); self.assertIn("master_filter=combo(checks_row,('All masters',))",source); self.assertIn("('All','Review','Info')[severity_index]",source); self.assertIn('sev.setCurrentIndex(0); sync_segments(severity_buttons,0)',source); self.assertNotIn('captions=(\'%d \'%review',source)
