import unittest, importlib.util
from pathlib import Path
from types import SimpleNamespace as O
spec=importlib.util.spec_from_file_location('audit',Path(__file__).resolve().parents[1]/'modules/variable/MasterAudit.py'); a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)
def layer(m,shapes=None,w=40,h=50,adv=600):
    return O(name=m,isMasterLayer=True,isService=False,shapes=[O(isComponent=False)] if shapes is None else shapes,inkBox=O(width=w,height=h),advanceWidth=adv,isNull=False,isValid=True)
def blank(m,adv=0): return layer(m,[],0,0,adv)
def comp(name): return O(isComponent=True,shapeData=O(componentGlyph=name,componentLayer='Bold'))
class Audit(unittest.TestCase):
    def run_scan(self,name='A',points=(65,),stored=None,result=None,mutate=False):
        if stored is None: stored=[layer('Light')]
        g=O(name=name,layers=stored,isChanged=False,hasHistoryStates=False)
        def interp(loc,rounding):
            self.assertIs(rounding,False)
            if mutate: g.isChanged=True
            return result
        g.interpolateInstance=interp
        pkg=O(masters=['Light','Bold'],mastersCount=2,findName=lambda n:g,location=lambda m:m,isChanged=False,hasHistoryStates=True)
        return a.scan({name:O(unicodes=points)},pkg)
    def status(self,*args,**kwargs): return self.run_scan(*args,**kwargs)['rows'][1][2]
    def test_outline(self): self.assertEqual(self.status(stored=[layer('Light'),layer('Bold')]),'Stored artwork')
    def test_interp_empty(self): self.assertEqual(self.status(result=blank('Bold',600)),'Missing / interpolation empty')
    def test_sparse_ink(self): self.assertEqual(self.status(result=layer('Bold')),'Interpolated artwork')
    def test_blank_unicode(self): self.assertEqual(self.status('uni2000',(0x2000,),[blank('Light',250)],blank('Bold',250)),'Interpolated blank')
    def test_friendly_blank(self): self.assertEqual(self.status('enquad',(0x2000,),[blank('Light',250)],blank('Bold',250)),'Interpolated blank')
    def test_bad_blank_width(self): self.assertEqual(self.status('zwj',(0x200d,),[blank('Light')],blank('Bold',250)),'Blank width review')
    def test_visible_space(self): self.assertEqual(self.status('space',(32,),[blank('Light',250)],layer('Bold')),'Blank artwork review')
    def test_mark_not_blank(self): self.assertEqual(self.status('acutecomb',(0x301,),[layer('Light')],blank('Bold')),'Missing / interpolation empty')
    def test_stored_empty(self): self.assertEqual(self.status(stored=[layer('Light'),blank('Bold',600)],result=blank('Bold',600)),'Stored / interpolation empty')
    def test_invalid(self): self.assertEqual(self.status(result=None),'Unverified')
    def test_missing_component(self): self.assertEqual(self.status(result=layer('Bold',[comp('missing')])),'Unverified')
    def test_duplicate(self): self.assertEqual(self.status(stored=[layer('Light'),layer('Bold'),layer('Bold')]),'Unverified')
    def test_state_change(self):
        with self.assertRaises(RuntimeError): self.run_scan(result=layer('Bold'),mutate=True)
if __name__=='__main__': unittest.main()
