# -*- coding: utf-8 -*-
"""Shared compact desktop component metrics and presentation helpers."""
import sys as _nt_sys

def _nt_color(value):
    return _nt_sys.__dict__.get('_nghiatype_ui_colorize', str)(value)

SPACE = 8
PAGE = 12
CONTROL = 30
ROW = 36
ROW_TEXT = 13
RADIUS = 8
SIDEBAR = 204
HEADER = 72
SEGMENT = 36
TAB = 36
ACTION = 36
METRIC = 36
BANNER = 60
WORKSPACE_GAP = 8


SELECTOR_HEADER_GAP = SPACE
SELECTOR_HEADER_INSET = 10
# Explicit row + spacer + filter, with room for the frame's bottom border.
SELECTOR_HEADER_HEIGHT = 2 * ACTION + 2 * SELECTOR_HEADER_INSET + SELECTOR_HEADER_GAP + 2
SELECTOR_SINGLE_HEIGHT = ACTION + 2 * SELECTOR_HEADER_INSET + 2


def selector_action_widths(QtGui, theme, family):
    live = _nt_sys.__dict__.get('_nghiatype_live_language')
    fm = QtGui.QFontMetrics(theme.native_font(QtGui, family, 13, False))
    advance = getattr(fm, 'horizontalAdvance', None) or fm.width
    widths = []
    for key, vi in (('All', 'Tất cả'), ('Clear', 'Bỏ chọn')):
        labels = [key, vi]
        if live is not None:
            labels.extend(str(live.render(['key', key], lang)) for lang in ('en','vi'))
        widths.append(text_control_width(labels, advance, chrome=26, minimum=52))
    return tuple(widths)


def selector_actions(buttons, QtGui, theme, family, colors):
    """One size and one state palette for All/Clear everywhere."""
    for button, width in zip(buttons, selector_action_widths(QtGui, theme, family)):
        button.setObjectName('ntSelectorAction')
        c = colors
        button.setFont(theme.native_font(QtGui, family, 13, False))
        button.setStyleSheet(
            'QPushButton#ntSelectorAction{background:%s;color:%s;border:1px solid %s;'
            'border-radius:%dpx;padding:0px 10px;font-size:13px;font-weight:normal;'
            '}'
            'QPushButton#ntSelectorAction:hover:!disabled{background:%s;}'
            'QPushButton#ntSelectorAction:pressed{background:%s;color:%s;}'
            'QPushButton#ntSelectorAction:disabled{background:%s;color:%s;border-color:%s;}' %
            (c['surfaceContainerLowest'], c['primary'], c['outlineVariant'], RADIUS,
             c['surfaceContainer'], c['primaryContainer'],
             c['onPrimaryContainer'], c['surfaceContainerLowest'], c['outline'], c['outlineVariant']))
        button.ensurePolished()
        button.setSizePolicy(QtGui.QSizePolicy.Fixed, QtGui.QSizePolicy.Fixed)
        button.setFixedWidth(width)
        button.setFixedHeight(ACTION)
        try: button.setAutoDefault(False)
        except Exception: pass


def selector_header(frame, title, buttons, filter_widget, QtCore, QtGui, theme, family, colors):
    """Use a single grid: controls occupy non-overlapping rows of the same header.

    Let Qt calculate the header size from its children and margins. The header
    must not be squeezed to a separate fixed height by the containing panel.
    """
    frame.setStyleSheet('QFrame#%s{background:%s;border:0;'
                        'border-bottom:1px solid %s;border-top-left-radius:13px;'
                        'border-top-right-radius:13px;}' % (read_value(frame,'objectName',''), colors['surfaceContainerLow'], colors['outlineVariant']))
    frame.ensurePolished()
    layout = QtGui.QGridLayout(frame)
    layout.setContentsMargins(13, SELECTOR_HEADER_INSET, 13, SELECTOR_HEADER_INSET + 1)
    layout.setHorizontalSpacing(SELECTOR_HEADER_GAP)
    layout.setVerticalSpacing(SELECTOR_HEADER_GAP)
    layout.setColumnStretch(0, 1)
    layout.setRowMinimumHeight(0, ACTION)
    title.setWordWrap(False)
    title.setFont(theme.native_font(QtGui, family, 16, True))
    title.setStyleSheet('background:transparent;border:0;color:%s;font-size:16px;font-weight:bold;'%colors['primary'])
    title.setSizePolicy(QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Fixed)
    layout.addWidget(title, 0, 0, 1, 1, QtCore.Qt.AlignVCenter)
    for column, button in enumerate(buttons, 1):
        layout.addWidget(button, 0, column)
    selector_actions(buttons, QtGui, theme, family, colors)
    if filter_widget is not None:
        layout.setRowMinimumHeight(1, ACTION)
        layout.addWidget(filter_widget, 1, 0, 1, len(buttons)+1)
        filter_widget.setFont(theme.native_font(QtGui, family, 13, False))
        filter_widget.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Fixed)
        filter_widget.ensurePolished()
        filter_widget.setFixedHeight(ACTION)
    frame.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Fixed)
    # No maximum height: Qt's own minimumSize includes style-dependent insets.
    # The table body, not the two control rows, yields space in a short window.
    frame.setMinimumHeight(SELECTOR_HEADER_HEIGHT if filter_widget is not None else SELECTOR_SINGLE_HEIGHT)
    layout.setSizeConstraint(QtGui.QLayout.SetMinimumSize)
    layout.invalidate()
    return layout


