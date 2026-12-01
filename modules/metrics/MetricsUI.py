# -*- coding: utf-8 -*-
"""Metrics & Anchors workspace; uses the native engine with scoped previews."""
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

import os, importlib.util
spec=importlib.util.spec_from_file_location('_nt_metrics_engine',os.path.join(os.path.dirname(__file__),'MetricsEngine.py'))
engine=importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)



def glyph_picker_keys(records, lookup):
    """Uppercase, lowercase, other; base letter before its variants."""
    import unicodedata as ud
    def valid(cp):
        return isinstance(cp,int) and not isinstance(cp,bool) and 0 <= cp <= 0x10ffff and not 0xd800 <= cp <= 0xdfff
    encoded = {name: sorted(cp for cp in cps if valid(cp)) for name,cps in records.items()}
    special = {'Æ':'A','æ':'a','Œ':'O','œ':'o','Ø':'O','ø':'o','Ł':'L','ł':'l','Đ':'D','đ':'d','Ð':'D','ð':'d','Þ':'T','þ':'t','ß':'s','ẞ':'S','ı':'i','ȷ':'j'}
    result = {}
    for name,cps in encoded.items():
        stem = name.split('.',1)[0]
        if name != stem and stem:
            base_cps = encoded.get(stem, [])
            if not base_cps:
                cp = lookup(stem)
                if valid(cp): base_cps = [cp]
            if base_cps and ud.category(chr(base_cps[0])) in ('Lu','Lt','Ll'): cps = base_cps
        if not cps: cps = encoded.get(stem, [])
        if not cps:
            cp = lookup(stem)
            if valid(cp): cps = [cp]
        ch = chr(cps[0]) if cps else ''
        cat = ud.category(ch) if ch else ''
        group = 0 if cat in ('Lu','Lt') else 1 if cat == 'Ll' else 2
        if group < 2:
            base = special.get(ch, ud.normalize('NFD',ch)[0]).casefold()
            # Latin first, then other scripts, preserving Unicode alphabet order.
            script = 0 if 'LATIN' in ud.name(ch,'') else 1 if 'GREEK' in ud.name(ch,'') else 2 if 'CYRILLIC' in ud.name(ch,'') else 3
            rank = 0 if ch.casefold() == base and name == stem else 1 if name == stem else 2
            result[name] = (group,script,base,rank,name.casefold(),name)
        else:
            rank = 0 if cat.startswith('L') else 1 if cat.startswith('N') else 2 if cat.startswith('P') else 3 if cat.startswith('S') else 4 if cat.startswith('M') else 5
            result[name] = (group,rank,'',0,name.casefold(),name)
    return result

