import unittest
from pathlib import Path
import importlib.util
from types import SimpleNamespace
spec=importlib.util.spec_from_file_location('model',Path(__file__).resolve().parents[1]/'modules'/'variable'/'WorkspaceModel.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class Workspace(unittest.TestCase):
    def test_sparse_not_pass_or_review(self):
        self.assertEqual(m.severity('Sparse layer (unchecked)',{'Sparse layer (unchecked)'}),'Info')
        self.assertEqual(m.severity('Explicit pair coverage review',set()),'Info')
        self.assertEqual(m.severity('Native compatibility review',set()),'Review')
        self.assertIsNone(m.severity('Stored shapes present',{'Stored shapes present'}))
    def test_group_filter(self):
        results={0:{'rows':[('A','Light','Sparse layer (unchecked)','unchecked'),('B','Bold','Stored empty review','empty')]},1:{'rows':[('A','Bold','Missing component','Aacute')]}}
        idx=m.index_results(results,[SimpleNamespace(OK=set()),SimpleNamespace(OK=set())]); self.assertEqual(len(idx),2)
        self.assertEqual([n for n,r in m.matching(idx,[0,1],'Review')],['A','B']); self.assertEqual([n for n,r in m.matching(idx,[0],'Info')],['A']); self.assertEqual([n for n,r in m.matching(idx,[1],'All','Aacute','Bold')],['A'])
    def test_cluster_preserves_coordinates(self):
        entries=[('Master','a',(0,)),('Master','b',(0,)),('Master','c',(0.1,)),('Master','d',(100,)),('Instance','e',(0,))]
        self.assertEqual(m.marker_clusters(entries,0,(0,0,100),'Master'),[[0,[0,0.1],3],[244,[100],1]])
        self.assertEqual(m.marker_clusters(entries,0,(0,0,100),'Instance'),[[0,[0],1]])
        self.assertEqual(m.marker_clusters(entries,0,(0,0,0),'Instance'),[])
    def test_invalid_range(self):
        self.assertEqual(m.marker_clusters([('Master','a',(101,))],0,(0,0,100),'Master'),[])
    def test_four_selectors_expand_to_original_engines(self):
        self.assertEqual(m.selected_engines(0,{0,3}),[0,1,2,3])
        self.assertEqual(m.selected_engines(0,{0}),[0,1,2])
        self.assertEqual(m.selected_engines(0,{3}),[3])
        self.assertEqual(m.selected_engines(1,{4,6}),[4,5,6])
        self.assertEqual(m.selected_engines(1,{4}),[4,5])
        self.assertEqual(m.selected_engines(2,set()),[7])
        self.assertEqual(m.selected_engines(0,set()),[])
    def test_duplicate_evidence_and_sparse_slots(self):
        duplicate=('A','Bold','Component structure review','same evidence')
        results={0:{'rows':[('A','Bold','Sparse layer (unchecked)','unchecked'),('A','Bold','Duplicate Unicode review','U+0041')]},1:{'rows':[duplicate,('A','Bold','Sparse component review','unchecked')]},2:{'rows':[duplicate,('A','Bold','Sparse interpolation review','unchecked'),('A','Bold','Native compatibility review','different evidence')]}}
        idx=m.index_results(results,[SimpleNamespace(OK=set()) for _ in range(3)])
        self.assertEqual(len(idx['A']),3)
        self.assertEqual(m.review_count(idx,0),1)
        self.assertEqual(len(results[0]['rows']),2)
    def test_transform_difference_info(self):
        self.assertEqual(m.severity('Transform parity review',set()),'Info')
    def test_detail_groups_merge_only_identical_evidence(self):
        rows=[(2,'TextLight','Native compatibility review','vs DisplayLight','Review'),(2,'TextMedium','Native compatibility review','vs DisplayLight','Review'),(2,'TextBlack','Native compatibility review','vs DisplayBlack','Review'),(1,'TextLight','Component structure review','different','Review')]
        self.assertEqual(m.detail_groups(rows),[(2,'Native compatibility review','vs DisplayLight','Review',('TextLight','TextMedium')),(2,'Native compatibility review','vs DisplayBlack','Review',('TextBlack',)),(1,'Component structure review','different','Review',('TextLight',))])
        self.assertEqual(len(rows),4)
    def test_native_detail_does_not_invent_cause(self):
        key,args=m.detail_message('Native compatibility review','isCompatible(strong=True) returned False vs DisplayLight')
        self.assertEqual(args,('DisplayLight',)); self.assertIn('exact cause is not yet known',key)
    def test_anchor_and_width_details_preserve_data(self):
        self.assertEqual(m.detail_message('Anchor parity review','Reference Regular; missing: top; extra: -')[1],('Regular','top','-'))
        self.assertEqual(m.detail_message('Combining width review','Advance=12; sidebearing bounds not checked')[1],('12',))
    def test_curve_detail_samples(self):
        self.assertEqual(m.detail_message('Midpoint kink review','t=0.25: Contour 1, node 16: 1°; t=0.5: Contour 1, node 16: 7°')[1],('1','16','25%, 50%'))
    def test_sparse_detail_no_fallback_claim(self):
        self.assertIn('has not been checked',m.detail_message('Sparse layer (unchecked)','missing')[0])

    def test_clean_scan_requires_completed_selected_engines(self):
        self.assertEqual(m.scan_status({},[4,5,6],{4:{},5:{}}),(False,0,0))
        self.assertEqual(m.scan_status({},[],{}),(False,0,0))
        self.assertEqual(m.scan_status({},[4,5,6],{4:{},5:{},6:{}}),(True,0,0))
    def test_scan_status_ignores_filters_and_counts_info_separately(self):
        idx={'A':[(4,'Light','Anchor parity review','e','Review'),(4,'Black','Anchor parity review','e','Review')], '@A':[(6,'Light','Explicit pair coverage review','e','Info')]}
        self.assertEqual(m.scan_status(idx,[4,5,6],{4:{},5:{},6:{}}),(True,1,1))
        self.assertEqual(m.scan_status(idx,[6],{6:{}}),(True,0,1))
