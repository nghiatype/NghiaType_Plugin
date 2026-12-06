import unittest
import unicodedata as ud
from test_stacked_recipe_quotes import E, N, O, comp, layer, pkg

class DotlessRecipes(unittest.TestCase):
    def test_all_supported_latin_i_j(self):
        above, below = 0, 0
        for cp, (base, marks, name) in E.latin.RECORDS.items():
            if base not in ('i','j') or not marks:
                continue
            inv = {base, 'dotless'+base} | {E.MARKS[m][0] for m in marks}
            recipe = E.make_recipe(base, marks[0], marks[1] if len(marks)>1 else '', inv)
            is_above = bool(set(marks) & E.ABOVE_DOT_MARKS)
            with self.subTest(name=name):
                self.assertEqual(E.recipe_tokens(recipe)[0], 'dotless'+base if is_above else base)
                self.assertEqual(N._dotless_letter_recipe(pkg(inv), cp, 'Regular', E.value, E), recipe if is_above else None)
            above += is_above; below += not is_above
        self.assertEqual((above,below),(14,3))

    def test_aliases_and_suffixes(self):
        for letter, aliases in E.DOTLESS_ALIASES.items():
            for alias in aliases:
                self.assertEqual(E.make_recipe(letter,'','grave',{alias,'gravecomb'}),alias+'+gravecomb')
                self.assertEqual(E.make_recipe(letter+'.hoa','','grave',{alias+'.hoa','gravecomb'}),alias+'.hoa+gravecomb')
        self.assertEqual(E.make_recipe('i.ss01','','grave',{'dotlessi','gravecomb'}),'dotlessi.ss01+gravecomb')
        self.assertEqual(E.make_recipe('I','','grave',{'dotlessi','gravecomb'}),'I+gravecomb')

    def test_base_preview_and_repair(self):
        p = pkg(['i','dotlessi','gravecomb','dotbelowcomb','igrave'])
        old = p.findName('igrave').layers[0]
        old.recipe='i+gravecomb'; old.shapes=[comp('i'),comp('gravecomb')]
        def rows(): return {r['target']:r for r in E._base_planned_rows(p,{'i','dotlessi','gravecomb','dotbelowcomb','igrave'},[('i','Diacritics')],['Regular'])}
        r=rows()['igrave']; self.assertEqual(r['status'],'UPDATE_RECIPE'); self.assertEqual(r['proposal'],'dotlessi+gravecomb')
        self.assertEqual(rows()['idotbelow']['proposal'],'i+dotbelowcomb')
        old.autoLayer=False; self.assertEqual(rows()['igrave']['status'],'REVIEW')
        p.findName('dotlessi').layers[0].shapes=[]; self.assertEqual(rows()['igrave']['status'],'REVIEW')

    def test_alternate_preview(self):
        names={'i','i.ss01','dotlessi','dotlessi.ss01','gravecomb','dotbelowcomb','igrave','igrave.ss01'}
        p=pkg(names); p.findName('igrave').layers[0].recipe='i+gravecomb'
        old=p.findName('igrave.ss01').layers[0]; old.recipe='i.ss01+gravecomb';old.shapes=[comp('i.ss01'),comp('gravecomb')]
        def rows(inv): return {r['target']:r for r in E.plan_family(p,inv,'i','i.ss01',['Regular'])}
        r=rows(names)['igrave.ss01']; self.assertEqual(r['status'],'UPDATE_RECIPE');self.assertEqual(r['recipe_base'],'dotlessi.ss01'); self.assertEqual(r['proposal'],'dotlessi.ss01+gravecomb')
        self.assertEqual(rows(names-{'dotlessi.ss01'})['igrave.ss01']['status'],'REVIEW')
        self.assertEqual(rows(names)['idotbelow.ss01']['proposal'],'i.ss01+dotbelowcomb')

    def test_coverage_missing_dotless_never_builds_dotted(self):
        p=pkg(['i','gravecomb']); ly=layer()
        ly.buildAuto=lambda:self.fail('Must not invoke native fallback')
        self.assertFalse(N._try_build(None,p,'igrave',0xec,'Regular',ly,E.value,E))

    def test_coverage_explicit_recipe_and_readback(self):
        p=pkg(['idotless','gravecomb','i'])
        for wrong in (False,True):
            ly=layer(recipe='i+gravecomb')
            def build():
                ly.shapes=[comp('i' if wrong else 'idotless'),comp('gravecomb')]; return True
            ly.buildAuto=build
            if wrong:
                with self.assertRaisesRegex(RuntimeError,'readback mismatch'): N._try_build(None,p,'igrave',0xec,'Regular',ly,E.value,E)
            else: self.assertTrue(N._try_build(None,p,'igrave',0xec,'Regular',ly,E.value,E))
            self.assertEqual(ly.recipe,'idotless+gravecomb')

    def test_ligature_does_not_replace_designed_base(self):
        self.assertEqual(E.ligature_recipe('f_i','i','','grave',{'gravecomb','dotlessi'},'auto'),"'f_i'+gravecomb")