def create_tab(host, fl, QtCore, Q):
    T=QtCore.Qt; C=host.theme_colors; R=host.components.read_value; comp=host.components
    page=Q.QWidget(); outer=Q.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
    state={'preview':None,'filling':False}; mode={'value':'Sidebearings'}; modes=('Sidebearings','Anchors')
    def label(text,size=13,bold=False,color=None):
        x=_nt_new(Q.QLabel, text); x.setFont(host.theme.native_font(Q,host.ui_font_family,size,bold)); x.setStyleSheet('color:%s;background:transparent;border:0;'%(color or C['onSurface'])); return x
    def button(text,fn,primary=False,icon=None):
        b=_nt_new(Q.QPushButton, text); comp.button_style(b,C,primary); b.setMinimumHeight(comp.ACTION); b.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); b.clicked.connect(fn)
        if icon: comp.button_icon(b,QtCore,Q,host.system_icon_font_family,icon,C['onPrimary'] if primary else C['primary'])
        comp.fit_button(b,Q,host.theme,host.ui_font_family,padding=38 if icon else 22)
        return b
    header=Q.QFrame(); header.setObjectName('nativeTopBand'); header.setFixedHeight(comp.HEADER); h=Q.QVBoxLayout(header); h.setContentsMargins(16,8,16,8); h.addWidget(label(_nt_tr('Metrics & Anchors'),20,True,C['primary'])); h.addWidget(label(_nt_tr('Copy spacing and anchors between related glyphs.'),12)); outer.addWidget(header)
    body=Q.QWidget(); v=Q.QVBoxLayout(body); v.setContentsMargins(12,12,12,12); v.setSpacing(10); outer.addWidget(body,1)
    toolbar=Q.QHBoxLayout(); toolbar.setSpacing(8); v.addLayout(toolbar); seg=Q.QFrame(); seg.setObjectName('metricsSegment'); sl=Q.QHBoxLayout(seg); toolbar.addWidget(seg); toolbar.addStretch(1)
    buttons=[]
    def choose(m):
        mode['value']=m
        for i,b in enumerate(buttons): b.setChecked(modes[i]==m)
        scope_row.setVisible(m=='Sidebearings'); update_anchor_choices(); invalidate()
    for i,txt in enumerate(modes):
        b=_nt_new(Q.QPushButton, _nt_tr('%02d  %s')%(i+1,_nt_tr(txt))); b.clicked.connect(lambda *a,m=txt:choose(m)); b.setObjectName('metricsSegment%d'%i); b.setCheckable(True); sl.addWidget(b); buttons.append(b)
    comp.segment(seg,sl,buttons,Q,host.theme,host.ui_font_family); buttons[0].setChecked(True)
    scan_btn=button(_nt_tr('Scan font'),lambda *a:scan(),True,'\uE895'); toolbar.addWidget(scan_btn); host._metrics_scan_button=scan_btn
    banner=Q.QFrame(); banner.setObjectName('metricsBanner'); br=Q.QHBoxLayout(banner); bi=label(''); bi.setAlignment(T.AlignCenter); br.addWidget(bi); bt=Q.QVBoxLayout(); br.addLayout(bt,1); title=label('',14,True,C['primary']); note=label('',12); bt.addWidget(title); bt.addWidget(note); comp.banner(banner,br,bt,bi,title,note,host.theme,Q,host.ui_font_family); v.addWidget(banner)
    def notify(heading,detail,tone='info'):
        _nt_ui(title, 'setText', heading); _nt_ui(note, 'setText', detail)
        icon,color,fallback={'info':('\uE946',C['primary'],'i'),'success':('\uE8FB',C['success'],'\u2713'),'warning':('\uE7BA',C['warning'],'!')}[tone]
        comp.label_icon(bi,QtCore,Q,host.system_icon_font_family,icon,color,19,fallback)
    split=Q.QHBoxLayout(); split.setSpacing(comp.WORKSPACE_GAP); v.addLayout(split,1)
    def panel(name):
        f=Q.QFrame(); f.setObjectName(name); f.setStyleSheet('QFrame#%s{background:%s;border:1px solid %s;border-radius:14px;}'%(name,C['surfaceContainerLowest'],C['outlineVariant'])); l=Q.QVBoxLayout(f); l.setContentsMargins(0,0,0,0); l.setSpacing(0); return f,l
    def band(parent,name,heading):
        f=Q.QFrame(); f.setObjectName(name); f.setStyleSheet('QFrame#%s{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(name,C['surfaceContainerLow'],C['outlineVariant'])); l=Q.QHBoxLayout(f); l.setContentsMargins(12,10,12,10); l.addWidget(label(heading,16,True,C['primary'])); l.addStretch(1); parent.addWidget(f); return l
    left,ll=panel('metricsSelection'); left.setFixedWidth(270); split.addWidget(left); right,rl=panel('metricsPreview'); split.addWidget(right,1)
    lh=band(ll,'metricsSelectionHead',_nt_tr('Glyph selection')); target_note=label(_nt_tr('0 targets'),12,False,C['onSurfaceVariant']); lh.addWidget(target_note); form=Q.QWidget(); flay=Q.QVBoxLayout(form); flay.setContentsMargins(12,12,12,12); flay.setSpacing(8); ll.addWidget(form,1)
    scope_row=Q.QWidget(); slay=Q.QVBoxLayout(scope_row); slay.setContentsMargins(0,0,0,0); slay.setSpacing(6); slay.addWidget(label(_nt_tr('Copy scope')))
    side_scope={'value':'Both'}; side_buttons=[]
    side_frame=Q.QFrame(); side_frame.setObjectName('metricsSideScope'); side_frame.setFixedHeight(comp.CONTROL)
    side_frame.setStyleSheet('QFrame#metricsSideScope{background:%s;border:1px solid %s;border-radius:8px;}'%(C['surfaceContainerLowest'],C['outlineVariant']))
    side_layout=Q.QHBoxLayout(side_frame); side_layout.setContentsMargins(0,0,0,0); side_layout.setSpacing(0)
    def choose_scope(value):
        changed=side_scope['value']!=value; side_scope['value']=value
        for key,b in side_buttons: b.setChecked(key==value)
        if changed: invalidate()
    for i,(key,caption) in enumerate((('Both','LSB && RSB'),('LSB','LSB only'),('RSB','RSB only'))):
        b=_nt_new(Q.QPushButton, _nt_tr(caption)); name='metricsSideScope%d'%i; b.setObjectName(name); b.setCheckable(True); b.setChecked(key=='Both')
        b.setFont(host.theme.native_font(Q,host.ui_font_family,12,False)); b.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Expanding); b.setMinimumWidth(0); b.setMinimumHeight(0); b.setMaximumHeight(16777215)
        radius=('border-top-left-radius:7px;border-bottom-left-radius:7px;' if i==0 else '')+('border-top-right-radius:7px;border-bottom-right-radius:7px;' if i==2 else '')
        edge='border-right:1px solid %s;'%C['outlineVariant'] if i<2 else ''; sel='QPushButton#'+name
        b.setStyleSheet(sel+'{background:%s;color:%s;border:0;border-radius:0;%s%spadding:0 2px;font-size:12px;font-weight:normal;}'%(C['surfaceContainerLowest'],C['onSurfaceVariant'],radius,edge)+sel+':checked{background:%s;color:%s;}'%(C['primary'],C['onPrimary'])+sel+':hover:!checked{background:%s;}'%C['surfaceContainer'])
        b.clicked.connect(lambda *a,k=key:choose_scope(k)); side_layout.addWidget(b,1); side_buttons.append((key,b))
    slay.addWidget(side_frame); flay.addWidget(scope_row)
    anchor_row=Q.QWidget(); alay=Q.QVBoxLayout(anchor_row); alay.setContentsMargins(0,0,0,0); alay.setSpacing(6); alay.addWidget(label(_nt_tr('Anchor filter')))
    anchor_choices=Q.QGridLayout(); anchor_choices.setContentsMargins(0,0,0,0); anchor_choices.setSpacing(4); alay.addLayout(anchor_choices); flay.addWidget(anchor_row); anchor_row.hide()
    flay.addWidget(label(_nt_tr('Source glyph'))); sr=Q.QHBoxLayout(); flay.addLayout(sr); source=Q.QLineEdit(); _nt_ui(source, 'setPlaceholderText', 'e.g. A'); source.setFixedHeight(comp.ACTION); source.setStyleSheet('QLineEdit{border-radius:8px;padding:0 10px;font-size:13px;}'); sr.addWidget(source,1); sr.addWidget(button(_nt_tr('Current'),lambda *a:current_source()));
    anchor_state={'value':None,'names':(), 'buttons':[]}
    def choose_anchor(value):
        changed=anchor_state['value']!=value; anchor_state['value']=value
        for key,b in anchor_state['buttons']: b.setChecked(key==value)
        if changed: invalidate()
    tr=Q.QHBoxLayout(); flay.addLayout(tr); tr.addWidget(label(_nt_tr('Target glyphs'))); tr.addStretch(1); tr.addWidget(button(_nt_tr('Browse'),lambda *a:browse_targets()));
    targets=Q.QPlainTextEdit(); _nt_ui(targets, 'setPlaceholderText', 'Aacute Abreve A.sc'); targets.setMinimumHeight(100); flay.addWidget(targets,1)
    all_masters=_nt_new(Q.QCheckBox, _nt_tr('All masters')); flay.addWidget(all_masters)
    def current_source():
        try:
            font=fl.CurrentFont(); g=fl.CurrentGlyph()
            if font is None or g is None: raise ValueError('Select a glyph in FontLab first.')
            name=str(R(g,'name','') or '')
            if not name or name not in available_names(): raise ValueError('Current glyph is not available in the active font.')
            _nt_ui(source, 'setText', name)
        except Exception as exc: notify(_nt_tr('Source unavailable'),str(exc),'warning')
    def available_names(with_keys=False):
        font=fl.CurrentFont()
        if font is None: raise ValueError('Open a font first.')
        gs=R(font,'glyphs')
        if gs is None: raise ValueError('Cannot read glyph names.')
        if not with_keys:
            return sorted({str(R(g,'name','')) for g in gs if R(g,'name','')})
        records={}
        for g in gs:
            name=str(R(g,'name',''))
            if not name: continue
            cps=R(g,'unicodes',()) or ()
            try: cps=tuple(cps)
            except TypeError: cps=(cps,)
            records[name]=cps
        # Reuse the plugin's existing Latin/production-name catalog.
        try:
            path=os.path.join(os.path.dirname(os.path.dirname(__file__)),'GlyphLatin.py')
            glyph_spec=importlib.util.spec_from_file_location('_nt_metrics_glyph_latin',path)
            glyph_latin=importlib.util.module_from_spec(glyph_spec); glyph_spec.loader.exec_module(glyph_latin)
            lookup=glyph_latin.codepoint
        except Exception:
            lookup=lambda name: ord(name) if len(name)==1 else None
        keys=glyph_picker_keys(records,lookup)
        return sorted(records,key=keys.__getitem__),keys
    def browse_targets():
        try: names,sort_keys=available_names(True)
        except Exception as exc: notify(_nt_tr('Glyph list unavailable'),str(exc),'warning'); return
        src=str(R(source,'text','')).strip(); names=[n for n in names if n!=src]
        chosen=set(engine.names(str(R(targets,'toPlainText','')))) & set(names)
        dlg=Q.QDialog(page); _nt_ui(dlg, 'setWindowTitle', _nt_tr('Choose target glyphs')); comp.prepare_dialog(dlg,QtCore)
        dlg.setFixedSize(720,540)
        dl=Q.QVBoxLayout(dlg); dl.setContentsMargins(0,0,0,0); dl.setSpacing(0)
        head=Q.QFrame(); head.setObjectName('browseHead'); head.setStyleSheet('QFrame#browseHead{background:%s;border:0;border-bottom:1px solid %s;}'%(C['surfaceContainerLowest'],C['outlineVariant'])); hl=Q.QVBoxLayout(head); hl.setContentsMargins(14,12,14,12); hl.setSpacing(8)
        search=Q.QLineEdit(); _nt_ui(search, 'setPlaceholderText', _nt_tr('Search glyph names...')); search.setFixedHeight(comp.ACTION); search.setStyleSheet('QLineEdit{border-radius:8px;padding:0 10px;font-size:13px;}'); hl.addWidget(search,1)
        filter_row=Q.QHBoxLayout(); filter_row.setContentsMargins(0,0,0,0); filter_row.setSpacing(6); hl.addLayout(filter_row)
        case_state={'index':0}; case_buttons=[]
        def choose_case(index):
            case_state['index']=index
            for i,b in enumerate(case_buttons): b.setChecked(i==index)
            fill()
        for i,key in enumerate(('All','Uppercase','Lowercase','Other')):
            b=_nt_new(Q.QPushButton,_nt_tr(key)); b.setObjectName('browseCase%d'%i); b.setCheckable(True); b.setChecked(i==0); b.setFont(host.theme.native_font(Q,host.ui_font_family,12,False))
            selector='QPushButton#browseCase%d'%i
            b.setStyleSheet(selector+'{background:transparent;color:%s;border:0;border-radius:15px;padding:0 12px;font-size:12px;font-weight:normal;}'%C['onSurfaceVariant']+selector+':checked{background:%s;color:%s;}'%(C['surfaceContainerHigh'],C['onSurface'])+selector+':hover:!checked{background:%s;}'%C['surfaceContainerLow'])
            fm=Q.QFontMetrics(host.theme.native_font(Q,host.ui_font_family,12,False)); live=_nt_locale_sys.__dict__.get('_nghiatype_live_language'); captions=[str(_nt_tr(key))]
            if live is not None: captions.extend(str(live.render(['key',key],lang)) for lang in ('en','vi'))
            def width(text):
                try: return int(fm.horizontalAdvance(text))
                except Exception: return int(fm.width(text))
            b.setFixedSize(max(62,max(map(width,captions))+26),comp.CONTROL); b.setAutoDefault(False); b.clicked.connect(lambda *a,index=i:choose_case(index)); filter_row.addWidget(b); case_buttons.append(b)
        filter_row.addStretch(1); dl.addWidget(head)
        content=Q.QWidget(); cl=Q.QHBoxLayout(content); cl.setContentsMargins(0,0,0,0); cl.setSpacing(0); dl.addWidget(content,1)
        # Native wrapped list: only item records, not a QWidget for every glyph.
        # Match the reference's two separate rounded cards per row.
        grid=Q.QListWidget(); grid.setFixedWidth(470); grid.setViewMode(Q.QListView.ListMode); grid.setFlow(Q.QListView.LeftToRight); grid.setWrapping(True); grid.setResizeMode(Q.QListView.Adjust); grid.setMovement(Q.QListView.Static); grid.setGridSize(QtCore.QSize(218,42)); grid.setUniformItemSizes(True); grid.setSelectionMode(Q.QAbstractItemView.MultiSelection); grid.setEditTriggers(Q.QAbstractItemView.NoEditTriggers); grid.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); grid.setIconSize(QtCore.QSize(16,16)); grid.setFont(host.theme.native_font(Q,host.code_font_family,12,False)); grid.setSpacing(4)
        grid.setStyleSheet('QListWidget{background:%s;border:0;outline:0;padding:9px;} QListWidget::item{background:%s;color:%s;border:1px solid %s;border-radius:8px;padding:4px 7px;} QListWidget::item:hover{background:%s;border-color:%s;} QListWidget::item:selected{background:%s;color:%s;border:1px solid %s;} QListWidget::item:focus{outline:0;}'%(C['surfaceContainerLowest'],C['surfaceContainerLowest'],C['onSurface'],C['outlineVariant'],C['surfaceContainerLow'],C['outlineVariant'],C['primaryContainer'],C['onPrimaryContainer'],C['primary'])); cl.addWidget(grid)
        side=Q.QFrame(); side.setObjectName('browseSelected'); side.setStyleSheet('QFrame#browseSelected{background:%s;border:0;border-left:1px solid %s;}'%(C['surfaceContainerLow'],C['outlineVariant'])); sv=Q.QVBoxLayout(side); sv.setContentsMargins(10,12,10,10); sv.setSpacing(8); cl.addWidget(side,1)
        summary=label('',13,True,C['primary']); sv.addWidget(summary)
        selected=Q.QListWidget(); selected.setSelectionMode(Q.QAbstractItemView.NoSelection); selected.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); selected.setSpacing(3); selected.setStyleSheet('QListWidget{background:transparent;border:0;outline:0;} QListWidget::item{background:transparent;border:0;padding:0;}'); sv.addWidget(selected,1)
        footer=Q.QFrame(); footer.setObjectName('browseFooter'); footer.setStyleSheet('QFrame#browseFooter{background:%s;border:0;border-top:1px solid %s;}'%(C['surfaceContainerLow'],C['outlineVariant'])); actions=Q.QHBoxLayout(footer); actions.setContentsMargins(14,10,14,10); dl.addWidget(footer)
        actions.addWidget(button(_nt_tr('Clear'),lambda *a:clear())); actions.addStretch(1); actions.addWidget(button(_nt_tr('Cancel'),lambda *a:dlg.reject())); use=button(_nt_tr('Use selection (0)'),lambda *a:dlg.accept(),True); actions.addWidget(use)
        visible={}; selected_items={}
        icons={checked:comp.checkbox_icon(QtCore,Q,host.system_icon_font_family,C,checked,16) for checked in (False,True)}
        def paint(item,n):
            checked=n in chosen; ico=icons[checked]; item.setIcon(ico)
            _nt_ui(item, 'setText', ('\u2611 ' if checked else '\u2610 ')+n if R(ico,'isNull',True) else n)
        def update_summary():
            _nt_ui(summary, 'setText', _nt_tr('Selected (%d)')%len(chosen)); _nt_ui(use, 'setText', _nt_tr('Use selection (%d)')%len(chosen)); comp.fit_button(use,Q,host.theme,host.ui_font_family)
            selected.setUpdatesEnabled(False)
            try:
                for n in set(selected_items)-chosen:
                    it=selected_items.pop(n); selected.removeItemWidget(it); selected.takeItem(selected.row(it))
                ordered=sorted(chosen,key=sort_keys.__getitem__)
                for idx,n in enumerate(ordered):
                    if n in selected_items: continue
                    it=_nt_new(Q.QListWidgetItem); it.setSizeHint(QtCore.QSize(0,32)); selected.insertItem(idx,it); selected_items[n]=it
                    card=Q.QFrame(); card.setObjectName('browseSelectionCard'); card.setStyleSheet('QFrame#browseSelectionCard{background:%s;border:1px solid %s;border-radius:7px;}'%(C['surfaceContainerLowest'],C['outlineVariant'])); row=Q.QHBoxLayout(card); row.setContentsMargins(8,0,5,0); row.setSpacing(4)
                    name=label(n,12); name.setFont(host.theme.native_font(Q,host.code_font_family,12)); _nt_ui(name, 'setText', Q.QFontMetrics(R(name,'font')).elidedText(n,T.ElideRight,164)); name.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred); _nt_ui(name, 'setToolTip', n); row.addWidget(name,1)
                    x=_nt_new(Q.QPushButton, ''); x.setFixedSize(24,24); x.setStyleSheet('QPushButton{background:transparent;color:%s;border:0;border-radius:5px;padding:0;} QPushButton:hover{background:%s;}'%(C['primary'],C['surfaceContainer'])); comp.button_icon(x,QtCore,Q,host.system_icon_font_family,'\uE711',C['primary']) or _nt_ui(x, 'setText', '\u00d7'); x.setFixedSize(24,24); _nt_ui(x, 'setToolTip', 'Remove '+n); x.clicked.connect(lambda *a,key=n:remove(key)); row.addWidget(x); selected.setItemWidget(it,card)
            finally: selected.setUpdatesEnabled(True)
        def changed():
            # Keep selections outside the search filter. Clicks and keyboard
            # selection both update the same set, with no native edit state.
            selected_names={str(it.data(T.UserRole)) for it in grid.selectedItems()}
            delta=(chosen & set(visible)) ^ selected_names
            chosen.difference_update(visible); chosen.update(selected_names)
            for n in delta: paint(visible[n],n)
            update_summary()
        def fill(*a):
            term=str(R(search,'text','')).strip().lower(); case=case_state['index']; filtered=[n for n in names if term in n.lower() and (case==0 or sort_keys[n][0]==case-1)]
            grid.blockSignals(True); grid.setUpdatesEnabled(False); visible.clear()
            try:
                grid.clear()
                for n in filtered:
                    item=_nt_new(Q.QListWidgetItem); item.setData(T.UserRole,n); item.setSizeHint(QtCore.QSize(210,34)); _nt_ui(item, 'setToolTip', n); paint(item,n); _nt_ui(grid, 'addItem', item); item.setSelected(n in chosen); visible[n]=item
            finally: grid.setUpdatesEnabled(True); grid.blockSignals(False)
            update_summary()
        def remove(n):
            chosen.discard(n)
            if n in visible:
                grid.blockSignals(True); visible[n].setSelected(False); paint(visible[n],n); grid.blockSignals(False)
            update_summary()
        def clear(): chosen.clear(); fill()
        timer=QtCore.QTimer(dlg); timer.setSingleShot(True); timer.timeout.connect(fill)
        search.textChanged.connect(lambda *a:timer.start(100)); grid.itemSelectionChanged.connect(changed); fill()
        if (getattr(dlg,'exec_',None) or getattr(dlg,'exec'))()==1: targets.setPlainText(' '.join(sorted(chosen,key=sort_keys.__getitem__)))
    ph=band(rl,'metricsPreviewHead',_nt_tr('Preview')); ph.setSpacing(comp.SPACE); all_action=button(_nt_tr('All'),lambda *a:select_ready(True)); clear_action=button(_nt_tr('Clear'),lambda *a:select_ready(False)); ph.addWidget(all_action); ph.addWidget(clear_action); comp.selector_actions((all_action,clear_action),Q,host.theme,host.ui_font_family,C)
    table=Q.QTreeWidget(); table.setColumnCount(5); _nt_ui(table, 'setHeaderLabels', [_nt_tr('Target'),'Master',_nt_tr('Current'),_nt_tr('Proposed'),_nt_tr('Status')]); table.setColumnHidden(1,True); table.setRootIsDecorated(False); table.setAlternatingRowColors(True); table.setMinimumWidth(0); table.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); table.setStyleSheet('QTreeWidget{border:0;border-radius:0px;background:%s;alternate-background-color:%s;} QTreeWidget::item{padding:4px 6px;} QHeaderView{background:%s;border:0;border-radius:0px;} QHeaderView::section,QHeaderView::section:first,QHeaderView::section:last,QHeaderView::section:only-one{background:%s;border:0;border-radius:0px;border-bottom:1px solid %s;padding:7px;font-weight:normal;}'%(C['surfaceContainerLowest'],C['surfaceContainerLow'],C['surfaceContainerLow'],C['surfaceContainerLow'],C['outlineVariant'])); rl.addWidget(table,1)
    def size_columns():
        # Master is an internal row key, never a visible table column.
        table.setColumnHidden(1,True)
        header=R(table,'header')
        if header is None: return
        # Fixed logical-pixel columns: never let icon/text measurements steal
        # the Status space. Master is shown in the footer only.
        header.setStretchLastSection(True)
        header.setMinimumSectionSize(48)
        widths=(222,100,148,148,128)
        # Status keeps its fixed minimum and fills only the unused viewport tail.
        for i,width in enumerate(widths):
            try: header.setSectionResizeMode(i,Q.QHeaderView.Fixed)
            except Exception: header.setResizeMode(i,Q.QHeaderView.Fixed)
            if i!=1: table.setColumnWidth(i,width)
    table.setHorizontalScrollBarPolicy(T.ScrollBarAsNeeded)
    size_columns()
    report=Q.QPlainTextEdit(); report.setReadOnly(True); report.setMaximumHeight(120); report.hide(); rl.addWidget(report)
    footer=Q.QFrame(); footer.setObjectName('metricsFooter'); footer.setStyleSheet('QFrame#metricsFooter{background:%s;border:0;border-top:1px solid %s;border-bottom-left-radius:13px;border-bottom-right-radius:13px;border-top-left-radius:0;border-top-right-radius:0;}'%(C['surfaceContainerLow'],C['outlineVariant'])); foot=Q.QHBoxLayout(footer); foot.setContentsMargins(12,8,12,8); rl.addWidget(footer); scope=label(_nt_tr('Active master'),12); foot.addWidget(scope); picked=label(_nt_tr('0 selected'),12); foot.addWidget(picked); foot.addStretch(1); apply_btn=button(_nt_tr('Apply'),lambda *a:apply(),True,'\uE8FB'); apply_btn.setEnabled(False); foot.addWidget(apply_btn)
    def update_anchor_choices(*a):
        names=[]
        if mode['value']=='Anchors':
            try:
                m=host.repertoire_context()['master']; pkg,_=engine.context(fl,m)
                _,ly=engine.layer(pkg,str(R(source,'text','')).strip(),m)
                names=sorted(engine.anchors(ly))
            except Exception: pass
        names=tuple(names)
        # No filter needed for zero or one copyable anchor.
        show=mode['value']=='Anchors' and len(names)>1
        anchor_row.setVisible(show)
        if names==anchor_state['names']: return
        anchor_state['names']=names
        if not show or anchor_state['value'] not in names: anchor_state['value']=None
        while R(anchor_choices,'count',0):
            entry=anchor_choices.takeAt(0); widget=R(entry,'widget')
            if widget is not None: widget.hide(); widget.deleteLater()
        anchor_state['buttons']=[]
        if not show: return
        for i,key in enumerate((None,)+names):
            b=_nt_new(Q.QPushButton, _nt_tr('All anchors') if key is None else key); b.setCheckable(True); b.setChecked(anchor_state['value']==key)
            b.setFont(host.theme.native_font(Q,host.ui_font_family,12,False)); b.setMinimumHeight(comp.CONTROL); b.setMinimumWidth(0)
            b.setStyleSheet('QPushButton{background:%s;color:%s;border:1px solid %s;border-radius:6px;padding:4px;font-weight:normal;} QPushButton:checked{background:%s;color:%s;border-color:%s;} QPushButton:hover:!checked{background:%s;}'%(C['surfaceContainerLowest'],C['onSurfaceVariant'],C['outlineVariant'],C['primary'],C['onPrimary'],C['primary'],C['surfaceContainer']))
            b.clicked.connect(lambda *a,k=key:choose_anchor(k)); anchor_choices.addWidget(b,i//3,i%3); anchor_state['buttons'].append((key,b))
    def items():
        return [table.topLevelItem(i) for i in range(int(R(table,'topLevelItemCount',0)))]
    def selected_keys():
        return {(str(item.text(0)),str(item.text(1))) for item in items() if item.data(0,T.UserRole)=='Ready' and item.checkState(0)==T.Checked}
    def update_selected(*a):
        if state['filling']: return
        n=len(selected_keys()); _nt_ui(picked, 'setText', _nt_tr('%d selected')%n); _nt_ui(apply_btn, 'setText', _nt_tr('Apply (%d)')%n if n else _nt_tr('Apply')); comp.fit_button(apply_btn,Q,host.theme,host.ui_font_family,padding=38); apply_btn.setEnabled(bool(n and state['preview'] is not None))
    def select_ready(on):
        state['filling']=True
        try:
            for item in items():
                if item.data(0,T.UserRole)=='Ready': item.setCheckState(0,T.Checked if on else T.Unchecked)
        finally: state['filling']=False
        update_selected()
    def invalidate(*a):
        state['preview']=None; apply_btn.setEnabled(False); table.clear(); report.hide(); _nt_ui(target_note, 'setText', _nt_tr('%d targets')%len(engine.names(str(R(targets,'toPlainText',''))))); _nt_ui(scope, 'setText', _nt_tr('All masters') if R(all_masters,'isChecked',False) else _nt_tr('Active master')); size_columns(); update_selected(); notify(_nt_tr('Choose glyphs to scan'),_nt_tr('Choose one source and one or more targets, then Scan.'))
    def fmt(s,kind):
        if s is None: return '\u2014'
        if kind=='Anchors': return ', '.join(s['anchors']) or '\u2014'
        nums=s['metrics']; return ('%.1f / %.1f'%(nums[0],nums[1])) if kind=='Sidebearings' else '%.1f'%nums[2]
    def scan(*a):
        invalidate()
        try:
            m=host.repertoire_context()['master']; src=engine.names(str(R(source,'text',''))); dst=engine.names(str(R(targets,'toPlainText','')))
            if len(src)!=1: raise ValueError('Choose exactly one source glyph.')
            dst=[n for n in dst if n!=src[0]]
            if not dst: raise ValueError('Choose at least one different target glyph.')
            update_anchor_choices(); af=anchor_state['value'] if mode['value']=='Anchors' else None
            ss=side_scope['value']; p=engine.plan(fl,m,src[0],dst,mode['value'],bool(R(all_masters,'isChecked',False)),ss,af)
            _nt_ui(table, 'setHeaderLabels', [_nt_tr('Target'),'Master',_nt_tr('Current LSB / RSB'),_nt_tr('New LSB / RSB'),_nt_tr('Status')] if p['mode']=='Sidebearings' else [_nt_tr('Target'),'Master',_nt_tr('Current'),_nt_tr('Proposed'),_nt_tr('Status')])
            pending=0; skipped=0; auto_count=0; dynamic_count=0; state['filling']=True
            for row in p['rows']:
                item=_nt_new(Q.QTreeWidgetItem, table); kind=p['mode']; proposed=(', '.join(row['pending']) or '\u2014') if kind=='Anchors' else fmt(row['source'],kind)
                if kind=='Sidebearings' and row['before'] is not None:
                    a,b=row['source']['metrics'][:2]; x,y=row['before']['metrics'][:2]; proposed='%.1f / %.1f'%(x if ss=='RSB' else a,y if ss=='LSB' else b)
                status=row['status']; ready=bool(row['pending']); warn=status.startswith(('Skip:','Review:')); short='Skipped' if status.startswith('Skip:') else ('Review' if warn else ('Matching' if not ready else 'Ready'))
                for i,val in enumerate((row['target'],row['master'],fmt(row['before'],kind),proposed,short)): _nt_ui(item, 'setText', i,val); _nt_ui(item, 'setToolTip', i,status if i==4 else val); item.setSizeHint(i,QtCore.QSize(0,comp.ROW))
                if p['all']:
                    _nt_ui(item, 'setToolTip', 0,'%s [%s]'%(row['target'],row['master']))
                item.setData(0,T.UserRole,short)
                if ready:
                    item.setFlags(R(item,'flags')|T.ItemIsUserCheckable); item.setCheckState(0,T.Checked)
                try:
                    icon,tone,fallback=comp.preview_status_icon(QtCore,Q,host.system_icon_font_family,short,C)
                    item.setData(4,T.UserRole,short)
                    try: item.setData(4,T.AccessibleTextRole,short)
                    except Exception: pass
                    _nt_ui(item, 'setToolTip', 4,short+' \u2014 '+status)
                    if not R(icon,'isNull',True): item.setIcon(4,icon); _nt_ui(item, 'setText', 4,'')
                    else: _nt_ui(item, 'setText', 4,fallback); item.setForeground(4,Q.QBrush(Q.QColor(tone)))
                except Exception: pass
                pending+=ready; skipped+=warn
                if kind=='Anchors' and ready:
                    auto_count+=bool(row['before']['auto'])
                    dynamic_count+=any(engine.dynamic_anchor(row['source']['anchors'][n]) for n in row['pending'])
            size_columns()
            state['preview']=p; _nt_ui(scope, 'setText', _nt_tr('All masters') if p['all'] else m); state['filling']=False; update_selected()
            detail=(_nt_tr('%d layers to review or skip. Review the preview before Apply.')%skipped if skipped else (_nt_tr('Review the proposed values before Apply.') if pending else _nt_tr('Selected glyphs already match the source.')))
            if auto_count: detail=str(detail)+' '+str(_nt_tr('AutoLayer will be turned off on selected targets that need anchors.'))
            if dynamic_count: detail=str(detail)+' '+str(_nt_tr('Linked anchor positions are copied as coordinates.'))
            notify(_nt_tr('%d layers ready to update')%pending if pending else (_nt_tr('No updates available') if skipped else _nt_tr('Already up to date')),detail,'warning' if skipped else ('info' if pending else 'success'))
            host.record_event('Metrics & Anchors','Scan','Review' if skipped else 'Completed','%s: %d ready, %d to review'%(p['mode'],pending,skipped),'\n'.join('%s | %s | %s'%(r['target'],r['master'],r['status']) for r in p['rows']))
        except Exception as exc:
            state['filling']=False; state['preview']=None; table.clear(); update_selected(); host.record_event('Metrics & Anchors','Scan','Failed',str(exc)); notify(_nt_tr('Scan unavailable'),str(exc),'warning')
    def apply(*a):
        p=state['preview']
        chosen=selected_keys()
        if p is None or not chosen: return
        apply_btn.setEnabled(False); state['preview']=None
        try:
            results=engine.apply(fl,host.repertoire_context()['master'],p,chosen); passed=sum(x.endswith(' PASS') for x in results); failed=len(results)-passed
            table.clear(); update_selected(); report.setPlainText('\n'.join(results)); report.show(); print('NghiaType Metrics & Anchors\n'+'\n'.join(results)); notify(_nt_tr('%d verified \u00b7 %d to review')%(passed,failed),_nt_tr('Scan again to inspect the current values. No automatic Save.'),'warning' if failed else 'success')
            host.record_event('Metrics & Anchors','Apply','Review' if failed else 'Verified','%d verified; %d to review'%(passed,failed),'\n'.join(results))
        except Exception as exc:
            table.clear(); update_selected(); host.record_event('Metrics & Anchors','Apply','Review',str(exc)); notify(_nt_tr('Apply needs review'),str(exc),'warning')
    source.textChanged.connect(update_anchor_choices); source.textChanged.connect(invalidate); targets.textChanged.connect(invalidate); all_masters.toggled.connect(invalidate); table.itemChanged.connect(update_selected); invalidate()
    return page
