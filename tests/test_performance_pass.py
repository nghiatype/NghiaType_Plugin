import unittest
from types import SimpleNamespace as O
from test_anchor_metric_audit import metric, fixture, layer
from test_axis_audit import a as axis
from test_cooperative_audits import geom_fixture,component,interpolation

class PerformancePass(unittest.TestCase):
    def test_width_only_does_not_read_bounds(self):
        class WidthLayer:
            name='Light'; isMasterLayer=True; isService=False; advanceWidth=25
            @property
            def inkBox(self): raise AssertionError('Bounds must not be read')
        r=metric.scan(*fixture({'acutecomb':([0x301],[],[WidthLayer()])}),include_bounds=False)
        self.assertEqual(r['stats']['sidebearing bounds not checked'],1)
        self.assertEqual(metric.issues(r)[0][2],'Combining width review')
        self.assertIn('sidebearing bounds not checked',metric.issues(r)[0][3])
    def test_width_rules_same_for_valid_bounds(self):
        args=fixture({'acutecomb':([0x301],[],[layer('Light',25),layer('Bold',0)]),'A':([65],[],[layer('Light',-5)])})
        self.assertEqual([r[:3] for r in metric.issues(metric.scan(*args))],[r[:3] for r in metric.issues(metric.scan(*args,include_bounds=False))])
    def test_location_sweep_matches_old(self):
        import random
        rng=random.Random(42)
        locations=[(str(i),(rng.randrange(10)*0.0000006,rng.randrange(8),rng.randrange(10))) for i in range(390)]
        expected=[[n for j,(n,d) in enumerate(locations) if j!=i and all(abs(x-y)<=axis.EPS for x,y in zip(c,d))] for i,(_,c) in enumerate(locations)]
        self.assertEqual(axis.duplicate_locations(locations),expected)
    def test_context_only_retains_needed_findings(self):
        f,p=geom_fixture(); snap=component.shared.capture(f,p)
        full=component.scan(f,p,snapshot=snap)
        reduced=component.shared.master.drain(component.scan_steps(f,p,snapshot=snap,context_only=True))
        retained={'Component structure review','Mixed layer review','Transform parity review','Missing component','Dependent missing component','Component cycle','Dependency unverified','Unverified'}
        self.assertEqual(reduced['rows'],[r for r in full['rows'] if r[2] in retained])
        self.assertEqual(reduced['dependencies'],full['dependencies'])
    def test_graph_terminal_path_does_not_hide_direct_missing(self):
        f,p=geom_fixture(); from test_component_audit import comp
        p.findName('Aacute').layers[0].shapes=[comp('Missing')]
        r=component.scan(f,p)
        self.assertIn('Missing component',{x[2] for x in r['rows']})
