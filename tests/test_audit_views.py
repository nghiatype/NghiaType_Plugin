import unittest
import importlib.util
from pathlib import Path

def load(name):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).resolve().parents[1]/'modules'/'variable'/(name+'.py'))
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
v=load('AuditViews'); a=load('AxisAudit')

class Views(unittest.TestCase):
    def test_layer_only(self):
        r={'rows':[('A','Light','Stored shapes present','ink not checked'),('A','Bold','Sparse layer (unchecked)','unchecked'),('A','Light','Duplicate Unicode review','metadata'),('B','Light','Stored empty review','empty')]}
        c=v.matrix_index(r)
        self.assertEqual(c['A']['Light'][0],'Stored shapes present')
        self.assertEqual(v.matrix_names(c,['Light','Bold'],kind=1),['B'])
        self.assertEqual(v.matrix_names(c,['Light','Bold'],kind=2),['A'])
        self.assertEqual(v.matrix_names(c,['Light'],kind=2),[])
        self.assertEqual(v.matrix_names(c,['Light'],query='a'),['A'])
    def test_pages(self):
        masters=list(range(390)); self.assertEqual(v.window(masters,999,6),(384,masters[384:])); self.assertEqual(v.window([],60,6),(0,[]))
        self.assertEqual(v.window(masters,-6,6),(0,masters[:6]))
    def test_large_matrix(self):
        ms=['M%d'%i for i in range(390)]; ns=['g%d'%i for i in range(686)]
        c=v.matrix_index({'rows':[(n,m,'Sparse layer (unchecked)','') for n in ns for m in ms]})
        self.assertEqual(len(c),686); self.assertEqual(len(c['g685']),390)
        self.assertEqual(len(v.matrix_names(c,ms,kind=2)),686)
        self.assertEqual(v.matrix_names(c,ms,kind=1),[])
    def test_axis_slice(self):
        aa=[{'tag':'wght','short':'wt','design':(100,400,900)},{'tag':'wdth','short':'wd','design':(50,100,150)}]
        r={'axes':aa,'masters':['Regular','Bold','Bad'],'raw_locations':{'Regular':'<flLocation wt=400,wd=100>','Bold':'<flLocation wt=900,wd=150>'},'rows':[('Medium','','Instance checked','<flLocation wt=500,wd=100>'),('Broken','','Instance metadata unverified','bad')]}
        entries,u=v.axis_entries(r,a.parse_location)
        self.assertEqual(u,2); self.assertEqual([r[1] for r in v.axis_slice(entries,aa,0,True)],['Regular','Medium'])
        self.assertEqual([r[1] for r in v.axis_slice(entries,aa,0)],['Regular','Medium','Bold'])
        self.assertEqual([r[1] for r in v.axis_slice(entries,aa,0,query='bold')],['Bold'])
    def test_two_axis_slice_no_invented_locations(self):
        aa=[{'design':(0,0,10)},{'design':(100,400,900)},{'design':(0,0,12)}]
        entries=[('Master','A',(0,100,0)),('Master','B',(10,900,12)),('Instance','C',(5,400,0))]
        self.assertEqual(v.map_slice(entries,aa,0,1,{2:0}),[entries[0],entries[2]])
        self.assertEqual(v.map_slice(entries,aa,0,1,{2:6}),[])
        self.assertEqual(v.map_slice(entries,aa,0,0,{2:0}),[])
        self.assertEqual(v.slice_values(entries,aa,2),[0,12])
    def test_projection_and_default_slice_do_not_depend_on_preview(self):
        aa=[{'design':(0,0,10)},{'design':(100,400,900)},{'design':(0,0,12)}]
        rows=[('Master','A',(0,100,0)),('Master','B',(10,900,12)),('Instance','C',(5,400,0))]
        self.assertEqual(v.map_display_entries(rows,aa,0,1),rows)
        self.assertEqual(v.map_display_entries(rows,aa,0,1,True),[rows[0],rows[2]])
        self.assertEqual(v.map_display_entries(rows,aa,2,1),rows)
        self.assertEqual(v.map_display_entries(rows,aa,0,0),[])
    def test_nearest_master_is_a_complete_real_location(self):
        aa=[{'design':(0,0,10)},{'design':(100,400,900)},{'design':(0,0,12)}]
        rows=[('Master','A',(10,100,0)),('Master','B',(10,900,12)),('Instance','C',(10,400,7))]
        self.assertEqual(v.nearest_location(rows,aa,(9,800,11),'Master'),rows[1])
        self.assertEqual(v.nearest_location(rows,aa,(0,100,0),'Instance'),rows[2])
        self.assertIsNone(v.nearest_location([],aa,None))
    def test_map_clusters_preserve_real_points_and_types(self):
        aa=[{'design':(0,0,10)},{'design':(100,400,900)}]
        entries=[('Master','A',(0,100)),('Instance','B',(0,100)),('Master','C',(10,900)),('Master','Out',(11,900))]
        clusters=v.map_clusters(entries,aa,0,1)
        self.assertEqual(len(clusters),2)
        self.assertEqual(set(clusters[0][2]),set(entries[:2]))
        self.assertEqual(clusters[1][:2],[238,0])
        self.assertEqual([e for c in clusters for e in c[2]][-1],entries[2])
    def test_large_map_keeps_all_observed_locations(self):
        aa=[{'design':(0,0,20)},{'design':(0,0,20)}]
        entries=[('Master',str(i),(i%20,i//20)) for i in range(390)]
        self.assertEqual(sum(len(c[2]) for c in v.map_clusters(entries,aa,0,1)),390)


class PreviewSliderTests(unittest.TestCase):
    def test_slider_domain_and_roundtrip(self):
        for axis in ((300,500,900),(-10,0,10),(0,2,10),(0.01,0.1,0.2)):
            self.assertEqual(v.preview_value(axis,0),axis[0])
            self.assertEqual(v.preview_value(axis,v.PREVIEW_STEPS),axis[2])
            for position in (0,1,100,500,999,1000):
                self.assertEqual(v.preview_position(axis,v.preview_value(axis,position)),position)
    def test_preview_positions_clamp_and_invalid_range(self):
        axis=(300,500,900)
        self.assertEqual(v.preview_position(axis,100),0)
        self.assertEqual(v.preview_position(axis,1200),v.PREVIEW_STEPS)
        for pos in (-1,1001):
            with self.assertRaises(ValueError): v.preview_value(axis,pos)
        with self.assertRaises(ValueError): v.preview_value((0,0,0),0)
    def test_slider_does_not_change_discrete_slice(self):
        aa=[{'design':(300,500,900)},{'design':(0,0,10)},{'design':(-10,0,0)}]
        rows=[('Master','A',(300,0,0)),('Master','B',(900,10,-10))]
        fixed={2:0}
        before=v.map_slice(rows,aa,0,1,fixed)
        self.assertEqual(v.preview_value(aa[2]['design'],500),-5)
        self.assertEqual(v.map_slice(rows,aa,0,1,fixed),before)
        self.assertEqual(fixed,{2:0})

class MapPreviewTests(unittest.TestCase):
    def test_map_changes_only_plotted_axes(self):
        aa=[{'design':(0,2,10)},{'design':(300,500,900)},{'design':(-10,0,10)}]
        self.assertEqual(v.map_preview_coordinates(aa,(2,500,-5),0,1,50,25,100,100),(5,750,-5))
        self.assertEqual(v.map_preview_coordinates(aa,(2,500,-5),1,2,100,100,100,100),(2,900,-10))
    def test_map_clamps_and_inverts_y(self):
        aa=[{'design':(0,2,10)},{'design':(300,500,900)}]
        self.assertEqual(v.map_preview_coordinates(aa,(2,500),0,1,-5,120,100,100),(0,300))
        self.assertEqual(v.map_preview_coordinates(aa,(2,500),0,1,105,-5,100,100),(10,900))
        self.assertEqual(v.map_preview_point(aa,(5,750),0,1,100,100),(50,25))
    def test_invalid_map_projection(self):
        aa=[{'design':(0,2,10)},{'design':(300,500,900)}]
        for x,y,w in [(0,0,100),(0,2,100),(0,1,0)]:
            with self.assertRaises(ValueError): v.map_preview_coordinates(aa,(2,500),x,y,0,0,w,100)
