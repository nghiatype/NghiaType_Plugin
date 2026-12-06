"""Offline Feature Desk ligature sync; the native writer still needs host validation."""
import importlib.util
from pathlib import Path
from unittest import TestCase
from types import SimpleNamespace

P = Path(__file__).resolve().parents[1]/'modules/opentype/OpenTypeEngine.py'
spec = importlib.util.spec_from_file_location('ligature_feature_engine', P)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def candidates(data, tag):
    return {(a,b) for a,b,k in data['rules'].get(tag,[]) if k=='Candidate'}


class LigatureFeatureSync(TestCase):
    def test_family_all_12_vowels_and_positions(self):
        for vowel, count in zip('AEOUIYaeouiy', (17,11,17,11,5,5)*2):
            for index in (0,1):
                tokens = [vowel,'N'] if index == 0 else ['N',vowel]
                base = '_'.join(tokens)
                names = {base,*tokens}
                expected = set()
                for target, v, accent, tone in E.ligature.variants(base,index):
                    variant = v+accent+tone
                    names.update((target,variant))
                    src = list(tokens); src[index] = variant
                    expected.add((' '.join(src),target))
                self.assertEqual(len(expected),count)
                for tag in ('liga','dlig'):
                    with self.subTest(vowel=vowel,index=index,tag=tag):
                        d=E.inspect(names,'',{tag:'sub '+' '.join(tokens)+' by '+base+';'})
                        self.assertEqual(candidates(d,tag),expected)
                        self.assertFalse(candidates(d,'liga' if tag=='dlig' else 'dlig'))
    def test_horn_and_custom_suffix(self):
        names={'T','O','T_O.hoa','Ohorn','Ohornacute','T_Ohorn.hoa','T_Ohornacute.hoa'}
        data=E.inspect(names,'',{'dlig':'sub T O by T_O.hoa;'})
        self.assertEqual(candidates(data,'dlig'),{('T Ohorn','T_Ohorn.hoa'),('T Ohornacute','T_Ohornacute.hoa')})
    def test_multi_vowel_one_at_a_time(self):
        names={'A','E','A_E','Aacute','Egrave','Aacute_E','A_Egrave','Aacute_Egrave'}
        d=E.inspect(names,'',{'liga':'sub A E by A_E;'})
        self.assertEqual(candidates(d,'liga'),{('Aacute E','Aacute_E'),('A Egrave','A_Egrave')})
    def test_alternate_input_suffix(self):
        names={'A.ss01','N','A_N.alt','Aacute','Aacute.ss01','Aacute_N.alt'}
        d=E.inspect(names,'',{'dlig':'sub A.ss01 N by A_N.alt;'})
        self.assertEqual(candidates(d,'dlig'),{('Aacute.ss01 N','Aacute_N.alt')})
    def test_missing_glyphs_and_no_base_rule(self):
        names={'A','N','A_N','Agrave_N','Aacute','Aacute_N.alt','Aacute_N'}
        self.assertEqual(candidates(E.inspect(names,'',{'liga':'sub A N by A_N;'}),'liga'),{('Aacute N','Aacute_N')})
        self.assertFalse(candidates(E.inspect(names,'',{'dlig':''}),'dlig'))
        self.assertFalse(candidates(E.inspect(names,'',{'liga':'sub N A by A_N;'}),'liga'))
    def test_duplicates_conflicts_and_whitespace(self):
        names={'A','N','A_N','Aacute','Aacute_N','Agrave','Agrave_N','other'}
        old='sub A N by A_N;\nsub Aacute\t N by Aacute_N;\nsub Agrave  N by other;'
        self.assertFalse(candidates(E.inspect(names,'',{'liga':old}),'liga'))
        old='sub A N by A_N;\nsub A N by A_N;'
        self.assertEqual(candidates(E.inspect(names,'',{'liga':old}),'liga'),{('Aacute N','Aacute_N'),('Agrave N','Agrave_N')})
    def test_competing_proposals(self):
        names={'A','N','A_N.alt','A_N','Aacute','Aacute_N.alt','Aacute_N'}
        old='sub A N by A_N;\nsub A N by A_N.alt;'
        self.assertFalse(candidates(E.inspect(names,'',{'dlig':old}),'dlig'))
    def test_authored_feature_overrides_name_suffix_for_accents(self):
        names={'A','N','A_N.liga','Aacute','Aacute_N.liga'}
        data=E.inspect(names,'',{'dlig':'sub A N by A_N.liga;'})
        self.assertEqual(candidates(data,'dlig'),{('Aacute N','Aacute_N.liga')})
        self.assertNotIn(('Aacute N','Aacute_N.liga'),candidates(data,'liga'))
    def test_existing_suffix_discovery_without_authored_base(self):
        names={'A','N','A_N.dlig','Aacute','Aacute_N.dlig'}
        data=E.inspect(names,'',{})
        self.assertIn(('Aacute N','Aacute_N.dlig'),candidates(data,'dlig'))
    def test_complex_and_auto_features_not_modified(self):
        names={'A','N','A_N','Aacute','Aacute_N'}
        for old in ('lookup L {sub A N by A_N;} L;',
                    'script latn;\nsub A N by A_N;',
                    "sub A' N by A_N;",
                    'sub [A] N by A_N;',
                    '# > auto\nsub A N by A_N;'):
            self.assertFalse(candidates(E.inspect(names,'',{'liga':old}),'liga'),old)
    def test_draft_preserves_old_rule_and_comment_and_selection(self):
        names={'A','N','A_N','Aacute','Aacute_N','Agrave','Agrave_N'}
        old='feature dlig {\n  # custom\n  sub A N by A_N; # source\n} dlig;'
        d=E.inspect(names,'',{'dlig':old})
        chosen={('Aacute N','Aacute_N')}
        new=E.feature_draft(d,'dlig',chosen)
        self.assertEqual(new,old.replace('} dlig;','  sub Aacute N by Aacute_N;\n} dlig;'))
        self.assertEqual(candidates(E.inspect(names,'',{'dlig':new}),'dlig'),{('Agrave N','Agrave_N')})
        with self.assertRaisesRegex(ValueError,'missing'):
            E.feature_draft(dict(d,names=names-{'Aacute_N'}),'dlig',chosen)
    def test_longer_prefix_inserted_before_shorter_rule(self):
        names={'A','N','T','A_N_T','Aacute','Aacute_N','Aacute_N_T'}
        old='sub Aacute N by Aacute_N;\nsub A N T by A_N_T;'
        d=E.inspect(names,'',{'liga':old})
        new=E.feature_draft(d,'liga',{('Aacute N T','Aacute_N_T')})
        self.assertTrue(new.startswith('sub Aacute N T by Aacute_N_T;\n'+old))
    def test_write_readback_with_fake_layout(self):
        class Layout(dict):
            get_feature=dict.__getitem__
            set_feature=dict.__setitem__
        names={'A','N','A_N','Aacute','Aacute_N'}
        old='sub A N by A_N;'
        d=E.inspect(names,'',{'liga':old})
        new=E.feature_draft(d,'liga',candidates(d,'liga'))
        font=SimpleNamespace(features=Layout(liga=old,dlig='untouched'))
        E.write_feature(font,'liga',old,new)
        self.assertEqual(font.features['liga'],new)
        self.assertEqual(font.features['dlig'],'untouched')
        self.assertFalse(candidates(E.inspect(names,'',font.features),'liga'))
        with self.assertRaisesRegex(RuntimeError,'changed'):
            E.write_feature(font,'liga',old,new)
