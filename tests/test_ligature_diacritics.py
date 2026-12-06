"""Offline recipe/name/class tests; real FontLab build is a runtime check."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as O
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/'modules'
def load(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
E=load(ROOT/'glyph/GlyphEngine.py')
K=load(ROOT/'kerning/NativeCore.py')
F=load(ROOT/'kerning/KernReader.py')
L=E.ligature

def outline(): return O(isComponent=False,isComposite=False)
def comp(name): return O(isComponent=True,isComposite=False,shapeData=O(componentGlyph=name))
def ly(shapes=(), recipe='', width=600, auto=False, master='Regular'):
    return O(name=master,isMasterLayer=True,isService=False,shapes=list(shapes),recipe=recipe,advanceWidth=width,autoLayer=auto,anchors=[])
def glyph(name,*layers): return O(name=name,layers=list(layers),unicodes=[])
class Font(dict):
    @property
    def glyphs(self): return list(self.values())
def package(font): return O(findName=font.get,masters=['Regular'],fgId=7,fileName='Demo.vfc')

class LigatureTests(TestCase):
    def test_exact_positions_and_counts(self):
        for letter,count in zip('AEOUIY',(17,11,17,11,5,5)):
            for vowel in (letter,letter.lower()):
                self.assertEqual(len(L.variants('T_'+vowel+'.ss01',1)),count)
        self.assertEqual(L.positions('A_E_A'),((0,'A'),(1,'E'),(2,'A')))
        self.assertEqual(len(L.families(['A_E','T_H','circumflexcomb_gravecomb','Aacute_N','T_O'])),3)
        self.assertIn(('Aacute_N','A','', 'acute'), L.variants('A_N',0))
        self.assertIn(('N_Agrave.ss01','A','','grave'), L.variants('N_A.ss01',1))
    def test_case_suffix_and_quote(self):
        inv={'acutecomb','acutecomb.case','brevecomb_acutecomb','brevecombacutecomb.case','acutecomb.hoa'}
        self.assertEqual(E.ligature_recipe('n_A','A','','acute',inv,'auto'),"'n_A'+acutecomb.case")
        self.assertEqual(E.ligature_recipe('N_a','a','','acute',inv,'auto'),"'N_a'+acutecomb")
        self.assertEqual(E.ligature_recipe('A_N','A','breve','acute',inv,'auto'),"'A_N'+brevecombacutecomb.case")
        self.assertEqual(E.ligature_recipe('A_N','A','breve','acute',{'brevecomb_acutecomb'},'auto'),"'A_N'+'brevecomb_acutecomb'")
        self.assertEqual(E.ligature_recipe('A_N.ss01','A','','acute',inv,'suffix_all:.hoa'),"'A_N.ss01'+acutecomb.hoa")
    def test_plan_fallback_and_protection(self):
        font=Font((n,glyph(n,ly([outline()]))) for n in ['A_N','acutecomb','Agrave_N'])
        font['acutecomb.case']=glyph('acutecomb.case',ly())
        font['gravecomb']=glyph('gravecomb',ly([outline()]))
        font['tildecomb']=glyph('tildecomb',ly([outline()]))
        font['Atilde_N']=glyph('Atilde_N',ly([comp('A_N'),comp('tildecomb')],"'A_N'+tildecomb",auto=True))
        rows={r['target']:r for r in E._ligature_rows(package(font),set(font),[('A_N','1 · A')],('Regular',),'auto')}
        self.assertEqual(rows['Aacute_N']['proposal'],"'A_N'+acutecomb")
        self.assertEqual(rows['Aacute_N']['status'],'CREATE_TARGET')
        self.assertEqual(rows['Agrave_N']['status'],'REVIEW')
        self.assertEqual(rows['Atilde_N']['status'],'MATCHING')
        self.assertEqual(rows['Abreve_N']['status'],'REVIEW')
        self.assertEqual(rows['Aacute_N']['language_tags'],('VI',))
    def test_width_and_direct_components(self):
        base=ly([outline()]); recipe="'A_N'+'brevecomb_acutecomb'"
        self.assertTrue(E._ligature_verified(ly([comp('A_N'),comp('brevecomb_acutecomb')],recipe,auto=True),base,recipe,'A_N'))
        self.assertFalse(E._ligature_verified(ly([comp('A_N'),comp('brevecomb'),comp('acutecomb')],recipe,auto=True),base,recipe,'A_N'))
        self.assertFalse(E._ligature_verified(ly([comp('A_N'),comp('brevecomb_acutecomb')],recipe,width=700,auto=True),base,recipe,'A_N'))
    def test_apply_only_selected_and_no_unicode(self):
        font=Font((n,glyph(n,ly([outline()]))) for n in ['A_N','acutecomb','gravecomb'])
        pkg=package(font)
        fl=O()
        def create(_,p,n): font[n]=glyph(n,ly())
        def build(doc,n,m,recipe,b): font[n].layers=[ly([comp(t) for t in E.parse_direct(recipe,b)],recipe,auto=True)]
        with patch.object(E,'_font_context',return_value=(fl,font,pkg)),patch.object(E,'_ensure_new_glyph',side_effect=create),patch.object(E,'_build_base_layer',side_effect=build):
            plan=E.gui_preview_ligatures([('A_N','1 · A')])
            result=E.gui_apply(plan,['Aacute_N'])
        self.assertTrue(result['ok'],result)
        self.assertEqual(result['changed'],['Aacute_N'])
        self.assertNotIn('Agrave_N',font)
        self.assertEqual(font['Aacute_N'].unicodes,[])
    def test_horn_tones_use_horned_ligature_in_every_position_and_case(self):
        for base,index,vowel,horn in [('O_N',0,'O','Ohorn_N'), ('T_U.ss01',1,'U','T_Uhorn.ss01'),
                                      ('o_h',0,'o','ohorn_h'), ('n_u',1,'u','n_uhorn'),
                                      ('A_O',1,'O','A_Ohorn')]:
            with self.subTest(base=base):
                font=Font((n,glyph(n,ly([outline()]))) for n in [base,horn,'horncomb','acutecomb','acutecomb.case','gravecomb','tildecomb','hookabovecomb','dotbelowcomb'])
                rows={r['target']:r for r in E._ligature_rows(package(font),set(font),[(base,'%d · %s'%(index+1,vowel))],('Regular',),'auto')}
                self.assertEqual(rows[horn]['source'],base)
                self.assertEqual(rows[horn]['proposal'],E.direct_recipe([base,'horncomb']))
                for tone,mark in [('acute','acutecomb.case' if vowel.isupper() else 'acutecomb'),('grave','gravecomb'),('tilde','tildecomb'),('hoi','hookabovecomb'),('dotbelow','dotbelowcomb')]:
                    tokens,suffix=L.parts(horn); parts=list(tokens);parts[index]+=tone;target='_'.join(parts)+suffix
                    self.assertEqual(rows[target]['source'],horn)
                    self.assertEqual(rows[target]['proposal'],E.direct_recipe([horn,mark]))
                    self.assertEqual(rows[target]['status'],'CREATE_TARGET')

    def test_horn_dependency_requires_artwork_per_master(self):
        font=Font((n,glyph(n,ly([outline()]),ly([outline()],master='Bold'))) for n in ['O_N','horncomb','acutecomb'])
        pkg=package(font)
        def rows(): return {r['target']:r for r in E._ligature_rows(pkg,set(font),[('O_N','1 · O')],('Regular','Bold'),'auto')}
        self.assertEqual(rows()['Ohorn_N']['status'],'CREATE_TARGET')
        self.assertEqual(rows()['Ohornacute_N']['status'],'REVIEW')
        self.assertEqual(rows()['Ohornacute_N']['proposal'],"'Ohorn_N'+acutecomb")
        font['Ohorn_N']=glyph('Ohorn_N',ly([outline()]),ly(master='Bold'))
        self.assertEqual(rows()['Ohornacute_N']['layers']['Regular']['status'],'FILL_BLANK')
        self.assertEqual(rows()['Ohornacute_N']['layers']['Bold']['status'],'REVIEW')
        font['Ohorn_N'].layers[1]=ly([outline()],master='Bold')
        self.assertEqual(rows()['Ohornacute_N']['status'],'CREATE_TARGET')

    def test_horn_tone_apply_uses_horn_width_and_preserves_sources(self):
        font=Font((n,glyph(n,ly([outline()]))) for n in ['O_N','horncomb','acutecomb'])
        font['Ohorn_N']=glyph('Ohorn_N',ly([outline()],width=720))
        pkg=package(font); fl=O(); calls=[]
        def create(_,p,n): font[n]=glyph(n,ly())
        def build(doc,n,m,recipe,b):
            calls.append((n,recipe,b))
            font[n].layers=[ly([comp(t) for t in E.parse_direct(recipe,b)],recipe,width=font[b].layers[0].advanceWidth,auto=True)]
        with patch.object(E,'_font_context',return_value=(fl,font,pkg)),patch.object(E,'_ensure_new_glyph',side_effect=create),patch.object(E,'_build_base_layer',side_effect=build):
            plan=E.gui_preview_ligatures([('O_N','1 · O')])
            self.assertIn('Ohorn_N',plan['protected'])
            result=E.gui_apply(plan,['Ohornacute_N'])
        self.assertTrue(result['ok'],result)
        self.assertEqual(calls,[('Ohornacute_N',"'Ohorn_N'+acutecomb",'Ohorn_N')])
        self.assertEqual(font['Ohornacute_N'].layers[0].advanceWidth,720)
        self.assertEqual(font['Ohorn_N'].layers[0].recipe,'')
        self.assertEqual(font['O_N'].layers[0].advanceWidth,600)
        self.assertEqual(font['Ohornacute_N'].unicodes,[])

    def test_old_horn_recipe_is_not_overwritten(self):
        font=Font((n,glyph(n,ly([outline()]))) for n in ['O_N','Ohorn_N','horncomb','acutecomb'])
        old="'O_N'+horncomb+acutecomb"
        font['Ohornacute_N']=glyph('Ohornacute_N',ly([comp('O_N'),comp('horncomb'),comp('acutecomb')],old,auto=True))
        rows={r['target']:r for r in E._ligature_rows(package(font),set(font),[('O_N','1 · O')],('Regular',),'auto')}
        self.assertEqual(rows['Ohornacute_N']['status'],'REVIEW')
        self.assertEqual(rows['Ohornacute_N']['proposal'],"'Ohorn_N'+acutecomb")
        self.assertEqual(font['Ohornacute_N'].layers[0].recipe,old)

    def test_class_matching_exact_ligature_and_suffix(self):
        names=['A','A_N','Aacute_N','Agrave_N','N_A','N_Aacute','A_N.ss01','Aacute_N.ss01','Aacute_N.ss02','Aacute_T','Aacute_Eacute','A_E','A_Eacute','Aacute_E','circumflexcomb_gravecomb']
        font=Font((n,glyph(n,ly([outline()]))) for n in names)
        font['Agrave_N'].unicodes=[0x1234]
        available,candidates,origin,issues=K.detect_vietnamese(font)
        self.assertFalse(issues)
        self.assertEqual(origin['Aacute_N.ss01'],('A_N.ss01','ligature'))
        self.assertNotIn('Agrave_N',origin)
        groups={'a':(('A',),'KernLeft'),'an':(('A_N',),'KernLeft'),'alt':(('A_N.ss01',),'KernLeft'),'na':(('N_A',),'KernRight'),'ae':(('A_E',),'KernLeft')}
        safe,blocked,issues=K.make_plan(groups,available,candidates)
        self.assertEqual(safe,{'an':['Aacute_N'],'alt':['Aacute_N.ss01'],'na':['N_Aacute'],'ae':['A_Eacute','Aacute_E']})
        self.assertFalse(blocked);self.assertFalse(issues)
        avail,detect,method,issues=F.glyph_candidates(font)
        planned,provenance=F.plan_memberships([(n,m) for n,(m,_) in groups.items()],avail,detect,method)
        self.assertEqual(planned,safe)
        self.assertEqual(provenance['Aacute_N.ss01'],'ligature')
    def test_existing_class_conflict(self):
        groups={'one':(('A_N',),'KernLeft'),'two':(('Aacute_N',),'KernLeft')}
        safe,blocked,issues=K.make_plan(groups,{'A_N','Aacute_N'},{'A_N':{'Aacute_N'}})
        self.assertFalse(safe);self.assertEqual(blocked[0]['glyph'],'Aacute_N')