def selector_surface(panel, body, colors):
    """Fill the inset at the outer header corners with the header surface.

    The body owns the white surface; keep the outer panel's border and radius.
    Do not add another border, layout, or size constraint to the header.
    """
    name = read_value(panel, 'objectName', '')
    panel.setStyleSheet('QFrame#%s{background:%s;border:1px solid %s;border-radius:14px;}' %
                        (name, colors['surfaceContainerLow'], colors['outlineVariant']))
    body.setObjectName('ntSelectorBody')
    body.setStyleSheet('QWidget#ntSelectorBody{background:%s;border:0;border-bottom-left-radius:13px;'
                       'border-bottom-right-radius:13px;}' % colors['surfaceContainerLowest'])


def preview_slider_style(colors):
    """A single rounded, high-contrast groove, no square sub-page at min/max."""
    c = colors
    return ('QSlider#variablePreviewSlider{background:transparent;border:0;}'
            'QSlider#variablePreviewSlider::groove:horizontal{height:22px;border:1px solid %s;'
            'border-radius:12px;background:%s;}'
            'QSlider#variablePreviewSlider::sub-page:horizontal,'
            'QSlider#variablePreviewSlider::add-page:horizontal{background:transparent;border:0;}'
            'QSlider#variablePreviewSlider::handle:horizontal{background:%s;border:1px solid %s;'
            'width:20px;height:20px;margin:0;border-radius:11px;}'
            'QSlider#variablePreviewSlider::handle:horizontal:hover{background:%s;border-color:%s;}' %
            (c['outline'],c['surfaceContainerHigh'],c['primary'],c['primary'],c['primaryContainer'],c['primary']))


