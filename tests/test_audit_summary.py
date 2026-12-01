import unittest, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('summary',Path(__file__).resolve().parents[1]/'modules/variable/AuditSummary.py'); a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)
class Grouping(unittest.TestCase):
    def setUp(self):
        self.r=dict(rows=[('mark','Light','Component structure review','structure'),('mark','Light','Native compatibility review','native'),('Aacute','Bold','Native compatibility review','native'),('Aacute','Bold','Nested component','Aacute -> middle -> mark'),('B','Light','Nested component','nested'),('C','Light','Component checked','ok'),('Aacute','Light','Sparse component review','sparse')],dependencies={'Aacute':['middle'],'middle':['mark'],'B':['mark'],'mark':['middle']},references={'mark':'Bold'},default_master='Bold')
        self.s=a.summarize(self.r)
    def test_roots(self):
        self.assertEqual(self.s['roots'],{'mark':['Aacute']}); self.assertEqual(self.s['affected'],1); self.assertEqual(self.s['compatibility'],2)
    def test_unique_and_priority(self):
        gs=a.groups(self.r,self.s); self.assertEqual([g['name'] for g in gs],['mark','Aacute','B']); self.assertEqual(gs[1]['masters'],2); self.assertEqual(len(gs[1]['rows']),3)
    def test_filters(self):
        self.assertEqual([g['name'] for g in a.groups(self.r,self.s,master='Bold',category=a.PRIORITY[1])],['Aacute']); self.assertEqual(len(a.groups(self.r,self.s,only=False)),4)
    def test_search(self):
        self.assertEqual([g['name'] for g in a.groups(self.r,self.s,query='mark')],['mark','Aacute'])
    def test_report(self):
        s=a.report(self.r,self.s);self.assertIn('Default master: Bold',s);self.assertIn('reference=Bold',s);self.assertIn('not proven cause',s)
    def test_missing_graph(self):
        self.r.pop('dependencies'); self.assertEqual(a.summarize(self.r)['affected'],0)
