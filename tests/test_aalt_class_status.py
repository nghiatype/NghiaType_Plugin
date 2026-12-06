"""Class status must recognize unique alternate names without weakening writes."""
import importlib.util
from pathlib import Path
from unittest import TestCase

P=Path(__file__).resolve().parents[1]/'modules/opentype/OpenTypeEngine.py'
spec=importlib.util.spec_from_file_location('aalt_status_engine',P)
E=importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
A='Classes panel:aalt'; B='Classes panel:aalt2'

def data(left,right,other=None):
    features={'aalt':'sub @aalt by @aalt2;'}
    features.update(other or {})
    return E.inspect(set(left+right), '', features, {'aalt':left,'aalt2':right})

class AaltStatus(TestCase):
    def check(self,left,right,reverse=False,other=None,display=True):
        d=data(left,right,other)
        return E.mapping_expectations(d,'aalt',A,B,B if reverse else A,right if reverse else left,left if reverse else right,allow_aalt_naming=display)

    def test_waverly_39_pairs_forward_and_reverse(self):
        base='A N V B Y ampersand w v n h m d e c A_V'.split()
        left=base+'Agrave Aacute Atilde Ahoi Adotbelow Acircumflex Acircumflexgrave Acircumflexacute Acircumflextilde Acircumflexhoi Acircumflexdotbelow Abreve Abrevegrave Abreveacute Abrevetilde Abrevehoi Abrevedotbelow Ygrave Yacute Ytilde Yhoi Ydotbelow etilde ehoi'.split()
        right=[g+'.001' for g in left]
        self.assertEqual(len(left),39)
        self.assertEqual(self.check(left,right),right)
        self.assertEqual(self.check(left,right,True),left)

    def test_custom_suffix_and_ligature(self):
        self.assertEqual(self.check(['Aacute_V','Ygrave.alt'],['Aacute_V.hoa','Ygrave.custom']),['Aacute_V.hoa','Ygrave.custom'])

    def test_wrong_order_is_not_learned(self):
        self.assertEqual(self.check(['A','Y'],['Y.001','A.001']),['A.001','Y.001'])
        self.assertEqual(self.check(['A','Y'],['Y.001','A.001'],True),['Y','A'])

    def test_ambiguous_suffixes_remain_unknown(self):
        self.assertEqual(self.check(['A','A.alt'],['A.001','A.002']),[None,None])

    def test_unrelated_names_not_assumed(self):
        self.assertEqual(self.check(['A','B'],['X.001','Y.001']),[None,None])

    def test_independent_evidence_keeps_priority(self):
        self.assertEqual(self.check(['A','B'],['A.001','B.001'],other={'salt':'sub A by B.001;'}),['B.001','B.001'])

    def test_auto_align_policy_unchanged(self):
        self.assertEqual(self.check(['A','Y'],['A.001','Y.001'],display=False),[None,None])

    def test_production_and_friendly_names_both_directions(self):
        left=['uni1EBB','uni1EBD','uni1EBF','uni1EC1','uni1EC3','uni1EC5','uni1EC7','Ygrave','uni1EF4','uni1EF6','uni1EF8','A_V']
        right=['ehoi.001','etilde.001','ecircumflexacute.001','ecircumflexgrave.001','ecircumflexhoi.001','ecircumflextilde.001','ecircumflexdotbelow.001','uni1EF2.001','Ydotbelow.001','Yhoi.001','Ytilde.001','A_V.001']
        self.assertEqual(self.check(left,right),right)
        self.assertEqual(self.check(left,right,True),left)

    def test_production_only_names_and_custom_suffix(self):
        self.assertEqual(self.check(['uni1EBB','uni1EF4','u1EF6'],['uni1EBB.001','uni1EF4.hoa','uni1EF6.custom']),['uni1EBB.001','uni1EF4.hoa','uni1EF6.custom'])

    def test_mixed_ligature_tokens(self):
        self.assertEqual(self.check(['Aacute_V','T_uni1EE8','uni0041'],['uni00C1_V.001','T_Uhornacute.hoa','A.001']),['uni00C1_V.001','T_Uhornacute.hoa','A.001'])

    def test_case_and_tone_are_not_equivalent(self):
        self.assertEqual(self.check(['uni1EBB','uni1EF4','A_V'],['Ehoi.001','Ytilde.001','V_A.001']),[None,None,None])

    def test_aliases_without_distinct_suffix_do_not_imply_alternate(self):
        self.assertEqual(self.check(['ehoi.alt'],['uni1EBB.alt']),[None])
        self.assertEqual(self.check(['ehoi'],['uni1EBB']),[None])

    def test_ambiguous_alias_destinations(self):
        self.assertEqual(self.check(['uni1EBB','A'],['ehoi.001','uni1EBB.002']),[None,None])

    def test_unrecognized_production_names_not_guessed(self):
        self.assertEqual(self.check(['uni1EBB','uni1EF4'],['glyph00321','glyph00322']),[None,None])

    def test_aliases_do_not_enable_auto_align(self):
        self.assertEqual(self.check(['uni1EBB'],['ehoi.001'],display=False),[None])

    def test_display_call_sites_only(self):
        import ast
        tree=ast.parse((P.parent/'OpenTypeUI.py').read_text())
        callers={}
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef):
                # Ignore nested functions when checking other call sites.
                calls=[c for stmt in node.body if not isinstance(stmt,ast.FunctionDef) for c in ast.walk(stmt) if isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute) and c.func.attr=='mapping_expectations']
                if calls: callers[node.name]=calls
        for name in ('expected_for','update_link_note','validation_records','list_items'):
            self.assertTrue(all(any(k.arg=='allow_aalt_naming' and isinstance(k.value,ast.Constant) and k.value.value is True for k in c.keywords) for c in callers[name]))
        self.assertTrue(all(not any(k.arg=='allow_aalt_naming' for k in c.keywords) for c in callers['plan_class_alignment']))
