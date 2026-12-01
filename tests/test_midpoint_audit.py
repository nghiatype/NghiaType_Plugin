import importlib.util, unittest
from pathlib import Path
from types import SimpleNamespace as O
spec=importlib.util.spec_from_file_location('mid',Path(__file__).resolve().parents[1]/'modules/variable/MidpointAudit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

def path(points,smooth=True):
    return ((False,tuple((x,y,on,smooth if on else False,'on' if on else 'off') for x,y,on in points)),)
def native(points):
    nodes=[O(x=x,y=y,isOn=on,isOff=not on,smooth=on,type='on' if on else 'off') for x,y,on in points]
    return O(name='',shapes=[O(isComponent=False)],getContours=lambda:[O(closed=False,nodes=nodes,nodesCount=len(nodes))],isMasterLayer=True,isService=False,isCompatible=lambda *args:True)
P=[(-20,0,False),(0,0,True),(10,0,False)]
Q=[(0,-10,False),(0,0,True),(0,20,False)]
M=[(-10,-5,False),(0,0,True),(5,10,False)]
class Midpoint(unittest.TestCase):
    def test_kink(self):
        rows,n=a.inspect(path(P),path(Q),path(M)); self.assertEqual(n,1); self.assertEqual(rows[0][0],'Midpoint kink review')
    def test_smooth(self):
        rows,n=a.inspect(path(P),path(P),path(P)); self.assertFalse(rows);self.assertEqual(n,1)
    def test_corner_skipped(self):
        rows,n=a.inspect(path(M),path(P),path(M));self.assertFalse(rows);self.assertEqual(n,0)
    def test_topology(self):
        rows,n=a.inspect(path(P),path(P),path(M[:-1]));self.assertEqual(rows[0][0],'Midpoint topology review')
    def test_collapse(self):
        rows,n=a.inspect(path(P),path(P),path([(0,0,False),(0,0,True),(10,0,False)]));self.assertEqual(rows[0][0],'Midpoint tangent review')
    def test_scan(self):
        def forbidden(*args): raise AssertionError('Native location/interpolation forbidden')
        la,lb=native(P),native(Q);la.name='A';lb.name='B';g=O(name='x',layers=[la,lb],tags=[],isChanged=False,hasHistoryStates=False,interpolateInstance=forbidden)
        pkg=O(masters=['A','B'],defaultMaster='A',findName=lambda n:g,isChanged=False,hasHistoryStates=False,location=forbidden)
        result=a.scan({'x':O(unicodes=[120])},pkg,O(flLocation=forbidden),'A','B');self.assertEqual(result['stats']['sampled glyphs'],1);self.assertEqual(a.issues(result)[0][2],'Midpoint kink review')
        with self.assertRaises(ValueError): a.scan({'x':O()},pkg,None,'A','A')
    def test_linear(self):
        self.assertEqual(a.linear_midpoint(path(P),path(Q)),path(M))
    def test_linear_mismatch(self):
        with self.assertRaises(ValueError): a.linear_midpoint(path(P),path(Q[:-1]))
    def test_fl8_method_nodes(self):
        l=native(P); c=l.getContours()[0]; ns=c.nodes; c.nodes=lambda:ns
        for n in ns:
            on=n.isOn; n.isOn=lambda on=on:on; n.isOff=lambda on=on:not on
        l.getContours=lambda:[c]
        self.assertEqual(a.outline(l),path(P))
    def test_three_samples_grouped(self):
        rows,n=a.inspect_samples(path(P),path(Q)); self.assertEqual(n,3); self.assertEqual(len(rows),1)
        for t in ('0.25','0.5','0.75'): self.assertIn('t='+t,rows[0][1])
    def test_linear_quarter(self):
        self.assertEqual(a.linear_sample(path(P),path(Q),.25)[0][1][0][:2],(-15,-2.5))
    def test_smooth_three_samples(self):
        self.assertEqual(a.inspect_samples(path(P),path(P)),([],3))
if __name__=='__main__':unittest.main()
