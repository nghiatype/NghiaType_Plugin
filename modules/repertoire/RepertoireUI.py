# -*- coding: utf-8 -*-
"""Language Coverage workspace."""
import sys as _nt_locale_sys

def _nt_tr(text):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    if live is not None: return live.text(text)
    return _nt_locale_sys.__dict__.get('_nghiatype_ui_messages', {}).get(text, text) if isinstance(text, str) else text

def _nt_ui(obj, method, *args, **kwargs):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    return live.call(obj, method, *args, **kwargs) if live is not None else getattr(obj, method)(*args, **kwargs)

def _nt_new(factory, *args, **kwargs):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    return live.new(factory, *args, **kwargs) if live is not None else factory(*args, **kwargs)

import os, importlib.util, html
spec=importlib.util.spec_from_file_location('_nt_repertoire',os.path.join(os.path.dirname(__file__),'Repertoire.py'))
data=importlib.util.module_from_spec(spec); spec.loader.exec_module(data)
spec=importlib.util.spec_from_file_location('_nt_native_build',os.path.join(os.path.dirname(__file__),'NativeBuild.py'))
native_build=importlib.util.module_from_spec(spec); spec.loader.exec_module(native_build)

def coverage_order(points):
    return sorted(points, key=lambda cp: (1, cp.endswith('.case'), cp) if isinstance(cp,str) else (0, False, cp))

def sample_lines(parts, limit, ellipsis):
    """Wrap at a balanced word boundary at fixed scale, at most two lines."""
    def width(seq): return sum(max(0,p[1][1]) for p in seq)
    def trim(seq):
        while seq and seq[0][0]==' ': seq=seq[1:]
        while seq and seq[-1][0]==' ': seq=seq[:-1]
        return seq
    parts=trim(parts)
    if not parts: return [[]],False
    if width(parts)<=limit and len(parts)<=18: return [parts],False
    cuts=[i for i,p in enumerate(parts) if p[0]==' ' and 0<i<len(parts)-1]
    def pairs(indices):
        return [(trim(parts[:i]),trim(parts[i:])) for i in indices]
    options=[(a,b) for a,b in pairs(cuts) if a and b and width(a)<=limit and width(b)<=limit]
    if not options:
        options=[(a,b) for a,b in pairs(range(1,len(parts))) if a and b and width(a)<=limit and width(b)<=limit]
    if options:
        a,b=min(options,key=lambda ab:abs(width(ab[0])-width(ab[1])))
        return [a,b],False
    if width(parts)<=limit: return [parts],False
    # Exceptionally long samples: show a readable excerpt, never resize it.
    valid=[i for i in cuts if width(trim(parts[:i]))<=limit]
    if not valid: valid=[i for i in range(1,len(parts)+1) if width(parts[:i])<=limit]
    cut=max(valid) if valid else 1
    a=trim(parts[:cut]); b=trim(parts[cut:])
    if width(a)>limit: a=[]
    while b and width(b+[ellipsis])>limit: b=trim(b[:-1])
    if width([ellipsis])<=limit: b=b+[ellipsis]
    return [a,b],True

