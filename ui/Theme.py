# -*- coding: utf-8 -*-
"""Shared visual tokens. No font I/O or FontLab operations."""
import json
import os
import re


THEMES = ('Tropical', 'Mint Teal', 'Olive Moss', 'Warm Amber', 'Cobalt Slate', 'Ocean Cyan')

def load_theme(root, name='Tropical'):
    if name not in THEMES: name = 'Tropical'
    with open(os.path.join(root, 'themes', 'Tropical.json'), encoding='utf-8') as stream:
        colors = json.load(stream)['light']
    if name != 'Tropical':
        with open(os.path.join(root, 'themes', name+'.json'), encoding='utf-8') as stream:
            candidate = json.load(stream)['schemes']['light']
        colors.update({k:v for k,v in candidate.items() if k in colors})
    if not all(isinstance(v, str) and re.fullmatch(r'#[0-9A-Fa-f]{6}', v) for v in colors.values()):
        raise ValueError('Invalid theme color')
    return colors

_LEGACY_TOKENS = {'#EAE0E7': 'surfaceContainerHighest', '#F0E5EC': 'surfaceContainerHigh', '#F5EBF2': 'surfaceContainer', '#FBF1F8': 'surfaceContainerLow', '#CFC3CD': 'outlineVariant', '#5E555D': 'outline', '#3B333B': 'onSurfaceVariant', '#ECDFE9': 'surfaceVariant', '#1F1A1F': 'onBackground', '#FFF7FB': 'background', '#4D2521': 'onTertiaryContainer', '#FFDAD6': 'tertiaryContainer', '#673B37': 'tertiary', '#3D2E40': 'onSecondaryContainer', '#F2DBF3': 'secondaryContainer', '#514154': 'secondary', '#431E4C': 'onPrimaryContainer', '#FBD7FF': 'primaryContainer', '#5A3364': 'primary', '#FCDFFF': 'primaryContainer', '#FDEAFD': 'surfaceContainerLow', '#CFB6D4': 'outlineVariant', '#6A596C': 'secondary', '#988E97': 'outline', '#5F3869': 'onPrimaryContainer', '#D6C0D6': 'outlineVariant'}

def colorizer(colors):
    if colors.get('primary') == '#5A3364':
        return lambda value: value
    rx = re.compile(r'#[0-9A-Fa-f]{6}(?![0-9A-Fa-f])')
    return lambda value: rx.sub(lambda m: colors.get(_LEGACY_TOKENS.get(m.group().upper()), m.group()), value)


def load_strings(root):
    with open(os.path.join(root, 'locales', 'en.json'), encoding='utf-8') as stream:
        return json.load(stream)


_indicator_cache = {}
_indicator_temp = None

