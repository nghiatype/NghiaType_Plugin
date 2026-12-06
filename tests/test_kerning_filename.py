"""Regression: ordinary saved filenames are valid for both FL8 writers."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1] / 'modules' / 'kerning'
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name+'.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

N, P, W, R = map(load, ('NativeUI', 'Preflight', 'KernWriter', 'KernReader'))

class OrdinaryFilename(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.font = Path(self.tmp.name)/'Family Regular.vfc'
        self.font.write_bytes(b'unchanged font source')
        self.original = '@A = [A];\npos @A V -30;\n'
        self.group = {'ot_class':'A','proposed':['Aacute'],'status':'READY',
                      'warnings':[], 'current_ot_members':['A']}
        self.preview = {'mode':'READ_ONLY','stage':'SELECTIVE_OT_SYNC_PREVIEW',
                        'source_mode':'LIVE_CROSSCHECK_SNAPSHOT','groups':[self.group]}
    def native(self, **overrides):
        snap = dict(font_path=str(self.font), master='Regular', master_count=1,
                    issues=[],blocked=[],groups={'A':(['A'],'KernLeft')},available={'A','Aacute'})
        preview = dict(issues=[],name_only=[],count=1,selected={'A':['Aacute']})
        kwargs = dict(core=SimpleNamespace(APPLY_TESTED_MODES={'KernLeft'}),snap=snap,
                      preview=preview,major=8,filename_text=self.font.name,
                      master_text='Regular',confirmed=True)
        kwargs.update(overrides)
        return N.apply_blockers(**kwargs)
    def preflight(self, **overrides):
        kwargs = dict(preview=self.preview, selected=[('A','Aacute')],source_kern=self.original,
                      live_kern=self.original,v1=R,original_native_groups={},live_native_groups={},
                      original_glyphs={'A','Aacute','V'},live_glyphs={'A','Aacute','V'},
                      original_prefix='',live_prefix='',original_font_path=str(self.font),
                      live_font_path=str(self.font),original_master='Regular',live_master='Regular',
                      fontlab_major=8,original_master_count=1,live_master_count=1,
                      saved_copy_exists=True)
        kwargs.update(overrides)
        return P.prepare_ot_preflight(**kwargs)
    def write(self, **overrides):
        layout={'kern':self.original}; backup=Path(self.tmp.name)/'kern.fea'
        kwargs=dict(layout=layout,v1=R,preflight=self.preflight(),backup_path=str(backup),
                    fontlab_major=8,active_font_path=str(self.font),expected_font_path=str(self.font),
                    active_master='Regular',expected_master='Regular',master_count=1,
                    live_glyph_names={'A','Aacute','V'},get_prefix=lambda:'',verify_after=lambda:[],
                    confirmed_by_user=True)
        kwargs.update(overrides)
        return W.guarded_write_to_copy(**kwargs),layout,backup
    def test_native_normal_saved_filename(self):
        self.assertEqual(self.native(),[])
    def test_native_still_requires_saved_file(self):
        self.font.unlink(); self.assertIn('Save the font on disk before adding glyphs.', self.native())
    def test_native_other_guards_unchanged(self):
        self.assertTrue(self.native(major=9)); self.assertTrue(self.native(confirmed=False)); self.assertTrue(self.native(filename_text='Other.vfc'))
    def test_native_unselected_conflicts_do_not_block(self):
        snap = dict(font_path=str(self.font), master='Regular', master_count=1,
                    issues=[], blocked=[{'class':'d','glyph':'dcaron','other_classes':['dcaron']}],
                    groups={'A':(('A',),'KernLeft')}, available={'A','Aacute'})
        self.assertEqual(self.native(snap=snap), [])
    def test_native_selected_conflict_still_blocks(self):
        snap = dict(font_path=str(self.font), master='Regular', master_count=1,
                    issues=[], blocked=[{'class':'A','glyph':'Aacute','other_classes':['A2']}],
                    groups={'A':(('A',),'KernLeft')}, available={'A','Aacute'})
        self.assertIn('Selection contains a blocked conflicting proposal.', self.native(snap=snap))
    def test_native_global_issues_still_block(self):
        snap = dict(font_path=str(self.font), master='Regular', master_count=1,
                    issues=['Existing same-side overlap'], blocked=[],
                    groups={'A':(('A',),'KernLeft')}, available={'A','Aacute'})
        self.assertTrue(self.native(snap=snap))
    def test_native_selection_issue_still_blocks(self):
        preview = dict(issues=['Invalid selection'],name_only=[],count=1,selected={'A':['Aacute']})
        self.assertTrue(self.native(preview=preview))
    def test_ot_normal_saved_filename(self):
        p=self.preflight(); self.assertTrue(p['ready_for_writer_integration_test'],p['blockers'])
    def test_ot_preflight_other_guards(self):
        for kwargs in ({'fontlab_major':9},{'saved_copy_exists':False},{'live_font_path':'other.vfc'},{'live_master_count':2}):
            with self.subTest(kwargs=kwargs): self.assertFalse(self.preflight(**kwargs)['ready_for_writer_integration_test'])
    def test_ot_write_backup_and_readback(self):
        receipt,layout,backup=self.write(); self.assertTrue(receipt['readback_exact'], receipt)
        self.assertEqual(backup.read_text(),self.original); self.assertIn('[A Aacute]',layout['kern']); self.assertEqual(self.font.read_bytes(),b'unchanged font source'); self.assertFalse(receipt['font_saved'])
    def test_ot_writer_preserves_guards(self):
        for kwargs in ({'fontlab_major':9},{'confirmed_by_user':False},{'active_font_path':'other.vfc'},{'master_count':2}):
            with self.subTest(kwargs=kwargs), self.assertRaises(W.WriteBlocked): self.write(**kwargs)
        self.assertFalse((Path(self.tmp.name)/'kern.fea').exists())