def create_tab(host, fontlab, QtCore, QtGui):
    Q=QtGui; T=QtCore.Qt; C=host.theme_colors; R=host.components.read_value
    page=Q.QWidget(); outer=Q.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
    state={'inventory':None,'master':'','selected':set(),'lang':'VI','coverage_picks':set(),'paths':{},'outline_errors':{},'reference_paths':{},'card_geometry':{},'font':None,'entries':{},'language_stats':{},'sample_key':None,'stacked_mode':'either'}
    q=R
    def outline(name):
        if name in state['paths']: return state['paths'][name]
        try:
            font=state['font']; raw=font[name]
            glyph=fontlab.flGlyph(raw,font)
            package=q(glyph,'package')
            if package is not None:
                try:
                    found=package.findName(name)
                    if found is not None and not q(found,'isNull',False): glyph=found
                except Exception: pass
            layer=data.glyph_engine.layer(glyph,state['master'])
            def collect(g,l,trail):
                if l is None or q(l,'isNull',False): raise ValueError('No drawing layer')
                path=Q.QPainterPath(); path.setFillRule(QtCore.Qt.WindingFill)
                components=list(q(l,'components',[]) or [])
                if components:
                    pkg=q(g,'package',package)
                    for comp in components:
                        # FL docs: flLayer.components is list(name, transform).
                        # Older bindings may expose records instead.
                        try:
                            if isinstance(comp,(str,bytes)) or len(comp)!=2: raise TypeError()
                            ident,transform=comp[0],comp[1]
                        except (TypeError,AttributeError,IndexError,KeyError):
                            ident=q(comp,'name_id',q(comp,'name',q(comp,'baseGlyph')))
                            transform=q(comp,'transform')
                        token=str(ident)
                        if ident is None or token in trail: raise ValueError('Unresolved or cyclic component: '+token)
                        child=None
                        if isinstance(ident,str):
                            try: child=pkg.findName(ident)
                            except Exception: pass
                            if child is None or q(child,'isNull',False):
                                try: child=fontlab.flGlyph(font[ident],font)
                                except Exception: pass
                        else:
                            try: child=pkg.findNameId(ident)
                            except Exception: pass
                        if child is None or q(child,'isNull',False): raise ValueError('Component not found: '+token)
                        child_layer=data.glyph_engine.layer(child,state['master'])
                        if child_layer is None or q(child_layer,'isNull',False): raise ValueError('Component master unavailable: '+token)
                        if transform is None: raise ValueError('Component transform unavailable: '+token)
                        path.addPath(transform.map(collect(child,child_layer,trail+(token,))))
                    for shape in list(q(l,'shapes',[]) or []):
                        if q(shape,'isComponent',False) or q(shape,'hasComponents',False) or q(shape,'isComposite',False): continue
                        for c in shape.getContours(): path.addPath(R(c,'path'))
                else:
                    for c in l.getContours(): path.addPath(R(c,'path'))
                    if q(path,'isEmpty',True):
                        for shape in list(q(l,'shapes',[]) or []):
                            if q(shape,'isComponent',False) or q(shape,'hasComponents',False): raise ValueError('Unresolved shape component')
                            cp=q(shape,'closedPath')
                            if cp is not None: path.addPath(cp)
                    if q(l,'hasComponents',False): raise ValueError('Component records unavailable')
                return path
            # The raw component tuple can omit the resolved attachment offset.
            # Read element ink bounds independently, then validate the union
            # against the live layer. Never modify artwork to obtain a preview.
            def rect(b):
                if b is None: return None
                vals=tuple(float(q(b,k,0)) for k in ('x','y','width','height'))
                return vals if vals[2]>0 and vals[3]>0 else None
            def bounds(p): return rect(q(p,'boundingRect'))
            def ink(obj): return rect(q(obj,'inkBox'))
            def tolerance(box): return max(2.0,0.003*max(box[2:]))
            def error(a,b): return max(abs(x-y) for x,y in zip(a,b))
            def path_union(paths):
                out=Q.QPainterPath(); out.setFillRule(T.WindingFill)
                for p in paths: out.addPath(p)
                return out
            def contours_path(obj):
                return path_union([q(c,'path') for c in (q(obj,'getContours',[]) or []) if q(c,'path') is not None])
            def placed_element(sh,depth=0):
                if depth>16: raise ValueError('Nested element depth exceeded')
                target=ink(sh)
                if target is None: raise ValueError('Element ink bounds unavailable')
                tx=q(sh,'transform'); candidates=[]
                children=list(q(sh,'includesList',[]) or [])
                if children:
                    try: candidates.append(path_union([placed_element(child,depth+1) for child in children]))
                    except Exception: pass
                cp=q(sh,'closedPath')
                if cp is not None and not q(cp,'isEmpty',True): candidates.append(cp)
                try:
                    cp=contours_path(sh)
                    if not q(cp,'isEmpty',True): candidates.append(cp)
                except Exception: pass
                if tx is not None:
                    candidates.extend([tx.map(p) for p in list(candidates)])
                candidates=[(p,bounds(p)) for p in candidates]
                candidates=[(p,bb) for p,bb in candidates if bb is not None]
                if not candidates: raise ValueError('Element path unavailable')
                exact=[(p,bb) for p,bb in candidates if error(bb,target)<=tolerance(target)]
                if exact: return min(exact,key=lambda pair:error(pair[1],target))[0]
                # Some FL8 bindings expose the element's unplaced path. A
                # translation is justified only when the ink dimensions agree.
                same_size=[(p,bb) for p,bb in candidates if max(abs(bb[i]-target[i]) for i in (2,3))<=tolerance(target)]
                if same_size:
                    p,bb=min(same_size,key=lambda pair:max(abs(pair[1][i]-target[i]) for i in (2,3)))
                    move=Q.QTransform(); move.translate(target[0]-bb[0],target[1]-bb[1]); return move.map(p)
                raise ValueError('Element bounds mismatch: ink=%s paths=%s'%(target,[bb for _,bb in candidates]))
            target=ink(layer)
            shapes=list(q(layer,'shapes',[]) or [])
            composite=bool(q(layer,'components',[]) or q(layer,'hasComponents',False) or any(q(sh,'isComponent',False) or q(sh,'hasComponents',False) or q(sh,'isComposite',False) for sh in shapes))
            path=None; problems=[]
            if shapes and target is not None:
                try:
                    candidate=path_union([placed_element(sh) for sh in shapes if ink(sh) is not None or q(sh,'haveData',False)])
                    bb=bounds(candidate)
                    if bb is None or error(bb,target)>tolerance(target): raise ValueError('Layer ink=%s; placed path=%s'%(target,bb))
                    path=candidate
                except Exception as exc: problems.append(str(exc))
            if path is None:
                # Native flattened contours may already be in layer coordinates.
                # For composites, do not trust the previous raw-component
                # reconstruction when its positions could not be verified.
                try:
                    candidate=contours_path(layer); bb=bounds(candidate)
                    if target is not None and bb is not None and error(bb,target)<=tolerance(target): path=candidate
                except Exception as exc: problems.append(str(exc))
            if path is None and name in ('space','uni00A0','nbspace') and not shapes:
                path=Q.QPainterPath()
            if path is None and not composite:
                path=collect(glyph,layer,(name,))
                bb=bounds(path)
                if target is not None and (bb is None or error(bb,target)>tolerance(target)):
                    raise ValueError('Outline bounds mismatch: ink=%s path=%s'%(target,bb))
            if path is None:
                raise ValueError('Composite placement unverified: ink=%s; %s'%(target,'; '.join(problems)))
            result=(path,float(q(layer,'advanceWidth',q(raw,'width',0))))
            if q(path,'isEmpty',True) and name not in ('space','uni00A0','nbspace'): raise ValueError('Empty outline')
            state.get('outline_errors',{}).pop(name,None)
            state['paths'][name]=result
            return result
        except Exception as exc:
            errors=state.setdefault('outline_errors',{})
            if name not in errors and name not in ('space','uni00A0','nbspace'):
                print('NghiaType Coverage outline %s [%s]: %s'%(name,state['master'],exc))
            errors[name]=str(exc)
            state['paths'][name]=None
            return None
    def preview_view(height):
        v=Q.QGraphicsView(); scene=Q.QGraphicsScene(v); v.setScene(scene)
        v.setRenderHint(Q.QPainter.Antialiasing,True); v.setFrameShape(Q.QFrame.NoFrame)
        v.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); v.setVerticalScrollBarPolicy(T.ScrollBarAlwaysOff)
        v.setFixedHeight(height); v.setMinimumWidth(0); v.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Fixed)
        v.setStyleSheet('background:transparent;border:0;'); return v
    def no_pen():
        p=Q.QPen(); p.setStyle(T.NoPen); return p
    def card_geometry(code, rows):
        # One font-unit scale and invisible baseline per language/master.
        # Use ALL entries, so Missing/Show all cannot change the scale.
        cache=state['card_geometry']
        if code in cache: return cache[code]
        cap=outline('H')
        cap_height=float(R(R(cap[0],'boundingRect'),'height',700)) if cap else 700.0
        cap_height=max(1.0,cap_height)
        high,low,wide=cap_height,0.0,1.0
        for cp,name,st in rows:
            if cp in data.SPACING: continue
            result=outline(name) if st=='Present' else (None if isinstance(cp,str) else reference_outline(chr(cp)))
            if result is None: continue
            b=R(result[0],'boundingRect'); y,w,h=[float(R(b,key,0)) for key in ('y','width','height')]
            if w<=0 or h<=0: continue
            high=max(high,y+h); low=min(low,y); wide=max(wide,w)
        k=min(36.0/cap_height,48.0/max(high-low,1.0),76.0/wide)
        baseline=(58.0-(high-low)*k)/2.0+high*k
        cache[code]=(k,baseline)
        return cache[code]
    def draw_card(v,name,cp=None,reference=False,geometry=None):
        scene=R(v,'scene'); scene.clear(); scene.setSceneRect(0,0,90,58)
        if cp in data.SPACING and not reference:
            return  # spacing glyph: intentionally no outline
        if reference and isinstance(cp,str):
            item=scene.addText('Not built'); item.setDefaultTextColor(Q.QColor(C['outline'])); item.setPos(12,14); return
        result=reference_outline(chr(cp)) if reference else outline(name)
        if result is None:
            item=scene.addText('Unavailable'); item.setDefaultTextColor(Q.QColor(C['outline'])); _nt_ui(v, 'setToolTip', state['outline_errors'].get(name,'')); return
        path,_=result; b=R(path,'boundingRect'); x,y,w,h=[float(R(b,key,0)) for key in ('x','y','width','height')]
        if w<=0 or h<=0: return
        k,baseline=geometry; tr=Q.QTransform(); tr.translate(45-(x+w/2)*k,baseline); tr.scale(k,-k)
        scene.addPath(tr.map(path),no_pen(),Q.QBrush(Q.QColor(C['primary'] if reference else C['onSurface']))); v.resetTransform(); v.centerOn(45,29)
    def reference_outline(ch):
        # Match the active font's cap height, not an unrelated UI pixel size.
        cache=state['reference_paths']
        if ch in cache: return cache[ch]
        f=Q.QFont(host.ui_font_family); f.setPixelSize(1000)
        fm=Q.QFontMetricsF(f); ref=Q.QPainterPath(); ref.addText(0,0,f,'H')
        rb=R(ref,'boundingRect'); rh=max(1,float(R(rb,'height',700)))
        cap=outline('H')
        target=float(R(R(cap[0],'boundingRect'),'height',700)) if cap else 700.0
        ratio=max(1,target)/rh
        path=Q.QPainterPath(); path.addText(0,0,f,ch)
        tr=Q.QTransform(); tr.scale(ratio,-ratio)
        try: advance=fm.horizontalAdvance(ch)
        except Exception: advance=fm.width(ch)
        result=tr.map(path),float(advance)*ratio
        cache[ch]=result
        return result
    def entry(cp,inv):
        cache=state['entries']
        exact=isinstance(cp,str) and state['stacked_mode']!='either'
        key=(cp,exact)
        if key not in cache: cache[key]=data.entry(cp,inv,exact=exact)
        return cache[key]
    def language_stats(code,points,inv):
        cache=state['language_stats']
        if code not in cache:
            statuses=[data.entry(cp,inv)[1] for cp in points]
            cache[code]=(statuses.count('Present'),statuses.count('Missing'),statuses.count('Unknown'))
        return cache[code]
    def draw_sample(v,text,inv):
        scene=R(v,'scene'); scene.clear()
        # Fixed logical canvas and cap-height scale for every language in this
        # master. Never shrink the type to fit a long alphabet or sentence.
        scene.setSceneRect(0,0,560,104)
        cap=outline('H')
        cap_height=float(R(R(cap[0],'boundingRect'),'height',700)) if cap else 700.0
        k=30.0/max(cap_height,1.0)
        limit=536.0/k
        def part(ch):
            name,st=entry(ord(ch),inv)
            result=outline(name) if st=='Present' else None
            fallback=result is None
            if fallback: result=reference_outline(ch)
            return (ch,result,fallback)
        original=text
        parts=[part(ch) for ch in ' '.join(text.split())]
        ellipsis=part('\u2026')
        lines,shortened=sample_lines(parts,limit,ellipsis)
        if '\n' in original:
            explicit=[[part(ch) for ch in line] for line in original.splitlines()]
            if len(explicit)==2 and all(sum(max(0,p[1][1]) for p in line)<=limit for line in explicit):
                lines,shortened=explicit,False
        # Center each line by its advance; one or two invisible baselines.
        baselines=(61.0,) if len(lines)==1 else (38.0,86.0)
        for line,baseline in zip(lines,baselines):
            x=(560-sum(max(0,p[1][1])*k for p in line))/2
            for ch,p,fallback in line:
                tr=Q.QTransform(); tr.translate(x,baseline); tr.scale(k,-k)
                scene.addPath(tr.map(p[0]),no_pen(),Q.QBrush(Q.QColor(C['warning'] if fallback else C['onSurface'])))
                x+=max(0,p[1])*k
        v.resetTransform(); v.fitInView(R(scene,'sceneRect'),T.KeepAspectRatio)
        hint='Active-master outlines; missing characters use the system UI font. No OpenType shaping or kerning.'
        if shortened: hint+='\nFull sample: '+original.replace('\n',' ')
        failed=[ch for ch in dict.fromkeys(original) if ch!='\n' and entry(ord(ch),inv)[1]=='Present' and entry(ord(ch),inv)[0] in state['outline_errors']]
        if failed: hint+='\nOutline placement unavailable for: '+', '.join(failed)+'; shown in reference font. See Output for details.'
        _nt_ui(v, 'setToolTip', hint)

    def draw_mark_sample(v,points,inv):
        # Nonspacing marks have no advance: place each ink box in its own cell.
        scene=R(v,'scene'); scene.clear(); scene.setSceneRect(0,0,560,104)
        cap=outline('H'); cap_height=float(R(R(cap[0],'boundingRect'),'height',700)) if cap else 700.0
        k=30.0/max(cap_height,1.0)
        for i,cp in enumerate(coverage_order(points)[:24]):
            name,st=entry(cp,inv); result=outline(name) if st=='Present' else None
            fallback=result is None
            if fallback and isinstance(cp,str): continue
            if fallback: result=reference_outline(chr(cp))
            path,_=result; b=R(path,'boundingRect')
            x,y,w,h=[float(R(b,key,0)) for key in ('x','y','width','height')]
            if w<=0 or h<=0: continue
            scale=min(k,38.0/w,38.0/h); cx=25+(i%12)*46; cy=26+(i//12)*52
            tr=Q.QTransform(); tr.translate(cx-(x+w/2)*scale,cy+(y+h/2)*scale); tr.scale(scale,-scale)
            scene.addPath(tr.map(path),no_pen(),Q.QBrush(Q.QColor(C['warning'] if fallback else C['onSurface'])))
        v.resetTransform(); v.fitInView(R(scene,'sceneRect'),T.KeepAspectRatio)
        _nt_ui(v, 'setToolTip', _nt_tr('Stacked marks: actual active-master artwork only; empty positions are not built.') if any(isinstance(cp,str) for cp in points) else _nt_tr('First 24 nonspacing marks; individually centered for preview only. Missing marks use the system UI font.'))

    def safe_preview(view, renderer, *args):
        # A preview failure must never invalidate an otherwise valid scan.
        try:
            renderer(view, *args)
        except Exception as exc:
            _nt_ui(view, 'setToolTip', str(exc))
            try:
                scene=R(view,'scene'); scene.clear()
                item=scene.addText('Outline unavailable')
                item.setDefaultTextColor(Q.QColor(C['outline']))
            except Exception:
                pass
            print('NghiaType Coverage preview:', exc)

    def label(text,size=13,bold=False,color=None):
        w=_nt_new(Q.QLabel, text); w.setFont(host.theme.native_font(Q,host.ui_font_family,size,bold)); w.setStyleSheet('color:%s;background:transparent;border:0;'% (color or C['onSurface'])); return w
    def btn(text,callback,primary=False):
        w=_nt_new(Q.QPushButton, text); host.components.button_style(w,C,primary); w.setMinimumHeight(host.components.ACTION); w.clicked.connect(callback); return w
    def frame(layout):
        w=Q.QFrame(); w.setStyleSheet('QFrame#repertoirePanel{background:%s;border:1px solid %s;border-radius:14px;}'%(C['surfaceContainerLowest'],C['outlineVariant'])); w.setObjectName('repertoirePanel'); l=Q.QVBoxLayout(w); l.setContentsMargins(12,10,12,10); l.setSpacing(8); return w,l
    def tree(headers):
        w=Q.QTreeWidget(); w.setColumnCount(len(headers)); _nt_ui(w, 'setHeaderLabels', headers); w.setRootIsDecorated(False); w.setAlternatingRowColors(True); w.setFont(host.theme.native_font(Q,host.ui_font_family,13)); w.setStyleSheet('QTreeWidget{border:0;background:%s;alternate-background-color:%s;} QTreeWidget::item{padding:4px 7px;} QHeaderView::section{background:%s;border:0;border-bottom:1px solid %s;padding:7px;}'%(C['surfaceContainerLowest'],C['surfaceContainerLow'],C['surfaceContainerLow'],C['outlineVariant'])); return w
    def row_size(item, cols):
        for i in range(cols): item.setSizeHint(i,QtCore.QSize(0,host.components.ROW))
    def scroll_grid(parent, columns):
        scroll=Q.QScrollArea(); scroll.setWidgetResizable(True); scroll.setMinimumWidth(0); scroll.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Expanding); scroll.setVerticalScrollBarPolicy(T.ScrollBarAlwaysOn); scroll.setStyleSheet('QScrollArea{border:0;background:transparent;}'); child=Q.QWidget(); child.setStyleSheet('background:transparent;'); grid=Q.QGridLayout(child); grid.setContentsMargins(0,0,0,0); grid.setSpacing(8); grid.setAlignment(T.AlignTop); scroll.setWidget(child); parent.addWidget(scroll,1)
        for i in range(columns): grid.setColumnStretch(i,1)
        return grid,scroll
    def clear_grid(grid):
        for row in range(int(R(grid,'rowCount',0))): grid.setRowStretch(row,0)
        while R(grid,'count',0):
            item=grid.takeAt(0); w=R(item,'widget')
            if w is not None: w.hide(); w.deleteLater()
    head=Q.QFrame(); head.setObjectName('nativeTopBand'); head.setFixedHeight(host.components.HEADER); hl=Q.QVBoxLayout(head); hl.setContentsMargins(16,8,16,8)
    hl.addWidget(label(_nt_tr('Language Coverage'),20,True,C['primary'])); hl.addWidget(label(_nt_tr('Inspect character coverage in the active master.'),12)); outer.addWidget(head)
    body=Q.QWidget(); layout=Q.QVBoxLayout(body); layout.setContentsMargins(12,12,12,12); layout.setSpacing(10); outer.addWidget(body,1)
    top=Q.QHBoxLayout(); layout.addLayout(top); notice=label(_nt_tr('Scan font to inspect the active master.'),12); notice.setWordWrap(True)
    script_buttons=[]; script_group=Q.QFrame(); script_group.setObjectName('coverageSegment'); script_layout=Q.QHBoxLayout(script_group); script_layout.setContentsMargins(0,0,0,0); script_layout.setSpacing(0); top.addWidget(script_group); top.addStretch(1)
    metrics=[]; metric_captions=[]
    for idx,caption in enumerate(('Languages','Complete')):
        box=Q.QFrame(); box.setObjectName('coverageMetric%d'%idx); ml=Q.QHBoxLayout(box); cap=label(caption,11); val=label('\u2014',15,True,C['onSurface']); ml.addWidget(cap); ml.addWidget(val); host.components.metric(box,ml,cap,val,host.theme,Q,host.ui_font_family); top.addWidget(box); metrics.append(val); metric_captions.append(cap)
    layout.addWidget(notice); notice.hide()
    def scan(*args):
        try:
            font=fontlab.CurrentFont()
            if font is None: raise RuntimeError('Open a font before Scan.')
            # Use the same host context reader as the sidebar via injected callback.
            context=host.repertoire_context(); master=context['master']; _, live_font, pkg=data.glyph_engine._font_context(); inv=data.scan(master,include_stacked=True)
            try: doc=data.document_id(live_font,pkg)
            except RuntimeError: doc=None
            state.update(inventory=inv,master=master,doc=doc,selected=set(),coverage_picks=set(),font=live_font,paths={},outline_errors={},reference_paths={},card_geometry={},entries={},language_stats={},sample_key=None)
            unknown=sum(data.entry(cp,inv)[1]=='Unknown' for cp in inv if isinstance(cp,int))
            _nt_ui(notice, 'setText', _nt_tr('%d layer checks unavailable')%unknown if unknown else ''); notice.setVisible(bool(unknown))
            summaries = ['%s: %d/%d ready'%(n,language_stats(code,pts,inv)[0],len(pts)) for code,(n,_,pts) in data.LANGUAGES.items()]
            host.record_event('Language Coverage','Scan','Review' if unknown else 'Completed','%d languages checked'%len(summaries),'\n'.join(summaries))
        except Exception as e:
            state.update(inventory=None,doc=None,selected=set(),entries={},language_stats={}); _nt_ui(notice, 'setText', 'Scan unavailable: '+str(e)); notice.show()
            host.record_event('Language Coverage','Scan','Failed',str(e))
        try:
            refresh()
        except Exception as exc:
            _nt_ui(notice, 'setText', ('Scan complete; display unavailable: ' if state['inventory'] is not None else 'Display unavailable: ')+str(exc)); notice.show()
            print('NghiaType Coverage display:', exc)
    def add_missing(points):
        if state.get('building'): return
        state['building']=True
        try:
            if state['inventory'] is None or not state.get('doc'):
                raise RuntimeError('Scan font first.')
            doc=state['doc']; master=state['master']
            def verify_context():
                ctx=data.glyph_engine._same_doc(doc)
                if str(R(ctx[2],'getLayerName','') or '') != master:
                    raise RuntimeError('Active master changed; Scan again.')
                return ctx
            verify_context()
            _,script,_=data.COVERAGE_PROFILES[state['lang']]
            hint=native_build.flag_hint(state['lang'],script)
            rows=[(entry(cp,state['inventory'])[0],None if isinstance(cp,str) else cp) for cp in coverage_order(points)]
            result=native_build.build_glyphs(rows,verify_context,data.encoding,R,data.glyph_engine,hint,
                                             auto=bool(R(auto_build,'isChecked',True)))
            try: host.refresh_context()
            except Exception as exc: print('NghiaType context refresh:',exc)
            scan()
            message=('%d new glyphs, %d Unicode assignments, %d built layers, %d editable blank layers, %d preserved, %d flags.' %
                     tuple(len(result[k]) for k in ('created','assigned','built','blank','kept','flags')))
            details=[message,'Masters: '+', '.join(result['masters'])]
            for k in ('built','blank','kept','skipped','errors','warnings'):
                details.extend('%s %s'%(k.upper(),line) for line in result[k])
            status='Review' if result['errors'] or result['skipped'] or (state['lang']==data.STACKED_PROFILE and result['warnings']) else 'Completed'
            host.record_event('Language Coverage','Native build',status,message,'\n'.join(details))
            print('NghiaType Native Build: '+ '\n'.join(details))
            if result['errors'] or result['skipped']:
                _nt_ui(notice, 'setText', _nt_tr('%d build issues; see Output or Reports & Logs.')%(len(result['errors'])+len(result['skipped']))); notice.show()
            elif state['lang']==data.STACKED_PROFILE and result['warnings']:
                _nt_ui(notice, 'setText', _nt_tr('Review stacked mark warnings in Output or Reports & Logs.')); notice.show()
        except Exception as exc:
            # A native call may have partially succeeded. Refresh rather than hide it.
            try:
                fl, live_font, pkg = verify_context()
                native_build.refresh_coverage_view(fl, live_font, pkg)
                host.refresh_context()
            except Exception as refresh_exc: print('NghiaType refresh:',refresh_exc)
            scan()
            host.record_event('Language Coverage','Native build','Review',str(exc))
            _nt_ui(notice, 'setText', 'Build interrupted: '+str(exc)); notice.show(); print('NghiaType Native Build:',exc)
        finally:
            state['building']=False
            count()
    scan_button=btn(_nt_tr('Scan font'),scan,True); setattr(host, '_repertoire_coverage_scan', scan_button); host.components.button_icon(scan_button,QtCore,Q,host.system_icon_font_family,'\uE895',C['onPrimary']); top.addWidget(scan_button)
    split=Q.QSplitter(T.Horizontal); split.setHandleWidth(host.components.WORKSPACE_GAP); layout.addWidget(split,1)
    left,ll=frame(layout); right,rl=frame(layout); split.addWidget(left); split.addWidget(right)
    # Keep the navigation rail stable when sample/card size hints change.
    left.setFixedWidth(310); right.setMinimumWidth(0)
    right.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Expanding)
    split.setChildrenCollapsible(False); split.setStretchFactor(0,0); split.setStretchFactor(1,1)
    split.setSizes([310,710])
    lefthead=Q.QFrame(); lefthead.setObjectName('coverageLeftHead'); lefthead.setStyleSheet('QFrame#coverageLeftHead{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(C['surfaceContainerLow'],C['outlineVariant'])); lh=Q.QHBoxLayout(lefthead); lh.setContentsMargins(10,10,10,10); lh.setSpacing(7); ll.setContentsMargins(0,0,0,8); ll.addWidget(lefthead); search=Q.QLineEdit(); _nt_ui(search, 'setPlaceholderText', _nt_tr('Search languages...')); search.setFixedHeight(host.components.ACTION); search.setStyleSheet('QLineEdit{background:%s;color:%s;border:1px solid %s;border-radius:8px;padding:0 10px;font-size:13px;}'%(C['surfaceContainerLowest'],C['onSurface'],C['outlineVariant'])); search.setMinimumWidth(0); search.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Fixed); lh.addWidget(search,1)
    group=Q.QComboBox(); _nt_ui(group, 'addItems', ['All Scripts','Latin','Cyrillic','Greek',data.MARK_LABEL]); host.components.prepare_combo_popup(group,QtCore,Q); group.setMinimumHeight(host.components.CONTROL); group.hide()
    for idx,txt in enumerate(['All Scripts','Latin','Cyrillic','Greek',data.MARK_LABEL]):
        b=btn(_nt_tr(txt),lambda *a,i=idx:group.setCurrentIndex(i)); b.setCheckable(True); b.setObjectName('coverageSegment%d'%idx); script_layout.addWidget(b); script_buttons.append(b)
    host.components.segment(script_group,script_layout,script_buttons,Q,host.theme,host.ui_font_family)
    only=_nt_new(Q.QPushButton, _nt_tr('Missing only')); only.setCheckable(True); only.setChecked(False); host.components.button_style(only,C,False,92); only.setFixedHeight(host.components.ACTION); lh.addWidget(only)
    def update_missing_button(*a):
        host.components.button_style(only,C,bool(R(only,'isChecked',False)),92)
        refresh()
    langs=Q.QListWidget(); ll.addWidget(langs,1); langs.setSpacing(6); langs.setUniformItemSizes(True); langs.setContentsMargins(8,8,8,8); langs.setMouseTracking(True)
    langs.setMinimumWidth(0); langs.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); langs.setVerticalScrollBarPolicy(T.ScrollBarAlwaysOn)
    langs.setStyleSheet('QListWidget{border:0;background:transparent;outline:0;} QListWidget::item{border:1px solid transparent;border-radius:9px;} QListWidget::item:selected{background:%s;border-color:%s;} QListWidget::item:hover:!selected{background:%s;border-color:%s;}'%(C['primaryContainer'],C['primary'],C['surfaceContainerLow'],C['outlineVariant']))
    language_tags={}
    styled_language={"code":None,"fresh":True}
    def pill(widget, fg, bg, border):
        host.components.status_pill(widget,QtCore,fg,bg,border)
    def restyle_language_list():
        current=langs.currentItem()
        current_code=str(current.data(T.UserRole)) if current is not None else ''
        previous=styled_language['code']
        fresh=styled_language['fresh']
        styled_language.update(code=current_code,fresh=False)
        for code,(tag,status,percent,tone) in language_tags.items():
            if not fresh and code not in (current_code,previous): continue
            active=code==current_code
            bg=C['surfaceContainerLowest'] if active else C['surfaceContainerHigh']
            border=C['outlineVariant'] if active else bg
            pill(tag,C['onPrimary'] if active else C['onSurfaceVariant'],C['primary'] if active else bg,C['primary'] if active else border)
            if tone == C['success']:
                fg,bg,border=host.components.status_pill_colors('success',C,active)
            elif tone == C['warning']:
                fg,bg,border=host.components.status_pill_colors('missing',C,active)
            else:
                fg=tone
            pill(status,fg,bg,border)
            pill(percent,fg,bg,border)

    righthead=Q.QFrame(); righthead.setObjectName('coverageRightHead'); righthead.setStyleSheet('QFrame#coverageRightHead{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(C['surfaceContainerLow'],C['outlineVariant'])); rh=Q.QVBoxLayout(righthead); rh.setContentsMargins(12,10,12,10); rh.setSpacing(4); rl.setContentsMargins(0,0,0,0); rl.addWidget(righthead); workspace=Q.QWidget(); wl=Q.QVBoxLayout(workspace); wl.setContentsMargins(12,10,12,8); wl.setSpacing(8); rl.addWidget(workspace,1); headrow=Q.QHBoxLayout(); rh.addLayout(headrow); title=label(_nt_tr('Vietnamese'),16,True,C['primary']); title.setWordWrap(True); title.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred); headrow.addWidget(title,1)
    detail=label('',12); detail.setWordWrap(True); detail.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred); rh.addWidget(detail); detail_state={'summary':'','scanned':False}
    # Use the shared Knowledge banner above the preview, as in Font Audit.
    mark_notice=Q.QFrame(); mark_notice.setObjectName('coverageMarkNotice'); mark_row=Q.QHBoxLayout(mark_notice)
    mark_icon=label('',19); mark_icon.setAlignment(T.AlignCenter); mark_row.addWidget(mark_icon,0,T.AlignVCenter)
    mark_text=Q.QVBoxLayout(); mark_row.addLayout(mark_text,1)
    mark_title=label(_nt_tr('Knowledge'),14,True,C['primary']); mark_note=label('',12,False,C['onSurfaceVariant'])
    mark_text.addWidget(mark_title); mark_text.addWidget(mark_note)
    host.components.banner(mark_notice,mark_row,mark_text,mark_icon,mark_title,mark_note,host.theme,Q,host.ui_font_family)
    host.components.label_icon(mark_icon,QtCore,Q,host.system_icon_font_family,'\uE82F',C['primary'],19,'i')
    wl.addWidget(mark_notice); mark_notice.hide()
    sampleframe=Q.QFrame(); sampleframe.setObjectName('coverageSample'); sampleframe.setStyleSheet('QFrame#coverageSample{background:%s;border:1px solid %s;border-radius:8px;}'%(C['surfaceContainerLow'],C['outlineVariant'])); samplelayout=Q.QVBoxLayout(sampleframe); samplelayout.setContentsMargins(12,9,12,9); sample=preview_view(112); samplelayout.addWidget(sample); wl.addWidget(sampleframe)
    viewmode={'missing':True}; filterrow=Q.QHBoxLayout(); headrow.addLayout(filterrow)
    def change_filter(flag): viewmode['missing']=flag; show_language()
    missing_btn=btn(_nt_tr('Missing'),lambda *a:change_filter(True)); all_btn=btn(_nt_tr('Show all'),lambda *a:change_filter(False)); filterrow.addWidget(missing_btn); filterrow.addWidget(all_btn)
    # Default coverage accepts either spelling; exact views allow optional
    # creation of the other spelling even when the logical design is present.
    stack_controls=Q.QFrame(); stack_controls.setObjectName('stackedNamingSegment')
    stack_layout=Q.QHBoxLayout(stack_controls); stack_buttons=[]
    def change_stacked_mode(mode):
        if mode!=state['stacked_mode']:
            state['stacked_mode']=mode
            state['coverage_picks'].difference_update(data.STACKED_INVENTORY_NAMES)
        show_language()
    stack_modes=('either','joined','underscore')
    for idx,(mode,caption) in enumerate(zip(stack_modes,('Either name','Without _','With _'))):
        b=btn(_nt_tr(caption),lambda *a,m=mode:change_stacked_mode(m)); b.setCheckable(True)
        b.setObjectName('stackedNaming%d'%idx); stack_layout.addWidget(b); stack_buttons.append(b)
    host.components.segment(stack_controls,stack_layout,stack_buttons,Q,host.theme,host.ui_font_family)
    _nt_ui(stack_controls,'setToolTip',_nt_tr('Either name counts both spellings toward coverage. Choose an exact naming style to build that spelling.'))
    wl.addWidget(stack_controls,0,T.AlignLeft); stack_controls.hide()
    grid,glyph_scroll=scroll_grid(wl,4); selected={}; visible_missing=set()
    footframe=Q.QFrame(); footframe.setObjectName('coverageFooter'); footframe.setStyleSheet('QFrame#coverageFooter{background:%s;border:0;border-top:1px solid %s;border-bottom-left-radius:13px;border-bottom-right-radius:13px;border-top-left-radius:0;border-top-right-radius:0;}'%(C['surfaceContainerLow'],C['outlineVariant'])); footer=Q.QHBoxLayout(footframe); footer.setContentsMargins(12,8,12,8); rl.addWidget(footframe); auto_build=_nt_new(Q.QCheckBox, 'AutoLayer'); auto_build.setChecked(True); _nt_ui(auto_build, 'setToolTip', _nt_tr('Build using AutoLayer. Newly built nonspacing marks turn off AutoLayer after verification.')); footer.addWidget(auto_build); footer.addStretch(1)
    def count(*a):
        n=len(state['coverage_picks'] & visible_missing); _nt_ui(detail, 'setText', detail_state['summary']+(' \u00b7 %d selected'%n if detail_state['scanned'] else '')); copy.setEnabled(bool(n)); add.setEnabled(bool(n) and bool(state.get('doc')) and not state.get('building')); all_button.setEnabled(bool(visible_missing)); _nt_ui(all_button, 'setText', _nt_tr('Clear selection') if visible_missing and visible_missing <= state['coverage_picks'] else _nt_tr('Select all missing'))
    def copy_glyphs(*a):
        points=coverage_order(state['coverage_picks'] & visible_missing)
        named=state['lang']==data.STACKED_PROFILE
        _nt_ui(Q.QApplication.clipboard(), 'setText', ' '.join(entry(cp,state['inventory'])[0] for cp in points) if named else ''.join(chr(cp) for cp in points)); _nt_ui(notice, 'setText', _nt_tr('Copied %d %s.')%(len(points),'glyph names' if named else 'characters')); notice.show()
    def toggle(cp, flag):
        if flag: state['coverage_picks'].add(cp)
        else: state['coverage_picks'].discard(cp)
        count()
    def all_missing(*a):
        flag=not visible_missing <= state['coverage_picks']
        for cp,w in selected.items(): w.setChecked(flag)
    all_button=btn(_nt_tr('Select all missing'),all_missing); footer.addWidget(all_button); copy=btn(_nt_tr('Copy characters'),copy_glyphs); footer.addWidget(copy); add=btn(_nt_tr('Build glyphs'),lambda *a:add_missing(state['coverage_picks'] & visible_missing),True); _nt_ui(add, 'setToolTip', _nt_tr('Build selected glyphs across all masters. Preserve existing artwork.')); footer.addWidget(add)
    def show_language(*a):
        nonlocal grid
        # Build on a detached widget; install only the completed grid.
        glyph_scroll.setUpdatesEnabled(False); workspace.setUpdatesEnabled(False)
        old_grid=grid
        child=Q.QWidget(); child.setStyleSheet('background:transparent;'); grid=Q.QGridLayout(child); grid.setContentsMargins(0,0,0,0); grid.setSpacing(8); grid.setAlignment(T.AlignTop)
        for column in range(4): grid.setColumnStretch(column,1)
        try:
            populate_language(*a)
            grid.activate()
            old_child=glyph_scroll.takeWidget()
            glyph_scroll.setWidget(child)
            if old_child is not None: old_child.deleteLater()
            bar=R(glyph_scroll,'verticalScrollBar')
            if bar is not None: bar.setValue(0)
        except Exception:
            if R(glyph_scroll,'widget') is not child:
                grid=old_grid; child.deleteLater()
            raise
        finally:
            workspace.setUpdatesEnabled(True); glyph_scroll.setUpdatesEnabled(True)
    def display_language_name(name,script):
        suffix=' ('+script+')'
        while name.endswith(suffix): name=name[:-len(suffix)].rstrip()
        return name
    def populate_language(*a):
        item=langs.currentItem()
        if item is not None: state['lang']=str(item.data(T.UserRole))
        code=state['lang']; name,script,points=data.COVERAGE_PROFILES[code]; _nt_ui(title, 'setText', name if code in data.MARK_PROFILES else display_language_name(name,script)+' ('+script+')'); inv=state['inventory']; selected.clear(); visible_missing.clear(); clear_grid(grid)
        stacked=code==data.STACKED_PROFILE
        stack_controls.setVisible(stacked)
        for mode,b in zip(stack_modes,stack_buttons): b.setChecked(mode==state['stacked_mode'])
        if stacked: points=data.stacked_points(state['stacked_mode'])
        display_key=(code,state['stacked_mode']) if stacked else code
        _nt_ui(copy, 'setText', _nt_tr('Copy glyph names') if code==data.STACKED_PROFILE else _nt_tr('Copy characters'))
        _nt_ui(mark_note, 'setText', _nt_tr('Before building: place t on brevecomb and circumflexcomb, and _t on tone marks (or use matching custom anchors) in every master. New marks keep components and turn off AutoLayer after a successful build.') if code==data.STACKED_PROFILE else _nt_tr('New nonspacing marks keep their artwork and turn off AutoLayer after a successful zero-width build.'))
        if code == 'VI':
            _nt_ui(mark_note, 'setText', _nt_tr('Prepare Ohorn/ohorn and Uhorn/uhorn with artwork and anchors in each target master before adding tone marks to them. Then Scan again.'))
        mark_notice.setVisible(code in data.MARK_PROFILES or code == 'VI')
        if inv is None: state['sample_key']=None; detail_state.update(summary='Scan font to check coverage.',scanned=False); R(sample,'scene').clear(); _nt_ui(missing_btn, 'setText', _nt_tr('Missing')); _nt_ui(all_btn, 'setText', _nt_tr('Show all')); count(); return
        if stacked:
            statuses=[entry(cp,inv)[1] for cp in points]
            good,unknown=statuses.count('Present'),statuses.count('Unknown')
        else: good,_,unknown=language_stats(code,points,inv)
        remaining=len(points)-good
        detail_state.update(summary='%d of %d glyphs ready%s'%(good,len(points),(' \u00b7 %d unknown'%unknown) if unknown else ''),scanned=True)
        text=data.SAMPLES.get(code)
        if text is None and code not in data.MARK_PROFILES:
            # Show representative letters, prioritising language-specific ones.
            letters=[chr(c) for c in sorted(points) if chr(c).isalpha()]
            extra=[ch for ch in letters if not ch.isascii()]
            common=[ch for ch in letters if ch.isascii()]
            chosen=(common[:max(0,24-len(extra[:16]))]+extra[:16]) if script=='Latin' else letters[:24]
            text=' '.join(chosen)
        text='Tr\u01b0\u1eddng \u1edf qu\u00ean s\u1ea1ch v\u00e0 \u0111\u1eb9p l\u1eafm\ndo b\u1ed1 x\u00e2y k\u0129' if code=='VI' else text
        if state.get('sample_key')!=display_key:
            if code in data.MARK_PROFILES: safe_preview(sample,draw_mark_sample,points,inv)
            else: safe_preview(sample,draw_sample,text,inv)
            state['sample_key']=display_key
        _nt_ui(missing_btn, 'setText', _nt_tr('Missing (%d)')%remaining); _nt_ui(all_btn, 'setText', _nt_tr('Show all (%d)')%len(points)); host.components.button_style(missing_btn,C,viewmode['missing']); host.components.button_style(all_btn,C,not viewmode['missing'])
        all_rows=[(cp,*entry(cp,inv)) for cp in coverage_order(points)]; visible_missing.update(cp for cp,_,st in all_rows if st in ('Missing','Empty')); rows=[r for r in all_rows if not viewmode['missing'] or r[2]!='Present']; geometry=card_geometry(display_key,all_rows) if rows else None
        if not rows:
            empty=Q.QWidget(); el=Q.QVBoxLayout(empty); el.setContentsMargins(12,40,12,40); icon=label('',20); host.components.label_icon(icon,QtCore,Q,host.system_icon_font_family,'\uE8FB',C['success'],24,'\u2713'); icon.setAlignment(T.AlignCenter); el.addWidget(icon); msg=label(name+' coverage complete',18,True,C['success']); msg.setAlignment(T.AlignCenter); msg.setWordWrap(True); el.addWidget(msg); msg=label(_nt_tr('All %d %s are populated in this master.')%(len(points),'glyphs' if code==data.STACKED_PROFILE else 'required characters'),13); msg.setWordWrap(True); msg.setAlignment(T.AlignCenter); el.addWidget(msg); grid.addWidget(empty,0,0,1,4)
        for i,(cp,gname,st) in enumerate(rows):
            card=Q.QFrame(); card.setObjectName('coverageCard'); card.setStyleSheet('QFrame#coverageCard{background:%s;border:1px solid %s;border-radius:8px;}'%(C['surfaceContainerLow'] if st=='Present' else C['surfaceContainerLowest'],C['outlineVariant'])); card.setFixedHeight(118); card.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Fixed); cl=Q.QVBoxLayout(card); cl.setContentsMargins(9,7,9,7); cl.setSpacing(4); r=Q.QHBoxLayout(); cl.addLayout(r); r.addWidget(label((_nt_tr('Unencoded') if isinstance(cp,str) else 'U+%04X'%cp),11,False,C['outline']),1)
            if st in ('Missing','Empty'):
                cb=_nt_new(Q.QCheckBox); cb.setChecked(cp in state['coverage_picks']); cb.toggled.connect(lambda flag,cp=cp:toggle(cp,flag)); r.addWidget(cb); selected[cp]=cb
            else:
                mark=label('',12); host.components.label_icon(mark,QtCore,Q,host.system_icon_font_family,'\uE73E' if st=='Present' else '\uE7BA',C['success'] if st=='Present' else C['error'],16,'\u2713' if st=='Present' else '!'); r.addWidget(mark)
            if st=='Present':
                ch=preview_view(58); safe_preview(ch,draw_card,gname,cp,False,geometry); cl.addWidget(ch,1)
            else:
                ch=preview_view(58); safe_preview(ch,draw_card,gname,cp,True,geometry); _nt_ui(ch, 'setToolTip', _nt_tr('Unencoded glyph; no reference character') if isinstance(cp,str) else _nt_tr('System UI font reference, not artwork in the active font')); cl.addWidget(ch,1)
            n=label(gname,12); _nt_ui(n, 'setToolTip', gname); n.setWordWrap(True); n.setMinimumWidth(0); n.setAlignment(T.AlignCenter); n.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred); cl.addWidget(n); grid.addWidget(card,i//4,i%4,T.AlignTop)
        count()
    row_info={}
    realized={}
    # Native items are cheap; only visible rows need their badge widgets.
    def realize_visible(*a):
        viewport=R(langs,'viewport')
        if viewport is None: return
        height=int(R(viewport,'height',0) or 0)
        if height<20: return
        first=langs.itemAt(QtCore.QPoint(8,4))
        if first is None:
            first=langs.itemAt(QtCore.QPoint(8,20))
        first_index=langs.row(first) if first is not None else 0
        total=int(R(langs,'count',0))
        wanted=set(range(max(0,first_index-2),min(total,first_index+height//42+5)))
        current=langs.currentItem()
        if current is not None: wanted.add(langs.row(current))
        for idx in list(realized):
            if idx not in wanted:
                item=langs.item(idx)
                if item is not None:
                    code=str(item.data(T.UserRole)); language_tags.pop(code,None); langs.removeItemWidget(item)
                    n,sc,st,pct,_,_=row_info[code]; _nt_ui(item, 'setText', n+'   '+sc+'   '+st+'   '+pct)
                realized.pop(idx,None)
        for idx in sorted(wanted):
            if idx in realized: continue
            item=langs.item(idx)
            if item is None: continue
            code=str(item.data(T.UserRole)); name,script,status_text,percent_text,tone,meta=row_info[code]
            row=Q.QWidget(); row.setAttribute(T.WA_TransparentForMouseEvents,True); row.setStyleSheet('background:transparent;border:0;'); lr=Q.QHBoxLayout(row); lr.setContentsMargins(7,5,7,5); lr.setSpacing(4); lr.setAlignment(T.AlignVCenter)
            nm=label(name,host.components.ROW_TEXT,False); nm.setMinimumWidth(0); nm.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred); lr.addWidget(nm,1)
            tag=label(script,11); lr.addWidget(tag)
            status=label(status_text,11,False,tone); lr.addWidget(status)
            percent=label(percent_text,11,False,tone); lr.addWidget(percent)
            for widget in (nm,tag,status,percent): _nt_ui(widget, 'setToolTip', meta)
            language_tags[code]=(tag,status,percent,tone); langs.setItemWidget(item,row); _nt_ui(item, 'setText', ''); realized[idx]=code
            styled_language['fresh']=True
        restyle_language_list()
    visible_timer=QtCore.QTimer(page); visible_timer.setSingleShot(True); visible_timer.timeout.connect(realize_visible)
    def schedule_visible(*a): visible_timer.start(25)
    def refresh(*a):
        visible_timer.stop()
        inv=state['inventory']; query=str(R(search,'text','')).lower(); group_name=str(R(group,'currentText','All Scripts')); langs.setUpdatesEnabled(False); langs.blockSignals(True)
        language_tags.clear(); realized.clear(); row_info.clear(); styled_language.update(code=None,fresh=True); langs.clear(); chosen=None; shown=complete=0
        try:
            for i,b in enumerate(script_buttons): b.setChecked(i==R(group,'currentIndex',0))
            only_missing=R(only,'isChecked',False)
            mark_mode=group_name==data.MARK_LABEL
            _nt_ui(metric_captions[0], 'setText', _nt_tr('Sets') if mark_mode else _nt_tr('Languages'))
            _nt_ui(search, 'setPlaceholderText', _nt_tr('Search mark sets...') if mark_mode else _nt_tr('Search languages...'))
            profiles=data.MARK_PROFILES if mark_mode else data.LANGUAGES
            for code,(name,script,points) in sorted(profiles.items(),key=lambda p:p[1][0]):
                if (not mark_mode and group_name!='All Scripts' and script!=group_name) or query not in (code+' '+name+' '+script).lower(): continue
                good,missing_count,unknown=language_stats(code,points,inv) if inv is not None else (0,0,0)
                remaining=len(points)-good
                if only_missing and inv is not None and not remaining: continue
                shown+=1; complete+=int(inv is not None and not remaining)
                tone=C['outline'] if inv is None or unknown else (C['success'] if not remaining else C['warning'])
                status_text=(_nt_tr('Not scanned') if inv is None else _nt_tr('Complete') if not remaining else _nt_tr('%d missing')%remaining if missing_count==remaining else _nt_tr('%d left')%remaining)
                percent_text='\u2014' if inv is None or unknown else '%d%%'%(100*good//len(points))
                meta=(_nt_tr('%d/%d populated \u00b7 %d missing \u00b7 %d need review')%(good,len(points),missing_count,remaining-missing_count)) if inv is not None else _nt_tr('Not scanned')
                name=display_language_name(name,script)
                meta=name+' \u00b7 '+script+' \u00b7 '+meta
                item=_nt_new(Q.QListWidgetItem, name+'   '+script+'   '+status_text+'   '+percent_text); item.setData(T.UserRole,code); item.setSizeHint(QtCore.QSize(0,42)); _nt_ui(item, 'setToolTip', meta); _nt_ui(langs, 'addItem', item)
                row_info[code]=(name,script,status_text,percent_text,tone,meta)
                if code==state['lang']: chosen=item
            _nt_ui(metrics[0], 'setText', str(shown)); _nt_ui(metrics[1], 'setText', str(complete) if inv is not None else "\u2014")
            chosen=chosen or langs.item(0)
            if chosen is not None: langs.setCurrentItem(chosen); langs.scrollToItem(chosen)
        finally:
            langs.blockSignals(False); langs.setUpdatesEnabled(True)
        if chosen is not None:
            show_language(); schedule_visible()
        else: stack_controls.hide(); state['sample_key']=None; _nt_ui(title, 'setText', _nt_tr('No matching mark sets') if group_name==data.MARK_LABEL else _nt_tr('No matching languages')); detail_state.update(summary='',scanned=False); R(sample,'scene').clear(); selected.clear(); visible_missing.clear(); clear_grid(grid); count()
    def on_language_changed(*a):
        show_language(); schedule_visible()
    search_timer=QtCore.QTimer(page); search_timer.setSingleShot(True); search_timer.timeout.connect(refresh)
    search.textChanged.connect(lambda *a:search_timer.start(120)); group.currentIndexChanged.connect(refresh); only.toggled.connect(update_missing_button); langs.currentItemChanged.connect(on_language_changed)
    bar=R(langs,'verticalScrollBar')
    if bar is not None: bar.valueChanged.connect(schedule_visible); bar.rangeChanged.connect(schedule_visible)
    def open_language(code):
        # Report links use the exact repertoire key, not a translated display name.
        if code not in data.LANGUAGES:
            _nt_ui(notice, 'setText', 'Language unavailable: '+str(code)); notice.show(); return
        search_timer.stop()
        for widget in (search,group,only): widget.blockSignals(True)
        try:
            search.clear(); group.setCurrentIndex(0); only.setChecked(False)
        finally:
            for widget in (search,group,only): widget.blockSignals(False)
        host.components.button_style(only,C,False,92)
        state['lang']=code
        viewmode['missing']=True
        # This is an explicit report-link action. Read the current font/master,
        # then refresh once; no glyph changes or Save.
        scan()
        schedule_visible()
    host._open_coverage_language=open_language
    refresh()
    return page
