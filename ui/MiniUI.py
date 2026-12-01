# -*- coding: utf-8 -*-
"""Mini floating bar, presentation only. All actions are routed by the shell."""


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

def build_mini(host, bar, QtCore, QtGui, colors):
    bar.setObjectName('nghiatypeCompactBar')
    bar.setFont(host.theme.native_font(QtGui, host.ui_font_family, 12))
    bar.setStyleSheet(host.theme.mini_style(colors, host.ui_font_family))
    row = QtGui.QHBoxLayout(bar)
    row.setContentsMargins(10, 6, 10, 6)
    row.setSpacing(4)
    title = _nt_new(QtGui.QLabel, _nt_tr('app.name'))
    title.setFont(host.theme.native_font(QtGui, host.ui_font_family, 14, True))
    title.setStyleSheet("font-size:14px;font-weight:bold;")
    title.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
    row.addWidget(title)
    master = _nt_new(QtGui.QLabel, '--')
    master.setAlignment(QtCore.Qt.AlignCenter)
    master.setFixedSize(64, 24)
    master.setFont(host.theme.native_font(QtGui, host.code_font_family, 11))
    master.setStyleSheet('background:%(surfaceContainer)s;border-radius:4px;color:%(secondary)s;font-size:11px;font-weight:normal;' % colors + 'font-family:"' + host.code_font_family + '";')
    master.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
    row.addWidget(master)
    host.mini_master = master
    def separator():
        line = QtGui.QFrame()
        line.setFixedSize(1, 24)
        line.setStyleSheet('background:%(outlineVariant)s;border:0;' % colors)
        row.addWidget(line)
    separator()
    host.mini_buttons = {}
    for index, name in enumerate(('module.kerning', 'module.glyph', 'module.opentype',
                                  'module.language', 'module.metrics', 'module.audit', 'module.variable', 'module.reports')):
        glyph, family, pixels = host.nav_icon_specs[index]
        button = _nt_new(QtGui.QPushButton, glyph)
        button.setObjectName('miniNav')
        button.setFixedSize(27, 28)
        button.setFont(host.theme.native_font(QtGui, family, pixels))
        # A local font rule overrides the compact bar's generic 12px UI typography;
        # leave colors and checked/hover backgrounds to the shared theme.
        button.setStyleSheet('font-family:"%s";font-size:%dpx;font-weight:normal;' % (family, pixels))
        _nt_ui(button, 'setToolTip', _nt_tr(name))
        button.setCheckable(index is not None)
        if index is None:
            button.setEnabled(False)
        else:
            callback = lambda *args, target=index: host.navigate_to(target)
            button.clicked.connect(callback)
            host.connections.append((button.clicked, callback))
            host.mini_buttons[index] = button
        row.addWidget(button)
    separator()
    scan = _nt_new(QtGui.QPushButton, _nt_tr('mini.scan'))
    scan.setObjectName('miniScan')
    scan.setFixedSize(72, 28)
    host.components.button_icon(scan, QtCore, QtGui, host.system_icon_font_family, "\uE895", "#FFFFFF", 14)
    _nt_ui(scan, 'setToolTip', _nt_tr('Open the selected workspace and run its existing Scan action. A fresh scan may reset drafts.'))
    callback = lambda *args: host.quick_scan()
    scan.clicked.connect(callback)
    host.connections.append((scan.clicked, callback))
    row.addWidget(scan)
    host.mini_scan = scan
    expand = _nt_new(QtGui.QPushButton, '')
    expand.setObjectName('miniExpand')
    expand.setFixedSize(28, 28)
    _nt_ui(expand, 'setToolTip', _nt_tr('mini.expand'))
    family = host.system_icon_font_family or 'Segoe Fluent Icons'
    # MiniExpand U+E93A: use the same direct system-font path as miniNav.
    # No cached pixmap, no substitution with FullScreen (U+E740).
    expand.setIcon(QtGui.QIcon())
    expand.setFont(host.theme.native_font(QtGui, family, 14))
    expand.setStyleSheet('font-family:"%s";font-size:14px;font-weight:normal;color:%s;' % (family,colors['primary']))
    _nt_ui(expand, 'setText', '\uE93A')
    callback = lambda *args: host.restore_window()
    expand.clicked.connect(callback)
    host.connections.append((expand.clicked, callback))
    row.addWidget(expand)
    close = _nt_new(QtGui.QPushButton, '')
    close.setObjectName('miniClose')
    close.setFixedSize(28, 28)
    _nt_ui(close, 'setToolTip', _nt_tr('Close Studio'))
    if not host.components.button_icon(close, QtCore, QtGui, family, '\uE711', colors['primary'], 14):
        _nt_ui(close, 'setText', 'X')
    callback = lambda *args: host.close()
    close.clicked.connect(callback)
    host.connections.append((close.clicked, callback))
    row.addWidget(close)


def sync_mini(host, index, master):
    for i, button in host.mini_buttons.items():
        button.setChecked(i == index)
    text = str(master or '--')
    _nt_ui(host.mini_master, 'setText', text if len(text) <= 8 else text[:7] + '...')
    _nt_ui(host.mini_master, 'setToolTip', _nt_tr('Active master: ') + text)
    host.mini_scan.setEnabled(index in (0, 1, 2, 3, 4, 5, 6))
