"""Regression for the Beta 11 legend / curve-pair local-name collision."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'modules' / 'variable' / 'VariableUI.py'

class Widget:
    def __init__(self): self.visible = None
    def setVisible(self, value): self.visible = value
    def setWordWrap(self, value): pass
    def setToolTip(self, value): pass

class Layout:
    # Deliberately no setVisible: Qt layouts are not widgets.
    def __init__(self, *args): pass
    def setContentsMargins(self, *args): pass
    def setSpacing(self, *args): pass
    def addWidget(self, *args): pass

class VariableVisibility(unittest.TestCase):
    def test_curve_pair_visibility_after_legend_creation(self):
        tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
        create = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'create_tab')
        callback = next(n for n in create.body if isinstance(n, ast.FunctionDef) and n.name == 'options_changed')
        visibility = [n for n in ast.walk(callback) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'setVisible']
        targets = {n.value.func.value.id for n in visibility}
        # Run actual initialization assignments for the visibility targets, then the actual legend loop.
        init = [n for n in create.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in targets for t in n.targets)]
        legend = next(n for n in create.body if isinstance(n, ast.For) and 'AXIS_MARKERS' in ast.unparse(n.iter))
        ns = dict(Q=SimpleNamespace(QWidget=Widget,QHBoxLayout=Layout), comp=SimpleNamespace(AXIS_MARKERS={'Master':('a','b'),'Instance':('c','d'),'Default':('e','f')}, AXIS_MARKER_SIZE=16), legend_l=Layout(), icon_label=lambda *a,**kw: Widget(), small_label=lambda *a:Widget(), ui=lambda w,k,*a:getattr(w,k)(*a), tr=lambda s:s, marker_help={s:s for s in ('Master','Instance','Default')})
        def run(nodes): exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),'exec'),ns)
        run(init+[legend])
        for group,checked,expected in [(0,False,False),(0,True,True),(1,True,False),(2,True,False)]:
            ns.update(g=group,checked=lambda i,c=checked:c)
            run(visibility)
            for target in targets:
                self.assertIsInstance(ns[target],Widget)
                self.assertEqual(ns[target].visible,expected)

    def test_designspace_count_row_removed(self):
        source = SOURCE.read_text(encoding='utf-8')
        tree = ast.parse(source)
        create = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'create_tab')
        switch = next(n for n in create.body if isinstance(n, ast.FunctionDef) and n.name == 'switch')
        self.assertNotIn('axis_counts', source)
        self.assertNotIn('count_layout', source)
        visibility = [n for n in ast.walk(switch) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) == 'checks_widget.setVisible']
        self.assertEqual(len(visibility), 1)
        code = compile(ast.Module(body=visibility, type_ignores=[]), str(SOURCE), 'exec')
        widget = Widget()
        for group in (0, 1, 2, 0):
            exec(code, dict(g=group, checks_widget=widget))
            self.assertEqual(widget.visible, group != 2)
        self.assertIn('checks_row=Q.QHBoxLayout(checks_widget)', source)
        self.assertIn('layout.addWidget(checks_widget)', source)
        self.assertIn("tr('%d axes · %d masters · %d instances · %d to review')", source)

class PreviewLayout(unittest.TestCase):
    def test_compact_location_table_and_no_coordinate_dialog(self):
        source=SOURCE.read_text(encoding='utf-8')
        self.assertIn('rl.addWidget(location_card,0)',source)
        self.assertIn('locations.setFixedHeight(4*comp.ROW)',source)
        self.assertIn('locations.setVerticalScrollMode(Q.QAbstractItemView.ScrollPerItem)',source)
        self.assertIn('rl.addWidget(previewbox,1)',source)
        self.assertNotIn('pvcustom',source)
        self.assertNotIn('def custom_dialog',source)
        self.assertIn('preview.custom_location(fl,coordinates',source)

    def test_preview_frame_uses_common_em_and_baseline(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('preview_ui',SOURCE)
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        for w,h in ((420,300),(420,160),(160,420)):
            frames=[]
            for bx,by,bw,bh in ((-20,0,500,500),(10,0,520,900),(0,-220,480,720)):
                sw,sh,s,dx,dy=mod.preview_frame(bx,by,bw,bh,w,h,1000)
                self.assertEqual((sw,sh),(w,h))
                self.assertGreater(s,0)
                self.assertAlmostEqual(bx*s+dx,(w-bw*s)/2)
                self.assertGreaterEqual(dy-(by+bh)*s,17.99)
                self.assertLessEqual(dy-by*s,h-17.99)
                frames.append((s,dy))
            self.assertEqual(frames[0],frames[1])
            self.assertEqual(frames[0],frames[2])
            # A very large glyph remains visible without moving the baseline.
            _,_,s,dx,dy=mod.preview_frame(-100,-700,3000,2700,w,h,1000)
            self.assertLess(s,frames[0][0]); self.assertEqual(dy,frames[0][1])
            self.assertGreaterEqual(dy-2000*s,17.99)
            self.assertLessEqual(dy+700*s,h-17.99)

    def test_preview_em_normalizes_different_upm(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('preview_ui',SOURCE)
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        f1=mod.preview_frame(0,0,500,500,420,300,1000)
        f2=mod.preview_frame(0,0,1000,1000,420,300,2000)
        self.assertAlmostEqual(f1[2],2*f2[2]); self.assertEqual(f1[4],f2[4])
        read=lambda o,k: (o or {}).get(k)
        self.assertEqual(mod.preview_upm({'upm':2048},read),2048)
        self.assertEqual(mod.preview_upm({'info':{'unitsPerEm':2000}},read),2000)
        self.assertEqual(mod.preview_upm({},read),1000)

class QuietScanAndMarkers(unittest.TestCase):
    def test_successful_scan_retains_performance_in_report_not_stdout(self):
        source=SOURCE.read_text(encoding='utf-8')
        self.assertNotIn("print('Variable Check / '",source)
        self.assertIn("'\\nPerformance: '+str(r['performance'])",source)
        self.assertIn("host.record_event('Variable Check','Group Scan'",source)
        self.assertNotIn('NghiaType BrowseSettings | project root:',(SOURCE.parents[2]/'NghiaType.py').read_text(encoding='utf-8'))

    def test_map_and_rail_use_shared_system_markers(self):
        source=SOURCE.read_text(encoding='utf-8')
        self.assertNotIn("cursor.setText('+')",source)
        self.assertIn('comp.AXIS_PREVIEW_CURSOR,c[',source)
        self.assertEqual(source.count("comp.AXIS_MARKERS['Default'][0]"),2)
        self.assertIn('comp.button_icon(b,QtCore,Q,host.system_icon_font_family,code,fg,comp.AXIS_MARKER_SIZE)',source)
