import importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'ui'/(name+'.py'))
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
C=load('Components'); T=load('Theme')
class StatusStyle(unittest.TestCase):
    def test_semantic_ink_across_all_themes(self):
        for theme in T.THEMES:
            colors=T.load_theme(str(ROOT),theme)
            for pill,icon,role in [('success','matching','success'),('missing','confirmed missing','error'),('review','review','warning'),('info','info','onSurfaceVariant')]:
                self.assertEqual(C.status_pill_colors(pill,colors)[0],colors[role])
                self.assertEqual(C.status_spec(icon,colors)[1],colors[role])
    def test_review_distinct_from_confirmed_missing(self):
        p=T.load_theme(str(ROOT))
        self.assertNotEqual(C.status_spec('review',p)[1],C.status_spec('confirmed missing',p)[1])
    def test_marker_codes(self):
        self.assertEqual(C.AXIS_MARKERS,{'Master':('\uEB33',''),'Instance':('\uF138',''),'Default':('\uF178','')})
        self.assertEqual(C.AXIS_MARKER_SIZE,16)

    def test_preview_cursor_native_code(self):
        self.assertEqual(C.AXIS_PREVIEW_CURSOR, '\uF8AA')
        self.assertEqual(C.AXIS_PREVIEW_CURSOR_SIZE,20)
