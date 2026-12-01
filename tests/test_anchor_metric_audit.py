import unittest, importlib.util
from pathlib import Path
from types import SimpleNamespace as O

def load(n):
    p=Path(__file__).resolve().parents[1]/'modules/variable'/(n+'.py')
    spec=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
anchor=load('AnchorAudit'); metric=load('MetricAudit')

def layer(m, width=500, anchors=(), ink=400):
    return O(name=m,isMasterLayer=True,isService=False,anchors=[O(name=n,point=O(x=x,y=y)) for n,x,y in anchors],advanceWidth=width,inkBox=O(x=50,width=ink,height=700 if ink else 0))

def fixture(entries):
    def forbidden(*args): raise AssertionError('Native interpolation forbidden')
    f={n:O(unicodes=p) for n,(p,t,l) in entries.items()}
    gs={n:O(name=n,tags=t,layers=l,isChanged=False,hasHistoryStates=False,interpolateInstance=forbidden) for n,(p,t,l) in entries.items()}
    return f,O(masters=['Light','Bold'],defaultMaster='Light',findName=gs.get,isChanged=False,hasHistoryStates=False,location=forbidden)

class Audits(unittest.TestCase):
    def test_anchor_parity(self):
        r=anchor.scan(*fixture({'A':([65],[],[layer('Light',anchors=[('top',1,2)]),layer('Bold',anchors=[('bottom',3,4)])])})); self.assertEqual(len(anchor.issues(r)),1); self.assertIn('missing: top; extra: bottom',anchor.issues(r)[0][3])
    def test_anchor_movement_allowed(self):
        r=anchor.scan(*fixture({'A':([65],[],[layer('Light',anchors=[('top',1,2)]),layer('Bold',anchors=[('top',99,200)])])})); self.assertFalse(anchor.issues(r))
    def test_duplicate_and_unnamed(self):
        r=anchor.scan(*fixture({'A':([65],[],[layer('Light',anchors=[('top',1,2),('top',2,3),('',0,0)])])})); self.assertEqual({x[2] for x in anchor.issues(r)},{'Duplicate anchor review','Unnamed anchor review'});self.assertEqual(r['stats']['missing stored layers skipped'],1)
    def test_no_anchors_not_shaping_pass(self):
        r=anchor.scan(*fixture({'A':([65],[],[layer('Light')])})); self.assertEqual(r['rows'][0][2],'No stored anchors')
    def test_combining_only(self):
        r=metric.scan(*fixture({'acutecomb':([0x301],[],[layer('Light',250)]),'acute':([0xb4],[],[layer('Light',250)]),'uni0308':([0x308],[],[layer('Light',0)])})); self.assertEqual([(x[0],x[2]) for x in metric.issues(r)],[('acutecomb','Combining width review')])
    def test_tabular_per_master(self):
        e={d+'.tf':([],[],[layer('Light',500),layer('Bold',600)]) for d in metric.DIGITS}; self.assertFalse(metric.issues(metric.scan(*fixture(e)))); e['one.tf'][2][1].advanceWidth=610; r=metric.scan(*fixture(e)); self.assertEqual([(x[1],x[2]) for x in metric.issues(r)],[('Bold','Tabular width review')])
    def test_incomplete_set(self):
        r=metric.scan(*fixture({'one.tf':([],[],[layer('Light')])}));self.assertFalse(metric.issues(r));self.assertEqual(r['stats']['incomplete tabular sets skipped'],2)
    def test_noexport(self):
        for mod in (anchor,metric):
            r=mod.scan(*fixture({'part':([],['noexport'],[layer('Light',-1)])}));self.assertFalse(r['rows']);self.assertEqual(r['stats']['explicit noexport glyphs skipped'],1)
    def test_unreadable(self):
        l=layer('Light');l.anchors=None;l.advanceWidth=float('nan');f,p=fixture({'A':([65],[],[l])})
        self.assertEqual(anchor.issues(anchor.scan(f,p))[0][2],'Anchor unverified');self.assertEqual(metric.issues(metric.scan(f,p))[0][2],'Metrics unverified')
    def test_blank_no_lsb_inference(self):
        r=metric.scan(*fixture({'space':([32],[],[layer('Light',250,ink=0)])}));self.assertIn('sidebearings not assessed',r['rows'][0][3])
    def test_fallback_reference(self):
        r=anchor.scan(*fixture({'A':([65],[],[layer('Bold')])}));self.assertEqual(r['stats']['fallback reference glyphs'],1);self.assertFalse(anchor.issues(r))
    def test_negative_width(self):
        r=metric.scan(*fixture({'A':([65],[],[layer('Light',-5)])}));self.assertEqual(metric.issues(r)[0][2],'Negative advance review')
