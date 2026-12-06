"""Fake-host transaction tests; actual FontLab prefix serialization remains unverified."""
from copy import deepcopy
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch
from contextlib import ExitStack
from test_class_sync import E

OLD={'aalt':('A','N'), 'aalt2':('A.001','N.001')}
NEW={'aalt':('A','N','Aacute'), 'aalt2':('A.001','N.001','Aacute.001')}

def block(members, which=('aalt','aalt2')):
    return '#/> classes\n#/> otclasses\n'+''.join('@%s = [%s];\n'%(n,' '.join(members[n])) for n in which)+'@ordn = [zero one];\n#/< otclasses\n#/< classes\n\n'

class Host:
    def __init__(self,mode='both', repeat=False, auto=False, fail=None, mutate=False):
        self.mode=mode; self.repeat=repeat; self.auto=auto; self.fail=fail; self.mutate=mutate
        self.which={'both':('aalt','aalt2'),'mixed':('aalt',),'none':()}[mode]
        self.members=deepcopy(OLD); self.calls=[]; self.set_calls=[]
        self.prefix=(block(OLD,self.which)*(6 if repeat else 1)) if self.which else 'languagesystem DFLT dflt;\n'
        self.features=(('aalt','sub @aalt by @aalt2;'),)+tuple((t,'') for t in ('liga','dlig','ordn','salt','kern'))
        self.font=NS(keys=lambda:list(set(sum((list(v) for v in NEW.values()),[]))),features=NS(get_prefix=lambda:self.prefix,set_prefix=self.set_prefix))
        self.fl=NS(CurrentFont=lambda:self.font)
        self.base=self.snapshot()
    def snapshot(self,*args):
        groups={n:(i,n,'FeaClassGroupMode',v) for i,(n,v) in enumerate(self.members.items(),1)}
        pkg={v[0]:(False,n,0,v[3]) for n,v in groups.items()}
        return dict(groups=groups,package=pkg,features=self.features,pairs={'unchanged':2},names=tuple(sorted(self.font.keys())),prefix=self.prefix)
    def set_prefix(self,text):
        self.set_calls.append(text)
        if self.fail=='prefix' and len(self.set_calls)==1:
            self.prefix=text+'# unexpected\n'; raise RuntimeError('prefix setter failed')
        self.prefix=text*6 if self.repeat else text
    def commit(self,fl,qt,package_id,base,name,old,new):
        assert self.snapshot()==base
        assert self.members[name]==old
        self.calls.append((name,new))
        if name==self.fail and new==NEW[name] and not self.mutate: raise RuntimeError('native failed')
        self.members[name]=new
        if self.auto and self.which:
            self.prefix=block(self.members,self.which)*(6 if self.repeat else 1)
        if name==self.fail and new==NEW[name]: raise RuntimeError('native failed after mutation')
        return self.snapshot()
    def run(self):
        with ExitStack() as stack:
            for n,v in [('current_package',lambda *a:NS(id=1)),('_ui_snapshot',self.snapshot),('_ui_prepare',lambda *a:None),('_ui_commit_membership',self.commit)]:
                stack.enter_context(patch.object(E,n,side_effect=v))
            E._write_native_memberships(self.font,[(n,OLD[n],NEW[n]) for n in OLD],self.fl,object())

class TransactionTests(TestCase):
    def test_native_only_no_prefix_write(self):
        h=Host('none');h.run();self.assertEqual(h.members,NEW);self.assertFalse(h.set_calls);self.assertEqual(h.prefix,h.base['prefix'])
    def test_native_and_prefix_both_writes_then_prefix(self):
        h=Host();h.run();self.assertEqual(h.members,NEW);self.assertEqual(h.prefix,block(NEW));self.assertEqual(len(h.set_calls),1);self.assertEqual(h.calls,list(NEW.items()))
    def test_mixed_class_types(self):
        h=Host('mixed');h.run();self.assertEqual(h.members,NEW);self.assertEqual(h.prefix,block(NEW,('aalt',)));self.assertNotIn('@aalt2 =',h.prefix)
    def test_auto_synced_prefix_no_redundant_setter(self):
        h=Host(auto=True);h.run();self.assertEqual(h.prefix,block(NEW));self.assertFalse(h.set_calls)
    def test_repeat_view_setter_single_block(self):
        h=Host(repeat=True);h.run();self.assertEqual(h.members,NEW);self.assertEqual(h.set_calls,[block(NEW)]);self.assertEqual(h.prefix,block(NEW)*6)
    def test_nonidentical_blocks_not_collapsed(self):
        p=block(OLD)*5+block(OLD).replace('zero one','one zero');self.assertIsNone(E._repeated_prefix_unit(p,6))
    def test_wrong_repeat_count_not_collapsed(self):
        self.assertIsNone(E._repeated_prefix_unit(block(OLD)*3,6))
    def test_collapsed_readback_accepted(self):
        E._check_class_prefix(block(OLD)*6,block(NEW),{n:(OLD[n],NEW[n]) for n in OLD},True,6)
    def test_comments_preserved_outside_target(self):
        p='# @aalt = [ignore];\n'+block(OLD);d=E._class_prefix_draft(p,{n:(OLD[n],NEW[n]) for n in OLD});self.assertEqual(d,'# @aalt = [ignore];\n'+block(NEW))
    def test_comment_inside_target_rejected(self):
        p=block(OLD).replace('[A N]','[A # comment\n N]')
        with self.assertRaisesRegex(RuntimeError,'Complex FEA'): E._class_prefix_draft(p,{'aalt':(OLD['aalt'],NEW['aalt'])})
    def test_conflicting_prefix_preflight_no_mutations(self):
        h=Host();h.prefix=h.prefix.replace('[A N]','[N A]')
        with self.assertRaisesRegex(RuntimeError,'Align Native and Prefix'):h.run()
        self.assertFalse(h.calls);self.assertFalse(h.set_calls)
    def test_second_write_failure_restores_first_and_explicit_prefix(self):
        h=Host(fail='aalt2')
        with self.assertRaisesRegex(RuntimeError,'original Native Classes and Prefix restored'):h.run()
        self.assertEqual(h.members,OLD);self.assertEqual(h.prefix,h.base['prefix']);self.assertEqual(h.set_calls,[h.base['prefix']])
    def test_second_write_mutates_then_raises_rollback_both(self):
        h=Host(fail='aalt2',mutate=True,auto=True)
        with self.assertRaisesRegex(RuntimeError,'original Native Classes and Prefix restored'):h.run()
        self.assertEqual(h.snapshot(),h.base);self.assertEqual(h.calls,list(NEW.items())+list(reversed(list(OLD.items()))))
    def test_prefix_setter_failure_restores_original(self):
        h=Host(fail='prefix')
        with self.assertRaisesRegex(RuntimeError,'original Native Classes and Prefix restored'):h.run()
        self.assertEqual(h.snapshot(),h.base)
    def test_native_only_second_failure_no_prefix_write(self):
        h=Host('none',fail='aalt2')
        with self.assertRaisesRegex(RuntimeError,'restored'):h.run()
        self.assertEqual(h.snapshot(),h.base);self.assertFalse(h.set_calls)
    def test_rollback_failure_explicit(self):
        h=Host(fail='aalt2');original=h.commit
        def commit(*args):
            if args[-2:]==(NEW['aalt'],OLD['aalt']):raise RuntimeError('rollback native failed')
            return original(*args)
        h.commit=commit
        with self.assertRaisesRegex(RuntimeError,'rollback incomplete'):h.run()
