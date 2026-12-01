"""Beta 26 presentation regressions; no native FontLab runtime assumed."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('shared_components',ROOT/'ui/Components.py')
c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)

def source(name): return (ROOT/name).read_text(encoding='utf-8')

class FinalPolish(unittest.TestCase):
    def test_popup_retains_host_view_model_and_delegate(self):
        view=Mock(); combo=Mock(); combo.view.return_value=view
        qt=SimpleNamespace(Qt=SimpleNamespace(ScrollBarAlwaysOff=0))
        gui=SimpleNamespace(QFrame=SimpleNamespace(NoFrame=0),QFont=lambda f:f,QListView=Mock())
        with patch.object(c,'prepare_combo_popup'):
            self.assertIs(c.combo_popup(combo,qt,gui,'Segoe UI'),view)
        combo.setView.assert_not_called(); combo.setItemDelegate.assert_not_called(); gui.QListView.assert_not_called()
        view.setUniformItemSizes.assert_called_once_with(False)
    def test_scan_preserves_findings_body(self):
        s=source('modules/variable/VariableUI.py')
        self.assertIn('grid.clear(); grid.setVisible(state[\'group\']!=2); empty.hide()',s)
        self.assertIn('filters_widget.setFixedHeight(comp.ACTION+16)',s)
        self.assertIn('details_head.setFixedHeight(comp.ACTION+16)',s)
    def test_single_row_and_equal_control_height(self):
        g=source('modules/glyph/GlyphUI.py'); r=source('modules/repertoire/RepertoireUI.py')
        self.assertIn('selector_header(families_head, self.family_title,',g)
        self.assertIn('(self.all_button,self.clear_button), self.suffix,',g)
        self.assertIn('family_control_height = shell.components.ACTION',g)
        self.assertIn('self.tone.setFixedHeight(shell.components.ACTION)',g)
        self.assertIn('search.setFixedHeight(host.components.ACTION)',r)
    def test_map_and_suggestion_geometry(self):
        s=source('modules/variable/VariableUI.py')
        self.assertNotIn('master_filter.setFixedWidth(132)',s)
        self.assertIn("fit_master_filter(first['masters'])",s)
        self.assertIn('oy+height+26,width,19,True',s)
        self.assertIn('pen.setWidth(0); pen.setStyle(QtCore.Qt.DashLine)',s)
        self.assertIn('suggestion(outer_card,hints[s])',s)
        self.assertIn("small_label('What to do',13,True,'primary')",s)
        self.assertIn('slider.setStyleSheet(comp.preview_slider_style(c))',s)
        self.assertEqual(s.count('add_preview_slider(cl,i,a)'),2)

    def test_text_width_reserves_combo_chrome(self):
        labels=['All Masters','Tất cả Master','DisplayBlackItalic']
        width=c.text_control_width(labels,lambda label:len(label)*8,chrome=66,minimum=142)
        self.assertGreaterEqual(width,max(len(label)*8 for label in labels)+66)
        self.assertEqual(c.text_control_width([],len,minimum=142),142)
    def test_naming_header_is_outside_scroll(self):
        s=source('NghiaType.py')
        self.assertIn('metadata_layout.addWidget(metadata_header,0)',s)
        self.assertIn('metadata_layout.addWidget(naming_scroll,1)',s)
        self.assertIn('(metadata_header_grid if header else metadata).addWidget',s)
        self.assertIn('naming_workspace.setVisible(mode==0)',s)
    def test_preview_notice_and_knowledge_icon(self):
        s=source('modules/variable/VariableUI.py')
        self.assertIn("ui(pvview,'setToolTip',join_text(' · ',filter(None,(tr('Experimental composite interpolation') if hybrid else ''",s)
        self.assertNotIn("preview_note(join_text(' · ',filter(None,(tr('Experimental composite interpolation')",s)
        self.assertIn('row.addWidget(bulb,0,QtCore.Qt.AlignVCenter)',s)
        self.assertIn('mark_row.addWidget(mark_icon,0,T.AlignVCenter)',source('modules/repertoire/RepertoireUI.py'))

    def test_shared_selector_and_balanced_metrics(self):
        n=source('NghiaType.py'); g=source('modules/glyph/GlyphUI.py')
        self.assertIn('selector_header(class_head, class_title,',n)
        self.assertIn('selector_header(left_head_frame, self.ot_sync_classes_title,',n)
        self.assertIn('selector_header(families_head, self.family_title,',g)
        self.assertEqual(c.SELECTOR_HEADER_HEIGHT,102)
        self.assertEqual(c.SELECTOR_SINGLE_HEIGHT,58)
        self.assertEqual(c.balanced_columns((220,115,255,150),1000,(4,2,4,0)),(324,167,359,150))
        self.assertEqual(c.balanced_columns((220,115,255,150),600,(4,2,4,0)),(220,115,255,150))
        self.assertIn('weights=(4,2,4,0)',n)
        self.assertIn('setTextAlignment(3,T.AlignCenter)',n)

    def test_copy_filters_above_source(self):
        s=source('modules/metrics/MetricsUI.py')
        self.assertLess(s.index('flay.addWidget(scope_row)'),s.index("flay.addWidget(label(_nt_tr('Source glyph')))"))
        self.assertLess(s.index('flay.addWidget(anchor_row)'),s.index("flay.addWidget(label(_nt_tr('Source glyph')))"))

    def test_preview_has_no_title_or_redundant_inline_instructions(self):
        s=source('modules/variable/VariableUI.py')
        for token in ('pvname','set_preview_title','target_title',"preview_note(tr('Select a Master or Named Instance.'))", "preview_note(tr('Enter a glyph name or Unicode character.'))"):
            self.assertNotIn(token,s)
        self.assertIn("preview_note(tr('Preview unavailable: %s')%tr_message(exc))",s)
        self.assertIn('preview_footer.hide()',s)
        self.assertIn("preview_coordinates(r['axes'],coordinates,advance_width)",s)
