import unittest, importlib.util
from pathlib import Path
from types import SimpleNamespace as O
spec=importlib.util.spec_from_file_location('component',Path(__file__).resolve().parents[1]/'modules/variable/ComponentAudit.py'); a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def comp(n, target='', values=(1,0,0,1)):
    t=O(**dict(zip(('m11','m12','m21','m22'),values))) if values is not None else None
    return O(isComponent=True,shapeData=O(componentGlyph=n,componentLayer=target),transform=t)
def layer(m,shapes=None,compatible=True):
    return O(name=m,isMasterLayer=True,isService=False,shapes=[O(isComponent=False)] if shapes is None else shapes,isCompatible=lambda other,strong:compatible)
class Audit(unittest.TestCase):
    def scan(self, data):
        gs={n:O(name=n,layers=l,isChanged=False,hasHistoryStates=False) for n,l in data.items()}
        p=O(masters=['Light','Bold'],findName=gs.get,isChanged=False,hasHistoryStates=False)
        return a.scan(data,p)
    def statuses(self,r,n,m='Light'): return {x[2] for x in r['rows'] if x[:2]==(n,m)}
    def test_good(self):
        r=self.scan({'A':[layer('Light'),layer('Bold')],'Aacute':[layer('Light',[comp('A')]),layer('Bold',[comp('A')])]})
        self.assertEqual(self.statuses(r,'Aacute'),{'Component checked'});self.assertFalse(a.issues(r))
    def test_sparse(self):
        r=self.scan({'A':[layer('Light')],'Aacute':[layer('Light',[comp('A')]),layer('Bold',[comp('A')])]})
        self.assertIn('Dependency unverified',self.statuses(r,'Aacute','Bold')); self.assertNotIn('Missing component',self.statuses(r,'Aacute','Bold'))
    def test_sparse_parent(self):
        r=self.scan({'A':[layer('Light')],'Aacute':[layer('Light',[comp('A')])]});self.assertIn('Sparse component review',self.statuses(r,'Aacute','Bold'))
    def test_nested_transform(self):
        r=self.scan({'dot':[layer('Light')],'mark':[layer('Light',[comp('dot'),comp('dot',values=(-1,0,0,-1))])],'Aacute':[layer('Light',[comp('mark')])]})
        self.assertIn('Nested component',self.statuses(r,'Aacute')); self.assertIn('Transformed component',self.statuses(r,'mark'))
        self.assertTrue(any('Aacute -> mark -> dot' in x[3] for x in r['rows']))
    def test_missing(self):
        r=self.scan({'mark':[layer('Light',[comp('absent')])],'Aacute':[layer('Light',[comp('mark')])]})
        self.assertIn('Missing component',self.statuses(r,'mark'));self.assertIn('Dependent missing component',self.statuses(r,'Aacute'))
    def test_cycle(self):
        r=self.scan({'A':[layer('Light',[comp('B')])],'B':[layer('Light',[comp('A')])]}); self.assertIn('Component cycle',self.statuses(r,'A'))
    def test_order(self):
        r=self.scan({'A':[layer('Light'),layer('Bold')],'B':[layer('Light'),layer('Bold')],'C':[layer('Light',[comp('A'),comp('B')],False),layer('Bold',[comp('B'),comp('A')])]})
        self.assertIn('Component structure review',self.statuses(r,'C','Bold'));self.assertNotIn('Native compatibility review',self.statuses(r,'C','Bold'))
    def test_unknown(self):
        r=self.scan({'A':[layer('Light')],'C':[layer('Light',[comp('A',values=None),comp('')])]});self.assertIn('Transform unverified',self.statuses(r,'C'));self.assertIn('Unverified',self.statuses(r,'C'))
    def test_explicit_layer(self):
        r=self.scan({'A':[layer('Bold')],'C':[layer('Light',[comp('A','Bold')])]});self.assertEqual(self.statuses(r,'C'),{'Component checked'})
    def test_default_master(self):
        g=O(name='C',layers=[layer('Light',[]),layer('Bold',[comp('A')])]); base=O(name='A',layers=[layer('Light'),layer('Bold')]); gs={'C':g,'A':base}
        p=O(masters=['Light','Bold'],defaultMaster='Bold',findName=gs.get)
        r=a.scan(gs,p); self.assertEqual(r['references']['C'],'Bold'); self.assertIn('Component structure review',self.statuses(r,'C','Light')); self.assertEqual(r['dependencies']['C'],('A',))
    def test_reference_fallback(self):
        g=O(name='C',layers=[layer('Light',[comp('A')])]); base=O(name='A',layers=[layer('Light')]); gs={'C':g,'A':base}
        p=O(masters=['Light','Bold'],defaultMaster='Bold',findName=gs.get)
        r=a.scan(gs,p); self.assertEqual(r['default_master'],'Bold'); self.assertEqual(r['references']['C'],'Light')
        p.defaultMaster='invalid'; r=a.scan(gs,p); self.assertIsNone(r['default_master'])
    def test_state_change(self):
        g=O(name='A',layers=[layer('Light',[comp('A')]),layer('Bold',[comp('A')])],isChanged=False,hasHistoryStates=False)
        def change(*args): g.isChanged=True;return True
        g.layers[0].isCompatible=change
        p=O(masters=['Light','Bold'],findName=lambda n:g,isChanged=False,hasHistoryStates=False)
        # Component scan must not invoke the native comparator anymore.
        a.scan({'A':None},p); self.assertFalse(g.isChanged)
if __name__=='__main__': unittest.main()
