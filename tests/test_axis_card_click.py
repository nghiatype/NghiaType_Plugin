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

    def test_marker_updates_full_preview_location(self):
        root=ast.parse((ROOT/'modules/variable/VariableUI.py').read_text(encoding='utf-8'))
        node=next(n for n in ast.walk(root) if isinstance(n,ast.FunctionDef) and n.name=='pick_axis')
        from test_audit_views import v
        rows=[('Master','A',(900,100)),('Master','B',(900,150))]
        state={'results':{7:{'axes':[{'design':(100,400,900)},{'design':(50,100,150)}]}},'custom_coordinates':(640,149)}
        fill=Mock()
        ns=dict(state=state,preview_target=lambda:('Custom','',(640,149)),axis_source=lambda _:rows,views=v,fill_locations=fill)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<pick_axis>','exec'),ns)
        ns['pick_axis'](0,(900,),'Master')
        self.assertEqual(state['preview_location'],rows[1]); self.assertIsNone(state['custom_coordinates']); fill.assert_called_once()
    def test_settings_backup_controls_share_height(self):
        s=(ROOT/'NghiaType.py').read_text(encoding='utf-8')
        row=s.split('folder_row=Q.QHBoxLayout();',1)[1].split('def choose_folder',1)[0]
        self.assertIn('folder.setFixedHeight(comp.ACTION)',row)
        self.assertIn('browse.setFixedHeight(comp.ACTION)',row)

    def test_wheel_does_not_change_preview_slider_or_combo(self):
        root=ast.parse((ROOT/'modules/variable/VariableUI.py').read_text(encoding='utf-8'))
        for name,base in [('PreviewSlider','QSlider'),('VariableCombo','QComboBox')]:
            node=next(n for n in ast.walk(root) if isinstance(n,ast.ClassDef) and n.name==name)
            class Control:
                def wheelEvent(self,event): raise AssertionError('Native wheel handler must not run')
            ns=dict(Q=SimpleNamespace(**{base:Control}))
            exec(compile(ast.Module(body=[node],type_ignores=[]),'<WheelControl>','exec'),ns)
            event=SimpleNamespace(ignore=Mock())
            ns[name]().wheelEvent(event)
            event.ignore.assert_called_once_with()
        source=(ROOT/'modules/variable/VariableUI.py').read_text(encoding='utf-8')
        self.assertIn('slider=PreviewSlider(QtCore.Qt.Horizontal)',source)
        self.assertIn('slider.sliderReleased.connect(end_preview_drag)',source)
