import unittest, importlib.util
from pathlib import Path
from types import SimpleNamespace as O
p=Path(__file__).resolve().parents[1]/'modules/variable/KerningAudit.py'
spec=importlib.util.spec_from_file_location('qa_kern',p); k=importlib.util.module_from_spec(spec); spec.loader.exec_module(k)

def ker(groups=None,pairs=()):
    raw=[(O(left=O(id=l,mode=lm),right=O(id=r,mode=rm)),v) for l,lm,r,rm,v in pairs]
    return O(groups=O(asDict=lambda:groups or {}),items=lambda:raw)

def fixture(a,b,default='Light'):
    def get(m):
        x={'Light':a,'Bold':b}[m]
        if x is None: raise RuntimeError('API unavailable')
        return x
    return {'A':None,'V':None,'Aacute':None},O(masters=['Light','Bold'],defaultMaster=default,kerning=get,isChanged=False,hasHistoryStates=False)

class Audit(unittest.TestCase):
    def test_value_variation_allowed(self):
        a=ker({'A':(['A','Aacute'],'KernLeft')},[('A','group','V','glyph',-30)])
        b=ker({'A':(['Aacute','A'],'KernLeft')},[('A','group','V','glyph',-100)])
        self.assertFalse(k.issues(k.scan(*fixture(a,b))))
    def test_membership_and_mode(self):
        r=k.scan(*fixture(ker({'A':(['A','Aacute'],'KernLeft')}),ker({'A':(['A'],'KernRight')})))
        self.assertEqual(k.issues(r)[0][2],'Kerning class parity review');self.assertIn('missing: Aacute',k.issues(r)[0][3])
    def test_missing_extra_class(self):
        r=k.scan(*fixture(ker({'A':(['A'],'KernLeft')}),ker({'V':(['V'],'KernRight')})))
        self.assertEqual(len(k.issues(r)),2)
    def test_pair_keys_grouped(self):
        groups={'A':(['A'],'KernLeft')}; r=k.scan(*fixture(ker(groups,pairs=[('A','group','V','glyph',0),('A','group','A','glyph',-1)]),ker(groups,pairs=[('A','group','Aacute','glyph',3)])))
        self.assertEqual(len(k.issues(r)),1); self.assertEqual(r['stats']['missing explicit pair keys'],2);self.assertEqual(r['stats']['extra explicit pair keys'],1)
    def test_mode_is_part_of_pair_key(self):
        groups={'A':(['A'],'KernLeft')}; r=k.scan(*fixture(ker(groups,pairs=[('A','group','V','glyph',-1)]),ker(groups,pairs=[('A','glyph','V','glyph',-1)])))
        self.assertEqual(len(k.issues(r)),2)
    def test_unreadable_not_empty(self):
        r=k.scan(*fixture(None,ker()));self.assertEqual(r['reference'],'Bold');self.assertEqual([x[2] for x in k.issues(r)],['Kerning unverified'])
    def test_duplicate_pair(self):
        pair=('A','glyph','V','glyph',-1);r=k.scan(*fixture(ker(pairs=[pair,pair]),ker()));self.assertEqual(k.issues(r)[0][2],'Kerning unverified')
    def test_nonfinite(self):
        r=k.scan(*fixture(ker(pairs=[('A','glyph','V','glyph',float('nan'))]),ker()));self.assertEqual(k.issues(r)[0][2],'Kerning unverified')
    def test_invalid_members_and_overlap(self):
        a=ker({'A':(['A','A','missing'],'KernLeft'),'B':(['A'],'KernBothSide'),'C':([], 'unknown')});r=k.scan(*fixture(a,ker()));self.assertTrue({'Kerning class member review','Kerning class overlap review','Kerning class mode review'} <= {x[2] for x in k.issues(r)})
    def test_default_preferred(self):
        r=k.scan(*fixture(ker(),ker({'A':(['A'],'KernLeft')}),'Bold'));self.assertEqual(r['reference'],'Bold');self.assertEqual(k.issues(r)[0][1],'Light')
    def test_empty_kerning(self):
        self.assertFalse(k.issues(k.scan(*fixture(ker(),ker()))))

    def test_missing_pair_references(self):
        pairs=[('absent','groupMode','missing','glyphMode',0),('absent','groupMode','V','glyphMode',-3)]
        r=k.scan(*fixture(ker(pairs=pairs),ker(pairs=pairs)))
        self.assertEqual(len(k.issues(r)),4)
        self.assertTrue(all(x[2]=='Pair reference review' for x in k.issues(r)))
    def test_real_pair_modes(self):
        g={'A':(['A'],'KernLeft')}; pairs=[('A','groupMode','V','glyphMode',-1)]
        self.assertFalse(k.issues(k.scan(*fixture(ker(g,pairs),ker(g,pairs)))))
    def test_unknown_pair_mode(self):
        self.assertEqual(k.pair_reference_findings({},[('A','unknown','V','glyphMode')],{'A','V'})[0][1],'Pair reference unverified')