def prepare_checkbox_icons(QtCore, QtGui, family, colors):
    """Generate local icon artwork from the installed Windows font, not a bundled font."""
    import tempfile
    global _indicator_temp
    if not family:
        return {}
    key = (family, colors['onPrimary'], colors['outline'])
    if key in _indicator_cache:
        return _indicator_cache[key]
    def read(obj, attr, default=None):
        v = getattr(obj, attr, default)
        return v() if callable(v) else v
    result = {}
    try:
        if _indicator_temp is None:
            _indicator_temp = tempfile.TemporaryDirectory(prefix='NghiaTypeIcons-')
        directory = tempfile.mkdtemp(dir=_indicator_temp.name)
        for name, code, color in (
            ('Check', '\uE73E', colors['onPrimary']),
            ('Partial', '\uE738', colors['onPrimary']),
            ('CheckDisabled', '\uE73E', colors['outline']),
            ('PartialDisabled', '\uE738', colors['outline'])):
            font = QtGui.QFont(family); font.setPixelSize(512)
            try:
                if not QtGui.QFontMetrics(font).inFont(code): continue
            except Exception:
                pass
            path = QtGui.QPainterPath(); path.addText(0., 0., font, code)
            b = read(path, 'boundingRect')
            w,h,x,y = (float(read(b,k,0)) for k in ('width','height','x','y'))
            if w <= 0 or h <= 0: continue
            scale = 10.5/max(w,h)
            tx = QtGui.QTransform(); tx.translate(7-(x+w/2)*scale,7-(y+h/2)*scale); tx.scale(scale,scale)
            shape = tx.map(path)
            svg_path = os.path.join(directory, name+'.svg')
            try:
                # Flatten at font scale before mapping, retaining smooth edges at high DPI.
                polygons = path.toSubpathPolygons()
                commands = []
                for polygon in polygons:
                    pts = [(7+(float(read(pt,'x'))-x-w/2)*scale,
                            7+(float(read(pt,'y'))-y-h/2)*scale) for pt in polygon]
                    if pts:
                        commands.append('M '+' L '.join('%.5f %.5f'%p for p in pts)+' Z')
                if not commands: raise ValueError('No vector points')
                with open(svg_path,'w',encoding='ascii') as out:
                    out.write('<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 14 14"><path fill="%s" fill-rule="evenodd" d="%s"/></svg>' % (color,' '.join(commands)))
                if not read(QtGui.QPixmap(svg_path),'isNull',True):
                    result[name]=svg_path; continue
            except Exception:
                pass
            # PythonQt installations without SVG/polygon support still render the native
            # font at 1x, 2x and 3x instead of scaling a single tiny bitmap.
            for factor in (1,2,3):
                pix = QtGui.QPixmap(14*factor,14*factor); pix.fill(QtCore.Qt.transparent)
                painter = QtGui.QPainter(pix)
                try:
                    painter.setRenderHint(QtGui.QPainter.Antialiasing,True)
                    painter.scale(factor,factor)
                    painter.fillPath(shape,QtGui.QBrush(QtGui.QColor(color)))
                finally: painter.end()
                target = os.path.join(directory,name+('' if factor==1 else '@%dx'%factor)+'.png')
                if pix.save(target,'PNG') and factor==1: result[name]=target
    except Exception as exc:
        print('NghiaType checkbox artwork fallback:',exc)
    _indicator_cache[key] = result
    return result


def checkbox_style(colors, icons=None):
    """Use consistent indicator artwork while retaining native Qt check states."""
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets').replace('\\', '/')
    selectors = ('QCheckBox::indicator', 'QTreeView::indicator',
                 'QListView::indicator', 'QTableView::indicator')
    def rule(state, declaration):
        return ', '.join(s + state for s in selectors) + ' {' + declaration + '}\n'
    def image(name):
        path = (icons or {}).get(name, base+'/'+name+'.png').replace('\\','/')
        return 'image:url("%s");' % path
    p = colors
    size = 'width:14px;height:14px;border-radius:3px;'
    off = 'background:%s;border:1px solid %s;image:none;' % (p['surfaceContainerLowest'], p['outline'])
    on = 'background:%s;border:1px solid %s;' % (p['primary'], p['primary'])
    disabled = 'background:%s;border:1px solid %s;' % (p['surfaceContainerHighest'], p['outlineVariant'])
    return (rule('', size + off) +
            rule(':unchecked', off) +
            rule(':unchecked:hover:!disabled', 'border-color:%s;' % p['primary']) +
            rule(':checked', on + image('Check')) +
            rule(':indeterminate', on + image('Partial')) +
            rule(':disabled:unchecked', disabled + 'image:none;') +
            rule(':disabled:checked', disabled + image('CheckDisabled')) +
            rule(':disabled:indeterminate', disabled + image('PartialDisabled')))


