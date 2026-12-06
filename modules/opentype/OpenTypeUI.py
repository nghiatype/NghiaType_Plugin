# -*- coding: utf-8 -*-
"""Independent PythonQt workspace; Alpha 35: source feature order draft and verified text writer."""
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

import sys as _nt_sys

def _nt_color(value):
    return _nt_sys.__dict__.get('_nghiatype_ui_colorize', str)(value)

import os
import importlib.util
import re
import html



def class_link_available(engine, data, tag, is_draft=False):
    """Show actual editable native pairs, or valid new 1:1 class mapping UI."""
    if not data or not tag or is_lookup_key(tag) or tag in ('kern', '__prefix__', '__lookup__'):
        return False
    visible = engine.visible_classes(data)
    if len(visible) < 2:
        return False
    if any(t == tag and a != b and a in visible and b in visible
           for t, a, b in data.get('pairs', [])):
        return True
    if not is_draft:
        return False
    # Ligatures need sequences, not generic one-to-one class substitutions.
    if tag in ('liga', 'dlig', 'hlig', 'rlig'):
        return False
    return tag in engine.DIRECT_TAGS or tag == 'aalt' or tag not in engine.FEATURE_NAMES


def resolve_class_link(data, key, other, tag):
    """Return (source, target, existing) for the selected pair, without writing FEA.

    Prefer the actual rule in the selected feature. If it is a new link,
    retain an unambiguous direction already known for the same pair; otherwise
    use reference -> edited class, explicitly as a draft.
    """
    classes = data.get('classes', {})
    if not tag or tag == 'kern' or key == other or key not in classes or other not in classes:
        return None
    matches = [(t, a, b) for t, a, b in data.get('pairs', [])
               if {a, b} == {key, other} and t != 'kern']
    exact = {(a, b) for t, a, b in matches if t == tag}
    if len(exact) > 1:
        return None  # Both directions occur; no single rule describes this pair.
    if exact:
        a, b = next(iter(exact)); return a, b, True
    known = {(a, b) for _, a, b in matches}
    a, b = next(iter(known)) if len(known) == 1 else (other, key)
    return a, b, False


def plan_class_alignment(engine, data, tag, key, other, current, reference):
    """Return (draft, message); never write, or guess an unknown mapping.

    For source-side editing, use forward expectations. Keep already-correct
    positions and only permute the remaining members into matching slots.
    Repeated destinations do not require a unique inverse mapping.
    """
    current=list(current); reference=list(reference)
    link=resolve_class_link(data,key,other,tag)
    if not link or not reference:
        return current, 'Auto Align: choose a valid reference and feature.'
    a,b,_=link
    if key==a:
        if len(current)!=len(reference):
            return current, 'Auto Align: class lengths differ. Add or remove members first.'
        expected=engine.mapping_expectations(data,tag,a,b,a,current,reference)
        if any(v is None for v in expected):
            return current, 'Auto Align: some source mappings are uncertain. Edit manually.'
        aligned=list(current); pending={}; slots=[]
        for i,(glyph,wanted,actual) in enumerate(zip(current,expected,reference)):
            if wanted!=actual:
                pending.setdefault(wanted,[]).append(glyph); slots.append(i)
        for i in slots:
            queue=pending.get(reference[i],[])
            if not queue:
                return current, 'Auto Align: members cannot match the reference. Edit manually.'
            aligned[i]=queue.pop(0)
        if any(pending.values()):
            return current, 'Auto Align: unmatched members remain. Edit manually.'
        # Independent final forward check; no mutation if the result is uncertain.
        if engine.mapping_expectations(data,tag,a,b,a,aligned,reference)!=reference:
            return current, 'Auto Align: mapping could not be verified. Draft unchanged.'
    else:
        expected=engine.mapping_expectations(data,tag,a,b,a,reference,current)
        remaining=list(current); aligned=[]
        for glyph in expected:
            if glyph is None or glyph not in remaining:
                return current, 'Auto Align: incomplete or uncertain mapping. Edit missing members manually.'
            aligned.append(glyph); remaining.remove(glyph)
        aligned+=remaining
    changed=sum(x!=y for x,y in zip(current,aligned))
    if not changed:
        return current, 'Auto Align: already aligned. No changes needed.'
    return aligned, 'Auto Align: %d positions corrected in draft. Review order to apply.' % changed


# UI categories are semantic, not severity or shaping execution order.
GROUPS = {
    'Header / Prefix': ('#F5EBF2','#514154'),
    'Shared Lookups': ('#E3EFFB','#01579B'),
    'Alternates & Stylistic': ('#F2DBF3','#5A3364'),
    'Ligatures': ('#DCEFE8','#17634F'),
    'Figures': ('#FFF0D8','#805000'),
    'Language & Context': ('#E3EFFB','#01579B'),
    'Positioning': ('#E5E3FA','#49438A'),
    'Other features': ('#F0E5EC','#514154'),
}
LEVELS = {'Error':('#FFDAD6','#93000A'),'Review':('#FFF0D8','#8C3D00'),
          'Suggestion':('#E3EFFB','#01579B'),'Info':('#E3EFFB','#01579B'),
          'Incomplete':('#FFF0D8','#8C3D00'),'Passed':('#E3F2E5','#2E7D32')}

def is_lookup_key(tag):
    return bool(tag and str(tag).startswith('lookup:'))

def lookup_selection(keys, preferred=''):
    return preferred if preferred in keys else (keys[0] if keys else '')

def fea_markup(code, family="Cascadia Mono"):
    # Escape first by token, so comments and glyph names cannot inject HTML.
    pattern=r'#[^\n]*|"(?:\\.|[^"\\])*"|@[\w.\-]+|\b(?:feature|lookup|sub|substitute|by|from|pos|position|languagesystem|script|language|lookupflag|markClass|ignore|rsub|useExtension)\b'
    parts=[]; start=0
    for m in re.finditer(pattern,code):
        parts.append(html.escape(code[start:m.start()])); token=m.group()
        color='#796B78' if token.startswith('#') else '#17634F' if token.startswith('"') else '#805000' if token.startswith('@') else _nt_color('#5A3364')
        parts.append('<span style="color:'+color+'">'+html.escape(token)+'</span>'); start=m.end()
    parts.append(html.escape(code[start:])); return '<pre style="white-space:pre-wrap;margin:0;font-family:'+html.escape(family,quote=True)+';font-size:12px;">'+''.join(parts)+'</pre>'

def feature_group(tag):
    if is_lookup_key(tag): return 'Shared Lookups'
    if tag=='__prefix__': return 'Header / Prefix'
    if tag=='__lookup__': return 'Shared Lookups'
    if tag in ('liga','dlig','hlig','rlig','clig'): return 'Ligatures'
    if tag in ('ordn','frac','afrc','onum','lnum','tnum','pnum','numr','dnom','sups','subs','sinf','zero'): return 'Figures'
    if tag in ('locl','calt','ccmp','rclt'): return 'Language & Context'
    if tag in ('mark','mkmk','curs','dist','abvm','blwm','kern'): return 'Positioning'
    if tag in ('aalt','salt','smcp','c2sc','case','hist','swsh','titl','c2pc','pcap') or re.fullmatch(r'(ss|cv)\d\d',tag): return 'Alternates & Stylistic'
    return 'Other features'

def shared_lookups(engine,d):
    # Include prefix definitions, even unused ones, except known kern-only definitions.
    kern_refs=set(re.findall(r'\blookup\s+([\w.\-]+)',engine.clean(d['features'].get('kern',''))))
    return {n:v for n,v in d.get('lookups',{}).items() if v['origin']=='FEA prefix' and
            (any(t!='kern' for t in v['used']) or (not v['used'] and n not in kern_refs and not n.startswith('kern_')))}

def lookup_span(engine, prefix, name):
    # Mask comments/strings while locating balanced braces; retain original code.
    masked=engine.clean(prefix)
    m=re.search(r'\blookup\s+'+re.escape(name)+r'\s*(?:useExtension\s*)?\{',masked)
    if not m:return None
    depth=1
    for brace in re.finditer(r'[{}]',masked[m.end():]):
        depth+=1 if brace.group()=='{' else -1
        if depth==0:
            end=m.end()+brace.end(); tail=re.match(r'\s*'+re.escape(name)+r'\s*;',masked[end:])
            return (m.start(),end+(tail.end() if tail else 0))
    return None

def lookup_source(engine,prefix,name):
    bounds=lookup_span(engine,prefix,name)
    return prefix[bounds[0]:bounds[1]] if bounds else ''

def lookup_rows(nodes):
    rows=[]
    for head,children in nodes:
        if children is not None:
            rows.extend(lookup_rows(children)); continue
        m=re.fullmatch(r'(?:sub|substitute)\s+(.+?)\s+(by|from)\s+(.+)',head,re.S)
        if m and "'" not in head:
            a,op,b=m.groups(); kind='Alternate' if op=='from' else 'Class mapping' if any(x.startswith(('@','[')) for x in (a,b)) else 'Multiple' if len(b.split())>1 else 'Ligature' if len(a.split())>1 else 'Single'
            rows.append((a,b,kind))
        elif re.match(r'(?:pos|position|enum\s+pos)\b',head): rows.append((head,'\u2014','Positioning'))
        elif "'" in head and re.match(r'(?:sub|substitute|rsub|reversesub|ignore)\b',head): rows.append((head,'\u2014','Contextual'))
        elif head.startswith('lookup '): rows.append((head,'\u2014','Lookup reference'))
        elif head.startswith('ignore '): rows.append((head,'\u2014','Exception'))
        elif head and not head.startswith(('script ','language ','lookupflag ','markClass ','subtable','name ','parameters ')): rows.append((head,'\u2014','Other statement'))
    return rows

def fea_blocks(d,order):
    # Preserve original text. New drafts have no committed FEA and are not invented.
    blocks=[]
    if d.get('prefix'): blocks.append(('__prefix__','Pinned',d['prefix']))
    for i,tag in enumerate(order,1):
        if tag=='kern' or tag not in d['features']:continue
        code=d['features'][tag]
        if not re.match(r'^\s*feature\s+'+re.escape(tag)+r'\b',re.sub(r'#[^\n]*','',code)): code='feature '+tag+' {\n'+code+'\n} '+tag+';'
        blocks.append((tag,'#'+str(i),code))
    return blocks


def browse_fea_blocks(engine,d,order):
    raw=fea_blocks(d,order); prefix=d.get('prefix',''); spans=[]
    for name in shared_lookups(engine,d):
        bounds=lookup_span(engine,prefix,name)
        if bounds: spans.append((bounds[0],bounds[1],name))
    spans.sort(); rest=[]; start=0; out=[]
    for i,(a,b,name) in enumerate(spans,1):
        if a<start: continue
        rest.append(prefix[start:a]); start=b
        out.append(('lookup:'+name,'L'+str(i),prefix[a:b]))
    rest.append(prefix[start:]); residual=''.join(rest)
    return ([('__prefix__','Pinned',residual)] if residual.strip() else [])+out+[x for x in raw if x[0]!='__prefix__']

def active_font_identity(fontlab, font, read):
    """Capture documented native identity, not Python wrapper identity."""
    import ntpath
    def native_id(obj, name):
        value=read(obj,name,None)
        if isinstance(value,bool): return None
        try:
            value=int(value)
            return value if value>0 else None
        except (TypeError,ValueError,OverflowError): return None
    raw=read(font,'path',None)
    path=ntpath.normcase(ntpath.normpath(raw)) if isinstance(raw,str) and raw.strip() and ntpath.isabs(raw) else None
    try: package=read(fontlab.flWorkspace.instance(),'currentPackage',None)
    except Exception: package=None
    return (native_id(font,'id'),native_id(package,'id'),path)


def same_active_font(old, current, old_identity, current_identity):
    if old is None or current is None: return False
    old_id,old_package,old_path=old_identity
    new_id,new_package,new_path=current_identity
    # Native package identity wins over Python wrapper equality. Never accept
    # a known mismatch, even if two documents have identical file names.
    for a,b in ((old_id,new_id),(old_package,new_package),(old_path,new_path)):
        if a is not None and b is not None and a!=b: return False
    if old_id is not None and old_id==new_id: return True
    if old_package is not None and old_package==new_package: return True
    if old_path is not None and old_path==new_path: return True
    return old is current


