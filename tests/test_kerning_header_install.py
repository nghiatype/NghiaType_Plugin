"""Exercise the real post-construction installer, not just the initial grid."""
import importlib.util
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('kerning_layout',ROOT/'modules/kerning/KerningUI.py')
k=importlib.util.module_from_spec(sp);sp.loader.exec_module(k)

class KerningHeaderInstall(TestCase):
    def test_installer_preserves_existing_selector_geometry_and_styles(self):
        shell=MagicMock(); shell._kerning_visual_aligned=False
        shell.native_metric_cards={}; shell.kerning_step_buttons=[]
        palette={name:'#123456' for name in ('surfaceContainerLowest','surfaceContainerLow','background','outlineVariant','primary','onSurface','onSurfaceVariant','primaryContainer','onPrimaryContainer')}
        k.install_kerning_layout(shell,MagicMock(),MagicMock(),MagicMock(),MagicMock(),palette)
        for widget in (shell.native_class_panel,shell.native_glyph_panel,shell.native_class_head,shell.native_glyph_head,shell.native_all_button,shell.native_clear_button,shell.native_filter):
            for method in ('setStyleSheet','setFixedHeight','setMinimumHeight','setMinimumWidth','setObjectName','setSizePolicy'):
                getattr(widget,method).assert_not_called()
        for head in (shell.native_class_head,shell.native_glyph_head):
            head.layout.assert_not_called()
        for table in (shell.native_class_table,shell.native_glyph_table):
            table.setMinimumHeight.assert_not_called()
        self.assertTrue(shell._kerning_visual_aligned)
        shell.reflow_kerning_toolbar.assert_called_once()

    def test_native_header_pair_has_single_height_and_matching_surfaces(self):
        src=(ROOT/'NghiaType.py').read_text(encoding='utf-8')
        self.assertIn("class_header_grid = self.components.selector_header",src)
        self.assertIn("header_height = max(self.components.SELECTOR_HEADER_HEIGHT,",src)
        self.assertIn("class_head.setFixedHeight(header_height)",src)
        self.assertIn("glyph_head.setFixedHeight(header_height)",src)
        self.assertIn("selector_surface(class_panel, class_body, M3_LIGHT)",src)
        self.assertIn("selector_surface(glyph_panel, glyph_body, M3_LIGHT)",src)
