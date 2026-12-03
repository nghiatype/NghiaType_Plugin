import importlib.util
from pathlib import Path
from types import SimpleNamespace as O
from unittest import TestCase
import unicodedata as ud

ROOT = Path(__file__).resolve().parents[1] / 'modules'
def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
E = load(ROOT/'glyph/GlyphEngine.py')
N = load(ROOT/'repertoire/NativeBuild.py')
R = load(ROOT/'repertoire/Repertoire.py')

def comp(name, children=()):
    return O(isComponent=True, shapeData=O(componentGlyph=name), isComposite=bool(children), includesList=children)
def layer(shapes=(), recipe='', auto=True):
    return O(name='Regular', isMasterLayer=True, shapes=list(shapes), recipe=recipe, autoLayer=auto, anchors=[])
def pkg(names):
    gs={n:O(name=n,layers=[layer([O(isComponent=False,isComposite=False)])]) for n in names}
    return O(findName=gs.get)

class StackQuotes(TestCase):
    def cases(self):
        for base, accent, ac in [('A','circumflex','\u0302'),('A','breve','\u0306'),('E','circumflex','\u0302'),('O','circumflex','\u0302')]:
            for tone, tc in [('grave','\u0300'),('acute','\u0301'),('tilde','\u0303'),('hoi','\u0309')]:
                name=accent+'comb_'+('hookabovecomb' if tone=='hoi' else tone+'comb')
                for b,s in [(base,'.case'),(base,''),(base.lower(),'')]:
                    cp=ord(ud.normalize('NFC',b+ac+tc))
                    yield b,accent,tone,name+s,cp,s
    def test_all_48_accent_composer_recipes(self):
        for b,a,t,n,cp,s in self.cases():
            with self.subTest(b=b,n=n):
                inv={b,n}; mode='case_auto' if s else 'auto'
                self.assertEqual(E.make_recipe(b,a,t,inv,mode),b+"+'"+n+"'")
                self.assertEqual(E.parse_direct(b+"+'"+n+"'",b),[b,n])
    def test_all_48_coverage_recipes(self):
        for b,a,t,n,cp,s in self.cases():
            with self.subTest(b=b,n=n):
                self.assertEqual(N._stacked_letter_recipe(pkg([b,n]),cp,'Regular',E.value,E),b+"+'"+n+"'")
    def test_case_priority_and_legacy(self):
        b='A'; n='circumflexcomb_gravecomb'
        self.assertEqual(N._stacked_letter_recipe(pkg([b,n,n+'.case']),0x1EA6,'Regular',E.value,E),"A+'circumflexcomb_gravecomb.case'")
        self.assertEqual(E.make_recipe('A','circumflex','grave',{'circumflexcombgravecomb'}),'A+circumflexcombgravecomb')
        self.assertEqual(E.make_recipe('A','circumflex','grave',{'circumflexcomb','gravecomb'}),'A+circumflexcomb+gravecomb')
        self.assertEqual(E.make_recipe('A','circumflex','dotbelow',{'circumflexcomb','dotbelowcomb'}),'A+circumflexcomb+dotbelowcomb')
    def test_alternate_remap_and_custom_suffix(self):
        n='circumflexcomb_gravecomb'
        for source in ["A+'"+n+"'",'A+'+n]:
            direct,original=E.direct_from_source(O(recipe=source),'A','A.ss01')
            self.assertEqual(original,source)
            self.assertEqual(direct,"A.ss01+'circumflexcomb_gravecomb'")
            self.assertEqual(E.remap_source_marks(direct,'A.ss01',{n+'.hoa'},'suffix_all:.hoa'),"A.ss01+'circumflexcomb_gravecomb.hoa'")
        self.assertEqual(E.direct_from_source(O(recipe='A+foo_bar'),'A','A.ss01'),(None,None))
        self.assertIsNone(E.parse_direct("A+'foo_bar",'A'))
    def test_readback_and_opt_in_repair(self):
        n='circumflexcomb_gravecomb'; old='A+'+n; new=E.direct_recipe(['A',n])
        bad=layer([comp('A'),comp('circumflexcomb'),comp('gravecomb')],old)
        good=layer([comp('A'),comp(n,[comp('circumflexcomb'),comp('gravecomb')])],new)
        self.assertFalse(E.direct_stack_verified(bad,new,'A'))
        self.assertTrue(E.direct_stack_verified(good,new,'A'))
        self.assertTrue(E._can_update_recipe(bad,new,'A'))
        self.assertEqual(E.master_state(bad,new,'A','A',False)[0],'REVIEW')
        bad.autoLayer=False
        self.assertFalse(E._can_update_recipe(bad,new,'A'))
        bad.recipe=new;bad.autoLayer=True
        self.assertFalse(E._base_layer_verified(bad,new,'A'))
        self.assertTrue(E._base_layer_verified(good,new,'A'))
    def test_coverage_build_rewrites_empty_old_recipe_and_checks_refs(self):
        n='circumflexcomb_gravecomb'; p=pkg(['A',n,'circumflexcomb','gravecomb'])
        for wrong in (False,True):
            ly=layer(recipe='A+'+n)
            def build():
                ly.shapes=[comp('A'),comp('circumflexcomb'),comp('gravecomb')] if wrong else [comp('A'),comp(n)]
                return True
            ly.buildAuto=build
            if wrong:
                with self.assertRaisesRegex(RuntimeError,'readback mismatch'):
                    N._try_build(None,p,'Acircumflexgrave',0x1EA6,'Regular',ly,E.value,E)
            else:
                self.assertTrue(N._try_build(None,p,'Acircumflexgrave',0x1EA6,'Regular',ly,E.value,E))
            self.assertEqual(ly.recipe,"A+'circumflexcomb_gravecomb'")

    def test_all_48_native_spelling_recipes(self):
        for b,a,t,n,cp,s in self.cases():
            with self.subTest(b=b,n=n):
                native=n.replace('_','')
                expected=b+'+'+native
                self.assertEqual(E.make_recipe(b,a,t,{b,native},'case_auto' if s else 'auto'),expected)
                self.assertEqual(N._stacked_letter_recipe(pkg([b,native]),cp,'Regular',E.value,E),expected)
                self.assertTrue(E.direct_stack_verified(layer([comp(b),comp(native)]),expected,b))
                self.assertFalse(E.direct_stack_verified(layer([comp(b),comp(a+'comb'),comp('gravecomb')]),expected,b))

    def test_encoding_and_native_builder_support_both_spellings(self):
        names=set((ROOT.parent/'Resources/Encoding/NghiaType.enc').read_text().splitlines())
        self.assertEqual(len(R.STACKED_NAMES),16)
        self.assertEqual(len(N.STACKED_RECIPES),32)
        self.assertEqual(set(N.STACKED_RECIPES),R.STACKED_INVENTORY_NAMES)
        self.assertTrue(set(N.STACKED_RECIPES)<=names)
        for native, underscored in R.STACKED_ALIASES.items():
            self.assertEqual(N.STACKED_RECIPES[native],N.STACKED_RECIPES[underscored])
            self.assertEqual(R.entry(native,{}),(native,'Missing'))
            for actual in (native,underscored):
                self.assertEqual(R.entry(native,{actual:[(actual,'Present')]}),(actual,'Present'))
                self.assertEqual(R.entry(native,{actual:[(actual,'Empty')]}),(actual,'Empty'))
            self.assertEqual(R.entry(native,{native:[(native,'Empty')],underscored:[(underscored,'Present')]}),(underscored,'Present'))
        self.assertEqual(R.stats(R.STACKED_NAMES,{n:[(n,'Present')] for n in R.STACKED_ALIASES.values()}),(16,0))

    def test_legacy_direct_coverage_does_not_depend_on_alias(self):
        n='circumflexcombgravecomb'; p=pkg(['A',n]); ly=layer()
        def build():
            ly.shapes=[comp('A'),comp(n)]
            return True
        ly.buildAuto=build
        self.assertTrue(N._try_build(None,p,'Acircumflexgrave',0x1EA6,'Regular',ly,E.value,E))
        self.assertEqual(ly.recipe,'A+'+n)

    def test_exact_stacked_naming_views(self):
        self.assertEqual(R.stacked_points('either'),R.STACKED_NAMES)
        self.assertEqual(R.stacked_points('joined'),R.STACKED_NAMES)
        self.assertEqual(R.stacked_points('underscore'),set(R.STACKED_ALIASES.values()))
        for joined, underscored in R.STACKED_ALIASES.items():
            for actual, other in ((joined,underscored),(underscored,joined)):
                inv={actual:[(actual,'Present')]}
                self.assertEqual(R.entry(joined,inv),(actual,'Present'))
                self.assertEqual(R.entry(actual,inv,exact=True),(actual,'Present'))
                self.assertEqual(R.entry(other,inv,exact=True),(other,'Missing'))
                self.assertEqual(R.entry(other,{**inv,other:[(other,'Empty')]},exact=True),(other,'Empty'))
                self.assertEqual(N.STACKED_RECIPES[actual],N.STACKED_RECIPES[other])

    def test_stacked_selection_and_build_use_exact_visible_name(self):
        ui=(ROOT/'repertoire/RepertoireUI.py').read_text()
        self.assertIn("points=data.stacked_points(state['stacked_mode'])",ui)
        self.assertIn('data.entry(cp,inv,exact=exact)',ui)
        self.assertIn("rows=[(entry(cp,state['inventory'])[0]",ui)
        self.assertIn("' '.join(entry(cp,state['inventory'])[0] for cp in points)",ui)
        self.assertIn("state['coverage_picks'].difference_update(data.STACKED_INVENTORY_NAMES)",ui)
        self.assertIn('statuses=[data.entry(cp,inv)[1] for cp in points]',ui)
