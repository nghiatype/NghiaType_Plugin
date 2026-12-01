import unittest, importlib.util
from pathlib import Path
from types import SimpleNamespace as O
p=Path(__file__).resolve().parents[1]/'modules/variable/AxisAudit.py'
spec=importlib.util.spec_from_file_location('qa_axis',p); a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)
class Location:
    def __init__(self,s): self.s=s
    def __str__(self): return self.s
    def __getitem__(self,k): raise AssertionError('Native indexing forbidden')
    def __iter__(self): raise AssertionError('Native iteration forbidden')
    def __setitem__(self,k,v): raise AssertionError('Native mutation forbidden')
    def __delitem__(self,k): raise AssertionError('Native mutation forbidden')

def fixture():
    axis=O(tag='wght',shortName='Wt',name='Weight',minimal=300,default=300,maximum=900,designMin=0,designDef=0,designMax=100)
    pkg=O(masters=['Light','Bold'],defaultMaster='Light',axes=[axis],instances=[O(name='Light',location=Location('Wt=0')),O(name='Bold',location=Location('Wt=100'))],location=lambda m:Location('Wt=0' if m=='Light' else 'Wt=100'),isChanged=False,hasHistoryStates=False)
    return {'A':None},pkg
class Audit(unittest.TestCase):
    def test_complete(self):
        r=a.scan(*fixture()); self.assertFalse(a.issues(r)); self.assertEqual(r['stats']['instance locations parsed'],2)
    def test_default_uses_design_not_user(self):
        f,p=fixture(); p.axes[0].designDef=20; self.assertIn('Default location review',[x[2] for x in a.issues(a.scan(f,p))])
    def test_outside(self):
        f,p=fixture(); p.instances[0].location=Location('Wt=101'); self.assertIn('Instance range review',[x[2] for x in a.issues(a.scan(f,p))])
    def test_no_native_key_fallback(self):
        f,p=fixture(); p.location=lambda m:Location('unknown representation'); r=a.scan(f,p); self.assertEqual(r['stats']['master locations parsed'],0); self.assertEqual(sum(x[2]=='Master location unverified' for x in a.issues(r)),2)
    def test_duplicates(self):
        f,p=fixture(); p.location=lambda m:Location('Wt=0'); p.instances[1].name='Light'; p.instances[1].location=Location('Wt=0'); kinds={x[2] for x in a.issues(a.scan(f,p))}; self.assertTrue({'Duplicate master location review','Duplicate instance location review','Instance name review','Designspace coverage review'}<=kinds)
    def test_bad_axis(self):
        f,p=fixture(); p.axes[0].maximum=200; p.axes[0].tag='bad'; kinds={x[2] for x in a.issues(a.scan(f,p))}; self.assertTrue({'Axis tag review','Axis range review'}<=kinds)
    def test_missing_coordinate(self):
        with self.assertRaises(ValueError): a.parse_location('Wt=10',[{'tag':'wght','short':'Wt'},{'tag':'wdth','short':'Wd'}])
    def test_dict_and_duplicate_keys(self):
        axes=[{'tag':'wght','short':'Wt'}]; self.assertEqual(a.parse_location("{'wght': 300}",axes),(300,))
        with self.assertRaises(ValueError): a.parse_location("{'wght':300,'wght':500}",axes)
    def test_static(self):
        f,p=fixture(); p.masters=['Light']; p.axes=[]; p.instances=[]; self.assertFalse(a.issues(a.scan(f,p)))
    def test_unreadable_instances(self):
        f,p=fixture(); del p.instances; self.assertIn('Instance metadata unverified',[x[2] for x in a.issues(a.scan(f,p))])
    def test_state_change(self):
        f,p=fixture()
        def loc(m): p.isChanged=True; return Location('Wt=0')
        p.location=loc
        with self.assertRaises(RuntimeError): a.scan(f,p)

    def test_fl8_display(self):
        axes=[{'tag':'SRFF','short':'sr'},{'tag':'wght','short':'wt'},{'tag':'slnt','short':'sl'}]
        self.assertEqual(a.parse_location('<flLocation sl=0,sr=10,wt=499.99>',axes),(10.,499.99,0.))
        self.assertEqual(a.parse_location('<flLocation sl=-12, sr=2, wt=3e2>',axes),(2.,300.,-12.))
    def test_fl8_invalid_display(self):
        axes=[{'tag':'wght','short':'wt'}]
        for raw in ('<flLocation wt=300, wght=400>','<flLocation wt=nan>','<flLocation other=300>','<flLocation wt=300> trailing','<Other wt=300>','<flLocation wt=300','<flLocation >'):
            with self.subTest(raw=raw),self.assertRaises(ValueError): a.parse_location(raw,axes)
    def test_cda_report_replay(self):
        # Reconstruct the displayed scalar locations in the user-provided FL8 report.
        axes=[O(tag=t,shortName=k,name=n,minimal=r[0],default=r[1],maximum=r[2],designMin=r[0],designDef=r[1],designMax=r[2]) for t,k,n,r in [('SRFF','sr','serif',(2,10,10)),('wght','wt','weight',(300,300,900)),('slnt','sl','slant',(0,0,12))]]
        raw={}; instances=[]
        for name,sr in [('Text',2),('Deck',5),('Display',10)]:
            for sl,italic in [(0,''),(12,'Italic')]:
                for style,wt in [('Light',300),('Regular',420),('Medium',500),('SemiBold',600),('Bold',700),('ExtraBold',800),('Black',900)]:
                    n=name+(style if not (style=='Regular' and italic) else '')+italic
                    instances.append(O(name=n,location=Location('<flLocation sl=%s,sr=%s,wt=%s>'%(sl,sr,wt))))
                    if sr!=5 and wt in (300,500,900): raw[n]='<flLocation sl=%s,sr=%s,wt=%s>'%(sl,sr,499.99 if wt==500 else wt)
        p=O(masters=list(raw),defaultMaster='DisplayLight',axes=axes,instances=instances,location=lambda m:Location(raw[m]),isChanged=False,hasHistoryStates=False)
        r=a.scan(dict.fromkeys(range(614)),p)
        self.assertEqual(r['stats']['master locations parsed'],12)
        self.assertEqual(r['stats']['instance locations parsed'],42)
        self.assertEqual(r['stats']['design range corners'],8)
        self.assertEqual(r['stats']['unrepresented corners'],0)
        self.assertFalse(a.issues(r))
