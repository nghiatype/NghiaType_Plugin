# -*- coding: utf-8 -*-
"""NghiaType Glyph Studio - isolated FontLab 8 / PythonQt tab.

This module owns the UI and its interactions. It does NOT implement
FontLab glyph writes, recipes, alias handling, or multi-master mutation.
Those operations are supplied by the independent GlyphStudio_Engine_V2 module.

Expected engine interface (not validated on FontLab in this environment):
    gui_preview(families, allow_source_link=..., create_sources=...,
                all_masters=..., auto_horn=..., tone_style=...) -> dict
    gui_apply(plan) -> dict

Keep this file next to GlyphEngine.py.
"""
from __future__ import print_function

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

import importlib.util
import os
import re
import traceback

# Shared read-only Latin data, loaded by path for FontLab's PythonQt macro host.
import importlib.util as _latin_import
import os as _latin_os
_latin_spec = _latin_import.spec_from_file_location('_nghiatype_latin', _latin_os.path.join(_latin_os.path.dirname(_latin_os.path.dirname(_latin_os.path.abspath(__file__))), 'GlyphLatin.py'))
latin = _latin_import.module_from_spec(_latin_spec)
_latin_spec.loader.exec_module(latin)
FILTER_GROUPS = latin.FILTER_GROUPS

ENGINE_FILENAME = "GlyphEngine.py"
ENGINE_FUNCTIONS = ("gui_preview", "gui_preview_base", "gui_preview_ligatures", "gui_apply")
# Names are intentionally restricted to vowel bases + known FontLab substitutes.
# Accented source glyphs are NOT required to discover these pairs.
ALLOWED_BASES = frozenset((
    "A", "E", "I", "O", "U", "Y", "a", "e", "i", "o", "u", "y",
    "idotless", "Ohorn", "Uhorn", "ohorn", "uhorn",
))
SUPPORTED_STATUSES = frozenset((
    "CREATE_TARGET", "FILL_BLANK", "SOURCE_LINK", "MATCHING",
    "COMPONENTS_MATCH", "REVIEW", "UPDATE_RECIPE",
))


def read_qt_value(obj, name, default=None):
    """Qt/PythonQt getter may be a method or an exposed property."""
    try:
        v = getattr(obj, name)
        return v() if callable(v) else v
    except Exception:
        return default


def read_qt_checked(widget):
    """Read checkbox state with PythonQt 8 method/property compatibility."""
    for name in ("isChecked", "checked"):
        value = read_qt_value(widget, name, None)
        if value is not None:
            return bool(value)
    return False


def discover_pairs(glyph_names, language='vi'):
    """Find bases with an existing alternate such as a.ss01 or A.001.

    Does not demand pre-existing agrave/agrave.ss01 etc.
    """
    names = set(str(n) for n in glyph_names)
    import unicodedata
    def is_vowel_base(candidate):
        if candidate in ALLOWED_BASES:
            return True
        try:
            if re.match(r"^uni[0-9A-Fa-f]{4}$", candidate):
                char = chr(int(candidate[3:], 16))
            elif re.match(r"^u[0-9A-Fa-f]{4,6}$", candidate):
                char = chr(int(candidate[1:], 16))
            else:
                return False
            decomposed = unicodedata.normalize("NFD", char)
            return decomposed[:1] in "AEIOUYaeiouy" and all(
                c in "\u031b" for c in decomposed[1:])
        except Exception:
            return False
    pairs = []
    for name in names:
        if "." not in name:
            continue
        base, suffix = name.split(".", 1)
        if language == 'vi':
            accepted = is_vowel_base(base)
        else:
            accepted = base in latin.bases(language)
        if not accepted or base not in names or not suffix:
            continue
        pairs.append((base, name, "." + suffix))
    return sorted(pairs, key=lambda p: (p[2].casefold(), p[0].casefold(), p[1]))


def build_fea_lines(rows, existing_names=None):
    """Export only substitutions with BOTH glyphs present in the font.

    It is important not to emit GSUB rules referencing nonexistent accented
    source glyphs: Glyph Studio can create alternates without these sources.
    A fresh Scan after Apply includes those newly generated target names.
    """
    names = set(existing_names or ())
    by_suffix = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        for source, target in ((row.get("base"), row.get("alt")),
                               (row.get("source"), row.get("target"))):
            source, target = str(source or ""), str(target or "")
            if (source not in names or target not in names or
                    not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", source) or
                    not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", target) or
                    not target.startswith(source + ".")):
                continue
            suffix = target[len(source):]
            by_suffix.setdefault(suffix, set()).add((source, target))
    result = []
    for suffix in sorted(by_suffix):
        tag = suffix[1:]
        is_ss = re.fullmatch(r"ss(?:0[1-9]|1[0-9]|20)", tag) is not None
        if result:
            result.append("")
        if is_ss:
            result.append("feature %s {" % tag)
        else:
            result.append("# %s alternates: paste rules into the intended OpenType feature" % suffix)
        for source, target in sorted(by_suffix[suffix]):
            result.append("%ssub %s by %s;" % ("    " if is_ss else "", source, target))
        if is_ss:
            result.append("} %s;" % tag)
    return result


def validate_preview(plan):
    """Check data contract only; the engine validates font and recipe state."""
    if not isinstance(plan, dict):
        raise RuntimeError("Engine gui_preview() did not return a dictionary")
    for key in ("rows", "eligible", "families"):
        if key not in plan:
            raise RuntimeError("Engine preview missing required key: %s" % key)
    if not isinstance(plan["rows"], (list, tuple)):
        raise RuntimeError("Engine preview rows must be a list")
    if isinstance(plan["eligible"], bool) or not isinstance(plan["eligible"], int):
        raise RuntimeError("Engine preview 'eligible' must be an integer")
    for index, row in enumerate(plan["rows"]):
        if not isinstance(row, dict):
            raise RuntimeError("Engine preview row %d is not a dictionary" % index)
        for key in ("source", "target", "status", "proposal"):
            if key not in row:
                raise RuntimeError("Engine row %d missing %s" % (index, key))
    return plan


def load_engine(path=None):
    """Load the named engine without calling any GUI/writer entrypoint."""
    if not path:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ENGINE_FILENAME)
    path = os.path.abspath(path)
    if os.path.basename(path) != ENGINE_FILENAME or not os.path.isfile(path):
        raise RuntimeError("Missing %s next to Glyph Studio tab" % ENGINE_FILENAME)
    spec = importlib.util.spec_from_file_location("_nghiatype_glyph_ui_backend", path)
    if not spec or not spec.loader:
        raise RuntimeError("Cannot import Glyph Studio engine")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    missing = [name for name in ENGINE_FUNCTIONS if not callable(getattr(module, name, None))]
    if missing:
        raise RuntimeError("Engine incompatible; missing: " + ", ".join(missing))
    return module


def request_font_window_refresh(fontlab, QtGui):
    """Notify the Font Window that glyph inventory/content changed.

    Uses the documented flItems package notification (as in the supplied
    original 1.9.5 UI), then asks FontLab to redraw. Failures are nonfatal.
    """
    notes = []
    notified = False
    font, pkg = None, None
    try:
        font = fontlab.CurrentFont()
        pkg = fontlab.flPackage(font) if font is not None else None
    except Exception as exc:
        notes.append("font: " + str(exc))
    items = getattr(fontlab, "flItems", None)
    if items is not None and pkg is not None:
        pid = read_qt_value(pkg, "id", None)
        if isinstance(pid, int) and not isinstance(pid, bool) and pid >= 0:
            method = getattr(items, "notifyPackageContentUpdated", None)
            if callable(method):
                try:
                    method(pid)
                    notified = True
                except Exception as exc:
                    notes.append("notifyPackageContentUpdated: " + str(exc))
        updated = getattr(items, "notifyPackageUpdated", None)
        if callable(updated):
            try:
                updated(pkg)
                notified = True
            except Exception as exc:
                notes.append("notifyPackageUpdated: " + str(exc))
    for name in ("Update", "UpdateAll"):
        method = getattr(fontlab, name, None)
        if callable(method):
            try:
                if name == "Update" and font is not None:
                    try:
                        method(font)
                    except TypeError:
                        method()
                else:
                    method()
                notified = True
            except Exception as exc:
                notes.append(name + ": " + str(exc))
    # Do not pump nested Qt event loops during writes. Qt handles repaints on
    # return to its main event loop after Apply finishes.
    return notified, "; ".join(notes)


def enable_native_minimize(shell, QtCore):
    """Opt-in title-bar minimize flag for the existing top-level dialog."""
    try:
        flags = read_qt_value(shell, "windowFlags")
        shell.setWindowFlags(
            (flags & ~QtCore.Qt.WindowContextHelpButtonHint)
            | QtCore.Qt.WindowSystemMenuHint
            | QtCore.Qt.WindowMinimizeButtonHint
        )
        return True
    except Exception:
        return False