def shell_style(colors, ui_font, code_font, icons=None):
    palette = dict(colors, uiFont=ui_font, codeFont=code_font)
    return ui_typography(ui_font) + """

QDialog { background:%(background)s; color:%(onBackground)s;
    font-family:'%(uiFont)s'; font-size:12px; }
QLabel { color:%(onSurface)s; }
QLabel#shellCaption {font-size:11px;font-weight:normal;}
QLabel#shellBody {font-size:12px;font-weight:normal;}
QLabel#shellContextName {font-size:12px;font-weight:600;}
QLabel#shellNavTitle {font-size:13px;font-weight:normal;}
QLabel#shellNavBadge {font-size:11px;font-weight:600;}
QLabel#shellBrandTitle {font-size:18px;font-weight:bold;}
QTabWidget::pane { border:1px solid %(outlineVariant)s;
    border-radius:10px; background:%(surfaceContainerLowest)s; }
QFrame#kerningWorkflowBand {
    background:%(surfaceContainerLowest)s;
    border:0; border-bottom:1px solid %(outlineVariant)s; }
QFrame#kerningGuidanceBand {
    background:%(surfaceContainerLowest)s;
    border:1px solid %(outlineVariant)s; border-radius:9px; }
QPushButton#kerningGuidanceNext {
    background:%(primary)s; color:%(onPrimary)s;
    border-radius:8px; padding:7px 12px; }
QPushButton#kerningGuidanceOther {
    background:%(surfaceContainerLowest)s;
    color:%(primary)s; border:1px solid %(primary)s;
    border-radius:8px; padding:7px 12px; }
QPushButton#nativeReport {
    background:%(surfaceContainerLowest)s;
    color:%(primary)s;
    border:1px solid %(outlineVariant)s;
    border-radius:8px; padding:5px 10px;
    font-weight:normal; }
QPushButton#nativeReport:hover {
    background:%(surfaceContainerLow)s; }
QFrame#otAuditSummaryBand {
    background:%(surfaceContainerLowest)s;
    border:1px solid %(outlineVariant)s; border-radius:9px; }
QFrame#otAuditPanelHead, QFrame#otAuditInspectorHead {
    background:%(surfaceContainerLow)s;
    border:0; border-bottom:1px solid %(outlineVariant)s;
    border-top-left-radius:9px; border-top-right-radius:9px; }
QFrame#otAuditNotice {
    background:%(primaryContainer)s; border:0; border-radius:8px; }
QFrame#otAuditInspectorFooter {
    background:%(surfaceContainerLow)s; border:0;
    border-top:1px solid %(outlineVariant)s; }
QPushButton#otAuditSync { background:%(primary)s;
    color:%(onPrimary)s; border-radius:8px; padding:9px 13px; }
QPushButton#kerningStep {
    background:transparent; color:%(onSurfaceVariant)s;
    border:0; border-radius:7px; padding:5px 10px;
    min-width:0px; font-weight:normal; }
QPushButton#kerningStep:checked {
    background:%(primary)s; color:%(onPrimary)s; }
QPushButton#kerningStep:hover:!checked {
    background:%(primaryContainer)s;
    color:%(onPrimaryContainer)s; }
QTabBar::tab { background:%(surfaceContainer)s;
    color:%(onSurfaceVariant)s;
    border:0; border-radius:8px; margin-right:8px;
    padding:6px 12px; font-weight:bold; min-width:118px; }
QTabBar::tab:selected { background:%(primary)s;
    color:%(onPrimary)s; }
QTabBar::tab:hover:!selected { background:%(primaryContainer)s; }
QTreeWidget, QPlainTextEdit, QLineEdit {
    background:%(surfaceContainerLowest)s;
    color:%(onSurface)s;border:1px solid %(outlineVariant)s;
    border-radius:8px;
    selection-background-color:%(primaryContainer)s; }
QTreeWidget { outline:none;
    alternate-background-color:%(surfaceContainerLow)s; }
QTreeWidget::item { padding:4px 5px; }
QTreeWidget::item:selected {
    background:%(primaryContainer)s;
    color:%(onPrimaryContainer)s; }
QHeaderView::section { background:%(surfaceContainerHigh)s;
    color:%(onSurfaceVariant)s;
    border:0;border-bottom:1px solid %(outlineVariant)s;
    padding:5px 6px;font-weight:bold; }
QHeaderView::section:first { border-top-left-radius:9px; }
QHeaderView::section:last { border-top-right-radius:9px; }
QPlainTextEdit { padding:6px;
    font-family:"%(codeFont)s";font-size:12px; }
QLineEdit { padding:5px 9px; }
QPushButton { font-size:13px; border:0; border-radius:8px;
    background:%(secondaryContainer)s;
    color:%(onSecondaryContainer)s;
    padding:6px 12px; font-weight:normal; }
QPushButton:hover { background:%(primaryContainer)s;
    color:%(onPrimaryContainer)s; }
QPushButton#nativeScan { background:%(primary)s;
    color:%(onPrimary)s; font-size:13px; border-radius:8px; }
QPushButton#nativeScan:hover { background:%(onPrimaryContainer)s; }
QPushButton#glyphApply { background:%(primary)s;
    color:%(onPrimary)s; font-size:13px; border-radius:8px; }
QPushButton#glyphApply:hover:!disabled {
    background:%(onPrimaryContainer)s; color:%(onPrimary)s; }
QPushButton#glyphApply:disabled {
    background:%(surfaceContainerHighest)s; color:%(outline)s; }
QFrame#sideRail { background:%(surfaceContainerLow)s;
    border:0; border-right:1px solid %(outlineVariant)s; }
QFrame#sidebarBrand { background:%(surfaceContainerLowest)s;
    border:0; border-bottom:1px solid %(outlineVariant)s; }
QFrame#sidebarContext, QFrame#sidebarCompatibility {
    background:%(surfaceContainerLowest)s; border:0; border-radius:0;
    border-top:1px solid %(outlineVariant)s; }
QFrame#sidebarRuntime { background:%(surfaceContainerLowest)s;
    border:0; border-top:1px solid %(outlineVariant)s; }
QFrame#sidebarNav { background:transparent; border:0; }
QFrame#nativeTopBand {
    background:%(surfaceContainerLowest)s; border:0;
    border-bottom:1px solid %(outlineVariant)s; }
QFrame#footerBand {
    background:%(surfaceContainerLowest)s; border:0;
    border-top:1px solid %(outlineVariant)s; }
QFrame#nativeMetricBand {
    background:%(surfaceContainerLow)s; border:0;
    border-bottom:1px solid %(outlineVariant)s; }
QWidget#nativeWorkArea { background:%(background)s; }
QFrame#nativeClassHead, QFrame#nativeGlyphHead,
QFrame#nativePreviewHead, QFrame#nativeApplyHead {
    background:%(surfaceContainerLow)s; border:0;
    border-bottom:1px solid %(outlineVariant)s;
    border-top-left-radius:9px; border-top-right-radius:9px; }
QPushButton#sidebarToggle {background:%(surfaceContainerLowest)s;
    border:1px solid %(outlineVariant)s;border-radius:6px;padding:0;color:%(secondary)s;}
QPushButton#sidebarToggle:hover {background:%(surfaceContainer)s;}
QSplitter::handle {background:transparent;}
QSplitter::handle:hover {background:%(primaryContainer)s;}
QPushButton#sideNav { padding:0; border-radius:8px;
    color:%(onSurfaceVariant)s;
    border:1px solid transparent;
    background:transparent; font-weight:normal; }
QPushButton#sideNav:checked {
    background:%(primary)s;
    color:%(onPrimary)s;
    border:1px solid %(primary)s; }
QPushButton#sideNav:disabled {color:%(outline)s;background:transparent;border:0;}
QPushButton#sideNav:hover:!checked:!disabled {
    background:%(surfaceContainerHigh)s; }
QPushButton#refreshFontInfo { font-size:12px;font-weight:normal;background:%(surfaceContainerLowest)s;
    border:1px solid %(outlineVariant)s; border-radius:8px;
    color:%(onSurface)s; padding:7px 9px; }
QPushButton:disabled, QPushButton#nativeApply:disabled {
    background:%(surfaceContainerHighest)s;
    color:%(outline)s; }
""" % palette + master_components({
    'otHeader': ['nativeTopBand'],
    'otSegments': ['kerningWorkflowSegment'],
    'otSegment': ['kerningStep'],
    'otSectionHead': ['nativeClassHead','nativeGlyphHead','nativePreviewHead','nativeApplyHead','otAuditPanelHead','otAuditInspectorHead','otSyncSectionHead'],
    'otFooter': ['otAuditInspectorFooter','kerningNativeFooter'],
    'otPrimary': ['nativeScan','nativeApply','otAuditSync','kerningGuidanceNext'],
    'otSecondary': ['nativeReport','kerningGuidanceOther'],
    }) + checkbox_style(colors, icons)


