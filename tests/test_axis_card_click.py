"""Exercise the actual AxisCard event handler in a minimal Qt stand-in."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]
class AxisCardClick(TestCase):
    def test_left_click_selects_card_other_clicks_delegate(self):
        root=ast.parse((ROOT/'modules/variable/VariableUI.py').read_text(encoding='utf-8'))
        node=next(n for n in ast.walk(root) if isinstance(n,ast.ClassDef) and n.name=='AxisCard')
        class Frame:
            def mousePressEvent(self,event): event.delegated=True
        choose=Mock()
        ns=dict(Q=SimpleNamespace(QFrame=Frame),QtCore=SimpleNamespace(Qt=SimpleNamespace(LeftButton=1)),read=lambda o,k:getattr(o,k),pick_axis=choose)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<AxisCard>','exec'),ns)
        card=ns['AxisCard'](2); event=SimpleNamespace(button=1,accept=Mock()); card.mousePressEvent(event)
        choose.assert_called_once_with(2); event.accept.assert_called_once_with()
        event=SimpleNamespace(button=2,accept=Mock()); card.mousePressEvent(event)
        self.assertTrue(event.delegated); event.accept.assert_not_called(); choose.assert_called_once_with(2)
    def test_interactive_children_keep_their_handlers(self):
        text=(ROOT/'modules/variable/VariableUI.py').read_text(encoding='utf-8')
        self.assertIn('panel(lambda:AxisCard(i))',text)
        self.assertIn('b.clicked.connect(lambda *args,i=i,vals=tuple(vals),kind=kind:pick_axis(i,vals,kind))',text)
        self.assertIn('slider.valueChanged.connect',text)
        self.assertNotIn('slider.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents',text)
