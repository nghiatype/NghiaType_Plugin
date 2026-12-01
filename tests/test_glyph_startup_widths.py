"""Regression for Beta 29's unbound family_action_widths at startup."""
import ast
import symtable
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

SOURCE = Path(__file__).resolve().parents[1] / 'modules/glyph/GlyphUI.py'

class GlyphStartupWidths(TestCase):
    def test_family_width_is_bound_locally(self):
        root = symtable.symtable(SOURCE.read_text(encoding='utf-8'), str(SOURCE), 'exec')
        def descend(table):
            yield table
            for child in table.get_children():
                yield from descend(child)
        scope = next(t for t in descend(root) if t.get_name() == '_make_ui' and 'family_action_widths' in t.get_identifiers())
        symbol = scope.lookup('family_action_widths')
        self.assertTrue(symbol.is_local() and symbol.is_assigned())

    def test_minimum_width_uses_shared_action_widths(self):
        root = ast.parse(SOURCE.read_text(encoding='utf-8'))
        method = next(n for n in ast.walk(root) if isinstance(n, ast.FunctionDef) and n.name == '_make_ui' and any(isinstance(k, ast.Name) and k.id == 'family_action_widths' for k in ast.walk(n)))
        body = next(n.body for n in ast.walk(method) if isinstance(n, (ast.FunctionDef, ast.If, ast.Try, ast.With, ast.For)) and any(isinstance(s, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'family_action_widths' for t in s.targets) for s in n.body))
        i = next(i for i,s in enumerate(body) if isinstance(s,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='family_action_widths' for t in s.targets))
        tree = ast.Module(body=body[i:i+2], type_ignores=[])
        helper = Mock(return_value=(64,80)); pane=Mock(); qt=object(); theme=object()
        shell=SimpleNamespace(components=SimpleNamespace(selector_action_widths=helper),theme=theme,ui_font_family='Segoe UI')
        exec(compile(tree, str(SOURCE),'exec'), {'shell':shell,'QtGui':qt,'left_pane':pane})
        helper.assert_called_once_with(qt,theme,'Segoe UI')
        pane.setMinimumWidth.assert_called_once_with(343)