def mini_style(colors, ui_font):
    return ui_typography(ui_font) + """
        QFrame#nghiatypeCompactBar {background:%(surfaceContainerLowest)s;border:1px solid %(outlineVariant)s;border-radius:10px;}
        QLabel {background:transparent;border:0;color:%(primary)s;}
        QPushButton {background:transparent;border:0;border-radius:5px;padding:0px;color:%(secondary)s;font-size:12px;font-weight:normal;}
        QPushButton:hover {background:%(surfaceContainer)s;}
        QPushButton:checked {background:%(primaryContainer)s;color:%(onPrimaryContainer)s;font-weight:normal;}
        QPushButton:disabled {color:%(outline)s;background:transparent;}
        QPushButton#miniScan {background:%(primary)s;color:%(onPrimary)s;font-size:12px;font-weight:normal;}
        QPushButton#miniScan:hover {background:%(onPrimaryContainer)s;}
        QPushButton#miniScan:disabled {background:%(surfaceContainerHighest)s;color:%(outline)s;}
        QPushButton#miniExpand, QPushButton#miniClose {background:%(surfaceContainerLow)s;border:1px solid %(outlineVariant)s;}
    """ % colors


# Visual master: copied verbatim from the accepted OpenType Studio UI.
MASTER_STYLE = """
QFrame#otPanel {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:9px;}
QLabel {background:transparent;border:0;}
QLineEdit,QComboBox {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:6px;padding:7px;}
QListWidget,QTableWidget {background:#FFFFFF;border:0;outline:0;selection-background-color:#FBD7FF;selection-color:#431E4C;alternate-background-color:#FBF1F8;}
QListWidget::item {padding:5px 8px;border-bottom:1px solid #F0E5EC;}
QListWidget::item:selected {background:#FBD7FF;color:#431E4C;}
QTableWidget::item {padding:5px;border-bottom:1px solid #F0E5EC;}
QHeaderView::section {background:#FBF1F8;color:#514154;border:0;border-bottom:1px solid #CFC3CD;padding:8px;text-align:left;}
QPushButton {background:#FFFFFF;color:#5A3364;border:1px solid #CFC3CD;border-radius:6px;padding:7px 12px;}
QPushButton:hover {background:#F2DBF3;}
QPushButton:disabled {color:#988E97;}
QPushButton#otPrimary {background:#5A3364;color:white;border:0;}
QPushButton#otPrimary:disabled {background:#EAE0E7;color:#988E97;}
QTabWidget::pane {border:0;}
QTabBar::tab {background:#F0E5EC;color:#514154;padding:6px 14px;margin-right:4px;border-radius:6px;}
QTabBar::tab:selected {background:#5A3364;color:white;}
    QWidget#otPage {background:#FFF7FB;}
    QFrame#otHeader {background:#FFFFFF;border:0;border-bottom:1px solid #CFC3CD;border-radius:0px;}
    QLabel#otHeaderTitle {font-size:22px;font-weight:bold;color:#5A3364;background:transparent;border:0;}
    QFrame#otSegments {background:#F5EBF2;border:1px solid #CFC3CD;border-radius:9px;}
    QFrame#otPanel, QFrame#otMetric {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:14px;}
    QLabel#otMetricLabel {font-size:11px;font-weight:bold;color:#6A596C;background:transparent;}
    QLabel#otMetricValue {font-size:22px;font-weight:bold;color:#1F1A1F;background:transparent;}
    QLabel#otCardTitle {font-size:16px;font-weight:bold;color:#5A3364;background:transparent;}
    QPushButton#otSecondary {background:#FFFFFF;color:#5A3364;border:1px solid #CFC3CD;border-radius:8px;font-weight:normal;padding:8px 11px;}
    QPushButton#otSecondary:hover:!disabled {background:#F5EBF2;}
    QPushButton#otSecondary:disabled {color:#988E97;}
    QPushButton#otPrimary {background:#5A3364;color:white;border:0;border-radius:8px;padding:9px 14px;font-weight:normal;}
    QPushButton#otPrimary:hover:!disabled {background:#5F3869;}
    QLineEdit {border-radius:10px;padding:7px 11px;}
    
    QPushButton {font-size:13px;font-weight:normal;padding:6px 12px;min-height:17px;}
    QPushButton#otSegment {background:transparent;color:#1F1A1F;border:0;border-radius:9px;padding:0px 12px;font-weight:normal;font-size:13px;text-align:center;}
    QPushButton#otSegment:checked {background:#5F3869;color:#FFFFFF;font-weight:normal;}
    QPushButton#otSegment:hover:!checked {background:#EAE0E7;}
    QFrame#otSectionHead {background:#FBF1F8;border:0;border-bottom:1px solid #CFC3CD;border-top-left-radius:13px;border-top-right-radius:13px;}
    QFrame#otFooter {background:#FBF1F8;border:0;border-top:1px solid #CFC3CD;border-bottom-left-radius:13px;border-bottom-right-radius:13px;}
    QFrame#otFeatureColumn {background:transparent;border:0;}
    QFrame#otLinkCard {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:14px;}
    QComboBox#otCombo {background:#FFFFFF;color:#5A3364;border:1px solid #CFC3CD;border-radius:8px;padding:0px 30px 0px 10px;font-size:13px;font-weight:normal;}
    QComboBox#otCombo:hover {border-color:#5A3364;}
    QComboBox#otCombo:disabled {color:#988E97;background:#FBF1F8;}
    QComboBox#otCombo::drop-down {subcontrol-origin:padding;subcontrol-position:top right;width:28px;border:0;background:transparent;}
    QComboBox#otCombo::down-arrow {image:none;width:0px;height:0px;}
    QComboBox#otCombo QAbstractItemView {background:#FFFFFF;color:#1F1A1F;selection-background-color:#FBD7FF;selection-color:#431E4C;border:1px solid #CFC3CD;}
    QPushButton#otFilter {background:#F5EBF2;color:#514154;border:0;border-radius:12px;padding:0px 10px;font-size:11px;font-weight:normal;}
    QPushButton#otFilter:checked {background:#5A3364;color:white;font-weight:normal;}
    QPushButton#otFilter:hover:!checked {background:#EAE0E7;}
    QCheckBox#otSelectMissing {background:transparent;color:#514154;font-size:11px;spacing:5px;}
    QLineEdit {font-size:13px;padding:7px 11px;min-height:18px;border-radius:10px;}
    QHeaderView::section {font-size:11px;font-weight:600;padding:6px;}
    QTableWidget {font-size:13px;border-radius:0px;}
    QTableWidget::item:hover {background:#FBF1F8;}
    QTableWidget::item:selected, QTableWidget::item:selected:active,
    QTableWidget::item:selected:!active {background:#FBD7FF;color:#431E4C;}
    QHeaderView {background:#FBF1F8;border:0;border-radius:0px;}
    QHeaderView::section, QHeaderView::section:first, QHeaderView::section:last,
    QHeaderView::section:only-one {border-radius:0px;border-top-left-radius:0px;border-top-right-radius:0px;}
    QPushButton#otViewSegment {background:transparent;color:#514154;border:0;border-radius:6px;
        padding:0 10px;font-size:11px;font-weight:normal;min-height:0px;}

    QPushButton#otViewSegment:checked {background:#FFFFFF;color:#5A3364;font-weight:normal;border:1px solid #EAE0E7;}
    QPushButton#otViewSegment:hover:!checked {background:#EAE0E7;}
    QPushButton#otViewSegment:disabled {color:#988E97;}
    QPushButton#otFeatureEdit, QPushButton#otFeatureAdd {font-size:12px;padding:3px 9px;min-height:0px;border-radius:7px;}
    QPushButton#otFeatureEdit {background:#FFFFFF;color:#5A3364;border:1px solid #CFC3CD;}
    QPushButton#otFeatureEdit:hover {background:#F5EBF2;}
    QPushButton#otFeatureEdit:checked {background:#F2DBF3;color:#431E4C;border:1px solid #5A3364;}
    QPushButton#otFeatureAdd {background:#5A3364;color:#FFFFFF;border:1px solid #5A3364;}
    QPushButton#otFeatureAdd:hover {background:#5F3869;}
    QPushButton#otFeatureEdit:disabled, QPushButton#otFeatureAdd:disabled {background:#EAE0E7;color:#988E97;border:1px solid #CFC3CD;}
    QPushButton#otFeatureEdit:pressed {background:#F2DBF3;color:#431E4C;}
    QPushButton#otFeatureAdd:pressed {background:#431E4C;color:#FFFFFF;}

    
    
"""


