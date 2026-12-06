"""Offline fake Qt tests of the FL8 activation/selection preparation, not runtime tests."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS
import test_class_sync
E = test_class_sync.E


class Item:
    def __init__(self, name, hidden=False): self.name=name; self.hidden=hidden
    def text(self, col): return self.name if col==1 else ''
    def isHidden(self): return self.hidden
    def isDisabled(self): return False
    def childCount(self): return 0


class Panel:
    def __init__(self, visible=False, default='dcaron'):
        self.objectName='ClassesPanel'; self.isVisible=visible; self.isEnabled=True
        self.label=NS(objectName='className',text='',textValue='')
        self.field=NS(objectName='classText',isVisible=True,isEnabled=True,isReadOnly=True,toPlainText=lambda:self.text,signalsBlocked=False,setPlainText=self.edit,editingFinished=self.edit)
        self.text=''; self.edits=[]; self.moves=[]; self.opens=0; self.pumps=0
        self.items=[Item(n) for n in ('dcaron','aalt','aalt2')]; self.cur=next(i for i in self.items if i.name==default);self.sel=[]
        self.tree=NS(objectName='listClasses',isVisible=True,isEnabled=True,columnCount=3,topLevelItemCount=len(self.items),topLevelItem=lambda i:self.items[i],currentItem=lambda:self.cur,selectedItems=lambda:self.sel,setCurrentItem=self.select)
        self.children=[self.label,self.field,self.tree]
        self.action=NS(objectName='actionGroupsPanel',isEnabled=True,trigger=self.open)
        self.window=NS(objectName='main',actions=[self.action])
        self.groups={'aalt':(1,'aalt','FeaClassGroupMode',('A',)),'aalt2':(2,'aalt2','FeaClassGroupMode',('A.001',))}
        self.base={'groups':self.groups,'package':{r[0]:(False,r[1],0,r[3]) for r in self.groups.values()}}
        app=NS(allWidgets=[self,self.window]); self.qt=NS(QApplication=NS(instance=lambda:app,processEvents=self.pump))
    def edit(self,*args): self.edits.append(args)
    def open(self): self.opens+=1;self.isVisible=True
    def pump(self): self.pumps+=1
    def select(self,item):
        if item is self.cur:return
        self.moves.append(item.name);self.cur=item;self.sel=[item]
        self.label.text=self.label.textValue=item.name
        self.text=' '.join(self.groups[item.name][3]); self.field.isReadOnly=False
    def prepare(self,name='aalt',snapshot=None):
        with patch.object(E,'_ui_snapshot',side_effect=snapshot or (lambda *args:self.base)):
            return E._ui_prepare(self.qt,None,1,self.base,name,self.groups[name][3])


class Activation(unittest.TestCase):
    def test_hidden_default_row(self):
        p=Panel();self.assertIs(p.prepare(),p.field)
        self.assertEqual((p.opens,p.moves,p.edits),(1,['aalt'],[]))
    def test_visible_empty_editor(self):
        p=Panel(visible=True);p.prepare();self.assertEqual((p.opens,p.moves),(0,['aalt']))
    def test_default_row_already_target(self):
        p=Panel(default='aalt');p.prepare();self.assertEqual(p.moves,['aalt2','aalt']);self.assertFalse(p.edits)
    def test_existing_clean_editor(self):
        p=Panel(visible=True);p.select(p.items[1]);p.prepare('aalt2');self.assertEqual(p.moves,['aalt','aalt2']);self.assertEqual(p.opens,0)
    def test_existing_pending_text(self):
        p=Panel(visible=True);p.select(p.items[1]);p.text='A pending'
        with self.assertRaisesRegex(RuntimeError,'pending text'):p.prepare('aalt2')
        self.assertEqual(p.moves,['aalt']);self.assertFalse(p.edits)
    def test_unselected_pending_text(self):
        p=Panel(visible=True);p.text='pending';p.field.isReadOnly=False
        with self.assertRaisesRegex(RuntimeError,'pending or unreadable'):p.prepare()
        self.assertFalse(p.moves)
    def test_hidden_target(self):
        p=Panel(visible=True);p.items[1].hidden=True
        with self.assertRaisesRegex(RuntimeError,'filtered'):p.prepare()
        self.assertFalse(p.moves)
    def test_disabled_action(self):
        p=Panel();p.action.isEnabled=False
        with self.assertRaisesRegex(RuntimeError,'Cannot open'):p.prepare()
        self.assertFalse(p.moves)
    def test_snapshot_change_on_open(self):
        p=Panel()
        with self.assertRaisesRegex(RuntimeError,'Font changed'):p.prepare(snapshot=lambda *a: {'changed':True} if p.opens else p.base)
        self.assertFalse(p.moves);self.assertFalse(p.edits)
    def test_snapshot_change_on_selection(self):
        p=Panel()
        with self.assertRaisesRegex(RuntimeError,'Font changed'):p.prepare(snapshot=lambda *a: {'changed':True} if p.moves else p.base)
        self.assertFalse(p.edits)


class NativeRowRefresh(unittest.TestCase):
    def test_current_row_without_selected_items(self):
        p=Panel(visible=True); p.select(p.items[1]); p.sel=[]
        self.assertIs(p.prepare(),p.field)
        self.assertEqual(p.moves,['aalt'])

    def test_switch_with_source_selection_cleared(self):
        p=Panel(visible=True); p.select(p.items[1]); p.sel=[]
        self.assertIs(p.prepare('aalt2'),p.field)
        self.assertEqual(p.moves,['aalt','aalt2'])

    def test_ignore_other_tree_with_same_labels(self):
        p=Panel(); other=NS(**vars(p.tree)); other.objectName='treeClass'
        p.children.append(other)
        self.assertIs(p.prepare(),p.field)

    def test_multiple_distinct_selected_rows_rejected(self):
        p=Panel(visible=True); p.select(p.items[1]); p.sel.append(p.items[2])
        with self.assertRaisesRegex(RuntimeError,'Multiple native class rows'): p.prepare()
        self.assertFalse(p.edits)

    def test_duplicate_target_rejected(self):
        p=Panel(); p.items.append(Item('aalt')); p.tree.topLevelItemCount=len(p.items)
        with self.assertRaisesRegex(RuntimeError,'ambiguous'): p.prepare()
        self.assertFalse(p.edits)

    def test_current_row_different_cannot_commit(self):
        p=Panel(visible=True); p.select(p.items[1]); p.cur=p.items[2]; p.sel=[]
        with self.assertRaisesRegex(RuntimeError,'current row differs'): E._ui_tree(p.children,'aalt')
        self.assertFalse(p.edits)

    def test_reselect_after_current_row_reset(self):
        p=Panel(visible=True); p.select(p.items[1]); p.cur=None; p.sel=[]
        self.assertIs(p.prepare(),p.field)
        self.assertEqual(p.moves,['aalt','aalt'])

    def test_verified_commit_does_not_require_surviving_ui_row(self):
        from test_class_mirrors import RepeatedMirrors
        fixture=RepeatedMirrors(); base=fixture.snapshot(); actual=fixture.snapshot(fixture.new)
        field=NS(setPlainText=lambda text: None)
        font=NS(keys=lambda:actual['names'])
        with patch.object(E,'current_package',return_value=NS(id=1)), \
             patch.object(E,'_ui_snapshot',side_effect=[base,actual]), \
             patch.object(E,'_ui_prepare',return_value=field), \
             patch.object(E,'_ui_objects',side_effect=AssertionError('editor rebuilt')):
            E._ui_commit_membership(None,NS(),1,base,'aalt',fixture.old,fixture.new)

    def test_pending_text_requires_matching_editor_and_row(self):
        from test_class_mirrors import RepeatedMirrors
        fixture=RepeatedMirrors(); base=fixture.snapshot(); actual=fixture.snapshot(fixture.new)
        p=Panel(visible=True); p.select(p.items[1]); p.sel=[]
        font=NS(keys=lambda:actual['names'])
        p.field.setPlainText=lambda text:setattr(p,'text',text)
        with patch.object(E,'current_package',return_value=NS(id=1)), \
             patch.object(E,'_ui_snapshot',side_effect=[base,base,base,actual]), \
             patch.object(E,'_ui_prepare',return_value=p.field), \
             patch.object(E,'_ui_objects',return_value=p.children):
            E._ui_commit_membership(None,p.qt,1,base,'aalt',fixture.old,fixture.new)
        self.assertEqual(p.edits,[()])
