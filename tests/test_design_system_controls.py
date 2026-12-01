"""Shared selector geometry contract and slider stylesheet; no host runtime."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, call, patch
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('shared_components29',ROOT/'ui/Components.py')
c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
C={key:'#'+('%06x'%i) for i,key in enumerate(('surfaceContainerLowest','primary','outlineVariant','surfaceContainer','primaryContainer','onPrimaryContainer','outline','surfaceContainerHigh','surfaceContainerLow'),1)}

class Controls(TestCase):
    def header_fixture(self):
        frame,title,filter_widget,layout = [Mock() for _ in range(4)]
        buttons=(Mock(),Mock())
        q=SimpleNamespace(QGridLayout=Mock(return_value=layout), QLayout=SimpleNamespace(SetMinimumSize=2), QSizePolicy=SimpleNamespace(Minimum=1,Fixed=2,Expanding=3))
        qt=SimpleNamespace(Qt=SimpleNamespace(AlignVCenter=8))
        return frame,title,filter_widget,layout,buttons,q,qt

    def test_shared_two_row_grid_uses_distinct_rows_and_insets(self):
        frame,title,filter_widget,layout,buttons,q,qt=self.header_fixture()
        theme=Mock()
        with patch.object(c,'selector_actions') as shared:
            c.selector_header(frame,title,buttons,filter_widget,qt,q,theme,'Segoe UI',C)
        layout.setContentsMargins.assert_called_once_with(13,10,13,11)
        layout.setVerticalSpacing.assert_called_once_with(c.SPACE)
        layout.setHorizontalSpacing.assert_called_once_with(c.SPACE)
        self.assertEqual(layout.setRowMinimumHeight.call_args_list,[call(0,c.ACTION),call(1,c.ACTION)])
        self.assertEqual(layout.addWidget.call_args_list,[call(title,0,0,1,1,8),call(buttons[0],0,1),call(buttons[1],0,2),call(filter_widget,1,0,1,3)])
        filter_widget.setFixedHeight.assert_called_once_with(c.ACTION)
        shared.assert_called_once_with(buttons,q,theme,'Segoe UI',C)
        frame.setFixedHeight.assert_not_called()
        frame.setMinimumHeight.assert_called_once_with(c.SELECTOR_HEADER_HEIGHT)
        layout.setSizeConstraint.assert_called_once_with(q.QLayout.SetMinimumSize)

    def test_geometry_applied_after_parenting(self):
        frame,title,filter_widget,layout,buttons,q,qt=self.header_fixture()
        def verify_parenting(*args):
            self.assertIn(call.addWidget(buttons[0],0,1),layout.method_calls)
            self.assertIn(call.addWidget(buttons[1],0,2),layout.method_calls)
        with patch.object(c,'selector_actions',side_effect=verify_parenting):
            c.selector_header(frame,title,buttons,filter_widget,qt,q,Mock(),'Segoe UI',C)
        self.assertEqual(c.SELECTOR_HEADER_GAP,8)
        self.assertEqual(c.SELECTOR_HEADER_INSET,10)

    def test_single_row_uses_same_action_geometry(self):
        frame,title,_,layout,buttons,q,qt=self.header_fixture()
        theme=Mock()
        with patch.object(c,'selector_actions') as shared:
            c.selector_header(frame,title,buttons,None,qt,q,theme,'Segoe UI',C)
        layout.setRowMinimumHeight.assert_called_once_with(0,c.ACTION)
        frame.setMinimumHeight.assert_called_once_with(c.SELECTOR_SINGLE_HEIGHT)
        frame.setFixedHeight.assert_not_called()
        shared.assert_called_once_with(buttons,q,theme,'Segoe UI',C)

    def test_native_scrollable_tables_yield_space_before_header(self):
        source=(ROOT/'NghiaType.py').read_text(encoding='utf-8')
        self.assertIn('class_col.addWidget(class_head, 0)',source)
        for name in ('native_class_table','native_glyph_table'):
            self.assertIn('self.'+name+'.setMinimumHeight(0)',source)
            self.assertIn('self.'+name+'.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Ignored)',source)

    def test_buttons_share_dimensions_and_outline_when_disabled(self):
        q=SimpleNamespace(QSizePolicy=SimpleNamespace(Fixed=2)); theme=Mock(); buttons=(Mock(),Mock())
        with patch.object(c,'selector_action_widths',return_value=(64,80)):
            c.selector_actions(buttons,q,theme,'Segoe UI',C)
        buttons[0].setFixedWidth.assert_called_once_with(64); buttons[1].setFixedWidth.assert_called_once_with(80)
        for button in buttons: button.setFixedHeight.assert_called_once_with(c.ACTION)
        a=buttons[0].setStyleSheet.call_args.args[0]; b=buttons[1].setStyleSheet.call_args.args[0]; self.assertEqual(a,b)
        self.assertIn('border-radius:8px',a); self.assertNotIn('min-height:',a); self.assertNotIn('max-height:',a)
        self.assertIn(':disabled{background:'+C['surfaceContainerLowest']+';color:'+C['outline']+';border-color:'+C['outlineVariant'],a)
    def test_selector_outer_and_inner_surfaces(self):
        panel,body=Mock(),Mock(); panel.objectName.return_value='selectorPanel'
        c.selector_surface(panel,body,C)
        self.assertIn('background:'+C['surfaceContainerLow'],panel.setStyleSheet.call_args.args[0])
        self.assertIn('background:'+C['surfaceContainerLowest'],body.setStyleSheet.call_args.args[0])
        self.assertIn('border-bottom-left-radius:13px',body.setStyleSheet.call_args.args[0])
        body.setObjectName.assert_called_once_with('ntSelectorBody')
        for file,expected in (('NghiaType.py',3),('modules/glyph/GlyphUI.py',1)):
            self.assertEqual((ROOT/file).read_text(encoding='utf-8').count('.selector_surface('),expected)

    def test_slider_has_one_rounded_track_no_opaque_page_overlay(self):
        s=c.preview_slider_style(C)
        self.assertIn('border-radius:12px;background:',s)
        self.assertIn('::sub-page:horizontal,QSlider#variablePreviewSlider::add-page:horizontal{background:transparent;border:0;}',s)
        self.assertIn('::handle:horizontal{background:'+C['primary'],s)
        self.assertIn('width:20px;height:20px;margin:0;border-radius:11px',s)
