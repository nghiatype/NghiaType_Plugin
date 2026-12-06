"""Offline tests for extending both positional native OpenType classes."""
import importlib.util
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
P=Path(__file__).resolve().parents[1]/'modules/opentype/OpenTypeEngine.py'
spec=importlib.util.spec_from_file_location('class_sync_engine',P)
E=importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
A='Classes panel:aalt'; B='Classes panel:aalt2'

def data(left,right,names=(),features=None,prefix=None):
    if features is None: features={'aalt':'sub @aalt by @aalt2;'}
    if prefix is None: prefix='@aalt = [ '+' '.join(left)+' ];\n@aalt2 = [ '+' '.join(right)+' ];'
    return E.inspect(set(left+right)|set(names),prefix,features,{'aalt':left,'aalt2':right})

class ClassSync(TestCase):
    def plan(self,d): return E.class_sync_plan(d,'aalt',A,B)
    def test_y_pair_preserves_original_order(self):
        d=data(['N','Y','V'],['N.001','Y.001','V.001'],['Yacute','Yacute.001','Ygrave','Ygrave.001','Yhoi'])
        p=self.plan(d)
        self.assertEqual(set(p['added']),{('Yacute','Yacute.001'),('Ygrave','Ygrave.001')})
        self.assertEqual(p['after'][0][:3],['N','Y','V']); self.assertEqual(p['after'][1][:3],['N.001','Y.001','V.001'])
        self.assertEqual(list(zip(*p['after']))[3:],p['added'])
        self.assertEqual(d['classes'][A]['members'],['N','Y','V'])
    def test_ligature_positions_and_suffix(self):
        d=data(['A_N','T_O.alt','A_E'],['A_N.hoa','T_O.custom','A_E.001'],['Aacute_N','Aacute_N.hoa','T_Ohornacute.alt','T_Ohornacute.custom','A_Egrave','A_Egrave.001','Aacute_Egrave','Aacute_Egrave.001'])
        self.assertEqual(set(self.plan(d)['added']),{('Aacute_N','Aacute_N.hoa'),('T_Ohornacute.alt','T_Ohornacute.custom'),('A_Egrave','A_Egrave.001')})
    def test_all_vowels_and_case(self):
        for v in 'AEOUIYaeouiy':
            w=v.swapcase()+'.custom'
            variants=list(E._accent_pair_variants(v,w)); d=data([v],[w],{g for p in variants for g in p})
            self.assertEqual(self.plan(d)['added'],variants)
            self.assertEqual(len(variants),{'A':17,'E':11,'O':17,'U':11,'I':5,'Y':5}[v.upper()])
    def test_existing_and_half_present(self):
        d=data(['Y','Yacute','Ygrave'],['Y.001','Yacute.001','N.001'],['Ygrave.001','Ytilde','Ytilde.001'])
        p=self.plan(d); self.assertEqual(p['added'],[('Ytilde','Ytilde.001')]); self.assertEqual(p['skipped'],[('Ygrave','Ygrave.001')])
        after=data(*p['after'],d['names']); self.assertEqual(self.plan(after)['added'],[])
    def test_zero_pairs_explains_missing_sides_and_existing(self):
        d=data(['Y','Yacute'],['Y.001','Yacute.001'],['Ygrave','Yhoi.001'])
        p=self.plan(d)
        self.assertEqual(p['added'],[])
        self.assertEqual(p['families'],[('Y','Y.001')])
        self.assertEqual(p['candidate_count'],5)
        self.assertEqual(p['existing'],[('Yacute','Yacute.001')])
        self.assertIn(('Ygrave','Ygrave.001',True,False),p['missing'])
        self.assertIn(('Yhoi','Yhoi.001',False,True),p['missing'])
        self.assertIn(('Ytilde','Ytilde.001',False,False),p['missing'])
    def test_no_eligible_base_pairs_explained(self):
        p=self.plan(data(['N'],['N.001']))
        self.assertEqual(p['families'],[]); self.assertEqual(p['candidate_count'],0)
    def test_sync_reads_live_inventory_before_planning(self):
        import ast
        tree=ast.parse((P.parent/'OpenTypeUI.py').read_text())
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='sync_class_members')
        code=ast.Module(body=[node],type_ignores=[])
        old=data(['Y'],['Y.001']); fresh=data(['Y'],['Y.001'],['Yacute','Yacute.001'])
        previews=[]
        ns={'state':{'data':old,'class':A},'combo_key':lambda x:x,'pair_select':B,'write_select':'aalt',
            'engine':SimpleNamespace(snapshot=lambda *args:fresh,class_sync_plan=E.class_sync_plan,class_prefix_counts=E.class_prefix_counts),
            'active_font':lambda:object(),'fontlab':None,'resolve_class_link':lambda *args:(A,B,True),
            'show_text':lambda *args: self.fail(str(args)), 'confirm_text':lambda title,text,action:previews.append(text), '_nt_tr':lambda s:s}
        exec(compile(code,'sync_ui_test','exec'),ns); ns['sync_class_members']()
        self.assertIn('1 new pairs',previews[0]); self.assertIn('Yacute  →  Yacute.001',previews[0])
        self.assertIn('Incomplete pairs: 4',previews[0]); self.assertNotIn('Ygrave  →  Ygrave.001 [Missing]',previews[0])
        self.assertIn('Classes opens automatically.',previews[0]); self.assertNotIn('Keep the native FontLab Classes panel open',previews[0])
    def test_conflicting_alternate_mapping(self):
        d=data(['Y'],['Y.001'],['Yacute','Yacute.001','other'],{'aalt':'sub @aalt by @aalt2; sub Yacute by other;'})
        self.assertEqual(self.plan(d)['added'],[]); self.assertEqual(self.plan(d)['skipped'],[('Yacute','Yacute.001')])
    def test_existing_direct_rule_not_duplicated(self):
        d=data(['Y'],['Y.001'],['Yacute','Yacute.001'],{'aalt':'sub @aalt by @aalt2; sub Yacute by Yacute.001;'})
        self.assertEqual(self.plan(d)['added'],[]); self.assertEqual(self.plan(d)['skipped'],[('Yacute','Yacute.001')])
    def test_shared_other_use_rejected(self):
        for feature in ('sub @aalt by N;', 'pos @aalt N 20;', 'sub N from @aalt2;', 'sub @aalt2 by @aalt;'):
            d=data(['Y'],['Y.001'],['N'],{'aalt':'sub @aalt by @aalt2;','other':feature})
            with self.assertRaisesRegex(ValueError,'other references'): self.plan(d)
    def test_same_mapping_shared_allowed(self):
        d=data(['Y'],['Y.001'],['Yacute','Yacute.001'],{'aalt':'sub @aalt by @aalt2;','ss01':'sub @aalt by @aalt2;'})
        self.assertEqual(self.plan(d)['added'],[('Yacute','Yacute.001')])
    def test_mismatched_or_unlinked_no_write(self):
        for d in (data(['Y','N'],['Y.001']), data(['Y'],['Y.001'],features={'aalt':'sub Y by Y.001;'}),data(['Y','Y'],['Y.001','N.001'])):
            with self.assertRaises(ValueError): self.plan(d)
    def test_no_inference_for_different_stems(self):
        d=data(['A','N_A'],['E.001','A_N.001'],['Aacute','Eacute.001','N_Aacute','Aacute_N.001'])
        self.assertFalse(self.plan(d)['added'])
    def test_write_stale_preflight(self):
        d=data(['Y'],['Y.001'],['Yacute','Yacute.001']); p=self.plan(d)
        fresh=data(['Y'],['Y.001'])
        with patch.object(E,'snapshot',return_value=fresh), patch.object(E,'write_native_membership') as write:
            with self.assertRaisesRegex(RuntimeError,'changed since Scan'): E.write_class_sync(None,d,'aalt',A,B,p,None,object())
            write.assert_not_called()
    def test_write_delegates_both_classes_to_one_transaction(self):
        d=data(['Y'],['Y.001'],['Yacute','Yacute.001']); p=self.plan(d)
        font=object(); fl=object(); qt=object()
        with patch.object(E,'snapshot',return_value=d),patch.object(E,'_write_native_memberships') as write:
            E.write_class_sync(font,d,'aalt',A,B,p,fl,qt)
            write.assert_called_once_with(font,list(zip(('aalt','aalt2'),p['before'],p['after'])),fl,qt)
