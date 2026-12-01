"""Offline checks for staged scans; no Qt or FontLab runtime simulated."""
import unittest
from types import SimpleNamespace as O
from test_anchor_metric_audit import anchor, metric, fixture, layer
from test_component_audit import a as component, layer as shape_layer, comp
from test_interpolation_audit import a as interpolation
from test_kerning_audit import k as kern, ker, fixture as kern_fixture
from test_axis_audit import a as axis, fixture as axis_fixture
from test_midpoint_audit import a as curve, native, P, Q
from test_master_audit import a as master


def geom_fixture():
    gs={n:O(name=n,layers=ls,tags=[],isChanged=False,hasHistoryStates=False) for n,ls in {
        'A':[shape_layer('Light'),shape_layer('Bold')],
        'Aacute':[shape_layer('Light',[comp('A')]),shape_layer('Bold',[comp('A')],False)],
    }.items()}
    return {n:O(unicodes=[]) for n in gs},O(masters=['Light','Bold'],defaultMaster='Light',findName=gs.get,isChanged=False,hasHistoryStates=False)


def curve_fixture():
    la,lb=native(P),native(Q); la.name='Light'; lb.name='Bold'
    g=O(name='x',layers=[la,lb],tags=[],isChanged=False,hasHistoryStates=False)
    return {'x':O(unicodes=[120])},O(masters=['Light','Bold'],findName=lambda n:g,defaultMaster='Light',isChanged=False,hasHistoryStates=False),None,'Light','Bold'


class Cooperative(unittest.TestCase):
    def configs(self):
        return [(component,geom_fixture()),(interpolation,geom_fixture()),
            (anchor,fixture({'A':([65],[],[layer('Light',anchors=[('top',1,2)]),layer('Bold')])})),
            (metric,fixture({'acutecomb':([0x301],[],[layer('Light',250)])})),
            (kern,kern_fixture(ker(),ker())),(axis,axis_fixture()),(curve,curve_fixture())]
    def test_steps_return_full_result(self):
        for mod,args in self.configs():
            with self.subTest(engine=mod.__name__):
                steps=mod.scan_steps(*args); progress=[]
                while True:
                    try: progress.append(next(steps))
                    except StopIteration as done: result=done.value; break
                self.assertTrue(progress)
                self.assertTrue(all(len(x)==3 and 0<=x[1]<=x[2] for x in progress))
                self.assertEqual(result,mod.scan(*args))
    def test_cancel(self):
        for mod,args in self.configs():
            with self.subTest(engine=mod.__name__):
                steps=mod.scan_steps(*args); next(steps); steps.close()
                with self.assertRaises(StopIteration): next(steps)
    def test_source_state_change(self):
        for mod,args in self.configs():
            with self.subTest(engine=mod.__name__):
                steps=mod.scan_steps(*args); next(steps); args[1].isChanged=True
                with self.assertRaises(RuntimeError): master.drain(steps)
    def test_no_layer_handles_in_snapshot_records(self):
        snap=component.shared.capture(*geom_fixture())
        self.assertTrue(snap['records'])
        self.assertTrue(all('layer' not in r for r in snap['records'].values()))
        self.assertTrue(all(type(r) is tuple for r in snap['snapshots'].values()))
    def test_sparse_stored_inventory_390(self):
        f,p=fixture({'A':([65],[],[layer('M0'),layer('M389')])})
        p.masters=['M%d'%i for i in range(390)];p.defaultMaster='M0'
        for mod in (anchor,metric):
            r=mod.scan(f,p)
            self.assertEqual(r['stats']['stored layers read'],2)
            self.assertEqual(r['stats']['missing stored layers skipped'],388)
    def test_component_graph_keeps_findings(self):
        r=interpolation.scan(*geom_fixture())
        self.assertEqual(r['tested_pairs'],2)
        # The mock comparator uses the reference layer; change that endpoint for a positive test.
        f,p=geom_fixture();p.findName('Aacute').layers[0].isCompatible=lambda *_:False
        r=interpolation.scan(f,p)
        self.assertIn(('Aacute','Bold','Native compatibility review','isCompatible(strong=True) returned False vs Light'),r['rows'])
