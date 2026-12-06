"""Offline readback verification for repeated native FEA mirrors."""
from unittest import TestCase
from test_class_sync import E

class RepeatedMirrors(TestCase):
    old=('A','N'); new=('A','N','Aacute')
    def snapshot(self,members=None,count=6):
        members=self.old if members is None else tuple(members)
        prefix='\n'.join('@aalt = [ '+' '.join(members)+' ];\n@aalt2 = [ A.001 N.001 ];' for _ in range(count))
        return dict(groups={'aalt':(1,'aalt','FeaClassGroupMode',members),'aalt2':(2,'aalt2','FeaClassGroupMode',('A.001','N.001'))},package={1:(False,'aalt',0,members),2:(False,'aalt2',0,('A.001','N.001'))},prefix=prefix,pairs={},features=(('aalt','sub @aalt by @aalt2;'),),names=('A','N','Aacute','A.001','N.001'))
    def test_six_identical_preflight(self):
        b=self.snapshot(); E._ui_verify(b,b,'aalt',self.old)
    def test_six_updated_readback(self):
        E._ui_verify(self.snapshot(),self.snapshot(self.new),'aalt',self.new)
    def test_single_mirror_still_supported(self):
        E._ui_verify(self.snapshot(count=1),self.snapshot(self.new,count=1),'aalt',self.new)
    def test_one_different_preflight(self):
        b=self.snapshot(); b['prefix']=b['prefix'].replace('@aalt = [ A N ];','@aalt = [ N A ];',1)
        with self.assertRaisesRegex(RuntimeError,'Different FEA class mirror: aalt'):
            E._ui_verify(b,b,'aalt',self.old)
    def test_stale_readback(self):
        a=self.snapshot(self.new); a['prefix']=a['prefix'].replace('@aalt = [ A N Aacute ];','@aalt = [ A N ];',1)
        with self.assertRaisesRegex(RuntimeError,'Different FEA class mirror'):
            E._ui_verify(self.snapshot(),a,'aalt',self.new)
    def test_missing_mirror(self):
        b=self.snapshot(count=0)
        E._ui_verify(b,b,'aalt',self.old)
    def test_changed_count(self):
        with self.assertRaisesRegex(RuntimeError,'Prefix outside target changed'):
            E._ui_verify(self.snapshot(),self.snapshot(self.new,count=1),'aalt',self.new)
    def test_other_class_change(self):
        a=self.snapshot(self.new); a['prefix']=a['prefix'].replace('A.001 N.001','N.001 A.001',1)
        with self.assertRaisesRegex(RuntimeError,'Prefix outside target changed'):
            E._ui_verify(self.snapshot(),a,'aalt',self.new)
    def test_comments_are_not_mirrors(self):
        b=self.snapshot(); a=self.snapshot(self.new)
        for d in (b,a):d['prefix']+='\n# @aalt = [ unrelated ];\n'
        E._ui_verify(b,a,'aalt',self.new)
    def test_inline_declarations(self):
        b=self.snapshot();a=self.snapshot(self.new)
        for d in (b,a):d['prefix']=d['prefix'].replace('\n',' ')
        E._ui_verify(b,a,'aalt',self.new)
    def test_changed_comment_rejected(self):
        b=self.snapshot();a=self.snapshot(self.new)
        b['prefix']+='\n# old';a['prefix']+='\n# new'
        with self.assertRaisesRegex(RuntimeError,'Prefix outside target changed'):
            E._ui_verify(b,a,'aalt',self.new)