def create_tab(shell, fontlab, QtCore, QtGui):
    """NghiaType Glyph Studio workbench: UI only, embedded in the existing shell.

    The language groups are live Unicode-based recipe plans, not HTML mock data.
    Existing non-empty glyphs remain protected. Kerning is untouched.
    """

    def current_palette():
        return {
            'primary': _nt_color('#5A3364'), 'primary_dark': _nt_color('#5F3869'),
            'primary_container': _nt_color('#FBD7FF'), 'on_container': _nt_color('#431E4C'),
            'surface': '#FFFFFF', 'background': _nt_color('#FFF7FB'),
            'low': _nt_color('#FBF1F8'), 'medium': _nt_color('#F5EBF2'), 'high': _nt_color('#F0E5EC'),
            'border': _nt_color('#CFC3CD'), 'text': _nt_color('#1F1A1F'), 'muted': _nt_color('#6A596C'),
            'success': '#2E7D32', 'warning': '#82524D',
            'warning_bg': _nt_color('#FFDAD6'),
        }
    C = current_palette()
    STATUS_LABELS = {
        'CREATE_TARGET': 'CREATE', 'FILL_BLANK': 'BUILD',
        'SOURCE_LINK': 'LINK', 'MATCHING': 'MATCHING',
        'COMPONENTS_MATCH': 'MATCHING', 'REVIEW': 'REVIEW',
        'UPDATE_RECIPE': 'UPDATE',
        'EXISTS': 'EXISTS', 'MISSING': 'MISSING',
    }

    class GlyphComboBox(QtGui.QComboBox):
        """Styled dropdown with a painted chevron even under FontLab QSS."""
        def __init__(self):
            QtGui.QComboBox.__init__(self)
            shell.components.combo_popup(self,QtCore,QtGui,shell.ui_font_family)

        def showPopup(self):
            shell.components.prepare_combo_popup(self,QtCore,QtGui)
            QtGui.QComboBox.showPopup(self)
            shell.components.finish_combo_popup(self,QtCore,QtGui)

        def paintEvent(self, event):
            QtGui.QComboBox.paintEvent(self, event)
            painter = None
            try:
                painter = QtGui.QPainter(self)
                painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
                pen = QtGui.QPen(QtGui.QColor(C['muted']))
                pen.setWidth(2)
                painter.setPen(pen)
                cx = int(read_qt_value(self, 'width', 0)) - 15
                cy = int(read_qt_value(self, 'height', 0)) // 2
                painter.drawLine(cx - 4, cy - 2, cx, cy + 2)
                painter.drawLine(cx, cy + 2, cx + 4, cy - 2)
            except Exception:
                pass
            finally:
                if painter is not None:
                    try:
                        painter.end()
                    except Exception:
                        pass

    class GlyphStudioTab(QtGui.QWidget):
        def __init__(self, parent):
            QtGui.QWidget.__init__(self, parent)
            self.setObjectName('glyphStudioTab')
            self._fontlab = fontlab
            self._engine = None
            self._plan = None
            self._rows = []       # all real engine results, including completed rows
            self._shown_rows = [] # actionable/review rows visible in the workbench
            self._last_result = None
            self._busy = False
            self._updating = False
            self._callbacks = []  # PythonQt signal callback lifetimes
            self._mode = 'alternates'
            self._language = 'vi'
            self._family_pairs = []
            self._selected_by_mode = {'alternates': set(), 'base': set(), 'ligatures': set()}
            self._active_pair = None
            self._initial_choice = {'alternates': True, 'base': True, 'ligatures': True}
            self._applied_unsaved = False
            self._checked_targets = set()
            self._row_updating = False
            self._family_counts = {}
            self._tone_modes = ['auto']
            self._mark_inventory_suffixes = None
            self._make_ui()
            self.refresh_families()

        def refresh_theme_palette(self):
            C.update(current_palette())

        def _sync_header_height(self):
            # Use the shell object passed to create_tab(). PythonQt's
            # QWidget.parent getter is not consistently exported on FL8.
            # The Native GUI already measures/sets sidebar_brand's height.
            try:
                brand = getattr(shell, 'sidebar_brand', None)
                height = int(read_qt_value(brand, 'height', 0) or 0)
                if height >= 60 and int(read_qt_value(self._glyph_header, 'height', 0) or 0) != height:
                    self._glyph_header.setFixedHeight(height)
            except Exception:
                pass

        def showEvent(self, event):
            try:
                QtGui.QWidget.showEvent(self, event)
            except Exception:
                pass
            self._sync_header_height()
            self._reflow_toolbar()
            # In some FL8 layouts, sidebar_brand is sized only *after* the
            # first page show. Re-check once when Qt finishes this layout pass.
            try:
                QtCore.QTimer.singleShot(0, self._sync_header_height)
            except Exception:
                pass

        def resizeEvent(self, event):
            try:
                QtGui.QWidget.resizeEvent(self, event)
            except Exception:
                pass
            self._sync_header_height()
            self._reflow_toolbar()

        def _reflow_toolbar(self):
            if hasattr(self, '_shared_toolbar'):
                self._shared_toolbar.reflow(int(read_qt_value(self,'width',0))-2*shell.components.PAGE-16)

        def _connect(self, signal, callback):
            signal.connect(callback)
            self._callbacks.append((signal, callback))

        def _label(self, text='', name=None, wrap=False):
            label = _nt_new(QtGui.QLabel, text)
            if name:
                label.setObjectName(name)
            if wrap:
                label.setWordWrap(True)
            return label

        def _button(self, text, name, checkable=False):
            button = _nt_new(QtGui.QPushButton, text)
            button.setObjectName(name)
            if checkable:
                button.setCheckable(True)
            return button

        def _segment_button(self, number, title, width):
            """Full-text Qt button, with explicit width for FontLab PythonQt.

            Do not put QLabel/QHBoxLayout children inside QPushButton: PythonQt
            can shrink an empty-text button to the size of the numeral alone.
            """
            button = self._button(str(number) + '  ' + title, 'glyphSegment', True)
            _nt_ui(button, 'setToolTip', title)
            button.setFixedHeight(36)
            try:
                button.setAutoDefault(False)
            except Exception:
                pass
            return button

        def _system_symbol_font(self):
            """Use the same Windows system icon font the Kerning shell prefers."""
            import sys
            if sys.platform != 'win32':
                return ''
            family = str(getattr(shell, 'system_icon_font_family', '') or '')
            if family:
                return family
            try:
                available = read_qt_value(QtGui.QFontDatabase(), 'families', []) or []
                installed = {str(name).casefold(): str(name) for name in available}
                for desired in ('Segoe Fluent Icons', 'Segoe MDL2 Assets'):
                    if desired.casefold() in installed:
                        return installed[desired.casefold()]
            except Exception:
                pass
            return ''

        def _set_native_status_icon(self, state):
            """Windows Fluent/MDL2; macOS/other platforms use QStyle native icons."""
            icon_codes = {
                'idle': '\uE946',      # Info
                'pending': '\uE710',   # Add
                'review': '\uE7BA',    # Warning
                'complete': '\uE73E',  # Check Mark
                'applied': '\uE73E',
                'error': '\uE783',     # Error
            }
            family = self._system_symbol_font()
            if family:
                try:
                    self.banner_icon.setPixmap(QtGui.QPixmap())
                    self.banner_icon.setFont(shell.theme.native_font(QtGui, family, 18))
                    _nt_ui(self.banner_icon, 'setText', icon_codes.get(state, icon_codes['idle']))
                    return
                except Exception:
                    pass
            # QStyle.standardIcon respects the native macOS/Windows Qt style.
            styles = {
                'idle': 'SP_MessageBoxInformation',
                'pending': 'SP_DialogApplyButton',
                'review': 'SP_MessageBoxWarning',
                'complete': 'SP_DialogApplyButton',
                'applied': 'SP_DialogApplyButton',
                'error': 'SP_MessageBoxCritical',
            }
            try:
                style = read_qt_value(self, 'style', None)
                icon_enum = getattr(QtGui.QStyle, styles.get(state, 'SP_MessageBoxInformation'))
                icon = style.standardIcon(icon_enum)
                pixmap = icon.pixmap(QtCore.QSize(21, 21))
                if not pixmap.isNull():
                    _nt_ui(self.banner_icon, 'setText', '')
                    self.banner_icon.setPixmap(pixmap)
                    return
            except Exception:
                pass
            _nt_ui(self.banner_icon, 'setText', {
                'idle':'i', 'pending':'+', 'review':'!',
                'complete':'\u2713', 'applied':'\u2713', 'error':'!'
            }.get(state, 'i'))

        def _card(self, name='glyphCard'):
            widget = QtGui.QFrame()
            widget.setObjectName(name)
            return widget

        def _make_ui(self):
            self.setFont(shell.theme.native_font(QtGui, shell.ui_font_family, 12))
            self.setStyleSheet(shell.theme.ui_typography(shell.ui_font_family) + '''
                QWidget#glyphStudioTab, QWidget#glyphBodyInner {
                    background:%(background)s; color:%(text)s; }
                QScrollArea#glyphBodyScroll { background:%(background)s; border:0; }
                QFrame#glyphHeader { background:%(surface)s; border:0;
                    border-bottom:1px solid %(border)s; border-radius:0px; }
                QFrame#glyphCard, QFrame#glyphMetric, QFrame#glyphBanner {
                    background:%(surface)s; border:1px solid %(border)s;
                    border-radius:14px; }
                QFrame#glyphCardHeader { background:%(low)s; border:0;
                    border-bottom:1px solid %(border)s;
                    border-top-left-radius:13px; border-top-right-radius:13px;
                    border-bottom-left-radius:0; border-bottom-right-radius:0; }
                QFrame#glyphReportPanel { background:%(low)s; border:0;
                    border-top:1px solid %(border)s;
                    border-bottom-left-radius:13px; border-bottom-right-radius:13px; }
                QFrame#glyphSegmentGroup { background:%(medium)s;
                    border:1px solid %(border)s; border-radius:9px; }
                QLabel#glyphTitle { font-size:22px; font-weight:bold;
                    color:%(primary)s; background:transparent; }
                QLabel#glyphCardTitle { font-size:16px; font-weight:bold;
                    color:%(primary)s; background:transparent; }
                QLabel#glyphBody, QLabel#glyphReportText { font-size:12px;
                    color:%(muted)s; background:transparent; }
                QLabel#glyphEyebrow { font-size:11px; font-weight:normal;
                    color:%(muted)s; background:transparent; }
                QLabel#glyphMetricValue { font-size:15px; font-weight:bold;
                    color:%(text)s; background:transparent; }
                QLabel#glyphBannerTitle { font-size:14px; font-weight:bold;
                    color:%(text)s; background:transparent; }
                QFrame#glyphEmptyState { background:%(surface)s; border:0; }
                QLabel#glyphEmptyTitle { font-size:16px; font-weight:bold;
                    color:%(primary)s; background:transparent; }
                QLabel#glyphEmptyNote { font-size:12px; color:%(muted)s;
                    background:transparent; }
                QLabel#glyphMasterChip { padding:3px 8px; border-radius:6px; background:%(medium)s; color:%(text)s; font-size:11px; }
                QLabel#glyphStatus { padding:5px 9px; border-radius:10px;
                    background:%(medium)s; color:%(muted)s; font-size:11px; }
                QPushButton#glyphPrimary { background:%(primary)s; color:white;
                    padding:9px 14px; border:0; border-radius:8px;
                    font-weight:normal; }
                QPushButton#glyphPrimary:hover:!disabled { background:%(primary_dark)s; }
                QPushButton#glyphPrimary:pressed { background:%(on_container)s; }
                QPushButton#glyphPrimary:disabled { background:%(high)s; color:%(muted)s; }
                QPushButton#glyphSecondary, QPushButton#glyphTiny {
                    background:%(surface)s; color:%(primary)s;
                    border:1px solid %(border)s; border-radius:8px;
                    font-weight:normal; padding:8px 11px; }
                QPushButton#glyphTiny { padding:5px 9px; font-size:11px; }
                QPushButton#glyphSecondary:hover, QPushButton#glyphTiny:hover {
                    background:%(medium)s; }
                QPushButton#glyphSegment { background:transparent; color:%(text)s;
                    border:0; border-radius:9px; padding:0px 12px;
                    font-weight:normal; font-size:13px; text-align:center; }
                QPushButton#glyphSegment:checked { background:%(primary_dark)s;
                    color:white; font-weight:normal; }
                QPushButton#glyphSegment:hover:!checked { background:%(high)s; }
                QPushButton#glyphPill { background:%(surface)s; color:%(muted)s;
                    border:1px solid %(border)s; border-radius:13px;
                    padding:6px 10px; font-size:11px; font-weight:normal; }
                QPushButton#glyphPill:checked { background:%(primary_container)s;
                    color:%(on_container)s; border:1px solid %(primary)s; }
                QPushButton#glyphPill:disabled { color:%(muted)s; background:%(medium)s; }
                QComboBox#glyphCombo { background:%(surface)s; color:%(primary)s;
                    border:1px solid %(border)s; border-radius:9px;
                    padding:5px 34px 5px 12px; min-height:22px;
                    font-size:12px; font-weight:normal; }
                QComboBox#glyphCombo:hover { border:1px solid %(primary)s; }
                QComboBox#glyphCombo:disabled { color:%(muted)s;
                    background:%(low)s; border-color:%(border)s; }
                QComboBox#glyphCombo::drop-down { subcontrol-origin:padding;
                    subcontrol-position:top right; width:28px;
                    background:transparent; border:0; }
                QComboBox#glyphCombo::down-arrow { image:none; width:0px; height:0px; }
                /* Match Suffix with the adjacent All/Clear buttons. FontLab
                   can export min-height/padding differently through PythonQt. */
                QComboBox#glyphFamilyCombo {
                    background:%(surface)s; color:%(primary)s;
                    border:1px solid %(border)s; border-radius:10px;
                    padding:0px 36px 0px 13px;
                    font-size:12px; font-weight:normal; }
                QComboBox#glyphFamilyCombo:hover { border-color:%(primary)s; }
                QComboBox#glyphFamilyCombo:disabled {
                    color:%(muted)s; background:%(low)s; }
                QComboBox#glyphFamilyCombo::drop-down {
                    subcontrol-origin:padding; subcontrol-position:top right;
                    width:28px; border:0; background:transparent; }
                QComboBox#glyphFamilyCombo::down-arrow {
                    image:none; width:0px; height:0px; }
                QComboBox#glyphFamilyCombo QAbstractItemView {
                    background:%(surface)s; color:%(text)s;
                    selection-background-color:%(primary_container)s;
                    selection-color:%(on_container)s;
                    border:1px solid %(border)s; }
                QComboBox#glyphCombo QAbstractItemView { background:%(surface)s;
                    color:%(text)s; selection-background-color:%(primary_container)s;
                    selection-color:%(on_container)s; border:1px solid %(border)s; }
                QTreeWidget#glyphFamilyList, QTreeWidget#glyphTargetList {
                    font-size:14px; background:%(surface)s;
                    border:0; border-radius:0;
                    outline:none; alternate-background-color:%(low)s; }
                /* Tree item rules apply to EACH CELL, not the whole row.
                   A border here creates the broken grid seen in FontLab 8. */
                QTreeWidget#glyphFamilyList::item {
                    padding:0px 4px; min-height:40px; border:0px; }
                QTreeWidget#glyphFamilyList::item:hover {
                    background:%(low)s; }
                QTreeWidget#glyphTargetList::item { padding:0px 8px; min-height:40px; border-bottom:1px solid %(high)s; }
                QTreeWidget#glyphFamilyList::item:selected,
                QTreeWidget#glyphTargetList::item:selected {
                    background:%(primary_container)s; color:%(on_container)s; }
                QHeaderView::section { background:%(low)s; color:%(muted)s;
                    border:0; border-radius:0px; border-bottom:1px solid %(border)s;
                    font-size:11px; font-weight:600; padding:6px 8px; }
                QHeaderView::section:first { border-top-left-radius:0px;
                    border-bottom-left-radius:0px; }
                QHeaderView::section:last { border-top-right-radius:0px;
                    border-bottom-right-radius:0px; }
            ''' % C + shell.components.browse_row_rules('QTreeWidget#glyphFamilyList') + shell.theme.master_components({
                'otHeader':['glyphHeader'], 'otHeaderTitle':['glyphTitle'],
                'otCardTitle':['glyphCardTitle','glyphEmptyTitle'],
                'otSegments':['glyphSegmentGroup'], 'otSegment':['glyphSegment'],
                'otPanel':['glyphCard'], 'otSectionHead':['glyphCardHeader'],
                'otFooter':['glyphReportPanel'], 'otPrimary':['glyphPrimary'],
                'otSecondary':['glyphSecondary','glyphTiny'],
                'otFilter':['glyphPill'], 'otCombo':['glyphCombo','glyphFamilyCombo'],
            }))
            main = QtGui.QVBoxLayout(self)
            main.setContentsMargins(0, 0, 0, 0)
            main.setSpacing(0)

            # 72px header aligns with the shell's brand row. No duplicate
            # status/export controls in the top-right; reports live below.
            header = self._card('glyphHeader')
            header.setFixedHeight(72)  # resized to shell brand by _sync_header_height
            self._glyph_header = header
            header_row = QtGui.QHBoxLayout(header)
            header_row.setContentsMargins(20, 8, 20, 8)
            header_row.setSpacing(0)
            header_titles = QtGui.QVBoxLayout()
            header_titles.setSpacing(2)
            self.header_title = self._label(_nt_tr('Glyph Studio'), 'glyphTitle')
            header_titles.addWidget(self.header_title)
            self.intro = self._label(
                _nt_tr('Build accented alternates without auto-saving.'),
                'glyphBody', False)
            header_titles.addWidget(self.intro)
            header_row.addLayout(header_titles, 1)
            main.addWidget(header)

            body_scroll = QtGui.QScrollArea()
            try:
                body_scroll.setFrameShape(QtGui.QFrame.NoFrame)
            except Exception:
                pass
            body_scroll.setWidgetResizable(True)
            body_scroll.setObjectName('glyphBodyScroll')
            inner = QtGui.QWidget()
            inner.setObjectName('glyphBodyInner')
            content = QtGui.QVBoxLayout(inner)
            content.setContentsMargins(shell.components.PAGE, 12, shell.components.PAGE, 12)
            content.setSpacing(8)
            body_scroll.setWidget(inner)
            main.addWidget(body_scroll, 1)

            # One rounded segmented-control background around BOTH modes.
            modes = QtGui.QGridLayout()
            modes.setSpacing(8)
            self._toolbar_flow = modes
            segment_group = self._card('glyphSegmentGroup')
            segment_row = QtGui.QHBoxLayout(segment_group)
            segment_row.setContentsMargins(5, 5, 5, 5)
            segment_row.setSpacing(5)
            # Full button labels are painted by QPushButton itself.
            # Explicit widths stop FontLab's PythonQt layout from shrinking
            # either button to a tiny numeral-only control.
            self.alt_mode = self._segment_button('01', _nt_tr('Accented Alternates'), 234)
            self.base_mode = self._segment_button('02', _nt_tr('Base Diacritics'), 191)
            self.ligature_mode = self._segment_button('03', _nt_tr('Ligature Diacritics'), 200)
            self.alt_mode.setChecked(True)
            segment_row.addWidget(self.alt_mode)
            segment_row.addWidget(self.base_mode)
            segment_row.addWidget(self.ligature_mode)
            self._segment_group = segment_group
            shell.components.segment(segment_group, segment_row, (self.alt_mode,self.base_mode,self.ligature_mode), QtGui,shell.theme,shell.ui_font_family)
            language_row = QtGui.QHBoxLayout()
            language_row.setSpacing(6)
            self.language_buttons = []
            for code, label in FILTER_GROUPS:
                text = '%s (%d)' % (label, latin.repertoire_count(code))
                b = self._button(text, 'glyphPill', True)
                shell.components.language_filter_button(b, text, QtGui, shell.theme,
                                                        shell.ui_font_family, shell.theme_colors)
                b.setChecked(code == 'vi')
                _nt_ui(b, 'setToolTip', _nt_tr('Characters in this Latin repertoire; not a count of buildable recipes.'))
                language_row.addWidget(b)
                self.language_buttons.append(b)
            language_row.addStretch(1)
            content.addLayout(modes)

            # Metrics are from the LIVE Scan, never from the sample HTML rows.
            actions = QtGui.QWidget()
            self._toolbar_actions = actions
            metrics = QtGui.QHBoxLayout(actions)
            metrics.setContentsMargins(0,0,0,0)
            metrics.setSpacing(6)
            self.metric_values = {}
            for title, key in (('Families', 'families'),
                               ('Targets', 'total'),
                               ('Pending', 'pending'),
                               ('Review', 'review')):
                card = self._card('glyphMetric')
                v = QtGui.QHBoxLayout(card)
                v.setContentsMargins(9, 4, 9, 4)
                v.setSpacing(6)
                caption = self._label(_nt_tr(title), 'glyphEyebrow')
                v.addWidget(caption)
                number = self._label('-', 'glyphMetricValue')
                self.metric_values[key] = number
                v.addWidget(number)
                shell.components.metric(card,v,caption,number,shell.theme,QtGui,shell.ui_font_family)
                metrics.addWidget(card)
                if key in ('families','total'): card.hide()
            content.addLayout(language_row)

            # One guidance banner with Scan/Apply, rather than redundant controls.
            banner = self._card('glyphBanner')
            banner_row = QtGui.QHBoxLayout(banner)
            banner_row.setContentsMargins(12, 6, 12, 6)
            banner_row.setSpacing(11)
            self.banner_icon = self._label('', 'glyphBannerIcon')
            self.banner_icon.setFixedSize(28, 28)
            self.banner_icon.setAlignment(QtCore.Qt.AlignCenter)
            self.banner_icon.setStyleSheet(
                'QLabel#glyphBannerIcon {background:transparent;color:#5F3869;'
                'border:0;font-size:19px;font-weight:normal;}')
            _nt_ui(self.banner_icon, 'setToolTip', _nt_tr('Choose families and Scan to inspect recipes'))
            banner_row.addWidget(self.banner_icon)
            banner_left = QtGui.QVBoxLayout()
            banner_left.setSpacing(2)
            self.banner_title = self._label(_nt_tr('Choose a family to scan'), 'glyphBannerTitle', True)
            self.banner_note = self._label(_nt_tr('Font unchanged until Apply. No automatic Save.'), 'glyphBody', True)
            banner_left.addWidget(self.banner_title)
            banner_left.addWidget(self.banner_note)
            banner_row.addLayout(banner_left, 1)
            self.scan_button = self._button(_nt_tr('Scan font'), 'glyphPrimary')
            self.apply_button = self._button(_nt_tr('Apply'), 'glyphPrimary')
            self.apply_button.setEnabled(False)
            self.apply_button.hide()  # shown only after checking writable preview rows
            self.scan_button.setFixedHeight(36)
            shell.components.button_icon(self.scan_button, QtCore, QtGui, self._system_symbol_font(), "\uE895", "#FFFFFF")
            shell.components.fit_button(self.scan_button, QtGui, shell.theme, shell.ui_font_family, padding=48)
            shell.components.button_icon(self.apply_button, QtCore, QtGui, self._system_symbol_font(), "\uE8FB", "#FFFFFF")
            self._shared_toolbar = shell.components.Toolbar(modes,segment_group,self.scan_button,actions,QtCore)
            shell.components.banner(banner,banner_row,banner_left,self.banner_icon,self.banner_title,self.banner_note,shell.theme,QtGui,shell.ui_font_family)
            self._reflow_toolbar()
            self.horn_notice = self._label(_nt_tr('Prepare Ohorn/ohorn and Uhorn/uhorn with artwork and anchors in each target master before adding tone marks to them. Then Scan again.'), 'glyphBody', True)
            self.horn_notice.setStyleSheet(_nt_color('background:transparent;border:0;color:#514154;font-size:12px;'))
            banner_left.addWidget(self.horn_notice)
            self.horn_notice.hide()
            content.addWidget(banner)

            workbench = QtGui.QHBoxLayout()
            workbench.setSpacing(shell.components.WORKSPACE_GAP)
            left_column = QtGui.QVBoxLayout()
            left_column.setContentsMargins(0, 0, 0, 0)
            left_column.setSpacing(8)

            # Compact family selector: one line per family, as in the reference.
            # Internal data is still the exact base/alternate pair from FontLab.
            families_card = self._card()
            families_box = QtGui.QVBoxLayout(families_card)
            families_box.setContentsMargins(1, 1, 1, 1)  # Body paints the rounded bottom surface.
            families_box.setSpacing(0)
            families_head = self._card('glyphCardHeader')
            # Match Browse classes: title and selection actions above the full-width filter.
            self.family_title = shell.heading('Alternates',11)
            self.suffix = GlyphComboBox()
            self.suffix.setObjectName('glyphFamilyCombo')
            family_control_height = shell.components.ACTION
            combo_content = family_control_height - 2
            self.suffix.setStyleSheet(shell.theme.master_components({'otCombo':['glyphFamilyCombo']}) +
                'QComboBox#glyphFamilyCombo{border-radius:8px;padding:0px 27px 0px 8px;font-size:13px;min-height:%dpx;max-height:%dpx;}'%(combo_content,combo_content))
            self.suffix.ensurePolished()
            self.suffix.setMinimumWidth(0)
            self.suffix.setSizePolicy(QtGui.QSizePolicy.Expanding,QtGui.QSizePolicy.Fixed)
            self.suffix.setSizeAdjustPolicy(QtGui.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.suffix.setMinimumContentsLength(0)
            self.suffix.setFixedHeight(family_control_height)
            self.suffix.currentIndexChanged.connect(lambda *a: self.suffix.setToolTip(str(read_qt_value(self.suffix,'currentText',''))))
            _nt_ui(self.suffix, 'setToolTip', _nt_tr('Filter alternate suffixes or uppercase/lowercase'))
            self.all_button = self._button(_nt_tr('All'), 'glyphFamilyAction')
            self.clear_button = self._button(_nt_tr('Clear'), 'glyphFamilyAction')
            families_box.addWidget(families_head,0)
            shell.components.selector_header(families_head, self.family_title,
                (self.all_button,self.clear_button), self.suffix,
                QtCore, QtGui, shell.theme, shell.ui_font_family, shell.theme_colors)
            self.families = QtGui.QTreeWidget()
            self.families.setObjectName('glyphFamilyList')
            self.families.setColumnCount(5)
            _nt_ui(self.families, 'setHeaderLabels', ['', _nt_tr('Source'), '', _nt_tr('Alternate'), _nt_tr('Glyphs')])
            self.families.setHeaderHidden(True)
            self.families.setRootIsDecorated(False)
            self.families.setAlternatingRowColors(False)
            self.families.setMouseTracking(True)
            try:
                self.families.setFrameShape(QtGui.QFrame.NoFrame)
            except Exception:
                pass
            self.families.setMinimumHeight(100)
            self.families.setMaximumHeight(16777215)
            self.families.setIndentation(0)
            self.families.setUniformRowHeights(True)
            try:
                self.families.setSelectionBehavior(QtGui.QAbstractItemView.SelectRows)
            except Exception:
                pass
            # Native columns: checkbox | source | arrow | alternate | count.
            # Do not overlay QLabel badges on nonempty Qt item text: FontLab 8
            # can paint BOTH (duplicate numbers and extra cell boundaries).
            self._resize_columns(self.families, (28, 52, 24, 110, 56), (3,))
            family_body = QtGui.QWidget()
            shell.components.selector_surface(families_card, family_body, shell.theme_colors)
            family_body_layout = QtGui.QVBoxLayout(family_body)
            family_body_layout.setContentsMargins(8, 7, 8, 8)
            family_body_layout.setSpacing(0)
            family_body_layout.addWidget(self.families, 1)
            families_box.addWidget(family_body, 1)
            _nt_ui(self.families, 'setToolTip', _nt_tr('Click a row to choose one family. Tick boxes to scan multiple families.'))
            left_column.addWidget(families_card, 1)

            # Discover mark naming from the current font, not from a fixed .case list.
            options_card = self._card()
            options = QtGui.QVBoxLayout(options_card)
            options.setContentsMargins(12, 7, 12, 7)
            options.setSpacing(4)
            opt_head = QtGui.QHBoxLayout()
            opt_head.addWidget(self._label(_nt_tr('Engine Options'), 'glyphCardTitle'))
            opt_head.addStretch(1)
            options.addLayout(opt_head)
            marks_row = QtGui.QHBoxLayout()
            marks_row.setSpacing(9)
            marks_row.addWidget(self._label(_nt_tr('Diacritic Marks'), 'glyphBody'))
            self.tone = GlyphComboBox()
            self.tone.setMinimumWidth(166)
            self.tone.setFixedHeight(shell.components.ACTION)
            self.tone.setObjectName('glyphCombo')
            self.tone.setStyleSheet(shell.theme.master_components({'otCombo':['glyphCombo']}))
            _nt_ui(self.tone, 'addItem', _nt_tr('Available marks'))
            _nt_ui(self.tone, 'setToolTip', _nt_tr('Mark suffixes are detected in the active font. Scan again after adding marks.'))
            marks_row.addWidget(self.tone, 1)
            options.addLayout(marks_row)
            options.addWidget(self._label(
                _nt_tr('Prefer the selected mark suffix when available. Tick an Update row to rebuild an existing recipe. Glyphs without a recipe are protected.'),
                'glyphBody', True))
            self.all_masters = _nt_new(QtGui.QCheckBox, _nt_tr('All masters'))
            self.all_masters.setChecked(True)
            options.addWidget(self.all_masters)
            left_column.addWidget(options_card)
            left_pane = QtGui.QWidget()
            left_pane.setLayout(left_column)
            family_action_widths = shell.components.selector_action_widths(QtGui, shell.theme, shell.ui_font_family)
            left_pane.setMinimumWidth(155 + sum(family_action_widths) + 16 + 28)

            # Right: real recipe rows and a compact engine log.
            preview_card = self._card()
            preview_box = QtGui.QVBoxLayout(preview_card)
            preview_box.setContentsMargins(0, 0, 0, 0)
            preview_box.setSpacing(0)
            preview_head = self._card('glyphCardHeader')
            ph = QtGui.QHBoxLayout(preview_head)
            ph.setContentsMargins(12, 10, 12, 10)
            ph.setSpacing(7)
            heading_column = QtGui.QVBoxLayout()
            heading_column.setSpacing(4)
            heading_column.addWidget(self._label(_nt_tr('Recipe Preview'), 'glyphCardTitle'))
            self.preview_caption = self._label(_nt_tr('Run Scan to read recipes from the active FontLab font.'),
                                               'glyphBody', True)
            heading_column.addWidget(self.preview_caption)
            ph.addLayout(heading_column, 1)
            self.select_pending_button = self._button(_nt_tr('Select all pending'), 'glyphTiny')
            self.select_pending_button.setFixedHeight(shell.components.ACTION)
            self.select_pending_button.hide()
            ph.addWidget(self.select_pending_button)
            self.rows_badge = self._label(_nt_tr('0 rows'), 'glyphStatus')
            self.rows_badge.setSizePolicy(QtGui.QSizePolicy.Maximum, QtGui.QSizePolicy.Fixed)
            self.rows_badge.setFixedHeight(28)
            ph.addWidget(self.rows_badge, 0, QtCore.Qt.AlignVCenter)
            preview_box.addWidget(preview_head)
            self.master_strip = QtGui.QScrollArea()
            self.master_strip.setFrameShape(QtGui.QFrame.NoFrame)
            self.master_strip.setWidgetResizable(True)
            self.master_strip.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
            self.master_strip.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
            self.master_strip.setFixedHeight(48)
            self.master_strip.setSizePolicy(QtGui.QSizePolicy.Ignored, QtGui.QSizePolicy.Fixed)
            preview_box.addWidget(self.master_strip)
            self.master_strip.hide()
            self.table = QtGui.QTreeWidget()
            self.table.setObjectName('glyphTargetList')
            self.table.setColumnCount(5)
            _nt_ui(self.table, 'setHeaderLabels', [_nt_tr('Source'), _nt_tr('Alternate'), 'Recipe', _nt_tr('Status'), _nt_tr('Lang')])
            self.table.setRootIsDecorated(False)
            self.table.setAlternatingRowColors(True)
            self.table.setMinimumHeight(140)
            try:
                self.table.setSelectionMode(QtGui.QAbstractItemView.ExtendedSelection)
            except Exception:
                pass
            self._configure_recipe_columns(True)
            self.table.setColumnHidden(4, True)
            preview_box.addWidget(self.table, 1)
            # Completed glyphs are not busywork. When everything already
            # matches, show one clear status instead of 17 MATCHING rows.
            self.empty_state = self._card('glyphEmptyState')
            self.empty_state.setMinimumHeight(140)
            empty_layout = QtGui.QVBoxLayout(self.empty_state)
            empty_layout.setContentsMargins(22, 20, 22, 20)
            empty_layout.addStretch(1)
            self.empty_title = self._label(_nt_tr('All set'), 'glyphEmptyTitle', True)
            self.empty_title.setAlignment(QtCore.Qt.AlignCenter)
            empty_layout.addWidget(self.empty_title)
            self.empty_note = self._label(_nt_tr('No changes are needed for this selection.'),
                                           'glyphEmptyNote', True)
            self.empty_note.setAlignment(QtCore.Qt.AlignCenter)
            empty_layout.addWidget(self.empty_note)
            empty_layout.addSpacing(10)
            self.empty_action_button = self._button(_nt_tr('Select first family'), 'glyphPrimary')
            empty_layout.addWidget(self.empty_action_button, 0, QtCore.Qt.AlignHCenter)
            empty_layout.addStretch(1)
            self.empty_state.hide()
            preview_box.addWidget(self.empty_state, 1)
            # Compact report bar from latest HTML. The log is still collected,
            # but displayed on demand instead of taking workspace height.
            report_panel = self._card('glyphReportPanel')
            rp = QtGui.QHBoxLayout(report_panel)
            rp.setContentsMargins(12, 6, 12, 6)
            rp.setSpacing(8)
            self.font_status = self._label(
                _nt_tr('Preview only \u2014 no writes until you click Apply.'),
                'glyphReportText', True)
            rp.addWidget(self.font_status, 1)
            self.copy_glyph = self._button(_nt_tr('Copy Glyphtext'), 'glyphTiny')
            self.copy_fea = self._button(_nt_tr('Copy OpenType FEA'), 'glyphTiny')
            self.report_button = self._button(_nt_tr('Report'), 'glyphTiny')
            for widget, code in ((self.copy_glyph,'\uE8C8'), (self.copy_fea,'\uE8C8'), (self.report_button,'\uEBE8')):
                shell.components.button_icon(widget, QtCore, QtGui, self._system_symbol_font(), code, C['primary'])
                widget.setFixedHeight(shell.components.ACTION)
                shell.components.fit_button(widget, QtGui, shell.theme, shell.ui_font_family, pixels=13, padding=48)
            rp.addWidget(self.copy_glyph)
            rp.addWidget(self.report_button)
            rp.addWidget(self.apply_button)
            preview_box.addWidget(report_panel)
            # Keep the same log object and Scan/Apply behavior, without a
            # redundant always-visible engine-log panel.
            self.log_heading = self._label(_nt_tr('ENGINE PREVIEW  /  NO WRITES'), 'glyphEyebrow')
            self.log = QtGui.QPlainTextEdit()
            self.log.setFont(shell.theme.native_font(QtGui, shell.code_font_family, 12))
            self.log.setStyleSheet('font-family:"' + shell.code_font_family + '";font-size:12px;')
            self.log.setReadOnly(True)
            self.log.setPlainText(_nt_tr('Select a family, then Scan font.'))

            splitter = QtGui.QSplitter(QtCore.Qt.Horizontal)
            splitter.setChildrenCollapsible(False)
            splitter.setHandleWidth(shell.components.WORKSPACE_GAP)
            splitter.addWidget(left_pane)
            splitter.addWidget(preview_card)
            splitter.setStretchFactor(0, 4)
            splitter.setStretchFactor(1, 8)
            splitter.setSizes([330, 650])
            workbench.addWidget(splitter, 1)
            content.addLayout(workbench, 1)

            for (code, _label), button in zip(FILTER_GROUPS,
                                             self.language_buttons):
                self._connect(button.clicked, lambda *a, language=code:
                              self._guard(lambda: self.switch_language(language)))
            self._connect(self.alt_mode.clicked, lambda *a: self._guard(
                lambda: self.switch_mode('alternates')))
            self._connect(self.base_mode.clicked, lambda *a: self._guard(
                lambda: self.switch_mode('base')))
            self._connect(self.ligature_mode.clicked, lambda *a: self._guard(lambda: self.switch_mode('ligatures')))
            self._connect(self.suffix.currentIndexChanged, lambda *a: self._guard(self.populate_families))
            self._connect(self.families.itemChanged, lambda item, col:
                          self._guard(lambda: self.family_toggled(item, col)))
            self._connect(self.families.itemClicked, lambda item, col:
                          self._guard(lambda: self.family_clicked(item, col)))
            self._connect(self.all_button.clicked, lambda *a: self._guard(lambda: self.select_visible(True)))
            self._connect(self.clear_button.clicked, lambda *a: self._guard(lambda: self.select_visible(False)))
            self._connect(self.scan_button.clicked, lambda *a: self._guard(self.scan))
            self._connect(self.select_pending_button.clicked,
                          lambda *a: self._guard(self.select_pending))
            self._connect(self.table.itemChanged,
                          lambda item, col: self._guard(lambda: self.target_toggled(item, col)))
            self._connect(self.table.itemClicked,
                          lambda item, col: self._guard(lambda: self.target_clicked(item, col)))
            self._connect(self.apply_button.clicked, lambda *a: self._guard(self.apply))
            self._connect(self.copy_glyph.clicked, lambda *a: self._guard(self.copy_glyphtext))
            self._connect(self.copy_fea.clicked, lambda *a: self._guard(self.copy_fea_text))
            self._connect(self.report_button.clicked, lambda *a: self._guard(self.open_report))
            self._connect(self.empty_action_button.clicked,
                          lambda *a: self._guard(self.select_first_family))
            self._connect(self.all_masters.toggled, lambda *a: self.invalidate())
            self._connect(self.tone.currentIndexChanged, lambda *a: self.invalidate())
            self.copy_glyph.setEnabled(False)
            self.copy_fea.setEnabled(False)
            self._update_summary()
            self._scan_visual(True)

        def _configure_recipe_columns(self, is_alt):
            if is_alt:
                # Source includes the check indicator; Status is icon-only.
                # Reserve room for glyph names; the recipe takes the remainder.
                self._resize_columns(self.table, (158, 166, 0, 62, 0), (2,))
                return
            self._resize_columns(self.table, (84, 205, 0, 92, 0), (2,))
            # Keep recipe and target columns resizable for long glyph names.
            try:
                header = read_qt_value(self.table, 'header')
                for column in (0, 1, 2, 3):
                    try:
                        header.setResizeMode(column, QtGui.QHeaderView.Interactive)
                    except Exception:
                        header.setSectionResizeMode(column, QtGui.QHeaderView.Interactive)
                # Recipe absorbs the remaining space on initial layout and resize.
                try:
                    header.setResizeMode(2, QtGui.QHeaderView.Stretch)
                except Exception:
                    header.setSectionResizeMode(2, QtGui.QHeaderView.Stretch)
            except Exception:
                pass

        def _resize_columns(self, tree, sizes, stretch_columns=()):
            try:
                header = read_qt_value(tree, "header")
                header.setStretchLastSection(False)
                for col, width in enumerate(sizes):
                    if col in stretch_columns:
                        try:
                            header.setResizeMode(col, QtGui.QHeaderView.Stretch)
                        except Exception:
                            header.setSectionResizeMode(col, QtGui.QHeaderView.Stretch)
                    elif width:
                        try:
                            header.setResizeMode(col, QtGui.QHeaderView.Fixed)
                        except Exception:
                            try:
                                header.setSectionResizeMode(col, QtGui.QHeaderView.Fixed)
                            except Exception:
                                pass
                        tree.setColumnWidth(col, width)
            except Exception:
                pass

        def _guard(self, action):
            try:
                action()
            except Exception:
                error = traceback.format_exc()
                self.invalidate(clear_table=False)
                self._banner_indicator('error')
                _nt_ui(self.banner_title, 'setText', _nt_tr('Operation stopped. Open Report for details.'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Correct the issue and Scan again; other targets are not globally locked.'))
                _nt_ui(self.log_heading, 'setText', _nt_tr('ERROR DETAILS'))
                self.log.setPlainText(error[-10000:])
                print('NGHIATYPE GLYPH STUDIO:\n' + error)
                shell.record_event('Glyph Studio','Operation','Failed','Operation stopped',error)

        def engine(self):
            if self._engine is None:
                self._engine = load_engine()
            return self._engine

        def _banner_indicator(self, state):
            """Informative status marker; never a decorative star.

            This affects UI only and has no connection to the FontLab writer.
            """
            data = {
                'idle': ('i', _nt_color('#F5EBF2'), _nt_color('#5F3869'), 'Select a family, then Scan'),
                'pending': ('+', _nt_color('#FBD7FF'), _nt_color('#5F3869'), 'Glyphs are ready to create'),
                'review': ('!', _nt_color('#FFDAD6'), '#82524D', 'Existing glyph needs manual review'),
                'complete': ('\u2713', '#E5F1E6', '#2E7D32', 'Recipes verified; no changes needed'),
                'applied': ('\u2713', '#E5F1E6', '#2E7D32', 'Apply finished; readback reported'),
                'error': ('!', _nt_color('#FFDAD6'), '#BA1A1A', 'Operation stopped; open Report'),
            }
            _mark, bg, fg, tip = data.get(state, data['idle'])
            code = {"idle":"\uE946","pending":"\uE710","review":"\uE7BA","complete":"\uE73E","applied":"\uE73E","error":"\uE783"}.get(state,"\uE946")
            icon_ok = shell.components.label_icon(self.banner_icon, QtCore, QtGui, self._system_symbol_font(), code, fg, 20, _mark)
            _nt_ui(self.banner_icon, 'setToolTip', tip)
            self.banner_icon.setStyleSheet(
                'QLabel#glyphBannerIcon {background:transparent;color:%s;'
                'border:0;font-size:19px;font-weight:normal;}' % fg)
            if not icon_ok:
                self.banner_icon.setFont(shell.theme.native_font(QtGui,shell.ui_font_family,18))

        def _scan_visual(self, primary):
            # Scan remains the same primary control as OpenType; availability
            # is still controlled by the existing workflow.
            self.scan_button.setStyleSheet(shell.theme.master_components({"otPrimary": ["glyphPrimary"]}))

        def _empty_message(self, title, note, success=False, choose=False):
            # Differentiate no selection, not scanned, and verified completion.
            self.table.hide()
            self.empty_state.show()
            _nt_ui(self.empty_title, 'setText', title)
            self.empty_title.setStyleSheet(
                'color:#2E7D32;' if success else _nt_color('color:#5A3364;'))
            _nt_ui(self.empty_note, 'setText', note)
            self.empty_action_button.setVisible(bool(choose))

        def _show_master_chips(self, masters):
            names = tuple(str(m) for m in masters)
            if not names:
                self.master_strip.hide()
                return
            body = QtGui.QWidget()
            row = QtGui.QHBoxLayout(body)
            row.setContentsMargins(12, 3, 12, 3)
            row.setSpacing(5)
            # Bound widget count on large variable families; full names in tooltip/report.
            for name in names[:12]:
                chip = self._label(name, 'glyphMasterChip')
                chip.setWordWrap(False)
                chip.setFixedHeight(26)
                chip.setToolTip(name)
                row.addWidget(chip, 0, QtCore.Qt.AlignVCenter)
            if len(names) > 12:
                more = self._label(_nt_tr('%d more Masters') % (len(names)-12), 'glyphMasterChip')
                more.setFixedHeight(26)
                more.setToolTip('\n'.join(names[12:]))
                row.addWidget(more)
            row.addStretch(1)
            self.master_strip.setWidget(body)
            self.master_strip.setToolTip('\n'.join(names))
            self.master_strip.show()

        def _show_pre_scan_state(self):
            self._show_master_chips(())
            pairs = self.selected_pairs()
            chosen = len(pairs)
            self.horn_notice.setVisible(self._mode == 'base' and any(
                str(base).lower() in ('o', 'u', 'ohorn', 'uhorn') for base, _ in pairs))
            self._banner_indicator('idle')
            if not chosen:
                self._empty_message(
                    'No family selected',
                    'Tick a family on the left, then click Scan & Preview.',
                    choose=bool(self._visible_pairs()))
                _nt_ui(self.rows_badge, 'setText', _nt_tr('0 selected'))
                _nt_ui(self.preview_caption, 'setText', _nt_tr('No families selected yet'))
                _nt_ui(self.banner_title, 'setText', _nt_tr('Choose a family to scan'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Click a family row, or tick several checkboxes.'))
                summary = 'Tick a family on the left to inspect recipes.'
            else:
                self._empty_message(
                    'Ready to scan',
                    'Click Scan & Preview to check %d selected %s.' % (
                        chosen, 'family' if chosen == 1 else 'families'))
                _nt_ui(self.rows_badge, 'setText', _nt_tr('Not scanned'))
                _nt_ui(self.preview_caption, 'setText', 
                    _nt_tr('%d %s selected \u00b7 Scan to inspect recipes.') % (
                        chosen, 'family' if chosen == 1 else 'families'))
                _nt_ui(self.banner_title, 'setText', _nt_tr('%d %s selected') % (
                    chosen, 'family' if chosen == 1 else 'families'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Scan reads the font; it does not create glyphs.'))
                summary = 'Not scanned yet. No recipe status has been determined.'
            if self._applied_unsaved:
                summary += ' Previous Apply changes may still be unsaved.'
            _nt_ui(self.font_status, 'setText', summary)

        def select_first_family(self):
            # The HTML's "first pending" cannot be known before a real Scan.
            # Selecting an available family is honest and still saves a click.
            visible = self._visible_pairs()
            if not visible:
                return
            base, alt, _suffix = visible[0]
            self._selected_set().add((base, alt))
            self._active_pair = (base, alt)
            self.populate_families()

        def invalidate(self, clear_table=True):
            if self._updating or self._busy:
                return
            self._plan = None
            self._rows = []
            self._shown_rows = []
            self._family_counts = {}
            self._show_family_counts()
            self._scan_visual(True)
            self.apply_button.setEnabled(False)
            self.apply_button.hide()
            _nt_ui(self.apply_button, 'setText', _nt_tr('Apply'))
            self.select_pending_button.hide()
            self._checked_targets.clear()
            self.copy_fea.setEnabled(False)
            self.copy_glyph.setEnabled(False)
            self.table.clear()
            if clear_table:
                _nt_ui(self.log_heading, 'setText', _nt_tr('ENGINE PREVIEW  /  NO WRITES'))
            self._show_pre_scan_state()
            self._update_summary()

        def _selected_set(self):
            return self._selected_by_mode[self._mode]

        def _visible_pairs(self):
            # In Alternates mode the dropdown filters suffixes; in Base mode
            # it filters lettercase, just like the interactive HTML prototype.
            # The first entry always means 'All' in either mode.
            selection = str(read_qt_value(self.suffix, 'currentText', '') or '')
            if self._mode == 'base':
                selection = ('ALL','Uppercase','Lowercase')[max(0,min(2,int(read_qt_value(self.suffix, 'currentIndex',0) or 0)))]
            if int(read_qt_value(self.suffix, 'currentIndex', 0) or 0) == 0:
                selection = 'ALL'
            if self._mode == 'base':
                if selection == 'Uppercase':
                    return [(b, a, s) for b, a, s in self._family_pairs
                            if b.isupper()]
                if selection == 'Lowercase':
                    return [(b, a, s) for b, a, s in self._family_pairs
                            if b.islower()]
                return list(self._family_pairs)
            return [(b, a, s) for b, a, s in self._family_pairs
                    if selection == 'ALL' or s == selection]

        def selected_pairs(self):
            selected = self._selected_set()
            return [(b, a) for b, a, s in self._visible_pairs() if (b, a) in selected]

        def switch_language(self, language):
            if self._busy or self._mode == 'ligatures' or language not in dict(FILTER_GROUPS):
                return
            self._language = language
            for (code, _label), button in zip(FILTER_GROUPS,
                                             self.language_buttons):
                button.setChecked(code == language)
            self._selected_by_mode = {'alternates': set(), 'base': set(), 'ligatures': set()}
            self._initial_choice = {'alternates': True, 'base': True, 'ligatures': True}
            self.refresh_families()

        def switch_mode(self, mode):
            if self._busy or mode not in ('alternates', 'base', 'ligatures'):
                return
            self._mode = mode
            _nt_ui(self.header_title, 'setText', _nt_tr('Glyph Studio'))
            self.alt_mode.setChecked(mode == 'alternates')
            self.base_mode.setChecked(mode == 'base')
            self.ligature_mode.setChecked(mode == 'ligatures')
            for (code, _), button in zip(FILTER_GROUPS, self.language_buttons):
                button.setEnabled(mode != 'ligatures')
                button.setChecked(code == ('vi' if mode == 'ligatures' else self._language))
            is_alt = mode == 'alternates'
            self._configure_recipe_columns(is_alt or mode == 'ligatures')
            self._resize_columns(self.families, (28, 118 if mode == 'ligatures' else 52, 24, 110, 56), (3,))
            self.copy_fea.setEnabled(False)
            self.all_masters.setEnabled(True)
            self.tone.setEnabled(True)
            _nt_ui(self.family_title, 'setText', _nt_tr('Ligatures') if mode == 'ligatures' else _nt_tr('Alternates') if is_alt else _nt_tr('Base Letters'))
            _nt_ui(self.intro, 'setText', 
                _nt_tr('Build accented ligatures using existing anchors.') if mode == 'ligatures' else
                _nt_tr('Build accented alternates without auto-saving.')
                if is_alt else
                _nt_tr('Build missing base diacritics without auto-saving.'))
            self.refresh_families()

        def refresh_families(self):
            font = self._fontlab.CurrentFont()
            glyphs = read_qt_value(font, 'glyphs', ()) or () if font is not None else ()
            names = [str(read_qt_value(g, 'name', '') or '') for g in glyphs]
            self._refresh_mark_suffixes(names)
            if self._mode == 'alternates':
                pairs = discover_pairs(names, self._language)
            elif self._mode == 'ligatures':
                pairs = self.engine().ligature_families(names)
            else:
                supported = (('A', 'a', 'E', 'e', 'I', 'i', 'O', 'o', 'U', 'u', 'Y', 'y')
                             if self._language == 'vi' else
                             tuple(sorted(latin.bases(self._language))))
                pairs = [(b, 'Diacritics', '') for b in supported if b in names]
            self._family_pairs = pairs
            allowed = {(b, a) for b, a, _ in pairs}
            selected = self._selected_set()
            selected.intersection_update(allowed)
            if self._initial_choice[self._mode] and pairs:
                # Prefer the proven E family; never auto-select all families.
                preferred = next((p for p in pairs if p[0] == 'E'), pairs[0])
                selected.add((preferred[0], preferred[1]))
                self._active_pair = (preferred[0], preferred[1])
                self._initial_choice[self._mode] = False
            if self._active_pair not in allowed:
                self._active_pair = next(iter(selected), None)
            old_suffix = str(read_qt_value(self.suffix, 'currentText', '') or '')
            if self._mode == 'base':
                old_suffix = ('ALL','Uppercase','Lowercase')[max(0,min(2,int(read_qt_value(self.suffix, 'currentIndex',0) or 0)))]
            if int(read_qt_value(self.suffix, 'currentIndex', 0) or 0) == 0:
                old_suffix = 'ALL'
            suffixes = sorted({s for _, _, s in pairs if s})
            self._updating = True
            try:
                self.suffix.clear()
                _nt_ui(self.suffix, 'addItem', _nt_tr('All' if self._mode == 'base' else 'Suffix: ALL'))
                if self._mode != 'base':
                    for s in suffixes:
                        _nt_ui(self.suffix, 'addItem', s)
                    if old_suffix in suffixes:
                        self.suffix.setCurrentIndex(suffixes.index(old_suffix) + 1)
                    _nt_ui(self.suffix, 'setToolTip', _nt_tr('Filter families by alternate suffix'))
                else:
                    _nt_ui(self.suffix, 'addItem', _nt_tr('Uppercase'))
                    _nt_ui(self.suffix, 'addItem', _nt_tr('Lowercase'))
                    if old_suffix in ('Uppercase', 'Lowercase'):
                        self.suffix.setCurrentIndex(1 if old_suffix == 'Uppercase' else 2)
                    _nt_ui(self.suffix, 'setToolTip', _nt_tr('Filter base letters by uppercase or lowercase'))
                self.suffix.setEnabled(True)
            finally:
                self._updating = False
            self.populate_families()
            if not pairs:
                _nt_ui(self.banner_title, 'setText', _nt_tr('No matching families in the active FontLab font'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Open a font with base and alternate glyphs, then Scan again.'))
            elif self._mode == 'ligatures':
                _nt_ui(self.banner_title, 'setText', _nt_tr('Ligature Diacritics'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Select a vowel position. Marks follow the ligature anchors.'))
            elif self._mode == 'base':
                _nt_ui(self.banner_title, 'setText', _nt_tr('Base Diacritics: ready to scan'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Scan missing glyphs, select targets and Apply. No automatic Save.'))
            else:
                _nt_ui(self.banner_title, 'setText', _nt_tr('%d family pairs available') % len(pairs))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Select family/families, then Scan. Accented sources are optional.'))

        def _pair_from_family_item(self, item):
            # Source and alternate are separate native columns; do not parse
            # the visible arrow or combine the two names into one label.
            return (str(item.text(1)), str(item.text(3)))

        def populate_families(self):
            if self._updating:
                return
            self._updating = True
            try:
                self.families.clear()
                for base, alt, suffix in self._visible_pairs():
                    item = _nt_new(QtGui.QTreeWidgetItem, self.families)
                    _nt_ui(item, 'setText', 1, str(base))
                    _nt_ui(item, 'setText', 2, '\uE72A' if self._system_symbol_font() else '\u2192')
                    _nt_ui(item, 'setText', 3, str(alt))
                    count = self._family_counts.get((base, alt))
                    count_text = str(count) if count is not None else '\u2014'
                    _nt_ui(item, 'setText', 4, count_text)
                    for col in (1, 2, 3, 4):
                        item.setSizeHint(col, QtCore.QSize(0, shell.components.ROW))
                    ui_font = shell.theme.native_font(QtGui, shell.ui_font_family, shell.components.ROW_TEXT)
                    item.setFont(1, ui_font)
                    item.setFont(3, ui_font)
                    item.setFont(4, ui_font)
                    arrow_family = self._system_symbol_font() or shell.ui_font_family
                    item.setFont(2, shell.theme.native_font(QtGui, arrow_family, shell.components.ROW_TEXT))
                    item.setTextAlignment(2, QtCore.Qt.AlignCenter)
                    item.setTextAlignment(4, QtCore.Qt.AlignCenter)
                    _nt_ui(item, 'setToolTip', 1, '%s -> %s' % (base, alt))
                    _nt_ui(item, 'setToolTip', 3, '%s -> %s' % (base, alt))
                    _nt_ui(item, 'setToolTip', 4, (_nt_tr('%s recipe candidates') % count_text)
                                    if count is not None else _nt_tr('Run Scan to count candidates'))
                    try:
                        item.setForeground(2, QtGui.QBrush(QtGui.QColor(C['primary_dark'])))
                        item.setForeground(4, QtGui.QBrush(QtGui.QColor(C['primary_dark'])))
                    except Exception:
                        pass
                    item.setFlags(read_qt_value(item, 'flags', 0) |
                                  QtCore.Qt.ItemIsUserCheckable |
                                  QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled)
                    item.setCheckState(0, QtCore.Qt.Checked if
                                       (base, alt) in self._selected_set() else QtCore.Qt.Unchecked)
                    shell.components.install_browse_count(self.families, item, 4, count_text,
                        QtCore, QtGui, shell.ui_font_family)
                    if (base, alt) == self._active_pair:
                        self.families.setCurrentItem(item)
            finally:
                self._updating = False
            self.invalidate()
            self._update_summary()

        def family_clicked(self, item, column):
            """Click a family name to choose it; checkbox enables multi-family.

            Qt calls itemChanged when a checkbox toggles, and itemClicked
            afterwards. Ignore column zero here so multi-selection is not
            accidentally discarded by the later click signal.
            """
            if self._updating or self._busy or item is None:
                return
            pair = self._pair_from_family_item(item)
            self._active_pair = pair
            if column == 0:
                return  # handled by family_toggled(): checkbox multi-selection
            if self._selected_set() != {pair}:
                self._selected_set().clear()
                self._selected_set().add(pair)
                self.populate_families()  # redraw checks, invalidate old preview
            _nt_ui(self.banner_title, 'setText', _nt_tr('Selected %s  \u2192  %s') % pair)
            _nt_ui(self.banner_note, 'setText', _nt_tr('Click Scan font to inspect this family; tick boxes to add more.'))
            _nt_ui(self.preview_caption, 'setToolTip', _nt_tr('Click family name for one family, or tick boxes for several.'))

        def family_toggled(self, item, column):
            if self._updating or column != 0 or item is None:
                return
            pair = self._pair_from_family_item(item)
            if item.checkState(0) == QtCore.Qt.Checked:
                self._selected_set().add(pair)
            else:
                self._selected_set().discard(pair)
            self._active_pair = pair
            self.invalidate()
            if self.selected_pairs():
                _nt_ui(self.banner_title, 'setText', _nt_tr('%d family/families selected') % len(self.selected_pairs()))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Scan to inspect these families. No glyphs are changed by Scan.'))
            else:
                _nt_ui(self.banner_title, 'setText', _nt_tr('No families checked'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Click a family row or tick its checkbox, then Scan.'))

        def select_visible(self, select):
            for base, alt, _ in self._visible_pairs():
                pair = (base, alt)
                if select:
                    self._selected_set().add(pair)
                else:
                    self._selected_set().discard(pair)
            self.populate_families()

        def _update_summary(self):
            selected_count = len(self.selected_pairs())
            _nt_ui(self.metric_values['families'], 'setText', str(selected_count))
            _nt_ui(self.metric_values['total'], 'setText', str(len(self._rows)) if self._rows else '-')
            _nt_ui(self.metric_values['pending'], 'setText', 
                str(self._plan.get('eligible', 0)) if self._plan else '-')
            _nt_ui(self.metric_values['review'], 'setText', str(sum(
                r.get('status') == 'REVIEW' for r in self._rows)) if self._rows else '-')

        def _refresh_mark_suffixes(self, names):
            suffixes = tuple(self.engine().discover_mark_suffixes(names))
            if suffixes == self._mark_inventory_suffixes:
                return
            old_mode = self.options()['tone_style']
            modes = ['auto']
            for suffix in suffixes:
                modes.extend(('suffix_upper:' + suffix, 'suffix_all:' + suffix))
            old_block = self.tone.blockSignals(True)
            try:
                self.tone.clear()
                _nt_ui(self.tone, 'addItem', _nt_tr('Available marks'))
                for suffix in suffixes:
                    _nt_ui(self.tone, 'addItem', _nt_tr('%s for uppercase') % suffix)
                    _nt_ui(self.tone, 'addItem', _nt_tr('%s for all') % suffix)
                self._tone_modes = modes
                self.tone.setCurrentIndex(modes.index(old_mode) if old_mode in modes else 0)
                self._mark_inventory_suffixes = suffixes
            finally:
                self.tone.blockSignals(bool(old_block))

        def options(self):
            index = int(read_qt_value(self.tone, 'currentIndex', 0) or 0)
            tone_style = self._tone_modes[min(max(index, 0), len(self._tone_modes) - 1)]
            return {
                'allow_source_link': False,
                'create_sources': False,
                'language': 'vi' if self._mode == 'ligatures' else self._language,
                'all_masters': read_qt_checked(self.all_masters),
                'auto_horn': True,
                'tone_style': tone_style,
            }

        def _writable_statuses(self):
            return ('CREATE_TARGET', 'FILL_BLANK', 'UPDATE_RECIPE')

        def _set_language_tags(self, item, row):
            tags = tuple(row.get('language_tags', ()) or ())
            shell.components.inline_language_tags(self.table, item, 1, str(row.get('target', '')), tags, QtCore, QtGui, {'onSurface': C['text'], 'primaryContainer': C['primary_container'], 'onPrimaryContainer': C['on_container']}, shell.ui_font_family)

        def _render_rows(self, rows, suffix=None):
            """Show only rows needing work; full results remain in Report.

            Matched/completed rows never get checkboxes and do not clutter
            the workbench. This view is deliberately distinct from engine
            status/readback; no statuses are modified or treated as writable.
            """
            self._row_updating = True
            try:
                self.table.clear()
                self._rows = list(rows)
                complete = sum(r.get('status') in ('MATCHING', 'COMPONENTS_MATCH')
                               for r in self._rows)
                self._shown_rows = [r for r in self._rows
                                    if r.get('status') not in ('MATCHING', 'COMPONENTS_MATCH')]
                self._checked_targets.clear()
                for row in self._shown_rows:
                    item = _nt_new(QtGui.QTreeWidgetItem, self.table)
                    for column in (0, 1, 2, 3, 4):
                        item.setFont(column, shell.theme.native_font(QtGui, shell.ui_font_family, shell.components.ROW_TEXT))
                        item.setSizeHint(column, QtCore.QSize(0, shell.components.ROW))
                    proposal = str(row.get('proposal', '') or '')
                    per_master = row.get('proposals', {})
                    if isinstance(per_master, dict) and len(set(per_master.values())) > 1:
                        proposal = ' | '.join('%s: %s' % (m, p)
                                              for m, p in per_master.items())
                    values = (row.get('source', ''), row.get('target', ''),
                              proposal, STATUS_LABELS.get(row.get('status', ''), row.get('status', '')))
                    for col, v in enumerate(values):
                        _nt_ui(item, 'setText', col, str(v))
                    for col in (0, 1, 2):
                        _nt_ui(item, 'setToolTip', col, str(values[col]))
                    self._set_language_tags(item, row)
                    reason = str(row.get('reason', '') or '')
                    if row.get('status') == 'REVIEW':
                        _nt_ui(item, 'setText', 3, _nt_tr('REVIEW'))
                        _nt_ui(item, 'setToolTip', 3, _nt_tr('%s\nExisting recipe: %s\nProposed: %s') % (
                            reason or 'Existing target needs manual review',
                            row.get('old', '') or '(none)', proposal or '(none)'))
                    elif row.get('status') == 'UPDATE_RECIPE':
                        details = '\n'.join('%s: %s → %s' % (m, d.get('old', ''), d.get('recipe', ''))
                                            for m, d in row.get('layers', {}).items()
                                            if d.get('status') == 'UPDATE_RECIPE')
                        _nt_ui(item, 'setToolTip', 3, _nt_tr('Tick this row to update its mark recipe.') + '\n' + details)
                    else:
                        _nt_ui(item, 'setToolTip', 3, reason or str(values[3]))
                    # Keep the engine status and explanation, but render a system icon.
                    status_label = str(values[3]).replace('_', ' ').title()
                    item.setData(3, QtCore.Qt.UserRole, status_label)
                    try: item.setData(3, QtCore.Qt.AccessibleTextRole, status_label)
                    except Exception: pass
                    _nt_ui(item, 'setToolTip', 3, _nt_tr(status_label.upper()) + '\n' + str(item.toolTip(3)))
                    icon, tone, fallback = shell.components.preview_status_icon(
                        QtCore, QtGui, shell.system_icon_font_family,
                        'link' if row.get('status') == 'UPDATE_RECIPE' else status_label, shell.theme_colors)
                    if not read_qt_value(icon, 'isNull', True):
                        item.setIcon(3, icon); _nt_ui(item, 'setText', 3, '')
                    else:
                        _nt_ui(item, 'setText', 3, fallback); item.setForeground(3, QtGui.QBrush(QtGui.QColor(tone)))
                    if row.get('status') in self._writable_statuses():
                        item.setFlags(read_qt_value(item, 'flags', 0) |
                                      QtCore.Qt.ItemIsUserCheckable |
                                      QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled)
                        item.setCheckState(0, QtCore.Qt.Unchecked)
                if not self._shown_rows:
                    self.table.hide()
                    if self._rows and complete == len(self._rows):
                        self._empty_message(
                            'All set - %d/%d recipes match' % (complete, len(self._rows)),
                            'No changes needed. Choose another family to continue.',
                            success=True)
                    elif not self._rows:
                        self._empty_message(
                            'No recipe candidates found',
                            'Try another base or language group.')
                    else:
                        self._empty_message(
                            'Nothing ready to build',
                            'Inspect the REVIEW entries in the Report.')
                else:
                    self.empty_state.hide()
                    self.table.show()
                _nt_ui(self.rows_badge, 'setText', _nt_tr('%d to inspect') % len(self._shown_rows)
                                        if self._shown_rows else
                                        (_nt_tr('%d complete') % complete if complete else _nt_tr('0 rows')))
                self.copy_glyph.setEnabled(bool(self._rows))
                self.copy_fea.setEnabled(bool(self._rows) and self._mode == 'alternates')
                self.select_pending_button.setVisible(
                    bool(self._plan and any(r.get('status') in ('CREATE_TARGET', 'FILL_BLANK')
                                            for r in self._shown_rows)))
            finally:
                self._row_updating = False
            self._update_apply_action()
            self._update_summary()

        def target_toggled(self, item, column):
            if self._row_updating or column != 0 or self._plan is None:
                return
            idx = self.table.indexOfTopLevelItem(item)
            if idx < 0 or idx >= len(self._shown_rows):
                return
            row = self._shown_rows[idx]
            if row['status'] not in self._writable_statuses():
                return
            name = str(row['target'])
            if item.checkState(0) == QtCore.Qt.Checked:
                self._checked_targets.add(name)
            else:
                self._checked_targets.discard(name)
            self._update_apply_action()

        def target_clicked(self, item, column):
            """Click a target row to tick it; Qt checkbox clicks work normally."""
            if self._row_updating or self._busy or self._plan is None or item is None:
                return
            idx = self.table.indexOfTopLevelItem(item)
            if idx < 0 or idx >= len(self._shown_rows):
                return
            row = self._shown_rows[idx]
            if row.get('status') not in self._writable_statuses():
                status = row.get('status', '')
                if status in ('MATCHING', 'COMPONENTS_MATCH'):
                    _nt_ui(self.banner_title, 'setText', _nt_tr('%s already matches its recipe') % row.get('target', 'Glyph'))
                    _nt_ui(self.banner_note, 'setText', _nt_tr('No rebuild needed. Select a target marked CREATE or BUILD.'))
                else:
                    self._banner_indicator('review')
                    _nt_ui(self.banner_title, 'setText', _nt_tr('%s needs review') % row.get('target', 'Glyph'))
                    _nt_ui(self.banner_note, 'setText', _nt_tr('%s \u00b7 Existing: %s \u00b7 Proposed: %s') % (
                        row.get('reason', '') or 'Existing target preserved',
                        row.get('old', '') or '(none)',
                        row.get('proposal', '') or '(none)'))
                return
            if row.get('status') == 'UPDATE_RECIPE':
                # Existing recipes require an explicit checkbox, not a row click.
                self._banner_indicator('pending')
                _nt_ui(self.banner_title, 'setText', _nt_tr('%s: recipe update') % row.get('target', 'Glyph'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Existing: %s · Proposed: %s. Tick the checkbox to update.') % (
                    row.get('old', '') or '(none)', row.get('proposal', '') or '(none)'))
                return
            if column == 0:
                return  # native checkbox click already sent itemChanged
            item.setCheckState(0, (QtCore.Qt.Unchecked if item.checkState(0) == QtCore.Qt.Checked
                                   else QtCore.Qt.Checked))
            # Idempotent with itemChanged, including unusual FL8 signal dispatch.
            self.target_toggled(item, 0)

        def select_pending(self):
            if not self._plan:
                return
            writable = {'CREATE_TARGET', 'FILL_BLANK'}
            self._row_updating = True
            try:
                for idx, row in enumerate(self._shown_rows):
                    if row['status'] in writable:
                        item = self.table.topLevelItem(idx)
                        if item is not None:
                            item.setCheckState(0, QtCore.Qt.Checked)
                        self._checked_targets.add(str(row['target']))
            finally:
                self._row_updating = False
            self._update_apply_action()

        def _update_apply_action(self):
            count = len(self._checked_targets) if self._plan else 0
            self.apply_button.setEnabled(bool(count))
            self.apply_button.setVisible(bool(count))
            _nt_ui(self.apply_button, 'setText', _nt_tr('Apply %d') % count if count else _nt_tr('Apply'))
            if self._plan and any(r.get('status') == 'UPDATE_RECIPE' for r in self._rows):
                _nt_ui(self.banner_note, 'setText', _nt_tr('%d selected. Tick Update rows individually to change existing recipes.') % count)
            elif self._plan and self._plan.get('eligible', 0):
                _nt_ui(self.banner_note, 'setText', 
                    _nt_tr('%d of %d pending targets selected. Check rows or choose Select pending.') %
                    (count, self._plan['eligible']))

        def scan(self):
            if self._busy:
                return
            # Scan also refreshes the list of actual glyph families.
            self.refresh_families()
            families = self.selected_pairs()
            if not families:
                self._show_pre_scan_state()
                return
            if self._mode == 'ligatures':
                plan = validate_preview(self.engine().gui_preview_ligatures(families, **self.options()))
            elif self._mode == 'base':
                plan = validate_preview(self.engine().gui_preview_base(
                    families, **self.options()))
            else:
                plan = validate_preview(self.engine().gui_preview(
                    families, **self.options()))
            self._plan = plan
            self._scan_visual(False)
            rows = list(plan['rows'])
            self._family_counts = {}
            for row in rows:
                pair = (row.get('base'), row.get('alt'))
                self._family_counts[pair] = self._family_counts.get(pair, 0) + 1
            self._render_rows(rows)
            self._show_family_counts()
            pending = int(plan['eligible'])
            review = sum(r.get('status') == 'REVIEW' for r in rows)
            matched = sum(r.get('status') in ('MATCHING', 'COMPONENTS_MATCH') for r in rows)
            updates = sum(r.get('status') == 'UPDATE_RECIPE' for r in rows)
            if updates:
                self._banner_indicator('pending')
                _nt_ui(self.banner_title, 'setText', _nt_tr('%d recipe updates available · %d new/build · %d review') % (updates, pending - updates, review))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Tick Update rows individually. Existing glyphs are unchanged until Apply.'))
            elif pending:
                self._banner_indicator('pending')
                _nt_ui(self.banner_title, 'setText', 
                    _nt_tr('%d pending targets ready to build (%d review)') %
                    (pending, review))
                _nt_ui(self.banner_note, 'setText', 
                    _nt_tr('%d already complete. Select targets below; Apply appears when needed.') % matched)
            elif rows and matched == len(rows):
                self._banner_indicator('complete')
                _nt_ui(self.banner_title, 'setText', 
                    _nt_tr('All set - %d/%d target recipes match') % (matched, len(rows)))
                _nt_ui(self.banner_note, 'setText', 
                    _nt_tr('All selected recipes match. Nothing to Apply; try another family.'))
            elif review:
                self._banner_indicator('review')
                flagged = [r for r in rows if r.get('status') == 'REVIEW']
                if len(flagged) == 1:
                    issue = flagged[0]
                    _nt_ui(self.banner_title, 'setText', _nt_tr('%s needs review - existing glyph preserved') %
                                              issue.get('target', 'One glyph'))
                    _nt_ui(self.banner_note, 'setText', 
                        _nt_tr('Existing glyph preserved. Select its REVIEW row or open Report for details.'))
                    _nt_ui(self.banner_note, 'setToolTip', _nt_tr('%s \u00b7 Existing: %s \u00b7 Proposed: %s') % (
                        issue.get('reason', '') or 'Recipe differs',
                        issue.get('old', '') or '(none)',
                        issue.get('proposal', '') or '(none)'))
                else:
                    _nt_ui(self.banner_title, 'setText', _nt_tr('%d glyphs need review') % review)
                    _nt_ui(self.banner_note, 'setText', 
                        _nt_tr('Existing glyphs were preserved. Click a REVIEW row to see why.'))
            else:
                self._banner_indicator('idle')
                _nt_ui(self.banner_title, 'setText', _nt_tr('No glyphs to build'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('No changes required for this selection.'))
            _nt_ui(self.preview_caption, 'setText', _nt_tr('%d %s  \u00b7  %d already complete%s') % (
                len(families), 'family' if len(families) == 1 else 'families', matched,
                ('  \u00b7  ' + _nt_tr('Masters: %d') % len(plan.get('masters', ())))
                if plan.get('masters') else ''))
            self._show_master_chips(plan.get('masters', ()))
            if self._applied_unsaved:
                _nt_ui(self.font_status, 'setText', 
                    _nt_tr('Earlier Glyph Studio Apply changed the font (unsaved). This Scan made no changes.'))
            elif rows and matched == len(rows):
                _nt_ui(self.font_status, 'setText', _nt_tr('All recipes already match. No writes needed.'))
            else:
                _nt_ui(self.font_status, 'setText', _nt_tr('Read-only Scan - no font changes.'))
            _nt_ui(self.log_heading, 'setText', _nt_tr('ENGINE PREVIEW  /  NO WRITES'))
            self.log.setPlainText('\n'.join('%s | %s | %s' % (
                r.get('target', ''), r.get('status', ''), r.get('reason', '') or r.get('proposal', ''))
                for r in rows) or 'No candidate targets.')
            shell.record_event('Glyph Studio','Scan','Review' if review else 'Completed','%d targets; %d pending; %d review'%(len(rows),pending,review),read_qt_value(self.log,'toPlainText',''))

        def _show_family_counts(self):
            # Update the count column without rebuilding the tree (which
            # would invalidate the freshly prepared engine Scan).
            try:
                for index in range(int(read_qt_value(self.families, 'topLevelItemCount', 0) or 0)):
                    item = self.families.topLevelItem(index)
                    pair = self._pair_from_family_item(item)
                    count = self._family_counts.get(pair)
                    value = str(count) if count is not None else '\u2014'
                    shell.components.install_browse_count(self.families, item, 4, value,
                        QtCore, QtGui, shell.ui_font_family)
                    _nt_ui(item, 'setToolTip', 4, (_nt_tr('%s recipe candidates') % value)
                                    if count is not None else _nt_tr('Run Scan to count candidates'))
            except Exception:
                pass

        def _confirm_apply(self, n, families, masters):
            question = 'Apply %d selected %s targets for %d families?\n\n%s\n\n' % (
                n, 'ligature' if self._mode == 'ligatures' else 'alternate' if self._mode == 'alternates' else 'base diacritic',
                len(families), 'Masters: ' + ', '.join(str(m) for m in masters))
            question += 'FontLab document will change in memory. No automatic Save.'
            updates = [r for r in self._rows if r.get('status') == 'UPDATE_RECIPE' and r.get('target') in self._checked_targets]
            if updates:
                question += '\n\n' + _nt_tr('%d existing glyph recipes will be rebuilt with Auto Layer on. Existing layer artwork may be replaced. Check mark placement after Apply.') % len(updates)
            box = QtGui.QMessageBox
            choice = box.question(self, _nt_tr('Apply selected glyph recipes?'), question,
                                  box.Yes | box.No, box.No)
            return choice == box.Yes

        def _show_applied_rows(self, target_names, done_count, total_count):
            # The engine returned readback PASS for the chosen rows. Present
            # those as DONE without implying that other families are complete.
            done_rows = [r for r in self._rows if r.get('target') in target_names]
            self._row_updating = True
            try:
                self.table.clear()
                self._shown_rows = []  # DONE rows are not further editable.
                self.empty_state.hide()
                self.table.show()
                for row in done_rows:
                    item = _nt_new(QtGui.QTreeWidgetItem, self.table)
                    for column in (0, 1, 2, 3, 4):
                        item.setFont(column, shell.theme.native_font(QtGui, shell.ui_font_family, shell.components.ROW_TEXT))
                        item.setSizeHint(column, QtCore.QSize(0, shell.components.ROW))
                    proposal = str(row.get('proposal', '') or '')
                    for col, value_text in enumerate((
                            row.get('source', ''), row.get('target', ''), proposal,
                            'DONE')):
                        _nt_ui(item, 'setText', col, str(value_text))
                    self._set_language_tags(item, row)
                    _nt_ui(item, 'setToolTip', 3, _nt_tr('Done \u2014 Engine readback verified during Apply. '
                                       'Run Scan again for current font status.'))
                    item.setData(3, QtCore.Qt.UserRole, 'Done')
                    try: item.setData(3, QtCore.Qt.AccessibleTextRole, 'Done')
                    except Exception: pass
                    icon, tone, fallback = shell.components.preview_status_icon(
                        QtCore, QtGui, shell.system_icon_font_family, 'Done', shell.theme_colors)
                    if not read_qt_value(icon, 'isNull', True):
                        item.setIcon(3, icon); _nt_ui(item, 'setText', 3, '')
                    else:
                        _nt_ui(item, 'setText', 3, fallback); item.setForeground(3, QtGui.QBrush(QtGui.QColor(tone)))
                _nt_ui(self.preview_caption, 'setText', 
                    _nt_tr('Apply verified %s/%s selected targets \u00b7 Scan again to check all recipes.') % (
                        done_count, total_count))
                _nt_ui(self.rows_badge, 'setText', _nt_tr('%s applied') % done_count)
            finally:
                self._row_updating = False

        def apply(self):
            if self._busy:
                return
            plan = self._plan
            if not plan:
                _nt_ui(self.banner_title, 'setText', _nt_tr('Scan again before Apply'))
                return
            if self.selected_pairs() != list(plan.get('families', [])):
                self.invalidate()
                _nt_ui(self.banner_title, 'setText', _nt_tr('Family selection changed. Scan again.'))
                return
            for key, current in self.options().items():
                if key in plan and plan[key] != current:
                    self.invalidate()
                    _nt_ui(self.banner_title, 'setText', _nt_tr('Options changed. Scan again.'))
                    return
            if not self._checked_targets:
                _nt_ui(self.banner_title, 'setText', _nt_tr('Select pending targets from the preview table'))
                return
            chosen = set(self._checked_targets)
            if not self._confirm_apply(len(chosen), plan['families'], plan.get('masters', ())):
                return
            self._busy = True
            self.apply_button.setEnabled(False)
            self._plan = None
            try:
                result = self.engine().gui_apply(plan, selected_targets=chosen)
                if not isinstance(result, dict):
                    raise RuntimeError('Engine gui_apply did not return a result dictionary')
                self._last_result = result
                _nt_ui(self.log_heading, 'setText', _nt_tr('ENGINE WRITE LOG'))
                self.log.setPlainText(str(result.get('log', '')))
                count = result.get('partial', '?')
                total = result.get('expected', '?')
                if result.get('changed') or result.get('ok') is not True:
                    # Even an early failed write may have mutated the document.
                    self._applied_unsaved = True
                    _nt_ui(self.font_status, 'setText', _nt_tr('Check font state (unsaved)'))
                if result.get('ok') is True and result.get('changed'):
                    _nt_ui(self.font_status, 'setText', _nt_tr('Font modified (unsaved)'))
                if result.get('ok') is True:
                    self._banner_indicator('applied')
                    _nt_ui(self.banner_title, 'setText', _nt_tr('Engine readback PASS %s/%s targets') % (count, total))
                    _nt_ui(self.banner_note, 'setText', _nt_tr('Review diacritic placement in FontLab before manually saving.'))
                    if count == total:
                        self._show_applied_rows(chosen, count, total)
                        _nt_ui(self.banner_title, 'setText', _nt_tr('Applied and verified %s/%s targets') % (
                            count, total))
                        _nt_ui(self.banner_note, 'setText', 
                            _nt_tr('DONE shows this Apply result. Scan again to check remaining recipes; '
                            'review mark placement before saving.'))
                else:
                    self._banner_indicator('review')
                    _nt_ui(self.banner_title, 'setText', _nt_tr('Partial apply: %s/%s targets') % (count, total))
                    _nt_ui(self.banner_note, 'setText', _nt_tr('Some glyphs may already exist. Scan again to resume remaining targets.'))
                    # The original preview is stale after a partial native write.
                    # Never show clickable rows from that old plan.
                    self._shown_rows = []
                    self.table.clear()
                    self._empty_message(
                        'Partial Apply - %s/%s verified' % (count, total),
                        'Scan again to inspect the remaining glyphs. Open Report for details.')
                    _nt_ui(self.preview_caption, 'setText', _nt_tr('The font may have changed; fresh Scan required.'))
                    _nt_ui(self.rows_badge, 'setText', _nt_tr('%s/%s verified') % (count, total))
                _nt_ui(self.apply_button, 'setText', _nt_tr('Apply'))
                shell.record_event('Glyph Studio','Apply','Verified' if result.get('ok') is True else 'Review','%s/%s verified'%(count,total),result.get('log',''))
            finally:
                self._busy = False
                refreshed, errors = request_font_window_refresh(self._fontlab, QtGui)
                self.log.appendPlainText('\nFont Window refresh: %s%s' % (
                    'requested' if refreshed else 'not confirmed',
                    (' | ' + errors) if errors else ''))
                self.apply_button.setEnabled(False)
                self.apply_button.hide()
                self.select_pending_button.hide()
                self._checked_targets.clear()

        def open_report(self):
            # On-demand report follows the updated HTML layout. No new writer.
            dialog = QtGui.QDialog(self)
            _nt_ui(dialog, 'setWindowTitle', _nt_tr('Glyph Studio - Engine Report'))
            shell.components.prepare_dialog(dialog, QtCore)
            dialog.resize(700, 490)
            layout = QtGui.QVBoxLayout(dialog)
            layout.setContentsMargins(18, 18, 18, 16)
            layout.setSpacing(10)
            heading = _nt_new(QtGui.QLabel, 
                _nt_tr('Engine Write Report') if 'WRITE LOG' in str(
                    read_qt_value(self.log_heading, 'text', '') or '') else
                _nt_tr('Engine Preview Report (no writes)'))
            heading.setStyleSheet(_nt_color('font-size:16px;font-weight:bold;color:#5A3364;'))
            layout.addWidget(heading)
            summary = _nt_new(QtGui.QLabel, _nt_tr('%d targets  \u00b7  %s') % (
                len(self._rows), 'Accented Alternates' if self._mode == 'alternates'
                else 'Ligature Diacritics' if self._mode == 'ligatures' else 'Base Diacritics'))
            summary.setStyleSheet(_nt_color('color:#6A596C;font-size:12px;'))
            layout.addWidget(summary)
            details = QtGui.QPlainTextEdit(dialog)
            details.setFont(shell.theme.native_font(QtGui, shell.code_font_family, 12))
            details.setReadOnly(True)
            details.setPlainText(str(read_qt_value(self.log, 'toPlainText', '') or ''))
            details.setStyleSheet(_nt_color('QPlainTextEdit { background:#FBF1F8; color:#1F1A1F;'
                                  'border:1px solid #CFC3CD;border-radius:8px;'
                                  'padding:10px; }'))
            layout.addWidget(details, 1)
            buttons = QtGui.QHBoxLayout()
            buttons.addStretch(1)
            if self._mode == 'alternates' and self._rows:
                # FEA is kept available here (not in the top header).
                copy_fea = _nt_new(QtGui.QPushButton, _nt_tr('Copy OpenType FEA'))
                copy_fea.setStyleSheet(_nt_color('QPushButton { background:white; color:#5A3364;'
                                       'border:1px solid #CFC3CD;border-radius:8px;'
                                       'padding:8px 12px; }'))
                copy_fea.clicked.connect(lambda *a: self._guard(self.copy_fea_text))
                buttons.addWidget(copy_fea)
            if self._mode == 'alternates' and self._rows:
                layout.addLayout(buttons)
            exec_fn = getattr(dialog, 'exec_', None)
            if not callable(exec_fn):
                exec_fn = getattr(dialog, 'exec', None)
            if callable(exec_fn):
                exec_fn()
            else:
                dialog.show()

        def _clipboard(self, text):
            clip = read_qt_value(QtGui.QApplication, 'clipboard', None)
            if clip is None:
                raise RuntimeError('Qt clipboard unavailable')
            _nt_ui(clip, 'setText', text)

        def copy_glyphtext(self):
            if not self._rows:
                _nt_ui(self.banner_title, 'setText', _nt_tr('Scan before Copy Glyphtext'))
                return
            selected_items = read_qt_value(self.table, 'selectedItems', ()) or ()
            targets = ([shell.components.glyph_name_value(it, 1, QtCore) for it in selected_items] if selected_items
                       else [str(row.get('target', '')) for row in self._rows])
            names = [name for name in targets if name]
            if not names:
                return
            self._clipboard(''.join('/' + name for name in names))
            _nt_ui(self.banner_title, 'setText', _nt_tr('Copied %d glyph names') % len(names))
            _nt_ui(self.banner_note, 'setText', _nt_tr('Paste into FontLab text or preview. Select rows to copy a subset.'))

        def copy_fea_text(self):
            if not self._rows or self._mode != 'alternates':
                _nt_ui(self.banner_title, 'setText', _nt_tr('Scan alternates before Copy OpenType FEA'))
                return
            font = self._fontlab.CurrentFont()
            names = {str(read_qt_value(g, 'name', '')) for g in (
                read_qt_value(font, 'glyphs', ()) or ())} if font is not None else set()
            lines = build_fea_lines(self._rows, names)
            if not lines:
                _nt_ui(self.banner_title, 'setText', _nt_tr('No complete substitutions to copy'))
                _nt_ui(self.banner_note, 'setText', _nt_tr('Only rules whose source AND alternate exist are exported.'))
                return
            self._clipboard('\n'.join(lines))
            _nt_ui(self.banner_title, 'setText', _nt_tr('Copied OpenType FEA for existing glyphs'))
            _nt_ui(self.banner_note, 'setText', _nt_tr('Nothing written to OpenType Studio; review rules before using.'))

    return GlyphStudioTab(shell)
