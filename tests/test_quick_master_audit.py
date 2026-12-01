import unittest
from types import SimpleNamespace as O
from test_master_audit import a

class FastLayer:
    isMasterLayer=True
    isService=False
    isValid=True
    isNull=False
    def __init__(self,name,shapes=1,components=0,width=500):
        self.name=name; self.shapesCount=shapes; self.componentsCount=components; self.advanceWidth=width
    @property
    def inkBox(self): raise AssertionError('Quick must not access inkBox')
    @property
    def shapes(self): raise AssertionError('Quick must use available counts')

class Quick(unittest.TestCase):
    def fixture(self,entries,masters=('Light','Bold')):
        def forbidden(*args): raise AssertionError('Quick must not interpolate')
        font={n:O(unicodes=points) for n,(points,ls) in entries.items()}
        gs={n:O(name=n,tags=[],layers=ls,interpolateInstance=forbidden,isChanged=False) for n,(points,ls) in entries.items()}
        pkg=O(masters=masters,mastersCount=len(masters),defaultMaster=masters[0],findName=gs.get,location=forbidden,isChanged=False)
        return font,pkg
    def test_sparse_not_error(self):
        r=a.quick_scan(*self.fixture({'A':([65],[FastLayer('Light')]),'.notdef':([],[FastLayer('Light'),FastLayer('Bold')])}))
        self.assertEqual(r['sparse_unchecked'],1); self.assertFalse(a.issues(r)); self.assertTrue(r['quick'])
        self.assertIn(('A','Bold','Sparse layer (unchecked)','No stored layer; interpolation not checked'),r['rows'])
    def test_empty_and_default(self):
        r=a.quick_scan(*self.fixture({'A':([65],[FastLayer('Bold',0)]),'.notdef':([],[FastLayer('Light')])}))
        self.assertEqual({x[2] for x in a.issues(r)},{'Default layer review','Stored empty review'})
    def test_blank_and_component(self):
        r=a.quick_scan(*self.fixture({'space':([32],[FastLayer('Light',0,0,250),FastLayer('Bold',0,0,0)]),'A':([65],[FastLayer('Light',0,1)]),'.notdef':([],[FastLayer('Light')])}))
        self.assertIn('Blank width review',{x[2] for x in a.issues(r)})
        self.assertIn('Stored shapes present',{x[2] for x in r['rows'] if x[:2]==('A','Light')})
    def test_yield_and_cancel(self):
        f,p=self.fixture({'A':([65],[FastLayer('Light')]),'B':([66],[FastLayer('Light')])})
        g=a.quick_steps(f,p);self.assertEqual(next(g),(1,2));g.close()
        with self.assertRaises(StopIteration): next(g)
    def test_state_change_between_yields(self):
        f,p=self.fixture({'A':([65],[FastLayer('Light')]),'B':([66],[FastLayer('Light')])})
        g=a.quick_steps(f,p);next(g);p.isChanged=True
        with self.assertRaises(RuntimeError): next(g)
    def test_390_master_stress(self):
        masters=tuple('M%d'%i for i in range(390)); ls=[FastLayer(m) for m in masters[:10]]
        entries={('g%d'%i):([],ls) for i in range(685)};entries['.notdef']=([],ls)
        r=a.quick_scan(*self.fixture(entries,masters))
        self.assertEqual(len(r['rows']),686*390);self.assertEqual(r['sparse_unchecked'],686*380);self.assertFalse(a.issues(r))
    def test_fallback_counts(self):
        self.assertTrue(a.quick_shape_presence(O(shapes=[1])))
        self.assertFalse(a.quick_shape_presence(O(shapes=[])))
    def test_invalid_count_no_fallback(self):
        with self.assertRaises(AttributeError): a.quick_shape_presence(O(shapesCount=-1,componentsCount=0))
