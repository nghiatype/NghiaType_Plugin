# -*- coding: utf-8 -*-
"""Standalone Variable Check workspace. No source writers."""
import importlib.util
import math
import os
import sys
import time


def tr(s):
    live=sys.__dict__.get('_nghiatype_live_language')
    if live is None or not isinstance(s,str): return s
    if hasattr(s,'expression'): return s
    key='variable.'+s
    if key in live.catalogs['en']['messages']: return live.text(key)
    return live.text(s)


def join_text(separator, values):
    # Preserve LiveText concat expressions rather than coercing to str.join.
    result=''
    for i,value in enumerate(values):
        result=result+(separator if i else '')+value
    return result


def tr_message(message):
    raw=str(message)
    for prefix in ('Component glyph not found: ', 'Empty component outline: ', 'Missing or ambiguous composite master: '):
        if raw.startswith(prefix): return tr(prefix)+raw[len(prefix):]
    prefix='No outline returned at this location.'
    if raw.startswith(prefix): return tr(prefix)+raw[len(prefix):]
    return tr(raw)


def ui(obj,method,*args):
    live=sys.__dict__.get('_nghiatype_live_language')
    return live.call(obj,method,*args) if live is not None else getattr(obj,method)(*args)


def new(factory,*args):
    live=sys.__dict__.get('_nghiatype_live_language')
    return live.new(factory,*args) if live is not None else factory(*args)


def preview_frame(bx,by,bw,bh,width,height,upm):
    """Use a common em scale and baseline, not each glyph's ink bounds.

    Reserve 1.25 em above and .35 em below the baseline for Latin marks
    and descenders. Exceptionally large artwork is reduced only to avoid
    clipping; ordinary glyph changes and interpolation keep the same scale.
    """
    sw=max(80.,float(width)); sh=max(80.,float(height))
    em=float(upm)
    if not math.isfinite(em) or em<=0: raise ValueError('Invalid UPM')
    above=1.25*em; below=.35*em
    nominal=min((sw-36.)/(1.6*em),(sh-36.)/(above+below))
    baseline=(sh-(above+below)*nominal)/2+above*nominal
    # Keep the baseline even for exceptional tall/wide outlines.
    limits=[nominal,(sw-36.)/bw]
    if by+bh>0: limits.append((baseline-18.)/(by+bh))
    if by<0: limits.append((sh-baseline-18.)/(-by))
    scale=min(limits)
    return sw,sh,scale,(sw-bw*scale)/2-bx*scale,baseline


def preview_upm(package, read):
    for value in (read(package,'upm'),read(read(package,'info'),'unitsPerEm')):
        try:
            v=float(value)
            if math.isfinite(v) and v>0: return v
        except (TypeError,ValueError,OverflowError): pass
    # Display-only fallback, never used to alter font metrics.
    return 1000.