def balanced_columns(minimums, available, weights):
    """Distribute surplus without sacrificing minimum readable widths."""
    base = list(minimums)
    extra = max(0, int(available) - sum(base))
    total = sum(weights)
    if not total or not extra: return tuple(base)
    additions = [extra * w // total for w in weights]
    additions[max(range(len(weights)), key=weights.__getitem__)] += extra - sum(additions)
    return tuple(a+b for a,b in zip(base, additions))


def button_style(widget, colors, primary=False, width=72):
    p = colors
    bg = p['primary'] if primary else p['surfaceContainerLowest']
    fg = p['onPrimary'] if primary else p['primary']
    border = p['primary'] if primary else p['outlineVariant']
    hover = p['onPrimaryContainer'] if primary else p['surfaceContainer']
    widget.setMinimumWidth(width)
    # Keep intentionally compact controls fixed; ordinary actions share 36px.
    if read_value(widget,'minimumHeight',0) != read_value(widget,'maximumHeight',16777215):
        widget.setMinimumHeight(ACTION)
    widget.setStyleSheet(
        'QPushButton{background:%s;color:%s;border:1px solid %s;'
        'border-radius:8px;padding:0px 10px;font-size:13px;font-weight:normal;}'
        'QPushButton:hover:!disabled{background:%s;color:%s;}'
        'QPushButton:disabled{background:%s;color:%s;border-color:%s;}' %
        (bg, fg, border, hover, fg, p['surfaceContainerHighest'],
         p['outline'], p['outlineVariant']))


def read_value(obj, name, default=None):
    try:
        v = getattr(obj, name, default)
        return v() if callable(v) else v
    except Exception:
        return default


def prepare_dialog(dialog, QtCore):
    """Keep native dialog decorations, without the unused context-help button."""
    try:
        flags = read_value(dialog, 'windowFlags')
        hint = QtCore.Qt.WindowContextHelpButtonHint
        if flags is not None and flags & hint:
            dialog.setWindowFlags(flags & ~hint)
    except Exception:
        try:
            dialog.setWindowFlags(
                QtCore.Qt.Dialog | QtCore.Qt.WindowTitleHint |
                QtCore.Qt.WindowSystemMenuHint | QtCore.Qt.WindowCloseButtonHint)
        except Exception:
            return False
    return True


def text_control_width(labels, advance, chrome=60, minimum=0):
    """Reserve actual text width plus the combo's padding and arrow area."""
    return max(minimum, max((int(advance(str(label))) for label in labels), default=0)+chrome)


def fit_button(widget, QtGui, theme, family, text=None, pixels=13, padding=28, fixed=False):
    text = str(text if text is not None else read_value(widget, 'text', ''))
    widths = []
    for font in (theme.native_font(QtGui, family, pixels, True), read_value(widget, 'font')):
        if font is None: continue
        fm = QtGui.QFontMetrics(font)
        try: width = fm.horizontalAdvance(text)
        except Exception: width = fm.width(text)
        widths.append(int(width))
    hint = read_value(widget, 'sizeHint')
    width = max(max(widths or [0]) + padding, int(read_value(hint, 'width', 0)) + 6)
    if fixed: widget.setFixedWidth(width)
    else: widget.setMinimumWidth(width)
    widget.setSizePolicy(QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Fixed)
    return width


_SYSTEM_ICONS = {}


def system_icon(QtCore, QtGui, family, code, color, size=16, gap=0):
    # Render system font into a pixmap, independent of inherited QWidget QSS.
    key = (family, code, color, size, gap, _nt_color('#988E97'))
    if key in _SYSTEM_ICONS: return _SYSTEM_ICONS[key]
    icon = QtGui.QIcon()
    if not family: return icon
    font = QtGui.QFont(family)
    font.setPixelSize(size)
    try:
        if not QtGui.QFontMetrics(font).inFont(code): return icon
    except Exception: pass
    for scale in (1.0, 1.25, 1.5, 2.0, 2.5, 3.0):
        n = int(round(size*scale))
        for mode, ink in ((QtGui.QIcon.Normal, color),(QtGui.QIcon.Disabled,_nt_color('#988E97'))):
            pix = QtGui.QPixmap(int(round((size+gap)*scale)),n); pix.fill(QtCore.Qt.transparent)
            painter = QtGui.QPainter(pix)
            try:
                painter.setRenderHint(QtGui.QPainter.Antialiasing,True)
                f = QtGui.QFont(family); f.setPixelSize(max(1,int(n*.86)))
                f.setWeight(QtGui.QFont.Normal)
                path = QtGui.QPainterPath(); path.addText(0.,0.,f,code)
                b = path.boundingRect()
                if read_value(path,'isEmpty',True): continue
                bw,bh=float(read_value(b,'width',0)),float(read_value(b,'height',0))
                bx,by=float(read_value(b,'x',0)),float(read_value(b,'y',0))
                factor = n*.75/max(bw,bh) if code in ('\uEB33','\uF138','\uF178') and max(bw,bh)>0 else 1.0
                painter.translate((n-bw*factor)/2-bx*factor,(n-bh*factor)/2-by*factor)
                if factor != 1.0: painter.scale(factor,factor)
                painter.fillPath(path,QtGui.QBrush(QtGui.QColor(ink)))
            finally: painter.end()
            try: pix.setDevicePixelRatio(scale)
            except Exception:
                if scale != 1.: continue
            icon.addPixmap(pix,mode,QtGui.QIcon.Off)
            icon.addPixmap(pix,mode,QtGui.QIcon.On)
    if len(_SYSTEM_ICONS) >= 128: _SYSTEM_ICONS.clear()
    _SYSTEM_ICONS[key] = icon
    live = _nt_sys.__dict__.get("_nghiatype_live_theme")
    if live is not None:
        live.remember_icon(icon, lambda new: system_icon(QtCore, QtGui, family, code, new, size, gap), color)
    return icon


_CHECKBOX_ICONS = {}


def checkbox_icon(QtCore, QtGui, family, colors, checked, size=16):
    """Match the shared QSS checkbox in icon-only list/card controls."""
    key = (family, colors['primary'], colors['onPrimary'],
           colors['outline'], colors['surfaceContainerLowest'], bool(checked), size)
    if key in _CHECKBOX_ICONS:
        return _CHECKBOX_ICONS[key]
    icon = QtGui.QIcon()
    tick = system_icon(QtCore, QtGui, family, '\uE73E', colors['onPrimary'], 12) if checked else None
    for factor in (1, 2, 3):
        pix = QtGui.QPixmap(size*factor, size*factor)
        pix.fill(QtCore.Qt.transparent)
        try:
            pix.setDevicePixelRatio(float(factor))
        except Exception:
            if factor != 1: continue
        painter = QtGui.QPainter(pix)
        try:
            painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
            pen = QtGui.QPen(QtGui.QColor(colors['primary'] if checked else colors['outline']))
            pen.setWidthF(1.0); painter.setPen(pen)
            painter.setBrush(QtGui.QBrush(QtGui.QColor(colors['primary'] if checked else colors['surfaceContainerLowest'])))
            painter.drawRoundedRect(QtCore.QRectF(.5,.5,size-1.,size-1.),3.,3.)
            if checked:
                painted = False
                if tick is not None and not read_value(tick,'isNull',True):
                    try:
                        tick.paint(painter, QtCore.QRect((size-12)//2,(size-12)//2,12,12), QtCore.Qt.AlignCenter, QtGui.QIcon.Normal, QtGui.QIcon.Off)
                        painted = True
                    except Exception:
                        pass
                if not painted:
                    pen = QtGui.QPen(QtGui.QColor(colors['onPrimary'])); pen.setWidthF(1.2); painter.setPen(pen)
                    painter.setBrush(QtGui.QBrush(QtCore.Qt.NoBrush))
                    path = QtGui.QPainterPath(); path.moveTo(size*.23,size*.52); path.lineTo(size*.43,size*.71); path.lineTo(size*.77,size*.31); painter.drawPath(path)
        finally:
            painter.end()
        for mode in (QtGui.QIcon.Normal, QtGui.QIcon.Selected, QtGui.QIcon.Active):
            icon.addPixmap(pix,mode,QtGui.QIcon.Off)
            icon.addPixmap(pix,mode,QtGui.QIcon.On)
    if len(_CHECKBOX_ICONS) >= 32: _CHECKBOX_ICONS.clear()
    _CHECKBOX_ICONS[key] = icon
    live = _nt_sys.__dict__.get("_nghiatype_live_theme")
    if live is not None:
        live.remember_icon(icon, lambda _: checkbox_icon(QtCore, QtGui, family, live.palettes[live.name], checked, size))
    return icon


# Semantic status styles are shared across workspaces, independent of accent theme.
# Review is not a confirmed missing/error state.
def status_spec(status, colors):
    key = str(status).strip().lower()
    if key in ('matching', 'included', 'exists', 'verified', 'components_match', 'done', 'success', 'present', 'complete'):
        return ('\uE73E', colors['success'], '\u2713')
    if key in ('error', 'invalid', 'confirmed missing'):
        return ('\uE7BA', colors['error'], '!')
    if key in ('review', 'manual review', 'skipped', 'missing', 'extra', 'incomplete', 'candidate', 'suggestion', 'unsupported rule', 'warning'):
        return ('\uE7BA', colors['warning'], '!')
    if key in ('create', 'build', 'pending', 'create_target', 'fill_blank'):
        return ('\uE710', colors['primary'], '+')
    if key in ('link', 'source_link'):
        return ('\uE71B', colors['primary'], '\u2194')
    return ('\uE946', colors['onSurfaceVariant'], 'i')


def status_pill_colors(status, colors, active=False):
    """Coverage and audit pills share semantic surface/ink pairs."""
    key = str(status).strip().lower()
    if key in ('success', 'complete', 'present'):
        fg,bg,edge = colors['success'],'#D8F4DF',colors['success']
    elif key in ('missing', 'error', 'confirmed missing'):
        fg,bg,edge = colors['error'],'#FFE0DA',colors['error']
    elif key in ('review', 'warning'):
        fg,bg,edge = colors['warning'],'#FFEBDA',colors['warning']
    else:
        fg,bg,edge = colors['onSurfaceVariant'],colors['surfaceContainerHigh'],colors['outlineVariant']
    return fg,bg,edge if active else bg


def status_pill(widget, QtCore, fg, bg, border):
    widget.setAlignment(QtCore.Qt.AlignCenter)
    widget.setFixedHeight(21)
    widget.setStyleSheet('color:%s;background:%s;border:1px solid %s;border-radius:10px;padding:0 5px;font-weight:normal;'%(fg,bg,border))


def preview_status_icon(QtCore, QtGui, family, status, colors, size=16):
    code, tone, fallback = status_spec(status, colors)
    return system_icon(QtCore, QtGui, family, code, tone, size), tone, fallback


# All three designspace glyphs occupy the same optical bounding box.
AXIS_MARKER_SIZE = 16
AXIS_MARKERS = {'Master': ('\uEB33',''), 'Instance': ('\uF138',''), 'Default': ('\uF178','')}
AXIS_PREVIEW_CURSOR = '\uF8AA'  # User-selected Segoe Fluent marker
AXIS_PREVIEW_CURSOR_SIZE = 20

def button_icon(widget, QtCore, QtGui, family, code, color, size=16, gap=0):
    try:
        icon = system_icon(QtCore, QtGui, family, code, color, size, gap)
        if read_value(icon,'isNull',True): return False
        widget.setIcon(icon); widget.setIconSize(QtCore.QSize(size+gap,size)); return True
    except Exception: return False


def label_icon(widget, QtCore, QtGui, family, code, color, size=18, fallback='i'):
    try:
        icon = system_icon(QtCore, QtGui, family, code, color, size)
        if not read_value(icon,'isNull',True):
            pix = icon.pixmap(QtCore.QSize(size,size))
            if not read_value(pix,'isNull',True):
                widget.setText(''); widget.setPixmap(pix)
                live = _nt_sys.__dict__.get('_nghiatype_live_theme')
                if live is not None:
                    live.remember_label(widget, family, code, color, size, fallback)
                return True
    except Exception: pass
    widget.setText(fallback)
    return False


def segment(frame, layout, buttons, QtGui, theme, family):
    # One compact, stable EN/VI width; reserve only the outer one-pixel border.
    # QSS min/max dimensions describe the content box, not the widget box.
    fm = QtGui.QFontMetrics(theme.native_font(QtGui, family, 13, False))
    live = _nt_sys.__dict__.get('_nghiatype_live_language')
    def text_width(text):
        try: advance = fm.horizontalAdvance(text)
        except Exception: advance = fm.width(text)
        return int(advance)
    widths = []
    for b in buttons:
        captions = [str(read_value(b,'text',''))]
        if live is not None:
            expression = live.get_bindings(b).get('text')
            if expression is not None:
                captions.extend(str(live.render(expression, code)) for code in ('en','vi'))
        widths.append(max(76, max(map(text_width, captions)) + 26))
    frame.setStyleSheet('QFrame#'+str(read_value(frame,'objectName',''))+_nt_color('{background:#FFFFFF;border:1px solid #CFC3CD;border-radius:8px;padding:0px;}'))
    frame.ensurePolished()
    frame.setContentsMargins(1,1,1,1)
    layout.setContentsMargins(0,0,0,0)
    layout.setSpacing(0)
    frame.setSizePolicy(QtGui.QSizePolicy.Fixed, QtGui.QSizePolicy.Fixed)
    frame.setFixedSize(sum(widths)+2, SEGMENT)
    height = SEGMENT-2
    for i,b in enumerate(buttons):
        name=str(read_value(b,'objectName',''))
        edge = int(i < len(buttons)-1)
        radius=('border-top-left-radius:7px;border-bottom-left-radius:7px;' if i==0 else '')+('border-top-right-radius:7px;border-bottom-right-radius:7px;' if i==len(buttons)-1 else '')
        selector='QPushButton#'+name
        content_width=widths[i]-24-edge
        geometry='min-width:%dpx;max-width:%dpx;min-height:%dpx;max-height:%dpx;'%(content_width,content_width,height,height)
        b.setStyleSheet(selector+_nt_color('{background:transparent;color:#514154;border:0;border-radius:0;')+radius+geometry+'padding:0px 12px;font-family:"'+family+'";font-size:13px;font-weight:normal;'+(_nt_color('border-right:1px solid #CFC3CD;') if edge else '')+'}'+selector+_nt_color(':checked{background:#5A3364;color:#FFFFFF;font-weight:normal;}')+selector+_nt_color(':hover:!checked{background:#F5EBF2;}'))
        b.setFont(theme.native_font(QtGui,family,13,False))
        b.ensurePolished()
        b.setFixedSize(widths[i],height)
        b.setSizePolicy(QtGui.QSizePolicy.Fixed,QtGui.QSizePolicy.Fixed)
        layout.setStretch(i,0)
        try: b.setAutoDefault(False)
        except Exception: pass


def banner(frame, row, text_layout, icon, title, note, theme, QtGui, family):
    frame.setMinimumHeight(BANNER)
    frame.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Minimum)
    frame.setStyleSheet('QFrame#'+str(read_value(frame,'objectName',''))+_nt_color('{background:#FFFFFF;border:1px solid #CFC3CD;border-radius:14px;}'))
    row.setContentsMargins(12, 8, 12, 8)
    row.setSpacing(10)
    text_layout.setContentsMargins(0,0,0,0)
    text_layout.setSpacing(2)
    icon.setFixedSize(28,28)
    icon.setStyleSheet("background:transparent;border:0;")
    title.setFont(theme.native_font(QtGui,family,14,True))
    title.setStyleSheet(_nt_color('background:transparent;border:0;color:#5A3364;font-size:14px;font-weight:bold;'))
    title.setWordWrap(True)
    note.setFont(theme.native_font(QtGui,family,12))
    note.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:12px;font-weight:normal;'))
    note.setWordWrap(True)


def chip_list_style(colors):
    # Shared language-directory / OpenType feature chip appearance.
    return ('QListWidget{background:%s;color:%s;border:0;padding:8px;outline:0;} '
            'QListWidget::item{background:%s;color:%s;border:1px solid %s;border-radius:7px;padding:4px 8px;} '
            'QListWidget::item:hover{border:1px solid %s;} '
            'QListWidget::item:selected{background:%s;color:%s;}' %
            (colors['surfaceContainerLowest'],colors['onSurface'],colors['surfaceContainerLow'],colors['onSurface'],colors['outlineVariant'],colors['primary'],colors['primaryContainer'],colors['onPrimaryContainer']))


def metric(frame, layout, caption, value, theme, QtGui, family):
    frame.setFixedHeight(METRIC)
    frame.setSizePolicy(QtGui.QSizePolicy.Minimum,QtGui.QSizePolicy.Fixed)
    frame.setStyleSheet('QFrame#'+str(read_value(frame,'objectName',''))+_nt_color('{background:#FFFFFF;border:1px solid #CFC3CD;border-radius:8px;}'))
    layout.setContentsMargins(6,3,6,3)
    layout.setSpacing(4)
    caption.setFont(theme.native_font(QtGui,family,11))
    caption.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:11px;font-weight:normal;'))
    value.setFont(theme.native_font(QtGui,family,15,True))


class Toolbar:
    """Keep navigation and Scan on the first row. Only metrics may wrap."""
    def __init__(self, layout, segment, scan, metrics, QtCore):
        self.layout, self.segment, self.scan, self.metrics = layout, segment, scan, metrics
        self.qt = QtCore.Qt
        self.wrapped = None
        layout.setContentsMargins(0,0,0,0)
        layout.setHorizontalSpacing(8); layout.setVerticalSpacing(8)
        layout.setColumnStretch(1,1)
        self.reflow(0)

    def reflow(self, width):
        def hint(w):
            if w is None: return 0
            return max(int(read_value(w,'minimumWidth',0)),int(read_value(read_value(w,'minimumSizeHint'),'width',0)))
        needed = hint(self.segment)+hint(self.scan)+hint(self.metrics)+16
        wrap = self.metrics is not None and width < needed
        if wrap == self.wrapped: return
        self.wrapped=wrap
        for w in (self.segment,self.scan,self.metrics):
            if w is not None: self.layout.removeWidget(w)
        self.layout.addWidget(self.segment,0,0,1,1,self.qt.AlignLeft|self.qt.AlignVCenter)
        self.layout.addWidget(self.scan,0,2,1,1,self.qt.AlignRight|self.qt.AlignVCenter)
        if self.metrics is not None:
            if wrap: self.layout.addWidget(self.metrics,1,0,1,3,self.qt.AlignLeft)
            else: self.layout.addWidget(self.metrics,0,1,1,1,self.qt.AlignRight|self.qt.AlignVCenter)


def combo_popup(combo, QtCore, QtGui, family):
    """Opaque popup surface; rounded items, not a translucent native window.

    Keep the real Qt view/model and keyboard navigation. The popup container
    is private Qt implementation detail, so its styling is best effort.
    """
    view = read_value(combo,'view')
    if view is None:
        view = QtGui.QListView()
        combo.setView(view)
    view.setObjectName('nghiatypeComboPopup')
    view.setUniformItemSizes(False)
    view.setSpacing(1)
    view.setFrameShape(QtGui.QFrame.NoFrame)
    view.setMouseTracking(True)
    view.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
    view.setFont(QtGui.QFont(family))
    view.setStyleSheet(_nt_color("""
        QListView#nghiatypeComboPopup {background:#FFFFFF;color:#1F1A1F;
            border:1px solid #CFC3CD;border-radius:8px;padding:3px;outline:0;
            font-size:13px;selection-background-color:#F2DBF3;selection-color:#431E4C;}
        QListView#nghiatypeComboPopup::item {min-height:23px;padding:3px 9px;
            border:1px solid transparent;border-radius:6px;}
        QListView#nghiatypeComboPopup::item:hover {background:#F5EBF2;color:#431E4C;}
        QListView#nghiatypeComboPopup::item:selected {background:#F2DBF3;color:#431E4C;}
    """))
    combo.setMaxVisibleItems(8)
    # Preserve the native view, model and delegate. Replacing them can leave
    # a blank popup on PythonQt hosts.
    prepare_combo_popup(combo, QtCore, QtGui)
    return view


def prepare_combo_popup(combo, QtCore, QtGui):
    view = read_value(combo,'view')
    if view is None: return
    container = read_value(view,'parentWidget')
    # Do not recolor the plugin itself if a host uses a different view parent.
    if container is not None and read_value(container,'isWindow',False) and container != combo:
        try:
            container.setObjectName('nghiatypePopupWindow')
            container.setAttribute(QtCore.Qt.WA_TranslucentBackground,False)
            container.setStyleSheet(_nt_color('QFrame#nghiatypePopupWindow {background:#FFFFFF;border:1px solid #CFC3CD;border-radius:8px;padding:0;margin:0;}'))
        except Exception: pass
    else: container = None
    for widget in (container,view,read_value(view,'viewport')):
        if widget is None: continue
        try:
            palette = read_value(widget,'palette')
            for role in (QtGui.QPalette.Window,QtGui.QPalette.Base):
                palette.setColor(role,QtGui.QColor(_nt_color('#FFFFFF')))
            palette.setColor(QtGui.QPalette.Text,QtGui.QColor(_nt_color('#1F1A1F')))
            palette.setColor(QtGui.QPalette.WindowText,QtGui.QColor(_nt_color('#1F1A1F')))
            palette.setColor(QtGui.QPalette.Highlight,QtGui.QColor(_nt_color('#F2DBF3')))
            palette.setColor(QtGui.QPalette.HighlightedText,QtGui.QColor(_nt_color('#431E4C')))
            widget.setPalette(palette)
            widget.setAutoFillBackground(True)
        except Exception: pass


def finish_combo_popup(combo, QtCore, QtGui):
    """Clip the private native popup to the same radius as action controls.

    Apply only after showPopup sets the real geometry. Opaque native fallback
    remains usable when a PythonQt build does not expose QRegion or setMask.
    """
    try:
        view = read_value(combo, 'view')
        container = read_value(view, 'parentWidget')
        if container is None or container == combo or not read_value(container, 'isWindow', False): return
        if read_value(container, 'windowType') != QtCore.Qt.Popup: return
        rect = read_value(container, 'rect')
        if read_value(rect,'width',0) <= 16 or read_value(rect,'height',0) <= 16: return
        path = QtGui.QPainterPath()
        path.addRoundedRect(QtCore.QRectF(rect), RADIUS, RADIUS)
        polygon = path.toFillPolygon().toPolygon()
        container.setMask(QtGui.QRegion(polygon))
    except Exception:
        pass


def glyph_name_value(item, column, QtCore):
    """Return the actual glyph name, never the language labels."""
    text = str(item.text(column) or "")
    return text or str(item.data(column, QtCore.Qt.UserRole) or "")


def browse_row_rules(selector, dimmed=False):
    """Feature-list selection colors for native multi-column tree rows.

    Keep interior cell edges open; Qt's first/last item positions provide
    the outside corners where supported by the host style.
    """
    fill, edge, ink = (_nt_color('#F5EBF2'), _nt_color('#CFC3CD'), _nt_color('#5E555D')) if dimmed else (_nt_color('#FCDFFF'), _nt_color('#5A3364'), _nt_color('#431E4C'))
    # QTreeWidget has no QListWidget.setSpacing(). Reserve the gap inside
    # each cell's style box, keeping all columns vertically aligned.
    hover = f'{selector}::item:hover:enabled:!selected'
    active = f'{selector}::item:selected'
    rules = f'{selector}::item {{border:1px solid transparent;border-left:0;border-right:0;margin:2px 0;}}'
    for state, bg, border, color in ((hover, _nt_color('#FDEAFD'), _nt_color('#CFB6D4'), ink), (active, fill, edge, ink)):
        rules += (f'{state} {{background:{bg};color:{color};border:0;'
                  f'border-top:1px solid {border};border-bottom:1px solid {border};margin:2px 0;}}'
                  f'{state}:first {{border-left:1px solid {border};border-top-left-radius:9px;border-bottom-left-radius:9px;}}'
                  f'{state}:last {{border-right:1px solid {border};border-top-right-radius:9px;border-bottom-right-radius:9px;}}'
                  f'{state}:only-one {{border:1px solid {border};border-radius:9px;}}')
    return rules


def style_browse_chip(chip, kind, active, family):
    """Match OpenType's active tag and neutral count capsule tokens."""
    if kind == 'tag':
        bg, ink, edge = (_nt_color('#5A3364'), '#FFFFFF', _nt_color('#5A3364')) if active else (_nt_color('#F5EBF2'), _nt_color('#5A3364'), 'transparent')
    else:
        bg, ink, edge = ('#FFFFFF', _nt_color('#514154'), '#D6C0D6') if active else (_nt_color('#F5EBF2'), _nt_color('#514154'), 'transparent')
    chip.setObjectName('ntBrowseChip')
    chip.setStyleSheet('QLabel#ntBrowseChip {background:%s;color:%s;border:1px solid %s;'
                       'border-radius:10px;padding:0 6px;font-family:"%s";font-size:11px;font-weight:normal;}' % (bg, ink, edge, family))
    # Reserve the complete label width, including padding and border.
    try:
        hint = read_value(chip, 'sizeHint')
        chip.setMinimumWidth(max(24, int(read_value(hint, 'width', 24))))
    except Exception:
        pass


def register_browse_chip(chip, kind, family):
    chip.setProperty('ntChipKind', kind)
    chip.setProperty('ntChipFamily', family)


def sync_browse_item(table, item):
    if item is None:
        return
    try:
        active = bool(read_value(item, 'isSelected', False))
        for column in range(int(read_value(table, 'columnCount', 0))):
            host = table.itemWidget(item, column)
            if host is None:
                continue
            layout = read_value(host, 'layout')
            for index in range(int(read_value(layout, 'count', 0))):
                chip = read_value(layout.itemAt(index), 'widget')
                if chip is None:
                    continue
                kind = chip.property('ntChipKind')
                if kind:
                    state = 'active' if active else 'idle'
                    if chip.property('ntChipState') != state:
                        style_browse_chip(chip, str(kind), active, str(chip.property('ntChipFamily')))
                        chip.setProperty('ntChipState', state)
    except Exception:
        # A cosmetic failure must never interrupt selection or Scan.
        pass


def bind_browse_chips(table):
    if table.property('ntChipBound'):
        return
    def changed(*args):
        # Include multi-select target rows and rows that have just lost selection.
        for index in range(int(read_value(table, 'topLevelItemCount', 0))):
            sync_browse_item(table, table.topLevelItem(index))
    table.itemSelectionChanged.connect(changed)
    table.currentItemChanged.connect(lambda current, previous: (sync_browse_item(table, previous), sync_browse_item(table, current)))
    table.setProperty('ntChipBound', True)


def install_browse_count(table, item, column, text, QtCore, QtGui, family, kind='count'):
    """Decorative count only. Keep the underlying value in UserRole."""
    try:
        item.setData(column, QtCore.Qt.UserRole, text)
        host = QtGui.QWidget(table)
        host.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        host.setStyleSheet('background:transparent;border:0;')
        line = QtGui.QHBoxLayout(host)
        line.setContentsMargins(3, 0, 3, 0)
        line.setSpacing(0)
        chip = QtGui.QLabel(text)
        chip.setAlignment(QtCore.Qt.AlignCenter)
        chip.setFixedHeight(21)
        register_browse_chip(chip, kind, family)
        style_browse_chip(chip, kind, bool(read_value(item, 'isSelected', False)), family)
        line.addStretch(1)
        line.addWidget(chip, 0, QtCore.Qt.AlignVCenter)
        line.addStretch(1)
        table.setItemWidget(item, column, host)
        item.setText(column, '')
        bind_browse_chips(table)
        sync_browse_item(table, item)
    except Exception:
        item.setText(column, text)


def inline_language_tags(table, item, column, name, tags, QtCore, QtGui, colors, family):
    """Plain glyph name; do not expose the potentially huge language list."""
    item.setData(column, QtCore.Qt.UserRole, name)
    item.setText(column, name)
    # The caller may still provide a short glyph-name tooltip. Language
    # memberships remain in the repertoire data and filter logic.


def language_filter_button(button, text, QtGui, theme, family, colors):
    """Compact, counted language chip; use the same metrics in both studios."""
    button.setText(text)
    button.setCheckable(True)
    button.setFixedHeight(28)
    button.setFont(theme.native_font(QtGui, family, 11))
    button.setStyleSheet(
        'QPushButton{background:%s;color:%s;border:1px solid %s;border-radius:14px;'
        'padding:0 10px;font-size:11px;font-weight:normal;}'
        'QPushButton:checked{background:%s;color:%s;border:1px solid %s;}'
        'QPushButton:hover:!checked:!disabled{background:%s;}'
        'QPushButton:disabled{color:%s;}' %
        (colors['surfaceContainerLowest'], colors['secondary'], colors['outlineVariant'],
         colors['primaryContainer'], colors['onPrimaryContainer'], colors['outlineVariant'],
         colors['surfaceContainer'], colors['outline']))
    metrics = QtGui.QFontMetrics(theme.native_font(QtGui, family, 11, True))
    try: width = metrics.horizontalAdvance(text)
    except Exception: width = metrics.width(text)
    button.setMinimumWidth(int(width) + 24)
