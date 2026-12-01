import importlib.util, unittest
from pathlib import Path
from types import SimpleNamespace as O
from test_component_audit import comp, layer
spec=importlib.util.spec_from_file_location('interp',Path(__file__).resolve().parents[1]/'modules/variable/InterpolationAudit.py'); a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class Interpolation(unittest.TestCase):
    def scan(self,data,default='Light'):
        gs={n:O(name=n,layers=l,isChanged=False,hasHistoryStates=False) for n,l in data.items()}
        p=O(masters=['Light','Bold'],defaultMaster=default,findName=gs.get,isChanged=False,hasHistoryStates=False)
        return a.scan(data,p)
    def statuses(self,r,n,m='Bold'): return {x[2] for x in r['rows'] if x[:2]==(n,m)}
    def test_outline(self):
        r=self.scan({'A':[layer('Light',compatible=False),layer('Bold')]});self.assertIn('Native compatibility review',self.statuses(r,'A'));self.assertEqual(r['tested_pairs'],1)
    def test_default_and_linked_structure(self):
        r=self.scan({'dot':[layer('Light'),layer('Bold')],'mark':[layer('Light',[]),layer('Bold',[comp('dot')],False)],'A':[layer('Light',[comp('mark')]),layer('Bold',[comp('mark')],False)]},'Bold')
        self.assertEqual(r['references']['mark'],'Bold');self.assertIn('Component structure review',self.statuses(r,'mark','Light'));self.assertIn('Native compatibility review',self.statuses(r,'mark','Light'));self.assertIn('Native compatibility review',self.statuses(r,'A','Light'))
    def test_sparse(self):
        r=self.scan({'A':[layer('Light')]});self.assertEqual(self.statuses(r,'A'),{'Sparse interpolation review'});self.assertEqual(r['tested_pairs'],0)
    def test_blank(self):
        r=self.scan({'space':[layer('Light',[]),layer('Bold',[])]});self.assertFalse(a.issues(r));self.assertEqual(r['tested_pairs'],0)
    def test_pass(self):
        r=self.scan({'A':[layer('Light'),layer('Bold')]});self.assertFalse(a.issues(r));self.assertEqual(self.statuses(r,'A'),{'Compatibility checked'})
    def test_unavailable(self):
        r=self.scan({'A':[layer('Light',compatible=None),layer('Bold')]});self.assertIn('Compatibility unverified',self.statuses(r,'A'))
    def test_state_change(self):
        g=O(name='A',layers=[layer('Light'),layer('Bold')],isChanged=False,hasHistoryStates=False)
        def change(*args): g.isChanged=True; return True
        g.layers[0].isCompatible=change
        p=O(masters=['Light','Bold'],findName=lambda n:g,isChanged=False,hasHistoryStates=False)
        with self.assertRaises(RuntimeError): a.scan({'A':None},p)
    def test_mixed_and_transform(self):
        r=self.scan({'A':[layer('Light'),layer('Bold')],'B':[layer('Light',[comp('A'),O(isComponent=False)]),layer('Bold',[comp('A',values=(-1,0,0,-1)),O(isComponent=False)])]})
        self.assertIn('Mixed layer review',self.statuses(r,'B'));self.assertIn('Transform parity review',self.statuses(r,'B'))
    def test_missing_skips_native(self):
        r=self.scan({'A':[layer('Light',[comp('missing')],False),layer('Bold',[comp('missing')])]});self.assertIn('Compatibility unverified',self.statuses(r,'A'));self.assertNotIn('Native compatibility review',self.statuses(r,'A'));self.assertEqual(r['tested_pairs'],0)