def create_tab(host,fl,QtCore,Q):
    spec=importlib.util.spec_from_file_location('_nt_variable_master_audit',os.path.join(os.path.dirname(__file__),'MasterAudit.py'))
    engine=importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)
    spec=importlib.util.spec_from_file_location('_nt_variable_component_audit',os.path.join(os.path.dirname(__file__),'ComponentAudit.py'))
    component=importlib.util.module_from_spec(spec); spec.loader.exec_module(component)
    spec=importlib.util.spec_from_file_location('_nt_variable_summary',os.path.join(os.path.dirname(__file__),'AuditSummary.py'))
    grouping=importlib.util.module_from_spec(spec); spec.loader.exec_module(grouping)
    spec=importlib.util.spec_from_file_location('_nt_variable_interpolation',os.path.join(os.path.dirname(__file__),'InterpolationAudit.py'))
    interpolation=importlib.util.module_from_spec(spec); spec.loader.exec_module(interpolation)
    spec=importlib.util.spec_from_file_location('_nt_variable_midpoint',os.path.join(os.path.dirname(__file__),'MidpointAudit.py'))
    midpoint=importlib.util.module_from_spec(spec); spec.loader.exec_module(midpoint)
    spec=importlib.util.spec_from_file_location("_nt_variable_anchor",os.path.join(os.path.dirname(__file__),"AnchorAudit.py"))
    anchor=importlib.util.module_from_spec(spec); spec.loader.exec_module(anchor)
    spec=importlib.util.spec_from_file_location("_nt_variable_metric",os.path.join(os.path.dirname(__file__),"MetricAudit.py"))
    metric=importlib.util.module_from_spec(spec); spec.loader.exec_module(metric)
    spec=importlib.util.spec_from_file_location("_nt_variable_kerning",os.path.join(os.path.dirname(__file__),"KerningAudit.py"))
    kerning=importlib.util.module_from_spec(spec); spec.loader.exec_module(kerning)
    spec=importlib.util.spec_from_file_location('_nt_variable_axes',os.path.join(os.path.dirname(__file__),'AxisAudit.py'))
    axes=importlib.util.module_from_spec(spec); spec.loader.exec_module(axes)
    spec=importlib.util.spec_from_file_location('_nt_variable_views',os.path.join(os.path.dirname(__file__),'AuditViews.py'))
    views=importlib.util.module_from_spec(spec); spec.loader.exec_module(views)
    def load(name):
        sp=importlib.util.spec_from_file_location('_nt_variable_'+name,os.path.join(os.path.dirname(__file__),name+'.py'))
        mod=importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); return mod
    model=load('WorkspaceModel'); reporting=load('WorkspaceReport'); preview=load('GlyphPreview')
    engines=(engine,component,interpolation,midpoint,anchor,metric,kerning,axes)
    names=('Master layers','Components','Interpolation','Curve Smoothness','Anchors','Metrics','Kerning','Axes & Instances')
    audit_names=('Master Audit','Component Audit','Interpolation Audit','Curve Smoothness','Anchor Audit','Metrics Audit','Kerning Audit','Axis & Instance Audit')
    comp=host.components
    def colors(): return host.theme_colors
    def read(w,k,d=None): return comp.read_value(w,k,d)
    def text(w,s): ui(w,'setText',s)
    def button(s,layout,fn=None,primary=False,width=0):
        b=new(Q.QPushButton,tr(s)); comp.button_style(b,colors(),primary,width); b.setFixedHeight(comp.ACTION); layout.addWidget(b)
        if fn: b.clicked.connect(fn)
        return b
    class VariableCombo(Q.QComboBox):
        def wheelEvent(self,event):
            # Scroll the surrounding workspace, not the selected axis.
            event.ignore()
        # Same native chevron pattern as Feature Desk; no Windows combo frame.
        def showPopup(self):
            comp.prepare_combo_popup(self,QtCore,Q)
            Q.QComboBox.showPopup(self)
            comp.finish_combo_popup(self,QtCore,Q)
        def paintEvent(self,event):
            Q.QComboBox.paintEvent(self,event)
            painter=None
            try:
                painter=Q.QPainter(self); painter.setRenderHint(Q.QPainter.Antialiasing,True)
                cx=int(read(self,'width',0))-15; cy=int(read(self,'height',0))//2
                pen=Q.QPen(Q.QColor(colors()['onSurfaceVariant'] if read(self,'isEnabled',True) else colors()['outline'])); pen.setWidth(2); painter.setPen(pen)
                painter.drawLine(cx-4,cy-2,cx,cy+2); painter.drawLine(cx,cy+2,cx+4,cy-2)
            except Exception:
                pass
            finally:
                if painter is not None:
                    try: painter.end()
                    except Exception: pass
    def combo(layout,labels):
        w=VariableCombo(); w.setObjectName('variableCombo'); w.setFixedHeight(comp.ACTION)
        w.setStyleSheet(host.theme.master_components({'otCombo':['variableCombo']})+'\nQComboBox#variableCombo{padding-left:10px;padding-right:27px;}')
        w.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); comp.combo_popup(w,QtCore,Q,host.ui_font_family)
        for s in labels: ui(w,'addItem',tr(s))
        layout.addWidget(w); return w
    def check(layout,s,on):
        w=new(Q.QCheckBox,tr(s)); w.setChecked(on); layout.addWidget(w); return w
    def compact_segments(layout, captions, changed, name=None):
        f=Q.QFrame(); f.setObjectName(name or ('variableSegments'+str(len(captions))+'_'+captions[0].replace(' ','').replace('1D','Track'))); h=Q.QHBoxLayout(f); bs=[]
        for i,caption in enumerate(captions):
            b=new(Q.QPushButton,tr(caption)); b.setObjectName(str(read(f,'objectName',''))+str(i)); b.setCheckable(True); b.setAutoDefault(False); h.addWidget(b); bs.append(b)
            b.clicked.connect(lambda *a,i=i:changed(i))
        comp.segment(f,h,bs,Q,host.theme,host.ui_font_family)
        bs[0].setChecked(True); layout.addWidget(f); return f,bs
    def sync_segments(bs,i):
        for j,b in enumerate(bs): b.setChecked(i==j)
    def panel(factory=None):
        w=(factory or Q.QFrame)(); w.setObjectName('variablePanel'); c=colors()
        w.setStyleSheet('QFrame#variablePanel{background:%s;border:1px solid %s;border-radius:10px;}'%(c['surfaceContainerLowest'],c['outlineVariant']))
        l=Q.QVBoxLayout(w); l.setContentsMargins(10,8,10,8); l.setSpacing(6); return w,l
    def workspace_panel():
        w=Q.QFrame(); w.setObjectName('variableWorkspacePanel')
        w.setStyleSheet(host.theme.master_components({'otPanel':['variableWorkspacePanel']}))
        w.setMinimumWidth(0); w.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Expanding)
        l=Q.QVBoxLayout(w); l.setContentsMargins(1,1,1,1); l.setSpacing(0); return w,l
    def section(layout, vertical=False, footer=False):
        frame=Q.QFrame(); name='variableSectionFooter' if footer else 'variableSectionHead'; frame.setObjectName(name)
        frame.setStyleSheet(host.theme.master_components({'otFooter' if footer else 'otSectionHead':[name]}))
        h=Q.QVBoxLayout(frame) if vertical else Q.QHBoxLayout(frame)
        h.setContentsMargins(comp.PAGE,7 if footer else 8,comp.PAGE,7 if footer else 8); h.setSpacing(8); layout.addWidget(frame); return frame,h
    def search_style(w):
        c=colors(); w.setFont(host.theme.native_font(Q,host.ui_font_family,13,False))
        w.setStyleSheet('QLineEdit{background:%s;color:%s;border:1px solid %s;border-radius:8px;padding:0 10px;font-size:13px;} QLineEdit:focus{border-color:%s;}'%(c['surfaceContainerLowest'],c['onSurface'],c['outlineVariant'],c['primary']))
        w.setFixedHeight(comp.ACTION); w.setMinimumWidth(100); w.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed)
    def table(layout,labels,widths):
        t=Q.QTreeWidget(); t.setRootIsDecorated(False); t.setIndentation(0); t.setAlternatingRowColors(False); t.setUniformRowHeights(True); t.setColumnCount(len(labels)); ui(t,'setHeaderLabels',[tr(s) for s in labels]); c=colors()
        t.setFont(host.theme.native_font(Q,host.ui_font_family,comp.ROW_TEXT,False)); t.setFrameShape(Q.QFrame.NoFrame)
        t.setSelectionMode(Q.QAbstractItemView.SingleSelection); t.setSelectionBehavior(Q.QAbstractItemView.SelectRows); t.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        t.setStyleSheet('QTreeWidget{border:0;border-radius:0;background:%s;color:%s;outline:0;font-size:13px;} QTreeWidget::item{padding:0 7px;border-bottom:1px solid %s;} QTreeWidget::item:hover{background:%s;} QTreeWidget::item:selected,QTreeWidget::item:selected:!active{background:%s;color:%s;}'%(c['surfaceContainerLowest'],c['onSurface'],c['surfaceContainerHigh'],c['surfaceContainerLow'],c['primaryContainer'],c['onPrimaryContainer']))
        h=read(t,'header'); h.setDefaultAlignment(QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter)
        h.setStyleSheet('QHeaderView{background:%s;border:0;border-radius:0;} QHeaderView::section,QHeaderView::section:first,QHeaderView::section:last,QHeaderView::section:only-one{background:%s;color:%s;border:0;border-radius:0;border-top-left-radius:0;border-top-right-radius:0;border-bottom:1px solid %s;padding:7px 10px;font-size:11px;font-weight:600;}'%(c['surfaceContainerLow'],c['surfaceContainerLow'],c['onSurfaceVariant'],c['outlineVariant']))
        for i,w in enumerate(widths): t.setColumnWidth(i,w)
        layout.addWidget(t,1); return t
    def item(t,values,tips=None):
        x=Q.QTreeWidgetItem(); t.addTopLevelItem(x)
        for i,v in enumerate(values): ui(x,'setText',i,v if isinstance(v,str) else str(v)); ui(x,'setToolTip',i,(tips[i] if tips else v) if isinstance(tips[i] if tips else v,str) else str(tips[i] if tips else v)); x.setSizeHint(i,QtCore.QSize(0,comp.ROW))
        return x
    def small_label(s,pixels=12,bold=False,tone='onSurfaceVariant'):
        label=new(Q.QLabel,tr(s)); label.setWordWrap(True); label.setTextFormat(QtCore.Qt.PlainText)
        label.setFont(host.theme.native_font(Q,host.ui_font_family,pixels,bold)); label.setStyleSheet('QLabel{background:transparent;border:0;color:%s;font-size:%dpx;font-weight:%s;}'%(colors()[tone],pixels,'bold' if bold else 'normal')); return label
    def scroll(layout):
        s=Q.QScrollArea(); s.setWidgetResizable(True); s.setFrameShape(Q.QFrame.NoFrame); s.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); s.setStyleSheet('QScrollArea{background:%s;border:0;}'%colors()['surfaceContainerLowest']); layout.addWidget(s,1); return s
    page=Q.QWidget(); outer=Q.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
    header=Q.QFrame(); header.setObjectName('nativeTopBand'); header.setFixedHeight(comp.HEADER); hl=Q.QVBoxLayout(header); hl.setContentsMargins(16,8,16,8); hl.addWidget(host.heading('module.variable',20)); hl.addWidget(host.paragraph(tr('Check your font across masters before export.'))); outer.addWidget(header)
    body=Q.QWidget(); layout=Q.QVBoxLayout(body); layout.setContentsMargins(comp.PAGE,comp.PAGE,comp.PAGE,comp.PAGE); layout.setSpacing(8); outer.addWidget(body,1)
    state=dict(group=0,results={},reports={},index={},job=None,axis=0,coords=None,kind=None,locs=[],entries=[],unknown=0,shown={},busy=False)
    # Same joined, numbered navigation as Feature Desk and Metrics & Anchors.
    tabs=Q.QHBoxLayout(); tabs.setSpacing(8); layout.addLayout(tabs)
    seg=Q.QFrame(); seg.setObjectName('variableSegments'); seg_layout=Q.QHBoxLayout(seg); tabs.addWidget(seg)
    tabbuttons=[]
    for i,s in enumerate(('Compatibility','Consistency','Designspace')):
        b=new(Q.QPushButton,('%02d  '%(i+1))+tr(s)); b.setObjectName('variableSegment%d'%i); b.setCheckable(True); b.setAutoDefault(False)
        b.clicked.connect(lambda *a,i=i:switch(i)); seg_layout.addWidget(b); tabbuttons.append(b)
    comp.segment(seg,seg_layout,tabbuttons,Q,host.theme,host.ui_font_family)
    tabs.addStretch(1)
    fontspector=button('Fontspector',tabs,lambda *a:Q.QDesktopServices.openUrl(QtCore.QUrl('https://fonttools.github.io/fontspector/')))
    ui(fontspector,'setToolTip',tr('Export TTF/OTF, open Fontspector, drop the font and choose OpenType or Universal. Use Google Fonts for Google Fonts submissions.'))
    copy=button('Copy report',tabs,lambda *a:copy_report()); copy.setEnabled(False)
    scan_btn=button('Scan group',tabs,lambda *a:scan(),True); host._variable_scan_button=scan_btn
    cancel_btn=button('Cancel',tabs,lambda *a:cancel()); cancel_btn.hide()
    comp.button_icon(fontspector,QtCore,Q,host.system_icon_font_family,'\uE8A7',colors()['primary'])
    comp.button_icon(copy,QtCore,Q,host.system_icon_font_family,'\uE8C8',colors()['primary'])
    comp.button_icon(scan_btn,QtCore,Q,host.system_icon_font_family,'\uE895',colors()['onPrimary'])
    for b in (fontspector,copy,scan_btn,cancel_btn):
        b.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); b.setFixedHeight(comp.ACTION)
        comp.fit_button(b,Q,host.theme,host.ui_font_family,padding=38 if b is not cancel_btn else 22)
    # Reserve the same slot for both Scan captions and Cancel, including EN/VI.
    live=sys.__dict__.get('_nghiatype_live_language')
    fm=Q.QFontMetrics(host.theme.native_font(Q,host.ui_font_family,13,False))
    captions=[]
    for label in ('Scan group','Scan Axes','Cancel'):
        expression=tr(label); captions.append(str(expression))
        if live is not None and hasattr(expression,'expression'):
            captions.extend(str(live.render(expression.expression,lang)) for lang in ('en','vi'))
    def advance(s):
        try: return fm.horizontalAdvance(s)
        except Exception: return fm.width(s)
    action_width=max(int(read(scan_btn,'minimumWidth',0)),int(read(cancel_btn,'minimumWidth',0)),max(map(advance,captions))+38)
    scan_btn.setFixedWidth(action_width); cancel_btn.setFixedWidth(action_width)
    checks_widget=Q.QWidget(); checks_row=Q.QHBoxLayout(checks_widget); checks_row.setContentsMargins(0,0,0,0); checks_row.setSpacing(5); layout.addWidget(checks_widget)
    checks={}
    for i,s in model.SELECTOR_NAMES.items():
        w=new(Q.QPushButton,tr(s)); w.setCheckable(True); w.setChecked(i!=3); w.setAutoDefault(False); w.setFixedHeight(comp.CONTROL); w.setFont(host.theme.native_font(Q,host.ui_font_family,12,False)); c=colors(); w.setStyleSheet('QPushButton{background:%s;color:%s;border:1px solid %s;border-radius:14px;padding:3px 10px;font-size:12px;font-weight:normal;} QPushButton:checked{background:%s;color:%s;border-color:%s;} QPushButton:hover{border-color:%s;} QPushButton:disabled{color:%s;}'%(c['surfaceContainerLowest'],c['onSurfaceVariant'],c['outlineVariant'],c['primaryContainer'],c['onPrimaryContainer'],c['primary'],c['primary'],c['outline'])); checks_row.addWidget(w); checks[i]=w; w.toggled.connect(lambda *a:options_changed())
    checks_row.addStretch(1)
    options=Q.QWidget(); ol=Q.QHBoxLayout(options); ol.setContentsMargins(0,0,0,0); layout.addWidget(options)
    curve_pair_widget=Q.QWidget(); pair_l=Q.QHBoxLayout(curve_pair_widget); pair_l.setContentsMargins(0,0,0,0); ol.addWidget(curve_pair_widget,1)
    def pair_label(key):
        label=small_label(key,12); label.setWordWrap(False); label.setSizePolicy(Q.QSizePolicy.Minimum,Q.QSizePolicy.Fixed); pair_l.addWidget(label)
    # Pair controls share the action height; long Master names use combo tooltips.
    pair_label('Master A'); a_combo=combo(pair_l,()); pair_label('Master B'); b_combo=combo(pair_l,()); reload_pair=button('Refresh masters',pair_l,lambda *a:refresh_pair()); reload_pair.setFixedHeight(comp.ACTION)
    for control in (a_combo,b_combo):
        control.setMinimumWidth(110); control.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed); control.setSizeAdjustPolicy(Q.QComboBox.AdjustToMinimumContentsLengthWithIcon); control.setMinimumContentsLength(8); control.currentIndexChanged.connect(lambda *a,w=control:w.setToolTip(str(read(w,'currentText',''))))
    options.hide()
    summary=host.paragraph(tr('Scan font to inspect all masters.')); layout.addWidget(summary)
    progress=Q.QProgressBar(); progress.setTextVisible(False); progress.setFixedHeight(6); c=colors(); progress.setStyleSheet('QProgressBar{background:%s;border:0;border-radius:3px;}QProgressBar::chunk{background:%s;border-radius:3px;}'%(c['surfaceContainerHighest'],c['primary'])); progress.hide(); layout.addWidget(progress)
    try:
        pp=read(progress,'sizePolicy'); pp.setRetainSizeWhenHidden(True); progress.setSizePolicy(pp)
    except Exception: pass
    workspace=Q.QHBoxLayout(); workspace.setSpacing(8); layout.addLayout(workspace,1)
    left,ll=workspace_panel(); right,rl=workspace_panel(); workspace.addWidget(left,1); workspace.addWidget(right,1)
    filters_widget,filters=section(ll); filters_widget.setFixedHeight(comp.ACTION+16); filters_widget.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed)
    search=Q.QLineEdit(); ui(search,'setPlaceholderText',tr('Filter glyph…')); search_style(search); filters.addWidget(search,1)
    sev=Q.QComboBox(); [ui(sev,'addItem',tr(v)) for v in ('All','Review','Info')]; sev.hide()
    severity_bar,severity_buttons=compact_segments(filters,('All','Review','Info'),lambda i:set_severity(i),name='variableSeveritySegments')
    ui(severity_bar,'setToolTip',tr('Filter findings by status. Review items need attention; Info items are not confirmed errors.'))
    master_filter=combo(checks_row,('All masters',)); master_filter.setSizePolicy(Q.QSizePolicy.Fixed,Q.QSizePolicy.Fixed); master_filter.setSizeAdjustPolicy(Q.QComboBox.AdjustToMinimumContentsLengthWithIcon)
    def fit_master_filter(masters=()):
        label=tr('All masters'); captions=[str(label),'All Masters','Tất cả Master']
        live=sys.__dict__.get('_nghiatype_live_language')
        if live is not None and hasattr(label,'expression'):
            captions.extend(live.render(label.expression,code) for code in ('en','vi'))
        # Match the actual combo font, and reserve both arrow subcontrol and padding.
        fm=Q.QFontMetrics(host.theme.native_font(Q,host.ui_font_family,13,False))
        advance=getattr(fm,'horizontalAdvance',None) or fm.width
        master_filter.setFixedWidth(comp.text_control_width(captions+list(masters),advance,chrome=66,minimum=142))
    fit_master_filter(); master_filter.currentIndexChanged.connect(lambda *a:master_filter.setToolTip(str(read(master_filter,'currentText',''))))
    grid=table(ll,('Glyph / Class','Checks','Status'),(132,132,118)); host.configure_tree_columns(grid,(132,132,82),(0,1)); grid.setIconSize(QtCore.QSize(16,16)); grid.headerItem().setTextAlignment(2,QtCore.Qt.AlignCenter)
    empty=Q.QWidget(); el=Q.QVBoxLayout(empty); el.setContentsMargins(12,12,12,12); el.addStretch(1); empty_icon=small_label('',20,True,'success'); empty_icon.setAlignment(QtCore.Qt.AlignCenter); el.addWidget(empty_icon,0,QtCore.Qt.AlignHCenter); empty_title=small_label('',15,True,'onSurface'); empty_title.setAlignment(QtCore.Qt.AlignCenter); el.addWidget(empty_title); empty_note=small_label('',12); empty_note.setAlignment(QtCore.Qt.AlignCenter); el.addWidget(empty_note); el.addStretch(1); ll.addWidget(empty,1); empty.hide()
    footer=Q.QWidget(); footer.setFixedHeight(8); ll.addWidget(footer)
    details_head,dh=section(rl); details_head.setFixedHeight(comp.ACTION+16); dh.addWidget(small_label('Details',16,True,'primary')); dh.addStretch(1)

    technical=button('Technical details',dh,lambda *a:technical_dialog()); technical.setFixedHeight(comp.ACTION); technical.setEnabled(False)
    detail=scroll(rl); detail.setObjectName('variableDetailsScroll'); detail.setStyleSheet('QScrollArea#variableDetailsScroll{background:transparent;border:0;margin:0px 3px 7px 3px;}')
    axis_header,ar=section(ll)
    mapmode=Q.QCheckBox(); mapmode.hide(); view_bar,view_buttons=compact_segments(ar,('1D Tracks','2D Map'),lambda i:set_map_mode(i)); ar.addStretch(1); slice_only=button('Default slice only',ar); slice_only.setCheckable(True); slice_only.setChecked(False); slice_only.setFixedHeight(comp.ACTION); slice_only.setStyleSheet(read(slice_only,'styleSheet','')+'QPushButton:checked{background:%s;color:%s;border-color:%s;}'%(colors()['primaryContainer'],colors()['onPrimaryContainer'],colors()['primary']))
    rails=scroll(ll); axis_header.hide(); rails.hide()
    maptools=Q.QWidget(); mt=Q.QVBoxLayout(maptools); mt.setContentsMargins(14,10,14,4); mt.setSpacing(6); ll.addWidget(maptools)
    xy_frame=Q.QFrame(); xy_frame.setObjectName('variableMapControls'); xy_frame.setStyleSheet('QFrame#variableMapControls{background:%s;border:1px solid %s;border-radius:8px;}'%(colors()['surfaceContainerLow'],colors()['outlineVariant'])); mt.addWidget(xy_frame)
    xy=Q.QHBoxLayout(xy_frame); xy.setContentsMargins(8,6,8,6); xy.setSpacing(6); xy.addWidget(small_label('X',12,True)); mapx=combo(xy,()); xy.addWidget(small_label('Y',12,True)); mapy=combo(xy,()); maptools.hide()
    for w in (mapx,mapy): w.setMinimumWidth(100); w.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed); w.setSizeAdjustPolicy(Q.QComboBox.AdjustToMinimumContentsLengthWithIcon); w.setMinimumContentsLength(5); w.currentIndexChanged.connect(lambda *a,w=w:w.setToolTip(str(read(w,'currentText',''))))
    maparea=scroll(ll); maparea.hide(); legend_footer,legend_l=section(ll,footer=True); axis_legend=small_label('',11); legend_l.addWidget(axis_legend); legend_footer.hide()
    previewbox,pl=workspace_panel(); previewbox.hide()
    preview_head,pvh=section(pl,vertical=True); pvh.setSpacing(4)
    pvrow=Q.QHBoxLayout(); pvrow.setSpacing(comp.SPACE); pvh.addLayout(pvrow)
    pvinput=Q.QLineEdit(); ui(pvinput,'setPlaceholderText',tr('e.g. Á, Aacute, uni00C1')); search_style(pvinput); pvinput.setMinimumWidth(155); pvinput.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); pvinput.setStyleSheet(read(pvinput,'styleSheet','').replace('font-size:12px','font-size:13px')); pvrow.addWidget(pvinput,1)
    ui(pvinput,'setToolTip',tr('Enter one Unicode character, an existing glyph name, or a Unicode production name.'))
    pvoutline=button('Outline',pvrow); pvoutline.setCheckable(True); pvoutline.setChecked(False); pvoutline.setStyleSheet(read(pvoutline,'styleSheet','')+'QPushButton:checked{background:%s;color:%s;border-color:%s;}'%(colors()['primaryContainer'],colors()['onPrimaryContainer'],colors()['primary']))
    for control in (pvoutline,):
        control.setFixedHeight(comp.ACTION); control.setFont(host.theme.native_font(Q,host.ui_font_family,13,False)); control.setAutoDefault(False)
    ui(pvoutline,'setToolTip',tr('Toggle artwork and outline.'))
    pvview=Q.QGraphicsView(); pvscene=Q.QGraphicsScene(pvview); pvview.setScene(pvscene); pvview.setMinimumHeight(120); pvview.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Expanding); pvview.setFrameShape(Q.QFrame.NoFrame); pvview.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); pvview.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); pvview.setRenderHint(Q.QPainter.Antialiasing,True); pvview.setAlignment(QtCore.Qt.AlignLeft|QtCore.Qt.AlignTop); pl.addWidget(pvview,1)
    preview_footer,pf=section(pl,vertical=True,footer=True); pvnote=small_label('',11); pf.addWidget(pvnote); pvnote.hide(); pvchips=Q.QWidget(); pvchip_l=Q.QVBoxLayout(pvchips); pvchip_l.setContentsMargins(0,0,0,0); pvchip_l.setSpacing(5); pf.addWidget(pvchips); pvchips.hide(); preview_footer.hide()

    location_card,location_layout=workspace_panel(); rl.addWidget(location_card,0); location_card.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Fixed); location_card.hide(); locbar,lb=section(location_layout); locsearch=Q.QLineEdit(); ui(locsearch,'setPlaceholderText',tr('Find location')); search_style(locsearch); lb.addWidget(locsearch,1); loctype=Q.QComboBox(); [ui(loctype,'addItem',tr(v)) for v in ('All','Master','Instance')]; loctype.hide(); location_type_bar,location_type_buttons=compact_segments(lb,('All','Master','Instance'),lambda i:set_location_type(i)); clearcoord=button('Clear',legend_l,lambda *a:clear_axis_filter()); clearcoord.setFixedHeight(comp.CONTROL); clearcoord.hide(); locbar.hide()
    locations=table(location_layout,('Location','Type','Coordinate'),(155,92,94)); locations.hide(); host.configure_tree_columns(locations,(155,92,94),(0,)); read(locations,'header').setFixedHeight(comp.ROW); locations.setFixedHeight(4*comp.ROW); locations.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed); locations.setVerticalScrollMode(Q.QAbstractItemView.ScrollPerItem); locations.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
    # Keep the native viewport above the curved bottom edge of the panel.
    location_cap=Q.QWidget(); location_cap.setFixedHeight(9); location_layout.addWidget(location_cap)
    axisissues=Q.QPushButton(); axisissues.setCheckable(True); axisissues.setToolTip(tr('Axis findings')); comp.button_style(axisissues,colors(),False,30); axisissues.setFixedSize(34,comp.ACTION); comp.button_icon(axisissues,QtCore,Q,host.system_icon_font_family,'\uE7BA',colors()['primary'],15); axisissues.setStyleSheet(read(axisissues,'styleSheet','')+'QPushButton:checked{background:%s;border-color:%s;}'%(colors()['primaryContainer'],colors()['primary'])); ar.addWidget(axisissues); axisissues.hide()
    rl.addWidget(previewbox,1)
    ll.removeWidget(footer); ll.addWidget(footer)
    layout.removeWidget(summary); layout.removeWidget(progress)
    banner=Q.QFrame(); banner.setObjectName('variableBanner'); br=Q.QHBoxLayout(banner); bi=small_label(''); bi.setAlignment(QtCore.Qt.AlignCenter); br.addWidget(bi); bt=Q.QVBoxLayout(); br.addLayout(bt,1); notice_title=small_label('Variable Check',14,True,'primary'); bt.addWidget(notice_title); bt.addWidget(summary); bt.addWidget(progress); comp.banner(banner,br,bt,bi,notice_title,summary,host.theme,Q,host.ui_font_family); layout.insertWidget(3,banner)
    def notify(title, message, tone='info'):
        text(notice_title,tr(title)); text(summary,message)
        icon,col,fallback={'info':('\uE946','primary','i'),'success':('\uE8FB','success','✓'),'warning':('\uE7BA','warning','!')}[tone]; comp.label_icon(bi,QtCore,Q,host.system_icon_font_family,icon,colors()[col],19,fallback)
    def set_severity(i):
        sev.setCurrentIndex(i); sync_segments(severity_buttons,i)
    def set_map_mode(i):
        if i==1 and not bool(read(mapmode,'isEnabled',False)): sync_segments(view_buttons,0); return
        mapmode.setChecked(i==1); sync_segments(view_buttons,i)
    def set_location_type(i):
        loctype.setCurrentIndex(i); sync_segments(location_type_buttons,i)

    timer=QtCore.QTimer(page); timer.setSingleShot(True)
    preview_timer=QtCore.QTimer(page); preview_timer.setSingleShot(True)
    def checked(i): return bool(read(checks[i],'isChecked',False))
    def active(): return model.selected_engines(state['group'],{i for i in checks if checked(i)})
    def options_changed(*args):
        if state['busy']: return
        g=state['group'];
        for i,w in checks.items():
            if checked(i): comp.button_icon(w,QtCore,Q,host.system_icon_font_family,'\uE73E',colors()['onPrimaryContainer'],13)
            else: w.setIcon(Q.QIcon())
        curve_pair_widget.setVisible(g==0 and checked(3)); options.setVisible(g==0 and checked(3))
        if g==0 and checked(3) and not read(a_combo,'count',0): refresh_pair()
        if g!=2:
            fill(); update_summary()
    def update_summary():
        if not state['results'] or state['group']==2: return
        selected=set(active()); complete,review,info=model.scan_status(state['index'],selected,state['results']); first=next(iter(state['results'].values()))
        message=tr('%d glyphs · %d masters · %d review · %d info')%(first['glyphs'],(len(set(first['edge'][:2])) if selected=={3} and 'edge' in first else len(first['masters'])),review,info)
        if selected-set(state['results']): message+=' · '+tr('Selected checks not scanned')
        missing=selected-set(state['results']); tone='warning' if review else ('success' if selected and not missing else 'info')
        notify('Review findings' if review else ('No issues found' if tone=='success' else 'Scan selected checks'),message,tone)
    def parameter_changed(*args):
        if state['busy']: return
        if state['group']!=0: return
        k=3
        if k not in state['results']: return
        state['results'].pop(k,None); state['reports'].pop(k,None); state['index']=model.index_results(state['results'],engines); text(checks[3],tr(model.SELECTOR_NAMES[3])); copy.setEnabled(bool(state['reports'])); fill()
        if state['results']: update_summary()
        else: notify('Scan selected checks',tr('Options changed. Scan again.'))
    def refresh_pair():
        old=[str(read(w,'currentText','')) for w in (a_combo,b_combo)]
        try:
            f=fl.CurrentFont(); p=fl.flPackage(f) if f is not None else None; ns=[str(m) for m in midpoint.read(p,'masters')] if p is not None else []
            for w in (a_combo,b_combo):
                w.clear()
                for n in ns: w.addItem(n)
            if ns:
                a=old[0] if old[0] in ns else str(midpoint.shared.optional(p,'defaultMaster',''))
                a=a if a in ns else ns[0]; b=old[1] if old[1] in ns and old[1]!=a else next((n for n in ns if n!=a),a)
                a_combo.setCurrentIndex(ns.index(a)); b_combo.setCurrentIndex(ns.index(b))
        except Exception as exc: print('NghiaType Variable Check master list:',exc)
    def set_scroll(s,w):
        w.setStyleSheet(read(w,'styleSheet','')+'\nQWidget#variableScrollBody{background:%s;}'%colors()['surfaceContainerLowest'])
        s.setWidget(w)
    def icon_label(code, fallback, tone='primary', size=14):
        lab=small_label('',12); lab.setFixedSize(size+4,size+4); lab.setAlignment(QtCore.Qt.AlignCenter)
        comp.label_icon(lab,QtCore,Q,host.system_icon_font_family,code,colors()[tone],size,fallback)
        return lab
    def master_chips(layout, masters):
        body=Q.QWidget(); g=Q.QVBoxLayout(body); g.setContentsMargins(0,0,0,0); g.setSpacing(5)
        c=colors(); fm=Q.QFontMetrics(host.theme.native_font(Q,host.ui_font_family,11,False))
        available=max(180,int(read(right,'width',360))-70)
        labels=[]; lines=[]; used=0
        def append(m):
            nonlocal used
            width=fm.horizontalAdvance(m) if hasattr(fm,'horizontalAdvance') else fm.width(m)
            width=min(available,max(42,int(width)+18))
            if not lines or used+width+5>available:
                row=Q.QHBoxLayout(); row.setSpacing(5); g.addLayout(row); row.addStretch(1); lines.append(row); used=0
            lab=small_label(m,11,False,'onSurface'); lab.setToolTip(m); lab.setMaximumWidth(available); lab.setSizePolicy(Q.QSizePolicy.Maximum,Q.QSizePolicy.Preferred); lab.setStyleSheet('QLabel{background:%s;color:%s;border:0;border-radius:6px;padding:4px 7px;font-size:11px;}'%(c['surfaceContainerLow'],c['onSurface'])); lines[-1].insertWidget(max(0,int(read(lines[-1],'count',1))-1),lab); labels.append(lab); used+=width+5
        for m in masters[:8]: append(m)
        layout.addWidget(body)
        if len(masters)>8:
            more=button(tr('Show all %d masters')%len(masters),layout); more.setCheckable(True); layout.setAlignment(more,QtCore.Qt.AlignLeft)
            def toggle(on):
                if on and len(labels)==8:
                    for m in masters[8:]: append(m)
                for lab in labels[8:]: lab.setVisible(on)
                text(more,tr('Show fewer masters') if on else tr('Show all %d masters')%len(masters))
            more.toggled.connect(toggle)
    def suggestion(layout, message):
        c=colors(); frame=Q.QFrame(); frame.setObjectName('variableSuggestion'); frame.setStyleSheet('QFrame#variableSuggestion{background:%s;border:0;border-top:1px solid %s;border-bottom-left-radius:9px;border-bottom-right-radius:9px;}'%(c['surfaceContainerLow'],c['outlineVariant']))
        row=Q.QHBoxLayout(frame); row.setContentsMargins(12,12,12,12); row.setSpacing(10); bulb=icon_label('\uE82F','i',size=19); bulb.setFixedSize(28,28); row.addWidget(bulb,0,QtCore.Qt.AlignVCenter)
        col=Q.QVBoxLayout(); col.setSpacing(5); row.addLayout(col,1); col.addWidget(small_label('What to do',13,True,'primary')); col.addWidget(small_label(message,13)); layout.addWidget(frame)

    axis_legend.hide()
    legend_l.removeWidget(clearcoord)
    legend_l.setSpacing(16)
    marker_help={
        'Master':'Master: a stored source location in the designspace.',
        'Instance':'Instance: a named variation at a recorded location; it need not have a stored master.',
        'Default':'Default: the default design coordinate of the axis or designspace.'}
    for label,(code,fallback) in comp.AXIS_MARKERS.items():
        group=Q.QWidget(); legend_row=Q.QHBoxLayout(group); legend_row.setContentsMargins(0,0,0,0); legend_row.setSpacing(5)
        ico=icon_label(code,fallback,size=comp.AXIS_MARKER_SIZE); caption=small_label(label,12); caption.setWordWrap(False)
        for widget in (group,ico,caption): ui(widget,'setToolTip',tr(marker_help[label]))
        legend_row.addWidget(ico); legend_row.addWidget(caption); legend_l.addWidget(group)
    legend_l.addStretch(1); legend_l.addWidget(clearcoord)
    def technical_dialog():
        content=state.get('technical_report','')
        if not content: return
        dlg=Q.QDialog(page); comp.prepare_dialog(dlg,QtCore); ui(dlg,'setWindowTitle',tr('Technical details')); dlg.resize(620,420)
        layout=Q.QVBoxLayout(dlg); layout.setContentsMargins(16,16,16,16); layout.setSpacing(comp.SPACE)
        ed=Q.QPlainTextEdit(); ed.setReadOnly(True); ed.setFont(host.theme.native_font(Q,host.code_font_family,12,False)); ed.setPlainText(content); layout.addWidget(ed,1)
        actions=Q.QHBoxLayout(); layout.addLayout(actions); actions.addStretch(1)
        button('Copy',actions,lambda *a:ui(read(Q.QApplication,'clipboard'),'setText',content))
        button('Close',actions,lambda *a:dlg.accept(),True)
        execute=getattr(dlg,'exec_',None) or getattr(dlg,'exec',None)
        if callable(execute): execute()
    def details(rows=(),name=''):
        w=Q.QWidget(); w.setObjectName('variableDetailsBody'); w.setStyleSheet('QWidget#variableDetailsBody{background:%s;}'%colors()['surfaceContainerLowest']); l=Q.QVBoxLayout(w); l.setContentsMargins(comp.PAGE,8,comp.PAGE,8); l.setSpacing(comp.SPACE)
        if name: l.addWidget(small_label(name,17,True,'onSurface'))
        groups=model.detail_groups(rows)
        state['technical_report']='\n\n'.join([name]+['%s · %s · %s\n%s\n%s'%(tr(names[k]),tr(level),tr(status),', '.join(masters),evidence) for k,status,evidence,level,masters in groups]) if groups else ''
        technical.setEnabled(bool(groups))
        if rows: l.addWidget(small_label(tr('%d issue groups · %d stored findings')%(len(groups),len(rows)),11))
        sources=state.get('sources',{}).get(name,())
        if sources and state['group']==0:
            source,sl=panel(); sl.addWidget(small_label('Check these source glyphs first',12,True,'onSurface')); sl.addWidget(small_label(', '.join(sources),13,True,'primary')); sl.addWidget(small_label('These glyphs are linked to this glyph and also have compatibility findings. The cause is not confirmed.',11)); l.addWidget(source)
        if not rows:
            complete,review,info=model.scan_status(state['index'],active(),state['results'])
            if complete and not review and not info and state['group']!=2:
                l.addStretch(1); icon=small_label('',20,True,'success'); icon.setAlignment(QtCore.Qt.AlignCenter); comp.label_icon(icon,QtCore,Q,host.system_icon_font_family,'\uE8FB',colors()['success'],30,'✓'); l.addWidget(icon,0,QtCore.Qt.AlignHCenter)
                title=small_label('No issues found',15,True,'onSurface'); title.setAlignment(QtCore.Qt.AlignCenter); l.addWidget(title)
                note=small_label('No review findings in the selected checks. Only scanned data is covered.',12); note.setAlignment(QtCore.Qt.AlignCenter); l.addWidget(note)
            else: l.addWidget(small_label('Select a finding to see its details.' if not state['results'] else 'No findings to display.'))
        hints={'Native compatibility review':'Compare contour order, start points, node types and component structure in the affected master.', 'Component structure review':'Compare component names and order in the affected master.', 'Sparse layer (unchecked)':'Sparse layers may be intentional; interpolation has not been verified.', 'Sparse component review':'Sparse layers may be intentional; interpolation has not been verified.', 'Sparse interpolation review':'Sparse layers may be intentional; interpolation has not been verified.', 'Midpoint kink review':'Inspect the indicated smooth node and its handles in both selected masters.', 'Anchor parity review':'Compare anchor names with the reference master; do not force equal coordinates.', 'Combining width review':'Check whether this encoded combining mark should have zero advance width.', 'Tabular width review':'Compare the ten named digit widths within this master.', 'Explicit pair coverage review':'Inspect actual kerning before adding a pair. Missing stored keys are not proof of missing kerning.', 'Kerning class parity review':'Compare class names, members and side with the reference master. Pair values may differ.', 'Pair reference review':'Check whether the referenced glyph or class exists in this master.', 'Transform parity review':'Component transforms may intentionally vary; inspect actual compatibility before changing them.', 'Dependency unverified':'A stored source could not be verified. Inspect the effective glyph in FontLab.'}
        for k,s,e,level,masters in groups[:30]:
            card,outer_card=panel(); outer_card.setContentsMargins(1,1,1,1); outer_card.setSpacing(0); content_card=Q.QWidget(); cl=Q.QVBoxLayout(content_card); cl.setContentsMargins(10,10,10,12); cl.setSpacing(6); outer_card.addWidget(content_card)
            top=Q.QHBoxLayout(); cl.addLayout(top); top.addWidget(small_label(tr(names[k]),11,False)); top.addStretch(1)
            status=small_label(tr(level),11,False); status.setWordWrap(False); comp.status_pill(status,QtCore,*comp.status_pill_colors(level,colors())); ui(status,'setToolTip',tr('Review finding: inspect in FontLab.' if level=='Review' else 'Informational finding: not a confirmed error.')); top.addWidget(status)
            cl.addWidget(small_label(tr(s),14,True,'onSurface'))
            key,args=model.detail_message(s,e); msg=tr(key)%args if args else tr(key); cl.addWidget(small_label(msg,12))
            if k==3 and state['results'].get(3,{}).get('edge'):
                a,b,_=state['results'][3]['edge']; cl.addWidget(small_label('Selected master pair',11,True,'onSurface')); masters=(a+' → '+b,)
            else: cl.addWidget(small_label(tr('Affected masters (%d)')%len(masters),11,True,'onSurface'))
            master_chips(cl,masters)
            if s in hints:
                suggestion(outer_card,hints[s])
            l.addWidget(card)
        if len(groups)>30: l.addWidget(small_label(tr('Showing %d of %d issue groups. Filter by master or search to narrow results.')%(30,len(groups))))
        l.addStretch(1); set_scroll(detail,w)
    def current_name():
        it=read(grid,'currentItem'); return str(it.text(0)) if it is not None else ''
    def select_detail(*args):
        if state['busy'] or state['group']==2: return
        n=current_name(); details(state['shown'].get(n,[]),n)
    def fill(*args):
        if state['busy'] or state['group']==2: return
        idx=int(read(master_filter,'currentIndex',0)); master=str(read(master_filter,'currentText','')) if idx else None
        severity_index=int(read(sev,'currentIndex',0)); visible=model.matching(state['index'],active(),('All','Review','Info')[severity_index],str(read(search,'text','')),master)
        selected=set(active()); complete,review,info=model.scan_status(state['index'],selected,state['results'])
        sync_segments(severity_buttons,severity_index)
        clean=complete and review==0 and info==0; grid.setVisible(bool(visible)); empty.setVisible(not visible)
        if not visible:
            if clean:
                comp.label_icon(empty_icon,QtCore,Q,host.system_icon_font_family,'\uE8FB',colors()['success'],30,'✓'); text(empty_title,tr('No issues found')); text(empty_note,tr('No review findings in the selected checks. Only scanned data is covered.'))
            else:
                comp.label_icon(empty_icon,QtCore,Q,host.system_icon_font_family,'\uE946',colors()['primary'],26,'i'); text(empty_title,tr('No matching findings' if complete else 'Scan selected checks')); text(empty_note,tr('Change filters to inspect other findings.' if complete else 'Choose checks and run Scan.'))
        prior=current_name(); state['shown']=dict(visible[:500]); grid.blockSignals(True); grid.setUpdatesEnabled(False)
        try:
            grid.clear(); chosen=None
            for n,rs in visible[:500]:
                level='Review' if any(r[4]=='Review' for r in rs) else 'Info'; row=item(grid,(n,join_text(', ', (tr(names[k]) for k in sorted({r[0] for r in rs}))),tr(level)))
                code,tone,fallback=comp.status_spec(level,colors())
                row.setData(2,QtCore.Qt.UserRole,level)
                try: row.setData(2,QtCore.Qt.AccessibleTextRole,tr(level))
                except Exception: pass
                tip=tr(level)+' — '+tr('Review finding: inspect in FontLab.' if level=='Review' else 'Informational finding: not a confirmed error.')
                ui(row,'setToolTip',2,tip); row.setText(2,'')
                row.setTextAlignment(2,QtCore.Qt.AlignCenter)
                # Qt decoration is left-aligned even with centered text. Center a transparent label instead.
                status=Q.QLabel(); status.setAlignment(QtCore.Qt.AlignCenter); status.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True)
                status.setStyleSheet('QLabel{background:transparent;border:0;padding:0;color:%s;}'%tone); status.setToolTip(tip)
                comp.label_icon(status,QtCore,Q,host.system_icon_font_family,code,tone,16,fallback)
                grid.setItemWidget(row,2,status)
                if n==prior: chosen=row
            if visible: grid.setCurrentItem(chosen if chosen is not None else grid.topLevelItem(0))
        finally: grid.setUpdatesEnabled(True); grid.blockSignals(False)
        grid.setToolTip(tr('%d / %d items shown')%(500,len(visible)) if len(visible)>500 else ''); footer.setVisible(bool(visible)); select_detail()
    def clear_axis_filter():
        state.update(coords=None,kind=None,map_selected=None)
        if bool(read(mapmode,'isChecked',False)): draw_map()
        else: pick_axis(state['axis'])
    def pick_axis(i,coords=None,kind=None):
        if coords is not None:
            state.pop('drag_source_cache',None)
            r=state['results'].get(7); prior=preview_target()
            candidates=[e for e in axis_source(i) if e[0]==kind and e[2][i] in coords]
            chosen=views.nearest_location(candidates,r['axes'],prior[2] if prior else None,kind) if r else None
            if chosen: state.update(preview_location=chosen,custom_coordinates=None)
        state.update(axis=i,coords=coords,kind=kind,map_selected=None);
        for j,card in enumerate(state.get('rail_cards',[])): style_rail(card,j==i)
        for b,j,marker_kind,vals in state.get('rail_markers',[]):
            selected=j==i and marker_kind==kind and coords is not None and any(v in coords for v in vals)
            marker_style(b,marker_kind,selected,colors()['surfaceContainerLow'] if j==i else colors()['surfaceContainerLowest'])
        fill_locations()
    def axis_source(i):
        r=state['results'].get(7); aa=r['axes'] if r else []
        return views.axis_slice(state['entries'],aa,i,bool(read(slice_only,'isChecked',False))) if aa else []
    def style_rail(card,selected):
        c=colors(); card.setStyleSheet('QFrame#variablePanel{background:%s;border:1px solid %s;border-radius:10px;}'%(c['surfaceContainerLow'] if selected else c['surfaceContainerLowest'],c['primary'] if selected else c['outlineVariant']))
    def marker_style(b,kind,selected=False,background=None):
        c=colors(); bg=background or c['surfaceContainerLowest']; fg=c['primary']
        b.setIcon(Q.QIcon()); b.setText('')
        code,fallback=comp.AXIS_MARKERS[kind]
        # Use the requested hollow glyph, with a contrast halo only for selection.
        b.setStyleSheet('QPushButton{background:%s;border:0;border-radius:4px;padding:0;min-height:0;}QPushButton:hover{background:%s;}'%(c['primaryContainer'] if selected else bg,c['primaryContainer']))
        if not comp.button_icon(b,QtCore,Q,host.system_icon_font_family,code,fg,comp.AXIS_MARKER_SIZE):
            b.setText(fallback)
    def axis_tag(a):
        c=colors(); tag=small_label(a['tag'],11); tag.setWordWrap(False); tag.setStyleSheet('QLabel{background:%s;color:%s;border:0;border-radius:5px;padding:3px 5px;font-size:11px;}'%(c['surfaceContainer'],c['onSurfaceVariant'])); return tag
    class PreviewSlider(Q.QSlider):
        def wheelEvent(self,event):
            # Only deliberate click/drag or keyboard input changes a coordinate.
            event.ignore()
    def add_preview_slider(layout, i, a):
        lo,default,hi=a['design']; c=colors()
        if not lo<hi: return
        row=Q.QHBoxLayout(); row.setSpacing(8); layout.addLayout(row)
        lab=small_label('',13,True,'primary'); lab.setWordWrap(False); lab.setMinimumWidth(54); lab.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter)
        slider=PreviewSlider(QtCore.Qt.Horizontal); slider.setObjectName('variablePreviewSlider'); slider.setFixedHeight(32)
        slider.setStyleSheet(comp.preview_slider_style(c))
        slider.setRange(0,views.PREVIEW_STEPS); slider.setTracking(True); row.addWidget(slider,1); row.addWidget(lab)
        ui(slider,'setToolTip',tr('Drag to change the preview coordinate.'))
        state.setdefault('preview_sliders',[]).append((i,a,slider,lab))
        slider.valueChanged.connect(lambda v,i=i,a=a:change_preview_axis(i,views.preview_value(a['design'],int(v))))
        slider.sliderPressed.connect(begin_preview_drag)
        slider.sliderReleased.connect(end_preview_drag)
    def begin_preview_drag(*args):
        # Only plain numeric source data is cached, for this gesture alone.
        state['drag_source_cache']={}
    def end_preview_drag(*args):
        state.pop('drag_source_cache',None)
        schedule_preview(0)  # Final frame always reads the live source again.
    def sync_preview_sliders():
        r=state['results'].get(7)
        if not r: return
        target=preview_target(); cs=target[2] if target else tuple(a['design'][1] for a in r['axes'])
        for i,a,slider,lab in state.get('preview_sliders',[]):
            if i>=len(cs): continue
            pos=views.preview_position(a['design'],cs[i]); value='%g'%cs[i]
            if int(read(slider,'value',-1))!=pos:
                slider.blockSignals(True)
                try: slider.setValue(pos)
                finally: slider.blockSignals(False)
            if str(read(lab,'text',''))!=value: text(lab,value)
        sync_map_cursor()
    def change_preview_axis(i,value):
        r=state['results'].get(7)
        if not r or state['busy'] or state['group']!=2 or bool(read(axisissues,'isChecked',False)): return
        target=preview_target(); coordinates=list(target[2] if target else tuple(a['design'][1] for a in r['axes']))
        coordinates[i]=value; set_custom_coordinates(tuple(coordinates))
    def set_custom_coordinates(coordinates):
        r=state['results'].get(7)
        if not r or state['busy']: return
        try: preview.custom_values(r['axes'],coordinates)
        except Exception as exc: preview_note(tr_message(exc)); return
        if state.get('custom_coordinates')==coordinates: return
        if state.get('custom_coordinates') is None:
            locations.blockSignals(True)
            try: locations.clearSelection(); locations.setCurrentItem(None)
            except Exception: pass
            finally: locations.blockSignals(False)
        state['custom_coordinates']=coordinates
        # Preview coordinates are continuous; plotted source locations are not.
        # Do not rebuild the map, table or marker widgets during a drag.
        update_preview_target(); schedule_preview(50, coalesce=True)
    class AxisCard(Q.QFrame):
        """The whole non-control area selects the axis, not just its title."""
        def __init__(self,index):
            Q.QFrame.__init__(self)
            self.axis_index=index
        def mousePressEvent(self,event):
            if read(event,'button')==QtCore.Qt.LeftButton:
                pick_axis(self.axis_index)
                event.accept()
            else:
                Q.QFrame.mousePressEvent(self,event)
    def build_rails(*args):
        if state['group']!=2: return
        w=Q.QWidget(); w.setObjectName('variableScrollBody'); l=Q.QVBoxLayout(w); l.setContentsMargins(14,14,14,14); l.setSpacing(12); r=state['results'].get(7)
        state['rail_cards']=[]; state['rail_markers']=[]; state['preview_sliders']=[]
        if r:
            for i,a in enumerate(r['axes']):
                c=colors(); card,cl=panel(lambda:AxisCard(i)); state['rail_cards'].append(card); style_rail(card,i==state['axis']); lo,d,hi=a['design']; cl.setContentsMargins(14,12,14,12); cl.setSpacing(9)
                h=Q.QHBoxLayout(); h.setSpacing(5); cl.addLayout(h); head=small_label(a['name'].title(),13,True,'onSurface'); head.setWordWrap(False); head.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); h.addWidget(head); tag=axis_tag(a); tag.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); h.addWidget(tag); h.addStretch(1)
                meta=small_label(('Min %g · '%lo)+tr('Def')+(' %g · Max %g'%(d,hi)),11); meta.setWordWrap(False); meta.setSizePolicy(Q.QSizePolicy.Minimum,Q.QSizePolicy.Fixed); meta.setToolTip(tr('Min %g · Default %g · Max %g')%(lo,d,hi)); meta.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter); h.addWidget(meta)
                if a['user']!=a['design']:
                    note=host.paragraph(tr('User coordinates')+' · '+tr('Min %g · Default %g · Max %g')%a['user']); note.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); cl.addWidget(note)
                # Native Qt rail: read-only markers, two separate lanes; colliding markers aggregate coordinates.
                rail=Q.QWidget(); span=max(150,int(read(left,'width',360))-100); rail.setFixedSize(span+24,65); cl.addWidget(rail,0,QtCore.Qt.AlignHCenter)
                for y in (23,49):
                    line=Q.QFrame(rail); line.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); line.setGeometry(12,y,span,1); line.setStyleSheet('background:%s;border:0;'%c['outlineVariant'])
                if hi>lo and lo<=d<=hi:
                    x=12+round(span*(d-lo)/(hi-lo));
                    for yy in range(9,54,5):
                        line=Q.QFrame(rail); line.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); line.setGeometry(x,yy,1,2); line.setStyleSheet('background:%s;border:0;'%c['primary'])
                    lab=Q.QLabel(rail); lab.setGeometry(x-8,0,16,16); comp.label_icon(lab,QtCore,Q,host.system_icon_font_family,comp.AXIS_MARKERS['Default'][0],c['primary'],comp.AXIS_MARKER_SIZE,comp.AXIS_MARKERS['Default'][1]); lab.setToolTip(tr(marker_help['Default'])+' '+('%g'%d))
                for kind,y in (('Master',23),('Instance',49)):
                    for x,vals,count in model.marker_clusters(axis_source(i),i,a['design'],kind,width=span,gap=16):
                        b=Q.QPushButton(rail); b.setGeometry(x+12-8,y-8,16,16); ui(b,'setToolTip',tr(marker_help[kind])+'\n'+tr('Click to preview the nearest stored location; choose other locations in the table.')+'\n'+tr('%s: %s · %d location(s)')%(tr(kind),', '.join('%g'%v for v in vals),count)); marker_style(b,kind,i==state['axis'] and state.get('kind')==kind and state.get('coords') is not None and any(v in state['coords'] for v in vals),c['surfaceContainerLow'] if i==state['axis'] else c['surfaceContainerLowest']); state['rail_markers'].append((b,i,kind,tuple(vals)))
                        b.clicked.connect(lambda *args,i=i,vals=tuple(vals),kind=kind:pick_axis(i,vals,kind))
                add_preview_slider(cl,i,a)
                l.addWidget(card)
        else: l.addWidget(host.paragraph('Scan Axes to inspect the designspace.'))
        l.addStretch(1); set_scroll(rails,w); fill_locations()
    def setup_map():
        r=state['results'].get(7); aa=r['axes'] if r else []
        state['map_fixed']={i:a['design'][1] for i,a in enumerate(aa)}; state['map_selected']=None; axisissues.setVisible(bool(r and axes.issues(r)))
        for w in (mapx,mapy):
            w.blockSignals(True); w.clear()
            for a in aa:
                w.addItem(a['name'].title()+' ('+a['tag']+')'); w.setItemData(int(read(w,'count',1))-1,a['name']+' · '+a['tag'],QtCore.Qt.ToolTipRole)
        if len(aa)>=2: mapx.setCurrentIndex(0); mapy.setCurrentIndex(1)
        for w in (mapx,mapy): w.blockSignals(False)
        mapmode.setEnabled(len(aa)>=2); view_buttons[1].setEnabled(len(aa)>=2); mapmode.setChecked(False); sync_segments(view_buttons,0)
        update_axis_view()
    def map_axes(): return int(read(mapx,'currentIndex',0)),int(read(mapy,'currentIndex',1))
    def map_entries():
        r=state['results'].get(7); aa=r['axes'] if r else []; x,y=map_axes()
        return views.map_display_entries(state['entries'],aa,x,y,bool(read(slice_only,'isChecked',False))) if len(aa)>=2 else []
    def map_pair_changed(which):
        if state['busy'] or state['group']!=2: return
        r=state['results'].get(7); aa=r['axes'] if r else []
        if len(aa)<2: return
        x,y=map_axes()
        if x==y:
            w=mapy if which==0 else mapx; w.blockSignals(True); w.setCurrentIndex(next(i for i in range(len(aa)) if i!=x)); w.blockSignals(False)
        state.update(map_selected=None,coords=None,kind=None); build_map()
    def pick_map(entries):
        state.pop('drag_source_cache',None)
        r=state['results'].get(7); prior=preview_target()
        chosen=views.nearest_location(entries,r['axes'],prior[2] if prior else None,'Master') if r else None
        if chosen:
            state.update(map_selected=set(entries),coords=None,kind=None,custom_coordinates=None,preview_location=chosen)
            draw_map()
    def map_rect(canvas):
        return 46,16,max(1,int(read(canvas,'width',300))-80),max(1,int(read(canvas,'height',270))-64)
    def map_move(canvas,event):
        r=state['results'].get(7)
        if not r or state['busy'] or state['group']!=2 or bool(read(axisissues,'isChecked',False)): return
        x,y=map_axes(); ox,oy,w,h=map_rect(canvas); pos=read(event,'pos'); px=float(read(pos,'x',0)); py=float(read(pos,'y',0))
        target=preview_target(); cs=target[2] if target else tuple(a['design'][1] for a in r['axes'])
        try: cs=views.map_preview_coordinates(r['axes'],cs,x,y,px-ox,py-oy,w,h)
        except ValueError: return
        set_custom_coordinates(cs)
    class MapCanvas(Q.QWidget):
        def __init__(self):
            Q.QWidget.__init__(self)
        def mousePressEvent(self,event):
            if read(event,'button')!=QtCore.Qt.LeftButton: return
            ox,oy,w,h=map_rect(self); pos=read(event,'pos'); px,py=read(pos,'x',0),read(pos,'y',0)
            if not (ox-8<=px<=ox+w+8 and oy-8<=py<=oy+h+8): return
            begin_preview_drag(); state['map_dragging']=True; map_move(self,event); event.accept()
        def mouseMoveEvent(self,event):
            if state.get('map_dragging') and read(event,'buttons',0) & QtCore.Qt.LeftButton: map_move(self,event); event.accept()
        def mouseReleaseEvent(self,event):
            if state.pop('map_dragging',False): map_move(self,event); end_preview_drag(); event.accept()
    class MapGuides(Q.QWidget):
        def __init__(self,parent):
            Q.QWidget.__init__(self,parent); self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); self.setAttribute(QtCore.Qt.WA_TranslucentBackground,True); self.point=None
        def paintEvent(self,event):
            if self.point is None: return
            ox,oy,w,h=self.plot_rect; px,py=self.point
            painter=Q.QPainter(self)
            try:
                ink=Q.QColor(colors()['primary']); ink.setAlpha(155); pen=Q.QPen(ink); pen.setWidth(0); pen.setStyle(QtCore.Qt.DashLine); painter.setPen(pen)
                painter.drawLine(ox,oy+py,ox+px,oy+py); painter.drawLine(ox+px,oy+py,ox+px,oy+h)
            finally: painter.end()
    def sync_map_cursor():
        if not bool(read(mapmode,'isChecked',False)): return
        cursor=state.get('map_cursor'); canvas=state.get('map_canvas'); r=state['results'].get(7)
        if cursor is None or canvas is None or not r: return
        x,y=map_axes(); target=preview_target(); cs=target[2] if target else tuple(a['design'][1] for a in r['axes']); ox,oy,w,h=map_rect(canvas)
        try: px,py=views.map_preview_point(r['axes'],cs,x,y,w,h)
        except ValueError:
            cursor.hide()
            guide=state.get('map_guide')
            if guide is not None: guide.hide()
            return
        guide=state.get('map_guide')
        if guide is not None:
            guide.point=(px,py); guide.plot_rect=(ox,oy,w,h); guide.show(); guide.update()
        size=comp.AXIS_PREVIEW_CURSOR_SIZE; cursor.setGeometry(ox+px-size//2,oy+py-size//2,size,size); cursor.show()
        cursor.setToolTip('%s=%g · %s=%g'%(r['axes'][x]['tag'],cs[x],r['axes'][y]['tag'],cs[y]))
    def build_map():
        r=state['results'].get(7); aa=r['axes'] if r else []
        w=Q.QWidget(); w.setObjectName('variableScrollBody'); l=Q.QVBoxLayout(w); l.setContentsMargins(14,6,14,12); l.setSpacing(8)
        state['preview_sliders']=[]; state['map_cursor']=None; state['map_dragging']=False
        if len(aa)<2:
            l.addWidget(host.paragraph(tr('At least two verified axes are needed.'))); l.addStretch(1); maparea.setWidget(w); return
        x,y=map_axes(); state['map_widgets']=[]
        target=preview_target(); cs=target[2] if target else tuple(a['design'][1] for a in aa)
        state['map_fixed']={i:a['design'][1] for i,a in enumerate(aa) if i not in (x,y)}
        plot,plot_l=panel(); plot_l.setContentsMargins(8,8,8,8); plot_l.setSpacing(4); l.addWidget(plot,1)
        mapnote=small_label('',11); plot_l.addWidget(mapnote); state['map_note']=mapnote
        plot_l.addStretch(1); mapcanvas=MapCanvas(); canvas_width=max(250,int(read(left,'width',350))-58); canvas_height=max(270,min(360,int(read(maparea,'height',340))-100)); mapcanvas.setFixedSize(canvas_width,canvas_height); plot_l.addWidget(mapcanvas,0,QtCore.Qt.AlignHCenter); state['map_canvas']=mapcanvas; plot_l.addStretch(1)
        mapcanvas.setToolTip(tr('Click or drag on the map to preview X and Y. Click a marker to select a stored location.'))
        for i,a in enumerate(aa):
            if i in (x,y): continue
            card,cl=panel(); cl.setContentsMargins(12,9,12,9); cl.setSpacing(8); l.addWidget(card)
            h=Q.QHBoxLayout(); h.setSpacing(5); cl.addLayout(h); h.addWidget(small_label(a['name'].title(),13,True,'onSurface')); h.addWidget(axis_tag(a)); h.addStretch(1); add_preview_slider(cl,i,a)
        set_scroll(maparea,w); draw_map()
    def draw_map():
        r=state['results'].get(7); aa=r['axes'] if r else []; canvas=state.get('map_canvas')
        if canvas is None or len(aa)<2: return
        # Discard only Qt marker widgets, never FontLab objects.
        for obj in state.get('map_widgets',[]):
            try: obj.hide(); obj.deleteLater()
            except Exception: pass
        widgets=[]; state['map_widgets']=widgets; state['map_cursor']=None; x,y=map_axes(); c=colors(); ox,oy,width,height=map_rect(canvas)
        def line(px,py,w,h,tone='outlineVariant'):
            z=Q.QFrame(canvas); z.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); z.setGeometry(px,py,w,h); z.setStyleSheet('background:%s;border:0;'%c[tone]); z.show(); widgets.append(z)
        def label(s,px,py,w,h,center=False):
            z=Q.QLabel(str(s),canvas); z.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); z.setGeometry(px,py,w,h); z.setAlignment(QtCore.Qt.AlignCenter if center else QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter); z.setStyleSheet('background:transparent;color:%s;font-size:12px;'%c['onSurfaceVariant']); z.show(); widgets.append(z)
        for j in range(5):
            tone='outlineVariant' if j in (0,4) else 'surfaceContainerHigh'
            line(ox,oy+round(j*height/4),width+1,1,tone)
            line(ox+round(j*width/4),oy,1,height+1,tone)
        lx,dx,hx=aa[x]['design']; ly,dy,hy=aa[y]['design']; label('%g'%hy,0,oy-8,44,18); label('%g'%ly,0,oy+height-8,44,18); label('%g'%lx,ox-25,oy+height+8,50,18,True); label('%g'%hx,ox+width-25,oy+height+8,50,18,True); label(aa[x]['name'].title()+' ('+aa[x]['tag']+')',ox,oy+height+26,width,19,True); label(aa[y]['tag'],2,oy+height//2-8,44,18)
        entries=map_entries()
        if hx>lx and hy>ly and lx<=dx<=hx and ly<=dy<=hy and all(i in (x,y) or abs(state['map_fixed'][i]-a['design'][1])<=1e-6 for i,a in enumerate(aa)):
            px=ox+round(width*(dx-lx)/(hx-lx)); py=oy+round(height*(hy-dy)/(hy-ly));
            for yy in range(oy,oy+height,6): line(px,yy,1,3)
            for xx in range(ox,ox+width,6): line(xx,py,3,1)
            z=Q.QLabel(canvas); z.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); z.setGeometry(px-8,py-8,16,16); comp.label_icon(z,QtCore,Q,host.system_icon_font_family,comp.AXIS_MARKERS['Default'][0],c['primary'],comp.AXIS_MARKER_SIZE,comp.AXIS_MARKERS['Default'][1]); z.setToolTip(tr(marker_help['Default'])); z.show(); widgets.append(z)
        guide=MapGuides(canvas); guide.setGeometry(0,0,int(read(canvas,'width',300)),int(read(canvas,'height',270))); guide.hide(); state['map_guide']=guide; widgets.append(guide)
        clusters=views.map_clusters(entries,aa,x,y,width,height,gap=17)
        for px,py,rs in clusters:
            kinds={e[0] for e in rs}; mixed=len(kinds)>1; solid='Master' in kinds
            b=Q.QPushButton(canvas); b.setGeometry(ox+px-8,oy+py-8,16,16); marker_style(b,'Master' if solid else 'Instance',state.get('map_selected')==set(rs))
            ui(b,'setToolTip',tr(marker_help['Master' if solid else 'Instance'])+'\n'+tr('Click to preview the nearest stored location; choose other locations in the table.')+'\n'+tr('%d location(s) · %s%s')%(len(rs),tr('Master + Instance' if mixed else next(iter(kinds))), '\n'+join_text('\n',(tr(e[0])+': '+e[1] for e in rs[:12])))); b.clicked.connect(lambda *a,rs=tuple(rs):pick_map(rs)); b.show(); widgets.append(b)
        cursor=Q.QLabel(canvas); cursor.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); cursor.setAlignment(QtCore.Qt.AlignCenter); cursor.setStyleSheet('QLabel{background:transparent;border:0;}'); comp.label_icon(cursor,QtCore,Q,host.system_icon_font_family,comp.AXIS_PREVIEW_CURSOR,c['primary'],comp.AXIS_PREVIEW_CURSOR_SIZE,''); state['map_cursor']=cursor; widgets.append(cursor)
        text(state['map_note'],tr('%d locations on slice' if bool(read(slice_only,'isChecked',False)) else '%d projected locations')%len(entries)+' · '+tr('%d plotted')%sum(len(rs) for _,_,rs in clusters)); fill_locations(); sync_map_cursor()
    def update_axis_view(*args):
        if state['group']!=2 or state['busy']: return
        on=bool(read(mapmode,'isChecked',False)); sync_segments(view_buttons,int(on)); rails.setVisible(not on); maptools.setVisible(on); maparea.setVisible(on); slice_only.setVisible(True); state.pop('drag_source_cache',None); state.update(map_selected=None,coords=None,kind=None)
        if on: build_map()
        else: build_rails()
    def preview_coordinates(axes=(),coordinates=(),advance=None):
        # Reserve chip slots for the complete axis ranges. Width is in the canvas.
        # Values change in place, so digit count never changes canvas height.
        if not coordinates:
            while int(read(pvchip_l,'count',0)):
                item=pvchip_l.takeAt(0); widget=read(item,'widget')
                if widget is not None: widget.hide(); widget.deleteLater()
            state.pop('preview_chip_key',None); state.pop('preview_chip_labels',None)
            pvchips.hide(); preview_footer.setVisible(bool(read(pvnote,'text',''))); return
        available=max(180,int(read(previewbox,'width',360))-2*comp.PAGE-8)
        c=colors()
        key=(tuple((a['tag'],tuple(a['design'])) for a in axes),available,tuple(sorted(c.items())))
        if state.get('preview_chip_key')!=key:
            fm=Q.QFontMetrics(host.theme.native_font(Q,host.ui_font_family,12,False))
            def measure(value):
                try: return int(fm.horizontalAdvance(str(value)))
                except Exception: return int(fm.width(str(value)))
            while int(read(pvchip_l,'count',0)):
                item=pvchip_l.takeAt(0); widget=read(item,'widget')
                if widget is not None: widget.hide(); widget.deleteLater()
            row=None; used=0; labels=[]
            samples=[]
            for a in axes:
                digits=max(1,len(str(int(max(abs(v) for v in a['design'])))))
                samples.append((a['tag']+'='+('-' if a['design'][0]<0 else '')+'8'*max(1,min(digits,6))+'.'+'8'*max(3,6-min(digits,6)),True))
            for sample,is_chip in samples:
                width=measure(sample)+(18 if is_chip else 8)
                if row is None or used+width+6>available:
                    body=Q.QWidget(); row=Q.QHBoxLayout(body); row.setContentsMargins(0,0,0,0); row.setSpacing(6); pvchip_l.addWidget(body); row.addStretch(1); used=0
                lab=small_label('',12,False,'onSurface' if is_chip else 'onSurfaceVariant'); lab.setWordWrap(False); lab.setFixedWidth(width); lab.setFixedHeight(24)
                if is_chip:
                    lab.setStyleSheet('QLabel{background:%s;border:1px solid %s;border-radius:6px;padding:3px 6px;color:%s;font-size:12px;}'%(c['surfaceContainerLowest'],c['outlineVariant'],c['onSurface']))
                    row.insertWidget(int(read(row,'count',1))-1,lab)
                else: row.addWidget(lab)
                labels.append(lab); used+=width+6
            state['preview_chip_key']=key; state['preview_chip_labels']=labels
        labels=state['preview_chip_labels']
        for lab,a,v in zip(labels,axes,coordinates):
            value='%s=%g'%(a['tag'],v)
            if str(read(lab,'text',''))!=value:
                text(lab,value); ui(lab,'setToolTip',value)
        pvchips.show(); preview_footer.show()
    def draw_width(advance,sw,sh):
        if not isinstance(advance,(int,float)): return
        lab=pvscene.addSimpleText(tr('Width %g')%float(advance)); lab.setFont(host.theme.native_font(Q,host.ui_font_family,11,False)); lab.setBrush(Q.QBrush(Q.QColor(colors()['onSurfaceVariant'])))
        bounds=read(lab,'boundingRect'); lab.setPos((sw-float(read(bounds,'width',0)))/2,max(0,sh-float(read(bounds,'height',0))-5)); lab.setToolTip(tr('Advance Width'))
    def preview_note(message):
        text(pvnote,message); pvnote.setVisible(bool(message)); preview_footer.setVisible(bool(message) or bool(read(pvchip_l,'count',0)))
    def reset_preview():
        state['preview_drawn']=False; pvscene.clear(); ui(pvview,'setToolTip',''); preview_note(''); preview_coordinates()
    def preview_target():
        if state.get('custom_coordinates') is not None:
            return 'Custom',tr('Custom location'),state['custom_coordinates']
        return state.get('preview_location')
    def draw_preview(*args):
        if not bool(read(page,'isVisible',False)): return
        if state['group']!=2 or state['busy'] or bool(read(axisissues,'isChecked',False)): return
        r=state['results'].get(7); target=preview_target()
        if not r or target is None: return
        if not str(read(pvinput,'text','')).strip(): update_preview_target(); return
        typ,m,coordinates=target; sample=str(read(pvinput,'text','')); preview_note('')
        try:
            f=fl.CurrentFont(); p=fl.flPackage(f); current_id=identity(f); old_id=state.get('scan_identity')
            if not old_id or not any(a is not None and a==b for a,b in zip(old_id,current_id)) or any(a is not None and a!=b for a,b in zip(old_id,current_id)): raise ValueError('Active font cannot be verified. Scan again.')
            if engine.state(p)!=state.get('scan_pkg_state'): raise ValueError('Font state changed. Scan again.')
            n=preview.resolve_name(f,p,sample); g=p.findName(n); stored_layers=engine.inventory(g); before=engine.snapshot(g,stored_layers)
            location=None; stored=False
            if typ=='Master':
                ls=stored_layers.get(m,[])
                if len(ls)>1: raise ValueError('Stored master layer missing or ambiguous; no fallback used')
                if ls:
                    layer=ls[0]; stored=True
                else:
                    location=p.location(m)
                    current=axes.parse_location(repr(location) if type(location) is dict else str(location),r['axes'])
                    if not preview.same_coordinates(current,coordinates): raise ValueError('Font state changed. Scan again.')
                    layer=g.interpolateInstance(location,False)
            else:
                # Validate instance/custom location even when a real layer is available.
                if typ=='Instance':
                    instance_owner,location=preview.named_location(p,m,coordinates,r['axes'],axes.parse_location)
                else:
                    location=preview.custom_location(fl,coordinates,r['axes'],axes.parse_location)
                layer=preview.exact_stored_layer(p,g,coordinates,r['axes'],axes.parse_location,lambda _:stored_layers,state['entries'])
                stored=layer is not None
                if not stored: layer=g.interpolateInstance(location,False)
            advance_width=preview.advance(layer)
            want_nodes=bool(read(pvoutline,'isChecked',False))
            path,cs=preview.geometry(layer,Q,QtCore,lambda l:preview.preview_nodes(preview.read(l,'getContours')),include_nodes=want_nodes)
            hybrid=False
            if not stored and read(path,'isEmpty',True) and engine.blank_kind(n,engine.codepoints(f,n)) not in ('zero','space','optional'):
                path,cs,advance_width=preview.composite_preview(p,n,coordinates,r['axes'],axes.parse_location,location,Q,QtCore,engine.inventory,engine.snapshot,layer,source_cache=state.get('drag_source_cache'),include_nodes=want_nodes,root_inventory=stored_layers,root_snapshot=before,snapshot_inventory=engine.snapshot,root_empty=True)
                hybrid=True
            path_overlay=False
            if bool(read(pvoutline,'isChecked',False)) and not cs:
                try: cs=preview.path_points(path); path_overlay=bool(cs)
                except Exception: cs=None
            if (not hybrid and engine.snapshot(g)!=before) or engine.state(p)!=state['scan_pkg_state']: raise ValueError('Observed state changed during preview')
            if read(path,'isEmpty',True):
                if engine.blank_kind(n,engine.codepoints(f,n)) not in ('zero','space','optional'): raise ValueError('No outline returned at this location.'+' '+preview.layer_diagnostic(layer))
                pvscene.clear(); state['preview_drawn']=False; ui(pvview,'setToolTip',tr('Blank glyph')); preview_coordinates(r['axes'],coordinates,advance_width); rl.activate(); pl.activate(); vp=read(pvview,'viewport'); sw=float(read(vp,'width',320)); sh=float(read(vp,'height',160)); pvscene.setSceneRect(0,0,sw,sh); draw_width(advance_width,sw,sh); return
            b=read(path,'boundingRect'); bx,by,bw,bh=[float(read(b,k,0)) for k in ('x','y','width','height')]
            if bw<=0 or bh<=0: raise ValueError('Empty outline')
            # Keep non-error notices available on hover, not as extra footer rows.
            ui(pvview,'setToolTip',join_text(' · ',filter(None,(tr('Experimental composite interpolation') if hybrid else '',tr('Path control points (not original nodes).') if bool(read(pvoutline,'isChecked',False)) and path_overlay else tr('Outline — node display unavailable.') if bool(read(pvoutline,'isChecked',False)) and not cs else '')))); preview_coordinates(r['axes'],coordinates,advance_width)
            # Resolve final panel size after footer changes; keep the whole glyph visible.
            rl.activate(); pl.activate()
            viewport=read(pvview,'viewport'); sw,body_height,scale,dx,dy=preview_frame(bx,by,bw,bh,read(viewport,'width',320),max(80,int(read(viewport,'height',160))-24),preview_upm(p,read)); sh=body_height+24
            tx=Q.QTransform(); tx.translate(dx,dy); tx.scale(scale,-scale)
            pen=Q.QPen(Q.QColor(colors()['primary'])); pen.setWidthF(1.0); brush=Q.QBrush(); outline=bool(read(pvoutline,'isChecked',False))
            if not outline: pen.setStyle(QtCore.Qt.NoPen); brush=Q.QBrush(Q.QColor(colors()['onSurface']))
            pvview.setUpdatesEnabled(False); pvscene.clear()
            pvscene.setSceneRect(0,0,sw,sh); baseline=float(read(tx.map(QtCore.QPointF(0,0)),'y',0)); guide=Q.QPen(Q.QColor(colors()['outlineVariant'])); guide.setStyle(QtCore.Qt.DashLine)
            if 0<=baseline<=sh:
                pvscene.addLine(12,baseline,sw-12,baseline,guide)
                base_label=pvscene.addSimpleText(tr('Base')); base_label.setFont(host.theme.native_font(Q,host.ui_font_family,9,False)); base_label.setBrush(Q.QBrush(Q.QColor(colors()['onSurfaceVariant']))); base_label.setPos(12,max(0,baseline-13))
            pvscene.addPath(tx.map(path),pen,brush); draw_width(advance_width,sw,sh)
            if outline and cs is not None:
                for _,nodes in cs:
                    for x,y,on,_,_ in nodes:
                        pos=tx.map(QtCore.QPointF(x,y)); px,py=read(pos,'x'),read(pos,'y'); size=4 if on else 3; pvscene.addEllipse(px-size/2,py-size/2,size,size,pen,Q.QBrush(Q.QColor(colors()['primary'] if on else colors()['surfaceContainerLowest'])))
            pvview.resetTransform(); pvview.centerOn(sw/2,sh/2)
            state['preview_drawn']=True
        except Exception as exc: pvscene.clear(); state['preview_drawn']=False; preview_note(tr('Preview unavailable: %s')%tr_message(exc)); preview_coordinates(r['axes'],coordinates)
        finally: pvview.setUpdatesEnabled(True)
    def fill_locations(*args):
        if state['group']!=2 or state['busy']: return
        r=state['results'].get(7); prior=preview_target() if r else None; saved_custom=state.get('custom_coordinates') if r else None
        locations.blockSignals(True)
        try: locations.clear()
        finally: locations.blockSignals(False)
        state['locs']=[]
        if not r: clearcoord.hide(); reset_preview(); return
        if bool(read(axisissues,'isChecked',False)): details([(7,n+' · '+m if m and n!=m else n,s,e,model.severity(s,axes.OK) or 'Info') for n,m,s,e in axes.issues(r)],tr('Axis findings'))
        if not r['axes']: return
        i=min(state['axis'],len(r['axes'])-1); state['axis']=i; a=r['axes'][i]; q=str(read(locsearch,'text','')).casefold(); typ=int(read(loctype,'currentIndex',0)); typ=(None,'Master','Instance')[typ]; coords=state['coords']; kind=state['kind']
        map_on=bool(read(mapmode,'isChecked',False)); selected=state.get('map_selected'); x,y=map_axes()
        if map_on: i=x; a=r['axes'][i]
        rs=[e for e in (map_entries() if map_on else axis_source(i)) if (not typ or e[0]==typ) and (not kind or e[0]==kind) and (coords is None or e[2][i] in coords) and (not map_on or selected is None or e in selected) and q in e[1].casefold()]; rs.sort(key=lambda e:(e[2][i],e[2][y] if map_on else 0,0 if e[0]=='Master' else 1,e[1].casefold())); state['locs']=rs[:500]
        host.configure_tree_columns(locations,(155,92,110 if map_on else 82),(0,)); locations.setHeaderLabels([tr('Location'),tr('Type'),a['tag']+(' / '+r['axes'][y]['tag'] if map_on else '')]); locations.setUpdatesEnabled(False); locations.blockSignals(True)
        try:
            for typ,n,cs in state['locs']: item(locations,(n,tr(typ),('%g / %g'%(cs[i],cs[y])) if map_on else '%g'%cs[i]))
            if saved_custom is None:
                if prior is None and state['locs']: prior=state['locs'][0]
                state['preview_location']=prior
                if prior in state['locs']: locations.setCurrentItem(locations.topLevelItem(state['locs'].index(prior)))
                else: locations.clearSelection()
            else: locations.clearSelection()
        finally: locations.blockSignals(False); locations.setUpdatesEnabled(True)
        if saved_custom is not None: state['custom_coordinates']=saved_custom
        update_preview_target(); schedule_preview(100, coalesce=True)
        clearcoord.setVisible(coords is not None or selected is not None); clearcoord.setEnabled(coords is not None or selected is not None)
    def schedule_preview(delay=180,coalesce=False):
        if state['group']!=2 or state['busy'] or bool(read(axisissues,'isChecked',False)) or not state['results'].get(7): return
        if not str(read(pvinput,'text','')).strip() or preview_target() is None:
            preview_timer.stop(); pvscene.clear(); state['preview_drawn']=False; return
        if not coalesce or not bool(read(preview_timer,'isActive',False)): preview_timer.start(delay)
    def location_detail(*args):
        it=read(locations,'currentItem'); idx=locations.indexOfTopLevelItem(it) if it is not None else -1
        if not 0<=idx<len(state['locs']): return
        state.pop('drag_source_cache',None); state.update(custom_coordinates=None,preview_location=state['locs'][idx]); update_preview_target(); schedule_preview(0)
    def update_preview_target(*args):
        r=state['results'].get(7); target=preview_target()
        sync_preview_sliders()
        if not r or not target: reset_preview(); return
        typ,n,cs=target; preview_note(''); ui(pvview,'setToolTip','')
        if not state.get('preview_drawn') or not str(read(pvinput,'text','')).strip():
            preview_coordinates(r['axes'],cs)
    def sample_changed(*args):
        state.pop('drag_source_cache',None)
        if not str(read(pvinput,'text','')).strip(): update_preview_target()
        schedule_preview(180)
    def preview_master_click(*args):
        location_detail()
    def axis_issue_toggle(*args):
        if state['group']!=2: return
        on=bool(read(axisissues,'isChecked',False)); detail.setVisible(on); details_head.setVisible(on); location_card.setVisible(not on); locations.setVisible(not on); locbar.setVisible(not on); previewbox.setVisible(not on); fill_locations()
    def switch(g):
        # Restore the selected check state even when the active tab is clicked again.
        selected=state['group'] if state['job'] is not None else g
        for i,b in enumerate(tabbuttons): b.setChecked(i==selected)
        if state['job'] is not None: return
        if state['group']==g and state['results']: return
        preview_timer.stop(); state.pop('drag_source_cache',None); state.update(custom_coordinates=None,preview_location=None,preview_sliders=[],group=g,sources={},results={},reports={},index={},shown={},axis=0,coords=None,kind=None,entries=[],unknown=0,busy=True)
        for i,w in checks.items():
            w.setVisible(i in model.SELECTORS[g]); text(w,tr(model.SELECTOR_NAMES[i]))
        right.setObjectName('variableWorkspaceColumn' if g==2 else 'variableWorkspacePanel'); right.setStyleSheet('QFrame#variableWorkspaceColumn{background:transparent;border:0;}' if g==2 else host.theme.master_components({'otPanel':['variableWorkspacePanel']})); rl.setContentsMargins(0,0,0,0) if g==2 else rl.setContentsMargins(1,1,1,1); rl.setSpacing(comp.WORKSPACE_GAP if g==2 else 0);
        checks_widget.setVisible(g!=2); severity_bar.setVisible(g!=2); filters_widget.setVisible(g!=2); details_head.setVisible(g!=2); empty.hide(); axis_header.setVisible(g==2); legend_footer.setVisible(g==2); footer.setVisible(g!=2); mapmode.setChecked(False); maptools.hide(); maparea.hide(); previewbox.setVisible(g==2); location_card.setVisible(g==2); reset_preview(); rails.setVisible(g==2); locbar.setVisible(g==2); locations.setVisible(g==2); axisissues.setVisible(g==2); axisissues.setChecked(False); detail.setVisible(g!=2); grid.setVisible(g!=2); search.clear(); sev.setCurrentIndex(0); sync_segments(severity_buttons,0); master_filter.clear(); ui(master_filter,'addItem',tr('All masters')); fit_master_filter(); copy.setEnabled(False); grid.clear(); locations.clear(); notify('Variable Check',tr('Scan font to inspect all masters.')); text(scan_btn,tr('Scan Axes' if g==2 else 'Scan group')); state['busy']=False; options_changed()
        if g==2: setup_map()
        else: details()
    def identity(f):
        def native_id(o):
            try:
                v=engine.optional(o,'id'); return int(v) if not isinstance(v,bool) and int(v)>0 else None
            except (TypeError,ValueError,OverflowError): return None
        try: p=engine.optional(fl.flWorkspace.instance(),'currentPackage')
        except Exception: p=None
        return native_id(f),native_id(p)
    def same_font(job):
        f=fl.CurrentFont()
        if f is None: return False
        old=job['identity']; current=identity(f)
        if any(a is not None and b!=a for a,b in zip(old,current)): return False
        return any(a is not None and a==b for a,b in zip(old,current)) or f is job['font']
    controls=tabbuttons+list(checks.values())+[search,sev,master_filter,severity_bar,a_combo,b_combo,reload_pair,slice_only,locsearch,loctype,location_type_bar,clearcoord,axisissues,rails,view_bar,mapmode,maptools,maparea,previewbox]
    def lock(on):
        state['busy']=on
        if on: preview_timer.stop()
        for w in controls: w.setEnabled(not on)
        if not on: view_buttons[1].setEnabled(len(state['results'].get(7,{}).get('axes',[]))>=2)
        scan_btn.setEnabled(not on); scan_btn.setVisible(not on); cancel_btn.setVisible(on); progress.setVisible(on)
    def unlock():
        timer.stop(); j=state.pop('job',None); state['job']=None
        if j and j.get('steps') is not None: j['steps'].close()
        lock(False)
    def cancel():
        if state['job'] is None: return
        unlock(); state.update(results={},reports={},index={}); notify('Scan cancelled',tr('Scan cancelled. No partial results saved.')); copy.setEnabled(False); fill()
    def start_stage(j):
        k=j['queue'][j['pos']]; f,p=j['font'],j['pkg']; active_engine=engines[k]
        if k==0: steps=engine.quick_steps(f,p)
        elif k==3: steps=midpoint.scan_steps(f,p,fl,*j['pair'])
        elif k==5: steps=metric.scan_steps(f,p,include_bounds=False)
        else: steps=active_engine.scan_steps(f,p)
        j.update(steps=steps,started=time.monotonic(),timings={},phase='Setup')
    def scan():
        if state['job'] is not None: return
        queue=active()
        for i,w in checks.items(): text(w,tr(model.SELECTOR_NAMES[i]))
        if not queue: text(summary,tr('Select at least one check.')); return
        if 3 in queue and (not read(a_combo,'currentText','') or read(a_combo,'currentText','')==read(b_combo,'currentText','')): text(summary,tr('Select two distinct masters.')); return
        state.pop('drag_source_cache',None); state.update(custom_coordinates=None,preview_location=None,preview_sliders=[],sources={},results={},reports={},index={},shown={},entries=[],unknown=0,coords=None,kind=None); preview_timer.stop(); copy.setEnabled(False); grid.clear(); grid.setVisible(state['group']!=2); empty.hide(); locations.clear(); details();
        if state['group']==2: setup_map(); reset_preview()
        lock(True); progress.setRange(0,0); notify('Scanning',tr('Scan in progress…'))
        try:
            f=fl.CurrentFont()
            if f is None: raise RuntimeError('Open a font in FontLab before Scan')
            p=fl.flPackage(f); j=dict(font=f,pkg=p,before=engine.state(p),identity=identity(f),queue=queue,pos=0,steps=None,results={},pair=(str(read(a_combo,'currentText','')),str(read(b_combo,'currentText','')))); state['job']=j; start_stage(j); timer.start(1)
        except Exception as exc: fail(exc)
    def fail(exc):
        unlock(); state.update(results={},reports={},index={}); notify('Scan failed',tr('Scan failed: %s')%tr_message(exc),'warning'); copy.setEnabled(False); fill(); host.record_event('Variable Check','Group Scan','Failed',str(exc))
    def tick():
        j=state['job']
        if j is None: return
        try:
            if not bool(read(page,'isVisible',False)): cancel(); return
            if not same_font(j) or engine.state(j['pkg'])!=j['before']: raise RuntimeError('Active font or observed package state changed; scan stopped')
            deadline=time.monotonic()+.025; k=j['queue'][j['pos']]
            while True:
                start=time.monotonic()
                try: p=next(j['steps'])
                except StopIteration as exc:
                    j['timings'][j['phase']]=j['timings'].get(j['phase'],0)+time.monotonic()-start
                    if engine.state(j['pkg'])!=j['before']: raise RuntimeError('Observed package state changed; scan stopped')
                    result=exc.value; result['performance']={'scan wall seconds':round(time.monotonic()-j['started'],3),'engine seconds':round(sum(j['timings'].values()),3),'stages':{a:round(b,3) for a,b in j['timings'].items()}}; j['results'][k]=result; j['steps']=None; j['pos']+=1
                    if j['pos']<len(j['queue']): start_stage(j); progress.setRange(0,0); timer.start(1); return
                    state['scan_identity']=j['identity']; state['scan_pkg_state']=j['before']; unlock(); finish(j['results']); return
                j['timings'][j['phase']]=j['timings'].get(j['phase'],0)+time.monotonic()-start; j['phase']=p[0] if len(p)==3 else 'Reading master layers'
                if time.monotonic()>=deadline: break
            phase,done,total=p if len(p)==3 else ('Reading master layers',*p); text(summary,join_text(' · ',('%d/%d'%(j['pos']+1,len(j['queue'])),tr(names[k]),tr(phase),'%d/%d'%(done,total))))
            if total<=0 or phase in ('Checking master coordinates','Reading named instances'): progress.setRange(0,0)
            else: progress.setRange(0,total); progress.setValue(max(0,min(done,total)))
            timer.start(1)
        except Exception as exc: fail(exc)
    def finish(results):
        state['busy']=True; state['results']=results; state['index']=model.index_results(results,engines)
        for k,r in results.items():
            report=reporting.format_report(engines[k],audit_names[k],r,engines,grouping); report=report.split('\n',1)[0]+'\nPerformance: '+str(r['performance'])+'\n'+report.split('\n',1)[1]; state['reports'][k]=report
        first=next(iter(results.values())); master_filter.clear(); ui(master_filter,'addItem',tr('All masters'))
        for m in first['masters']: master_filter.addItem(m); master_filter.setItemData(int(read(master_filter,'count',1))-1,m,QtCore.Qt.ToolTipRole)
        fit_master_filter(first['masters'])
        reviews=sum(any(r[4]=='Review' for r in rs) for rs in state['index'].values()); infos=sum(any(r[4]=='Info' for r in rs) for rs in state['index'].values()); text(summary,tr('%d glyphs · %d masters · %d review · %d info')%(first['glyphs'],(len(set(first['edge'][:2])) if set(results)=={3} and 'edge' in first else len(first['masters'])),reviews,infos))
        state['busy']=False; copy.setEnabled(True)
        if 2 in results: state['sources']=grouping.summarize(results[2])['links']
        else: state['sources']={}
        if 7 in results:
            state['entries'],state['unknown']=views.axis_entries(results[7],axes.parse_location); setup_map(); count=sum(model.severity(row[2],axes.OK)=='Review' for row in axes.issues(first)); notify('Designspace',tr('%d axes · %d masters · %d instances · %d to review')%(len(results[7]['axes']),len(first['masters']),first['stats'].get('instances read',0),count),'warning' if count else 'success');
        else:
            for selector in model.SELECTORS[state['group']]:
                if set(model.SELECTOR_ENGINES[selector])<=set(results): text(checks[selector],tr(model.SELECTOR_NAMES[selector])+' (%d)'%model.review_count(state['index'],selector))
            fill(); update_summary()
        report=group_report(); host.record_event('Variable Check','Group Scan','Review' if reviews else 'Completed',str(read(summary,'text','')),report)
    def group_report():
        return 'Variable Check: original engine reports (sparse Master slots summarized by master). UI treats sparse layers, nested/transformed components, explicit pair differences and unrepresented designspace corners as Info, not proven errors. Duplicate Unicode and Unicode inventory are omitted from the compatibility workspace (original report retained). Identical evidence and sparse slots are deduplicated in the workspace. Engine sections retain original status names/counts.\n\n'+'\n\n'.join(state['reports'].values())
    def copy_report():
        if state['reports']: ui(read(Q.QApplication,'clipboard'),'setText',group_report())
    timer.timeout.connect(tick); grid.currentItemChanged.connect(select_detail); locations.currentItemChanged.connect(location_detail); locations.itemClicked.connect(preview_master_click); axisissues.toggled.connect(axis_issue_toggle); slice_only.toggled.connect(lambda *a:(state.update(coords=None,kind=None,map_selected=None),draw_map() if bool(read(mapmode,'isChecked',False)) else build_rails())); locsearch.textChanged.connect(fill_locations); loctype.currentIndexChanged.connect(fill_locations)
    for w,signal in ((search,'textChanged'),(sev,'currentIndexChanged'),(master_filter,'currentIndexChanged')): getattr(w,signal).connect(lambda *a:fill())
    mapmode.toggled.connect(update_axis_view); mapx.currentIndexChanged.connect(lambda *a:map_pair_changed(0)); mapy.currentIndexChanged.connect(lambda *a:map_pair_changed(1)); preview_timer.timeout.connect(draw_preview); pvinput.textChanged.connect(sample_changed); pvinput.returnPressed.connect(lambda *a:schedule_preview(0)); pvoutline.toggled.connect(lambda *a:schedule_preview(0));
    a_combo.currentIndexChanged.connect(parameter_changed); b_combo.currentIndexChanged.connect(parameter_changed)
    switch(0)
    return page
