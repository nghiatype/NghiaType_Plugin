"""Offline preview regression tests; FontLab and Qt bindings are not exercised."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as O
import unittest

BASE=Path(__file__).resolve().parents[1]/'modules'/'variable'
def load(name):
    s=importlib.util.spec_from_file_location(name,BASE/(name+'.py'))
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
p=load('GlyphPreview'); a=load('AxisAudit')
AXES=[dict(tag='wght',short='wt')]
class Loc:
    def __init__(self,n): self.n=n
    def __str__(self): return '<flLocation wt=%s>'%self.n
    def __getitem__(self,*a): raise AssertionError('Native location indexed')
class Glyph:
    def __init__(self): self.calls=[]
    def interpolateInstance(self,loc,rounding):
        self.calls.append((loc,rounding)); return O(advanceWidth=510)
class PathMock:
    def __init__(self,rect=None): self.rects=[rect] if rect else []
    def setFillRule(self,*a): pass
    def addPath(self,p): self.rects.extend(p.rects)
    def boundingRect(self):
        if not self.rects: return O(x=0,y=0,width=0,height=0)
        x=min(t[0] for t in self.rects); y=min(t[1] for t in self.rects)
        return O(x=x,y=y,width=max(t[0]+t[2] for t in self.rects)-x,height=max(t[1]+t[3] for t in self.rects)-y)
class Transform:
    def __init__(self): self.x=self.y=0
    def translate(self,x,y): self.x=x; self.y=y
    def map(self,path):
        result=PathMock(); result.rects=[(x+self.x,y+self.y,w,h) for x,y,w,h in path.rects]; return result
Q=O(QPainterPath=PathMock,QTransform=Transform); T=O(Qt=O(WindingFill=1))
def shape(rect,placed=None):
    path=PathMock(rect); b=PathMock(placed or rect).boundingRect()
    return O(isComponent=True,inkBox=b,closedPath=path)
class PreviewTests(unittest.TestCase):
    def test_native_named_location(self):
        loc=Loc(500); g=Glyph(); pkg=O(instances=[O(name='Medium',location=loc)])
        self.assertEqual(p.advance(p.named_layer(pkg,g,'Medium',(500,),AXES,a.parse_location)),510)
        self.assertEqual(g.calls,[(loc,False)])
    def test_changed_or_ambiguous_instance(self):
        g=Glyph(); inst=O(name='Medium',location=Loc(500))
        for pkg,coord in [(O(instances=[inst]),600),(O(instances=[inst,inst]),500)]:
            with self.assertRaises(ValueError): p.named_layer(pkg,g,'Medium',(coord,),AXES,a.parse_location)
        self.assertEqual(g.calls,[])
    def test_composite_position(self):
        base=shape((0,0,300,500)); mark=shape((0,0,80,40),(110,550,80,40))
        layer=O(shapes=[base,mark],inkBox=PathMock((0,0,300,590)).boundingRect())
        path,nodes=p.geometry(layer,Q,T,lambda _:self.fail('Composite node overlay attempted'))
        self.assertEqual(path.rects,[(0,0,300,500),(110,550,80,40)]); self.assertIsNone(nodes)
    def test_unresolved_component_not_silently_dropped(self):
        base=shape((0,0,300,500)); missing=O(isComponent=True)
        with self.assertRaises(ValueError): p.geometry(O(shapes=[base,missing],inkBox=base.inkBox),Q,T,lambda _:())
    def test_outline_and_blank(self):
        path=PathMock((0,0,100,100)); layer=O(shapes=[O(isComponent=False)],getContours=[O(path=path)])
        result,nodes=p.geometry(layer,Q,T,lambda _:('nodes',))
        self.assertEqual(result.rects,path.rects); self.assertEqual(nodes,('nodes',))
        self.assertEqual(p.geometry(O(shapes=[]),Q,T,lambda _:())[0].rects,[])
    def test_status_header_and_cell_center(self):
        s=(BASE/'VariableUI.py').read_text(encoding='utf-8')
        self.assertIn('grid.headerItem().setTextAlignment(2,QtCore.Qt.AlignCenter)',s)
        self.assertIn('status.setAlignment(QtCore.Qt.AlignCenter)',s)
        self.assertIn('grid.setItemWidget(row,2,status)',s)
        self.assertNotIn('row.setIcon(2,icon)',s)
        self.assertNotIn("preview_note(tr('Named Instance preview is not available yet.'))",s)


class CustomPreviewTests(unittest.TestCase):
    def test_exact_name_and_encoded_character(self):
        class Font(dict): pass
        font=Font({'Aacute':O(unicodes=[0xC1]),'uni0042':O(unicodes=[]),'smile':O(unicodes=[0x1F600]),'space':O(unicodes=[32])})
        glyphs={0xC1:O(name='Aacute'),0x1F600:O(name='smile'),32:O(name='space')}
        pkg=O(findUnicode=lambda cp:glyphs.get(cp))
        for sample,name in [('Aacute','Aacute'),('Á','Aacute'),('A\u0301','Aacute'),('uni00C1','Aacute'),('uni0042','uni0042'),('u1F600','smile'),('😀','smile'),(' ','space')]:
            self.assertEqual(p.resolve_name(font,pkg,sample),name)
        for sample in ('','AZ','uniD800','u110000','X','uni0043'):
            with self.assertRaises(ValueError): p.resolve_name(font,pkg,sample)
    def test_friendly_alias_matches_actual_unicode_name(self):
        font={'uni00E1':O(unicodes=[0xE1]),'uni1EAF':O(unicodes=[0x1EAF]),'customAacute':O(unicodes=[0xC1])}
        pkg=O(findUnicode=lambda cp:None)
        for sample,name in [('aacute','uni00E1'),('á','uni00E1'),('a\u0301','uni00E1'),('uni00e1','uni00E1'),('u00E1','uni00E1'),('abreveacute','uni1EAF'),('Aacute','customAacute')]:
            self.assertEqual(p.resolve_name(font,pkg,sample),name)
        for sample in ('aacute.ss01','uni00E1.ss01','Aacute.001'):
            with self.assertRaises(ValueError): p.resolve_name(font,pkg,sample)
    def test_fallback_does_not_guess_or_choose_duplicate(self):
        pkg=O(findUnicode=lambda cp:None)
        with self.assertRaises(ValueError): p.resolve_name({'uni00E1':O(unicodes=[])},pkg,'á')
        with self.assertRaisesRegex(ValueError,'Multiple glyphs'):
            p.resolve_name({'one':O(unicodes=[0xE1]),'two':O(unicodes=[0xE1])},pkg,'á')
        self.assertEqual(p.resolve_name({'aacute.ss01':O(unicodes=[])},pkg,'aacute.ss01'),'aacute.ss01')
    def test_unicode_readback(self):
        font={'Aacute':O(unicodes=[0x41])}; pkg=O(findUnicode=lambda cp:O(name='Aacute'))
        with self.assertRaises(ValueError): p.resolve_name(font,pkg,'Á')
    def test_custom_native_dict_and_readback(self):
        aa=[dict(tag='wght',short='wt',design=(100,400,900)),dict(tag='slnt',short='sl',design=(-12,0,0))]
        g=Glyph(); calls=[]
        def location(values): calls.append(values); return values
        layer=p.custom_layer(O(flLocation=location),g,(625,-3),aa,a.parse_location)
        self.assertEqual(p.advance(layer),510); self.assertEqual(calls,[{'wt':625.,'sl':-3.}]); self.assertEqual(g.calls,[(calls[0],False)])
        with self.assertRaises(ValueError): p.custom_layer(O(flLocation=lambda v:{'wt':400,'sl':0}),g,(625,-3),aa,a.parse_location)
        self.assertEqual(len(g.calls),1)
        for coords in ((1000,0),(400,), (float('nan'),0)):
            with self.assertRaises(ValueError): p.custom_layer(O(flLocation=lambda v:self.fail('Invalid location constructed')),g,coords,aa,a.parse_location)
    def test_preview_controls_and_explicit_custom_action(self):
        s=(BASE/'VariableUI.py').read_text(encoding='utf-8')
        self.assertIn("tr('e.g. Á, Aacute, uni00C1')",s)
        self.assertIn('control.setFixedHeight(comp.ACTION)',s)
        self.assertIn('pvinput.returnPressed.connect(lambda *a:schedule_preview(0))',s)
        self.assertIn('pvinput.textChanged.connect(sample_changed)',s)
        self.assertIn('preview_timer.timeout.connect(draw_preview)',s)
        self.assertNotIn("pvbutton=button('Preview'",s)
        self.assertIn("state['custom_coordinates']=coordinates",s)
        self.assertIn("slider.setTracking(True)",s)
        self.assertIn("slider.sliderReleased.connect",s)
        self.assertIn("slider.valueChanged.connect",s)
        self.assertIn('preview.custom_location(fl,coordinates',s)
        self.assertNotIn("pvinput.setText('H')",s)


class TemporaryGeometryTests(unittest.TestCase):
    def test_temporary_contours_without_shapes(self):
        path=PathMock((0,0,100,100))
        contour=O(path=path,nodes=[O(x=0,y=0,isOn=1),O(x=100,y=100,isOn=0)])
        layer=O(shapes=[],getContours=[contour])
        result,nodes=p.geometry(layer,Q,T,lambda _:None)
        self.assertEqual(result.rects,path.rects)
        self.assertEqual([n[2] for n in nodes[0][1]],[True,False])
    def test_resolved_composite_native_contours(self):
        path=PathMock((0,0,300,590)); layer=O(shapes=[],componentsCount=2,getContours=[O(path=path)],inkBox=path.boundingRect())
        result,_=p.geometry(layer,Q,T,lambda _:None)
        self.assertEqual(result.rects,path.rects)
        layer.inkBox=PathMock((0,0,300,700)).boundingRect()
        with self.assertRaises(ValueError): p.geometry(layer,Q,T,lambda _:None)
    def test_element_path_without_layer_contours(self):
        path=PathMock((0,0,100,100)); layer=O(shapes=[O(isComponent=False,closedPath=path)],getContours=[],inkBox=path.boundingRect())
        result,nodes=p.geometry(layer,Q,T,lambda _:None)
        self.assertEqual(result.rects,path.rects); self.assertIsNone(nodes)
    def test_path_points_are_bezier_controls(self):
        elements=[O(type=k,x=i,y=i) for i,k in enumerate([0,2,3,3,1])]
        nodes=p.path_points(O(elementCount=5,elementAt=lambda i:elements[i]))[0][1]
        self.assertEqual([n[2] for n in nodes],[True,False,False,True,True])
    def test_single_technical_details_action(self):
        src=(BASE/'VariableUI.py').read_text(encoding='utf-8')
        self.assertIn("technical=button('Technical details',dh",src)
        self.assertIn("ed.setPlainText(content)",src)
        self.assertNotIn("reveal=button('Technical details',cl)",src)

class HybridTests(unittest.TestCase):
    def fixture(self):
        class P(PathMock):
            def isEmpty(self): return not self.rects
        class Tx:
            def __init__(self,a=1,b=0,c=0,d=1,x=0,y=0): self.m11=a;self.m12=b;self.m21=c;self.m22=d;self.dx=x;self.dy=y
            def map(self,p):
                if isinstance(p,PathMock):
                    out=P();out.rects=[(x+self.dx,y+self.dy,w,h) for x,y,w,h in p.rects];return out
                return O(x=p.x+self.dx,y=p.y+self.dy)
        qt=O(QPainterPath=P,QTransform=Tx); core=O(Qt=T.Qt,QPointF=lambda x,y:O(x=x,y=y))
        axes=[dict(tag='wght',short='wt',design=(300,300,900))]
        empty=O(shapes=[],getContours=[],advanceWidth=0)
        def leaf(name,rect):
            node=O(x=rect[0],y=rect[1],isOn=True)
            l=O(shapes=[],getContours=[O(path=P(rect),nodes=[node],closed=True)],advanceWidth=550)
            return O(name=name,interpolateInstance=lambda *_:l,stored={})
        def comp(name,children):
            layers={}
            for i,m in enumerate(('Light','Black')):
                layers[m]=[O(shapes=[O(isComponent=True,shapeData=O(componentGlyph=n,componentLayer=m),transform=Tx(x=x+i*dx,y=y+i*dy)) for n,x,y,dx,dy in children],advanceWidth=500+i*100)]
            return O(name=name,interpolateInstance=lambda *_:empty,stored=layers)
        glyphs={'A':leaf('A',(0,0,300,500)),'acute':leaf('acute',(0,0,50,40)), 'Aacute':comp('Aacute',[('A',0,0,0,0),('acute',100,500,40,20)]),'nested':comp('nested',[('Aacute',10,20,0,0)])}
        pkg=O(masters=['Light','Black'],location=lambda m:Loc(300 if m=='Light' else 900),findName=glyphs.get)
        def resolve(name='Aacute',coordinate=600): return p.composite_preview(pkg,name,(coordinate,),axes,a.parse_location,Loc(coordinate),qt,core,lambda g:g.stored,lambda g:False,empty)
        return glyphs,resolve
    def test_interpolated_component_placement_width_and_nodes(self):
        _,resolve=self.fixture(); path,nodes,width=resolve()
        self.assertEqual(path.rects,[(0,0,300,500),(120,510,50,40)])
        self.assertEqual(width,550);self.assertEqual(nodes[1][1][0][:2],(120,510))
    def test_nested_components(self):
        _,resolve=self.fixture(); path,nodes,width=resolve('nested')
        self.assertEqual(path.rects,[(10,20,300,500),(130,530,50,40)])
        self.assertEqual(nodes[1][1][0][:2],(130,530))
    def test_exact_coordinate(self):
        _,resolve=self.fixture(); path,_,width=resolve(coordinate=900)
        self.assertEqual(path.rects[1],(140,520,50,40));self.assertEqual(width,600)
    def test_reject_inconsistent_component_order(self):
        g,resolve=self.fixture();g['Aacute'].stored['Black'][0].shapes.reverse()
        with self.assertRaisesRegex(ValueError,'order'): resolve()
    def test_reject_missing_master(self):
        g,resolve=self.fixture();del g['Aacute'].stored['Black']
        with self.assertRaisesRegex(ValueError,'Missing'): resolve()
    def test_reject_cycle(self):
        g,resolve=self.fixture()
        for group in g['Aacute'].stored.values():group[0].shapes[0].shapeData.componentGlyph='Aacute'
        with self.assertRaisesRegex(ValueError,'cycle'): resolve()