def create_tab(host, fontlab, QtCore, QtGui):
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'OpenTypeEngine.py')
    spec=importlib.util.spec_from_file_location('_nghiatype_ot_engine',path)
    engine=importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)
    q=engine.read_qt_value
    class OpenTypePage(QtGui.QWidget):
        def sync_header_height(self):
            # Same mechanism used by the working Glyph Studio module.
            try:
                brand = getattr(host, 'sidebar_brand', None)
                height = int(q(brand, 'height', 0) or 0)
                band = getattr(self, '_ot_header', None)
                if band is not None and height >= 60 and int(q(band, 'height', 0)) != height:
                    band.setFixedHeight(height)
            except Exception:
                pass
        def showEvent(self, event):
            try: QtGui.QWidget.showEvent(self, event)
            except Exception: pass
            self.sync_header_height()
            try: QtCore.QTimer.singleShot(0, self.sync_header_height)
            except Exception: pass
        def resizeEvent(self, event):
            try: QtGui.QWidget.resizeEvent(self, event)
            except Exception: pass
            self.sync_header_height()

    def system_icon_family():
        family=str(getattr(host,'system_icon_font_family','') or '')
        try:
            installed={str(n).casefold():str(n) for n in q(QtGui.QFontDatabase(),'families',[]) or []}
            for desired in ('Segoe Fluent Icons','Segoe MDL2 Assets'):
                if desired.casefold() in installed: return installed[desired.casefold()]
        except Exception: pass
        return family
    icon_family=system_icon_family()

    def installed_font(*choices):
        try:
            families={str(n).casefold():str(n) for n in q(QtGui.QFontDatabase(),'families',[]) or []}
            for name in choices:
                if name.casefold() in families: return families[name.casefold()]
        except Exception: pass
        return choices[0]
    ui_family=host.ui_font_family
    code_family=host.code_font_family
    def code_font():
        return host.theme.native_font(QtGui, code_family, 12)
    def code_editor(w):
        w.setFont(code_font())
        w.setStyleSheet('QPlainTextEdit {font-family:"'+code_family+'";font-size:12px;}')
        return w

    class OpenTypeComboBox(QtGui.QComboBox):
        # Reuse Glyph Studio's painted chevron, with no native Windows frame.
        def showPopup(self):
            host.components.prepare_combo_popup(self,QtCore,QtGui)
            QtGui.QComboBox.showPopup(self)
            host.components.finish_combo_popup(self,QtCore,QtGui)
        def paintEvent(self, event):
            QtGui.QComboBox.paintEvent(self, event)
            painter = None
            try:
                painter = QtGui.QPainter(self)
                painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
                # Linked selectors keep the complete model text/key. Redraw only
                # the closed control's label with a font-measured ellipsis.
                if getattr(self, '_elide_link_text', False):
                    width = int(q(self, 'width', 0)); height = int(q(self, 'height', 0))
                    rect = QtCore.QRect(8, 4, max(0, width-34), max(0, height-8))
                    painter.save()
                    try:
                        painter.setClipRect(rect)
                        painter.fillRect(rect, QtGui.QColor(_nt_color('#FBF1F8')))
                        font = host.theme.native_font(QtGui, ui_family, 13)
                        painter.setFont(font)
                        painter.setPen(QtGui.QColor(_nt_color('#5A3364') if q(self,'isEnabled',True) else _nt_color('#988E97')))
                        full = str(q(self,'currentText','') or '')
                        text = QtGui.QFontMetrics(font).elidedText(full, QtCore.Qt.ElideRight, int(q(rect,'width',0)))
                        painter.drawText(rect, QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, text)
                    finally:
                        painter.restore()
                pen = QtGui.QPen(QtGui.QColor(_nt_color('#6A596C'))); pen.setWidth(2)
                painter.setPen(pen)
                cx = int(q(self, 'width', 0)) - 15
                cy = int(q(self, 'height', 0)) // 2
                if icon_family:
                    painter.setRenderHint(QtGui.QPainter.TextAntialiasing, True)
                    painter.setFont(system_font(15))
                    painter.setPen(QtGui.QColor(_nt_color('#988E97') if not q(self,'isEnabled',True) else _nt_color('#6A596C')))
                    painter.drawText(QtCore.QRect(cx-10,cy-10,20,20),QtCore.Qt.AlignCenter,'\uE70D')
                else:
                    painter.drawLine(cx-4, cy-2, cx, cy+2)
                    painter.drawLine(cx, cy+2, cx+4, cy-2)
            except Exception:
                pass
            finally:
                if painter is not None:
                    try: painter.end()
                    except Exception: pass

    def combo_box():
        w = OpenTypeComboBox(); w.setObjectName('otCombo'); w.setFixedHeight(host.components.ACTION)
        host.components.combo_popup(w,QtCore,QtGui,ui_family)
        return w

    page=OpenTypePage(); outer=QtGui.QVBoxLayout(page); outer.setSpacing(0); outer.setContentsMargins(0,0,0,0)
    state={'data':None,'feature':None,'class':None,'filter':'All','font':None,'font_identity':(None,None,None),'paths':{},'choices':{},'manual':{},'changes':{},'filling':False,'links':{},'pairs':{},'write_to':{},'building_links':False,'feature_order':[],'draft_features':set(),'draft_names':{},'rebuilding':False,'editing_features':False,'feature_order_pending':False}
    titles = {'aalt':'Access All Alternates','liga':'Standard Ligatures','dlig':'Discretionary Ligatures','locl':'Localized Forms','smcp':'Small Capitals','c2sc':'Capitals to Small Caps','salt':'Stylistic Alternates','ordn':'Ordinals','frac':'Fractions','numr':'Numerators','dnom':'Denominators','kern':'Kerning','mark':'Mark Positioning','mkmk':'Mark to Mark','onum':'Oldstyle Figures','tnum':'Tabular Figures','pnum':'Proportional Figures','lnum':'Lining Figures'}
    feature_descriptions = {
        'aalt': 'Makes alternate glyph forms available in glyph palettes.',
        'afrc': 'Uses alternate fraction forms, such as stacked fractions.',
        'c2sc': 'Replaces uppercase letters with small capitals.',
        'calt': 'Applies contextual alternates based on surrounding glyphs.',
        'case': 'Shifts punctuation and symbols vertically to align with all-caps text.',
        'ccmp': 'Combines or splits glyphs for correct text shaping.',
        'clig': 'Applies ligatures based on surrounding glyphs.',
        'cpsp': 'Adjusts spacing for capital letters.',
        'dlig': 'Substitutes optional decorative ligatures (e.g. st, ct) when enabled.',
        'dnom': 'Uses denominator forms for fractions.',
        'fina': 'Uses final forms at the end of a joining sequence.',
        'frac': 'Converts slash-separated digits (1/2) into diagonal fractions.',
        'hist': 'Uses historical glyph forms.',
        'hlig': 'Uses historical ligatures.',
        'init': 'Uses initial forms at the beginning of a joining sequence.',
        'kern': 'Adjusts horizontal spacing between specific glyph pairs (GPOS lookup).',
        'liga': 'Replaces standard letter combinations (fi, fl, ffi) with single ligature glyphs.',
        'lnum': 'Uses lining (cap-height) figures aligned with uppercase letters.',
        'locl': 'Substitutes language-specific glyph forms based on text locale.',
        'mark': 'Positions combining marks relative to base glyphs.',
        'medi': 'Uses medial forms inside a joining sequence.',
        'mkmk': 'Positions combining marks relative to other marks.',
        'numr': 'Uses numerator forms for fractions.',
        'onum': 'Uses oldstyle (lowercase-height) figures with ascenders and descenders.',
        'ordn': 'Formats ordinal indicators (1st, 2nd) using raised superscript forms.',
        'ornm': 'Provides ornamental glyph forms.',
        'pnum': 'Uses proportional-width figures for natural body text spacing.',
        'rclt': 'Applies contextual substitutions required for shaping.',
        'rlig': 'Applies ligatures required for correct shaping.',
        'salt': 'Swaps default glyphs with stylistic alternates across the font.',
        'sinf': 'Uses scientific inferior forms.',
        'size': 'Specifies the intended point size and usable size range of the font.',
        'smcp': 'Replaces lowercase letters with small capitals.',
        'ss01': 'Applies Stylistic Set 1 alternate forms when toggled by the user.',
        'ss02': 'Applies Stylistic Set 2 alternate forms when toggled by the user.',
        'subs': 'Uses lowered subscript forms.',
        'sups': 'Uses raised superscript forms.',
        'swsh': 'Uses decorative swash forms.',
        'titl': 'Uses alternate forms designed for titles.',
        'tnum': 'Uses fixed-width tabular figures for aligned columns and tables.',
        'zero': 'Replaces zero with a slashed form.',
    }
    feature_descriptions.update(("ss%02d"%i, "Applies alternate glyph forms from stylistic set %d."%i) for i in range(1,21))
    feature_descriptions.update(("cv%02d"%i, "Offers alternative forms for selected characters (variant %d)."%i) for i in range(1,100))
    def standard_feature_title(tag):
        # Feature names are reference terminology, not localized UI strings.
        if tag == 'rclt': return 'Required Contextual Alternates'
        if re.fullmatch(r'ss(?:0[1-9]|1[0-9]|20)', tag): return 'Stylistic Set %d' % int(tag[2:])
        if re.fullmatch(r'cv(?:0[1-9]|[1-9][0-9])', tag): return 'Character Variant %d' % int(tag[2:])
        return engine.FEATURE_NAMES.get(tag,titles.get(tag,'OpenType feature'))
    def localized_description(tag):
        if re.fullmatch(r'ss(?:0[1-9]|1[0-9]|20)', tag): return _nt_tr('Applies alternate glyph forms from stylistic set %d.') % int(tag[2:])
        if re.fullmatch(r'cv(?:0[1-9]|[1-9][0-9])', tag): return _nt_tr('Offers alternative forms for selected characters (variant %d).') % int(tag[2:])
        return _nt_tr(feature_descriptions.get(tag,'Custom feature. Inspect its rules or FEA source.'))
    def title(tag):
        if tag=='__lookup__': return 'Shared Lookups'
        if tag=='__prefix__': return 'Language Systems'
        d=state.get('data') or {}
        name=state['draft_names'].get(tag) or engine.stylistic_display_name(tag,d.get('features',{}).get(tag))
        return name or standard_feature_title(tag)
    panel_css = _nt_color(host.theme.MASTER_STYLE)

    # Scope typography to this page; do not change QApplication or other Studios.
    page.setObjectName('otPage')
    ui_font=host.theme.native_font(QtGui, ui_family, 12)
    if ui_family.casefold()=='segoe ui variable':
        try: ui_font.setStyleName('Display')
        except Exception: pass
    page.setFont(ui_font)
    page.setStyleSheet(host.theme.ui_typography(ui_family)+panel_css)
    def label(s):
        w=_nt_new(QtGui.QLabel, _nt_tr(s)); w.setWordWrap(True); w.setStyleSheet(_nt_color('color:#514154;background:transparent;border:0;font-size:12px;')); return w
    def heading(s):
        w=_nt_new(QtGui.QLabel, _nt_tr(s)); w.setObjectName('otCardTitle'); return w
    def metric(parent, text):
        w=QtGui.QFrame(); w.setObjectName('otMetric'); v=QtGui.QVBoxLayout(w); v.setContentsMargins(13,9,13,9); v.setSpacing(2)
        name=_nt_new(QtGui.QLabel, text); name.setObjectName('otMetricLabel'); value=_nt_new(QtGui.QLabel, '-'); value.setObjectName('otMetricValue'); v.addWidget(name); v.addWidget(value); parent.addWidget(w,1); return value
    def button(s,fn,primary=False):
        w=_nt_new(QtGui.QPushButton, _nt_tr(s)); w.clicked.connect(lambda *args: fn()); w.setSizePolicy(QtGui.QSizePolicy.Maximum,QtGui.QSizePolicy.Fixed)
        w.setObjectName('otPrimary' if primary else 'otSecondary')
        return action_control(w,primary)
    def fixed_control(w, height, css):
        # Qt QSS min/max-height affect QWidget geometry after polish. Use the
        # same content-box and widget height, not min-height:0 on a fixed button.
        w.setStyleSheet(css)
        w.ensurePolished()
        w.setFixedHeight(height)
        w.setSizePolicy(QtGui.QSizePolicy.Minimum,QtGui.QSizePolicy.Fixed)
        return w
    def action_control(w, primary=False):
        height=host.components.ACTION
        content=height-2  # one-pixel border on both edges, no vertical padding
        selector='QPushButton#'+str(q(w,'objectName',''))
        bg,fg,border,weight,hover=((_nt_color('#5A3364'),'#FFFFFF',_nt_color('#5A3364'),'normal',_nt_color('#5F3869')) if primary else
                                  ('#FFFFFF',_nt_color('#5A3364'),_nt_color('#CFC3CD'),'normal',_nt_color('#F5EBF2')))
        css=(selector+' {background:%s;color:%s;border:1px solid %s;'
             'border-radius:8px;padding:0px 12px;min-height:%dpx;max-height:%dpx;'
             'font-size:13px;font-weight:%s;}' % (bg,fg,border,content,content,weight)
             +selector+':hover:!disabled {background:%s;}'%hover
             +selector+_nt_color(':checked {background:#F2DBF3;color:#431E4C;border-color:#5A3364;}')
             +selector+_nt_color(':disabled {background:#EAE0E7;color:#988E97;border-color:#EAE0E7;}'))
        return fixed_control(w,height,css)
    def filter_control(w, height=30):
        # Filter chips are not action buttons. Match the original OT pills.
        css=(_nt_color('QPushButton#otFilter {background:#F5EBF2;color:#514154;'
             'border:0;border-radius:%dpx;padding:0px 12px;'
             'min-height:%dpx;max-height:%dpx;font-size:12px;font-weight:normal;}'
             'QPushButton#otFilter:checked {background:#5A3364;color:#FFFFFF;}'
             'QPushButton#otFilter:hover:!checked {background:#EAE0E7;}'))%(height//2,height,height)
        return fixed_control(w,height,css)
    class SingleLineLabel(QtGui.QLabel):
        # Keep the complete value in QLabel.text() and elide only at paint time.
        def paintEvent(self, event):
            painter=None
            try:
                rect=q(self,'contentsRect')
                font=q(self,'font')
                fm=QtGui.QFontMetrics(font)
                text=fm.elidedText(str(q(self,'text','')),QtCore.Qt.ElideRight,max(0,int(q(rect,'width',0))))
                painter=QtGui.QPainter(self)
                painter.setFont(font)
                painter.setPen(QtGui.QColor(self.ink))
                painter.drawText(rect,QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter,text)
            except Exception:
                if painter is not None:
                    painter.end(); painter=None
                QtGui.QLabel.paintEvent(self,event)
            finally:
                if painter is not None: painter.end()
    def single_line(text, pixels=12, bold=False, code=False, color=None):
        w=SingleLineLabel(text); w.ink=color or _nt_color('#514154')
        w.setFont(host.theme.native_font(QtGui,code_family if code else ui_family,pixels,bold))
        w.setWordWrap(False); w.setMinimumWidth(0)
        w.setSizePolicy(QtGui.QSizePolicy.Ignored,QtGui.QSizePolicy.Fixed)
        w.setFixedHeight(max(20,pixels+8))
        return w
    def divider_vertical():
        w=QtGui.QFrame(); w.setFixedSize(1,22)
        w.setStyleSheet(_nt_color('background:#CFC3CD;border:0;'))
        return w
    def small_caption(text):
        w=label(text); w.setWordWrap(False)
        w.setStyleSheet(_nt_color('QLabel {background:transparent;border:0;color:#514154;font-size:11px;font-weight:600;}'))
        return w
    def system_font(px):
        f=QtGui.QFont(icon_family); f.setPixelSize(int(px)); f.setWeight(QtGui.QFont.Normal)
        # Avoid RGB subpixel fringes on transparent icons / scaled displays.
        try: f.setStyleStrategy(QtGui.QFont.PreferAntialias | QtGui.QFont.NoSubpixelAntialias)
        except Exception: pass
        return f
    icon_cache={}
    def system_icon(code, color, size=16):
        key=(code,color,size,_nt_color('#988E97'))
        if key in icon_cache: return icon_cache[key]
        icon=QtGui.QIcon()
        if not icon_family: return icon
        for scale in (1.0,1.25,1.5,1.75,2.0,2.5,3.0,4.0):
            pixels=int(round(size*scale))
            for mode, ink in ((QtGui.QIcon.Normal,color),(QtGui.QIcon.Disabled,_nt_color('#988E97'))):
                pix=QtGui.QPixmap(pixels,pixels); pix.fill(QtCore.Qt.transparent)
                painter=QtGui.QPainter(pix)
                try:
                    painter.setRenderHint(QtGui.QPainter.Antialiasing,True)
                    painter.setRenderHint(QtGui.QPainter.TextAntialiasing,True)
                    font=system_font(round(pixels*0.82))
                    # Fill the actual system glyph outline, not RGB-antialiased text.
                    try:
                        path=QtGui.QPainterPath(); path.addText(0.0,0.0,font,code)
                        bounds=q(path,'boundingRect')
                        if q(path,'isEmpty',True): raise ValueError('empty icon outline')
                        painter.translate((pixels-float(q(bounds,'width',0)))/2-float(q(bounds,'x',0)),(pixels-float(q(bounds,'height',0)))/2-float(q(bounds,'y',0)))
                        painter.fillPath(path,QtGui.QBrush(QtGui.QColor(ink)))
                    except Exception:
                        painter.resetTransform(); painter.setFont(font); painter.setPen(QtGui.QColor(ink))
                        painter.drawText(QtCore.QRect(0,0,pixels,pixels),QtCore.Qt.AlignCenter,code)
                finally: painter.end()
                # Physical pixels must be tagged with their DPR; otherwise Qt
                # treats every variant as a different logical icon size.
                try: pix.setDevicePixelRatio(scale)
                except Exception:
                    if scale!=1.0: continue
                icon.addPixmap(pix,mode,QtGui.QIcon.Off)
                icon.addPixmap(pix,mode,QtGui.QIcon.On)
        icon_cache[key]=icon
        live = _nt_sys.__dict__.get("_nghiatype_live_theme")
        if live is not None:
            live.remember_icon(icon, lambda new: system_icon(code,new,size), color)
        return icon
    def set_system_icon(w, code, color, size=16):
        if not icon_family: return
        w.setIcon(system_icon(code,color,size)); w.setIconSize(QtCore.QSize(size,size))
    def icon_label(code,color=None,size=16,fallback=''):
        color = color or _nt_color('#5A3364')
        w=_nt_new(QtGui.QLabel, code if icon_family else fallback)
        w.setAlignment(QtCore.Qt.AlignCenter); w.setFixedSize(size+4,size+4)
        if icon_family: w.setFont(system_font(size))
        w.setStyleSheet('QLabel {background:transparent;border:0;padding:0;color:%s;font-size:%dpx;font-weight:normal;%s}'%(color,size,('font-family:"'+icon_family+'";') if icon_family else ''))
        return w
    def icon_button(w,code,color,description):
        # Keep normal button text and shell sizing; icon is supplementary.
        _nt_ui(w, 'setText', description); _nt_ui(w, 'setToolTip', description); w.setAccessibleName(description)
        set_system_icon(w,code,color,16)
    def update_review_label(description):
        _nt_ui(review_button, 'setText', description); _nt_ui(review_button, 'setToolTip', description); review_button.setAccessibleName(description)
    def panel(parent,stretch):
        w=QtGui.QFrame(); w.setObjectName('otPanel'); l=QtGui.QVBoxLayout(w); l.setContentsMargins(12,12,12,12); l.setSpacing(8); parent.addWidget(w,stretch); return l
    def table(headers):
        t=QtGui.QTableWidget(); t.setColumnCount(len(headers)); _nt_ui(t, 'setHorizontalHeaderLabels', headers)
        t.setEditTriggers(QtGui.QAbstractItemView.NoEditTriggers); t.setSelectionBehavior(QtGui.QAbstractItemView.SelectRows); t.setSelectionMode(QtGui.QAbstractItemView.SingleSelection)
        t.setShowGrid(False); t.setAlternatingRowColors(True); t.verticalHeader().hide(); t.verticalHeader().setDefaultSectionSize(host.components.ROW)
        t.setFont(host.theme.native_font(QtGui, ui_family, host.components.ROW_TEXT, False))
        h=t.horizontalHeader(); h.setStretchLastSection(False)
        h.setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
        # Explicit widget-local style wins over shell header rounding and inactive selection.
        h.setStyleSheet(_nt_color("QHeaderView {background:#FBF1F8;border:0;border-radius:0px;} QHeaderView::section, QHeaderView::section:first, QHeaderView::section:last, QHeaderView::section:only-one {background:#FBF1F8;color:#514154;border:0;border-radius:0px;border-top-left-radius:0px;border-top-right-radius:0px;border-bottom:1px solid #CFC3CD;padding:7px 10px;font-size:11px;font-weight:600;}"))
        t.setStyleSheet(_nt_color("QTableWidget {background:#FFFFFF;alternate-background-color:#FBF1F8;border:0;border-radius:0px;outline:0;selection-background-color:#FBD7FF;selection-color:#431E4C;font-family:\"")+ui_family+_nt_color("\";font-size:13px;} QTableWidget::item {padding:0px 10px;border-bottom:1px solid #F0E5EC;} QTableWidget::item:hover {background:#FBF1F8;} QTableWidget::item:selected, QTableWidget::item:selected:active, QTableWidget::item:selected:!active {background:#FBD7FF;color:#431E4C;}"))
        try:h.setSectionResizeMode(QtGui.QHeaderView.Stretch)
        except Exception:
            try:h.setResizeMode(QtGui.QHeaderView.Stretch)
            except Exception:h.setStretchLastSection(True)
        return t
    def status_icon_spec(kind):
        return host.components.status_spec(kind, host.theme_colors)
    def rule_status_text(item):
        return str(item.data(QtCore.Qt.UserRole) or q(item,'text','')) if item is not None else ''
    def render_rule_status(item, kind):
        if not kind:return
        visible_kind='Missing' if kind=='Candidate' else kind
        code,ink,fallback=status_icon_spec(kind)
        item.setData(QtCore.Qt.UserRole,visible_kind)
        try: item.setData(QtCore.Qt.AccessibleTextRole,visible_kind)
        except Exception: pass
        _nt_ui(item, 'setToolTip', visible_kind+(' \u2014 '+engine.RULE_HELP[kind] if kind in engine.RULE_HELP else ' \u2014 Available mapping; not yet included.' if kind=='Candidate' else ''))
        if kind=='Pending removal':
            _nt_ui(item, 'setText', ''); _nt_ui(item, 'setToolTip', _nt_tr('Pending removal \u00b7 Apply to remove. Right-click to undo.')); return
        icon=system_icon(code,ink,16)
        if not q(icon,'isNull',True):
            _nt_ui(item, 'setText', ''); item.setIcon(icon)
        else:
            _nt_ui(item, 'setText', fallback); item.setForeground(QtGui.QBrush(QtGui.QColor(ink)))
    def fill(t,rows):
        t.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,v in enumerate(row):
                item=_nt_new(QtGui.QTableWidgetItem, v if isinstance(v, str) else str(v));
                item.setFont(host.theme.native_font(QtGui, ui_family, host.components.ROW_TEXT, False))
                item.setFlags(QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable); t.setItem(i,j,item)
                if (t is ft and j==2) or (t is compare and j==3):
                    render_rule_status(item,str(v)); continue
                if str(v) in engine.RULE_HELP: _nt_ui(item, 'setToolTip', engine.RULE_HELP[str(v)])
                if str(v) in ('Included','Matching'): item.setForeground(QtGui.QBrush(QtGui.QColor('#2E7D32')))
                elif str(v) in ('Candidate','Review','Missing','Extra','Manual review','Incomplete','Suggestion'): item.setForeground(QtGui.QBrush(QtGui.QColor('#8C3D00')))
                elif str(v)=='Error': item.setForeground(QtGui.QBrush(QtGui.QColor('#BA1A1A')))
                elif str(v) in ('Info','Lookup','Lookup reference','Alternate','Contextual','Positioning','Multiple','Class mapping','Ligature','Feature reference','Exception'): item.setForeground(QtGui.QBrush(QtGui.QColor('#01579B')))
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
            layer=q(glyph,'activeLayer')
            if layer is None or q(layer,'isNull',False): layer=q(glyph,'bodyLayer')
            def collect(g,l,trail):
                if l is None or q(l,'isNull',False): raise ValueError('No drawing layer')
                path=QtGui.QPainterPath(); path.setFillRule(QtCore.Qt.WindingFill)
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
                        child_layer=child.findLayer(q(l,'name',''))
                        if child_layer is None or q(child_layer,'isNull',False): raise ValueError('Component master unavailable: '+token)
                        if transform is None: raise ValueError('Component transform unavailable: '+token)
                        path.addPath(transform.map(collect(child,child_layer,trail+(token,))))
                    for shape in list(q(l,'shapes',[]) or []):
                        if q(shape,'isComponent',False) or q(shape,'hasComponents',False) or q(shape,'isComposite',False): continue
                        for c in shape.getContours(): path.addPath(q(c,'path'))
                else:
                    for c in l.getContours(): path.addPath(q(c,'path'))
                    if q(path,'isEmpty',True):
                        for shape in list(q(l,'shapes',[]) or []):
                            if q(shape,'isComponent',False) or q(shape,'hasComponents',False): raise ValueError('Unresolved shape component')
                            cp=q(shape,'closedPath')
                            if cp is not None: path.addPath(cp)
                    if q(l,'hasComponents',False): raise ValueError('Component records unavailable')
                return path
            try:
                path=collect(glyph,layer,(name,))
                if q(path,'isEmpty',True) and name not in ('space','uni00A0','nbspace'): raise ValueError('Empty contour path')
            except Exception as primary:
                # Read native cached shape paths as a fallback. Never decompose the live layer.
                path=QtGui.QPainterPath(); path.setFillRule(QtCore.Qt.WindingFill)
                shapes=list(q(layer,'shapes',[]) or [])
                if not shapes: raise primary
                for shape in shapes:
                    cp=q(shape,'closedPath')
                    if cp is None or q(cp,'isEmpty',True):
                        raise ValueError(str(primary)+'; native shape path unavailable')
                    tx=q(shape,'transform')
                    if tx is None: raise ValueError(str(primary)+'; shape transform unavailable')
                    path.addPath(tx.map(cp))
                if q(path,'isEmpty',True): raise primary
            result=(path,float(q(layer,'advanceWidth',q(raw,'width',0))))
            if q(path,'isEmpty',True) and name not in ('space','uni00A0','nbspace'): raise ValueError('Empty outline')
            state.get('outline_errors',{}).pop(name,None)
            state['paths'][name]=result
            return result
        except Exception as exc:
            state.setdefault('outline_errors',{})[name]=str(exc)
            return None
    def image_label(w=160,h=82):
        # QGraphicsScene stores vector paths, painted at device resolution by Qt.
        v=QtGui.QGraphicsView(); scene=QtGui.QGraphicsScene(v); v.setScene(scene)
        v.setRenderHint(QtGui.QPainter.Antialiasing,True)
        v.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); v.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        v.setFrameShape(QtGui.QFrame.NoFrame); v.setFixedHeight(h+4); v.setMinimumWidth(min(w,120)+2)
        v.setAlignment(QtCore.Qt.AlignCenter); v.setStyleSheet('background:transparent;border:0;'); return v
    def clear_image(v):
        q(v,'scene').clear(); _nt_ui(v, 'setToolTip', '')
    def show_image(v,names,w=160,h=82,scale=None,vertical=None):
        clear_image(v); scene=q(v,'scene'); scene.setSceneRect(0,0,w,h)
        try:
            parts=[outline(n) for n in names]
            if not parts or any(p is None for p in parts): raise ValueError('Missing outline')
            path=QtGui.QPainterPath(); path.setFillRule(QtCore.Qt.WindingFill); advance=0.
            for part,width in parts:
                tr=QtGui.QTransform(); tr.translate(advance,0); path.addPath(tr.map(part)); advance+=width
            b=q(path,'boundingRect'); x=float(q(b,'x',0)); y=float(q(b,'y',0)); bw=float(q(b,'width',0)); bh=float(q(b,'height',0))
            if bw<=0 or bh<=0: raise ValueError('Empty outline')
            low,high=vertical if vertical is not None else (min(y,0.),max(y+bh,0.))
            k=min((w-12)/max(bw,1),(h-12)/max(high-low,1)) if scale is None else scale
            baseline=6+high*k; tr=QtGui.QTransform(); tr.translate((w-bw*k)/2-x*k,baseline); tr.scale(k,-k)
            pen=QtGui.QPen(); pen.setStyle(QtCore.Qt.NoPen); scene.addPath(tr.map(path),pen,QtGui.QBrush(QtGui.QColor(_nt_color('#1F1A1F'))))
            # Fit only if the available viewport is smaller than design scene.
            v.resetTransform(); v.centerOn(w/2.,h/2.)
            return True
        except Exception as exc:
            scene.clear(); msg='Empty glyph' if all(state.get('outline_errors',{}).get(n)=='Empty outline' for n in names) else 'Outline unavailable'
            item=scene.addText(msg); item.setDefaultTextColor(QtGui.QColor(_nt_color('#514154'))); r=q(item,'boundingRect'); item.setPos((w-q(r,'width',0))/2,(h-q(r,'height',0))/2)
            v.resetTransform(); v.centerOn(w/2.,h/2.)
            _nt_ui(v, 'setToolTip', ' | '.join(n+': '+state.get('outline_errors',{}).get(n,str(exc)) for n in names)); return False
    # Header is a separate white shell band, followed by a padded workspace.
    header=QtGui.QFrame(); header.setObjectName('otHeader')
    header.setFixedHeight(host.components.HEADER); page._ot_header=header
    top=QtGui.QHBoxLayout(header); top.setContentsMargins(20,8,20,8); top.setSpacing(0)
    header_text=QtGui.QVBoxLayout(); header_text.setSpacing(2)
    header_title=_nt_new(QtGui.QLabel, _nt_tr('OpenType Studio')); header_title.setObjectName('otHeaderTitle')
    header_text.addWidget(header_title); header_text.addWidget(label(_nt_tr('Inspect features, align linked OpenType classes, and validate FEA source.')))
    top.addLayout(header_text,1); outer.addWidget(header)
    status=label(_nt_tr('Scan the active font to begin.')); _nt_ui(status, 'setToolTip', _nt_tr('Scan and review only. Writes require Apply. No automatic save or compile.'))
    content=QtGui.QWidget(); body=QtGui.QVBoxLayout(content); body.setContentsMargins(host.components.PAGE,12,host.components.PAGE,12); body.setSpacing(8); outer.addWidget(content,1)
    nav=QtGui.QHBoxLayout(); nav.setSpacing(12); body.addLayout(nav)
    seg=QtGui.QFrame(); seg.setObjectName('otSegments'); seg_layout=QtGui.QHBoxLayout(seg); seg_layout.setContentsMargins(5,5,5,5); seg_layout.setSpacing(5); seg.setFixedHeight(48); seg.setSizePolicy(QtGui.QSizePolicy.Minimum,QtGui.QSizePolicy.Fixed); nav.addWidget(seg,0); nav_right=QtGui.QHBoxLayout(); nav_right.setContentsMargins(0,0,0,0); nav_right.addStretch(1); nav.addLayout(nav_right,2)
    tabs=QtGui.QStackedWidget(); seg_buttons=[]
    for idx,txt in enumerate(('01  Features','02  Classes','03  Validation')):
        b=_nt_new(QtGui.QPushButton, _nt_tr(txt)); b.setObjectName('otSegment'); b.setCheckable(True); b.setAutoDefault(False); b.setFixedHeight(36); b.clicked.connect(lambda *args, target=idx: (tabs.setCurrentIndex(target), sync_tabs())); seg_layout.addWidget(b,1); seg_buttons.append(b)
    host.components.segment(seg,seg_layout,seg_buttons,QtGui,host.theme,ui_family)
    nav_metrics={}
    def sync_tabs(*args):
        index=q(tabs,'currentIndex',0)
        for i,b in enumerate(seg_buttons): b.setChecked(i==index)
        if 'checks' in nav_metrics: nav_metrics['checks'].setVisible(index==2)
    tabs.currentChanged.connect(sync_tabs)
    status.hide(); body.addWidget(status); body.addWidget(tabs,1)
    class FeatureBrowseList(QtGui.QListWidget):
        _remove_pressed=''
        def remove_hit(self,event):
            if not state['editing_features'] or q(event,'button')!=QtCore.Qt.LeftButton: return ''
            pos=q(event,'pos'); item=self.itemAt(pos)
            if item is None:return ''
            key=str(item.data(QtCore.Qt.UserRole) or '')
            if key not in state['feature_order']:return ''
            line=self.itemWidget(item)
            if line is None:return ''
            lay=q(line,'layout'); last=q(lay.itemAt(q(lay,'count',0)-1),'widget')
            if last is None or q(last,'objectName','')!='otRemoveRow':return ''
            # Map the icon rectangle to the list viewport; do not intercept drag elsewhere.
            origin=last.mapTo(q(self,'viewport'),QtCore.QPoint(0,0))
            rect=QtCore.QRect(origin,q(last,'size'))
            return key if rect.contains(pos) else ''
        def mousePressEvent(self,event):
            try: self._remove_pressed=self.remove_hit(event)
            except Exception: self._remove_pressed=''
            if self._remove_pressed: event.accept(); return
            QtGui.QListWidget.mousePressEvent(self,event)
        def mouseReleaseEvent(self,event):
            key=self._remove_pressed; self._remove_pressed=''
            if key:
                try: hit=self.remove_hit(event)
                except Exception: hit=''
                if hit==key: remove_feature(key)
                event.accept(); return
            QtGui.QListWidget.mouseReleaseEvent(self,event)
    def workspace(name):
        w=QtGui.QWidget(); lay=QtGui.QHBoxLayout(w); lay.setContentsMargins(0,0,0,0); lay.setSpacing(host.components.WORKSPACE_GAP)
        if name=='Features':
            left_column=QtGui.QWidget(); left_column.setObjectName('otFeatureLeftColumn')
            left_column.setStyleSheet('QWidget#otFeatureLeftColumn {background:transparent;border:0;}')
            left_stack=QtGui.QVBoxLayout(left_column); left_stack.setContentsMargins(0,0,0,0); left_stack.setSpacing(12)
            lay.addWidget(left_column,1); left=panel(left_stack,1)
            feature_buttons['column']=left_stack
        else:
            left=panel(lay,1)
        right=panel(lay,2); tabs.addWidget(w)
        left.setContentsMargins(0,0,0,0); left.setSpacing(0)
        head=QtGui.QFrame(); head.setObjectName('otSectionHead'); hl=QtGui.QVBoxLayout(head); hl.setContentsMargins(14,11,14,11); hl.setSpacing(6)
        head_row=QtGui.QHBoxLayout(); head_row.setSpacing(6)
        if name=='Features':
            hl.setContentsMargins(12,8,12,8)
            head_row.addWidget(heading(_nt_tr('OT Feature')))
            feature_count=label('0'); feature_count.setWordWrap(False); feature_count.setFont(host.theme.native_font(QtGui,ui_family,15,True))
            feature_buttons['count']=feature_count
        else:
            head_row.addWidget(heading(_nt_tr('Native Classes')))
        if name=='Features': head_row.addStretch(1)
        hl.addLayout(head_row)
        if name=='Features':
            feature_edit=button(_nt_tr('Edit'),lambda:toggle_feature_edit())
            feature_edit.setCheckable(True); feature_edit.setEnabled(False)
            feature_edit.setObjectName('otFeatureEdit'); action_control(feature_edit)
            set_system_icon(feature_edit,'\uE70F',_nt_color('#5A3364'),16); head_row.addWidget(feature_edit)
            feature_add=button(_nt_tr('Add') if icon_family else _nt_tr('+ Add'),lambda:add_feature(),True)
            feature_add.setObjectName('otFeatureAdd'); action_control(feature_add,True); feature_add.setEnabled(False)
            set_system_icon(feature_add,'\uE710','#FFFFFF',16); head_row.addWidget(feature_add)
            feature_buttons['edit']=feature_edit; feature_buttons['add']=feature_add
            order_row=QtGui.QFrame(); order_row.setObjectName('otFeatureOrderBar'); ol=QtGui.QHBoxLayout(order_row); ol.setContentsMargins(10,6,10,6); ol.setSpacing(6)
            order_row.setStyleSheet(_nt_color('QFrame#otFeatureOrderBar {background:#FBF1F8;border:0;border-bottom:1px solid #CFC3CD;}'))
            auto=action_control(button(_nt_tr('Auto Order'),lambda:auto_feature_order())); set_system_icon(auto,'\uE8CB',_nt_color('#5A3364'),16); _nt_ui(auto, 'setToolTip', _nt_tr('Suggest Latin-oriented reference source order and identifiable literal dependencies. Review complex blocks before applying.')); ol.addWidget(auto)
            ol.addStretch(1); apply_order=action_control(button(_nt_tr('Apply order'),lambda:apply_feature_order(),True),True); set_system_icon(apply_order,'\uE8FB','#FFFFFF',16); ol.addWidget(apply_order)
            feature_buttons.update(order_row=order_row,auto=auto,apply_order=apply_order); order_row.hide()
        search=QtGui.QLineEdit(); _nt_ui(search, 'setPlaceholderText', _nt_tr('Search classes...') if name=='Classes' else 'Search '+name.lower()+'...')
        if name=='Classes':
            search.setObjectName('otClassSearch'); height=host.components.ACTION; content=height-2
            fixed_control(search,height,_nt_color('QLineEdit#otClassSearch{background:#FFFFFF;border:1px solid #CFC3CD;border-radius:8px;padding:0px 10px;font-size:13px;min-height:%dpx;max-height:%dpx;} QLineEdit#otClassSearch:focus{border-color:#5A3364;}')%(content,content))
            search.setMinimumWidth(142); search.setSizePolicy(QtGui.QSizePolicy.Expanding,QtGui.QSizePolicy.Fixed); head_row.addWidget(search,1)
        else: search.hide()  # keep internal signal/navigation compatibility only
        left.addWidget(head)
        if name=='Features': left.addWidget(order_row)
        list_body=QtGui.QWidget(); bl=QtGui.QVBoxLayout(list_body); bl.setContentsMargins(8,7,8,8); bl.setSpacing(0)
        listing=FeatureBrowseList() if name=='Features' else QtGui.QListWidget(); listing.setObjectName('otBrowseList'); listing.setMouseTracking(True); listing.setSpacing(2)
        listing.setFrameShape(QtGui.QFrame.NoFrame); listing.setAlternatingRowColors(False); listing.setSelectionMode(QtGui.QAbstractItemView.SingleSelection)
        listing.setStyleSheet(_nt_color("""
            QListWidget#otBrowseList {background:#FFFFFF;alternate-background-color:#FFFFFF;border:0;outline:0;}
            QListWidget#otBrowseList::item {border:1px solid transparent;border-radius:9px;padding:0;}
            QListWidget#otBrowseList::item:hover:enabled:!selected {background:#FDEAFD;border-color:#CFB6D4;}
            QListWidget#otBrowseList::item:selected:enabled {background:#FCDFFF;border:1px solid #5A3364;border-radius:9px;color:#431E4C;}
            QListWidget#otBrowseList::item:disabled {background:transparent;border:0;}
        """))
        list_body.setObjectName('otBrowseBody'); list_body.setStyleSheet('QWidget#otBrowseBody {background:transparent;border:0;}')
        bl.addWidget(listing,1); left.addWidget(list_body,1); return left,right,search,listing
    feature_buttons={}
    _,fr,fs,fl=workspace('Features')
    # Independent bento: never scroll suggestions out of the Features list.
    suggestion_card=QtGui.QFrame(); suggestion_card.setObjectName('otPanel')
    suggestion_box=QtGui.QVBoxLayout(suggestion_card); suggestion_box.setContentsMargins(0,0,0,0); suggestion_box.setSpacing(0)
    suggestion_head=QtGui.QFrame(); suggestion_head.setObjectName('otSectionHead')
    sh=QtGui.QHBoxLayout(suggestion_head); sh.setContentsMargins(14,9,14,9); sh.addWidget(heading(_nt_tr('Suggested by scan'))); sh.addStretch(1)
    suggestion_count=label(''); sh.addWidget(suggestion_count); suggestion_box.addWidget(suggestion_head)
    suggestion_scroll=QtGui.QScrollArea(); suggestion_scroll.setWidgetResizable(True); suggestion_scroll.setFrameShape(QtGui.QFrame.NoFrame)
    suggestion_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
    suggestion_scroll.setStyleSheet('QScrollArea {background:transparent;border:0;}')
    suggestion_inner=QtGui.QWidget(); suggestion_inner.setObjectName('otSuggestionInner'); suggestion_inner.setStyleSheet('QWidget#otSuggestionInner {background:transparent;border:0;}')
    suggestion_rows=QtGui.QVBoxLayout(suggestion_inner); suggestion_rows.setContentsMargins(8,7,8,8); suggestion_rows.setSpacing(4)
    suggestion_scroll.setWidget(suggestion_inner); suggestion_box.addWidget(suggestion_scroll)
    feature_buttons['column'].addWidget(suggestion_card,0); suggestion_card.hide()
    fl.setDragDropMode(QtGui.QAbstractItemView.NoDragDrop); fl.setDragEnabled(False); fl.setAcceptDrops(False); fl.setDefaultDropAction(QtCore.Qt.MoveAction); fl.setDragDropOverwriteMode(False); fl.setDropIndicatorShown(True)
    # Two separate cards on the right: link bar, then rules with its own header/footer.
    feature_column=fr
    col_widget=q(fr,'parentWidget'); col_widget.setObjectName('otFeatureColumn'); fr.setContentsMargins(0,0,0,0); fr.setSpacing(12)
    map_frame=QtGui.QFrame(); map_frame.setObjectName('otLinkCard'); map_panel=QtGui.QHBoxLayout(map_frame); map_panel.setContentsMargins(12,7,12,7); map_panel.setSpacing(6); fr.addWidget(map_frame)
    link_icon=icon_label('\uE71B',_nt_color('#5A3364'),14,'\u2194'); map_panel.addWidget(link_icon)
    map_panel.addWidget(small_caption('LINKED'))
    link_source=combo_box(); link_target=combo_box()
    for combo in (link_source,link_target):
        combo._elide_link_text=True
        combo.setMinimumWidth(82); combo.setMaximumWidth(128); combo.setFixedHeight(host.components.ACTION); combo.setSizePolicy(QtGui.QSizePolicy.Preferred,QtGui.QSizePolicy.Fixed)
        combo.setStyleSheet(_nt_color('QComboBox#otCombo {background:#FBF1F8;border-radius:6px;padding:0px 26px 0px 8px;font-family:"')+ui_family+'";font-size:13px;} QComboBox#otCombo::drop-down {width:24px;}')
        combo.setFont(host.theme.native_font(QtGui,ui_family,13))
    map_panel.addWidget(link_source); map_panel.addWidget(icon_label('\uE72A',size=13,fallback='\u2192')); map_panel.addWidget(link_target)
    fc=label(''); fc.setWordWrap(False); fc.setFixedHeight(22); fc.setSizePolicy(QtGui.QSizePolicy.Maximum,QtGui.QSizePolicy.Fixed); map_panel.addWidget(fc,0,QtCore.Qt.AlignVCenter)
    mapping_divider=divider_vertical(); map_panel.addWidget(mapping_divider)
    mapping_code=single_line('',12,code=True,color=_nt_color('#5A3364')); map_panel.addWidget(mapping_code,1,QtCore.Qt.AlignVCenter)
    mapping_divider.hide(); mapping_code.hide(); mapping_row=map_panel
    rules_frame=QtGui.QFrame(); rules_frame.setObjectName('otPanel'); fr.addWidget(rules_frame,1); fr=QtGui.QVBoxLayout(rules_frame); fr.setContentsMargins(0,0,0,0); fr.setSpacing(0)
    rules_head=QtGui.QFrame(); rules_head.setObjectName('otSectionHead'); fr.addWidget(rules_head); rh=QtGui.QVBoxLayout(rules_head); rh.setContentsMargins(14,10,14,8); rh.setSpacing(5)
    feature_title_row=QtGui.QHBoxLayout(); feature_title_row.setSpacing(8); rh.addLayout(feature_title_row)
    fh=single_line('Select a feature',16,True,color=_nt_color('#5A3364')); feature_title_row.addWidget(fh,1)
    feature_desc=label(''); feature_desc.hide(); rh.addWidget(feature_desc)
    summary=single_line(''); _nt_ui(summary, 'setText', _nt_tr('Scan the font to inspect OpenType features.')); rh.addWidget(summary)
    rules_tools=QtGui.QHBoxLayout(); rules_tools.setSpacing(8); rh.addLayout(rules_tools)
    glyph_filter=QtGui.QLineEdit(); _nt_ui(glyph_filter, 'setPlaceholderText', _nt_tr('Filter glyph...')); glyph_filter.setMinimumWidth(100); glyph_filter.setMaximumWidth(180); glyph_filter.setObjectName('otGlyphFilter'); fixed_control(glyph_filter,host.components.ACTION,_nt_color('QLineEdit#otGlyphFilter {background:#FFFFFF;border:1px solid #CFC3CD;font-size:13px;min-height:%dpx;max-height:%dpx;padding:0px 10px;border-radius:8px;} QLineEdit#otGlyphFilter:focus {border-color:#5A3364;}')% (host.components.ACTION-2,host.components.ACTION-2)); rules_tools.addWidget(glyph_filter,0,QtCore.Qt.AlignVCenter); rules_tools.addStretch(1)
    filters_frame=QtGui.QWidget(); filters=QtGui.QHBoxLayout(filters_frame); filters.setContentsMargins(0,0,0,0); filters.setSpacing(4); filt=QtGui.QComboBox(); _nt_ui(filt, 'addItems', ['All','Candidate','Included','Other rules']); filt.hide(); filter_buttons=[]
    for idx,txt in enumerate(['All','Missing','Included','Other rules']):
        fb=_nt_new(QtGui.QPushButton, _nt_tr(txt)); fb.setObjectName('otFilter'); fb.setCheckable(True); fb.clicked.connect(lambda *args, index=idx: filt.setCurrentIndex(index)); filter_control(fb); host.components.fit_button(fb,QtGui,host.theme,ui_family,pixels=12,padding=26); filters.addWidget(fb,0,QtCore.Qt.AlignVCenter); filter_buttons.append(fb)
    rules_tools.addWidget(filters_frame); filters_frame.hide()
    ft=table([_nt_tr('Source glyph'),_nt_tr('Substitute glyph'),_nt_tr('Status')]); fr.addWidget(ft,1)
    ft.setMouseTracking(True)
    _nt_ui(ft.horizontalHeaderItem(2), 'setToolTip', _nt_tr('Tick: included mapping. Warning: missing candidate or review. Info: other rule type. Hover over an icon for details.'))
    # kern is informational here: no substitution controls or writer state.
    kern_panel=QtGui.QFrame(); kern_panel.setObjectName('otPanel'); feature_column.addWidget(kern_panel,1)
    kp=QtGui.QVBoxLayout(kern_panel); kp.setContentsMargins(0,0,0,0); kp.setSpacing(0)
    kern_head=QtGui.QFrame(); kern_head.setObjectName('otSectionHead'); kp.addWidget(kern_head)
    kh=QtGui.QVBoxLayout(kern_head); kh.setContentsMargins(14,10,14,12); kh.setSpacing(5)
    kh.addWidget(single_line('kern - Kerning',16,True,color=_nt_color('#5A3364')))
    kd=label(''); _nt_ui(kd, 'setText', localized_description('kern')); kh.addWidget(kd)
    kh.addWidget(label(_nt_tr('Kerning is managed in Kerning Studio.')))
    kp.addStretch(1); kern_panel.hide()
    prefix_panel=QtGui.QFrame(); prefix_panel.setObjectName('otPanel'); feature_column.addWidget(prefix_panel,1)
    pp=QtGui.QVBoxLayout(prefix_panel); pp.setContentsMargins(0,0,0,0); pp.setSpacing(0)
    prefix_head=QtGui.QFrame(); prefix_head.setObjectName('otSectionHead'); pp.addWidget(prefix_head)
    ph=QtGui.QVBoxLayout(prefix_head); ph.setContentsMargins(18,14,18,14); ph.setSpacing(6)
    ph.addWidget(heading(_nt_tr('Prefix \u2014 Language Systems')))
    ph.addWidget(label(_nt_tr('Script and language declarations shared across OpenType features. Class and lookup definitions remain untouched.')))
    pr=QtGui.QHBoxLayout(); pr.setSpacing(7)
    for text,code,fn,primary in [('Remove','\uE74D',lambda:remove_prefix(),False),('Copy','\uE8C8',lambda:_nt_ui(q(QtGui.QApplication,'clipboard'), 'setText', str(q(prefix_editor,'plainText',''))),False),('Save && Write Prefix','\uE8FB',lambda:save_prefix(),True)]:
        btn=button(text,fn,primary); set_system_icon(btn,code,'#FFFFFF' if primary else _nt_color('#5A3364')); pr.addWidget(btn)
    pr.addStretch(1); ph.addLayout(pr)
    prefix_body=QtGui.QWidget(); pb=QtGui.QVBoxLayout(prefix_body); pb.setContentsMargins(18,16,18,16); pb.setSpacing(10); pp.addWidget(prefix_body,1)
    quick=QtGui.QHBoxLayout(); quick.setSpacing(6); quick.addWidget(label(_nt_tr('QUICK ADD:')))
    for script,lang in [('DFLT','dflt'),('latn','dflt'),('latn','VIT'),('latn','TRK'),('latn','ROM')]:
        line='languagesystem %s %s;'%(script,lang); btn=button('+ '+script+' '+lang,lambda value=line:add_language(value)); btn.setFixedHeight(host.components.ACTION); quick.addWidget(btn)
    quick.addStretch(1); pb.addLayout(quick)
    prefix_editor=QtGui.QPlainTextEdit(); prefix_editor.setStyleSheet('font-family:"'+code_family+_nt_color('";font-size:12px;background:#FBF1F8;border:1px solid #CFC3CD;border-radius:10px;padding:10px;')); pb.addWidget(prefix_editor,1); prefix_panel.hide()
    lookup_panel=QtGui.QFrame(); lookup_panel.setObjectName('otPanel'); feature_column.addWidget(lookup_panel,1)
    lp=QtGui.QVBoxLayout(lookup_panel); lp.setContentsMargins(1,1,1,1); lp.setSpacing(0)
    lh=QtGui.QFrame(); lh.setObjectName('otSectionHead'); ll=QtGui.QVBoxLayout(lh); ll.setContentsMargins(14,11,14,11); ll.setSpacing(4)
    lookup_head_row=QtGui.QHBoxLayout(); lookup_head_row.setSpacing(8); lookup_head_row.addWidget(heading(_nt_tr('Shared Lookups')))
    lookup_count=label('0'); lookup_count.setAlignment(QtCore.Qt.AlignCenter); lookup_count.setFixedHeight(21); lookup_count.setStyleSheet(_nt_color('background:#F5EBF2;color:#514154;border:0;border-radius:10px;padding:0 7px;font-size:11px;')); lookup_head_row.addWidget(lookup_count,0,QtCore.Qt.AlignVCenter); lookup_head_row.addStretch(1); ll.addLayout(lookup_head_row)
    lookup_summary=label(_nt_tr('Named definitions in Prefix \u00b7 excludes kerning \u00b7 shared across features.')); ll.addWidget(lookup_summary); lp.addWidget(lh)
    lookup_split=QtGui.QSplitter(QtCore.Qt.Horizontal); lookup_split.setChildrenCollapsible(False); lookup_split.setHandleWidth(1); lookup_split.setStyleSheet(_nt_color('QSplitter::handle {background:#CFC3CD;}')); lp.addWidget(lookup_split,1)
    lookup_browse=QtGui.QWidget(); lookup_browse.setObjectName('otLookupBrowse'); lookup_browse.setStyleSheet('QWidget#otLookupBrowse {background:#FBF7FA;border:0;border-bottom-left-radius:10px;}'); browse_layout=QtGui.QVBoxLayout(lookup_browse); browse_layout.setContentsMargins(10,10,8,10); browse_layout.setSpacing(0)
    lookup_list=QtGui.QListWidget(); lookup_list.setMinimumWidth(140); lookup_list.setSpacing(4); lookup_list.setAlternatingRowColors(False); lookup_list.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); lookup_list.setStyleSheet(_nt_color('QListWidget {background:transparent;border:0;outline:0;} QListWidget::item {background:#FFFFFF;border:1px solid #EAE0E7;border-radius:9px;} QListWidget::item:selected {background:#FBD7FF;border:1px solid #5A3364;} QListWidget::item:hover:!selected {background:#F5EBF2;}')); browse_layout.addWidget(lookup_list,1); lookup_split.addWidget(lookup_browse)
    lb=QtGui.QWidget(); lbody=QtGui.QVBoxLayout(lb); lbody.setContentsMargins(0,0,0,0); lbody.setSpacing(0); lookup_split.addWidget(lb); lookup_split.setStretchFactor(0,4); lookup_split.setStretchFactor(1,6); lookup_split.setSizes([280,420])
    lookup_detail_head=QtGui.QWidget(); lookup_detail_head.setObjectName("otLookupDetailHead"); lookup_detail_head.setStyleSheet("QWidget#otLookupDetailHead {background:#FFFFFF;border:0;}"); lhead=QtGui.QVBoxLayout(lookup_detail_head); lhead.setContentsMargins(14,12,14,10); lhead.setSpacing(8); lbody.addWidget(lookup_detail_head)
    lookup_title_row=QtGui.QHBoxLayout(); lookup_title_row.setSpacing(8)
    lookup_detail=heading(_nt_tr('Select a lookup')); lookup_detail.setWordWrap(True); lookup_detail.setMinimumWidth(0); lookup_title_row.addWidget(lookup_detail,1)
    lookup_kind=label(''); lookup_kind.setWordWrap(False); lookup_kind.setFixedHeight(22); lookup_kind.setStyleSheet(_nt_color('background:#F5EBF2;color:#5A3364;border:0;border-radius:11px;padding:0 8px;font-size:12px;')); lookup_title_row.addWidget(lookup_kind,0,QtCore.Qt.AlignTop); lookup_kind.hide(); lhead.addLayout(lookup_title_row)
    lookup_desc=label(''); lhead.addWidget(lookup_desc)
    lookup_toolbar=QtGui.QHBoxLayout(); lookup_toolbar.setSpacing(6); lookup_used_caption=label(_nt_tr('Used in:')); lookup_used_caption.setWordWrap(False); lookup_toolbar.addWidget(lookup_used_caption,0,QtCore.Qt.AlignVCenter)
    lookup_link_scroll=QtGui.QScrollArea(); lookup_link_scroll.setWidgetResizable(True); lookup_link_scroll.setFrameShape(QtGui.QFrame.NoFrame); lookup_link_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded); lookup_link_scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); lookup_link_scroll.setFixedHeight(host.components.ACTION+10); lookup_link_scroll.setObjectName('otLookupLinkScroll'); lookup_link_scroll.setStyleSheet('QScrollArea#otLookupLinkScroll {background:#FFFFFF;border:0;}'); lookup_link_viewport=lookup_link_scroll.viewport(); lookup_link_viewport.setObjectName('otLookupLinkViewport'); lookup_link_viewport.setStyleSheet('QWidget#otLookupLinkViewport {background:#FFFFFF;border:0;}')
    lookup_link_body=QtGui.QWidget(); lookup_link_body.setObjectName("otLookupLinkBody"); lookup_link_body.setStyleSheet("QWidget#otLookupLinkBody {background:#FFFFFF;border:0;}"); lookup_used_links=QtGui.QHBoxLayout(lookup_link_body); lookup_used_links.setContentsMargins(0,0,0,0); lookup_used_links.setSpacing(5); lookup_used_links.setSizeConstraint(QtGui.QLayout.SetMinimumSize); lookup_link_scroll.setWidget(lookup_link_body); lookup_toolbar.addWidget(lookup_link_scroll,1,QtCore.Qt.AlignVCenter)
    lookup_edit=button(_nt_tr('Edit lookup'),lambda:edit_lookup()); set_system_icon(lookup_edit,'\uE70F',_nt_color('#5A3364')); lookup_toolbar.addWidget(lookup_edit,0,QtCore.Qt.AlignVCenter); lhead.addLayout(lookup_toolbar)
    lookup_divider=QtGui.QFrame(); lookup_divider.setFixedHeight(1); lookup_divider.setStyleSheet(_nt_color('background:#CFC3CD;border:0;')); lbody.addWidget(lookup_divider)
    lookup_rules=table([_nt_tr('Source / statement'),_nt_tr('Substitute')]); lookup_rules.setMinimumHeight(0); lbody.addWidget(lookup_rules,1)
    lookup_empty=label(_nt_tr('No shared lookups defined.')); lookup_empty.setContentsMargins(14,12,14,12); lbody.addWidget(lookup_empty,1); lookup_empty.hide()
    lookup_footer_line=QtGui.QFrame(); lookup_footer_line.setFixedHeight(1); lookup_footer_line.setStyleSheet(_nt_color('background:#EAE0E7;border:0;')); lbody.addWidget(lookup_footer_line)
    lookup_footer=QtGui.QHBoxLayout(); lookup_footer.setContentsMargins(14,10,14,10); lookup_footer.setSpacing(6); lookup_statement_count=label(''); lookup_footer.addWidget(lookup_statement_count,1)
    lookup_copy=button(_nt_tr('Copy FEA'),lambda:copy_lookup()); set_system_icon(lookup_copy,'\uE8C8',_nt_color('#5A3364')); lookup_footer.addWidget(lookup_copy)
    lookup_fea=button(_nt_tr('View FEA'),lambda:view_lookup_fea()); set_system_icon(lookup_fea,'\uE72A',_nt_color('#5A3364')); lookup_footer.addWidget(lookup_fea); lbody.addLayout(lookup_footer)
    lookup_panel.hide()
    _,cr,cs,cl=workspace('Classes'); cr.setContentsMargins(1,1,1,1); cr.setSpacing(0)
    class_head=QtGui.QFrame(); class_head.setObjectName('otSectionHead'); class_head_layout=QtGui.QVBoxLayout(class_head); class_head_layout.setContentsMargins(14,11,14,11); class_head_layout.setSpacing(6); cr.addWidget(class_head)
    class_title_row=QtGui.QHBoxLayout(); class_title_row.setSpacing(10); class_head_layout.addLayout(class_title_row)
    ch=heading(_nt_tr('Select a class')); class_title_row.addWidget(ch)
    cm=label(''); cm.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter); cm.setMinimumWidth(0); class_title_row.addWidget(cm,1)
    inline_tools=QtGui.QHBoxLayout(); inline_tools.setSpacing(6); inline_tools.setAlignment(QtCore.Qt.AlignVCenter); class_head_layout.addLayout(inline_tools)
    class_body=QtGui.QWidget(); cr.addWidget(class_body,1); cr=QtGui.QVBoxLayout(class_body); cr.setContentsMargins(0,0,0,0); cr.setSpacing(0)
    pair_bar=QtGui.QFrame(); pair_bar.setObjectName('otPairBar'); pair_bar.setStyleSheet(_nt_color('QFrame#otPairBar {background:#FBF1F8;border:0;border-radius:0px;border-bottom:1px solid #CFC3CD;}')); pair_row=QtGui.QHBoxLayout(pair_bar); pair_row.setContentsMargins(14,8,14,8); pair_row.setSpacing(7); cr.addWidget(pair_bar)
    pair_select=combo_box(); write_select=combo_box()
    pair_caption=label(_nt_tr('Pair with')); pair_caption.setWordWrap(False); pair_row.addWidget(pair_caption)
    pair_select.setMinimumWidth(96); pair_select.setMaximumWidth(128)
    write_select.setMinimumWidth(80); write_select.setMaximumWidth(110)
    for c in (pair_select,write_select): c.setFixedHeight(host.components.ACTION); c.setSizePolicy(QtGui.QSizePolicy.Maximum,QtGui.QSizePolicy.Fixed)
    pair_row.addWidget(pair_select); pair_row.addWidget(divider_vertical(),0,QtCore.Qt.AlignVCenter)
    feature_caption=label('Feature'); feature_caption.setWordWrap(False); pair_row.addWidget(feature_caption); pair_row.addWidget(write_select)
    pair_row.addWidget(divider_vertical(),0,QtCore.Qt.AlignVCenter)
    pair_code=single_line('Select pair & feature.',12,code=True,color=_nt_color('#5A3364')); pair_row.addWidget(pair_code,1)
    def set_col_mode(t,col,mode):
        h=t.horizontalHeader()
        try: h.setSectionResizeMode(col,mode)
        except Exception: h.setResizeMode(col,mode)
    # Icon-only statuses: reserve space for the header and one icon.
    # Glyph-name columns share the remaining space in both tables.
    status_width=82
    index_width=64
    set_col_mode(ft,2,QtGui.QHeaderView.Fixed); ft.setColumnWidth(2,status_width)
    compare=table(['#',_nt_tr('Current class'),_nt_tr('Reference class'),_nt_tr('Status')]); compare.verticalHeader().setDefaultSectionSize(host.components.ROW)
    compare.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)
    # Edge-to-edge header with a full-width separator, independent of shell rounding.
    compare.horizontalHeader().setStyleSheet(_nt_color("QHeaderView {background:#FBF1F8;border:0;border-radius:0px;} QHeaderView::section, QHeaderView::section:first, QHeaderView::section:last, QHeaderView::section:only-one {background:#FBF1F8;color:#514154;border:0;border-radius:0px;border-bottom:1px solid #CFC3CD;padding:6px 8px;font-size:11px;font-weight:600;}"))
    for col,width in ((0,index_width),(3,status_width)):
        set_col_mode(compare,col,QtGui.QHeaderView.Fixed); compare.setColumnWidth(col,width)
    for col in (1,2): set_col_mode(compare,col,QtGui.QHeaderView.Stretch)
    stack=QtGui.QStackedWidget(); stack.addWidget(compare); cr.addWidget(stack,1)
    # Only the current class is a drag source or drop target. Reference and status
    # have independent, read-only lists inside the same scrolling viewport.
    edit_panel=QtGui.QFrame(); edit_panel.setStyleSheet('QFrame#otEditPanel {background:white;border:0;border-radius:0px;}'); edit_panel.setObjectName('otEditPanel'); ev=QtGui.QVBoxLayout(edit_panel); ev.setContentsMargins(0,0,0,0); ev.setSpacing(0)
    scroll=QtGui.QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QtGui.QFrame.NoFrame); scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); ev.addWidget(scroll,1)
    edit_inner=QtGui.QWidget(); ei=QtGui.QVBoxLayout(edit_inner); ei.setContentsMargins(0,0,0,0); ei.setSpacing(0); scroll.setWidget(edit_inner)
    edit_head=QtGui.QFrame(); edit_head.setStyleSheet(_nt_color('QFrame {background:#FBF1F8;border:0;border-bottom:1px solid #CFC3CD;}')); eh=QtGui.QHBoxLayout(edit_head); eh.setContentsMargins(0,0,0,0); eh.setSpacing(0); ei.addWidget(edit_head)
    edit_row=QtGui.QHBoxLayout(); edit_row.setContentsMargins(0,0,0,0); edit_row.setSpacing(0); ei.addLayout(edit_row); ei.addStretch(1)
    edit_headers=[]; edit_cols=[]
    for i,name in enumerate(('#','Current class','Reference class','Status')):
        h=_nt_new(QtGui.QLabel, _nt_tr(name)); h.setFixedHeight(32); h.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:11px;font-weight:600;padding-left:6px;')); edit_headers.append(h)
        w=QtGui.QListWidget(); w.setObjectName('otEditCol'); w.setAlternatingRowColors(True); w.setUniformItemSizes(True); w.setMinimumWidth(0); w.setSizePolicy(QtGui.QSizePolicy.Ignored,QtGui.QSizePolicy.Fixed); w.setFrameShape(QtGui.QFrame.NoFrame); w.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); w.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); w.setSelectionMode(QtGui.QAbstractItemView.NoSelection); w.setDragDropMode(QtGui.QAbstractItemView.NoDragDrop); w.setDragEnabled(False); w.setAcceptDrops(False)
        color=_nt_color('#1F1A1F') if i==1 else _nt_color('#988E97'); bg='#FFFFFF'
        w.setStyleSheet('QListWidget {background:'+bg+_nt_color(';alternate-background-color:#FBF1F8;color:')+color+_nt_color(';border:0;outline:0;font-size:12px;} QListWidget::item {padding:0 6px;border-bottom:1px solid #F0E5EC;} QListWidget::item:selected {background:#FBD7FF;color:#431E4C;}'))
        if i in (0,3):
            width=index_width if i==0 else status_width; h.setFixedWidth(width); w.setFixedWidth(width); w.setSizePolicy(QtGui.QSizePolicy.Fixed,QtGui.QSizePolicy.Fixed)
        eh.addWidget(h,1 if i in (1,2) else 0); edit_row.addWidget(w,1 if i in (1,2) else 0); edit_cols.append(w)
    editor=edit_cols[1]; editor.setDragDropMode(QtGui.QAbstractItemView.InternalMove); editor.setDefaultDropAction(QtCore.Qt.MoveAction); editor.setDragDropOverwriteMode(False); editor.setDragEnabled(True); editor.setAcceptDrops(True); editor.setDropIndicatorShown(True); editor.setSelectionMode(QtGui.QAbstractItemView.SingleSelection)
    edit_note=label(''); edit_note.setContentsMargins(14,6,14,6); cr.addWidget(edit_note); edit_note.hide()
    edit_panel.hide(); cr.addWidget(edit_panel,1)
    edit={'key':None,'history':[],'future':[],'last':[],'busy':False}

    vp=QtGui.QWidget(); vl=QtGui.QVBoxLayout(vp); vl.setContentsMargins(0,0,0,0); vl.setSpacing(0)
    vlayout=vl; vlayout.setSpacing(8)
    checks_widget=QtGui.QWidget(); checks_row=QtGui.QHBoxLayout(checks_widget); checks_row.setContentsMargins(0,0,0,0); checks_row.setSpacing(host.components.WORKSPACE_GAP); vlayout.addWidget(checks_widget,1)
    # Reference layout: summary and check categories stacked on the left;
    # a full-height diagnostic list on the right, with FEA below both.
    left_column=QtGui.QWidget(); left_column.setMinimumWidth(0); left_column.setSizePolicy(QtGui.QSizePolicy.Ignored,QtGui.QSizePolicy.Expanding); checks_row.addWidget(left_column,1)
    left_stack=QtGui.QVBoxLayout(left_column); left_stack.setContentsMargins(0,0,0,0); left_stack.setSpacing(12)
    banner_frame=QtGui.QFrame(); banner_frame.setObjectName('otValidationBanner'); left_stack.addWidget(banner_frame)
    banner_row=QtGui.QHBoxLayout(banner_frame); banner_icon=label('i'); banner_icon.setAlignment(QtCore.Qt.AlignCenter); banner_row.addWidget(banner_icon,0,QtCore.Qt.AlignTop)
    banner_text=QtGui.QVBoxLayout(); banner_title=heading(_nt_tr('Scan font to inspect OpenType')); banner_meta=label(_nt_tr('No scan yet')); banner_text.addWidget(banner_title); banner_text.addWidget(banner_meta); banner_row.addLayout(banner_text,1)
    host.components.banner(banner_frame,banner_row,banner_text,banner_icon,banner_title,banner_meta,host.theme,QtGui,ui_family)
    banner_row.setContentsMargins(12,14,12,14); banner_text.setSpacing(5)
    banner_title.setStyleSheet(_nt_color('background:transparent;border:0;color:#5A3364;font-size:16px;font-weight:600;'))
    banner_title.setFont(host.theme.native_font(QtGui,ui_family,16,True)); host.components.label_icon(banner_icon,QtCore,QtGui,icon_family,'\uE946',_nt_color('#514154'),20,'i')
    banner_meta.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:12px;'))
    def validation_panel(parent, stretch, title):
        frame=QtGui.QFrame(); frame.setObjectName('otPanel'); frame.setMinimumWidth(0); frame.setSizePolicy(QtGui.QSizePolicy.Ignored,QtGui.QSizePolicy.Expanding); parent.addWidget(frame,stretch)
        outer_layout=QtGui.QVBoxLayout(frame); outer_layout.setContentsMargins(1,1,1,1); outer_layout.setSpacing(0)
        head=QtGui.QFrame(); head.setObjectName('otSectionHead'); hl=QtGui.QHBoxLayout(head); hl.setContentsMargins(14,10,14,10); hl.setSpacing(8)
        title_label=label(title); title_label.setWordWrap(False); title_label.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:13px;font-weight:600;')); hl.addWidget(title_label,1)
        counter=label(''); counter.setWordWrap(False); counter.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter); hl.addWidget(counter); outer_layout.addWidget(head)
        body=QtGui.QWidget(); bl=QtGui.QVBoxLayout(body); bl.setContentsMargins(0,0,0,0); bl.setSpacing(0); outer_layout.addWidget(body,1)
        return bl,counter
    val_left,check_count=validation_panel(left_stack,1,'Validation Checks'); check_count.hide()
    val_categories=QtGui.QListWidget(); val_categories.hide(); _nt_ui(val_categories, 'addItems', ['All checks','Native classes','Feature rules','Prefix & other rules']); val_categories.setCurrentRow(0)
    cat_row=QtGui.QVBoxLayout(); cat_row.setContentsMargins(8,8,8,8); cat_row.setSpacing(4); cat_buttons=[]; cat_counts=[]; cat_icons=[]
    cat_group=QtGui.QButtonGroup(left_column); cat_group.setExclusive(True)
    cat_style=(_nt_color('QPushButton {background:transparent;color:#1F1A1F;border:1px solid transparent;border-radius:8px;padding:0;min-height:36px;max-height:36px;} '
               'QPushButton:hover:!checked {background:#F5EBF2;} '
               'QPushButton:checked {background:#FBD7FF;border:1px solid #5A3364;}'))
    def validation_badge_style(active):
        return _nt_color('QLabel {background:%s;color:#514154;border:1px solid %s;border-radius:10px;padding:0 7px;font-family:"%s";font-size:11px;}') % ('#FFFFFF' if active else _nt_color('#F5EBF2'),_nt_color('#D6C0D6') if active else 'transparent',ui_family)
    def update_validation_badge(count,active):
        count.setStyleSheet(validation_badge_style(bool(active)))
        count.repaint()
    for i,name in enumerate(('All checks','Native classes','Feature rules','Prefix & other rules')):
        b=_nt_new(QtGui.QPushButton, ''); b.setCheckable(True); cat_group.addButton(b,i); b.setChecked(i==0); b.setStyleSheet(cat_style); b.setFixedHeight(38); b.setSizePolicy(QtGui.QSizePolicy.Expanding,QtGui.QSizePolicy.Fixed)
        row=QtGui.QHBoxLayout(b); row.setContentsMargins(10,4,10,4); row.setSpacing(7)
        caption=label(name); caption.setWordWrap(False); caption.setMinimumWidth(0); caption.setStyleSheet(_nt_color('background:transparent;border:0;font-size:13px;color:#1F1A1F;')); row.addWidget(caption,1)
        count=label('\u2014'); count.setAlignment(QtCore.Qt.AlignCenter); count.setMinimumWidth(24); count.setFixedHeight(21); update_validation_badge(count,i==0); b.toggled.connect(lambda checked,c=count:update_validation_badge(c,checked)); row.addWidget(count,0,QtCore.Qt.AlignVCenter)
        status=label(''); status.setFixedSize(20,20); status.setAlignment(QtCore.Qt.AlignCenter); row.addWidget(status,0,QtCore.Qt.AlignVCenter)
        for child in (caption,count,status): child.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True)
        b.clicked.connect(lambda *args,idx=i:filter_validation() if q(val_categories,'currentRow',0)==idx else val_categories.setCurrentRow(idx)); cat_row.addWidget(b); cat_buttons.append(b); cat_counts.append(count); cat_icons.append(status)
    val_left.addLayout(cat_row); val_left.addStretch(1)
    val_right,diagnostic_count=validation_panel(checks_row,3,'Diagnostic Results')
    diagnostic_count.hide()
    vh=label(''); vh.hide()
    # A scrollable vertical list, not table cell widgets: wrapping descriptions
    # participate in layout sizing and never compete with fixed action columns.
    diagnostic_scroll=QtGui.QScrollArea(); diagnostic_scroll.setWidgetResizable(True); diagnostic_scroll.setFrameShape(QtGui.QFrame.NoFrame); diagnostic_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); diagnostic_scroll.setStyleSheet('QScrollArea {background:transparent;border:0;} QScrollArea > QWidget > QWidget {background:transparent;border:0;}'); val_right.addWidget(diagnostic_scroll,1)
    diagnostic_body=QtGui.QWidget(); diagnostic_body.setObjectName('otDiagnosticBody'); diagnostic_body.setStyleSheet('QWidget#otDiagnosticBody {background:transparent;border:0;}'); diagnostic_scroll.setWidget(diagnostic_body)
    diagnostic_layout=QtGui.QVBoxLayout(diagnostic_body); diagnostic_layout.setContentsMargins(10,10,10,10); diagnostic_layout.setSpacing(10)
    empty=label(_nt_tr('Scan the font to inspect issues.')); empty.setContentsMargins(14,12,14,12); val_right.addWidget(empty); diagnostic_scroll.hide()
    def clear_diagnostics():
        while q(diagnostic_layout,'count',0):
            item=diagnostic_layout.takeAt(0); widget=q(item,'widget')
            if widget is not None:
                widget.hide(); widget.deleteLater()
        state['visible_validation']=[]
    tabs.addWidget(vp); sync_tabs()
    def execute(d):
        host.components.prepare_dialog(d, QtCore)
        fn=getattr(d,'exec_',None) or getattr(d,'exec',None)
        if callable(fn): return fn()
        raise RuntimeError('Qt dialog execution unavailable.')
    def input_value(title, prompt, items=None):
        # PythonQt's static getItem/getText expose a C++ bool out-parameter,
        # unlike the tuple returned by PyQt. Read the modal result explicitly.
        dlg=QtGui.QInputDialog(page)
        try:
            _nt_ui(dlg, 'setWindowTitle', title); dlg.setLabelText(prompt)
            if items is not None:
                if not items: return '', False
                dlg.setComboBoxItems(list(items)); dlg.setComboBoxEditable(False)
                dlg.setTextValue(str(items[0]))
            if execute(dlg)!=QtGui.QDialog.Accepted: return '', False
            return str(q(dlg,'textValue','')), True
        finally:
            dlg.deleteLater()
    def show_text(title,text):
        d=QtGui.QDialog(page); _nt_ui(d, 'setWindowTitle', title); d.resize(680,440); l=QtGui.QVBoxLayout(d); e=code_editor(QtGui.QPlainTextEdit()); e.setReadOnly(True); e.setPlainText(text); l.addWidget(e); l.addWidget(button(_nt_tr('Close'),d.accept)); execute(d)
    def selected(w):
        item=q(w,'currentItem'); return str(item.data(QtCore.Qt.UserRole) or '') if item else ''
    def class_group(c):
        origin=c.get('display_origin',c['origin'])
        if c.get('native_confirmed') or origin.startswith('Classes panel'): return 'FontLab Native'
        if origin=='FEA prefix': return 'FEA prefix'
        return 'Feature-local classes'
    def set_list_key(w,key):
        for i in range(q(w,'count',0)):
            it=w.item(i)
            if str(it.data(QtCore.Qt.UserRole) or '')==key: w.setCurrentRow(i); return True
        return False
    def list_items(w,values):
        old=selected(w); w.blockSignals(True); w.clear()
        try:
            if w is fl:
                for k in values:
                    if k in ('__lookup_heading__','__feature_heading__'):
                        h=_nt_new(QtGui.QListWidgetItem, ('LOOKUPS \u00b7 '+str(len(shared_lookups(engine,state['data'])))) if k=='__lookup_heading__' else _nt_tr('FEATURES')); h.setFlags(QtCore.Qt.NoItemFlags); h.setSizeHint(QtCore.QSize(100,26)); h.setForeground(QtGui.QBrush(QtGui.QColor(_nt_color('#514154')))); _nt_ui(w, 'addItem', h); continue
                    rows=state['data']['rules'].get(k,[]); n=sum(r[2]=='Candidate' for r in rows)
                    item=_nt_new(QtGui.QListWidgetItem); item.setData(QtCore.Qt.UserRole,k); item.setSizeHint(QtCore.QSize(100,39)); _nt_ui(w, 'addItem', item)
                    item.setFlags(QtCore.Qt.ItemIsEnabled|QtCore.Qt.ItemIsSelectable|(QtCore.Qt.ItemIsDragEnabled if k in state['feature_order'] and state['editing_features'] else QtCore.Qt.NoItemFlags))
                    line=QtGui.QWidget(); line.setStyleSheet("background:transparent;border:0;"); line.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); lr=QtGui.QHBoxLayout(line); lr.setContentsMargins(10,2,10,2); lr.setSpacing(8)
                    grip=icon_label('\uE718' if k in ('__prefix__','__lookup__') else '\uE76F',_nt_color('#6A596C'),15,'\u2022' if k=='__prefix__' else '\u2261')
                    lr.addWidget(grip); grip.setVisible(k!='kern' and (k in ('__prefix__','__lookup__') or state['editing_features']))
                    tag_label=label('prefix' if k=='__prefix__' else 'lookup' if k=='__lookup__' else k); tag_label.setObjectName('otRowTag'); tag_label.setWordWrap(False); tag_label.setFixedHeight(22); lr.addWidget(tag_label,0,QtCore.Qt.AlignVCenter)
                    nm=label(''); _nt_ui(nm, 'setText', (_nt_tr('Language Systems') if engine.language_systems(state['data']['prefix']) else _nt_tr('Add language systems')) if k=='__prefix__' else title(k)); lr.addWidget(nm,1)
                    if k=='kern':
                        # Selectable for its read-only explanation; no drag/delete or writer.
                        item.setFlags(QtCore.Qt.ItemIsEnabled|QtCore.Qt.ItemIsSelectable)
                        _nt_ui(item, 'setToolTip', _nt_tr('Kerning \u2014 managed in Kerning Studio'))
                        w.setItemWidget(item,line)
                        continue
                    rule_status=engine.feature_status(state['data'],k)
                    if k=='__lookup__':
                        count=label(str(len(shared_lookups(engine,state['data'])))); _nt_ui(item, 'setToolTip', _nt_tr('Named definitions in Prefix \u2014 excludes kerning')); count.setObjectName('otRowBadge'); count.setProperty('otNeutralBadge',True); count.setFixedHeight(21); lr.addWidget(count)
                    elif k!='__prefix__':
                        d=state['data']; issues=[detail for level,scope,detail in diagnostic_parser_issues(d) if scope==k and level in ('Error','Review','Suggestion','Incomplete')]
                        if k in state['draft_features']: issues.append('Draft feature \u2014 not written yet')
                        if n: issues.append('%d missing candidates'%n)
                        visible=engine.visible_classes(d)
                        for tag,a,b in d.get('pairs',[]):
                            if tag!=k or a not in visible or b not in visible: continue
                            aa,bb=visible[a]['members'],visible[b]['members']
                            exp=engine.mapping_expectations(d,k,a,b,a,aa,bb,allow_aalt_naming=True)
                            if len(aa)!=len(bb) or any(e is None or e!=bb[i] for i,e in enumerate(exp) if i<len(bb)):
                                issues.append('Linked classes need review')
                        if rule_status=='Unsupported rule': issues.append('Unsupported rule \u2014 manual review')
                        detail=engine.RULE_HELP.get(rule_status,'Named lookup used by this feature; inspect Shared Lookups.') if rule_status else ''
                        if issues: code,ink,fallback='\uE7BA','#8C3D00','!'; message='; '.join(dict.fromkeys(issues))
                        elif rule_status: code,ink,fallback='\uE946',_nt_color('#514154'),'i'; message=rule_status+' \u2014 '+detail
                        else: code,ink,fallback='\uE73E','#2E7D32','\u2713'; message='No missing candidates or findings in supported checks'
                        count=icon_label(code,ink,16,fallback); _nt_ui(count, 'setToolTip', message); _nt_ui(item, 'setToolTip', title(k)+' \u2014 '+message+(' \u00b7 '+detail if issues and detail else ''))
                        lr.addWidget(count,0,QtCore.Qt.AlignVCenter)
                        if state['editing_features'] and k in state['feature_order']:
                            trash=icon_label('\uE74D',_nt_color('#5A3364'),16,'\u00d7'); trash.setObjectName('otRemoveRow'); trash.setFixedSize(26,30); _nt_ui(trash, 'setToolTip', 'Remove '+k); lr.addWidget(trash,0,QtCore.Qt.AlignVCenter)
                    w.setItemWidget(item,line)
            else:
                for group in ('FontLab Native',):
                    keys=[k for k in values if class_group(state['data']['classes'][k])==group]
                    if not keys and group=='Feature-local classes': continue
                    header=_nt_new(QtGui.QListWidgetItem, group.upper()); header.setFlags(QtCore.Qt.NoItemFlags); header.setSizeHint(QtCore.QSize(100,28)); header.setForeground(QtGui.QBrush(QtGui.QColor(_nt_color('#514154')))); _nt_ui(w, 'addItem', header)
                    if not keys:
                        empty_group=_nt_new(QtGui.QListWidgetItem, _nt_tr('No classes found')); empty_group.setFlags(QtCore.Qt.NoItemFlags); empty_group.setSizeHint(QtCore.QSize(100,27)); empty_group.setForeground(QtGui.QBrush(QtGui.QColor(_nt_color('#988E97')))); _nt_ui(w, 'addItem', empty_group)
                    for k in keys:
                        c=state['data']['classes'][k]; item=_nt_new(QtGui.QListWidgetItem); item.setData(QtCore.Qt.UserRole,k); item.setSizeHint(QtCore.QSize(100,36)); _nt_ui(w, 'addItem', item)
                        line=QtGui.QWidget(); line.setStyleSheet("background:transparent;border:0;"); line.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); lr=QtGui.QHBoxLayout(line); lr.setContentsMargins(10,2,10,2); lr.setSpacing(8)
                        tag_label=label('@'+c['name']); tag_label.setObjectName('otRowTag'); tag_label.setWordWrap(False); tag_label.setFixedHeight(22); lr.addWidget(tag_label,0,QtCore.Qt.AlignVCenter); lr.addStretch(1)
                        count=label(str(len(c['members']))); count.setObjectName('otRowBadge'); count.setProperty('otNeutralBadge',True); count.setFixedHeight(21); lr.addWidget(count,0,QtCore.Qt.AlignVCenter); w.setItemWidget(item,line)
            if values: set_list_key(w,old if old in values else (state['feature_order'][0] if w is fl and state['feature_order'] else values[0]))
        finally: w.blockSignals(False)
        sync_browse_colors(w)
    def sync_browse_colors(w):
        active=selected(w)
        for i in range(q(w,'count',0)):
            item=w.item(i); line=w.itemWidget(item)
            if line is None: continue
            key=str(item.data(QtCore.Qt.UserRole) or ''); on=bool(key and key==active)
            token='active' if on else 'idle'
            if line.property('ntBrowseState')==token: continue
            line.setProperty('ntBrowseState',token)
            layout=q(line,'layout')
            for j in range(q(layout,'count',0)):
                child=q(layout.itemAt(j),'widget')
                if child is None: continue
                name=q(child,'objectName','')
                if name=='otRowTag':
                    child.setStyleSheet('QLabel {background:%s;color:%s;border:0;border-radius:11px;padding:0 8px;font-family:"%s";font-size:11px;}' % (_nt_color('#5A3364') if on else _nt_color('#F5EBF2'),'#FFFFFF' if on else _nt_color('#5A3364'),ui_family))
                elif name=='otRowBadge' and child.property('otNeutralBadge'):
                    child.setStyleSheet(_nt_color('QLabel {background:%s;color:#514154;border:1px solid %s;border-radius:10px;padding:0 7px;font-family:"%s";font-size:11px;}') % ('#FFFFFF' if on else _nt_color('#F5EBF2'),_nt_color('#D6C0D6') if on else 'transparent',ui_family))
        viewport=q(w,'viewport')
        if viewport is not None: viewport.repaint()
    def combo_key(w):
        i=q(w,'currentIndex',-1)
        return str(w.itemData(i) or '') if i>=0 else ''
    def combo_fill(w, values, current=''):
        w.blockSignals(True); w.clear(); _nt_ui(w, 'addItem', 'None','')
        for key,name in values: _nt_ui(w, 'addItem', name,key)
        for i in range(q(w,'count',0)):
            w.setItemData(i,QtCore.QSize(100,27),QtCore.Qt.SizeHintRole)
            if getattr(w,'_elide_link_text',False): w.setItemData(i,str(w.itemText(i)),QtCore.Qt.ToolTipRole)
        for i in range(q(w,'count',0)):
            if str(w.itemData(i) or '')==current: w.setCurrentIndex(i); break
        w.blockSignals(False)
    def link_for(tag):
        d=state['data'] or {}; visible=engine.visible_classes(d) if d else {}
        return state['links'].get(tag,next(((p[1],p[2]) for p in d.get('pairs',[]) if p[0]==tag and p[1] in visible and p[2] in visible),('','')))
    def link_changed(*args):
        tag=state['feature']; a,b=combo_key(link_source),combo_key(link_target)
        if tag: state['links'][tag]=(a,b)
        update_link_note()
        update_add_rule()
        if tag in state['draft_features']: review_button.setEnabled(bool(state['choices'].get(tag) or draft_count(tag)) or bool(class_link_available(engine,state['data'],tag,True) and a and b and a!=b))
    def update_link_note():
        d=state['data']; tag=state['feature']; a,b=link_for(tag)
        for combo in (link_source,link_target):
            _nt_ui(combo, 'setToolTip', str(q(combo,'currentText','') or '')); combo.update()
        valid=bool(d and a and b and a!=b and a in d['classes'] and b in d['classes'])
        map_button.setEnabled(valid); map_button.setVisible(valid and class_link_available(engine,d,tag,tag in state['draft_features']))
        _nt_ui(map_button, 'setText', _nt_tr('Sort in Classes') if valid and (tag,a,b) in d.get('pairs',[]) else _nt_tr('Open Classes'))
        map_button.setAccessibleName(str(q(map_button,'text','Open Classes')))
        if valid:
            ac,bc=d['classes'][a],d['classes'][b]; am,bm=ac['members'],bc['members']; exp=engine.mapping_expectations(d,tag,a,b,a,am,bm,allow_aalt_naming=True)
            n=sum(1 for i in range(max(len(am),len(bm))) if i>=len(am) or i>=len(bm) or (exp[i] is not None and exp[i]!=bm[i])); unknown=sum(e is None for e in exp)
            draft=(tag,a,b) not in d.get('pairs',[])
            short=('%d unaligned'%n if n else ('Manual review' if unknown else 'Aligned'))
            _nt_ui(fc, 'setText', short+(' \u00b7 Draft' if draft else ''))
            rule_text='sub @%s by @%s;' % (ac['name'],bc['name'])
            _nt_ui(mapping_code, 'setText', rule_text); _nt_ui(mapping_code, 'setToolTip', rule_text); mapping_code.show(); mapping_divider.show()
            _nt_ui(fc, 'setToolTip', '%s \u00b7 sub @%s by @%s;%s' % (short,ac['name'],bc['name'],' (draft link)' if draft else ''))
            if n or unknown:
                bg,ink,border=(_nt_color('#FFF7FB'),'#8C3D00','#E8D9C6')
            else:
                bg,ink,border=('transparent','#2E7D32','transparent')
            fc.setStyleSheet('QLabel {background:%s;color:%s;border:1px solid %s;border-radius:10px;padding:0 6px;font-size:11px;font-weight:600;}'%(bg,ink,border))
        else:
            _nt_ui(mapping_code, 'setText', ''); mapping_code.hide(); mapping_divider.hide()
            _nt_ui(fc, 'setText', _nt_tr('Select pair')); _nt_ui(fc, 'setToolTip', _nt_tr('Choose two distinct classes to draft a mapping.') if tag!='kern' else _nt_tr('Kerning is managed in Kerning Studio.'))
            fc.setStyleSheet(_nt_color('QLabel {background:transparent;border:0;color:#514154;font-size:11px;}'))
    def show_feature(*args):
        d=state['data']; tag=selected(fl); is_kern=bool(d and tag=='kern'); state['feature']='' if is_kern else tag; sync_browse_colors(fl)
        add_rule_button.setEnabled(False); _nt_ui(add_rule_button, 'setToolTip', _nt_tr('Select a supported feature.')); sort_button.setVisible(bool(d and tag in ('liga','dlig','hlig','rlig') and tag in d['features'])); sort_button.setEnabled(not bool(draft_count(tag))); is_prefix=tag=='__prefix__' and bool(d); is_lookup=tag=='__lookup__' and bool(d); prefix_panel.setVisible(is_prefix); lookup_panel.setVisible(is_lookup); rules_frame.setVisible(not (is_prefix or is_lookup or is_kern)); kern_panel.setVisible(is_kern)
        if is_kern:
            map_button.setEnabled(False); map_button.hide(); map_frame.hide(); review_button.setEnabled(False); return
        if is_lookup:
            map_button.hide(); map_frame.hide(); refresh_lookup(); return
        if is_prefix:
            map_button.hide(); map_frame.hide(); return
        if not d or not tag:
            fill(ft,[]); _nt_ui(fh, 'setText', _nt_tr('Select a feature')); _nt_ui(fc, 'setText', ''); feature_desc.hide(); filters_frame.hide(); _nt_ui(summary, 'setText', _nt_tr('Scan the font to inspect OpenType features.')); map_button.setEnabled(False); map_button.hide(); review_button.setEnabled(False); update_review_label(_nt_tr('Apply')); _nt_ui(selection_note, 'setText', _nt_tr('0 rules selected')); bulk_check.blockSignals(True); bulk_check.setChecked(False); bulk_check.setEnabled(False); bulk_check.hide(); bulk_check.blockSignals(False); map_frame.hide(); return
        pending=state['manual'].get(tag,[]); changes=state['changes'].get(tag,{}); pending_rows=[manual_display(line) for line in pending]; change_rows={}; rows=[]
        for r in d['rules'].get(tag,[]):
            old_line=engine.editable_rule_line(d,tag,*r) if changes else None
            if old_line in changes:
                replacement=changes[old_line]; changed=manual_display(replacement) if replacement else (r[0],r[1],'Pending removal'); change_rows[changed]=old_line; rows.append(changed)
            else: rows.append(r)
        pairs={(a,b) for a,b,k in pending_rows+list(change_rows) if k=='Pending'}; rows=[r for r in rows if r[2]!='Candidate' or r[:2] not in pairs]+pending_rows; state['change_rows']=change_rows; update_add_rule(); _nt_ui(fh, 'setText', tag+' - '+title(tag)); _nt_ui(fh, 'setToolTip', tag+' - '+title(tag)); visible=engine.visible_classes(d); opts=[(k,'@'+c['name']) for k,c in sorted(visible.items())]; a,b=link_for(tag)
        combo_fill(link_source,opts,a); combo_fill(link_target,opts,b); map_frame.setVisible(class_link_available(engine,d,tag,tag in state['draft_features'])); update_link_note()
        inc,missing=tuple(sum(r[2]==kind for r in rows) for kind in ('Included','Candidate'))
        other_count=len(rows)-inc-missing-draft_count(tag)
        _nt_ui(feature_desc, 'setText', localized_description(tag)); feature_desc.show()
        _nt_ui(summary, 'setText', _nt_tr('%d included \u00B7 %d missing candidates%s') % (inc,missing,(' \u00B7 %d other rules'%other_count) if other_count else '')); _nt_ui(summary, 'setText', str(q(summary,'text',''))+(' \u00b7 %d pending'%draft_count(tag) if draft_count(tag) else '')); _nt_ui(summary, 'setToolTip', str(q(summary,'text','')))
        if engine.manual_reason(d,tag).startswith('Class-based') and not class_link_available(engine,d,tag,False):
            _nt_ui(summary, 'setText', str(q(summary,'text',''))+' \u00b7 Manage glyphs in Classes'); _nt_ui(summary, 'setToolTip', str(q(summary,'text','')))
        # When only included rules exist, search is sufficient. Keep the filter
        # row available whenever a non-default filter is selected or useful.
        filters_frame.setVisible(bool(missing or other_count or draft_count(tag) or q(filt,'currentIndex',0)))
        filter_=str(q(filt,'currentText','All')); query=str(q(glyph_filter,'text','')).strip().lower()
        for j,fb in enumerate(filter_buttons):
            fb.setChecked(j==q(filt,'currentIndex',0))
        choices=state['choices'].setdefault(tag,{(a,b) for a,b,kind in rows if kind=='Candidate'}); choices.difference_update(pairs)
        state['filling']=True; ft.blockSignals(True)
        try:
            shown=sorted([r for r in rows if (filter_=='All' or r[2]==filter_ or (filter_=='Candidate' and r[2] in ('Pending','Pending removal')) or (filter_=='Other rules' and r[2] not in ('Included','Candidate','Pending','Pending removal'))) and (not query or query in r[0].lower() or query in r[1].lower())],key=lambda r:0 if r[2] in ('Pending','Pending removal') else 1 if r[2]=='Candidate' else 2)
            state['shown_rules']=shown
            fill(ft,shown)
            for i in range(q(ft,'rowCount',0)):
                kind=rule_status_text(ft.item(i,2))
                if kind=='Pending removal':
                    for col in range(3):
                        cell=ft.item(i,col); cell.setFlags(QtCore.Qt.NoItemFlags); cell.setForeground(QtGui.QBrush(QtGui.QColor(_nt_color('#988E97')))); _nt_ui(cell, 'setToolTip', _nt_tr('Pending removal \u00b7 Right-click to undo before Apply.'))
                if kind=='Pending':
                    a=str(q(ft.item(i,0),'text','')); b=str(q(ft.item(i,1),'text','')); line=next((line for line in pending if manual_display(line)[:2]==(a,b)),changes.get(change_rows.get(shown[i]),'')); _nt_ui(ft.item(i,2), 'setToolTip', 'Pending \u00b7 '+(line or '')+' \u00b7 Right-click to edit or remove.')
                if kind=='Missing':
                    it=ft.item(i,0); it.setFlags(q(it,'flags') | QtCore.Qt.ItemIsUserCheckable); it.setCheckState(QtCore.Qt.Checked if (str(q(it,'text','')),str(q(ft.item(i,1),'text',''))) in choices else QtCore.Qt.Unchecked)
        finally: ft.blockSignals(False); state['filling']=False
        _nt_ui(selection_note, 'setText', _nt_tr('%d rules selected')%(len(choices)+draft_count(tag))); update_review_label(_nt_tr('Apply')); review_button.setEnabled(bool(choices or draft_count(tag)) or bool(tag in state['draft_features'] and class_link_available(engine,d,tag,True) and all(link_for(tag)) and len(set(link_for(tag)))==2)); sync_bulk_check()
        ft.clearSelection()
    def pending_pairs(tag):
        lines=state['manual'].get(tag,[])+[v for v in state['changes'].get(tag,{}).values() if v]
        return {manual_display(line)[:2] for line in lines}
    def sync_bulk_check():
        d=state['data']; tag=state['feature']
        all_missing={(a,b) for a,b,k in (d['rules'].get(tag,[]) if d and tag else []) if k=='Candidate'}-pending_pairs(tag)
        choices=state['choices'].get(tag,set())
        bulk_check.blockSignals(True)
        try:
            bulk_check.setVisible(bool(all_missing)); bulk_check.setEnabled(bool(all_missing)); bulk_check.setChecked(bool(all_missing) and all_missing.issubset(choices))
        finally: bulk_check.blockSignals(False)
    def select_candidates(enabled):
        d=state['data']; tag=state['feature'];
        if d and tag:
            state['choices'][tag]=({(a,b) for a,b,k in d['rules'].get(tag,[]) if k=='Candidate'}-pending_pairs(tag)) if enabled else set(); show_feature()
    def copy_rule(row=None):
        i=q(ft,'currentRow',-1) if row is None else row
        if i<0:return
        a=str(q(ft.item(i,0),'text','')); b=str(q(ft.item(i,1),'text','')); kind=rule_status_text(ft.item(i,2))
        if kind in ('Included','Missing'): _nt_ui(q(QtGui.QApplication,'clipboard'), 'setText', 'sub %s by %s;'%(a,b))
    def show_class(*args):
        d=state['data']; key=selected(cl); state['class']=key; sync_browse_colors(cl)
        if not d or key not in d['classes']:
            if edit['key']: cancel_edit()
            _nt_ui(ch, 'setText', _nt_tr('Select a class')); _nt_ui(cm, 'setText', ''); fill(compare,[]); combo_fill(pair_select,[]); combo_fill(write_select,[]); _nt_ui(pair_code, 'setText', _nt_tr('Select a class.')); update_sync_button(); return
        if edit['key'] and edit['key']!=key: cancel_edit()
        c=d['classes'][key]; _nt_ui(ch, 'setText', '@'+c['name']); _nt_ui(cm, 'setText', class_group(c)+' \u00B7 %d ordered members \u00B7 Used in: '%len(c['members'])+(', '.join(c['used']) or 'Not referenced')); _nt_ui(cm, 'setToolTip', str(q(cm,'text',''))+'\n'+c.get('display_origin',c['origin'])); stack.setMinimumHeight(0)
        setup_class_links(key)
    def refresh_suggestions():
        d=state['data'] or {}
        tags=[k for k in d.get('suggestions',{}) if k not in state['feature_order'] and k!='kern']
        while q(suggestion_rows,'count',0):
            item=suggestion_rows.takeAt(0); w=q(item,'widget')
            if w is not None: w.hide(); w.deleteLater()
        _nt_ui(suggestion_count, 'setText', str(len(tags)))
        for k in tags:
            count=len(d['suggestions'][k]); hint='%d candidate%s'%(count,'' if count==1 else 's')
            line=QtGui.QFrame(); line.setObjectName('otSuggestionRow'); line.setFixedHeight(44)
            line.setStyleSheet(_nt_color('QFrame#otSuggestionRow {background:#FBF1F8;border:1px dashed #CFC3CD;border-radius:8px;}'))
            lr=QtGui.QHBoxLayout(line); lr.setContentsMargins(8,2,8,2); lr.setSpacing(6)
            tag_label=label(k); tag_label.setWordWrap(False); tag_label.setFixedHeight(22)
            tag_label.setStyleSheet(_nt_color('QLabel {background:#F5EBF2;color:#5A3364;border:0;border-radius:11px;padding:0 8px;font-family:"%s";font-size:11px;}')%ui_family)
            lr.addWidget(tag_label,0,QtCore.Qt.AlignVCenter)
            desc=QtGui.QVBoxLayout(); desc.setContentsMargins(0,0,0,0); desc.setSpacing(1)
            nm=label(''); _nt_ui(nm, 'setText', title(k)); nm.setWordWrap(False); nm.setMinimumWidth(0); nm.setSizePolicy(QtGui.QSizePolicy.Ignored,QtGui.QSizePolicy.Preferred); _nt_ui(nm, 'setToolTip', title(k)); desc.addWidget(nm)
            detail=label(hint); detail.setWordWrap(False); detail.setStyleSheet(_nt_color('color:#6A596C;background:transparent;border:0;font-size:10px;')); desc.addWidget(detail); lr.addLayout(desc,1)
            add=button(_nt_tr('Add') if icon_family else _nt_tr('+ Add'),lambda tag=k:add_feature(tag)); add.setObjectName('otFeatureEdit'); action_control(add); _nt_ui(add, 'setToolTip', 'Add '+k+' to draft'); set_system_icon(add,'\uE710',_nt_color('#5A3364'),16); lr.addWidget(add,0,QtCore.Qt.AlignVCenter)
            suggestion_rows.addWidget(line)
        suggestion_rows.addStretch(1)
        # Up to three rows visible; only this card scrolls if there are more.
        n=min(3,len(tags)); suggestion_scroll.setFixedHeight(15+44*n+4*max(0,n-1))
        suggestion_card.setVisible(bool(tags))
    def refresh_features():
        d=state['data'];
        if not d:return
        displayed=list(state['feature_order'])
        if 'kern' in d['features']:
            displayed.insert(min(list(d['features']).index('kern'),len(displayed)), 'kern')
        _nt_ui(feature_buttons['count'], 'setText', str(len(displayed)))
        state['rebuilding']=True
        try: list_items(fl,['__prefix__','__lookup__','__feature_heading__']+displayed)
        finally: state['rebuilding']=False
        refresh_suggestions(); show_feature(); update_order_buttons()
    def refresh_classes():
        d=state['data'];
        if not d:return
        list_items(cl,[k for k in sorted(engine.visible_classes(d)) if str(q(cs,'text','')).lower() in k.lower()]); show_class()
    def refresh_lists(*args):
        refresh_features(); refresh_classes()
    def refresh_lookup():
        d=state['data']; data=shared_lookups(engine,d) if d else {}; names=list(data); state['lookup_names']=names
        current=lookup_selection(names,state.get('lookup_selected','')); lookup_list.blockSignals(True)
        try:
            lookup_list.clear()
            for n,v in data.items():
                kinds=', '.join(dict.fromkeys(r[2] for r in lookup_rows(v['nodes']))) or 'Other'
                used=', '.join(t for t in v['used'] if t!='kern') or 'Not referenced'
                item=_nt_new(QtGui.QListWidgetItem); item.setData(QtCore.Qt.UserRole,n); item.setSizeHint(QtCore.QSize(100,76)); _nt_ui(item, 'setToolTip', n+' \u00b7 '+kinds+' \u00b7 Used in: '+used); _nt_ui(lookup_list, 'addItem', item)
                card=QtGui.QWidget(); card.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); card.setStyleSheet('background:transparent;border:0;'); cv=QtGui.QVBoxLayout(card); cv.setContentsMargins(10,6,10,6); cv.setSpacing(4)
                name=label(n); name.setFont(host.theme.native_font(QtGui,ui_family,13,True)); name.setWordWrap(True); name.setMinimumWidth(0); name.setStyleSheet('font-family:"'+ui_family+_nt_color('";font-size:13px;font-weight:600;color:#1F1A1F;background:transparent;')); cv.addWidget(name,1)
                meta_row=QtGui.QHBoxLayout(); meta_row.setSpacing(6)
                kind=label(kinds); kind.setObjectName('otLookupKind'); kind.setWordWrap(False); kind.setFixedHeight(21); _nt_ui(kind, 'setToolTip', kinds); meta_row.addWidget(kind,0,QtCore.Qt.AlignVCenter); meta_row.addStretch(1)
                meta=label(used); meta.setWordWrap(True); meta.setMinimumWidth(0); meta.setAlignment(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter); meta.setStyleSheet(_nt_color('font-size:11px;color:#514154;background:transparent;')); meta_row.addWidget(meta,1); cv.addLayout(meta_row); lookup_list.setItemWidget(item,card)
            if current: set_list_key(lookup_list,current)
        finally: lookup_list.blockSignals(False)
        _nt_ui(lookup_count, 'setText', str(len(names))); show_lookup()
    def show_lookup(*args):
        d=state['data']; n=selected(lookup_list); names=state.get('lookup_names',[])
        for idx in range(q(lookup_list,'count',0)):
            item=lookup_list.item(idx); card=lookup_list.itemWidget(item)
            if card is None: continue
            active=str(item.data(QtCore.Qt.UserRole) or '')==n
            meta_layout=q(q(card,'layout').itemAt(1),'layout'); kind=q(meta_layout.itemAt(0),'widget') if meta_layout is not None else None
            if kind is not None:
                kind.setStyleSheet('QLabel {background:%s;color:%s;border:0;border-radius:10px;padding:0 7px;font-size:11px;}' % (_nt_color('#5A3364') if active else _nt_color('#F2DBF3'),'#FFFFFF' if active else _nt_color('#5A3364')))
        viewport=q(lookup_list,'viewport')
        if viewport is not None: viewport.repaint()
        while q(lookup_used_links,'count',0):
            item=lookup_used_links.takeAt(0); widget=q(item,'widget')
            if widget is not None: widget.deleteLater()
        present=bool(d and n in names); lookup_empty.setVisible(not present); lookup_rules.setVisible(present); lookup_copy.setEnabled(present); lookup_fea.setEnabled(present); lookup_edit.setEnabled(False); lookup_kind.setVisible(present); lookup_link_scroll.setVisible(present); lookup_used_caption.setVisible(present)
        if not present:
            state['lookup_selected']=''; _nt_ui(lookup_detail, 'setText', _nt_tr('No lookup selected')); _nt_ui(lookup_desc, 'setText', ''); _nt_ui(lookup_statement_count, 'setText', ''); fill(lookup_rules,[]); return
        state['lookup_selected']=n; v=d['lookups'][n]; rows=lookup_rows(v['nodes']); kinds=', '.join(dict.fromkeys(r[2] for r in rows)) or 'Other'; _nt_ui(lookup_detail, 'setText', n); reason=engine.lookup_edit_reason(d,n); lookup_edit.setEnabled(not reason); _nt_ui(lookup_edit, 'setToolTip', reason or 'Edit this shared substitution lookup. All referencing features are affected.'); _nt_ui(lookup_kind, 'setText', kinds); _nt_ui(lookup_kind, 'setToolTip', kinds); _nt_ui(lookup_desc, 'setText', _nt_tr('Read-only') if reason else _nt_tr('Editable shared definition')); _nt_ui(lookup_desc, 'setToolTip', reason or 'Changes affect all referencing features.'); _nt_ui(lookup_statement_count, 'setText', '%d %s'%(len(rows),'statement' if len(rows)==1 else 'statements'))
        fill(lookup_rules,[r[:2] for r in rows])
        for i,r in enumerate(rows):
            for j in (0,1):
                cell=lookup_rules.item(i,j); cell.setFont(host.theme.native_font(QtGui, ui_family, host.components.ROW_TEXT, False)); _nt_ui(cell, 'setToolTip', r[j]+' \u2014 '+r[2])
        used=[t for t in v['used'] if t in state['feature_order']]
        # One button per referenced feature, using compact labels (scrolling not needed for common shared definitions).
        for tag in used:
            b=button(tag,lambda t=tag:jump_feature(t)); set_system_icon(b,'\uE72A',_nt_color('#5A3364'),14); _nt_ui(b, 'setToolTip', 'Open '+tag); lookup_used_links.addWidget(b,0,QtCore.Qt.AlignVCenter)
        if not used: lookup_used_links.addWidget(label(_nt_tr('Not referenced')))
        lookup_used_links.addStretch(1)
    def edit_lookup():
        d=state['data']; n=state.get('lookup_selected','')
        if not d or not n:return
        reason=engine.lookup_edit_reason(d,n)
        if reason:show_text('Lookup / '+n,reason);return
        old=lookup_source(engine,d['prefix'],n)
        dlg=QtGui.QDialog(page); _nt_ui(dlg, 'setWindowTitle', 'Edit lookup / '+n); dlg.resize(680,440)
        l=QtGui.QVBoxLayout(dlg); l.addWidget(label('Used in: '+(', '.join(d['lookups'][n]['used']) or 'Not referenced')+'. Changes affect every reference.'))
        editor=code_editor(QtGui.QPlainTextEdit()); editor.setPlainText(old); l.addWidget(editor,1)
        rr=QtGui.QHBoxLayout(); rr.addStretch(1); rr.addWidget(button(_nt_tr('Cancel'),dlg.reject)); rr.addWidget(button(_nt_tr('Review'),dlg.accept,True)); l.addLayout(rr)
        if execute(dlg)!=QtGui.QDialog.Accepted:return
        draft=str(q(editor,'plainText',''))
        # QPlainTextEdit normalizes CRLF; preserve the original block newline style.
        if '\r\n' in old: draft=draft.replace('\r\n','\n').replace('\n','\r\n')
        try:
            new=engine.lookup_draft(d,n,draft)
            if new==d['prefix']:return
            confirm_text('Review lookup / '+n,'Before:\n'+old+'\n\nAfter:\n'+draft+'\n\nUsed in: '+(', '.join(d['lookups'][n]['used']) or 'Not referenced')+'\nAll references use the edited definition. Compile and Save manually.',lambda:engine.write_lookup(active_font(),fontlab,d,n,draft))
        except Exception as exc:show_text('Lookup / '+n,str(exc))
    def copy_lookup():
        d=state['data']; n=state.get('lookup_selected','')
        if d and n: _nt_ui(q(QtGui.QApplication,'clipboard'), 'setText', lookup_source(engine,d['prefix'],n))
    def view_lookup_fea():
        d=state['data']; n=state.get('lookup_selected','')
        if d and n: show_text('Lookup / '+n,lookup_source(engine,d['prefix'],n))
    lookup_list.currentItemChanged.connect(show_lookup)
    def open_reorder():
        if not state['data']:return
        tabs.setCurrentIndex(0)
        if not state['editing_features']:toggle_feature_edit()
    def jump_feature(tag):
        tabs.setCurrentIndex(0); fs.clear(); glyph_filter.clear();
        if is_lookup_key(tag):
            state['lookup_selected']=tag[7:]; set_list_key(fl,'__lookup__'); refresh_lookup()
        else: set_list_key(fl,tag)
        filt.setCurrentIndex(0)
    def jump_pair(tag,a,b):
        tabs.setCurrentIndex(1); cancel_edit(); cs.clear(); set_list_key(cl,b); state['pairs'][b]=a; state['write_to'][b]=tag; setup_class_links(b); update_compare()
    def jump_order(item):
        tag=str(item.data(QtCore.Qt.UserRole) or ''); jump_feature(tag)
    def diagnostic_parser_issues(d):
        # Candidate discovery is surfaced in Features / Suggested by scan.
        # Do not count optional substitutions as diagnostics.
        return [r for r in engine.visible_issues(d)
                if not (r[0] == 'Suggestion' and r[2].startswith('Candidate '))]

    def validation_records(d):
        out=[]; visible=engine.visible_classes(d)
        for level,scope,detail in diagnostic_parser_issues(d):
            cat=1 if scope in d['classes'] or 'Class length' in detail or 'Mapping ' in detail else 3 if scope=='FEA prefix' or scope.startswith('FEA prefix:') or 'lookup' in detail.lower() else 2
            out.append((level,scope,detail,cat,None))
        out.extend(('Incomplete','Reader',w,3,None) for w in d['warnings'])
        for tag,a,b in dict.fromkeys(d['pairs']):
            if a not in visible or b not in visible:continue
            aa,bb=visible[a]['members'],visible[b]['members']; ex=engine.mapping_expectations(d,tag,a,b,a,aa,bb,allow_aalt_naming=True)
            wrong=sum(1 for i in range(max(len(aa),len(bb))) if i>=len(aa) or i>=len(bb) or (ex[i] is not None and ex[i]!=bb[i])); uncertain=sum(e is None for e in ex)
            out.append(('Review' if wrong else 'Suggestion' if uncertain else 'Passed',tag,'@%s \u2192 @%s \u00b7 %d differences, %d uncertain'%(visible[a]['name'],visible[b]['name'],wrong,uncertain),1,(tag,a,b)))
        out.append(('Info','FEA prefix','%d language systems \u00b7 optional declarations'%len(engine.language_systems(d['prefix'])),3,None))
        try:
            order=[t for t in d['features'] if t!='kern']; suggested,notes=engine.suggest_feature_order(d['features'],order,d['prefix'])
            for note in notes:
                scope=next((t for t in order if re.search(r'\b'+re.escape(t)+r'\b',note)), '')
                if scope:out.append(('Suggestion',scope,'Feature source order: '+note,2,None))
        except Exception:pass

        for tag in state['feature_order']:
            if tag not in d['features']:continue
            kinds=d.get('rule_types',{}).get(tag,{})
            if kinds: out.append(('Info',tag,', '.join('%s: %d'%(k,v) for k,v in kinds.items()),2,None))
        return out
    def scan():
        try:
            cancel_edit(); f=fontlab.CurrentFont(); identity=active_font_identity(fontlab,f,q); d=engine.snapshot(f,fontlab); feature_buttons['add'].setEnabled(True); feature_buttons['edit'].setEnabled(True); state['data']=d; state['font']=f; state['font_identity']=identity; state['feature_order']=[k for k in d['features'] if k!='kern']; state['draft_features'].clear(); state['draft_names'].clear(); prefix_editor.setPlainText(engine.language_system_text(d['prefix'])); state['paths'].clear(); state['outline_errors']={}; state['choices'].clear(); state['manual'].clear(); state['changes'].clear(); state['links'].clear(); state['pairs'].clear(); state['write_to'].clear(); refresh_lists(); filter_validation(); _nt_ui(status, 'setText', _nt_tr('Partial scan \u2014 see Validation for reader warnings.') if d['warnings'] else ''); status.setVisible(bool(d['warnings']))
            host.record_event('OpenType Studio','Scan','Review' if d['warnings'] else 'Completed','%d features; %d reader warnings'%(len(d['features']),len(d['warnings'])), '\n'.join(map(str,d['warnings'])))
        except Exception as e:
            state['data']=None; kern_panel.hide(); add_rule_button.setEnabled(False); _nt_ui(feature_buttons['count'], 'setText', '0'); update_order_buttons(); feature_buttons['add'].setEnabled(False); feature_buttons['edit'].setEnabled(False); refresh_suggestions(); fl.clear(); cl.clear(); fill(ft,[]); fill(compare,[]); clear_diagnostics(); diagnostic_scroll.hide(); _nt_ui(vh, 'setText', _nt_tr('Scan failed')); _nt_ui(banner_title, 'setText', _nt_tr('Scan failed')); _nt_ui(banner_meta, 'setText', _nt_tr('No current validation result')); _nt_ui(empty, 'setText', str(e)); empty.show(); _nt_ui(status, 'setText', 'Scan failed: '+str(e)); status.show()
            host.record_event('OpenType Studio','Scan','Failed',str(e))
    def feature_code():
        d=state['data']; tag=state['feature'];
        if d and tag:
            try:
                pending=state['manual'].get(tag,[])
                code=manual_preview(d,tag) if draft_count(tag) else d['features'].get(tag,'Feature not present.')
                if not draft_count(tag) and tag in state['draft_names']:
                    chosen=state['choices'].get(tag,set()); a,b=link_for(tag)
                    base=engine.feature_draft(d,tag,chosen,(a,b) if not chosen and a and b and a!=b else None) if chosen or (a and b and a!=b) else None
                    code=engine.with_stylistic_name(tag,base,state['draft_names'][tag])
                show_text('FEA details / '+tag,code)
            except Exception as exc:show_text('FEA details / '+tag,str(exc))
    def active_font():
        f=fontlab.CurrentFont(); old=state['font']; identity=active_font_identity(fontlab,f,q)
        if not same_active_font(old,f,state['font_identity'],identity):
            raise RuntimeError('Cannot confirm the same active font. Scan again. If this repeats, report the font identity: scanned %r; current %r.' % (state['font_identity'],identity))
        return f
    def confirm_text(title,text,action):
        dlg=QtGui.QDialog(page); _nt_ui(dlg, 'setWindowTitle', title); dlg.resize(670,430); l=QtGui.QVBoxLayout(dlg)
        e=code_editor(QtGui.QPlainTextEdit()); e.setReadOnly(True); e.setPlainText(text); l.addWidget(e,1)
        rr=QtGui.QHBoxLayout(); rr.addStretch(1); rr.addWidget(button(_nt_tr('Cancel'),dlg.reject)); rr.addWidget(button(_nt_tr('Apply'),dlg.accept,True)); l.addLayout(rr)
        if execute(dlg)==QtGui.QDialog.Accepted:
            try:
                action(); host.record_event('OpenType Studio','Apply','Verified',title,'Writeback completed; save manually in FontLab.'); scan(); _nt_ui(status, 'setText', _nt_tr('Writeback verified. Save the font manually in FontLab.')); status.show()
            except Exception as exc:
                host.record_event('OpenType Studio','Apply','Review',str(exc)); show_text('Writeback / check font',str(exc))
    def add_feature(tag=None):
        d=state['data']
        if not d:return
        if tag in state['feature_order']: set_list_key(fl,tag); return
        name=''
        if tag is None or engine.STYLISTIC_SET.fullmatch(tag):
            choices=[k for k in sorted(engine.FEATURE_NAMES) if k not in state['feature_order'] and k!='kern']
            dlg=QtGui.QDialog(page); _nt_ui(dlg, 'setWindowTitle', _nt_tr('Add OpenType feature'))
            dlg.setFont(host.theme.native_font(QtGui,ui_family,13)); dlg.setStyleSheet(str(q(page,'styleSheet',''))+_nt_color(' QDialog {background:#FFF7FB;}')); dlg.setMinimumWidth(400)
            body=QtGui.QVBoxLayout(dlg); body.setContentsMargins(16,14,16,14); body.setSpacing(10)
            body.addWidget(label('Feature'))
            picker=combo_box(); picker.setFont(host.theme.native_font(QtGui,ui_family,13)); picker.setStyleSheet(_nt_color('QComboBox#otCombo {background:#FBF1F8;color:#5A3364;border:1px solid #CFC3CD;border-radius:8px;padding:0 30px 0 10px;font-size:13px;} QComboBox#otCombo:hover,QComboBox#otCombo:focus {border-color:#5A3364;} QComboBox#otCombo::drop-down {width:26px;border:0;background:transparent;} QComboBox#otCombo::down-arrow {image:none;width:0;height:0;}'))
            for k in choices: _nt_ui(picker, 'addItem', k+' \u2014 '+standard_feature_title(k))
            _nt_ui(picker, 'addItem', 'Custom tag\u2026'); body.addWidget(picker)
            if tag in choices: picker.setCurrentIndex(choices.index(tag))
            custom_label=label(_nt_tr('Feature tag')); custom=QtGui.QLineEdit(); _nt_ui(custom, 'setPlaceholderText', _nt_tr('Four-character tag')); custom.setMaxLength(4); body.addWidget(custom_label); body.addWidget(custom)
            name_label=label(_nt_tr('Stylistic Set name (optional)')); name_edit=QtGui.QLineEdit(); _nt_ui(name_edit, 'setPlaceholderText', _nt_tr('e.g. Rounded Alternates')); body.addWidget(name_label); body.addWidget(name_edit)
            error=label(''); error.setStyleSheet('color:#BA1A1A;background:transparent;border:0;font-size:12px;'); body.addWidget(error); error.hide()
            rr=QtGui.QHBoxLayout(); rr.addStretch(1); rr.addWidget(button(_nt_tr('Cancel'),dlg.reject)); chosen=[]
            def current_tag():
                idx=int(q(picker,'currentIndex',-1)); return choices[idx] if 0<=idx<len(choices) else str(q(custom,'text','')).strip()
            def update(*args):
                is_custom=int(q(picker,'currentIndex',-1))==len(choices)
                custom_label.setVisible(is_custom); custom.setVisible(is_custom)
                is_ss=bool(engine.STYLISTIC_SET.fullmatch(current_tag())); name_label.setVisible(is_ss); name_edit.setVisible(is_ss)
                error.hide(); dlg.adjustSize()
            def accept():
                import re
                t=current_tag(); n=str(q(name_edit,'text','')).strip() if engine.STYLISTIC_SET.fullmatch(t) else ''
                try:
                    if not re.fullmatch(r'[A-Za-z0-9]{4}',t) or t=='kern':raise ValueError('Use a four-character feature tag other than kern.')
                    if t in state['feature_order']:raise ValueError('Feature already exists.')
                    engine.stylistic_name_block(t,n)
                except ValueError as exc: _nt_ui(error, 'setText', str(exc)); error.show(); dlg.adjustSize(); return
                chosen.append((t,n)); dlg.accept()
            add=button(_nt_tr('Add'),accept,True); set_system_icon(add,'\uE710','#FFFFFF',16); rr.addWidget(add); body.addLayout(rr)
            picker.currentIndexChanged.connect(update); custom.textChanged.connect(update); update()
            try:
                if execute(dlg)!=QtGui.QDialog.Accepted or not chosen:return
                tag,name=chosen[0]
            finally:dlg.deleteLater()
        import re
        if not re.fullmatch(r'[A-Za-z0-9]{4}',tag) or tag=='kern':show_text('Invalid tag','Use a four-character feature tag other than kern.');return
        if tag not in state['feature_order']:
            state['feature_order'].append(tag); state['draft_features'].add(tag); d['rules'].setdefault(tag,[])
            if name: state['draft_names'][tag]=name
        refresh_features(); set_list_key(fl,tag)
    def remove_feature(tag=None):
        d=state['data']; tag=tag or state['feature']
        if not d or not state['editing_features'] or not tag or tag not in state['feature_order']:return
        if tag in state['draft_features']:
            state['draft_features'].discard(tag); state['draft_names'].pop(tag,None); state['feature_order'].remove(tag); state['choices'].pop(tag,None); state['manual'].pop(tag,None); state['changes'].pop(tag,None); refresh_features();return
        old=d['features'].get(tag)
        if old is not None: confirm_text('Remove '+tag,'Remove this feature from FontLab memory? Other features are not edited.\n\n'+old,lambda:engine.write_feature(active_font(),tag,old,None))
    def add_language(line):
        old=str(q(prefix_editor,'plainText',''))
        if not set(engine.language_systems(line)).issubset(engine.language_systems(old)):
            prefix_editor.setPlainText(old.rstrip()+'\n'+line if old.strip() else line)
    def save_prefix():
        d=state['data']
        if not d:return
        if any('prefix unavailable' in w.lower() for w in d['warnings']):show_text('Prefix unavailable','Cannot verify current prefix.');return
        old=d['prefix']; draft=str(q(prefix_editor,'plainText',''))
        try: new=engine.merge_language_systems(old,draft)
        except ValueError as exc: show_text('Language Systems',str(exc)); return
        if old!=new:confirm_text('Review Language Systems',engine.language_system_text(new)+'\n\nOther prefix definitions are preserved.',lambda:engine.write_prefix(active_font(),old,new))
    def remove_prefix():
        d=state['data']
        if not d:return
        if any('prefix unavailable' in w.lower() for w in d['warnings']):show_text('Prefix unavailable','Cannot verify current prefix.');return
        old=d['prefix']; new=engine.merge_language_systems(old,'')
        if new==old:show_text('Prefix','No language declarations to remove.');return
        confirm_text('Remove Language Systems','Remove these language declarations?\n\n'+engine.language_system_text(old)+'\n\nClass and lookup definitions are retained.',lambda:engine.write_prefix(active_font(),old,new))
    def draft_count(tag):
        return len(state['manual'].get(tag,[]))+len(state['changes'].get(tag,{}))
    def manual_display(line):
        kind,src,dst,before,after=engine.manual_rule_parts(line)
        left=' '.join(src) if kind!='Contextual' else ' '.join((*before,src[0]+"'",*after))
        return (left,' '.join(dst) if kind!='Alternate' else '['+' '.join(dst)+']','Pending')
    def remove_manual_rule(tag,a,b):
        state['manual'][tag]=[line for line in state['manual'].get(tag,[]) if manual_display(line)[:2]!=(a,b)]; show_feature()
    def add_rule_reason():
        d=state['data']; tag=state['feature']
        reason=engine.manual_reason(d,tag)
        if reason:return reason
        if tag in state['draft_features'] and all(link_for(tag)) and len(set(link_for(tag)))==2:return 'Class mapping selected. Manage members in Classes.'
        if not engine.manual_types(d,tag):return 'This feature mixes rule types or uses an unsupported substitution.'
        return ''
    def update_add_rule():
        reason=add_rule_reason(); add_rule_button.setEnabled(not reason); _nt_ui(add_rule_button, 'setToolTip', reason or 'Choose existing glyphs and preview a new substitution.')
        if reason.startswith('Class-based'):
            _nt_ui(map_button, 'setToolTip', reason)
    def add_manual_rule(old_line=None,pending_line=None):
        reason=add_rule_reason()
        if reason:return
        d=state['data']; tag=state['feature']
        try:
            font=active_font(); names=sorted(str(n) for n in font.keys()); cmap={}
            for n in names:
                try:
                    for cp in engine.read_qt_value(font[n],'unicodes',()) or ():
                        if isinstance(cp,int):cmap.setdefault(cp,[]).append(n)
                except Exception:pass
        except Exception as exc:show_text('Add rule',str(exc));return
        current=dict(d,names=set(names)); dlg=QtGui.QDialog(page); _nt_ui(dlg, 'setWindowTitle', ('Edit substitution / ' if old_line or pending_line else 'Add substitution / ')+tag); dlg.resize(860,510); dlg.setStyleSheet(str(q(page,'styleSheet',''))+_nt_color(' QDialog {background:#FFF7FB;}')); dlg.setFont(ui_font)
        outer=QtGui.QVBoxLayout(dlg); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        head=QtGui.QFrame(); head.setObjectName('otSectionHead'); hl=QtGui.QVBoxLayout(head); hl.setContentsMargins(16,12,16,12); hl.setSpacing(4); hl.addWidget(heading(_nt_tr('Edit substitution') if old_line or pending_line else _nt_tr('Add substitution'))); hl.addWidget(label(tag+' \u00b7 Existing glyphs only')); outer.addWidget(head)
        toolbar=QtGui.QWidget(); toolbar.setStyleSheet('background:#FFFFFF;'); type_row=QtGui.QHBoxLayout(toolbar); type_row.setContentsMargins(16,8,16,8); type_row.setSpacing(4)
        kind=QtGui.QComboBox(); supported=list(engine.manual_types(current,tag)); _nt_ui(kind, 'addItems', supported); kind.hide(); kind_buttons=[]; kind_group=QtGui.QButtonGroup(dlg); kind_group.setExclusive(True)
        for name in ('Ligature','Single','Multiple','Alternate','Contextual'):
            b=_nt_new(QtGui.QPushButton, _nt_tr(name)); b.setCheckable(True); b.setEnabled(name in supported); b.setFixedHeight(30); b.setStyleSheet(_nt_color('QPushButton {background:white;color:#514154;border:1px solid #CFC3CD;border-radius:6px;padding:0 10px;font-size:12px;} QPushButton:checked {background:#5A3364;color:white;border-color:#5A3364;} QPushButton:disabled {color:#A69CA5;background:#F5EBF2;}')); type_row.addWidget(b); kind_group.addButton(b); kind_buttons.append((name,b))
            if name in supported: b.clicked.connect(lambda *args,n=name:kind.setCurrentIndex(supported.index(n)))
        type_row.addStretch(1)
        # Keep the internal mode index for the existing tokenizer and picker.
        # The visible selector is an exclusive, joined segmented control.
        mode=QtGui.QComboBox(); _nt_ui(mode, 'addItems', ['Glyph names','Text']); mode.hide()
        mode_frame=QtGui.QFrame(); mode_frame.setObjectName('otPickerMode'); mode_frame.setStyleSheet(_nt_color('QFrame#otPickerMode {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:8px;}')); mode_frame.setFixedHeight(30)
        mode_row=QtGui.QHBoxLayout(mode_frame); mode_row.setContentsMargins(0,0,0,0); mode_row.setSpacing(0)
        mode_group=QtGui.QButtonGroup(dlg); mode_group.setExclusive(True); mode_buttons=[]
        for idx,caption in enumerate(('Glyph names','Text')):
            b=_nt_new(QtGui.QPushButton, _nt_tr(caption)); b.setCheckable(True); b.setAutoDefault(False); b.setChecked(idx==0); b.setFont(host.theme.native_font(QtGui,ui_family,12,False)); b.setMinimumWidth(104); b.setSizePolicy(QtGui.QSizePolicy.Minimum,QtGui.QSizePolicy.Expanding)
            radius=_nt_color('border-top-left-radius:7px;border-bottom-left-radius:7px;border-right:1px solid #CFC3CD;') if idx==0 else 'border-top-right-radius:7px;border-bottom-right-radius:7px;'
            b.setStyleSheet(_nt_color('QPushButton {background:#FFFFFF;color:#514154;border:0;border-radius:0;')+radius+_nt_color('padding:0 8px;font-size:12px;font-weight:normal;} QPushButton:checked {background:#5A3364;color:#FFFFFF;} QPushButton:hover:!checked {background:#F5EBF2;}'))
            _nt_ui(b, 'setToolTip', _nt_tr('Exact glyph names, e.g. f i') if idx==0 else _nt_tr('Typed Unicode source text, e.g. fi'))
            mode_group.addButton(b,idx); mode_row.addWidget(b,1); mode_buttons.append(b); b.clicked.connect(lambda *args,i=idx:mode.setCurrentIndex(i))
        def sync_picker_mode(*args):
            idx=int(q(mode,'currentIndex',0)); mode_buttons[idx].setChecked(True)
        mode.currentIndexChanged.connect(sync_picker_mode); type_row.addWidget(mode_frame); outer.addWidget(toolbar)
        body=QtGui.QWidget(); body_row=QtGui.QHBoxLayout(body); body_row.setContentsMargins(0,0,0,0); body_row.setSpacing(0); outer.addWidget(body,1)
        left=QtGui.QFrame(); left.setObjectName('otPickerLeft'); left.setStyleSheet(_nt_color('QFrame#otPickerLeft {background:#FFFFFF;border:0;border-top:1px solid #CFC3CD;border-right:1px solid #CFC3CD;}')); ll=QtGui.QVBoxLayout(left); ll.setContentsMargins(14,12,14,12); ll.setSpacing(7); body_row.addWidget(left,5)
        picker_head=QtGui.QHBoxLayout(); picker_head.addWidget(heading(_nt_tr('Available glyphs'))); picker_head.addStretch(1); shown_count=label(''); picker_head.addWidget(shown_count); ll.addLayout(picker_head)
        search=QtGui.QLineEdit(); _nt_ui(search, 'setPlaceholderText', _nt_tr('Search glyph names...')); ll.addWidget(search)
        listing=QtGui.QTreeWidget(); listing.setColumnCount(3); listing.setHeaderHidden(True); listing.setRootIsDecorated(False); listing.setIndentation(0); listing.setUniformRowHeights(True); listing.setStyleSheet(_nt_color('QTreeWidget {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:6px;font-size:13px;} QTreeWidget::item {height:32px;border-bottom:1px solid #F0E5EC;} QTreeWidget::item:selected {background:#FBD7FF;color:#431E4C;}')); lh=listing.header(); lh.setStretchLastSection(False); lh.setSectionResizeMode(0,QtGui.QHeaderView.Stretch)
        for col in (1,2): lh.setSectionResizeMode(col,QtGui.QHeaderView.Fixed); listing.setColumnWidth(col,62)
        ll.addWidget(listing,1)
        right=QtGui.QFrame(); right.setObjectName('otPickerRight'); right.setStyleSheet(_nt_color('QFrame#otPickerRight {background:#FFF7FB;border:0;border-top:1px solid #CFC3CD;}')); rl=QtGui.QVBoxLayout(right); rl.setContentsMargins(14,12,14,12); rl.setSpacing(7); body_row.addWidget(right,7)
        fields={}; field_labels={}; field_boxes={}; active_field=['source']; chosen=[]
        # Keep the context in natural reading order. A field retains its active
        # state when the user moves focus into the glyph picker.
        context_head=QtGui.QWidget(); ch=QtGui.QHBoxLayout(context_head); ch.setContentsMargins(0,0,0,0); ch.setSpacing(6)
        ch.addWidget(label(_nt_tr('Context sequence'))); ch.addStretch(1)
        clear_context=button(_nt_tr('Clear'),lambda:clear_context_fields()); clear_context.setFixedHeight(28); ch.addWidget(clear_context); rl.addWidget(context_head)
        context_row=QtGui.QHBoxLayout(); context_row.setContentsMargins(0,0,0,0); context_row.setSpacing(8); rl.addLayout(context_row)
        class PickerField(QtGui.QLineEdit):
            def __init__(self,key):
                QtGui.QLineEdit.__init__(self); self.key=key
            def focusInEvent(self,event):
                QtGui.QLineEdit.focusInEvent(self,event)
                set_active(self.key)
            def mousePressEvent(self,event):
                QtGui.QLineEdit.mousePressEvent(self,event)
                set_active(self.key)
        for key,caption in (('before','Before'),('source','Source glyphs'),('after','After'),('target','Substitute glyphs')):
            box=QtGui.QWidget(); bl=QtGui.QVBoxLayout(box); bl.setContentsMargins(0,0,0,0); bl.setSpacing(5)
            h=QtGui.QHBoxLayout(); h.setContentsMargins(0,0,0,0); h.setSpacing(4)
            lbl=label(caption); h.addWidget(lbl); h.addStretch(1)
            w=PickerField(key); w.setMinimumWidth(0); _nt_ui(w, 'setPlaceholderText', _nt_tr('Optional') if key in ('before','after') else 'e.g. f i' if key=='source' else 'e.g. f_i'); fields[key]=w; field_labels[key]=lbl; field_boxes[key]=box
            if key=='target':
                suggest_button=button(_nt_tr('Suggest target'),lambda:suggest()); set_system_icon(suggest_button,'\uE794',_nt_color('#5A3364'),16); h.addWidget(suggest_button)
            bl.addLayout(h); bl.addWidget(w)
            if key=='target':rl.addWidget(box)
            else:context_row.addWidget(box,1)
        def clear_context_fields():
            for key in ('before','source','after'):fields[key].clear()
            fields['source'].setFocus(); set_active('source')
        def active_caption():return {'before':'Before','source':'Source','after':'After','target':'Substitute'}[active_field[0]]
        def set_active(key):
            if key not in fields:return
            if selected_kind()!='Contextual' and key in ('before','after'):return
            old=active_field[0]; active_field[0]=key
            contextual=selected_kind()=='Contextual'
            for k,w in fields.items():
                w.setStyleSheet('QLineEdit {border:1px solid '+(_nt_color('#5A3364') if contextual and k==key else _nt_color('#CFC3CD'))+';border-radius:8px;background:#FFFFFF;padding:5px 8px;}' if contextual else '')
            if old!=key and contextual:
                update_picker_actions()
        def update_picker_actions():
            contextual=selected_kind()=='Contextual'; listing.setColumnHidden(2,contextual)
            listing.setColumnWidth(1,100 if contextual else 62)
            for i in range(int(q(listing,'topLevelItemCount',0))):
                it=listing.topLevelItem(i); _nt_ui(it, 'setText', 1,'+ '+active_caption() if contextual else _nt_tr('+ Src')); _nt_ui(it, 'setToolTip', 1,'Add to '+active_caption().lower() if contextual else _nt_tr('Add to source'))
        def refill(*args):
            query=str(q(search,'text','')).strip().casefold(); matches=[n for n in names if query in n.casefold()]; listing.clear(); _nt_ui(shown_count, 'setText', _nt_tr('%d shown')%len(matches))
            contextual=selected_kind()=='Contextual'
            for n in matches:
                it=_nt_new(QtGui.QTreeWidgetItem, listing); _nt_ui(it, 'setText', 0,n); _nt_ui(it, 'setText', 1,'+ '+active_caption() if contextual else _nt_tr('+ Src')); _nt_ui(it, 'setText', 2,_nt_tr('+ Sub')); _nt_ui(it, 'setToolTip', 0,n); _nt_ui(it, 'setToolTip', 1,'Add to '+active_caption().lower() if contextual else _nt_tr('Add to source')); _nt_ui(it, 'setToolTip', 2,_nt_tr('Add to substitute'))
                for col in (1,2): it.setTextAlignment(col,QtCore.Qt.AlignCenter); it.setForeground(col,QtGui.QBrush(QtGui.QColor(_nt_color('#5A3364'))))
            listing.setColumnHidden(2,contextual); listing.setColumnWidth(1,100 if contextual else 62)
        def selected_kind():return str(q(kind,'currentText',''))
        def source_tokens():return engine.picker_tokens(str(q(fields['source'],'text','')),names,cmap,'text' if q(mode,'currentIndex',0)==1 else 'names')
        def make_line():
            k=selected_kind(); src=source_tokens(); target=engine.picker_tokens(str(q(fields['target'],'text','')),names,cmap); before=engine.picker_tokens(str(q(fields['before'],'text','')),names,cmap) if k=='Contextual' else (); after=engine.picker_tokens(str(q(fields['after'],'text','')),names,cmap) if k=='Contextual' else ()
            return engine.manual_line(k,src,target,before,after)
        def pick(it,col):
            if it is None or col not in (1,2):return
            key=active_field[0] if selected_kind()=='Contextual' else 'target' if col==2 else 'source'
            n=str(it.text(0)); w=fields[key]; text=str(q(w,'text','')).strip()
            if key=='source' and q(mode,'currentIndex',0)==1:
                try:text=' '.join(source_tokens()); mode.setCurrentIndex(0)
                except Exception:text=''; mode.setCurrentIndex(0)
            multi=key in ('before','after') or (key=='source' and selected_kind()=='Ligature') or (key=='target' and selected_kind() in ('Alternate','Multiple'))
            _nt_ui(w, 'setText', (text+' '+n).strip() if multi else n)
        def pick_double(it,col):
            if col==0 and it is not None:pick(it,1 if selected_kind()=='Contextual' or active_field[0]!='target' else 2)
        def suggest():
            try:
                opts=engine.picker_suggestions(source_tokens(),tag,names)
                if not opts:raise ValueError('No matching target name. Choose one from the glyph list.')
                if len(opts)==1:_nt_ui(fields['target'], 'setText', opts[0]);return
                val,ok=input_value('Suggested glyphs','Choose an existing target:',opts)
                if ok:_nt_ui(fields['target'], 'setText', val)
            except Exception as exc:_nt_ui(notice, 'setText', str(exc))
        preview_card=QtGui.QFrame(); preview_card.setObjectName('otPanel'); pv=QtGui.QVBoxLayout(preview_card); pv.setContentsMargins(10,10,10,10); pv.setSpacing(6); pv.addWidget(label(_nt_tr('RULE PREVIEW (FEA)')))
        sequence=QtGui.QWidget(); sequence.setStyleSheet('background:transparent;border:0;'); sequence_row=QtGui.QHBoxLayout(sequence); sequence_row.setContentsMargins(0,0,0,0); sequence_row.setSpacing(5); chips={}
        for key,bg,fg in (('before',_nt_color('#F5EBF2'),_nt_color('#514154')),('source',_nt_color('#FBD7FF'),_nt_color('#431E4C')),('after',_nt_color('#F5EBF2'),_nt_color('#514154')),('arrow','transparent',_nt_color('#514154')),('target',_nt_color('#5A3364'),'#FFFFFF')):
            chip=label(''); chip.setTextFormat(QtCore.Qt.PlainText); chip.setAlignment(QtCore.Qt.AlignCenter); chip.setMinimumWidth(0); chip.setWordWrap(True); chip.setSizePolicy(QtGui.QSizePolicy.Preferred,QtGui.QSizePolicy.Preferred)
            chip.setStyleSheet('QLabel {background:'+bg+';color:'+fg+';border:0;border-radius:9px;padding:4px 8px;font-size:13px;}'); sequence_row.addWidget(chip,0,QtCore.Qt.AlignVCenter); chips[key]=chip
        sequence_row.addStretch(1); pv.addWidget(sequence); preview=code_editor(QtGui.QPlainTextEdit()); preview.setReadOnly(True); preview.setFixedHeight(60); pv.addWidget(preview); notice=label(''); pv.addWidget(notice); rl.addWidget(preview_card); rl.addStretch(1)
        foot=QtGui.QFrame(); foot.setObjectName('otSectionHead'); footer=QtGui.QHBoxLayout(foot); footer.setContentsMargins(16,8,16,8); footer.addStretch(1); footer.addWidget(button(_nt_tr('Cancel'),dlg.reject)); accept=button(_nt_tr('Edit rule') if old_line or pending_line else _nt_tr('Add rule'),lambda:accept_rule(),True); footer.addWidget(accept); outer.addWidget(foot)
        def proposed(line):
            lines=list(state['manual'].get(tag,[])); changes=dict(state['changes'].get(tag,{}))
            if old_line:
                if line==old_line: changes.pop(old_line,None)
                else: changes[old_line]=line
            elif pending_line: lines[lines.index(pending_line)]=line
            else: lines.append(line)
            return lines,changes
        def validate(*args):
            k=selected_kind(); contextual=k=='Contextual'
            vals={key:str(q(w,'text','')).strip() for key,w in fields.items()}
            # Show resolved glyph names in Text mode when they are available.
            try: vals['source']=' '.join(source_tokens())
            except Exception: pass
            _nt_ui(chips['before'], 'setText', vals['before']); chips['before'].setVisible(bool(contextual and vals['before']))
            _nt_ui(chips['source'], 'setText', (vals['source'] or 'Source')+("'" if contextual else ''))
            _nt_ui(chips['after'], 'setText', vals['after']); chips['after'].setVisible(bool(contextual and vals['after']))
            _nt_ui(chips['arrow'], 'setText', '\u2192')
            target=vals['target'] or 'Substitute'
            if k=='Alternate' and vals['target']: target=' / '.join(vals['target'].split())
            _nt_ui(chips['target'], 'setText', target); _nt_ui(chips['target'], 'setToolTip', _nt_tr('Choose one alternate') if k=='Alternate' else _nt_tr('Output glyph sequence') if k=='Multiple' else _nt_tr('Substitute glyph'))
            try:
                line=make_line(); preview.setPlainText(line); lines,changes=proposed(line); manual_preview(current,tag,lines,changes); _nt_ui(notice, 'setText', _nt_tr('Ready to add')); accept.setEnabled(True); return line
            except Exception as exc:preview.setPlainText(''); _nt_ui(notice, 'setText', str(exc)); accept.setEnabled(False); return None
        def accept_rule():
            line=validate()
            if line:chosen.append(line); dlg.accept()
        def update_input_examples(*args):
            k=selected_kind(); text_mode=q(mode,'currentIndex',0)==1
            examples={
                'Single':('a','a.001'),
                'Ligature':('fi' if text_mode else 'f i','f_i'),
                'Multiple':('\u00c1' if text_mode else 'Aacute','A acutecomb'),
                'Alternate':('a','a.001 a.002'),
                'Contextual':('i','i.short'),
            }
            src,dst=examples.get(k,('a','a.001'))
            _nt_ui(fields['source'], 'setPlaceholderText', 'e.g. '+src)
            _nt_ui(fields['target'], 'setPlaceholderText', 'e.g. '+dst)
            _nt_ui(fields['before'], 'setPlaceholderText', _nt_tr('e.g. f (optional)'))
            _nt_ui(fields['after'], 'setPlaceholderText', _nt_tr('e.g. n (optional)'))
            _nt_ui(fields['source'], 'setToolTip', 'Type Unicode characters, e.g. '+src if text_mode else 'Enter exact glyph names, separated by spaces, e.g. '+src)
            _nt_ui(fields['target'], 'setToolTip', 'Enter existing glyph names, e.g. '+dst)
            _nt_ui(fields['before'], 'setToolTip', _nt_tr('Optional preceding glyph names, e.g. f'))
            _nt_ui(fields['after'], 'setToolTip', _nt_tr('Optional following glyph names, e.g. n'))
        def kind_changed(*args):
            contextual=selected_kind()=='Contextual'
            multiple=selected_kind()=='Multiple'
            update_input_examples()
            suggest_button.setEnabled(not multiple)
            _nt_ui(suggest_button, 'setToolTip', _nt_tr('Choose the output glyphs in order.') if multiple else _nt_tr('Suggest an existing target glyph.'))
            context_head.setVisible(contextual)
            for key in ('before','after'):field_boxes[key].setVisible(contextual)
            _nt_ui(field_labels['source'], 'setText', _nt_tr('Source') if contextual else _nt_tr('Source glyphs') if selected_kind()=='Ligature' else _nt_tr('Source glyph'))
            _nt_ui(field_labels['target'], 'setText', _nt_tr('Substitute glyphs') if selected_kind() in ('Multiple','Alternate') else _nt_tr('Substitute glyph'))
            for name,b in kind_buttons:
                b.setChecked(name==selected_kind())
                _nt_ui(b, 'setToolTip', '' if name in supported else _nt_tr('Multiple: supported for direct ccmp decomposition.') if name=='Multiple' else _nt_tr('Alternate: supported for direct alternate features with compatible rules.') if name=='Alternate' else _nt_tr('Not supported by this feature or its existing rule type.'))
            set_active('source'); update_picker_actions(); validate()
        for w in fields.values():w.textChanged.connect(validate)
        mode.currentIndexChanged.connect(update_input_examples); mode.currentIndexChanged.connect(validate); kind.currentIndexChanged.connect(kind_changed); search.textChanged.connect(refill); listing.itemClicked.connect(pick); listing.itemDoubleClicked.connect(pick_double); refill(); kind_changed()
        initial=state['changes'].get(tag,{}).get(old_line) or old_line or pending_line
        if initial:
            k,src,dst,before,after=engine.manual_rule_parts(initial); kind.setCurrentIndex(list(engine.manual_types(current,tag)).index(k)); _nt_ui(fields['source'], 'setText', ' '.join(src)); _nt_ui(fields['target'], 'setText', ' '.join(dst)); _nt_ui(fields['before'], 'setText', ' '.join(before)); _nt_ui(fields['after'], 'setText', ' '.join(after))
        def on_picker_focus(old,new):
            for key,w in fields.items():
                if new==w:
                    if active_field[0]!=key:set_active(key)
                    break
        app=q(QtGui.QApplication,'instance'); connected=False
        try:
            app.focusChanged.connect(on_picker_focus); connected=True
        except Exception:pass
        try:result=execute(dlg)
        finally:
            if connected:
                try:app.focusChanged.disconnect(on_picker_focus)
                except Exception:pass
        if result==QtGui.QDialog.Accepted and chosen:
            line=chosen[0]; lines,changes=proposed(line); state['manual'][tag]=lines; state['changes'][tag]=changes
            kind,src,dst,before,after=engine.manual_rule_parts(line)
            if kind in ('Single','Ligature'):state['choices'].setdefault(tag,set()).discard((' '.join(src),' '.join(dst)))
            filt.setCurrentIndex(0); glyph_filter.clear(); show_feature()
        dlg.deleteLater()
    def manual_preview(d,tag,lines=None,changes=None):
        lines=list(state['manual'].get(tag,[]) if lines is None else lines)
        changes=state['changes'].get(tag,{}) if changes is None else changes
        replacements=[v for v in changes.values() if v]
        explicit={manual_display(line)[:2] for line in lines+replacements}
        chosen=set(state['choices'].get(tag,set()))-explicit
        base=engine.feature_draft(d,tag,chosen) if chosen else d['features'].get(tag)
        if changes:
            # Remove original statements from the draft, never from the font.
            temp=dict(d,features=dict(d['features'],**{tag:base}))
            base=engine.manual_change_base(temp,tag,changes)
        if lines or replacements:
            validated=engine.manual_draft(d,tag,lines+replacements,old=base)
            if tag in state['draft_names']: validated=engine.with_stylistic_name(tag,validated,state['draft_names'][tag])
            # Keep non-ligature replacements in their original source positions.
            if changes and replacements and (tag=='ccmp' or all(engine.manual_rule_parts(v)[0]!='Ligature' for v in replacements)):
                base=engine.manual_change_base(temp,tag,changes,replace=True)
                return engine.manual_draft(d,tag,lines,old=base) if lines else base
            return validated
        return base
    def commit_manual(d,tag,expected):
        font=active_font(); current=dict(d,names=set(str(n) for n in font.keys()))
        if manual_preview(current,tag)!=expected:raise ValueError('Draft changed. Review again.')
        engine.write_feature(font,tag,d['features'].get(tag),expected)
    def commit_candidates(d,tag,selected_rules,link,expected):
        font=active_font()
        current=dict(d,names=set(str(n) for n in font.keys()))
        draft=engine.feature_draft(current,tag,selected_rules,link)
        if tag in state['draft_names']: draft=engine.with_stylistic_name(tag,draft,state['draft_names'][tag])
        if draft!=expected:raise ValueError('Draft changed. Review again.')
        engine.write_feature(font,tag,d['features'].get(tag),expected)
    def candidates():
        d=state['data']; tag=state['feature']
        if not d or not tag or tag not in state['feature_order']:return
        try:
            selected_rules=state['choices'].get(tag,set()); a,b=link_for(tag)
            link=(a,b) if not selected_rules and tag in state['draft_features'] and a and b and a!=b else None
            if not selected_rules and not link and not draft_count(tag) and tag in state['draft_features']:
                show_text('No inferred rules','Select Source / Substitute classes for a new direct substitution, or add glyphs with explicit feature suffixes. Complex features require authored FEA.'); return
            manual=bool(draft_count(tag))
            if manual:
                if link or add_rule_reason(): raise ValueError(add_rule_reason() or 'Clear the class link before adding rules.')
                live=active_font(); live_names=set(str(n) for n in live.keys())
                current=dict(d,names=live_names)
                new=manual_preview(current,tag)
            else:
                new=engine.feature_draft(d,tag,selected_rules,link)
                if tag in state['draft_names']: new=engine.with_stylistic_name(tag,new,state['draft_names'][tag])
            confirm_text('Review '+tag,new,lambda:commit_manual(d,tag,new) if manual else commit_candidates(d,tag,selected_rules,link,new))
        except Exception as exc:show_text('Review '+tag,str(exc))
    def auto_sort_rules():
        d=state['data']; tag=state['feature']
        if not d or tag not in d['features']:return
        old=d['features'][tag]
        try:
            new=engine.sort_ligature_rules(tag,old)
            if new==old:
                show_text('Auto Sort / '+tag,'Already sorted: longer source sequences first. No changes needed.'); return
            confirm_text('Auto Sort / '+tag,new,lambda:engine.write_feature(active_font(),tag,old,new))
        except Exception as exc:show_text('Auto Sort / '+tag,str(exc))
    def show_order():
        d=state['data']
        if not d:return
        blocks=[d['prefix']] if d['prefix'] else []
        for tag in state['feature_order']:
            code=d['features'].get(tag,'')
            if code:blocks.append(code if code.lstrip().startswith('feature '+tag) else 'feature '+tag+' {\n'+code+'\n} '+tag+';')
        show_text('FEA source order draft','\n\n'.join(blocks))
    def update_order_buttons():
        d=state['data']; visible=bool(d and state['editing_features'])
        feature_buttons['order_row'].setVisible(visible)
        ready=bool(d and not state['draft_features'] and not any('prefix unavailable' in w.lower() or w.startswith('Feature ') for w in d['warnings']))
        feature_buttons['auto'].setEnabled(ready)
        original=[t for t in d['features'] if t!='kern'] if d else []
        feature_buttons['apply_order'].setEnabled(ready and state['feature_order']!=original)
    def auto_feature_order():
        d=state['data']
        if not d or state['draft_features']:return
        if state['feature_order_pending']:flush_feature_order()
        try:
            new,notes=engine.suggest_feature_order(d['features'],state['feature_order'],d['prefix'])
            old=state['feature_order'][:]
            if new!=old:
                state['feature_order']=new; refresh_features()
                _nt_ui(status, 'setText', _nt_tr('Auto Order draft. Review and Apply order.')); status.show()
            show_text('Auto Order \u2014 source order',('Before: '+ ' -> '.join(old)+'\nAfter:  '+' -> '.join(new)+'\n\n' if old!=new else 'No recommended changes.\n\n')+'\n'.join(notes)+'\n\nReference order is an editorial convention, not a shaping guarantee. Complex blocks may move with their code intact; their dependencies are not verified. kern and unrecognized tags retain their slots. Review and compile after Apply order.')
        except Exception as exc:show_text('Auto Order',str(exc))
    def apply_feature_order():
        d=state['data']
        if not d or state['draft_features']:return
        if state['feature_order_pending']:flush_feature_order()
        try:
            before=dict(d['features']); order=list(state['feature_order']); target=engine.full_feature_order(before,order); old=tuple(before)
            if target==old:return
            first=next(i for i,(a,b) in enumerate(zip(old,target)) if a!=b)
            note='Before: '+ ' -> '.join(old)+'\nAfter:  '+' -> '.join(target)+'\n\nReplay suffix: '+', '.join(target[first:])+'\nAll FEA blocks and the full prefix will be verified. kern retains its source slot.'
            if 'kern' in target[first:]:note+='\nThe replay includes kern; its text is preserved, but native metadata and auto-generation state are not verified.'
            note+='\nSource order can affect lookup compilation. Test on a copy and compile manually; no auto-save. Host metadata beyond FEA is not verified.'
            confirm_text('Review feature order',note,lambda:engine.write_feature_order(active_font(),before,d['prefix'],order,refresh=fontlab.Update))
        except Exception as exc:show_text('Feature order',str(exc))
    def toggle_feature_edit():
        if not state['data']: return
        enabled=not state['editing_features']
        if not enabled and state['feature_order_pending']: track_feature_order()
        state['editing_features']=enabled
        remove_action.setVisible(enabled)
        b=feature_buttons['edit']; b.setChecked(enabled)
        _nt_ui(b, 'setText', _nt_tr('Done') if enabled else _nt_tr('Edit'))
        _nt_ui(b, 'setToolTip', _nt_tr('Done editing features') if enabled else _nt_tr('Edit features')); b.setAccessibleName(_nt_tr('Done editing features') if enabled else _nt_tr('Edit features'))
        set_system_icon(b,'\uE8FB' if enabled else '\uE70F',_nt_color('#5A3364'),16)
        fl.setDragDropMode(QtGui.QAbstractItemView.InternalMove if enabled else QtGui.QAbstractItemView.NoDragDrop)
        fl.setDragEnabled(enabled); fl.setAcceptDrops(enabled); fl.setDropIndicatorShown(enabled)
        refresh_features()
    def track_feature_order(*args):
        if state['rebuilding'] or not state['data'] or not state['editing_features']:return
        order=[str(fl.item(i).data(QtCore.Qt.UserRole) or '') for i in range(q(fl,'count',0))]
        order=[k for k in order if k in state['feature_order']]
        if len(order)==len(state['feature_order']) and set(order)==set(state['feature_order']):
            if order!=state['feature_order']:
                state['feature_order']=order; _nt_ui(status, 'setText', _nt_tr('Feature order draft. Apply order to write to FontLab.')); status.show()
        refresh_features()
    def pair_for(key):
        d=state['data'] or {}; visible=engine.visible_classes(d) if d else {}
        if key in state['pairs']:
            other=state['pairs'][key]; return (state['write_to'].get(key,''),other,key) if other in visible and other!=key else None
        return next((p for p in d.get('pairs',[]) if key in p[1:] and p[1] in visible and p[2] in visible),None)
    def setup_class_links(key):
        d=state['data']; p=pair_for(key); other=(p[2] if key==p[1] else p[1]) if p else ''
        used=[t for t in d['classes'][key]['used'] if t!='kern' and t in state['feature_order']]
        default_feature=p[0] if p and p[0] else (used[0] if len(used)==1 else '')
        state['building_links']=True
        try:
            combo_fill(pair_select,[(k,'@'+c['name']) for k,c in sorted(engine.visible_classes(d).items()) if k!=key],other)
            combo_fill(write_select,[(k,k) for k in state['feature_order'] if k!='kern'],state['write_to'].get(key,default_feature))
        finally:
            state['building_links']=False
        # Use the actual populated dropdown values, not a previous class's draft.
        sync_class_link(key, reset_view=True)
    def update_pair_note():
        d=state['data']; key=state['class']; other=combo_key(pair_select); tag=combo_key(write_select)
        link=resolve_class_link(d or {},key,other,tag)
        if link:
            a,b,existing=link
            rule='sub @%s by @%s;'%(d['classes'][a]['name'],d['classes'][b]['name'])
            _nt_ui(pair_code, 'setText', rule if existing else 'Draft \u00b7 '+rule)
            _nt_ui(pair_code, 'setToolTip', rule+'\n'+('Existing rule in ' if existing else 'Proposed rule for ')+tag+'. Class Apply does not modify feature code.')
        else:
            note='Choose a reference class to compare.' if not other else ('Select a feature.' if not tag else 'Multiple directions \u2014 inspect FEA.')
            _nt_ui(pair_code, 'setText', note); _nt_ui(pair_code, 'setToolTip', note)
    def sync_class_link(key, reset_view=False):
        other=combo_key(pair_select); tag=combo_key(write_select)
        previous=state['pairs'].get(key)
        state['pairs'][key]=other; state['write_to'][key]=tag
        update_pair_note(); update_compare(); update_sync_button()
    def pair_changed(*args):
        key=state['class']; d=state['data']
        if state['building_links'] or not d or key not in engine.visible_classes(d):return
        sync_class_link(key)

    def grip_icon(color=None):
        color = color or _nt_color('#5A3364')
        if icon_family: return system_icon('\uE76F',color,16)
        pix=QtGui.QPixmap(18,18); pix.fill(QtCore.Qt.transparent); painter=QtGui.QPainter(pix)
        try:
            painter.setRenderHint(QtGui.QPainter.Antialiasing,True)
            painter.setPen(QtGui.QPen(QtGui.QColor(color),1))
            for y in (7,11): painter.drawLine(4,y,14,y)
        finally: painter.end()
        return QtGui.QIcon(pix)
    editor.setIconSize(QtCore.QSize(16,16))
    def editor_members(): return [str(editor.item(i).data(QtCore.Qt.UserRole)) for i in range(q(editor,'count',0))]
    def members_for(key):
        return editor_members() if edit['key']==key else state['data']['classes'][key]['members']
    def expected_for(ref,target,tag,ref_key,target_key):
        d=state['data']; link=resolve_class_link(d,ref_key,target_key,tag)
        if not link: return [None]*len(ref)
        a,b,_=link
        return engine.mapping_expectations(d,tag,a,b,ref_key,ref,target,allow_aalt_naming=True)
    def compare_rows(a,b,expected,expected_on_right=False):
        result=[]
        for i in range(max(len(a),len(b))):
            x=a[i] if i<len(a) else ''; y=b[i] if i<len(b) else ''; e=expected[i] if i<len(expected) else None
            result.append((i+1,x,y,'Missing' if not x else 'Extra' if not y else 'Manual review' if not e else 'Matching' if (y if expected_on_right else x)==e else 'Review'))
        return result
    def update_compare():
        key=state['class']; p=pair_for(key); d=state['data']
        if not d or key not in d['classes']: return
        a=members_for(key); other=(p[2] if key==p[1] else p[1]) if p else None; b=d['classes'][other]['members'] if other else []
        link=resolve_class_link(d,key,other,p[0]) if p else None
        if link and key==link[0]: rows=compare_rows(a,b,expected_for(a,b,p[0],key,other),True)
        elif p: rows=compare_rows(a,b,expected_for(b,a,p[0],other,key))
        else: rows=[(i+1,g,'','') for i,g in enumerate(a)]
        name='@'+d['classes'][key]['name']; ref='@'+d['classes'][other]['name'] if other else ''
        _nt_ui(compare, 'setHorizontalHeaderLabels', ['#',name,ref,_nt_tr('Status')]); compare.horizontalHeaderItem(0).setTextAlignment(QtCore.Qt.AlignCenter); compare.setColumnHidden(2,not bool(p)); compare.setColumnHidden(3,not bool(p)); fill(compare,rows)
        for i in range(len(rows)): compare.item(i,0).setTextAlignment(QtCore.Qt.AlignCenter)
        if edit['key']!=key:return
        _nt_ui(edit_headers[1], 'setText', name); _nt_ui(edit_headers[2], 'setText', ref+'  \u00b7  Reference'); edit_headers[2].setStyleSheet(_nt_color('background:transparent;border:0;color:#988E97;font-size:11px;font-weight:600;padding-left:6px;'))
        for col in (2,3): edit_headers[col].setVisible(bool(p)); edit_cols[col].setVisible(bool(p))
        for col in (0,2,3):
            w=edit_cols[col]; w.clear()
            for row in rows:
                text=str(row[col]) or '\u2014'; it=_nt_new(QtGui.QListWidgetItem, text); it.setFlags(QtCore.Qt.ItemIsEnabled); it.setSizeHint(QtCore.QSize(1,host.components.ROW)); _nt_ui(w, 'addItem', it); it.setForeground(QtGui.QBrush(QtGui.QColor(_nt_color('#988E97') if col==2 else _nt_color('#514154'))))
                it.setFont(host.theme.native_font(QtGui,ui_family,13))
                if col==0: it.setTextAlignment(QtCore.Qt.AlignCenter); it.setSizeHint(QtCore.QSize(36,host.components.ROW))
                if col==3:
                    render_rule_status(it,text) if row[col] else _nt_ui(it, 'setText', '')
        height=max(host.components.ROW,len(rows)*host.components.ROW)+2
        for w in edit_cols: w.setFixedHeight(height)
        _nt_ui(edit_note, 'setToolTip', ''); _nt_ui(edit_note, 'setText', 'Drag to reorder; right-click to add or remove glyphs in '+name+'.'+(('  '+ref+' stays unchanged.') if p else '')+'  Changes pending Apply.')
    def set_draft(v):
        edit['busy']=True; editor.clear()
        for g in v:
            it=_nt_new(QtGui.QListWidgetItem, g); it.setFont(host.theme.native_font(QtGui,ui_family,13)); it.setIcon(grip_icon()); _nt_ui(it, 'setToolTip', 'Drag to reorder '+g); it.setData(QtCore.Qt.UserRole,g); it.setSizeHint(QtCore.QSize(1,host.components.ROW)); _nt_ui(editor, 'addItem', it)
        edit['busy']=False; edit['last']=list(v); update_compare()
    def track_draft(*args):
        if not edit['key'] or edit['busy']: return
        v=editor_members()
        if v!=edit['last']: edit['history'].append(edit['last']); edit['future'].clear(); edit['last']=v; update_compare()
    def start_edit():
        key=state['class']
        if not key or key not in engine.visible_classes(state['data'] or {}):return
        edit.update(key=key,history=[],future=[],last=[],busy=False); set_draft(state['data']['classes'][key]['members']); stack.hide(); edit_panel.show(); pair_select.setEnabled(False); write_select.setEnabled(False); cl.setEnabled(False); cs.setEnabled(False); edit_note.show(); update_edit_buttons()
    def cancel_edit():
        edit['key']=None; edit['busy']=True; editor.clear(); edit['busy']=False; edit_panel.hide(); stack.show(); pair_select.setEnabled(True); write_select.setEnabled(True); cl.setEnabled(True); cs.setEnabled(True); edit_note.hide(); update_edit_buttons()
        if state['data'] and state['class'] in state['data']['classes']: update_compare()
    def copy_members():
        if state['data'] and state['class'] in state['data']['classes']:
            _nt_ui(q(QtGui.QApplication,'clipboard'), 'setText', ' '.join(members_for(state['class'])))
    def draft_change(v):
        track_draft(); old=editor_members()
        if v!=old: edit['history'].append(old); edit['future'].clear(); set_draft(v)
    def align_inline():
        key=edit['key']; p=pair_for(key)
        if not p:
            _nt_ui(edit_note, 'setText', _nt_tr('Auto Align: choose a reference class first.')); return
        other=p[2] if key==p[1] else p[1]; d=state['data']; ref=d['classes'][other]['members']; old=editor_members()
        aligned,message=plan_class_alignment(engine,d,p[0],key,other,old,ref)
        if aligned!=old: draft_change(aligned)
        _nt_ui(edit_note, 'setText', message)
        _nt_ui(edit_note, 'setToolTip', message)
    def undo_inline():
        track_draft()
        if edit['history']: edit['future'].append(editor_members()); set_draft(edit['history'].pop())
    def redo_inline():
        if edit['future']: edit['history'].append(editor_members()); set_draft(edit['future'].pop())
    def remove_inline():
        i=q(editor,'currentRow',-1); v=editor_members()
        if 0<=i<len(v): draft_change(v[:i]+v[i+1:])
    def add_inline():
        g,ok=input_value('Add glyph','Existing glyph name:')
        if not ok:return
        g=str(g).strip()
        if g not in state['data']['names']: _nt_ui(edit_note, 'setText', 'Glyph not found in this font: '+g);return
        if g in editor_members(): _nt_ui(edit_note, 'setText', 'Glyph already in class: '+g);return
        draft_change(editor_members()+[g])
    def add_expected():
        key=edit['key']; pair=pair_for(key)
        if not pair:return
        d=state['data']; other=pair[2] if key==pair[1] else pair[1]; ref=d['classes'][other]['members']; old=editor_members(); exp=expected_for(ref,old,pair[0],other,key); missing=[g for g in exp if g and g not in old and g in d['names']]
        if not missing: _nt_ui(edit_note, 'setText', _nt_tr('No existing glyphs can be suggested for missing members.')); return
        chosen,ok=input_value('Add missing member','Existing glyph:',missing)
        if ok:
            g=str(chosen); idx=exp.index(g); new=list(old); new.insert(min(idx,len(new)),g); draft_change(new)
    def review_order():
        track_draft(); d=state['data']; key=edit['key']
        if not key:return
        c=d['classes'][key]; old=c['members']; new=editor_members()
        if not new:
            show_text('Empty class','Keep at least one glyph in the class.');return
        from collections import Counter
        added=list((Counter(new)-Counter(old)).elements()); removed=list((Counter(old)-Counter(new)).elements())
        text='@'+c['name']+'\nBefore (%d): '%len(old)+' '.join(old)+'\nAfter (%d):  '%len(new)+' '.join(new)+'\n\nAdded: '+(' '.join(added) or '\u2014')+'\nRemoved: '+(' '.join(removed) or '\u2014')+'\n\nUsed in: '+', '.join(c['used'])+'\nOnly this class and its existing Prefix declarations (if present) will be updated. Existing feature code stays unchanged.'
        if added or removed:
            text+='\n\nNghiaType opens Classes and selects the target automatically. Clear native filters if the target is hidden. Check linked mappings before compiling: membership changes can change substitution or class lengths. Reference classes are not changed.'
        confirm_text('Review class members',text,lambda:engine.write_native_order(active_font(),c['name'],old,new,fontlab))
    def update_sync_button():
        d=state['data']; link=resolve_class_link(d or {},state['class'],combo_key(pair_select),combo_key(write_select))
        sync_button.setEnabled(bool(link and link[2] and not edit['key']))
    def sync_class_members():
        key=state['class']; other=combo_key(pair_select); tag=combo_key(write_select)
        try:
            # Glyphs may have been created since the last Feature Desk scan.
            d=engine.snapshot(active_font(),fontlab)
            link=resolve_class_link(d,key,other,tag)
            if not link or not link[2]:
                show_text(_nt_tr('Class Sync'),_nt_tr('Choose an existing linked class pair.')); return
            a,b,_=link
            plan=engine.class_sync_plan(d,tag,a,b)
        except Exception as exc: show_text(_nt_tr('Class Sync'),str(exc)); return
        na,nb=d['classes'][a]['name'],d['classes'][b]['name']
        text='@'+na+'  →  @'+nb+'  ·  '+tag+'\n\n'+_nt_tr('%d new pairs')%len(plan['added'])+'\n'
        text+='\n'.join('%s  →  %s'%p for p in plan['added'])
        text+='\n\n'+_nt_tr('Glyph inventory: %d · Matched families: %d · Already in both classes: %d')%(len(d['names']),len(plan['families']),len(plan['existing']))
        if plan['families']:
            text+='\n'+'\n'.join('%s  →  %s'%p for p in plan['families'])
        else:
            text+='\n'+_nt_tr('No matching Vietnamese vowel or ligature base pairs in these classes.')
        if plan['missing']:
            text+='\n\n'+_nt_tr('Incomplete pairs: %d (glyphs not found in the font)')%len(plan['missing'])
            if not plan['added']:
                for p,q,has_p,has_q in plan['missing']:
                    text+='\n%s%s  →  %s%s'%(p,'' if has_p else ' ['+_nt_tr('Missing')+']',q,'' if has_q else ' ['+_nt_tr('Missing')+']')
        if plan['skipped']:
            text+='\n\n'+_nt_tr('Existing or conflicting pairs — skipped:')+'\n'+'\n'.join('%s  →  %s'%p for p in plan['skipped'])
        if not plan['added']:
            show_text(_nt_tr('Class Sync'),text); return
        text+='\n\n'+_nt_tr('Both classes will be extended in the same order. Existing members and feature code stay unchanged.')
        counts=engine.class_prefix_counts(d['prefix'],(na,nb))
        for name in (na,nb):
            text+='\n@'+name+': '+(_nt_tr('Native + Prefix') if counts[name] else _nt_tr('Native only'))
        text+='\n'+_nt_tr('Classes opens automatically. Clear native filters if the target is hidden.')
        confirm_text(_nt_tr('Class Sync'),text,lambda:engine.write_class_sync(active_font(),d,tag,a,b,plan,fontlab,QtGui))
    sync_button=button(_nt_tr('Class Sync'),sync_class_members); set_system_icon(sync_button,'\uE895',_nt_color('#5A3364'),16); _nt_ui(sync_button,'setToolTip',_nt_tr('Add existing Vietnamese accented pairs to both linked classes.')); inline_tools.addWidget(sync_button)
    copy_button=button(_nt_tr('Copy members'),copy_members); set_system_icon(copy_button,'\uE8C8',_nt_color('#5A3364'),16); inline_tools.addWidget(copy_button)
    edit_button=button(_nt_tr('Edit order'),start_edit,True); set_system_icon(edit_button,'\uE70F','#FFFFFF',16); inline_tools.addWidget(edit_button); edit_buttons=[]
    for name,fn in [('Auto Align',align_inline),('Cancel',cancel_edit),('Review order',review_order)]:
        w=button(name,fn,name=='Review order');
        if name=='Review order': set_system_icon(w,'\uE8FB','#FFFFFF',16)
        inline_tools.addWidget(w); edit_buttons.append(w)
    for w in [sync_button,copy_button,edit_button]+edit_buttons:
        # Override the host's vertical QSS padding, which can make buttons
        # taller than a neighbouring fixed-height frame after style polish.
        action_control(w,w is edit_button or w is edit_buttons[-1])
    inline_tools.insertStretch(0,1)
    # Secondary editing operations live in the editor's own context menu.
    # Manual order is exclusively drag and drop, never Up/Down buttons.
    editor.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu)
    editor_actions=[]
    for name,fn in [('Undo',undo_inline),('Redo',redo_inline),('Add glyph\u2026',add_inline),('Add missing\u2026',add_expected),('Remove selected',remove_inline),('Copy members',copy_members)]:
        act=QtGui.QAction(name,editor); act.triggered.connect(lambda checked=False, callback=fn:callback()); editor.addAction(act); editor_actions.append(act)
    def update_edit_buttons():
        active=bool(edit['key']); edit_button.setVisible(not active); copy_button.setVisible(not active); sync_button.setVisible(not active); update_sync_button()
        for w in edit_buttons: w.setVisible(active)
        edit_buttons[0].setVisible(active and bool(pair_for(edit['key'])))
    update_edit_buttons()
    def schedule_track(*args):
        if edit['key'] and not edit['busy']: QtCore.QTimer.singleShot(0,track_draft)
    model=q(editor,'model')
    for signal_name in ('rowsMoved','rowsInserted','rowsRemoved'):
        try: getattr(model,signal_name).connect(schedule_track)
        except Exception: pass
    def open_inline_from_feature():
        d=state['data'] or {}; a,b=link_for(state['feature'])
        if not a or not b or a==b:return
        if edit['key']: cancel_edit()
        tabs.setCurrentIndex(1); cs.clear(); set_list_key(cl,b)
        state['pairs'][b]=a; state['write_to'][b]=state['feature']; setup_class_links(b); update_compare()
    feature_metric=QtGui.QFrame(); feature_metric.setObjectName('otFeatureMetric'); feature_metric_layout=QtGui.QHBoxLayout(feature_metric); feature_metric_caption=label(_nt_tr('Features')); feature_metric_layout.addWidget(feature_metric_caption); feature_metric_layout.addWidget(feature_buttons['count']); host.components.metric(feature_metric,feature_metric_layout,feature_metric_caption,feature_buttons['count'],host.theme,QtGui,ui_family); nav_right.addWidget(feature_metric)
    checks_metric=QtGui.QFrame(); checks_metric.setObjectName('otChecksMetric'); checks_layout=QtGui.QHBoxLayout(checks_metric); checks_caption=label(_nt_tr('Checks')); checks_value=label('\u2014'); checks_layout.addWidget(checks_caption); checks_layout.addWidget(checks_value); host.components.metric(checks_metric,checks_layout,checks_caption,checks_value,host.theme,QtGui,ui_family); nav_right.addWidget(checks_metric); nav_metrics['checks']=checks_metric; sync_tabs()
    learn_button=button(_nt_tr('OpenType Cookbook'),lambda:QtGui.QDesktopServices.openUrl(QtCore.QUrl('https://opentypecookbook.com/'))); set_system_icon(learn_button,'\uE82D',_nt_color('#5A3364'),16); _nt_ui(learn_button, 'setToolTip', _nt_tr('Learn OpenType feature syntax and concepts')); host.components.fit_button(learn_button,QtGui,host.theme,ui_family,padding=48); nav_right.addWidget(learn_button)
    scan_button=button(_nt_tr('Scan font'),scan,True); host._opentype_scan_button=scan_button; set_system_icon(scan_button,'\uE895','#FFFFFF',16); scan_button.setFixedHeight(host.components.ACTION); host.components.fit_button(scan_button,QtGui,host.theme,ui_family,padding=48); nav_right.addWidget(scan_button)
    footer=QtGui.QFrame(); footer.setObjectName('otFooter'); actions=QtGui.QHBoxLayout(footer); actions.setContentsMargins(14,9,14,9); actions.setSpacing(8)
    selection_note=label(_nt_tr('0 rules selected')); bulk_check=_nt_new(QtGui.QCheckBox, _nt_tr('Select all missing')); bulk_check.setObjectName('otSelectMissing'); _nt_ui(bulk_check, 'setToolTip', _nt_tr('Select or clear all missing rules in this feature, including filtered rows.')); bulk_check.setEnabled(False); bulk_check.hide(); bulk_check.clicked.connect(lambda *args:select_candidates(bool(q(bulk_check,'isChecked',False)))); actions.addWidget(bulk_check); actions.addWidget(selection_note); actions.addStretch(1); add_rule_button=button(_nt_tr('Add rule'),lambda:add_manual_rule()); set_system_icon(add_rule_button,'\uE710',_nt_color('#5A3364'),16); add_rule_button.setEnabled(False); actions.addWidget(add_rule_button); sort_button=button(_nt_tr('Auto Sort'),auto_sort_rules); icon_button(sort_button,'\uE8CB',_nt_color('#5A3364'),_nt_tr('Auto Sort')); _nt_ui(sort_button, 'setToolTip', _nt_tr('Sort literal ligature rules by source length, within a flat feature. Review before Apply.')); sort_button.hide(); actions.addWidget(sort_button); fea_button=button(_nt_tr('FEA Block'),feature_code); icon_button(fea_button,'\uE943',_nt_color('#5A3364'),_nt_tr('FEA Block')); actions.addWidget(fea_button); review_button=button(_nt_tr('Apply'),candidates,True); icon_button(review_button,'\uE8FB','#FFFFFF',_nt_tr('Apply')); review_button.setEnabled(False); actions.addWidget(review_button); map_button=action_control(button(_nt_tr('Sort in Classes'),open_inline_from_feature)); set_system_icon(map_button,'\uE72A',_nt_color('#5A3364'),16); _nt_ui(map_button, 'setToolTip', _nt_tr('Open linked classes to review or edit member order.')); map_button.setAccessibleName(_nt_tr('Sort in Classes')); map_button.setEnabled(False); feature_title_row.addWidget(map_button,0,QtCore.Qt.AlignVCenter); map_button.hide(); fr.addWidget(footer); map_frame.hide()
    # Keep copy available without a permanent icon column. This copies a simple
    # equivalent mapping, not the original contextual/class FEA source block.
    ft.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
    def rule_menu(pos):
        i=ft.rowAt(int(q(pos,'y',-1))); shown=state.get('shown_rules',[])
        if not 0<=i<len(shown):return
        tag=state['feature']; d=state['data']; row=shown[i]; a,b,k=row
        if k!='Pending removal': ft.selectRow(i)
        menu=QtGui.QMenu(ft)
        menu.setFont(host.theme.native_font(QtGui,ui_family,14)); menu.setMinimumWidth(250)
        # Keep the popup opaque in Qt5; avoid black transparent window corners.
        menu.setStyleSheet(_nt_color('QMenu {background:#FFFFFF;border:1px solid #CFC3CD;padding:5px;border-radius:6px;} QMenu::item {padding:0;border:0;min-height:42px;} QMenu::item:selected {background:#F5EBF2;} QMenu::separator {height:1px;background:#EAE0E7;margin:4px 6px;}'))
        callbacks=[]; menu_actions=[]
        def action(name,fn):
            ink='#BA1A1A' if name=='Remove rule' else _nt_color('#1F1A1F')
            code={'Edit rule':'\uE70F','Copy mapping as FEA':'\uE8C8','Remove rule':'\uE74D','Undo change':'\uE7A7','Manage in Classes':'\uE72A'}.get(name,'\uE72A')
            act=QtGui.QWidgetAction(menu); _nt_ui(act, 'setText', name)
            w=_nt_new(QtGui.QPushButton, _nt_tr(name)); w.setObjectName('otContextAction'); w.setFont(host.theme.native_font(QtGui,ui_family,14)); w.setMinimumWidth(238); w.setAutoDefault(False); w.setFlat(True)
            w.setStyleSheet('QPushButton#otContextAction {background:#FFFFFF;color:'+ink+_nt_color(';border:0;border-radius:5px;padding:0 12px;min-height:42px;max-height:42px;text-align:left;font-size:14px;font-weight:400;} QPushButton#otContextAction:hover,QPushButton#otContextAction:focus {background:#F5EBF2;}'))
            w.setFixedHeight(42); w.setSizePolicy(QtGui.QSizePolicy.Expanding,QtGui.QSizePolicy.Fixed)
            ico=system_icon(code,'#BA1A1A' if name=='Remove rule' else _nt_color('#5A3364'),18)
            if not q(ico,'isNull',True): w.setIcon(ico); w.setIconSize(QtCore.QSize(18,18))
            def choose(*args):
                if not callbacks: callbacks.append(fn)
                menu.close()
            w.clicked.connect(choose); act.triggered.connect(choose); act.setDefaultWidget(w); menu.addAction(act); menu_actions.append((act,fn)); return act
        def stage_remove(line):
            changes=dict(state['changes'].get(tag,{})); changes[line]=None
            try: manual_preview(d,tag,changes=changes)
            except Exception as exc: show_text('Remove rule',str(exc)); return
            state['changes'][tag]=changes; show_feature()
        def undo_change(line):
            changes=dict(state['changes'].get(tag,{})); changes.pop(line,None)
            try: manual_preview(d,tag,changes=changes)
            except Exception as exc: show_text('Undo change',str(exc)); return
            state['changes'][tag]=changes; show_feature()
        old_line=state.get('change_rows',{}).get(row)
        if old_line:
            if k=='Pending': action(_nt_tr('Edit rule'),lambda:add_manual_rule(old_line=old_line)); action(_nt_tr('Remove rule'),lambda:stage_remove(old_line))
            action(_nt_tr('Undo change'),lambda:undo_change(old_line))
        elif k=='Pending':
            line=next((v for v in state['manual'].get(tag,[]) if manual_display(v)==row),None)
            if line: action(_nt_tr('Edit rule'),lambda:add_manual_rule(pending_line=line)); action(_nt_tr('Remove rule'),lambda:remove_manual_rule(tag,a,b))
        else:
            line=engine.editable_rule_line(d,tag,a,b,k)
            if line and not add_rule_reason():
                action(_nt_tr('Edit rule'),lambda:add_manual_rule(old_line=line)); action(_nt_tr('Copy mapping as FEA'),lambda:_nt_ui(q(QtGui.QApplication,'clipboard'), 'setText', line)); menu.addSeparator(); action(_nt_tr('Remove rule'),lambda:stage_remove(line))
            elif engine.manual_reason(d,tag).startswith('Class-based'):
                def manage_classes():
                    if class_link_available(engine,d,tag,False): open_inline_from_feature()
                    else: tabs.setCurrentIndex(1)
                action(_nt_tr('Manage in Classes'),manage_classes)
                if k in ('Included','Candidate'): action(_nt_tr('Copy mapping as FEA'),lambda:copy_rule(i))
            elif k in ('Included','Candidate'): action(_nt_tr('Copy mapping as FEA'),lambda:copy_rule(i))
            else:return
        fn=getattr(menu,'exec_',None) or getattr(menu,'exec',None)
        if not menu_actions: menu.deleteLater(); return
        result=fn(q(ft,'viewport').mapToGlobal(pos)) if fn else None
        if not callbacks and result is not None:
            callbacks.extend(cb for act,cb in menu_actions if act==result)
        menu.deleteLater()
        if callbacks: callbacks[0]()
    ft.customContextMenuRequested.connect(rule_menu)
    fs.textChanged.connect(lambda *a: refresh_features()); cs.textChanged.connect(lambda *a: refresh_classes()); fl.currentItemChanged.connect(show_feature); cl.currentItemChanged.connect(show_class); filt.currentIndexChanged.connect(show_feature); glyph_filter.textChanged.connect(show_feature); link_source.currentIndexChanged.connect(link_changed); link_target.currentIndexChanged.connect(link_changed); pair_select.currentIndexChanged.connect(pair_changed); write_select.currentIndexChanged.connect(pair_changed)
    def candidate_toggled(item):
        if state['filling'] or not state['feature'] or q(item,'column',-1)!=0:return
        i=q(item,'row',-1)
        if i<0 or rule_status_text(ft.item(i,2))!='Missing':return
        d=state['data']; tag=state['feature']; pair=(str(q(item,'text','')),str(q(ft.item(i,1),'text',''))); choices=state['choices'].setdefault(tag,set())
        if q(item,'checkState')==QtCore.Qt.Checked: choices.add(pair)
        else: choices.discard(pair)
        _nt_ui(selection_note, 'setText', _nt_tr('%d rules selected')%(len(choices)+draft_count(tag))); update_review_label(_nt_tr('Apply')); review_button.setEnabled(bool(choices or draft_count(tag)) or bool(tag in state['draft_features'] and class_link_available(engine,d,tag,True) and all(link_for(tag)) and len(set(link_for(tag)))==2)); sync_bulk_check()
    ft.itemChanged.connect(candidate_toggled)
    def goto_issue(row,col):
        d=state['data']; records=state.get('visible_validation',[])
        if not d or not 0<=row<len(records): return
        level,scope,detail,cat,pair=records[row]
        if pair: jump_pair(*pair); return
        if scope in d['rules'] and scope in state['feature_order']: jump_feature(scope)
        elif scope in engine.visible_classes(d): tabs.setCurrentIndex(1); cs.clear(); set_list_key(cl,scope)
        elif scope=='FEA prefix' or scope.startswith('FEA prefix:'): jump_feature('__prefix__')
    def diagnostic_icon(level):
        if level=='Passed': return '\uE73E','\u2713'
        if level in ('Info','Suggestion'): return '\uE946','i'
        return '\uE7BA','!'
    def filter_validation(*args):
        d=state['data']
        if not d:return
        cat=q(val_categories,'currentRow',0)
        if 0<=cat<len(cat_buttons):
            cat_buttons[cat].setChecked(True)
            # Repaint the exclusive selection before the diagnostic rows are rebuilt.
            for b in cat_buttons: b.repaint()
        records=validation_records(d)
        # Severity is separate from feature-group color; informational rows are not findings.
        ranks={'Error':0,'Incomplete':1,'Review':2,'Suggestion':3,'Passed':4,'Info':5}
        rows=sorted((r for r in records if cat==0 or r[3]==cat),key=lambda r:ranks.get(r[0],6)); state['visible_validation']=rows
        counts=[sum(r[0] in ('Error','Review','Suggestion','Incomplete') and (i==0 or r[3]==i) for r in records) for i in range(4)]
        def category_severity(i):
            relevant=[r[0] for r in records if i==0 or r[3]==i]
            return next((level for level in ('Error','Incomplete','Review','Suggestion') if level in relevant),'Passed')
        def show_severity(widget,level,size):
            code,fallback=diagnostic_icon(level); fg=LEVELS[level][1]
            host.components.label_icon(widget,QtCore,QtGui,icon_family,code,fg,size,fallback)
            _nt_ui(widget, 'setToolTip', {'Suggestion':'Suggestion, not an error','Review':'Potential issue to review','Incomplete':'Incomplete check','Error':'Error','Passed':'No findings in supported checks'}[level])
        val_categories.blockSignals(True)
        try:
            for i,name in enumerate(('All checks','Native classes','Feature rules','Prefix & other rules')):
                item=val_categories.item(i); _nt_ui(item, 'setText', name+'  \u00b7  '+str(counts[i])); _nt_ui(cat_counts[i], 'setText', str(counts[i]))
                show_severity(cat_icons[i],category_severity(i),14)

        finally: val_categories.blockSignals(False)
        base=diagnostic_parser_issues(d); pair_issues=sum(r[0] in ('Review','Suggestion') and r[4] is not None for r in records)
        _nt_ui(checks_value, 'setText', str(len(records))); _nt_ui(checks_metric, 'setToolTip', _nt_tr('%d parser findings \u00b7 %d class pairs need review \u00b7 %d reader warnings')%(len(base),pair_issues,len(d['warnings']))); _nt_ui(banner_title, 'setText', _nt_tr('%d suggestions to review')%counts[0] if category_severity(0)=='Suggestion' else _nt_tr('%d items need review')%counts[0] if counts[0] else _nt_tr('No findings in supported checks')); _nt_ui(banner_meta, 'setText', _nt_tr('%d features \u00b7 %d native classes \u00b7 %d shared lookups')%(len(d['features']),len(engine.visible_classes(d)),len(shared_lookups(engine,d))))
        show_severity(banner_icon,category_severity(0),20)
        banner_icon.setStyleSheet('background:transparent;border:0;')
        clear_diagnostics(); state['visible_validation']=rows
        diagnostic_scroll.setVisible(bool(rows)); empty.setVisible(not rows)
        if not rows: _nt_ui(empty, 'setText', _nt_tr('No results for this category.'))
        for i,r in enumerate(rows):
            _,fg=LEVELS.get(r[0],('#FFFFFF',_nt_color('#514154'))); scope=r[1]; detail_text=r[2]
            # The visible heading describes the existing record; no new checks
            # or synthetic passing results are introduced.
            if detail_text.startswith('Feature source order: '):
                title_text='Feature source order'; detail_text=detail_text[len('Feature source order: '):]
            elif r[4]: title_text='Class pair alignment'
            elif scope=='FEA prefix' or scope.startswith('FEA prefix:'): title_text='Prefix & Language Systems'
            elif scope=='Reader': title_text='Reader warning'
            elif r[0]=='Info': title_text='Feature rule information'
            else: title_text='Class validation' if r[3]==1 else 'Feature validation' if r[3]==2 else 'Source validation'
            card=QtGui.QFrame(); card.setObjectName('otDiagnosticRow'); card.setStyleSheet(_nt_color('QFrame#otDiagnosticRow {background:#FFFFFF;border:1px solid #EAE0E7;border-radius:12px;}')); card.setSizePolicy(QtGui.QSizePolicy.Expanding,QtGui.QSizePolicy.Minimum)
            body_row=QtGui.QHBoxLayout(card); body_row.setContentsMargins(16,14,16,14); body_row.setSpacing(12)
            mark=label(''); mark.setFixedSize(22,22); mark.setAlignment(QtCore.Qt.AlignCenter); code,fallback=diagnostic_icon(r[0]); host.components.label_icon(mark,QtCore,QtGui,icon_family,code,fg,18,fallback); _nt_ui(mark, 'setToolTip', r[0]); body_row.addWidget(mark,0,QtCore.Qt.AlignTop)
            content=QtGui.QVBoxLayout(); content.setContentsMargins(0,0,0,0); content.setSpacing(6); body_row.addLayout(content,1)
            title_line=QtGui.QHBoxLayout(); title_line.setContentsMargins(0,0,0,0); title_line.setSpacing(8)
            diagnostic_title=label(title_text); diagnostic_title.setStyleSheet(_nt_color('background:transparent;border:0;color:#1F1A1F;font-size:14px;font-weight:600;')); diagnostic_title.setFont(host.theme.native_font(QtGui,ui_family,14,True)); title_line.addWidget(diagnostic_title)
            tag=label(scope or 'OpenType'); tag.setWordWrap(False); tag.setFixedHeight(22); tag.setStyleSheet(_nt_color('background:#F5EBF2;color:#514154;border:0;border-radius:7px;padding:0 8px;font-size:12px;')); title_line.addWidget(tag,0,QtCore.Qt.AlignVCenter); title_line.addStretch(1); content.addLayout(title_line)
            desc=label(detail_text); desc.setMinimumWidth(0); desc.setWordWrap(True); desc.setFont(host.theme.native_font(QtGui,ui_family,13)); desc.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:13px;')); desc.setTextFormat(QtCore.Qt.PlainText); desc.setAlignment(QtCore.Qt.AlignLeft|QtCore.Qt.AlignTop); desc.setSizePolicy(QtGui.QSizePolicy.Preferred,QtGui.QSizePolicy.Minimum); content.addWidget(desc)
            action='Open Classes' if r[4] or scope in engine.visible_classes(d) else 'Open Features' if scope in state['feature_order'] else 'Inspect Prefix' if scope=='FEA prefix' or scope.startswith('FEA prefix:') else ''
            actions=QtGui.QHBoxLayout(); actions.setContentsMargins(0,2,0,0); actions.setSpacing(10)
            severity=label(r[0]); severity.setWordWrap(False); severity.setStyleSheet('background:transparent;color:'+fg+';border:0;font-size:12px;font-weight:600;'); actions.addWidget(severity,0,QtCore.Qt.AlignVCenter)
            if action:
                b=button(action,lambda row=i:goto_issue(row,2)); set_system_icon(b,'\uE72A',_nt_color('#5A3364'),16); host.components.fit_button(b,QtGui,host.theme,ui_family,pixels=13,padding=48); actions.addWidget(b,0,QtCore.Qt.AlignVCenter)
            actions.addStretch(1); content.addLayout(actions)
            diagnostic_layout.addWidget(card)
        diagnostic_layout.addStretch(0)
    val_categories.currentRowChanged.connect(filter_validation)
    fl.setContextMenuPolicy(QtCore.Qt.ActionsContextMenu); order_action=QtGui.QAction(_nt_tr('Preview feature order (draft)'),fl); order_action.triggered.connect(lambda *args:show_order()); fl.addAction(order_action)
    remove_action=QtGui.QAction(_nt_tr('Remove selected feature'),fl); remove_action.triggered.connect(lambda *args:remove_feature() if state['editing_features'] else None); remove_action.setVisible(False); fl.addAction(remove_action)
    def flush_feature_order():
        state['feature_order_pending']=False
        track_feature_order()
    def schedule_feature_order(*args):
        if not state['rebuilding'] and state['data'] and state['editing_features'] and not state['feature_order_pending']:
            state['feature_order_pending']=True; QtCore.QTimer.singleShot(0,flush_feature_order)
    for signal_name in ('rowsMoved','rowsInserted','rowsRemoved'):
        try: getattr(q(fl,'model'),signal_name).connect(schedule_feature_order)
        except Exception: pass
    return page
