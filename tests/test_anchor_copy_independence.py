"""Offline regression: new pins must never clone a native source object."""
import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace as O
from unittest import TestCase
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('MetricsEngine',Path(__file__).resolve().parents[1]/'modules/metrics/MetricsEngine.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)

class Point:
    def __init__(self,x,y): self.x=x;self.y=y

class Pin:
    def __init__(self,p):
        if not isinstance(p,Point): raise AssertionError('Native copy constructor used')
        self.point=p;self.name='';self.anchor=True;self.cloudEnabled=True;self.markEnabled=True
        self.hasExpression=False;self.isLatch=False;self.expressionX='';self.expressionY=''

class FreshAnchor(TestCase):
    def setUp(self):
        qt=ModuleType('PythonQt.QtCore');qt.QPointF=Point
        parent=ModuleType('PythonQt');parent.QtCore=qt
        mock=patch.dict(sys.modules,{'PythonQt':parent,'PythonQt.QtCore':qt});mock.start();self.addCleanup(mock.stop)
        self.fl=O(flPinPoint=Pin)
    def source(self,dynamic=False):
        pin=Pin(Point(244,732));pin.name='t';pin.cloudEnabled=False;pin.markEnabled=True
        if dynamic: pin.hasExpression=True;pin.isLatch=True;pin.expressionX='width/2'
        return pin,M.anchors(O(anchors=[pin]))['t']
    def test_static_uses_fresh_point_and_keeps_flags(self):
        source,record=self.source();new=M.prepare_anchor(self.fl,'t',record)
        self.assertIsNot(new,source);self.assertIsNot(new.point,source.point)
        self.assertTrue(M.anchor_copy_matches(M.anchors(O(anchors=[new]))['t'][1],record[1]))
    def test_two_targets_edit_independently(self):
        source,record=self.source();a=M.prepare_anchor(self.fl,'t',record);b=M.prepare_anchor(self.fl,'t',record)
        a.name='new';a.point.x=50;a.point.y=600
        self.assertEqual((b.name,b.point.x,b.point.y),('t',244,732))
        self.assertEqual((source.name,source.point.x,source.point.y),('t',244,732))
    def test_dynamic_copied_at_resolved_location(self):
        source,record=self.source(True);new=M.prepare_anchor(self.fl,'t',record)
        actual=M.anchors(O(anchors=[new]))['t'][1]
        self.assertFalse(M.dynamic_anchor(actual));self.assertTrue(M.anchor_copy_matches(actual,record[1]))
        self.assertTrue(source.hasExpression);self.assertTrue(source.isLatch)