def native_fonts(QtGui, platform):
    """Resolve one native UI and fixed-width family for every Studio."""
    def read(obj, key, default=None):
        try:
            v = getattr(obj, key, default)
            return v() if callable(v) else v
        except Exception:
            return default
    def system(kind, fallback):
        try:
            db = QtGui.QFontDatabase
            return str(read(db.systemFont(getattr(db, kind)), 'family', '') or fallback)
        except Exception:
            return fallback
    if platform == 'darwin':
        return system('GeneralFont', 'Helvetica Neue'), system('FixedFont', 'Menlo')
    try:
        families = {str(n).casefold(): str(n) for n in read(QtGui.QFontDatabase(), 'families', [])}
    except Exception:
        families = {}
    def pick(choices, fallback):
        return next((families[n.casefold()] for n in choices if n.casefold() in families), fallback)
    return (pick(('Segoe UI Variable Display', 'Segoe UI Variable', 'Segoe UI Variable Text', 'Segoe UI'), 'Segoe UI'),
            pick(('Cascadia Mono', 'Consolas'), 'Consolas'))


def ui_typography(family):
    """Same font-family scope as OpenType Studio. Sizes are role-specific."""
    return 'QWidget {font-family:"' + family + '";}\n'


def native_font(QtGui, family, pixels=12, bold=False):
    font = QtGui.QFont(family)
    if family.casefold() == 'segoe ui variable':
        try: font.setStyleName('Display')
        except Exception: pass
    font.setPixelSize(int(pixels))
    font.setWeight(QtGui.QFont.Bold if bold else QtGui.QFont.Normal)
    return font


def master_components(mapping):
    """Reuse named rules from the OpenType visual master, including states."""
    result = []
    for selector, declaration in re.findall(r'([^{}]+)\{([^{}]*)\}', MASTER_STYLE):
        selectors = []
        for part in selector.strip().split(','):
            part = part.strip()
            for source, destinations in mapping.items():
                if re.search(r'#' + re.escape(source) + r'(?![\w-])', part):
                    for dest in destinations:
                        selectors.append(re.sub(r'#' + re.escape(source) + r'(?![\w-])', '#' + dest, part))
        if selectors:
            result.append(', '.join(selectors) + ' {' + declaration + '}')
    return __import__('sys').__dict__.get('_nghiatype_ui_colorize', str)('\n'.join(result))
