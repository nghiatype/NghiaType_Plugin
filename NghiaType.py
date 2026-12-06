# -*- coding: utf-8 -*-
#FLM: NghiaType Plugin 2.2.2
"""NghiaType Tools V3: consolidated Native and OpenType kerning workflow.

PythonQt / FontLab 8 (FL9 support remains experimental).
The Native tab calls the existing V2 scanner/planner; OpenType and Native
use separate guarded FL8 writers.

Keep source ASCII-only for FontLab's Macro panel compatibility.
"""

from __future__ import print_function

import sys as _nt_locale_sys

def _nt_plural(count, suffix="s"):
    live = _nt_locale_sys.__dict__.get("_nghiatype_live_language")
    if live is not None: return live.plural(count, suffix)
    return "" if count == 1 or _nt_locale_sys.__dict__.get("_nghiatype_ui_language", "en") == "vi" else suffix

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
import json
import ntpath
import os
import re
import sys
import time
import traceback
import unicodedata


PUBLIC_VERSION = "2.2.2"
RELEASE_DATE = "06.12.2026"
SHELL_VERSION = PUBLIC_VERSION
NATIVE_GUI_FILENAME = "NativeUI.py"
GLYPH_ENGINE_FILENAME = "NghiaType_GlyphStudio_Unified_UI_Engine.py"
OT_V1_CORE_FILENAME = "KernReader.py"
CROSSCHECK_FILENAME = "Crosscheck.py"
OT_SYNC_FILENAME = "SyncPreview.py"
OT_PREFLIGHT_FILENAME = "Preflight.py"
OT_WRITER_FILENAME = "KernWriter.py"
WINDOW_CACHE_KEY = "_nghiatype_tools_v3_shell"
MODULE_PATHS = {'NativeUI.py': 'modules/kerning/NativeUI.py', 'NativeCore.py': 'modules/kerning/NativeCore.py', 'KernReader.py': 'modules/kerning/KernReader.py', 'Crosscheck.py': 'modules/kerning/Crosscheck.py', 'SyncPreview.py': 'modules/kerning/SyncPreview.py', 'Preflight.py': 'modules/kerning/Preflight.py', 'KernWriter.py': 'modules/kerning/KernWriter.py', 'KerningUI.py': 'modules/kerning/KerningUI.py', 'GlyphUI.py': 'modules/glyph/GlyphUI.py', 'GlyphEngine.py': 'modules/glyph/GlyphEngine.py', 'OpenTypeUI.py': 'modules/opentype/OpenTypeUI.py', 'OpenTypeEngine.py': 'modules/opentype/OpenTypeEngine.py', 'MiniUI.py': 'ui/MiniUI.py'}
MODULE_PATHS.update({"Theme.py": "ui/Theme.py", "Components.py": "ui/Components.py",
                     "LiveTheme.py": "ui/LiveTheme.py", "Locale.py": "ui/Locale.py", "LiveLanguage.py": "ui/LiveLanguage.py",
                     "Tropical.json": "themes/Tropical.json", "en.json": "locales/en.json", "RepertoireUI.py": "modules/repertoire/RepertoireUI.py", "Repertoire.py": "modules/repertoire/Repertoire.py", "MetricsUI.py": "modules/metrics/MetricsUI.py"})
MODULE_PATHS["FontAudit.py"] = "modules/reports/FontAudit.py"
MODULE_PATHS["VariableUI.py"] = "modules/variable/VariableUI.py"
MODULE_PATHS["UpdateChecker.py"] = "ui/UpdateChecker.py"
PROJECT_ROOT = ""
ROOT_CACHE_KEY = "_nghiatype_studio_project_root"

# Loaded once from themes/Tropical.json before building the window.
M3_LIGHT = {}
SUCCESS_COLOR = "#2E7D32"

# Windows' installed Fluent/MDL2 icon glyph for Lock; not an emoji.
# Monochrome Windows glyphs, shared by Segoe Fluent Icons and Segoe MDL2.
# Qt checkbox state and signals stay native; shared QSS styles the indicators.
WINDOWS_LOCK_GLYPH = "\uE72E"
WINDOWS_CHECK_GLYPH = "\uE73E"
WINDOWS_INFO_GLYPH = "\uE946"
WINDOWS_FORWARD_GLYPH = "\uE72A"
WINDOWS_WARNING_GLYPH = "\uE7BA"
WINDOWS_ERROR_GLYPH = "\uE783"

# In the existing navigation order (Language Coverage precedes Metrics).
# Both Windows system icon fonts document these same codepoints.
SIDEBAR_ICONS = (
    "\uE8AB",  # Switch
    "\uE8D2",  # Font
    "\uE943",  # Code
    "\uE774",  # Globe
    "\uEB3C",  # Design
    "\uE90F",  # Font Audit
    "\uE9E9",  # Variable Check
    "\uF0E3",  # ClipboardList
)


def sidebar_icon(qtgui, preferred, ui_family, index):
    """Use the same installed font as the working sidebar chevron.

    Do not require a second QFontMetrics.inFont probe: PythonQt may not
    expose the QChar overload and the previous code fell back to letters
    even when the installed icon font could render the glyph.
    """
    if preferred:
        return SIDEBAR_ICONS[index], preferred, 16
    if sys.platform.startswith("win"):
        return SIDEBAR_ICONS[index], "Segoe MDL2 Assets", 16
    # Non-Windows: readable monochrome navigation symbols, not PUA tofu.
    return ("\u21C4", "\u00C1", "\u27E8\u27E9", "\u25CE", "\u270E", "\u25A4", "\u25CE", "\u2630")[index], ui_family, 16

UI_FONT_FAMILIES = (
    "Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI",
    "Arial", "Helvetica", "Sans Serif",
)

COMBINING_MARK_LABELS = {
    0x0300: "grave", 0x0301: "acute", 0x0302: "circumflex",
    0x0303: "tilde", 0x0306: "breve", 0x0309: "hook above",
    0x031B: "horn", 0x0323: "dot below",
}


def crosscheck_summary_html(report):
    """Plain-language summary; technical linking stays in the optional log."""
    in_sync = report.get("statuses", {}).get("MATCH", 0)
    needs_review = len(report.get("rows", ())) - in_sync
    return (
        "Native: <b>%d</b> &nbsp;&#8226;&nbsp; OpenType: <b>%d</b> "
        "&nbsp;&#8226;&nbsp; <span style='color:%s'><b>In sync: %d</b></span> "
        "&nbsp;&#8226;&nbsp; <span style='color:%s'><b>Need review: %d</b></span>" % (
            report["native_classes"], report["ot_classes"],
            SUCCESS_COLOR, in_sync, M3_LIGHT["tertiary"], needs_review,
        )
    )


def read_glyph_codepoints(font, names):
    """Read each FontLab glyph's actual Unicode values, without mutations."""
    result = {}
    for name in set(names):
        try:
            points = read_qt_value(font[name], "unicodes", ()) or ()
            result[name] = tuple(sorted({
                cp for cp in points
                if isinstance(cp, int) and not isinstance(cp, bool)
                and 0 <= cp <= 0x10FFFF
            }))
        except Exception:
            result[name] = ()
    return result


def format_unicode_values(codepoints):
    """Show exact encoded values; never infer a codepoint from glyph names."""
    return (
        ", ".join("U+%04X" % cp for cp in codepoints)
        if codepoints else "\u2014"
    )


def describe_unicode_components(codepoints):
    """Describe canonical accents only when there is a unique encoded glyph."""
    if len(codepoints) != 1:
        return "\u2014"
    pieces = unicodedata.normalize("NFD", chr(codepoints[0]))
    if len(pieces) < 2:
        return "\u2014"
    marks = []
    for mark in pieces[1:]:
        cp = ord(mark)
        if not unicodedata.combining(mark):
            return "\u2014"
        marks.append(COMBINING_MARK_LABELS.get(
            cp, unicodedata.name(mark, "mark").replace("COMBINING ", "").lower()
        ))
    return pieces[0] + " + " + " + ".join(marks)


def choose_ui_font_family(qtgui, platform=None):
    """Use macOS's native system font; prefer Segoe UI Variable elsewhere."""
    platform = sys.platform if platform is None else platform
    if platform == "darwin":
        # Qt resolves the actual San Francisco system family on macOS.
        # Avoid hardcoding SF Pro, whose public family name may vary.
        try:
            database = qtgui.QFontDatabase
            system_font = database.systemFont(database.GeneralFont)
            family = str(read_qt_value(system_font, "family", "") or "")
            if family:
                return family
        except Exception:
            pass
        try:
            family = str(read_qt_value(qtgui.QFont(), "family", "") or "")
            if family:
                return family
        except Exception:
            pass
        return "Helvetica Neue"
    try:
        database = qtgui.QFontDatabase()
        available = read_qt_value(database, "families", [])
        families = {str(name).casefold(): str(name) for name in available}
        for preferred in UI_FONT_FAMILIES:
            if preferred.casefold() in families:
                return families[preferred.casefold()]
    except Exception:
        pass
    # If font enumeration is unavailable in PythonQt, Qt substitutes a font.
    return "Segoe UI Variable"


def choose_system_icon_font_family(qtgui):
    """Prefer the native Windows icon fonts for a monochrome Lock symbol."""
    try:
        available = read_qt_value(qtgui.QFontDatabase(), "families", [])
        names = {str(name).casefold(): str(name) for name in available}
        for preferred in ("Segoe Fluent Icons", "Segoe MDL2 Assets"):
            if preferred.casefold() in names:
                return names[preferred.casefold()]
    except Exception:
        pass
    return ""


def read_qt_value(obj, name, default=None):
    """Handle Qt/PythonQt getters exported as either methods or properties."""
    try:
        value = getattr(obj, name, default)
        return value() if callable(value) else value
    except Exception:
        return default


def detect_fontlab_major(fontlab, qtcore=None):
    """Display-only detection. Actual writer authorization stays in V2."""
    paths = [str(read_qt_value(fontlab, "ApplicationPath", "") or "")]
    if qtcore is not None:
        application = getattr(qtcore, "QCoreApplication", None)
        paths.append(str(read_qt_value(application, "applicationFilePath", "") or ""))
    found = set()
    for path in paths:
        found.update(int(n) for n in re.findall(
            r"(?i)fontlab[ _-]*([89])(?=\W|$)", path
        ))
    return next(iter(found)) if len(found) == 1 else None


def fontlab_version_display(fontlab, qtcore=None):
    """Read the actual host version, never infer a build from the major."""
    major = detect_fontlab_major(fontlab, qtcore)
    application = getattr(qtcore, "QCoreApplication", None) if qtcore else None
    sources = [(fontlab, attr) for attr in ("ApplicationVersion", "applicationVersion", "__version__")]
    sources.append((application, "applicationVersion"))
    versions = []
    for source, attr in sources:
        value = read_qt_value(source, attr, "")
        match = re.search(r"(?<![\d.])([89](?:\.\d+){1,3})(?![\d.])", str(value or ""))
        if match and (major is None or int(match.group(1)[0]) == major):
            versions.append(match.group(1))
    if any(v.count(".") == 3 for v in versions):
        return next(v for v in versions if v.count(".") == 3)
    # Some FontLab 8 PythonQt builds expose only a major/short version.
    # Windows executable resources provide an independent, read-only fallback.
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            api = ctypes.WinDLL("version", use_last_error=True)
            api.GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
            api.GetFileVersionInfoSizeW.restype = wintypes.DWORD
            api.GetFileVersionInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
            api.GetFileVersionInfoW.restype = wintypes.BOOL
            api.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]
            api.VerQueryValueW.restype = wintypes.BOOL
            paths = [read_qt_value(application, "applicationFilePath", ""), sys.executable,
                     read_qt_value(fontlab, "ApplicationPath", "")]
            for raw in paths:
                path = str(raw or "")
                if not path or not os.path.isfile(path) or not re.match(r"(?i)^fontlab(?:[ _-]*[89])?\.exe$", ntpath.basename(path)):
                    continue
                handle = wintypes.DWORD()
                size = api.GetFileVersionInfoSizeW(path, ctypes.byref(handle))
                if not size:
                    continue
                buf = ctypes.create_string_buffer(size)
                if not api.GetFileVersionInfoW(path, 0, size, buf):
                    continue
                ptr = ctypes.c_void_p(); length = wintypes.UINT()
                if not api.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length)) or length.value < 52:
                    continue
                data = ctypes.cast(ptr, ctypes.POINTER(wintypes.DWORD))
                if data[0] != 0xFEEF04BD:
                    continue
                for ms, ls in ((data[2], data[3]), (data[4], data[5])):
                    parts = (ms >> 16, ms & 65535, ls >> 16, ls & 65535)
                    if parts[0] in (8, 9) and (major is None or parts[0] == major):
                        return ".".join(map(str, parts))
        except Exception:
            pass
    if versions:
        return max(versions, key=lambda value: value.count("."))
    return (str(major) + " (build unknown)") if major else "Unknown"


def variable_workspace_lock_reason(fontlab):
    """Read axis metadata only. Unknown metadata is not proof of a static font."""
    try:
        font = fontlab.CurrentFont()
        if font is None:
            return "Open a font to use Variable Check."
        package = fontlab.flPackage(font)
        axes = read_qt_value(package, "axes")
        if axes is not None and len(tuple(axes)) == 0:
            return "Variable Check requires a font with variation axes."
    except Exception:
        pass
    return ""


def current_font_context(fontlab):
    """Read active font context only. No class/feature writes."""
    try:
        font = fontlab.CurrentFont()
    except Exception:
        font = None
    if font is None:
        return {"font": "No font open", "master": "--", "masters": "--", "glyphs": "--"}
    font_name = ntpath.basename(str(getattr(font, "path", "") or ""))
    if not font_name:
        font_name = "<UNSAVED FONT>"
    master, masters = "--", "--"
    try:
        workspace = fontlab.flWorkspace.instance()
        package = read_qt_value(workspace, "currentPackage")
        if package is not None:
            master = str(read_qt_value(package, "getLayerName", "--") or "--")
            masters = str(read_qt_value(package, "mastersCount", "--") or "--")
    except Exception:
        pass
    try:
        glyphs = len(font.glyphs)
    except Exception:
        glyphs = "--"
    return {"font": font_name, "master": master, "masters": masters, "glyphs": glyphs}


def native_gui_hint():
    """Find the existing V2 script only when placed beside this shell."""
    return companion_script_hint(NATIVE_GUI_FILENAME)


def companion_script_hint(filename):
    """Resolve exact companions inside the new project tree."""
    relative = MODULE_PATHS.get(filename)
    if not relative or not PROJECT_ROOT:
        return ""
    target = os.path.join(PROJECT_ROOT, *relative.split('/'))
    return target if os.path.isfile(target) else ""


def resolve_project_root(QtGui):
    """Macro panel may omit __file__; choose the root once if necessary."""
    global PROJECT_ROOT
    def valid(folder):
        return bool(folder) and all(os.path.isfile(os.path.join(folder, *p.split('/')))
                                    for p in MODULE_PATHS.values())
    candidates = []
    if '__file__' in globals():
        candidates.append(os.path.dirname(os.path.abspath(__file__)))
    candidates.extend([os.getcwd(), sys.__dict__.get(ROOT_CACHE_KEY, '')])
    for folder in candidates:
        if valid(folder):
            PROJECT_ROOT = folder
            sys.__dict__[ROOT_CACHE_KEY] = folder
            return True
    chosen = QtGui.QFileDialog.getExistingDirectory(None, _nt_tr('Locate NghiaType Studio folder'), os.getcwd())
    folder = str(chosen or '')
    if not folder:
        return False
    if not valid(folder):
        QtGui.QMessageBox.warning(None, 'NghiaType Plugin', _nt_tr('Incomplete folder. Extract the whole ZIP and select the folder containing NghiaType.py, modules and ui.'))
        return False
    PROJECT_ROOT = folder
    sys.__dict__[ROOT_CACHE_KEY] = folder
    return True


def load_existing_native_gui(path):
    """Load exactly the known V2 GUI; never alter its writer or checks."""
    path = os.path.abspath(str(path or ""))
    if ntpath.basename(path) != NATIVE_GUI_FILENAME or not os.path.isfile(path):
        raise RuntimeError("Select the existing NghiaType Native Kerning V2 GUI .py file.")
    spec = importlib.util.spec_from_file_location("_nghiatype_v2_gui_from_v3", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the existing V2 GUI.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "main", None)):
        raise RuntimeError("The chosen V2 GUI has no main() function.")
    return module


def load_exact_readonly_module(path, expected_filename, module_key, functions):
    """Load only a named V1 reader/cross-check engine, never call its main()."""
    path = os.path.abspath(str(path or ""))
    if ntpath.basename(path) != expected_filename or not os.path.isfile(path):
        raise RuntimeError("Select the exact reader file: " + expected_filename)
    spec = importlib.util.spec_from_file_location(module_key, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load read-only module: " + expected_filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in functions:
        if not callable(getattr(module, name, None)):
            raise RuntimeError("Missing read-only function: " + name)
    return module


def load_exact_ot_writer_module(path):
    """Load only the known FL8 guarded writer; never execute a write on import."""
    return load_exact_readonly_module(
        path, OT_WRITER_FILENAME, "_nghiatype_v3_ot_guarded_writer",
        ("guarded_write_to_copy", "render_writer_result")
    )


def start_gui(fontlab, QtCore, QtGui):
    global SUCCESS_COLOR
    theme = load_exact_readonly_module(companion_script_hint('Theme.py'), 'Theme.py',
        '_nghiatype_theme', ('load_theme', 'load_strings', 'shell_style', 'mini_style'))
    components = load_exact_readonly_module(companion_script_hint('Components.py'), 'Components.py',
        '_nghiatype_components', ('button_style', 'prepare_dialog'))
    M3_LIGHT.clear()
    preferences = QtCore.QSettings('NghiaType', 'Studio')
    def fea_registry():
        try:
            value=json.loads(str(preferences.value('fea_backups','{}') or '{}'))
            return value if isinstance(value,dict) else {}
        except Exception: return {}

    def fea_folder():
        return str(preferences.value('fea_backup_folder','') or '')

    def register_fea_backup(path, digest):
        folder=fea_folder()
        if not folder or not path or not digest or os.path.islink(path):
            return
        path=os.path.realpath(path)
        if not path.lower().endswith('.fea') or not os.path.isfile(path) or os.path.normcase(os.path.dirname(path)) != os.path.normcase(os.path.realpath(folder)):
            return
        records=fea_registry(); records[path]=digest
        preferences.setValue('fea_backups',json.dumps(records)); preferences.sync()
        if preferences.status() != QtCore.QSettings.NoError:
            raise RuntimeError('Could not save .fea backup index.')

    def managed_fea_files(folder):
        # Only unchanged, indexed backups in the selected folder are managed.
        import hashlib
        if not folder: return []
        target=os.path.normcase(os.path.realpath(folder)); files=[]
        for path,digest in fea_registry().items():
            try:
                if os.path.islink(path) or not path.lower().endswith('.fea') or os.path.normcase(os.path.dirname(os.path.realpath(path)))!=target: continue
                if not os.path.isfile(path): continue
                with open(path,'rb') as stream: raw=stream.read()
                if hashlib.sha256(raw).hexdigest()==digest: files.append((path,len(raw)))
            except OSError: pass
        return files

    def next_fea_backup_path(folder):
        if not os.path.isdir(folder):
            raise RuntimeError('The .fea backup folder is unavailable. Choose an existing folder in Settings and try again. No font changes.')
        stem='NghiaType_OT_kern_original_'+time.strftime('%Y%m%d_%H%M%S')
        path=os.path.join(folder,stem+'.fea'); number=1
        while os.path.lexists(path):
            path=os.path.join(folder,'%s_%02d.fea'%(stem,number)); number+=1
        return path

    def preferred_theme():
        name = str(preferences.value('theme', 'Tropical') or 'Tropical')
        return name if name in theme.THEMES else 'Tropical'

    chosen_theme = preferred_theme()
    try:
        M3_LIGHT.update(theme.load_theme(PROJECT_ROOT, chosen_theme))
    except Exception:
        chosen_theme = 'Tropical'
        M3_LIGHT.update(theme.load_theme(PROJECT_ROOT))
    sys.__dict__['_nghiatype_ui_colorize'] = theme.colorizer(M3_LIGHT)
    SUCCESS_COLOR = M3_LIGHT['success']
    locale = load_exact_readonly_module(companion_script_hint('Locale.py'), 'Locale.py',
        '_nghiatype_locale', ('load',))
    chosen_language = str(preferences.value('language', 'en') or 'en')
    if chosen_language not in locale.LANGUAGES: chosen_language = 'en'
    catalogs = {code: locale.load(PROJECT_ROOT, code) for code in locale.LANGUAGES}
    language_module = load_exact_readonly_module(companion_script_hint("LiveLanguage.py"), "LiveLanguage.py", "_nghiatype_live_language_module", ("LiveLanguage",))
    live_language = language_module.LiveLanguage(catalogs, chosen_language)
    sys.__dict__["_nghiatype_live_language"] = live_language
    strings = dict(catalogs[chosen_language])
    sys.__dict__['_nghiatype_ui_messages'] = strings.get('messages', {})
    sys.__dict__['_nghiatype_ui_language'] = chosen_language
    live_theme_module = load_exact_readonly_module(companion_script_hint("LiveTheme.py"),
        "LiveTheme.py", "_nghiatype_live_theme_module", ("LiveTheme",))
    palettes = {name: theme.load_theme(PROJECT_ROOT, name) for name in theme.THEMES}
    live_theme = live_theme_module.LiveTheme(QtCore, QtGui, palettes, chosen_theme, theme._LEGACY_TOKENS)
    sys.__dict__["_nghiatype_live_theme"] = live_theme
    class CompactBar(QtGui.QFrame):
        """Visible title/restore strip; drag it to move the compact window."""
        def __init__(self, owner):
            QtGui.QFrame.__init__(self, owner)
            self.owner = owner
            self.drag_offset = None

        def mousePressEvent(self, event):
            if read_qt_value(event, 'button') == QtCore.Qt.LeftButton:
                try:
                    global_point = read_qt_value(event, 'globalPos')
                    window_rect = read_qt_value(self.owner, 'frameGeometry')
                    origin = read_qt_value(window_rect, 'topLeft')
                    self.drag_offset = global_point - origin
                    event.accept()
                    return
                except Exception:
                    self.drag_offset = None
            QtGui.QFrame.mousePressEvent(self, event)

        def mouseMoveEvent(self, event):
            if self.drag_offset is not None and (
                read_qt_value(event, 'buttons', 0) & QtCore.Qt.LeftButton
            ):
                try:
                    self.owner.move(read_qt_value(event, 'globalPos') - self.drag_offset)
                    event.accept()
                    return
                except Exception:
                    pass
            QtGui.QFrame.mouseMoveEvent(self, event)

        def mouseReleaseEvent(self, event):
            self.drag_offset = None
            QtGui.QFrame.mouseReleaseEvent(self, event)

    class ToolsShell(QtGui.QDialog):
        def __init__(self, parent=None):
            QtGui.QDialog.__init__(self, parent)
            _nt_ui(self, 'setWindowTitle', "NghiaType Plugin | " + SHELL_VERSION)
            self._workspace_min_width = 1040
            window_width, window_height = 1200, 760
            try:
                desktop = read_qt_value(QtGui.QApplication, "desktop")
                geometry = read_qt_value(desktop, "availableGeometry")
                screen_width = int(read_qt_value(geometry, "width", 0))
                screen_height = int(read_qt_value(geometry, "height", 0))
                if screen_width > 0:
                    window_width = max(1040, min(window_width, screen_width - 36))
                if screen_height > 0:
                    window_height = max(650, min(window_height, screen_height - 36))
            except Exception:
                pass
            self._workspace_size = (window_width, window_height)
            self.setMinimumWidth(self._workspace_min_width)
            self.setFixedHeight(window_height)
            self.resize(window_width, window_height)
            try:
                self.setWindowFlags(
                    (self.windowFlags() & ~QtCore.Qt.WindowContextHelpButtonHint & ~QtCore.Qt.WindowMaximizeButtonHint)
                    | QtCore.Qt.WindowSystemMenuHint
                    | QtCore.Qt.WindowMinimizeButtonHint
                    | QtCore.Qt.WindowCloseButtonHint
                    | QtCore.Qt.WindowTitleHint
                )
            except Exception:
                pass
            self.native_backend = None
            self.native_core = None
            self.native_snapshot = None
            self.native_language = "all"
            self.native_preview = None
            self.native_rows = {}
            self.native_visible_counts = {}
            self.native_selected = set()
            self.native_entries = []
            self.native_unicode_map = {}
            self.native_active_class = None
            self.native_updating = False
            self.native_checked_token = None
            self.native_check_issue = None  # Last read-only Check failure (UI only).
            self.native_write_result = None
            self.native_write_attempted = False
            self.native_write_failed = False
            self.native_applied = False
            # Cumulative successful Native writes are tracked by native_applied.
            # Only the CURRENT selection cycle needs a fresh Scan before it
            # can be written again. Do not confuse these two states.
            self.native_cycle_applied = False
            self.native_selection_locked = False
            # A failed or unverified OT write also makes this font unsafe.
            self.ot_write_failed = False
            self.ot_v1_core = None
            self.ot_crosscheck_core = None
            self.ot_crosscheck_report = None
            self.ot_crosscheck_error = False
            self.ot_crosscheck_rows = {}
            self.ot_sync_core = None
            self.ot_preflight_core = None
            self.ot_writer_core = None
            self.ot_last_preflight = None
            self.ot_last_preflight_selection = frozenset()
            self.ot_sync_preview = None
            self.ot_sync_rows = {}
            self.ot_sync_selected = set()
            self.ot_sync_updating = False
            self.ot_sync_source_kern = None
            self.ot_sync_expected_native = None
            self.ot_sync_expected_pairs = None
            self.ot_sync_original_issues = None
            self.ot_sync_original_master_count = None
            self.ot_sync_expected_glyphs = None
            self.ot_sync_original_prefix = None
            self.ot_sync_original_font_path = None
            self.ot_sync_original_master = None
            self.ot_crosscheck_source_kern = None
            self.ot_crosscheck_native_snapshot = None
            self.ot_crosscheck_original_prefix = None
            self.ot_sync_applied = False
            self.ot_last_applied_count = 0
            self.ot_sync_verified_by_class = {}
            self.ot_ui_issue = None
            self.connections = []
            self.ui_font_family, self.code_font_family = theme.native_fonts(QtGui, sys.platform)
            self.system_icon_font_family = choose_system_icon_font_family(QtGui)
            self.setFont(theme.native_font(QtGui, self.ui_font_family, 12))
            self.theme = theme
            self.theme_colors = M3_LIGHT
            self._active_theme = chosen_theme
            self._active_language = chosen_language
            self.components = components
            self.strings = strings
            self._report_events = []
            icons = theme.prepare_checkbox_icons(QtCore, QtGui, self.system_icon_font_family, M3_LIGHT)
            self.setStyleSheet(self.theme.shell_style(M3_LIGHT, self.ui_font_family, self.code_font_family, icons))
            # The sidebar has an independent collapsed navigation state.
            outer = QtGui.QHBoxLayout(self)
            outer.setContentsMargins(0, 0, 0, 0)
            outer.setSpacing(0)
            self.shell_layout = outer
            self.compact_mode = False
            self.sidebar_collapsed = False
            self.restore_geometry = None
            self._native_compact_pending = False

            sidebar = QtGui.QFrame()
            sidebar.setObjectName("sideRail")
            sidebar.setFixedWidth(components.SIDEBAR)
            rail = QtGui.QVBoxLayout(sidebar)
            rail.setContentsMargins(0, 0, 0, 0)
            rail.setSpacing(0)

            brand = QtGui.QFrame()
            brand.setObjectName("sidebarBrand")
            brand.setFixedHeight(72)
            brand_row = QtGui.QHBoxLayout(brand)
            brand_row.setContentsMargins(12, 7, 8, 7)
            brand_row.setSpacing(6)
            self.sidebar_brand_text = QtGui.QWidget()
            brand_col = QtGui.QVBoxLayout(self.sidebar_brand_text)
            brand_col.setContentsMargins(0, 0, 0, 0)
            brand_col.setSpacing(1)
            brand_title = self.heading(_nt_tr("app.name"), 13)
            brand_title.setObjectName("shellBrandTitle")
            brand_title.setStyleSheet(_nt_color("color:#5A3364;background:transparent;border:0;font-size:18px;font-weight:bold;"))
            brand_col.addWidget(brand_title)
            brand_caption = self.paragraph(PUBLIC_VERSION)
            brand_caption.setObjectName("shellCaption")
            brand_caption.setStyleSheet(_nt_color("color:#514154;background:transparent;border:0;font-size:11px;font-weight:normal;"))
            brand_caption.setWordWrap(False)
            brand_caption.setMinimumWidth(0)
            brand_caption.setSizePolicy(QtGui.QSizePolicy.Ignored, QtGui.QSizePolicy.Preferred)
            brand_col.addWidget(brand_caption)
            brand_row.addWidget(self.sidebar_brand_text, 1)
            self.sidebar_settings = _nt_new(QtGui.QPushButton, "")
            self.sidebar_settings.setObjectName("sidebarToggle")
            self.sidebar_settings.setFixedSize(30, 30)
            self.sidebar_settings.setAutoDefault(False)
            _nt_ui(self.sidebar_settings, 'setToolTip', _nt_tr("Settings"))
            if not components.button_icon(self.sidebar_settings, QtCore, QtGui,
                    self.system_icon_font_family, "\uE713", M3_LIGHT['primary'], 16):
                _nt_ui(self.sidebar_settings, 'setText', "\u2699")
            self.sidebar_settings.clicked.connect(self.open_studio_settings)
            self.connections.append((self.sidebar_settings.clicked, self.open_studio_settings))
            self.sidebar_toggle = _nt_new(QtGui.QPushButton, "")
            self.sidebar_toggle.setObjectName("sidebarToggle")
            self.sidebar_toggle.setFixedSize(30, 30)
            self.sidebar_toggle.setAutoDefault(False)
            self.sidebar_toggle.clicked.connect(self.toggle_sidebar)
            self.connections.append((self.sidebar_toggle.clicked, self.toggle_sidebar))
            brand_row.addWidget(self.sidebar_toggle)
            brand_row.addWidget(self.sidebar_settings)
            self.sidebar_brand_row = brand_row
            rail.addWidget(brand)
            self.sidebar_brand = brand

            context = QtGui.QFrame()
            context.setObjectName("sidebarContext")
            context_col = QtGui.QVBoxLayout(context)
            context_col.setContentsMargins(10, 8, 10, 8)
            context_col.setSpacing(4)
            self.context_label = _nt_new(QtGui.QLabel, _nt_tr("No font open"))
            self.context_label.setObjectName("shellContextName")
            self.context_label.setWordWrap(True)
            self.context_label.setStyleSheet(
                "color:%s;background:transparent;border:0;font-size:12px;font-weight:600;" %
                M3_LIGHT["onSurface"]
            )
            context_col.addWidget(self.context_label)
            self.context_detail = self.paragraph(_nt_tr("-- \u00B7 -- masters \u00B7 -- glyphs"))
            self.context_detail.setObjectName("shellCaption")
            self.context_detail.setStyleSheet(_nt_color("color:#514154;background:transparent;border:0;font-size:11px;font-weight:normal;"))
            context_col.addWidget(self.context_detail)
            self.sidebar_context = context

            nav = QtGui.QFrame()
            nav.setObjectName("sidebarNav")
            nav_col = QtGui.QVBoxLayout(nav)
            nav_col.setContentsMargins(8, 8, 8, 8)
            nav_col.setSpacing(5)
            self.sidebar_nav_layout = nav_col
            self.sidebar_nav_rows = []
            self.nav_buttons = []
            self.nav_badges = []
            self.nav_icon_styles = []
            self.nav_icon_specs = []
            self.nav_titles = []
            for index, (name, subtitle) in enumerate((
                (_nt_tr("module.kerning"), "Native + OpenType kern"),
                (_nt_tr("module.glyph"), "Accented alternates"),
                (_nt_tr("module.opentype"), "Features & lookups"),
                (_nt_tr("module.language"), "Inspect Unicode coverage"),
                (_nt_tr("module.metrics"), "Spacing and anchors"),
                (_nt_tr("module.audit"), "Inspect font production data"),
                (_nt_tr("module.variable"), "Variable font quality checks"),
                (_nt_tr("module.reports"), "Checks & exports"),
            )):
                button = _nt_new(QtGui.QPushButton, "")
                button.setObjectName("sideNav")
                button.setCheckable(True)
                button.setFixedHeight(36)
                _nt_ui(button, 'setToolTip', name + " - " + _nt_tr(subtitle))
                nav_row = QtGui.QHBoxLayout(button)
                nav_row.setContentsMargins(7, 3, 7, 3)
                nav_row.setSpacing(6)

                glyph, icon_family, icon_size = sidebar_icon(
                    QtGui, self.system_icon_font_family, self.ui_font_family, index)
                self.nav_icon_specs.append((glyph, icon_family, icon_size))
                number = _nt_new(QtGui.QLabel, glyph)
                number.setObjectName("shellNavBadge")
                number.setFont(theme.native_font(QtGui, icon_family, icon_size))
                self.nav_icon_styles.append('font-family:"%s";font-size:%dpx;' %
                                            (icon_family, icon_size))
                number.setStyleSheet("background:transparent;border:0;font-weight:normal;" +
                                     self.nav_icon_styles[-1])
                number.setAlignment(QtCore.Qt.AlignCenter)
                number.setFixedSize(26, 26)
                nav_row.addWidget(number)

                title = _nt_new(QtGui.QLabel, name)
                title.setObjectName("shellNavTitle")
                title.setFont(theme.native_font(QtGui, self.ui_font_family, 13))
                nav_row.addWidget(title, 1)
                for label in (number, title):
                    label.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
                self.sidebar_nav_rows.append(nav_row)
                callback = lambda *args, target=index: self.navigate_to(target)
                button.clicked.connect(callback)
                self.connections.append((button.clicked, callback))
                self.nav_buttons.append(button)
                self.nav_badges.append(number)
                self.nav_titles.append(title)
                nav_col.addWidget(button)
            rail.addWidget(nav)
            rail.addStretch(1)

            # Host compatibility notice, independent of the active font or scan.
            # The native writer itself retains its existing authorization checks.
            self._fl9_notice = (detect_fontlab_major(fontlab, QtCore) == 9 or
                                str(fontlab_version_display(fontlab, QtCore)).startswith('9.'))
            self.sidebar_compat = QtGui.QFrame()
            self.sidebar_compat.setObjectName('sidebarCompatibility')
            compat_layout = QtGui.QVBoxLayout(self.sidebar_compat)
            compat_layout.setContentsMargins(10,8,10,8)
            compat_layout.setSpacing(5)
            compat_head = QtGui.QHBoxLayout()
            compat_head.setSpacing(5)
            self.sidebar_compat_icon = _nt_new(QtGui.QLabel, '')
            self.sidebar_compat_icon.setFixedSize(20,20)
            self.sidebar_compat_icon.setAlignment(QtCore.Qt.AlignCenter)
            components.label_icon(self.sidebar_compat_icon, QtCore, QtGui,
                self.system_icon_font_family, '\uE7BA', M3_LIGHT['warning'], 18, '!')
            compat_head.addWidget(self.sidebar_compat_icon)
            self.sidebar_compat_title = self.heading(_nt_tr('FL9: Native Writer locked'), 12, M3_LIGHT['warning'])
            self.sidebar_compat_title.setFont(theme.native_font(QtGui, self.ui_font_family, 12, True))
            self.sidebar_compat_title.setStyleSheet('background:transparent;border:0;color:%s;font-size:12px;font-weight:bold;' % M3_LIGHT['warning'])
            self.sidebar_compat_title.setWordWrap(True)
            compat_head.addWidget(self.sidebar_compat_title, 1)
            compat_layout.addLayout(compat_head)
            self.sidebar_compat_note = self.paragraph(_nt_tr('Native Apply is unavailable. Scan, Cross-check and OpenType Sync remain available.'))
            compat_layout.addWidget(self.sidebar_compat_note)
            for widget in (self.sidebar_compat, self.sidebar_compat_icon):
                _nt_ui(widget, 'setToolTip', _nt_tr('FL9: Native Writer locked. Native Apply is unavailable; Scan, Cross-check and OpenType Sync remain available.'))
            rail.addWidget(self.sidebar_compat)
            self.sidebar_compat.setVisible(self._fl9_notice)

            # Active font information belongs in the full-width footer.
            rail.addWidget(context)

            runtime = QtGui.QFrame()
            runtime.setObjectName("sidebarRuntime")
            runtime_col = QtGui.QVBoxLayout(runtime)
            runtime_col.setContentsMargins(10, 8, 10, 8)
            runtime_col.setSpacing(5)
            for heading_text, value_text in (
                ("Engine:", "Python %d.%d.%d" % sys.version_info[:3]),
                ("FL Version:", fontlab_version_display(fontlab, QtCore)),
            ):
                info_row = QtGui.QHBoxLayout()
                info_label = self.paragraph(heading_text)
                info_value = self.paragraph(value_text)
                info_label.setObjectName("shellCaption")
                info_label.setStyleSheet(_nt_color("color:#514154;background:transparent;border:0;font-size:11px;font-weight:normal;"))
                info_value.setObjectName("shellCaption")
                info_value.setStyleSheet(_nt_color("color:#514154;background:transparent;border:0;font-size:11px;font-weight:normal;"))
                info_row.addWidget(info_label)
                info_row.addStretch(1)
                info_row.addWidget(info_value)
                runtime_col.addLayout(info_row)
            refresh = _nt_new(QtGui.QPushButton, _nt_tr("shell.refresh"))
            refresh.setObjectName("refreshFontInfo")
            refresh.setMinimumHeight(30)
            _nt_ui(refresh, 'setToolTip', _nt_tr("Refresh the active filename and master only."))
            refresh.clicked.connect(self.refresh_context)
            runtime_col.addWidget(refresh)
            rail.addWidget(runtime)
            self.sidebar_runtime = runtime
            outer.addWidget(sidebar)
            self.shell_sidebar = sidebar

            right = QtGui.QWidget()
            right_layout = QtGui.QVBoxLayout(right)
            right_layout.setContentsMargins(0, 0, 0, 0)
            right_layout.setSpacing(0)

            self.pages = QtGui.QStackedWidget()
            self.pages.addWidget(self.kerning_studio_page())
            self.pages.addWidget(self.glyph_studio_modular_page())
            # Keep the proven Kerning/Glyph setup order. Other workspaces are
            # built on first navigation, not during plugin startup.
            self.install_kerning_visual_layout()
            self._lazy_pages = {2: self.opentype_page, 3: self.repertoire_page,
                                4: self.metrics_page, 5: self.font_audit_page, 6: self.variable_page, 7: self.reports_page}
            for index in range(2, 8):
                self.pages.addWidget(QtGui.QWidget())
            right_layout.addWidget(self.pages, 1)

            # Status label is retained for the stable Kerning Studio handlers,
            # but no footer is inserted into the layout: native title-bar X
            # already closes the window. No redundant Close at the bottom.
            self.status_label = _nt_new(QtGui.QLabel, 
                _nt_tr("Font unchanged until you confirm an action. No automatic Save.")
            )
            self.status_label.setVisible(False)

            outer.addWidget(right, 1)
            self.shell_right = right

            mini_ui = load_exact_readonly_module(
                companion_script_hint('MiniUI.py'), 'MiniUI.py',
                '_nghiatype_mini_ui', ('build_mini', 'sync_mini'))
            self.mini_ui = mini_ui
            self.compact_bar = CompactBar(self)
            mini_ui.build_mini(self, self.compact_bar, QtCore, QtGui, M3_LIGHT)
            outer.addWidget(self.compact_bar)
            self.compact_bar.hide()
            self._expanded_flags = None

            self.set_sidebar_collapsed(False)
            self._variable_lock_reason = None
            self.navigate_to(0)
            self.refresh_context()
            # Only inspect the active package's axes, never run an audit here.
            self._variable_context_timer = QtCore.QTimer(self)
            self._variable_context_timer.timeout.connect(self.poll_variable_context)
            self._variable_context_timer.start(1000)

        def apply_color_theme(self, name):
            """Repaint loaded workspaces in place; do not reset previews or drafts."""
            global SUCCESS_COLOR
            if name not in palettes or name == self._active_theme:
                return
            old = self._active_theme
            M3_LIGHT.update(palettes[name])
            self._active_theme = name
            sys.__dict__['_nghiatype_ui_colorize'] = theme.colorizer(M3_LIGHT)
            SUCCESS_COLOR = M3_LIGHT['success']
            self.setUpdatesEnabled(False)
            try:
                # Glyph Studio holds a local palette for later status changes.
                glyph = self.pages.widget(1)
                refresh_palette = getattr(glyph, 'refresh_theme_palette', None)
                if callable(refresh_palette):
                    refresh_palette()
                warnings = live_theme.refresh(self, old, name, components)
                icons = theme.prepare_checkbox_icons(QtCore, QtGui, self.system_icon_font_family, M3_LIGHT)
                self.setStyleSheet(theme.shell_style(M3_LIGHT, self.ui_font_family, self.code_font_family, icons))
                self.compact_bar.setStyleSheet(theme.mini_style(M3_LIGHT, self.ui_font_family))
                self.paint_variable_availability()
                self.update_workspace_min_width()
                if warnings:
                    print('NghiaType live theme refresh warnings: ' + '; '.join(warnings[:10]))
            finally:
                self.setUpdatesEnabled(True)
                self.update()

        def apply_language(self, code):
            if code not in catalogs or code == self._active_language: return
            self.setUpdatesEnabled(False)
            try:
                warnings = live_language.refresh(self, code)
                self._active_language = code
                self.strings.clear(); self.strings.update(catalogs[code])
                self.update_workspace_min_width()
                if warnings: print('NghiaType live language warnings: ' + '; '.join(warnings[:10]))
            finally:
                self.setUpdatesEnabled(True); self.update()

        def open_studio_settings(self, *args):
            Q=QtGui; C=self.theme_colors; comp=self.components
            dialog=Q.QDialog(self); _nt_ui(dialog, 'setWindowTitle', _nt_tr('Settings')); comp.prepare_dialog(dialog,QtCore)
            dialog.setFixedWidth(520)
            root=Q.QVBoxLayout(dialog); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
            def band(name):
                f=Q.QFrame(); f.setObjectName(name); f.setStyleSheet('QFrame#%s{background:%s;border:0;}'%(name,C['surfaceContainerLow'])); return f
            head=band('settingsHeader'); head.setSizePolicy(Q.QSizePolicy.Preferred,Q.QSizePolicy.Fixed)
            h=Q.QVBoxLayout(head); h.setContentsMargins(20,8,20,8); h.setSpacing(0)
            h.addWidget(self.heading(_nt_tr('Settings'),18)); root.addWidget(head)
            body=Q.QWidget(); body.setStyleSheet('background:'+C['surfaceContainerLowest']+';'); l=Q.QVBoxLayout(body); l.setContentsMargins(20,18,20,18); l.setSpacing(12); root.addWidget(body)
            l.addWidget(self.heading(_nt_tr('Color Theme'),15)); grid=Q.QGridLayout(); grid.setSpacing(10); l.addLayout(grid)
            selected=[self._active_theme]; cards={}; swatches=[]
            def pick(name, apply=True):
                if apply and name != self._active_theme:
                    self.apply_color_theme(name)
                    preferences.setValue('theme',name); preferences.sync()
                    if preferences.status() != QtCore.QSettings.NoError:
                        Q.QMessageBox.warning(dialog,_nt_tr('Settings'),_nt_tr('Could not save theme preference. Please try again with Done.'))
                selected[0]=name
                for dot, color in swatches:
                    dot.setStyleSheet('background:%s;border:1px solid %s;border-radius:7px;'%(color,C['outlineVariant']))
                tick_pixmap=comp.checkbox_icon(QtCore,Q,self.system_icon_font_family,C,True,16).pixmap(QtCore.QSize(16,16))
                for key,(card,tick) in cards.items():
                    active=key==name
                    card.setStyleSheet('QPushButton#themeCard{background:%s;border:1px solid %s;border-radius:10px;} QPushButton#themeCard:hover{border-color:%s;}'%(C['primaryContainer'] if active else C['surfaceContainerLowest'], C['primary'] if active else C['outlineVariant'],C['primary']))
                    tick.setPixmap(tick_pixmap)
                    tick.setVisible(active)
            for i,name in enumerate(theme.THEMES):
                card=_nt_new(Q.QPushButton); card.setObjectName('themeCard'); card.setFixedHeight(66); card.setAutoDefault(False); card.clicked.connect(lambda *a,n=name:pick(n))
                row=Q.QVBoxLayout(card); row.setContentsMargins(10,8,10,8); row.setSpacing(5)
                dots=Q.QHBoxLayout(); dots.setSpacing(4); row.addLayout(dots)
                for k in ('primary','primaryContainer','surface'):
                    dot=_nt_new(Q.QLabel); dot.setFixedSize(15,15); dot.setProperty('ntLiveThemeSwatch',True); swatches.append((dot,palettes[name][k])); dot.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); dots.addWidget(dot)
                dots.addStretch(1); tick=_nt_new(Q.QLabel); tick.setFixedSize(16,16); tick.setPixmap(comp.checkbox_icon(QtCore,Q,self.system_icon_font_family,C,True,16).pixmap(QtCore.QSize(16,16))); tick.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); dots.addWidget(tick)
                label=self.paragraph('Default Plum' if name=='Tropical' else name); label.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents,True); row.addWidget(label); cards[name]=(card,tick); grid.addWidget(card,i//3,i%3)
            pick(selected[0],False)
            l.addSpacing(6); l.addWidget(self.heading(_nt_tr('Language'),15))
            lang=Q.QFrame(); lang.setObjectName('settingsLanguage'); lang.setStyleSheet('QFrame#settingsLanguage{background:%s;border:1px solid %s;border-radius:8px;}'%(C['surfaceContainerLowest'],C['outlineVariant'])); lr=Q.QHBoxLayout(lang); lr.setSpacing(0); lr.setContentsMargins(0,0,0,0)
            pending_language=self._active_language
            selected_language=[pending_language]; language_buttons={}
            def pick_language(code):
                if code != self._active_language:
                    self.apply_language(code)
                    preferences.setValue('language',code); preferences.sync()
                    if preferences.status() != QtCore.QSettings.NoError:
                        Q.QMessageBox.warning(dialog,_nt_tr('Settings'),_nt_tr('Could not save language preference. Please try again with Done.'))
                selected_language[0]=code
                for i,key in enumerate(('en','vi')):
                    widget=language_buttons[key]; active=key==code
                    widget.setChecked(active)
                    radius=('border-top-left-radius:7px;border-bottom-left-radius:7px;border-right:1px solid '+C['outlineVariant']+';') if i==0 else 'border-top-right-radius:7px;border-bottom-right-radius:7px;'
                    widget.setStyleSheet('QPushButton{border:0;border-radius:0;%sbackground:%s;color:%s;font-size:13px;font-weight:normal;}'%(radius,C['primary'] if active else C['surfaceContainerLowest'],C['onPrimary'] if active else C['outline']))
            for code,name in (('en','English'),('vi','Ti\u1ebfng Vi\u1ec7t')):
                button=_nt_new(Q.QPushButton, name); button.setFixedHeight(36); button.setAutoDefault(False); button.setCheckable(True)
                _nt_ui(button, 'setToolTip', _nt_tr('Language changes immediately.'))
                button.clicked.connect(lambda *a,k=code:pick_language(k)); language_buttons[code]=button; lr.addWidget(button,1)
            pick_language(pending_language)
            l.addWidget(lang)
            l.addWidget(self.heading(_nt_tr('.fea Backup Folder'),15))
            folder_row=Q.QHBoxLayout(); folder_row.setSpacing(comp.SPACE); folder=Q.QLineEdit(fea_folder()); folder.setFixedHeight(comp.ACTION); folder.setFont(self.theme.native_font(Q,self.ui_font_family,13,False)); folder.setStyleSheet('QLineEdit{background:%s;color:%s;border:1px solid %s;border-radius:8px;padding:0 10px;font-size:13px;}'%(C['surfaceContainerLowest'],C['onSurface'],C['outlineVariant'])); _nt_ui(folder, 'setPlaceholderText', _nt_tr('Choose a backup folder...')); folder.setReadOnly(True); folder_row.addWidget(folder,1)
            browse=_nt_new(Q.QPushButton, _nt_tr('Browse')); comp.button_style(browse,C); browse.setFixedHeight(comp.ACTION); comp.button_icon(browse,QtCore,Q,self.system_icon_font_family,'\uE838',C['primary']); folder_row.addWidget(browse); l.addLayout(folder_row)
            def choose_folder(*a):
                value=Q.QFileDialog.getExistingDirectory(dialog,_nt_tr('Choose .fea backup folder'),str(comp.read_value(folder,'text','') or ''))
                if value: _nt_ui(folder, 'setText', str(value))
            browse.clicked.connect(choose_folder)
            line=Q.QFrame(); line.setFixedHeight(1); line.setStyleSheet('background:'+C['outlineVariant']+';border:0;'); l.addWidget(line)
            data_row=Q.QHBoxLayout(); data_labels=Q.QVBoxLayout(); data_labels.setSpacing(2); data_labels.addWidget(self.heading(_nt_tr('.fea Backup Data'),15)); data_note=self.paragraph(''); data_labels.addWidget(data_note); data_row.addLayout(data_labels,1)
            clear_data=_nt_new(Q.QPushButton, _nt_tr('Clear Data')); comp.button_style(clear_data,C); comp.button_icon(clear_data,QtCore,Q,self.system_icon_font_family,'\uE74D',C['primary']); data_row.addWidget(clear_data); l.addLayout(data_row)
            def managed_files():
                return managed_fea_files(str(comp.read_value(folder,'text','') or ''))
            def update_data(*a):
                files=managed_files(); _nt_ui(data_note, 'setText', _nt_tr('%d files \u00b7 %.1f KB cached')%(len(files),sum(n for _,n in files)/1024.0)); clear_data.setEnabled(bool(files))
            def clear_files(*a):
                files=managed_files()
                if not files: return
                yes=Q.QMessageBox.question(dialog,_nt_tr('Clear .fea Backup Data'),_nt_tr('Delete %d unchanged .fea backups created by NghiaType in this folder? This cannot be undone.')%len(files),Q.QMessageBox.Yes|Q.QMessageBox.No,Q.QMessageBox.No)
                if yes!=Q.QMessageBox.Yes: return
                records=fea_registry(); failures=[]
                approved_paths={path for path,_ in files}
                for path,_ in managed_files():
                    if path not in approved_paths: continue
                    try: os.remove(path); records.pop(path,None)
                    except OSError as exc: failures.append(str(exc))
                preferences.setValue('fea_backups',json.dumps(records)); preferences.sync(); update_data()
                if preferences.status() != QtCore.QSettings.NoError: failures.append('Could not update the backup index.')
                if failures: Q.QMessageBox.warning(dialog,_nt_tr('Clear Data'),'\n'.join(failures))
            folder.textChanged.connect(update_data); clear_data.clicked.connect(clear_files); update_data()
            # Manual stable release check. Worker never touches PythonQt or font data.
            import queue
            import threading
            updater = load_exact_readonly_module(companion_script_hint('UpdateChecker.py'),
                'UpdateChecker.py', '_nghiatype_update_checker', ('check_latest_details',))
            update_line=Q.QFrame(); update_line.setFixedHeight(1); update_line.setStyleSheet('background:'+C['outlineVariant']+';border:0;'); l.addWidget(update_line)
            l.addWidget(self.heading(_nt_tr('Plugin Update'),15))
            installed_note=self.paragraph(_nt_tr('Installed version: %s') % PUBLIC_VERSION); l.addWidget(installed_note)
            update_status=self.paragraph(_nt_tr('Check for the latest stable release on GitHub.')); l.addWidget(update_status)
            update_row=Q.QHBoxLayout(); update_row.setSpacing(8); l.addLayout(update_row)
            check_update=_nt_new(Q.QPushButton, _nt_tr('Check for updates')); comp.button_style(check_update,C,True); check_update.setAutoDefault(False); check_update.setDefault(False); check_update.setFixedHeight(comp.SEGMENT); comp.button_icon(check_update,QtCore,Q,self.system_icon_font_family,'\uE72C',C['onPrimary'], gap=4); update_row.addWidget(check_update,1)
            download_update=_nt_new(Q.QPushButton, _nt_tr('Download update')); comp.button_style(download_update,C,True); download_update.setAutoDefault(False); download_update.setDefault(False); download_update.setFixedHeight(comp.SEGMENT); comp.button_icon(download_update,QtCore,Q,self.system_icon_font_family,'\uE896',C['onPrimary'], gap=4); update_row.addWidget(download_update,1); download_update.hide()
            view_release=_nt_new(Q.QPushButton, _nt_tr('View releases')); comp.button_style(view_release,C); view_release.setAutoDefault(False); view_release.setDefault(False); view_release.setFixedHeight(comp.SEGMENT); update_row.addWidget(view_release,1); view_release.hide()
            update_result=queue.Queue(); update_state={'url':updater.RELEASES_URL, 'download_url':'', 'deadline':0.0, 'worker':None, 'available':False}
            update_timer=QtCore.QTimer(dialog)
            def show_update_result(result):
                state, version, url, download_url = result
                update_state['url']=url
                update_state['download_url']=download_url if state=='available' else ''
                messages={
                    'available': _nt_tr('Update available: %s') % version,
                    'current': _nt_tr('You are up to date (%s).') % version,
                    'ahead': _nt_tr('Installed version is newer than the latest release (%s).') % version,
                    'not_found': _nt_tr('No public stable release found.'),
                    'limited': _nt_tr('GitHub is limiting or denying requests. Try again later.'),
                    'network': _nt_tr('Could not connect to GitHub. Try again.'),
                    'invalid': _nt_tr('Could not read a valid stable release.'),
                }
                _nt_ui(update_status,'setText',messages.get(state,messages['network']))
                update_state['available']=state=='available'
                has_download=bool(update_state['download_url'])
                download_update.setVisible(has_download)
                check_update.setVisible(not has_download)
                view_release.setVisible(update_state['available'])
            def poll_update(*a):
                try: result=update_result.get_nowait()
                except queue.Empty:
                    if time.monotonic() < update_state['deadline']: return
                    update_timer.stop(); show_update_result(('network','',updater.RELEASES_URL,'')); check_update.setEnabled(True); return
                update_timer.stop(); show_update_result(result); check_update.setEnabled(True)
            def check_now(*a):
                worker=update_state['worker']
                if worker is not None and worker.is_alive():
                    _nt_ui(update_status,'setText',_nt_tr('A previous request is still finishing. Try again shortly.')); return
                # Drop an expired result before starting another request.
                while True:
                    try: update_result.get_nowait()
                    except queue.Empty: break
                update_state['available']=False; update_state['download_url']=''; download_update.hide(); view_release.hide(); check_update.show()
                check_update.setEnabled(False); _nt_ui(update_status,'setText',_nt_tr('Checking for updates...'))
                update_state['deadline']=time.monotonic()+12
                def fetch():
                    try: result=updater.check_latest_details(PUBLIC_VERSION)
                    except Exception: result=('network','',updater.RELEASES_URL,'')
                    update_result.put(result)
                worker=threading.Thread(target=fetch,daemon=True); update_state['worker']=worker
                try: worker.start(); update_timer.start(150)
                except Exception: update_timer.stop(); show_update_result(('network','',updater.RELEASES_URL,'')); check_update.setEnabled(True)
            def open_release(*a):
                if not update_state['available']: return
                if not Q.QDesktopServices.openUrl(QtCore.QUrl(update_state['url'])):
                    _nt_ui(update_status,'setText',_nt_tr('Could not open the browser. Visit GitHub Releases manually.'))
            def open_download(*a):
                if not update_state['available'] or not update_state['download_url']: return
                if not Q.QDesktopServices.openUrl(QtCore.QUrl(update_state['download_url'])):
                    _nt_ui(update_status,'setText',_nt_tr('Could not open the browser. Visit GitHub Releases manually.'))
            update_timer.timeout.connect(poll_update); check_update.clicked.connect(check_now); download_update.clicked.connect(open_download); view_release.clicked.connect(open_release)
            dialog.finished.connect(lambda *a:update_timer.stop())
            foot=band('settingsFooter'); foot.setSizePolicy(Q.QSizePolicy.Preferred,Q.QSizePolicy.Fixed)
            fr=Q.QHBoxLayout(foot); fr.setContentsMargins(20,6,20,6); fr.setSpacing(8); root.addWidget(foot)
            fr.addStretch(1)
            done=_nt_new(Q.QPushButton, _nt_tr('Done')); comp.button_style(done,C,True); comp.button_icon(done,QtCore,Q,self.system_icon_font_family,'\uE8FB',C['onPrimary']); _nt_ui(done, 'setToolTip', _nt_tr('Save settings and close.')); done.setFixedHeight(comp.ACTION); fr.addWidget(done)
            def save(*a):
                preferences.setValue('theme',selected[0]); preferences.setValue('language',selected_language[0]); preferences.setValue('fea_backup_folder',str(comp.read_value(folder,'text','') or '')); preferences.sync()
                if preferences.status() != QtCore.QSettings.NoError:
                    Q.QMessageBox.warning(dialog,_nt_tr('Settings'),_nt_tr('Could not save preferences. Please try again.')); return
                dialog.accept()
            done.clicked.connect(save)
            execute=getattr(dialog,'exec_',None) or getattr(dialog,'exec',None)
            if execute is not None: execute()
            else: self._settings_dialog=dialog; dialog.show()

        def toggle_sidebar(self, *args):
            self.set_sidebar_collapsed(not self.sidebar_collapsed)

        def set_sidebar_collapsed(self, collapsed):
            """Collapse only the navigation rail; never recreate the workspace."""
            self.sidebar_collapsed = bool(collapsed)
            mini = self.sidebar_collapsed
            self.shell_sidebar.setFixedWidth(56 if mini else self.components.SIDEBAR)
            for widget in (self.sidebar_brand_text, self.sidebar_context,
                           self.sidebar_runtime, self.sidebar_settings):
                widget.setVisible(not mini)
            self.sidebar_brand_row.setContentsMargins(12, 7, 12 if mini else 8, 7)
            self.sidebar_nav_layout.setContentsMargins(6 if mini else 8, 8, 6 if mini else 8, 8)
            for title, row in zip(self.nav_titles, self.sidebar_nav_rows):
                title.setVisible(not mini)
                row.setContentsMargins(7, 3, 7, 3)
            _nt_ui(self.sidebar_toggle, 'setToolTip', _nt_tr("Expand sidebar") if mini else _nt_tr("Collapse sidebar"))
            if self.system_icon_font_family:
                self.sidebar_toggle.setFont(theme.native_font(QtGui, self.system_icon_font_family, 14))
                self.sidebar_toggle.setStyleSheet('font-family:"' + self.system_icon_font_family + '";font-size:14px;')
                # Segoe Fluent: ChevronRight / ChevronLeft.
                _nt_ui(self.sidebar_toggle, 'setText', "\uE76C" if mini else "\uE76B")
            else:
                _nt_ui(self.sidebar_toggle, 'setText', ">" if mini else "<")
            self.sidebar_compat_title.setVisible(not mini)
            self.sidebar_compat_note.setVisible(not mini)
            self.sidebar_compat.setVisible(self._fl9_notice)
            self.reflow_kerning_toolbar()
            self.update_workspace_min_width()

        def update_workspace_min_width(self):
            """Keep the horizontal resize floor above the layout's real minimum.

            The original height remains fixed. Lazy pages and language changes
            may raise the floor rather than hide or clip a control.
            """
            if self.compact_mode or not hasattr(self, 'shell_right'):
                return
            try:
                self.shell_layout.invalidate()
                self.shell_layout.activate()
                hint = read_qt_value(self.shell_layout, 'minimumSize')
                minimum = max(self._workspace_min_width,
                              int(read_qt_value(hint, 'width', 0)))
            except Exception:
                minimum = self._workspace_min_width
            self.setMinimumWidth(minimum)

        def reflow_kerning_toolbar(self):
            """Match HTML flex-wrap without clipping controls on compact screens."""
            toolbar = getattr(self, "kerning_toolbar", None)
            if toolbar is not None:
                width = int(read_qt_value(self, "width", 1200)) - (56 if self.sidebar_collapsed else self.components.SIDEBAR) - 2*self.components.PAGE - 4
                try:
                    metrics_layout = read_qt_value(self.native_metrics_band, "layout")
                    metrics_layout.invalidate()
                    self.native_metrics_band.updateGeometry()
                except Exception:
                    pass
                toolbar.reflow(width)

        def resizeEvent(self, event):
            QtGui.QDialog.resizeEvent(self, event)
            if hasattr(self, "sidebar_collapsed") and not self.compact_mode:
                self.reflow_kerning_toolbar()

        def changeEvent(self, event):
            """Map the native titlebar minimize to the visible compact panel.

            FontLab turns a normally minimized QDialog into a tiny Windows
            icon. Defer the restore/resize until the Qt window-state change
            is complete so the native titlebar '-' and the compact panel
            behave as one control.
            """
            QtGui.QDialog.changeEvent(self, event)
            try:
                is_state_change = (read_qt_value(event, 'type') ==
                                   QtCore.QEvent.WindowStateChange)
                is_minimized = bool(read_qt_value(self, 'isMinimized', False))
                if (is_state_change and is_minimized and
                        hasattr(self, 'compact_mode') and
                        not self._native_compact_pending):
                    self._native_compact_pending = True
                    QtCore.QTimer.singleShot(0, self._finish_titlebar_minimize)
            except Exception as exc:
                # A missed native event must not break the main GUI or font.
                try:
                    print('NghiaType titlebar compact warning: %s: %s' % (
                        type(exc).__name__, exc))
                except Exception:
                    pass

        def _finish_titlebar_minimize(self):
            self._native_compact_pending = False
            try:
                # Undo native minimization (tiny pill), then show our
                # draggable NghiaType bar instead. Do not touch the font.
                self.showNormal()
                if not self.compact_mode:
                    self.compact_window()
                self.show()
            except Exception as exc:
                print('NghiaType compact warning: %s: %s' % (
                    type(exc).__name__, exc))

        def compact_window(self):
            """Reuse the live dialog and keep all workspace widgets/state."""
            if self.compact_mode:
                return
            rect = read_qt_value(self, 'geometry')
            self.restore_geometry = (
                int(read_qt_value(rect, 'x', 0)), int(read_qt_value(rect, 'y', 0)),
                int(read_qt_value(rect, 'width', 1200)), int(read_qt_value(rect, 'height', 760)))
            self.compact_mode = True
            self.shell_sidebar.hide()
            self.shell_right.hide()
            self.setMinimumSize(0, 0)
            self.compact_bar.show()
            self._expanded_flags = read_qt_value(self, 'windowFlags')
            try:
                self.setWindowFlags(self._expanded_flags | QtCore.Qt.FramelessWindowHint)
            except Exception as exc:
                print('Mini frame fallback: ' + str(exc))
            self.refresh_mini()
            self.setMaximumSize(572, 46)
            self.setMinimumSize(572, 46)
            self.resize(572, 46)
            _nt_ui(self, 'setWindowTitle', 'NghiaType')
            self.show()
            self.raise_()

        def restore_window(self):
            if not self.compact_mode:
                return
            self.compact_mode = False
            self.compact_bar.hide()
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            if self._expanded_flags is not None:
                try:
                    self.setWindowFlags(self._expanded_flags)
                except Exception as exc:
                    print('Restore frame warning: ' + str(exc))
            self.shell_sidebar.show()
            self.shell_right.show()
            self.setFixedHeight(self._workspace_size[1])
            self.update_workspace_min_width()
            rect = self.restore_geometry
            if rect is not None:
                self.resize(rect[2], self._workspace_size[1])
                self.move(rect[0], rect[1])
            else:
                self.resize(*self._workspace_size)
            _nt_ui(self, 'setWindowTitle', 'NghiaType Plugin | ' + SHELL_VERSION)
            self.show()
            self.raise_()
            self.refresh_context()

        def refresh_mini(self):
            if hasattr(self, 'mini_ui'):
                index = int(read_qt_value(self.pages, 'currentIndex', 0))
                snap = current_font_context(fontlab)
                self.mini_ui.sync_mini(self, index, snap['master'])

        def quick_scan(self):
            """Expand before the existing scan action; never call a writer."""
            index = int(read_qt_value(self.pages, 'currentIndex', 0))
            if index not in (0, 1, 2, 3, 4, 5, 6):
                return
            if index == 6 and not self.refresh_variable_availability():
                return
            self.restore_window()
            if index == 0:
                self.run_kerning_tab_action()
            else:
                button = (getattr(self.pages.widget(1), 'scan_button', None) if index == 1 else
                          getattr(self, '_opentype_scan_button', None) if index == 2 else
                          getattr(self, '_repertoire_coverage_scan', None) if index == 3 else
                          getattr(self, '_metrics_scan_button', None) if index == 4 else
                          getattr(self, '_audit_scan_button', None) if index == 5 else
                          getattr(self, '_variable_scan_button', None))
                if button is not None and read_qt_value(button, 'isEnabled', False):
                    button.click()

        def poll_variable_context(self):
            if read_qt_value(self, 'isVisible', False):
                self.refresh_variable_availability()

        def paint_variable_availability(self):
            """Restore the regular system icon when unlocked; gray the child labels too."""
            index = 6
            locked = bool(getattr(self, '_variable_lock_reason', None))
            glyph, family, pixels = self.nav_icon_specs[index]
            if locked:
                glyph = WINDOWS_LOCK_GLYPH if (self.system_icon_font_family or sys.platform.startswith('win')) else "\u25a0"
            active = not locked and int(read_qt_value(self.pages, 'currentIndex', -1)) == index
            color = M3_LIGHT['onPrimary'] if active else M3_LIGHT['outline']
            title_color = M3_LIGHT['outline'] if locked else (M3_LIGHT['onPrimary'] if active else M3_LIGHT['onSurfaceVariant'])
            _nt_ui(self.nav_badges[index], 'setText', glyph)
            self.nav_badges[index].setStyleSheet(('background:transparent;color:%s;border:0;font-weight:normal;' % color) + self.nav_icon_styles[index])
            self.nav_titles[index].setStyleSheet('background:transparent;border:0;font-size:13px;font-weight:normal;color:%s;' % title_color)
            mini = self.mini_buttons[index]
            _nt_ui(mini, 'setText', glyph)
            # Preserve the system icon font; set a disabled color only while locked.
            style = 'font-family:"%s";font-size:%dpx;font-weight:normal;' % (family, pixels)
            if locked:
                style += 'color:%s;' % M3_LIGHT['outline']
            mini.setStyleSheet(style)

        def refresh_variable_availability(self):
            reason = variable_workspace_lock_reason(fontlab)
            if reason == self._variable_lock_reason:
                return not reason
            self._variable_lock_reason = reason
            button = self.nav_buttons[6]
            mini = self.mini_buttons[6]
            for widget in (button, mini):
                widget.setEnabled(not reason)
            _nt_ui(button, 'setToolTip', _nt_tr(reason) if reason else _nt_tr('module.variable') + ' - ' + _nt_tr('Variable font quality checks'))
            _nt_ui(mini, 'setToolTip', _nt_tr(reason) if reason else _nt_tr('module.variable'))
            if reason and int(read_qt_value(self.pages, 'currentIndex', -1)) == 6:
                self.navigate_to(0)
            self.paint_variable_availability()
            return not reason

        def navigate_to(self, index):
            """Sidebar navigation only; never starts a scan or applies data."""
            if index < 0 or index >= len(self.nav_buttons):
                return
            if index == 6 and not self.refresh_variable_availability():
                return
            factory = self._lazy_pages.get(index)
            if factory is not None:
                old = self.pages.widget(index)
                try:
                    page = factory()
                except Exception as exc:
                    print(traceback.format_exc())
                    page = QtGui.QWidget(); lay = QtGui.QVBoxLayout(page)
                    lay.addWidget(self.paragraph("Workspace unavailable: " + str(exc)))
                self.pages.removeWidget(old)
                self.pages.insertWidget(index, page)
                old.deleteLater()
                self._lazy_pages.pop(index, None)
            previous = int(read_qt_value(self.pages, "currentIndex", -1))
            self.pages.setCurrentIndex(index)
            if index == 5 and previous != 5 and hasattr(self, "_invalidate_font_audit"):
                self._invalidate_font_audit()
            if index == 7 and hasattr(self, "_refresh_reports"):
                self._refresh_reports()
            for current, button in enumerate(self.nav_buttons):
                active = current == index
                button.setChecked(active)
                self.nav_badges[current].setStyleSheet(
                    ("background:transparent;color:%s;border:0;font-weight:normal;" %
                     (M3_LIGHT["onPrimary"] if active else M3_LIGHT["outline"])) +
                    self.nav_icon_styles[current]
                )
                self.nav_titles[current].setStyleSheet(
                    "background:transparent;border:0;font-size:13px;font-weight:normal;color:%s;" %
                    (M3_LIGHT["onPrimary"] if active else M3_LIGHT["onSurfaceVariant"])
                )

            self.paint_variable_availability()
            self.update_workspace_min_width()
            self.refresh_mini()

        def align_native_bands(self):
            """Align the sidebar brand and Kerning header without inflating metrics."""
            self.sidebar_brand.setFixedHeight(self.components.HEADER)
            self.native_top_band.setFixedHeight(self.components.HEADER)

        def toggle_native_workspace(self):
            """Give class/glyph tables more height without changing font state."""
            expanded = not getattr(self, "native_workspace_expanded", False)
            self.native_workspace_expanded = expanded
            self.native_lower_container.setVisible(not expanded)
            _nt_ui(self.native_expand_button, 'setText', 
                _nt_tr("Show Preview / Apply") if expanded else _nt_tr("Expand workspace")
            )

        def prepare_report_title_bar(self, dialog):
            """Keep the native close X, without Qt's unused Windows ? hint."""
            self.components.prepare_dialog(dialog, QtCore)

        def toggle_native_report(self):
            """Open secondary technical details without a bottom workspace bar."""
            dialog = QtGui.QDialog(self)
            _nt_ui(dialog, 'setWindowTitle', _nt_tr("Native Classes / Report"))
            self.prepare_report_title_bar(dialog)
            dialog.resize(740, 470)
            column = QtGui.QVBoxLayout(dialog)
            column.setContentsMargins(18, 16, 18, 16)
            column.setSpacing(11)
            column.addWidget(self.heading(_nt_tr("Native scan report"), 13))
            column.addWidget(self.paragraph(
                _nt_tr("Read-only details for this scan. Export JSON if you "
                "need the full technical record.")
            ))
            report = QtGui.QPlainTextEdit()
            report.setReadOnly(True)
            report.setPlainText(str(read_qt_value(
                self.native_diagnostics, "toPlainText", ""
            ) or ""))
            column.addWidget(report, 1)
            actions = QtGui.QHBoxLayout()
            actions.addStretch(1)
            export = _nt_new(QtGui.QPushButton, _nt_tr("Export JSON"))
            export.setEnabled(self.native_snapshot is not None)
            export.clicked.connect(
                lambda *args: self.safe_native(self.export_native_report)
            )
            actions.addWidget(export)
            close = _nt_new(QtGui.QPushButton, _nt_tr("Close"))
            # QPushButton.clicked(bool) must not be passed to QDialog.accept().
            close.clicked.connect(lambda *args: dialog.accept())
            actions.addWidget(close)
            column.addLayout(actions)
            execute = getattr(dialog, "exec_", None)
            if not callable(execute):
                execute = getattr(dialog, "exec", None)
            if callable(execute):
                execute()
            else:
                # Some FontLab builds expose only modeless QDialog.show().
                self.native_report_dialog = dialog
                dialog.show()

        def show_readonly_details_dialog(self, title, description, details):
            """Secondary report dialog shared by Cross-check and OT Sync."""
            dialog = QtGui.QDialog(self)
            _nt_ui(dialog, 'setWindowTitle', title)
            self.prepare_report_title_bar(dialog)
            dialog.resize(740, 470)
            column = QtGui.QVBoxLayout(dialog)
            column.setContentsMargins(18, 16, 18, 16)
            column.setSpacing(11)
            column.addWidget(self.heading(title, 13))
            column.addWidget(self.paragraph(description))
            report = QtGui.QPlainTextEdit()
            report.setReadOnly(True)
            report.setPlainText(str(details or ""))
            column.addWidget(report, 1)
            close_row = QtGui.QHBoxLayout()
            close_row.addStretch(1)
            close = _nt_new(QtGui.QPushButton, _nt_tr("Close"))
            close.clicked.connect(lambda *args: dialog.accept())
            close_row.addWidget(close)
            column.addLayout(close_row)
            execute = getattr(dialog, "exec_", None)
            if not callable(execute):
                execute = getattr(dialog, "exec", None)
            if callable(execute):
                execute()
            else:
                self.secondary_report_dialog = dialog
                dialog.show()

        def set_native_latest(self, message):
            """Always display the latest preview event, even when collapsed."""
            _nt_ui(self.native_latest_line, 'setText', "Latest: " + message)
            _nt_ui(self.native_latest_line, 'setToolTip', message)
            self.refresh_kerning_guidance()

        def make_card(self, name, background, border, radius):
            frame = QtGui.QFrame()
            frame.setObjectName(name)
            frame.setStyleSheet(
                "QFrame#%s{background:%s;border:1px solid %s;"
                "border-radius:%dpx;}" % (name, background, border,
                                          min(radius, 14))
            )
            return frame

        def confirm_glyph_additions(self, title, details, count,
                                    acknowledgement, action_label=None):
            """One explicit confirmation with a required tick, like the UX demo.

            This is UI consent only. Native/OT writers MUST still run their
            live font guards, fresh preflight and exact post-write readback.
            Dialog rejection (including window close) never authorizes a write.
            """
            dialog = QtGui.QDialog(self)
            _nt_ui(dialog, 'setWindowTitle', _nt_tr("NghiaType | Confirm changes"))
            # The test FontLab window has no use for the standard Windows '?'
            # context-help button. Leave its normal close X intact.
            title_bar = getattr(self, "prepare_report_title_bar", None)
            if callable(title_bar):
                title_bar(dialog)
            dialog.setMinimumWidth(550)
            dialog.setModal(True)
            container = QtGui.QVBoxLayout(dialog)
            container.setContentsMargins(22, 23, 22, 20)
            container.setSpacing(14)

            heading = self.heading(title, 13)
            heading.setWordWrap(True)
            container.addWidget(heading)

            # Do not flatten risk, destination and action into one long block.
            # Each operation has a short summary and an unmistakable backup
            # or changed-memberships callout, matching the HTML UX prototype.
            is_opentype = "OpenType" in title
            context = self.paragraph(details[0] if details else "")
            container.addWidget(context)
            if is_opentype:
                introduction = self.paragraph(
                    _nt_tr("First, NghiaType will save a separate .fea backup of "
                    "your current OpenType kern feature.")
                )
                container.addWidget(introduction)
                backup_destination = self.paragraph(
                    (_nt_tr("BACKUP FOLDER: %s\n") % fea_folder() if fea_folder() else
                     _nt_tr("NEXT: Choose where to save the .fea backup.\n")) +
                    _nt_tr("This is a copy of the kern feature, NOT the font file.")
                )
                backup_destination.setWordWrap(True)
                backup_destination.setStyleSheet(
                    "background:%s;color:%s;border:1px solid %s;"
                    "border-radius:9px;padding:15px;"
                    "font-size:12px;" % (
                        M3_LIGHT["surfaceContainerLow"],
                        M3_LIGHT["onSurface"], M3_LIGHT["outlineVariant"]
                    )
                )
                container.addWidget(backup_destination)
                result_text = details[3] if len(details) > 3 else ""
                container.addWidget(self.paragraph(result_text))
            else:
                summary_text = "\n".join(details[1:3])
                summary = self.paragraph(summary_text)
                summary.setWordWrap(True)
                summary.setStyleSheet(
                    "background:%s;color:%s;border:1px solid %s;"
                    "border-radius:9px;padding:17px;font-size:12px;" % (
                        M3_LIGHT["surfaceContainerLow"],
                        M3_LIGHT["onSurface"], M3_LIGHT["outlineVariant"]
                    )
                )
                container.addWidget(summary)

            consent = _nt_new(QtGui.QCheckBox, _nt_tr(acknowledgement))
            consent.setChecked(False)
            consent.setStyleSheet(
                "QCheckBox{background:%s;color:%s;padding:15px;"
                "border:1px solid %s;border-radius:9px;"
                "font-weight:bold;}" % (
                    M3_LIGHT.get("surfaceContainerLowest", "#FFFFFF"),
                    M3_LIGHT["onSurface"], M3_LIGHT["outlineVariant"]
                )
            )
            container.addWidget(consent)
            helper = self.paragraph(
                _nt_tr("Tick the box to continue. If verification fails, close "
                "this font without saving.")
            )
            container.addWidget(helper)

            actions = QtGui.QHBoxLayout()
            actions.addStretch(1)
            cancel = _nt_new(QtGui.QPushButton, _nt_tr("Cancel"))
            confirm = _nt_new(QtGui.QPushButton, 
                action_label if action_label else (
                    (_nt_tr("Backup") if fea_folder() else _nt_tr("Choose backup location..."))
                    if is_opentype else
                    _nt_tr("Add %d glyph%s") % (count, _nt_plural(count, 's'))
                )
            )
            confirm.setObjectName("nativeApply")
            confirm.setEnabled(False)
            cancel.setDefault(True)
            actions.addWidget(cancel)
            actions.addWidget(confirm)
            container.addLayout(actions)

            approved = [False]

            def on_tick(*args):
                confirm.setEnabled(bool(read_qt_value(
                    consent, "isChecked", False
                )))

            def on_confirm(*args):
                if bool(read_qt_value(consent, "isChecked", False)):
                    approved[0] = True
                    dialog.accept()

            def on_cancel(*args):
                dialog.reject()

            consent.toggled.connect(on_tick)
            confirm.clicked.connect(on_confirm)
            cancel.clicked.connect(on_cancel)
            # Keep PythonQt signal callbacks alive throughout the modal loop.
            callbacks = (on_tick, on_confirm, on_cancel)
            execute = getattr(dialog, "exec_", None)
            if not callable(execute):
                execute = getattr(dialog, "exec", None)
            if not callable(execute):
                raise RuntimeError(
                    "FontLab cannot open the confirmation dialog; no changes made."
                )
            execute()
            return approved[0] and bool(read_qt_value(
                consent, "isChecked", False
            ))

        def heading(self, text, size=16, color=None):
            label = _nt_new(QtGui.QLabel, _nt_tr(text))
            pixels = {9:11, 10:16, 11:16, 12:16, 13:16, 14:22, 16:22}.get(size, size)
            label.setFont(theme.native_font(QtGui, self.ui_font_family, pixels, True))
            label.setStyleSheet(
                "color:%s;background:transparent;border:0;font-size:%dpx;font-weight:bold;" %
                (color or M3_LIGHT["primary"], pixels)
            )
            return label

        def paragraph(self, text):
            label = _nt_new(QtGui.QLabel, _nt_tr(text))
            label.setWordWrap(True)
            label.setFont(theme.native_font(QtGui, self.ui_font_family, 12))
            label.setStyleSheet(
                "color:%s;background:transparent;border:0;font-size:12px;font-weight:normal;" %
                M3_LIGHT["onSurfaceVariant"]
            )
            return label

        def configure_tree_columns(self, table, fixed_widths, stretch_columns):
            """Share spare panel width without hiding glyph data offscreen.

            FontLab 8/9 ship different Qt header bindings; a missing resize
            method falls back to readable default column widths.
            """
            for index, width in enumerate(fixed_widths):
                table.setColumnWidth(index, width)
            header = read_qt_value(table, "header")
            if header is None:
                return
            try:
                header.setStretchLastSection(False)
                resize = getattr(header, "setSectionResizeMode", None)
                if resize is None:
                    resize = getattr(header, "setResizeMode", None)
                stretch = getattr(QtGui.QHeaderView, "Stretch", None)
                fixed = getattr(QtGui.QHeaderView, "Fixed", None)
                if not callable(resize) or stretch is None or fixed is None:
                    return
                for index in range(len(fixed_widths)):
                    resize(index, stretch if index in stretch_columns else fixed)
            except Exception:
                # Column resizing is visual only; never block Scan/Preview.
                pass

        def kerning_studio_page(self):
            """One shared desktop workspace for three manual kerning steps.

            Move the already-built Native header and metrics above the tabs.
            No scanning or writing happens merely by switching tabs.
            """
            native = self.native_page()
            # The title carries the stable one-line product purpose. Step
            # instructions live separately in the contextual guidance card.
            self.kerning_description.setVisible(True)
            native_layout = read_qt_value(native, "layout")
            for band in (self.native_top_band, self.native_metrics_band):
                native_layout.removeWidget(band)

            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            layout.addWidget(self.native_top_band)
            layout.addWidget(self.native_metrics_band)

            # A separate workflow band mirrors the HTML reference: the tab
            # group has its own outlined surface and breathing room. It does
            # not share the metric strip's separator or the workbench cards.
            self.kerning_tabs = QtGui.QStackedWidget()
            self.kerning_tabs.setObjectName("kerningWorkflowPages")
            self.kerning_tabs.addWidget(native)
            self.kerning_tabs.addWidget(self.opentype_kern_audit_page())
            self.kerning_tabs.addWidget(self.opentype_sync_page())

            workflow_band = QtGui.QFrame()
            workflow_band.setObjectName("kerningWorkflowBand")
            self.kerning_workflow_band = workflow_band
            workflow_row = QtGui.QHBoxLayout(workflow_band)
            workflow_row.setContentsMargins(18, 10, 18, 10)
            workflow_row.setSpacing(12)
            segment = self.make_card(
                "kerningWorkflowSegment", M3_LIGHT["surfaceContainerLow"],
                M3_LIGHT["outlineVariant"], 10
            )
            self.kerning_workflow_segment = segment
            segment_row = QtGui.QHBoxLayout(segment)
            segment_row.setContentsMargins(5, 5, 5, 5)
            segment_row.setSpacing(6)
            self.kerning_step_buttons = []
            for index, caption in enumerate((
                "01  Native classes", "02  Cross-check", "03  OpenType sync"
            )):
                step = _nt_new(QtGui.QPushButton, _nt_tr(caption))
                step.setObjectName("kerningStep")
                step.setCheckable(True)
                step.setMinimumHeight(36)
                step_clicked = lambda *args, target=index: (
                    self.kerning_tabs.setCurrentIndex(target)
                )
                step.clicked.connect(step_clicked)
                self.connections.append((step.clicked, step_clicked))
                self.kerning_step_buttons.append(step)
                segment_row.addWidget(step)
            workflow_row.addWidget(segment)
            workflow_row.addStretch(1)
            self.ot_sync_toolbar = QtGui.QWidget()
            sync_tools = QtGui.QHBoxLayout(self.ot_sync_toolbar)
            sync_tools.setContentsMargins(0, 0, 0, 0)
            sync_tools.setSpacing(8)
            sync_tools.addWidget(self.ot_sync_fea_button)
            sync_tools.addWidget(self.ot_sync_report_button)
            workflow_row.addWidget(self.ot_sync_toolbar)
            self.ot_sync_toolbar.hide()
            layout.addWidget(workflow_band)

            # A small contextual message mirrors the user's UX prototype.
            # It explains the next action without duplicating an entire
            # Select -> Confirm -> Add progress indicator.
            guidance_wrap = QtGui.QWidget()
            self.kerning_guidance_wrap = guidance_wrap
            guidance_wrap_layout = QtGui.QHBoxLayout(guidance_wrap)
            guidance_wrap_layout.setContentsMargins(18, 8, 18, 5)
            guidance_wrap_layout.setSpacing(0)
            self.kerning_guidance_band = QtGui.QFrame()
            self.kerning_guidance_band.setObjectName("kerningGuidanceBand")
            guidance_row = QtGui.QHBoxLayout(self.kerning_guidance_band)
            guidance_row.setContentsMargins(13, 9, 13, 9)
            guidance_row.setSpacing(12)
            # Semantic context sits in one small icon. The card itself stays
            # white so its warning/success state never competes with the CTA.
            self.kerning_guidance_icon = _nt_new(QtGui.QLabel, "i")
            self.kerning_guidance_icon.setObjectName("kerningGuidanceIcon")
            self.kerning_guidance_icon.setFixedSize(30, 30)
            self.kerning_guidance_icon.setAlignment(QtCore.Qt.AlignCenter)
            self.kerning_guidance_regular_font = theme.native_font(QtGui, self.ui_font_family, 16, True)
            self.kerning_guidance_icon.setFont(
                self.kerning_guidance_regular_font
            )
            guidance_row.addWidget(self.kerning_guidance_icon)
            guidance_copy = QtGui.QVBoxLayout()
            self.kerning_guidance_copy = guidance_copy
            guidance_copy.setContentsMargins(0, 0, 0, 0)
            guidance_copy.setSpacing(3)
            self.kerning_guidance_title = self.heading(_nt_tr("Start here"), 11)
            self.kerning_guidance_title.setFont(theme.native_font(QtGui, self.ui_font_family, 14, True))
            guidance_copy.addWidget(self.kerning_guidance_title)
            self.kerning_guidance_text = self.paragraph(
                _nt_tr("Scan Native classes to find glyphs you can add.")
            )
            self.kerning_guidance_text.setWordWrap(True)
            guidance_copy.addWidget(self.kerning_guidance_text)
            guidance_row.addLayout(guidance_copy, 1)
            self.kerning_guidance_other = _nt_new(QtGui.QPushButton, _nt_tr("Scan again"))
            self.kerning_guidance_other.setObjectName("kerningGuidanceOther")
            self.kerning_guidance_other.setVisible(False)
            self.kerning_guidance_other_action = None
            other_clicked = lambda *args: self.run_kerning_guidance_action(
                self.kerning_guidance_other_action
            )
            self.kerning_guidance_other.clicked.connect(other_clicked)
            self.connections.append(
                (self.kerning_guidance_other.clicked, other_clicked)
            )
            guidance_row.addWidget(self.kerning_guidance_other)
            self.kerning_guidance_next = _nt_new(QtGui.QPushButton, 
                _nt_tr("Scan Native classes")
            )
            self.kerning_guidance_next.setObjectName("kerningGuidanceNext")
            self.kerning_guidance_next.setVisible(False)
            self.kerning_guidance_action = None
            continue_clicked = lambda *args: self.run_kerning_guidance_action(
                self.kerning_guidance_action
            )
            self.kerning_guidance_next.clicked.connect(continue_clicked)
            self.connections.append(
                (self.kerning_guidance_next.clicked, continue_clicked)
            )
            guidance_row.addWidget(self.kerning_guidance_next)
            guidance_wrap_layout.addWidget(self.kerning_guidance_band, 1)
            layout.addWidget(self.native_language_band)
            layout.addWidget(guidance_wrap)
            layout.addWidget(self.kerning_tabs, 1)

            # Scan / Compare / Find are surfaced through the guidance card.
            # Keep the old header action signal wired, but never display its
            # duplicate button: a fresh Native scan used to make it jump into
            # the top-right corner after a completed OpenType sync round.
            self.ot_audit_scan_button.setVisible(False)
            self.ot_sync_build_button.setVisible(False)
            action_clicked = lambda *args: self.run_kerning_tab_action()
            tab_changed = lambda index: self.update_kerning_tab_header(index)
            self.native_scan_button.clicked.connect(action_clicked)
            self.kerning_tabs.currentChanged.connect(tab_changed)
            self.connections.extend([
                (self.native_scan_button.clicked, action_clicked),
                (self.kerning_tabs.currentChanged, tab_changed),
            ])
            self.update_kerning_tab_header(0)
            return page

        def install_kerning_visual_layout(self):
            """Load the optional visual-only Kerning companion from the module folder.

            Do not block the working Native/Cross-check/OT writers when the
            appearance module isn't installed or cannot render on PythonQt.
            """
            filename = "KerningUI.py"
            paths = [companion_script_hint(filename)]
            glyph_dir = str(getattr(self, "_glyph_module_directory", "") or "")
            if glyph_dir:
                paths.append(os.path.join(glyph_dir, filename))
            paths.append(os.path.join(os.getcwd(), filename))
            path = next((p for p in paths if p and os.path.isfile(p)), "")
            if not path:
                print("Kerning UI layout optional module not found; "
                      "retaining the original layout: " + filename)
                return
            try:
                ui = load_exact_readonly_module(
                    path, filename, "_nghiatype_kerning_layout_ui",
                    ("install_kerning_layout",)
                )
                kerning_page = self.pages.widget(0)
                ui.install_kerning_layout(
                    self, kerning_page, read_qt_value(kerning_page, "layout"),
                    QtCore, QtGui, M3_LIGHT
                )
            except Exception as exc:
                print("Kerning UI-only layout skipped: " + str(exc))

        def hide_workflow_table_headers(self):
            """Hide redundant column-label strips in all three work steps.

            Columns and native QTreeWidgetItem checkboxes remain unchanged:
            this is presentation-only and cannot change selected memberships.
            Reapply after scans because FontLab/PythonQt may refresh headers
            while changing labels for a readback-only result.
            """
            for table in (
                self.native_class_table, self.native_glyph_table,
                self.ot_audit_table, self.ot_audit_glyph_table,
                self.ot_sync_class_table, self.ot_sync_glyph_table,
            ):
                try:
                    table.setHeaderHidden(True)
                except Exception:
                    pass
                try:
                    header = read_qt_value(table, "header")
                    if header is not None:
                        header.hide()
                except Exception:
                    pass
                self.style_workflow_table(
                    table,
                    table in (self.native_class_table, self.native_glyph_table)
                    and bool(self.native_selection_locked or
                             self.native_cycle_applied or
                             self.native_write_failed or self.ot_write_failed)
                )
            # With no column-heading strip, every row should read like a
            # compact HTML list. Keep hidden diagnostic fields in the items.
            for table, columns in (
                (self.native_glyph_table, (2, 3, 4)),
                (self.ot_audit_table, (1,)),
                (self.ot_audit_glyph_table, (1,)),
                (self.ot_sync_class_table, (1,)),
            ):
                for column in columns:
                    try:
                        table.setColumnHidden(column, True)
                    except Exception:
                        pass

        def style_workflow_table(self, table, dimmed=False):
            """Flat, separated list rows inside the existing rounded cards.

            The cards carry the corner radius; the inner QTreeWidgets must
            not draw a second rounded outline after their headers are hidden.
            Qt still paints its own native checkbox indicators.
            """
            # A locked list must not turn its entire rectangular viewport
            # pink inside a rounded white card. Lock is communicated by
            # disabled controls, muted text and the separate lock banner.
            surface = M3_LIGHT["surfaceContainerLowest"]
            ink = (M3_LIGHT["outline"] if dimmed else
                   M3_LIGHT["onSurface"])
            selected_surface = (M3_LIGHT["surfaceContainer"] if dimmed else
                                M3_LIGHT["primaryContainer"])
            selected_ink = (M3_LIGHT["outline"] if dimmed else
                            M3_LIGHT["onPrimaryContainer"])
            browse_left = table in (self.native_class_table, self.ot_audit_table, self.ot_sync_class_table)
            table.setAlternatingRowColors(not browse_left)
            if browse_left:
                table.setMouseTracking(True)
            # Audit rows contain real cell widgets. Vertical item padding
            # reduces the cell's available rectangle and clips their badges.
            audit_rows = table is getattr(self, "ot_audit_table", None)
            row_padding = "0px 4px" if browse_left else "0px 8px"
            row_height = "min-height:%dpx;" % (self.components.ROW + (4 if browse_left else 0))
            table.setFont(theme.native_font(QtGui, self.ui_font_family, self.components.ROW_TEXT))
            table.setStyleSheet(
                "QTreeWidget{background:%s;color:%s;border:0;"
                "border-radius:0;outline:none;"
                "alternate-background-color:%s;"
                "selection-background-color:%s;}"
                "QTreeWidget::item{color:%s;"
                "padding:%s;%sfont-size:13px;border-bottom:1px solid %s;}"
                "QTreeWidget::item:selected{background:%s;color:%s;"
                "border-bottom:1px solid %s;}" % (
                    surface, ink, M3_LIGHT["surfaceContainerLow"], selected_surface, ink,
                    row_padding, row_height, M3_LIGHT["surfaceContainerHigh"], selected_surface,
                    selected_ink, M3_LIGHT["outlineVariant"]
                ) + (self.components.browse_row_rules("QTreeWidget", dimmed) if browse_left else "")
            )
        def update_kerning_tab_header(self, index):
            self.ot_sync_toolbar.setVisible(index == 2)
            self.native_language_band.setVisible(index == 0)
            self.hide_workflow_table_headers()
            labels = (
                (_nt_tr("Scan font"), _nt_tr("Find glyphs to add to existing "
                 "Native kerning groups. Select only what you need.")),
                (_nt_tr("Scan compare"), _nt_tr("See which Native and OpenType "
                 "classes have different glyphs. This only checks.")),
                (_nt_tr("Scan OT"), _nt_tr("Choose missing OpenType glyphs, "
                 "check your changes, then confirm.")),
            )
            if 0 <= index < len(labels):
                button, description = labels[index]
                if index == 0:
                    if self.native_write_failed or self.ot_write_failed:
                        button = _nt_tr("Scan unavailable")
                        description = (
                            _nt_tr("The previous write could not be verified. "
                            "DO NOT SAVE this font.")
                        )
                    elif self.ot_sync_applied:
                        button = _nt_tr("Scan Native again")
                        description = (
                            _nt_tr("This round is complete. Start a new Native "
                            "scan to add more glyphs. Earlier edits are "
                            "not saved yet.")
                        )
                    elif self.native_cycle_applied:
                        button = _nt_tr("Scan again")
                        description = (
                            _nt_tr("Native changes verified, not saved. Compare with "
                            "OpenType, or scan again to add more classes.")
                        )
                for position, step in enumerate(self.kerning_step_buttons):
                    step.setChecked(position == index)
                _nt_ui(self.native_scan_button, 'setText', button)
                self.components.fit_button(self.native_scan_button, QtGui, theme, self.ui_font_family, padding=48)
                # Keep the stable header tagline across all workflow tabs.
                # `description` is contextual and belongs in the action card.
                _nt_ui(self.native_scan_button, 'setToolTip', 
                    _nt_tr("Run this step manually. Never saves or compiles the font.")
                )
                self.native_scan_button.setEnabled(
                    not (self.native_write_failed or self.ot_write_failed)
                )
                # The scan action now belongs to the reference toolbar.
                self.native_scan_button.setVisible(True)
                if index == 0 and self.ot_write_failed:
                    # An unverified OT write may have changed this font.
                    # Never offer another Native write in that session.
                    for widget in (
                        self.native_class_table, self.native_glyph_table,
                        self.native_filter, self.native_all_button,
                        self.native_clear_button, self.native_check_button,
                        self.native_apply_button,
                    ):
                        widget.setEnabled(False)
                    for button, label in self.native_language_buttons.values():
                        button.setEnabled(False)
                    _nt_ui(self.native_apply_badge, 'setText', _nt_tr("DO NOT SAVE"))
                    _nt_ui(self.native_apply_note, 'setText', 
                        _nt_tr("The previous OpenType write could not be verified. "
                        "Close the font without saving.")
                    )
                self.refresh_kerning_guidance()

        def run_kerning_guidance_action(self, action):
            """Mirror existing manual buttons; the writer still checks consent."""
            if action == "scan_native":
                self.safe_native(self.scan_native_tab)
            elif action == "check_native":
                self.safe_native(self.check_native_write_plan)
            elif action == "edit_native":
                self.safe_native(self.unlock_native_selection)
            elif action == "add_native":
                self.safe_native_writer()
            elif action == "compare":
                self.safe_ot_crosscheck(self.run_ot_crosscheck)
            elif action == "find_ot":
                self.safe_ot_sync(self.build_ot_sync_from_audit)
            elif action == "check_ot":
                self.safe_ot_preflight()
            elif action == "add_ot":
                self.safe_ot_writer()
            elif action in ("native", "cross", "ot"):
                self.kerning_tabs.setCurrentIndex(
                    {"native": 0, "cross": 1, "ot": 2}[action]
                )

        def refresh_kerning_guidance(self):
            """Explain the current manual step in one compact status banner."""
            if not hasattr(self, "kerning_guidance_band"):
                return
            index = int(read_qt_value(
                self.kerning_tabs, "currentIndex", 0
            ) or 0)
            kind, title, detail = "info", _nt_tr("Start here"), ""
            action, next_label = None, ""
            other_action, other_label = None, ""
            if self.native_write_failed or self.ot_write_failed:
                kind = "error"
                title = _nt_tr("DO NOT SAVE")
                detail = (
                    _nt_tr("A previous write could not be verified. Close the "
                    "font without saving.")
                )
            elif index == 0:
                if self.ot_sync_applied:
                    kind, title = "success", _nt_tr("Kerning round complete")
                    detail = (
                        _nt_tr("Native and OpenType changes were verified, but not "
                        "saved. Press Scan again to start a new round.")
                    )
                    action, next_label = "scan_native", _nt_tr("Scan again")
                elif self.native_cycle_applied:
                    added_count = (
                        self.native_preview.get("count", 0)
                        if self.native_preview else 0
                    )
                    added_classes = len(
                        (self.native_write_result or {}).get(
                            "steps_passed", ()
                        )
                    )
                    kind, title = "success", (
                        _nt_tr("%d glyph%s added to %d class%s") % (
                            added_count,
                            _nt_plural(added_count, 's'),
                            added_classes,
                            _nt_plural(added_classes, 'es'),
                        )
                        if added_count and added_classes else
                        _nt_tr("Glyphs added to kerning classes")
                    )
                    detail = (
                        _nt_tr("Verified in FontLab. You haven't saved yet. "
                        "You can scan again or compare with OpenType.")
                    )
                    action, next_label = "cross", _nt_tr("Compare with OpenType")
                    other_action, other_label = (
                        "scan_native", _nt_tr("Scan Native again")
                    )
                elif self.native_snapshot is None:
                    title = _nt_tr("Start here")
                    detail = (
                        _nt_tr("Scan to find glyphs missing from your Native "
                        "kerning classes. Nothing is changed.")
                    )
                    action, next_label = "scan_native", _nt_tr("Scan Native classes")
                elif self.native_check_issue is not None:
                    kind, title = "warning", _nt_tr("Native check needs attention")
                    detail = (
                        self.native_check_issue + _nt_tr("  Fix the issue in FontLab, "
                        "then run Scan again to update this list.")
                    )
                    action, next_label = "scan_native", _nt_tr("Scan again")
                elif not self.native_entries:
                    kind, title = "success", _nt_tr("All Native classes are complete")
                    detail = (
                        _nt_tr("Nothing left to add in this scan. "
                        "You can compare with OpenType.")
                    )
                    action, next_label = "cross", _nt_tr("Compare with OpenType")
                elif not self.native_selected:
                    title = _nt_tr("Nothing selected")
                    detail = _nt_tr("Tick a class or glyph to continue.")
                elif (self.native_preview is not None and
                      self.native_checked_token ==
                      self.native_preview.get("token")):
                    n = len(self.native_selected)
                    kind, title = "action", _nt_tr("Checked %d glyph%s") % (
                        n, _nt_plural(n, 's')
                    )
                    detail = (
                        _nt_tr("Selection locked after safety checks. Confirm "
                        "to add, or edit your selection and check again.")
                    )
                    action, next_label = "add_native", _nt_tr("Add %d glyph%s...") % (
                        n, _nt_plural(n, 's')
                    )
                    other_action, other_label = (
                        "edit_native", _nt_tr("Edit selection")
                    )
                else:
                    count = len(self.native_selected)
                    kind = "action"
                    title = _nt_tr("%d glyph%s selected") % (
                        count, _nt_plural(count, 's')
                    )
                    detail = (
                        _nt_tr("Check this selection before adding anything "
                        "to the font.")
                    )
                    action, next_label = "check_native", _nt_tr("Check selection")
            elif index == 1:
                if isinstance(self.ot_crosscheck_error, str):
                    kind, title = "warning", _nt_tr("No comparison available")
                    detail = _nt_tr(self.ot_crosscheck_error)
                    action, next_label = "compare", _nt_tr("Compare again")
                elif self.ot_crosscheck_error:
                    kind, title = "warning", _nt_tr("Comparison could not finish")
                    detail = (
                        _nt_tr("Open technical details for the reason. "
                        "You can try comparing again.")
                    )
                    action, next_label = "compare", _nt_tr("Compare again")
                elif self.ot_crosscheck_report is None:
                    title = _nt_tr("Ready to compare")
                    detail = (
                        _nt_tr("Compare Native with OpenType. This only checks; "
                        "nothing changes.")
                    )
                    action, next_label = "compare", _nt_tr("Compare both sides")
                else:
                    statuses = self.ot_crosscheck_report.get("statuses", {})
                    different = (
                        len(self.ot_crosscheck_report.get("rows", ())) -
                        statuses.get("MATCH", 0)
                    )
                    if different:
                        kind, title = "warning", _nt_tr("%d of %d classes differ") % (
                            different,
                            self.ot_crosscheck_report.get("native_classes", 0)
                        )
                        detail = (
                            _nt_tr("The rest are in sync. Select a class to see "
                            "what's missing. This comparison only reads data.")
                        )
                    else:
                        kind, title = "success", _nt_tr("Classes are in sync")
                        detail = _nt_tr("Native and OpenType have the same glyphs.")
                    if self.native_applied:
                        detail += _nt_tr(" Your earlier Native edits are not saved yet.")
                    action, next_label = "ot", _nt_tr("Go to OpenType sync")
            elif index == 2:
                if self.ot_sync_applied:
                    kind, title = "success", (
                        _nt_tr("%d glyphs added to OpenType") %
                        self.ot_last_applied_count
                        if self.ot_last_applied_count else
                        _nt_tr("Glyphs added to OpenType")
                    )
                    detail = (
                        _nt_tr("Verified. Your kern feature was backed up first. "
                        "You haven't saved the font yet. To add more glyphs, "
                        "open 01 Native Classes and press Scan again.")
                    )
                    # End of the round: no navigation/action buttons in stage 3.
                    # The user returns to Native voluntarily, where a single
                    # Scan again CTA starts a fresh, read-only discovery cycle.
                elif (self.ot_sync_preview is not None and
                      self.ot_sync_preview.get("source_mode") ==
                      "EXTERNAL_FEA_SNAPSHOT"):
                    kind, title = "warning", _nt_tr("Historical FEA preview")
                    detail = (
                        _nt_tr("This older FEA file is for comparison only. "
                        "You cannot add glyphs from this preview.")
                    )
                elif self.ot_ui_issue is not None:
                    kind, title = "warning", self.ot_ui_issue[0]
                    detail = self.ot_ui_issue[1]
                    action = self.ot_ui_issue[2]
                    if action == "find_ot":
                        next_label = _nt_tr("Find again")
                    elif action == "check_ot":
                        next_label = _nt_tr("Check again")
                elif self.ot_crosscheck_report is None:
                    title = _nt_tr("Compare first")
                    detail = _nt_tr("OpenType sync uses the Cross-check result.")
                    action, next_label = "cross", _nt_tr("Go to Cross-check")
                elif self.ot_sync_preview is None:
                    title = _nt_tr("Find what's missing in OpenType")
                    detail = (
                        _nt_tr("Check which glyphs need adding to OpenType. "
                        "Nothing changes until you confirm.")
                    )
                    action, next_label = "find_ot", _nt_tr("Find missing glyphs")
                elif (not self.ot_sync_selected and
                      self.ot_sync_preview.get("blocked_memberships", 0)):
                    kind, title = "warning", _nt_tr("Suggestions need review")
                    detail = (
                        _nt_tr("Some classes need a closer look before any "
                        "glyphs can be added. Select a class for details.")
                    )
                elif not self.ot_sync_selected:
                    title = _nt_tr("Nothing selected")
                    detail = (
                        _nt_tr("Choose the OpenType glyphs you want to add, "
                        "or review any blocked suggestions.")
                    )
                elif (self.ot_last_preflight is not None and
                      self.ot_last_preflight.get(
                          "ready_for_writer_integration_test", False)):
                    n = len(self.ot_sync_selected)
                    kind, title = "action", _nt_tr("Ready to add %d glyph%s") % (
                        n, _nt_plural(n, 's')
                    )
                    detail = (
                        _nt_tr("Safety checks passed. Confirm the OpenType "
                        "change and its FEA backup.")
                    )
                    action, next_label = "add_ot", _nt_tr("Add %d glyph%s...") % (
                        n, _nt_plural(n, 's')
                    )
                else:
                    count = len(self.ot_sync_selected)
                    kind = "action"
                    title = _nt_tr("%d glyph%s selected") % (
                        count, _nt_plural(count, 's')
                    )
                    detail = (
                        _nt_tr("Check these OpenType additions before changing "
                        "the font.")
                    )
                    action, next_label = "check_ot", _nt_tr("Check changes")
            # Manual recovery from edits made in FontLab after initial Scan.
            # Do not reuse old selection or authorization after a fresh Scan.
            if (index == 0 and self.native_snapshot is not None and
                    not self.native_write_failed and not self.ot_write_failed and
                    other_action is None and action != "scan_native"):
                other_action, other_label = "scan_native", _nt_tr("Scan again")
            # Match the light theme's calm, white guidance cards. Only the
            # icon and border signal attention; no off-palette blue/yellow
            # backgrounds or competing full-width success/error fills.
            accents = {
                "info": (M3_LIGHT["primaryContainer"],
                         M3_LIGHT["onPrimaryContainer"],
                         M3_LIGHT["outlineVariant"], "i"),
                "action": (M3_LIGHT["primaryContainer"],
                           M3_LIGHT["onPrimaryContainer"],
                           M3_LIGHT["primary"], "\u2192"),
                "success": (M3_LIGHT["surfaceContainer"],
                            SUCCESS_COLOR, M3_LIGHT["outlineVariant"],
                            "\u2713"),
                "warning": (M3_LIGHT["tertiaryContainer"],
                            M3_LIGHT["onTertiaryContainer"],
                            M3_LIGHT["tertiary"], "!"),
                "error": (M3_LIGHT["errorContainer"],
                          M3_LIGHT["onErrorContainer"],
                          M3_LIGHT["error"], "!"),
            }
            icon_background, icon_ink, border, symbol = accents[kind]
            icon_family = getattr(self, "system_icon_font_family", "")
            if icon_family:
                symbol = {
                    "info": WINDOWS_INFO_GLYPH,
                    "action": WINDOWS_FORWARD_GLYPH,
                    "success": WINDOWS_CHECK_GLYPH,
                    "warning": WINDOWS_WARNING_GLYPH,
                    "error": WINDOWS_ERROR_GLYPH,
                }[kind]
            native_locked = (index == 0 and (
                bool(getattr(self, "native_selection_locked", False)) or
                self.native_cycle_applied or self.ot_sync_applied
            ))
            if native_locked and icon_family:
                symbol = WINDOWS_LOCK_GLYPH
            self.kerning_guidance_band.setStyleSheet(
                "QFrame#kerningGuidanceBand{background:%s;"
                "border:1px solid %s;border-radius:14px;}" %
                (M3_LIGHT["surfaceContainerLowest"], M3_LIGHT["outlineVariant"])
            )
            _nt_ui(self.kerning_guidance_icon, 'setText', symbol)
            self.kerning_guidance_icon.setStyleSheet(
                "QLabel#kerningGuidanceIcon{background:transparent;color:%s;"
                "border:0;font-size:17px;"
                "font-weight:normal;%s}" % (icon_ink,
                ('font-family:"' + icon_family + '";') if icon_family else "")
            )
            if hasattr(self.kerning_guidance_icon, "setFont"):
                if icon_family:
                    self.kerning_guidance_icon.setFont(
                        theme.native_font(QtGui, icon_family, 17)
                    )
                elif hasattr(self, "kerning_guidance_regular_font"):
                    self.kerning_guidance_icon.setFont(
                        self.kerning_guidance_regular_font
                    )
            if not self.components.label_icon(self.kerning_guidance_icon, QtCore, QtGui, icon_family, symbol, icon_ink, 20, accents[kind][3]):
                self.kerning_guidance_icon.setStyleSheet("background:transparent;border:0;color:%s;font-size:18px;" % icon_ink)
                self.kerning_guidance_icon.setFont(theme.native_font(QtGui,self.ui_font_family,18))
            self.kerning_guidance_title.setStyleSheet(
                "color:%s;background:transparent;border:0;font-size:14px;font-weight:bold;" %
                (M3_LIGHT["error"] if kind == "error" else
                 M3_LIGHT["primary"])
            )
            self.kerning_guidance_text.setStyleSheet(
                "color:%s;background:transparent;border:0;font-size:12px;font-weight:normal;" %
                M3_LIGHT["onSurfaceVariant"]
            )
            _nt_ui(self.kerning_guidance_title, 'setText', title)
            _nt_ui(self.kerning_guidance_text, 'setText', detail)
            self.kerning_guidance_action = action
            self.kerning_guidance_other_action = other_action
            if action is not None:
                _nt_ui(self.kerning_guidance_next, 'setText', next_label)
            toolbar_action = ("scan_native", "compare", "find_ot")[index]
            if self.native_write_failed or self.ot_write_failed:
                self.native_scan_button.setEnabled(False)
            self.kerning_guidance_next.setVisible(action is not None and action != toolbar_action)
            if other_action is not None:
                _nt_ui(self.kerning_guidance_other, 'setText', other_label)
            self.kerning_guidance_other.setVisible(other_action is not None and other_action != toolbar_action)
            self.refresh_kerning_metrics(index)

        def refresh_kerning_metrics(self, index):
            """Show values for the current step, as in the approved HTML UX."""
            if not hasattr(self, "native_metric_titles"):
                return
            snapshot = self.native_snapshot or self.ot_crosscheck_native_snapshot
            report = self.ot_crosscheck_report
            preview = self.ot_sync_preview
            if index == 0:
                labels = ("GLYPHS", "NATIVE CLASSES", "CAN ADD", "SELECTED")
                values = (
                    len(snapshot["available"]) if snapshot else "--",
                    len(snapshot["groups"]) if snapshot else "--",
                    len(self.native_entries) if self.native_snapshot else "--",
                    len(self.native_selected) if self.native_snapshot else "--",
                )
                if self.native_cycle_applied and self.native_preview is not None:
                    labels = (
                        "GLYPHS", "NATIVE CLASSES", "ADDED THIS ROUND",
                        "OPENTYPE CHECK"
                    )
                    values = (values[0], values[1],
                              self.native_preview["count"],
                              "Synced" if self.ot_sync_applied else "Not yet")
            elif index == 1:
                labels = (
                    "NATIVE CLASSES", "OPENTYPE CLASSES", "IN SYNC",
                    "NEED REVIEW"
                )
                values = (
                    report["native_classes"] if report else "--",
                    report["ot_classes"] if report else "--",
                    report["statuses"].get("MATCH", 0) if report else "--",
                    len(report["rows"]) - report["statuses"].get("MATCH", 0)
                    if report else "--",
                )
            else:
                labels = (
                    "OPENTYPE CLASSES", "GLYPHS TO ADD", "NEED REVIEW",
                    "SELECTED"
                )
                values = (
                    len(self.ot_sync_rows) if preview else "--",
                    preview["candidate_unique_memberships"] if preview else "--",
                    preview["blocked_memberships"] if preview else "--",
                    len(self.ot_sync_selected) if preview else "--",
                )
                if self.ot_sync_applied:
                    labels = (
                        "OT CLASSES UPDATED", "GLYPHS ADDED", "READBACK",
                        "FONT FILE"
                    )
                    values = (
                        len(self.ot_sync_verified_by_class),
                        self.ot_last_applied_count, "Passed", "Not saved"
                    )
            for key, label, value in zip(
                    ("glyphs", "classes", "ot_classes", "differences"),
                    labels, values):
                self.native_metric_cards[key].setVisible(
                    label not in ("SELECTED", "GLYPHS", "NATIVE CLASSES", "OPENTYPE CLASSES")
                    and not (index == 2 and label in ("GLYPHS TO ADD", "NEED REVIEW")))
                short_label = {"NATIVE CLASSES":"Native", "OPENTYPE CLASSES":"OpenType"}.get(label, label.title().replace("Opentype", "OpenType"))
                _nt_ui(self.native_metric_titles[key], 'setText', short_label)
                _nt_ui(self.native_metric_cards[key], 'setToolTip', label.title().replace("Opentype", "OpenType"))
                _nt_ui(self.native_metrics[key], 'setText', str(value))
            # One visual focal point per tab. The same four reused cards
            # change meaning with the workflow: selected (primary), differs
            # (tertiary), in-sync (success on white). No competing fills.
            cards = getattr(self, "native_metric_cards", None)
            if cards:
                emphasis = {}
                if index == 0:
                    emphasis["differences"] = (
                        M3_LIGHT["primaryContainer"],
                        M3_LIGHT["primaryFixedDim"],
                        M3_LIGHT["onPrimaryContainer"]
                    )
                    if self.native_cycle_applied:
                        emphasis["ot_classes"] = (
                            M3_LIGHT["surfaceContainerLowest"],
                            M3_LIGHT["outlineVariant"], SUCCESS_COLOR
                        )
                elif index == 1:
                    emphasis["ot_classes"] = (
                        M3_LIGHT["surfaceContainerLowest"],
                        M3_LIGHT["outlineVariant"], SUCCESS_COLOR
                    )
                    if report and (len(report["rows"]) -
                                   report["statuses"].get("MATCH", 0)):
                        emphasis["differences"] = (
                            M3_LIGHT["tertiaryContainer"],
                            M3_LIGHT["tertiaryFixedDim"],
                            M3_LIGHT["onTertiaryContainer"]
                        )
                else:
                    emphasis["classes"] = (
                        M3_LIGHT["surfaceContainerLowest"],
                        M3_LIGHT["outlineVariant"], SUCCESS_COLOR
                    )
                    if self.ot_sync_applied:
                        emphasis["ot_classes"] = (
                            M3_LIGHT["surfaceContainerLowest"],
                            M3_LIGHT["outlineVariant"], SUCCESS_COLOR
                        )
                    elif preview and preview["blocked_memberships"]:
                        emphasis["ot_classes"] = (
                            M3_LIGHT["tertiaryContainer"],
                            M3_LIGHT["tertiaryFixedDim"],
                            M3_LIGHT["onTertiaryContainer"]
                        )
                    emphasis["differences"] = (
                        M3_LIGHT["primaryContainer"],
                        M3_LIGHT["primaryFixedDim"],
                        M3_LIGHT["onPrimaryContainer"]
                    )
                for key in ("glyphs", "classes", "ot_classes", "differences"):
                    bg, border, ink = emphasis.get(key, (
                        M3_LIGHT["surfaceContainerLowest"],
                        M3_LIGHT["outlineVariant"], M3_LIGHT["onSurface"]
                    ))
                    bg, border = M3_LIGHT["surfaceContainerLowest"], M3_LIGHT["outlineVariant"]
                    cards[key].setStyleSheet(
                        "QFrame#nativeMetric_%s{background:%s;"
                        "border:1px solid %s;border-radius:8px;}" %
                        (key, bg, border)
                    )
                    self.native_metric_titles[key].setStyleSheet(
                        "color:%s;background:transparent;border:0;"
                        "font-size:11px;font-weight:normal;" %
                        (ink if key in emphasis else M3_LIGHT["onSurfaceVariant"])
                    )
                    self.native_metrics[key].setStyleSheet(
                        "color:%s;background:transparent;border:0;" % ink
                    )
            self.reflow_kerning_toolbar()

        def run_kerning_tab_action(self):
            # FontLab PythonQt may expose Qt property getters as values,
            # not callables (e.g. currentIndex is already an int).
            index = int(read_qt_value(self.kerning_tabs, "currentIndex", 0))
            if index == 0:
                self.safe_native(self.scan_native_tab)
            elif index == 1:
                self.safe_ot_crosscheck(self.run_ot_crosscheck)
            elif index == 2:
                self.safe_ot_sync(self.build_ot_sync_from_audit)

        def native_page(self):
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            header_band = QtGui.QFrame()
            header_band.setObjectName("nativeTopBand")
            self.native_top_band = header_band
            header_band.setFixedHeight(self.components.HEADER)
            header_layout = QtGui.QVBoxLayout(header_band)
            header_layout.setContentsMargins(20, 8, 20, 8)

            title_row = QtGui.QHBoxLayout()
            header_text = QtGui.QVBoxLayout()
            header_text.setSpacing(2)
            title_line = QtGui.QHBoxLayout()
            title = _nt_new(QtGui.QLabel, _nt_tr("Kerning Studio"))
            title.setStyleSheet(_nt_color("background:transparent;border:0;color:#5A3364;font-size:22px;font-weight:bold;"))
            title_line.addWidget(title)
            title_line.addStretch(1)
            header_text.addLayout(title_line)
            self.kerning_description = self.paragraph(
                _nt_tr("Keep your Native and OpenType kerning classes in sync")
            )
            header_text.addWidget(self.kerning_description)
            title_row.addLayout(header_text, 1)
            self.native_scan_button = _nt_new(QtGui.QPushButton, _nt_tr("Scan Native Classes"))
            self.native_scan_button.setObjectName("nativeScan")
            self.native_scan_button.setFixedHeight(self.components.ACTION)
            # The guidance card owns Scan / Scan again. Never let the older
            # top-right action appear during construction or after a re-scan.
            self.native_scan_button.setVisible(False)
            title_row.addWidget(self.native_scan_button)
            self.kerning_header_row = title_row
            header_layout.addLayout(title_row)
            layout.addWidget(header_band)

            metrics_band = QtGui.QFrame()
            metrics_band.setObjectName("nativeMetricBand")
            self.native_metrics_band = metrics_band
            metrics = QtGui.QHBoxLayout(metrics_band)
            metrics.setContentsMargins(18, 10, 18, 10)
            metrics.setSpacing(9)
            self.native_metrics = {}
            self.native_metric_titles = {}
            self.native_metric_cards = {}
            for key, label, color, border, ink in (
                ("glyphs", "GLYPHS", M3_LIGHT["surfaceContainerLowest"],
                 M3_LIGHT["outlineVariant"], M3_LIGHT["onSurface"]),
                ("classes", "NATIVE CLASSES", M3_LIGHT["surfaceContainerLowest"],
                 M3_LIGHT["outlineVariant"], M3_LIGHT["primary"]),
                ("ot_classes", "OT KERN CLASSES", M3_LIGHT["surfaceContainerLowest"],
                 M3_LIGHT["outlineVariant"], M3_LIGHT["tertiary"]),
                ("differences", "NEEDS REVIEW", M3_LIGHT["primaryContainer"],
                 M3_LIGHT["primaryFixedDim"], M3_LIGHT["onPrimaryContainer"]),
            ):
                card = self.make_card("nativeMetric_" + key, color, border, 12)
                column = QtGui.QHBoxLayout(card)
                column.setContentsMargins(8, 4, 8, 4)
                column.setSpacing(6)
                caption = _nt_new(QtGui.QLabel, _nt_tr(label))
                caption.setStyleSheet(
                    "color:%s;background:transparent;border:0;"
                    "font-size:9px;font-weight:bold;" % ink
                )
                number = _nt_new(QtGui.QLabel, "\u2014")
                number.setFont(
                    theme.native_font(QtGui, self.ui_font_family, 15, True)
                )
                number.setStyleSheet(
                    "color:%s;background:transparent;border:0;" % ink
                )
                column.addWidget(caption)
                column.addWidget(number)
                self.native_metrics[key] = number
                self.native_metric_titles[key] = caption
                self.native_metric_cards[key] = card
                metrics.addWidget(card)
            layout.addWidget(metrics_band)

            work_area = QtGui.QWidget()
            work_area.setObjectName("nativeWorkArea")
            self.native_work_area = work_area
            work_layout = QtGui.QVBoxLayout(work_area)
            work_layout.setContentsMargins(18, 15, 18, 12)
            work_layout.setSpacing(13)

            self.native_all_button = _nt_new(QtGui.QPushButton, _nt_tr("Select all"))
            _nt_ui(self.native_all_button, 'setText', _nt_tr("All"))
            _nt_ui(self.native_all_button, 'setToolTip', _nt_tr("Select all proposals in the current language group"))
            self.native_clear_button = _nt_new(QtGui.QPushButton, _nt_tr("Clear"))
            _nt_ui(self.native_clear_button, 'setToolTip', _nt_tr("Clear all selected proposals, including other language groups"))
            self.native_selection_label = _nt_new(QtGui.QLabel, _nt_tr("0 glyphs selected"))
            self.native_selection_label.setStyleSheet(
                "background:%s;color:%s;border-radius:8px;"
                "padding:8px;font-weight:bold;" %
                (M3_LIGHT["primaryContainer"], M3_LIGHT["onPrimaryContainer"])
            )
            self.native_filter = QtGui.QLineEdit()
            _nt_ui(self.native_filter, 'setPlaceholderText', _nt_tr("Search classes or glyphs..."))
            _nt_ui(self.native_filter, 'setToolTip', _nt_tr("Search class or glyph names, or use lang:FR / lang:VI to find classes with those language tags. Search is combined with the selected language group."))
            self.native_filter.setMinimumWidth(145)
            self.native_language_buttons = {}
            self.native_language_band = QtGui.QWidget()
            language_row = QtGui.QHBoxLayout(self.native_language_band)
            language_row.setContentsMargins(self.components.PAGE, 8, self.components.PAGE, 0)
            language_row.setSpacing(6)
            for code, label in (('all', 'All Latin'), ('vi', 'Vietnamese'),
                                ('western', 'Western Latin'), ('central', 'Central European'),
                                ('turkish', 'Turkish'), ('other', 'Other Latin')):
                button = _nt_new(QtGui.QPushButton, label + ' (--)')
                self.components.language_filter_button(button, label + ' (--)', QtGui,
                                                       theme, self.ui_font_family, M3_LIGHT)
                button.setChecked(code == self.native_language)
                button.setEnabled(False)
                _nt_ui(button, 'setToolTip', _nt_tr('Pending class memberships in this language group. Selection is preserved across groups.'))
                callback = lambda *args, group=code: self.safe_native(
                    lambda: self.switch_native_language(group))
                button.clicked.connect(callback)
                self.connections.append((button.clicked, callback))
                self.native_language_buttons[code] = (button, label)
                language_row.addWidget(button)
            language_row.addStretch(1)
            self.native_report_button = _nt_new(QtGui.QPushButton, _nt_tr("Report"))
            self.native_report_button.setObjectName("nativeReport")
            _nt_ui(self.native_report_button, 'setToolTip', 
                _nt_tr("Open scan details and export a JSON report if needed.")
            )
            self.native_expand_button = _nt_new(QtGui.QPushButton, _nt_tr("Expand workspace"))
            # The two panes already have enough room. Keep the old signal and
            # layout code untouched for compatibility, but hide this control.
            self.native_expand_button.setVisible(False)

            tables = QtGui.QHBoxLayout()
            self.native_tables_layout = tables
            tables.setSpacing(11)
            class_panel = self.make_card(
                "nativeClassPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 15
            )
            self.native_class_panel = class_panel
            class_col = QtGui.QVBoxLayout(class_panel)
            class_col.setContentsMargins(1, 1, 1, 1)
            class_col.setSpacing(0)
            class_head = QtGui.QFrame()
            class_head.setObjectName("nativeClassHead")
            self.native_class_head = class_head
            class_title = self.heading("Browse classes", 11)
            self.native_filter.setStyleSheet(
                "QLineEdit{background:%s;color:%s;border:1px solid %s;border-radius:8px;"
                "padding:0px 10px;font-size:13px;} QLineEdit:focus{border-color:%s;}" %
                (M3_LIGHT['surfaceContainerLowest'],M3_LIGHT['onSurface'],M3_LIGHT['outlineVariant'],M3_LIGHT['primary']))
            class_col.addWidget(class_head, 0)
            class_header_grid = self.components.selector_header(class_head, class_title,
                (self.native_all_button, self.native_clear_button), self.native_filter,
                QtCore, QtGui, self.theme, self.ui_font_family, M3_LIGHT)
            self.native_class_hint = self.paragraph(
                _nt_tr("Click a row to preview. Tick it to select all its glyphs.")
            )
            self.native_class_hint.setParent(class_head)
            self.native_class_hint.hide()  # contextual guidance lives in the banner
            self.native_selection_label.hide()  # selection already appears in the guidance and detail panel
            class_body = QtGui.QWidget()
            self.components.selector_surface(class_panel, class_body, M3_LIGHT)
            class_body_layout = QtGui.QVBoxLayout(class_body)
            class_body_layout.setContentsMargins(8, 7, 8, 8)
            class_body_layout.setSpacing(0)
            self.native_class_table = QtGui.QTreeWidget()
            self.native_class_table.setColumnCount(4)
            _nt_ui(self.native_class_table, 'setHeaderLabels', 
                [_nt_tr("Select"), "Class", _nt_tr("Side"), _nt_tr("Can add")]
            )
            self.native_class_table.setRootIsDecorated(False)
            self.native_class_table.setIndentation(0)
            self.native_class_table.setItemsExpandable(False)
            # The left workspace already has a descriptive card title.
            # Keep Side and +Adds in each row, but omit the redundant
            # Select / Class / Side / Can add header strip (HTML reference).
            try:
                read_qt_value(self.native_class_table, "header").hide()
            except Exception:
                pass
            self.native_class_table.setAlternatingRowColors(True)
            self.native_class_table.setSelectionMode(
                QtGui.QAbstractItemView.SingleSelection
            )
            self.native_class_table.setMinimumHeight(0)
            self.native_class_table.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Ignored)
            self.native_class_table.setUniformRowHeights(True)
            self.native_class_table.setStyleSheet(
                "QTreeWidget{background:#FFFFFF;border:0;border-radius:0;}"
            )
            self.configure_tree_columns(
                self.native_class_table, (36, 85, 76, 66), (2,)
            )
            class_body_layout.addWidget(self.native_class_table, 1)
            class_col.addWidget(class_body, 1)
            tables.addWidget(class_panel, 1)

            glyph_panel = self.make_card(
                "nativeGlyphPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 15
            )
            self.native_glyph_panel = glyph_panel
            glyph_col = QtGui.QVBoxLayout(glyph_panel)
            glyph_col.setContentsMargins(1, 1, 1, 1)
            glyph_col.setSpacing(0)
            glyph_head = QtGui.QFrame()
            glyph_head.setObjectName("nativeGlyphHead")
            self.native_glyph_head = glyph_head
            glyph_head_layout = QtGui.QVBoxLayout(glyph_head)
            # The two Native panes share a single header geometry and palette.
            glyph_head.setStyleSheet(
                "QFrame#nativeGlyphHead{background:%s;border:0;"
                "border-bottom:1px solid %s;border-top-left-radius:13px;"
                "border-top-right-radius:13px;}" %
                (M3_LIGHT['surfaceContainerLow'], M3_LIGHT['outlineVariant']))
            glyph_head_layout.setContentsMargins(13, self.components.SELECTOR_HEADER_INSET,
                                                 13, self.components.SELECTOR_HEADER_INSET + 1)
            glyph_head_layout.setSpacing(self.components.SELECTOR_HEADER_GAP)
            self.native_glyph_title = self.heading(
                _nt_tr("Glyphs to add  /  Select a class"), 11
            )
            glyph_header = QtGui.QHBoxLayout()
            glyph_header.addWidget(self.native_glyph_title)
            glyph_header.addStretch(1)
            glyph_header.addWidget(self.native_report_button)
            glyph_header.addWidget(self.native_expand_button)
            glyph_head_layout.addLayout(glyph_header)
            self.native_glyph_hint = self.paragraph(
                _nt_tr("Tick individual glyphs; switching classes preserves selections.")
            )
            self.native_glyph_hint.setParent(glyph_head)
            self.native_glyph_hint.hide()  # contextual guidance lives in the banner
            glyph_head_layout.addStretch(1)
            glyph_col.addWidget(glyph_head, 0)
            # Respect Qt's measured minimum (including stylesheet insets).
            class_header_grid.activate()
            header_min = read_qt_value(class_header_grid, 'minimumSize')
            header_height = max(self.components.SELECTOR_HEADER_HEIGHT,
                                int(read_qt_value(header_min, 'height', 0)))
            class_head.setFixedHeight(header_height)
            glyph_head.setFixedHeight(header_height)
            glyph_body = QtGui.QWidget()
            self.components.selector_surface(glyph_panel, glyph_body, M3_LIGHT)
            glyph_body_layout = QtGui.QVBoxLayout(glyph_body)
            glyph_body_layout.setContentsMargins(1, 0, 1, 8)
            glyph_body_layout.setSpacing(0)
            self.native_glyph_table = QtGui.QTreeWidget()
            self.native_glyph_table.setColumnCount(5)
            _nt_ui(self.native_glyph_table, 'setHeaderLabels', [
                _nt_tr("Select"), _nt_tr("Glyph to add"), _nt_tr("Base & accents"), "Unicode", _nt_tr("Lang")
            ])
            self.native_glyph_table.setRootIsDecorated(False)
            self.native_glyph_table.setIndentation(0)
            self.native_glyph_table.setItemsExpandable(False)
            self.native_glyph_table.setAlternatingRowColors(True)
            self.native_glyph_table.setSelectionMode(
                QtGui.QAbstractItemView.NoSelection
            )
            self.native_glyph_table.setMinimumHeight(0)
            self.native_glyph_table.setSizePolicy(QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Ignored)
            self.native_glyph_table.setUniformRowHeights(True)
            self.native_glyph_table.setStyleSheet(
                "QTreeWidget{background:#FFFFFF;border:0;border-radius:0;}"
            )
            self.configure_tree_columns(
                self.native_glyph_table, (42, 220, 0, 0, 0), (1,)
            )
            glyph_body_layout.addWidget(self.native_glyph_table, 1)
            glyph_col.addWidget(glyph_body, 1)
            tables.addWidget(glyph_panel, 1)
            work_layout.addLayout(tables, 1)

            self.native_lower_container = QtGui.QWidget()
            lower = QtGui.QHBoxLayout(self.native_lower_container)
            lower.setContentsMargins(0, 0, 0, 0)
            lower.setSpacing(11)
            preview_panel = self.make_card(
                "nativePreviewPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 15
            )
            preview_col = QtGui.QVBoxLayout(preview_panel)
            preview_col.setContentsMargins(1, 1, 1, 1)
            preview_col.setSpacing(0)
            preview_head_frame = QtGui.QFrame()
            preview_head_frame.setObjectName("nativePreviewHead")
            preview_head = QtGui.QHBoxLayout(preview_head_frame)
            preview_head.setContentsMargins(11, 8, 11, 8)
            preview_head.addWidget(self.heading(_nt_tr("What will change?"), 11))
            preview_head.addStretch()
            self.native_live_badge = _nt_new(QtGui.QLabel, _nt_tr("NOT SCANNED"))
            self.native_live_badge.setStyleSheet(
                "background:%s;color:%s;border-radius:9px;"
                "padding:6px 9px;font-weight:bold;font-size:9px;" %
                (M3_LIGHT["primaryContainer"], M3_LIGHT["onPrimaryContainer"])
            )
            preview_head.addWidget(self.native_live_badge)
            self.native_export_button = _nt_new(QtGui.QPushButton, _nt_tr("Export JSON"))
            self.native_export_button.setEnabled(False)
            preview_head.addWidget(self.native_export_button)
            preview_col.addWidget(preview_head_frame)
            preview_body = QtGui.QWidget()
            self.native_preview_body = preview_body
            preview_body_layout = QtGui.QVBoxLayout(preview_body)
            preview_body_layout.setContentsMargins(12, 9, 12, 9)
            preview_body_layout.setSpacing(5)
            self.native_latest_line = self.paragraph(
                _nt_tr("Latest: Waiting for native class scan. Font unchanged.")
            )
            preview_body_layout.addWidget(self.native_latest_line)
            self.native_diagnostics = QtGui.QPlainTextEdit()
            self.native_diagnostics.setReadOnly(True)
            self.native_diagnostics.setMinimumHeight(80)
            self.native_diagnostics.setMaximumHeight(140)
            self.native_diagnostics.setPlainText(
                _nt_tr("Scan native classes to inspect proposals. Font unchanged.")
            )
            self.native_report_expanded = False
            self.native_diagnostics.setVisible(False)
            preview_body_layout.addWidget(self.native_diagnostics)
            preview_body.setVisible(False)
            preview_col.addWidget(preview_body, 1)
            lower.addWidget(preview_panel, 7)

            apply_panel = self.make_card(
                "nativeApplyPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 15
            )
            apply_col = QtGui.QVBoxLayout(apply_panel)
            apply_col.setContentsMargins(1, 1, 1, 1)
            apply_col.setSpacing(0)
            apply_head_frame = QtGui.QFrame()
            apply_head_frame.setObjectName("nativeApplyHead")
            apply_head = QtGui.QHBoxLayout(apply_head_frame)
            apply_head.setContentsMargins(11, 8, 11, 8)
            apply_head.addWidget(self.heading(_nt_tr("Confirm changes"), 11))
            apply_head.addStretch(1)
            self.native_apply_badge = _nt_new(QtGui.QLabel, _nt_tr("CHECK FIRST"))
            self.native_apply_badge.setStyleSheet(
                "background:%s;color:%s;border-radius:9px;"
                "padding:6px 9px;font-weight:bold;" %
                (M3_LIGHT["errorContainer"], M3_LIGHT["onErrorContainer"])
            )
            apply_head.addWidget(self.native_apply_badge)
            apply_col.addWidget(apply_head_frame)
            apply_body = QtGui.QWidget()
            apply_body_layout = QtGui.QVBoxLayout(apply_body)
            apply_body_layout.setContentsMargins(12, 9, 12, 9)
            apply_body_layout.setSpacing(5)
            self.native_apply_note = self.paragraph(
                _nt_tr("Select glyphs, check your selection, then confirm. "
                "You will save the font yourself.")
            )
            apply_body_layout.addWidget(self.native_apply_note)
            native_actions = QtGui.QHBoxLayout()
            native_actions.setSpacing(7)
            self.native_check_button = _nt_new(QtGui.QPushButton, _nt_tr("Check selection"))
            self.native_check_button.setEnabled(False)
            _nt_ui(self.native_check_button, 'setToolTip', 
                _nt_tr("Check the live Native classes, kerning pairs, font "
                "and selected glyphs. This does not write or save.")
            )
            native_actions.addWidget(self.native_check_button, 1)
            self.native_apply_button = _nt_new(QtGui.QPushButton, _nt_tr("Add selected glyphs..."))
            self.native_apply_button.setObjectName("nativeApply")
            _nt_ui(self.native_apply_button, 'setToolTip', 
                _nt_tr("Add the selected glyphs to existing Native kerning classes "
                "in your saved font. Confirmation is required.")
            )
            self.native_apply_button.setEnabled(False)
            self.native_apply_button.setMinimumHeight(32)
            native_actions.addWidget(self.native_apply_button, 1)
            apply_body_layout.addLayout(native_actions)
            apply_col.addWidget(apply_body, 1)
            lower.addWidget(apply_panel, 5)
            # The guidance banner owns Check selection and Add glyphs.
            # Keep the original guarded buttons alive, but not duplicated
            # in a second visible confirmation card.
            apply_panel.setVisible(False)
            work_layout.addWidget(self.native_lower_container, 0)
            # Keep internal diagnostics as state, not an entire bottom toolbar.
            # The compact Report button in the right pane opens them on demand.
            self.native_lower_container.setVisible(False)
            layout.addWidget(work_area, 1)

            self.native_all_button.setEnabled(False)
            self.native_clear_button.setEnabled(False)
            self.native_all_button.clicked.connect(
                lambda *args: self.safe_native(lambda: self.select_all_native(True))
            )
            self.native_clear_button.clicked.connect(
                lambda *args: self.safe_native(lambda: self.select_all_native(False))
            )
            self.native_expand_button.clicked.connect(
                lambda *args: self.toggle_native_workspace()
            )
            self.native_export_button.clicked.connect(
                lambda *args: self.safe_native(self.export_native_report)
            )
            self.native_report_button.clicked.connect(
                lambda *args: self.toggle_native_report()
            )
            self.native_check_button.clicked.connect(
                lambda *args: self.safe_native(self.check_native_write_plan)
            )
            self.native_apply_button.clicked.connect(
                lambda *args: self.safe_native_writer()
            )
            self.native_filter.textChanged.connect(
                lambda *args: self.safe_native(self.filter_native_classes)
            )
            class_toggled = lambda item, col: self.safe_native(
                lambda: self.on_native_class_toggled(item, col)
            )
            glyph_toggled = lambda item, col: self.safe_native(
                lambda: self.on_native_glyph_toggled(item, col)
            )
            class_focus = lambda item, old: self.safe_native(
                lambda: self.show_native_class(item)
            )
            self.native_class_table.itemChanged.connect(class_toggled)
            self.native_glyph_table.itemChanged.connect(glyph_toggled)
            self.native_class_table.currentItemChanged.connect(class_focus)
            self.connections.extend([
                (self.native_class_table.itemChanged, class_toggled),
                (self.native_glyph_table.itemChanged, glyph_toggled),
                (self.native_class_table.currentItemChanged, class_focus),
            ])
            return page

        def empty_ot_table(self, labels, widths):
            table = QtGui.QTreeWidget()
            table.setColumnCount(len(labels))
            _nt_ui(table, 'setHeaderLabels', labels)
            table.setRootIsDecorated(False)
            table.setAlternatingRowColors(True)
            for i, width in enumerate(widths):
                table.setColumnWidth(i, width)
            table.setEnabled(False)
            return table

        def opentype_kern_audit_page(self):
            """Native V2 vs. V1 text 'kern' audit; NO write controls."""
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(12, 8, 12, 8)
            layout.setSpacing(8)

            self.ot_audit_scan_button = _nt_new(QtGui.QPushButton, _nt_tr("Compare both sides"), page)
            self.ot_audit_scan_button.setObjectName("nativeScan")
            _nt_ui(self.ot_audit_scan_button, 'setToolTip', 
                _nt_tr("Read the current Native groups and text kern feature; never apply.")
            )
            self.ot_audit_scan_button.setVisible(False)
            summary_band = QtGui.QFrame()
            summary_band.setObjectName("otAuditSummaryBand")
            summary_row = QtGui.QHBoxLayout(summary_band)
            summary_row.setContentsMargins(12, 8, 12, 8)
            summary_row.setSpacing(8)
            summary_row.addWidget(self.heading(_nt_tr("READ ONLY"), 9))
            self.ot_audit_summary = self.paragraph(
                _nt_tr("Waiting for comparison. Scan Native and OpenType classes "
                "to see which glyphs are in sync.")
            )
            self.ot_audit_summary.setFont(theme.native_font(QtGui, self.ui_font_family, 13))
            summary_row.addWidget(self.ot_audit_summary, 1)
            layout.addWidget(summary_band)
            # The contextual card above this tab already explains read-only
            # comparison; this second summary repeats the same information.
            summary_band.setVisible(False)

            tables = QtGui.QHBoxLayout()
            tables.setSpacing(8)
            native_panel = self.make_card(
                "otAuditNativePanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 14
            )
            native_col = QtGui.QVBoxLayout(native_panel)
            native_col.setContentsMargins(1, 1, 1, 1)
            native_col.setSpacing(0)
            native_head = QtGui.QFrame()
            native_head.setObjectName("otAuditPanelHead")
            native_head_row = QtGui.QHBoxLayout(native_head)
            native_head_row.setContentsMargins(12, 8, 12, 8)
            native_head_row.addWidget(self.heading(
                _nt_tr("Class cross-check"), 11, M3_LIGHT["primary"]
            ))
            native_head_row.addStretch(1)
            self.ot_audit_count_label = self.paragraph(_nt_tr("Not scanned"))
            self.ot_audit_count_label.setFont(theme.native_font(QtGui, self.ui_font_family, 13))
            self.ot_audit_count_label.setWordWrap(False)
            self.ot_audit_count_label.setSizePolicy(QtGui.QSizePolicy.Minimum, QtGui.QSizePolicy.Preferred)
            self.ot_audit_count_label.setMinimumWidth(150)
            native_head_row.addWidget(self.ot_audit_count_label)
            self.ot_audit_details_button = _nt_new(QtGui.QPushButton, _nt_tr("Details"))
            self.ot_audit_details_button.setObjectName("nativeReport")
            _nt_ui(self.ot_audit_details_button, 'setToolTip', 
                _nt_tr("Open how Native and OpenType classes were compared.")
            )
            native_head_row.addWidget(self.ot_audit_details_button)
            native_col.addWidget(native_head)
            # No column-header strip: rows can sit directly beneath the
            # divider as in the compact HTML cross-check prototype.
            self.ot_audit_table = QtGui.QTreeWidget()
            self.ot_audit_table.setColumnCount(4)
            _nt_ui(self.ot_audit_table, 'setHeaderLabels', 
                [_nt_tr("Native class"), _nt_tr("OpenType class"), _nt_tr("Result"), "N / OT"]
            )
            self.ot_audit_table.setRootIsDecorated(False)
            self.ot_audit_table.setIndentation(0)
            self.ot_audit_table.setUniformRowHeights(False)
            self.ot_audit_table.setAlternatingRowColors(True)
            self.configure_tree_columns(
                self.ot_audit_table, (174, 0, 52, 92), (0,)
            )
            browse_body = QtGui.QWidget()
            browse_layout = QtGui.QVBoxLayout(browse_body)
            browse_layout.setContentsMargins(8, 7, 8, 8)
            browse_layout.setSpacing(0)
            browse_layout.addWidget(self.ot_audit_table, 1)
            native_col.addWidget(browse_body, 1)
            tables.addWidget(native_panel, 7)

            difference_panel = self.make_card(
                "otAuditGlyphPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 14
            )
            difference_col = QtGui.QVBoxLayout(difference_panel)
            difference_col.setContentsMargins(1, 1, 1, 1)
            difference_col.setSpacing(0)
            inspector_head = QtGui.QFrame()
            inspector_head.setObjectName("otAuditInspectorHead")
            inspector_head_col = QtGui.QVBoxLayout(inspector_head)
            inspector_head_col.setContentsMargins(12, 8, 12, 8)
            inspector_head_col.setSpacing(5)
            inspector_status_row = QtGui.QHBoxLayout()
            self.ot_audit_detail = self.heading(_nt_tr("Select a class"), 10)
            self.ot_audit_detail.setWordWrap(True)
            # Let the title use the available width; otherwise the MATCH
            # badge sits beside a squeezed label and breaks (LEFT) onto an
            # unnecessary second line in FontLab's PythonQt layout.
            inspector_status_row.addWidget(self.ot_audit_detail, 1)
            self.ot_audit_status_badge = _nt_new(QtGui.QLabel, "--")
            self.ot_audit_status_badge.setAlignment(QtCore.Qt.AlignCenter)
            self.ot_audit_status_badge.setFixedHeight(24)
            self.ot_audit_status_badge.setStyleSheet(
                "background:%s;color:%s;padding:3px 9px;"
                "border-radius:12px;font-weight:bold;font-size:9px;" % (
                    M3_LIGHT["surfaceContainerHigh"],
                    M3_LIGHT["onSurfaceVariant"]
                )
            )
            inspector_status_row.addWidget(self.ot_audit_status_badge)
            inspector_head_col.addLayout(inspector_status_row)
            self.ot_audit_reason = self.paragraph(
                _nt_tr("Click a class to compare its glyph members.")
            )
            inspector_head_col.addWidget(self.ot_audit_reason)
            difference_col.addWidget(inspector_head)

            inspector_body = QtGui.QWidget()
            inspector_body_col = QtGui.QVBoxLayout(inspector_body)
            inspector_body_col.setContentsMargins(12, 8, 12, 8)
            inspector_body_col.setSpacing(8)
            comparison_label = self.paragraph(_nt_tr("GLYPHS THAT DIFFER"))
            comparison_label.setFont(theme.native_font(QtGui, self.ui_font_family, 11, True))
            # The inspector title already identifies what these glyphs are.
            # A second all-caps heading adds noise above a headerless list.
            comparison_label.setVisible(False)
            inspector_body_col.addWidget(comparison_label)
            # Important states get their own notice, never an extra sentence
            # buried at the end of the numeric comparison summary.
            self.ot_audit_notice = QtGui.QFrame()
            self.ot_audit_notice.setObjectName("otAuditReviewCard")
            notice_layout = QtGui.QVBoxLayout(self.ot_audit_notice)
            notice_layout.setContentsMargins(12, 8, 12, 8)
            notice_layout.setSpacing(5)
            self.ot_audit_notice_title = self.heading("", 10)
            notice_layout.addWidget(self.ot_audit_notice_title)
            self.ot_audit_notice_description = self.paragraph("")
            notice_layout.addWidget(self.ot_audit_notice_description)
            inspector_body_col.addWidget(self.ot_audit_notice)
            self.ot_audit_notice.setVisible(False)
            self.ot_audit_glyph_table = QtGui.QTreeWidget()
            self.ot_audit_glyph_table.setColumnCount(3)
            _nt_ui(self.ot_audit_glyph_table, 'setHeaderLabels', 
                ["Glyph", "Native", "OpenType"]
            )
            self.ot_audit_glyph_table.setRootIsDecorated(False)
            self.ot_audit_glyph_table.setAlternatingRowColors(True)
            self.ot_audit_glyph_table.setSelectionMode(
                QtGui.QAbstractItemView.NoSelection
            )
            self.configure_tree_columns(
                self.ot_audit_glyph_table, (200, 0, 110), (0,)
            )
            self.ot_audit_glyph_table.setSizePolicy(
                QtGui.QSizePolicy.Expanding, QtGui.QSizePolicy.Expanding
            )
            self.ot_audit_glyph_table.setMinimumHeight(0)
            inspector_body_col.addWidget(self.ot_audit_glyph_table, 1)

            # Keep the notice at the top when the table is hidden. When the
            # table is visible its stretch takes the remaining panel height.
            inspector_body_col.addStretch(0)
            difference_col.addWidget(inspector_body, 1)

            inspector_footer = QtGui.QFrame()
            inspector_footer.setObjectName("otAuditInspectorFooter")
            inspector_footer_row = QtGui.QHBoxLayout(inspector_footer)
            inspector_footer_row.setContentsMargins(12, 8, 12, 8)
            inspector_footer_row.setSpacing(8)
            self.ot_audit_footer_note = self.paragraph(
                _nt_tr("Comparison only")
            )
            inspector_footer_row.addWidget(self.ot_audit_footer_note, 1)
            self.ot_audit_to_sync = _nt_new(QtGui.QPushButton, _nt_tr("Go to OpenType sync  >"))
            self.ot_audit_to_sync.setObjectName("otAuditSync")
            self.ot_audit_to_sync.setEnabled(False)
            to_sync = lambda *args: self.kerning_tabs.setCurrentIndex(2)
            self.ot_audit_to_sync.clicked.connect(to_sync)
            self.connections.append((self.ot_audit_to_sync.clicked, to_sync))
            inspector_footer_row.addWidget(self.ot_audit_to_sync)
            difference_col.addWidget(inspector_footer)
            # The banner above the tables is the one place to proceed.
            # A second CTA at the bottom of this inspector was redundant.
            inspector_footer.setVisible(False)
            tables.removeWidget(native_panel)
            split = QtGui.QSplitter(QtCore.Qt.Horizontal)
            split.setChildrenCollapsible(False)
            split.setHandleWidth(self.components.WORKSPACE_GAP)
            split.addWidget(native_panel)
            split.addWidget(difference_panel)
            split.setStretchFactor(0, 7)
            split.setStretchFactor(1, 5)
            split.setSizes([520, 380])
            tables.addWidget(split, 1)
            layout.addLayout(tables, 1)

            self.ot_audit_notes = QtGui.QPlainTextEdit()
            self.ot_audit_notes.setReadOnly(True)
            self.ot_audit_notes.setMinimumHeight(72)
            self.ot_audit_notes.setMaximumHeight(150)
            self.ot_audit_notes.setPlainText(
                _nt_tr("No scan yet. One OT class may be used in both kerning "
                "positions; each Native side is verified separately. "
                "Nothing will be modified.")
            )
            self.ot_audit_notes.setVisible(False)
            self.ot_audit_details_button.clicked.connect(
                self.toggle_ot_audit_details
            )
            layout.addWidget(self.ot_audit_notes)
            self.ot_audit_scan_button.clicked.connect(
                lambda *args: self.safe_ot_crosscheck(self.run_ot_crosscheck)
            )
            class_focus = lambda item, old: self.show_ot_audit_class(item)
            self.ot_audit_table.currentItemChanged.connect(class_focus)
            self.connections.append(
                (self.ot_audit_table.currentItemChanged, class_focus)
            )
            return page

        def toggle_ot_audit_details(self):
            self.show_readonly_details_dialog(
                _nt_tr("Cross-check details"),
                _nt_tr("Read-only notes on class matching and the OpenType reader."),
                read_qt_value(self.ot_audit_notes, "toPlainText", "")
            )

        def set_ot_audit_status_badge(self, status):
            colors = {
                "MATCH": (SUCCESS_COLOR, "transparent"),
                "DIFFERENT": (M3_LIGHT["onTertiaryContainer"],
                              M3_LIGHT["tertiaryContainer"]),
            }
            foreground, background = colors.get(status, (
                M3_LIGHT["onSurfaceVariant"], M3_LIGHT["surfaceContainerHigh"]
            ))
            _nt_ui(self.ot_audit_status_badge, 'setText', {
                "MATCH": _nt_tr("IN SYNC"),
                "DIFFERENT": _nt_tr("DIFFERS"),
                "AMBIGUOUS": _nt_tr("REVIEW"),
                "UNMAPPED": _nt_tr("REVIEW"),
            }.get(status, status))
            self.ot_audit_status_badge.setStyleSheet(
                "background:%s;color:%s;padding:3px 9px;"
                "border:0;border-radius:12px;font-weight:normal;font-size:13px;" % (
                    background, foreground
                )
            )

        def install_ot_audit_result_capsule(self, item, status, label):
            """Compact status capsule; left/right rows remain neutral.

            QTreeWidgetItem cannot draw rounded backgrounds itself. A tiny
            QLabel in the Result column does, while mouse events pass through
            to the row selection. If PythonQt disallows item widgets, the
            already-set colored plain text remains an accessible fallback.
            Never draw a capsule on top of that same plain text.
            """
            if not hasattr(self.ot_audit_table, "setItemWidget"):
                return
            colors = {
                "MATCH": (M3_LIGHT.get("onPrimary", "#FFFFFF"), SUCCESS_COLOR),
                "DIFFERENT": (M3_LIGHT["onTertiaryContainer"],
                              M3_LIGHT["tertiaryContainer"]),
            }
            ink, surface = colors.get(status, (
                M3_LIGHT["onTertiaryContainer"],
                M3_LIGHT["tertiaryContainer"]
            ))
            try:
                host = QtGui.QWidget(self.ot_audit_table)
                host.setStyleSheet("background:transparent;border:0;")
                badge_row = QtGui.QHBoxLayout(host)
                badge_row.setContentsMargins(5, 0, 0, 0)
                badge_row.setSpacing(0)
                badge = _nt_new(QtGui.QLabel, _nt_tr(label))
                badge.setFixedHeight(22)
                badge.setAlignment(QtCore.Qt.AlignCenter)
                badge.setStyleSheet(
                    "background:%s;color:%s;border:0;border-radius:11px;"
                    "padding:0px 8px;font-size:9px;font-weight:bold;" %
                    (surface, ink)
                )
                badge_row.addWidget(badge, 0, QtCore.Qt.AlignVCenter)
                badge_row.addStretch(1)
                # Qt needs row height to include the embedded label; otherwise
                # PythonQt can position a 22px capsule below a shallow row.
                try:
                    item.setSizeHint(2, QtCore.QSize(155, 36))
                except Exception:
                    # A FontLab build may expose item widgets but not QSize.
                    pass
                try:
                    host.setAttribute(
                        QtCore.Qt.WA_TransparentForMouseEvents, True
                    )
                except Exception:
                    pass
                self.ot_audit_table.setItemWidget(item, 2, host)
                # setItemWidget does NOT replace QTreeWidgetItem's own text.
                # Leaving it intact caused the visible double/shifted labels.
                _nt_ui(item, 'setText', 2, "")
            except Exception:
                # A styling-only failure must not stop a read-only comparison.
                pass

        def install_row_pill(self, table, item, column, label, tone="neutral"):
            """Draw only small non-interactive badges, never Qt checkboxes.

            The QTreeWidgetItem plain text is a fallback if PythonQt rejects
            embedded labels. Its contents are cleared ONLY after a successful
            setItemWidget, preventing the duplicate text seen in earlier tests.
            """
            if not hasattr(table, "setItemWidget"):
                return
            colors = {
                "neutral": (M3_LIGHT["onPrimaryContainer"],
                            M3_LIGHT["surfaceContainer"]),
                "accent": (M3_LIGHT["onPrimaryContainer"],
                           M3_LIGHT["primaryContainer"]),
                "ready": (M3_LIGHT["onPrimaryContainer"],
                          M3_LIGHT["primaryContainer"]),
                "match": (M3_LIGHT.get("onPrimary", "#FFFFFF"), SUCCESS_COLOR),
                "warning": (M3_LIGHT["onTertiaryContainer"],
                            M3_LIGHT["tertiaryContainer"]),
            }
            ink, surface = colors.get(tone, colors["neutral"])
            try:
                host = QtGui.QWidget(table)
                host.setStyleSheet("background:transparent;border:0;")
                line = QtGui.QHBoxLayout(host)
                line.setContentsMargins(3, 0, 2, 0)
                line.setSpacing(0)
                pill = _nt_new(QtGui.QLabel, _nt_tr(label))
                pill.setFixedHeight(21)
                pill.setAlignment(QtCore.Qt.AlignCenter)
                pill.setStyleSheet(
                    "background:%s;color:%s;border:0;border-radius:10px;"
                    "padding:0px 7px;font-size:11px;font-weight:normal;" %
                    (surface, ink)
                )
                if tone in ("neutral", "accent"):
                    kind = "tag" if tone == "neutral" else "accent"
                    self.components.register_browse_chip(pill, kind, self.ui_font_family)
                    self.components.style_browse_chip(pill, kind, bool(read_qt_value(item, "isSelected", False)), self.ui_font_family)
                if tone in ("accent", "ready", "warning", "match"):
                    line.addStretch(1)
                    line.addWidget(pill)
                    if tone == "accent":
                        line.addStretch(1)
                else:
                    line.addWidget(pill)
                    line.addStretch(1)
                try:
                    item.setSizeHint(column, QtCore.QSize(0, self.components.ROW))
                except Exception:
                    pass
                try:
                    host.setAttribute(
                        QtCore.Qt.WA_TransparentForMouseEvents, True
                    )
                except Exception:
                    pass
                table.setItemWidget(item, column, host)
                _nt_ui(item, 'setText', column, "")
                if tone in ("neutral", "accent"):
                    self.components.bind_browse_chips(table)
                    self.components.sync_browse_item(table, item)
            except Exception:
                # Decorative badges must not interfere with class scanning.
                pass

        def install_audit_class_cell(self, item, class_name, side):
            """Native class and Left/Right side share one clean list cell."""
            table = self.ot_audit_table
            if not hasattr(table, "setItemWidget"):
                return
            try:
                # Keep selection and lookup stable after hiding cell text.
                item.setData(0, QtCore.Qt.UserRole, class_name)
                _nt_ui(item, 'setToolTip', 0, class_name)
                host = QtGui.QWidget(table)
                host.setObjectName("ntAuditClassCell")
                host.setStyleSheet("QWidget#ntAuditClassCell{background:transparent;border:0;}")
                line = QtGui.QHBoxLayout(host)
                line.setContentsMargins(8, 0, 0, 0)
                line.setSpacing(6)
                name = _nt_new(QtGui.QLabel, class_name)
                name.setStyleSheet("background:transparent;border:0;font-size:13px;")
                line.addWidget(name)
                side_pill = _nt_new(QtGui.QLabel, side)
                side_pill.setAlignment(QtCore.Qt.AlignCenter)
                side_pill.setFixedHeight(21)
                side_pill.setStyleSheet(
                    "background:%s;color:%s;border:0;border-radius:9px;"
                    "padding:0px 6px;font-size:11px;" % (
                        M3_LIGHT["surfaceContainer"],
                        M3_LIGHT["onPrimaryContainer"]
                    )
                )
                self.components.register_browse_chip(side_pill, "tag", self.ui_font_family)
                self.components.style_browse_chip(side_pill, "tag", bool(read_qt_value(item, "isSelected", False)), self.ui_font_family)
                line.addWidget(side_pill, 0, QtCore.Qt.AlignVCenter)
                line.addStretch(1)
                try:
                    item.setSizeHint(0, QtCore.QSize(170, 36))
                except Exception:
                    pass
                try:
                    host.setAttribute(
                        QtCore.Qt.WA_TransparentForMouseEvents, True
                    )
                except Exception:
                    pass
                table.setItemWidget(item, 0, host)
                _nt_ui(item, 'setText', 0, "")
                self.components.bind_browse_chips(table)
                self.components.sync_browse_item(table, item)
            except Exception:
                # In the fallback, the existing 'A (left)' text remains.
                pass

        def set_verified_mark(self, item):
            """One aligned, monochrome system tick for readback-only rows."""
            family = getattr(self, "system_icon_font_family", "")
            _nt_ui(item, 'setText', 0, WINDOWS_CHECK_GLYPH if family else "OK")
            if family:
                item.setFont(0, theme.native_font(QtGui, family, 12))
            try:
                item.setTextAlignment(
                    0, QtCore.Qt.AlignHCenter | QtCore.Qt.AlignVCenter
                )
            except Exception:
                pass

        def opentype_sync_page(self):
            """Preview selection with a separately confirmed FL8 guarded writer."""
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(12, 8, 12, 8)
            layout.setSpacing(8)

            head = QtGui.QHBoxLayout()
            head.addStretch(1)
            self.ot_sync_build_button = _nt_new(QtGui.QPushButton, _nt_tr("Find missing glyphs"))
            self.ot_sync_build_button.setObjectName("nativeScan")
            _nt_ui(self.ot_sync_build_button, 'setToolTip', 
                _nt_tr("Use the last Cross-check snapshot to plan OT additions. No writes.")
            )
            head.addWidget(self.ot_sync_build_button)
            self.ot_sync_fea_button = _nt_new(QtGui.QPushButton, _nt_tr("Compare an older .fea"))
            _nt_ui(self.ot_sync_fea_button, 'setToolTip', 
                _nt_tr("Test against an older .fea export while leaving the active font unchanged.")
            )
            head.addWidget(self.ot_sync_fea_button)
            self.ot_sync_report_button = _nt_new(QtGui.QPushButton, _nt_tr("FEA details"))
            self.ot_sync_report_button.setObjectName("nativeReport")
            _nt_ui(self.ot_sync_report_button, 'setToolTip', 
                _nt_tr("Open the proposed feature text, safety checks and readback.")
            )
            head.addWidget(self.ot_sync_report_button)
            self.ot_sync_build_button.hide()
            self.ot_sync_summary = self.paragraph(
                _nt_tr("First compare both sides. Then choose which missing glyphs "
                "to add to OpenType. Nothing changes until you confirm.")
            )
            self.ot_sync_summary.setVisible(False)
            layout.addWidget(self.ot_sync_summary)
            self.ot_sync_source_label = self.paragraph(
                _nt_tr("No comparison loaded yet. Saved .fea files are for review only.")
            )
            self.ot_sync_source_label.setVisible(False)
            layout.addWidget(self.ot_sync_source_label)

            grids = QtGui.QHBoxLayout()
            grids.setSpacing(8)
            left_panel = self.make_card(
                "otSyncClassesPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 14
            )
            left_layout = QtGui.QVBoxLayout(left_panel)
            left_layout.setContentsMargins(1, 1, 1, 1)
            left_layout.setSpacing(0)
            left_head_frame = QtGui.QFrame()
            left_head_frame.setObjectName('otSyncSectionHead')
            self.ot_sync_classes_title = self.heading("OT classes update", 10)
            self.ot_sync_select_all_button = _nt_new(QtGui.QPushButton, _nt_tr("All"))
            self.ot_sync_select_all_button.setEnabled(False)
            self.ot_sync_clear_button = _nt_new(QtGui.QPushButton, _nt_tr("Clear"))
            self.ot_sync_clear_button.setEnabled(False)
            left_layout.addWidget(left_head_frame)
            self.components.selector_header(left_head_frame, self.ot_sync_classes_title,
                (self.ot_sync_select_all_button, self.ot_sync_clear_button), None,
                QtCore, QtGui, self.theme, self.ui_font_family, M3_LIGHT)
            self.ot_sync_class_table = QtGui.QTreeWidget()
            self.ot_sync_class_table.setColumnCount(3)
            _nt_ui(self.ot_sync_class_table, 'setHeaderLabels', 
                [_nt_tr("OpenType class"), _nt_tr("Glyphs to add"), _nt_tr("Result")]
            )
            self.ot_sync_class_table.setRootIsDecorated(False)
            self.ot_sync_class_table.setAlternatingRowColors(True)
            self.configure_tree_columns(
                self.ot_sync_class_table, (165, 0, 170), (0, 2)
            )
            browse_body = QtGui.QWidget()
            browse_layout = QtGui.QVBoxLayout(browse_body)
            browse_layout.setContentsMargins(8, 7, 8, 8)
            browse_layout.setSpacing(0)
            browse_layout.addWidget(self.ot_sync_class_table, 1)
            self.components.selector_surface(left_panel, browse_body, M3_LIGHT)
            left_layout.addWidget(browse_body, 1)
            grids.addWidget(left_panel, 6)

            right_panel = self.make_card(
                "otSyncGlyphsPanel", M3_LIGHT["surfaceContainerLowest"],
                M3_LIGHT["outlineVariant"], 14
            )
            right_layout = QtGui.QVBoxLayout(right_panel)
            right_layout.setContentsMargins(1, 1, 1, 1)
            right_layout.setSpacing(0)
            right_head_frame = QtGui.QFrame()
            right_head_frame.setObjectName('otSyncSectionHead')
            right_header = QtGui.QHBoxLayout(right_head_frame)
            right_header.setContentsMargins(12, 8, 12, 8)
            self.ot_sync_glyph_heading = self.heading(_nt_tr("Glyphs you can add"), 10)
            right_header.addWidget(self.ot_sync_glyph_heading)
            right_layout.addWidget(right_head_frame)
            # Blocked/shared classes need an explanation that survives even
            # if the user does not notice the tiny class-list status pill.
            self.ot_sync_warning_card = QtGui.QFrame()
            self.ot_sync_warning_card.setObjectName("otSyncReviewCard")
            self.ot_sync_warning_card.setStyleSheet(
                "QFrame#otSyncReviewCard{background:%s;border:1px solid %s;"
                "border-radius:9px;}" % (
                    M3_LIGHT["tertiaryContainer"],
                    M3_LIGHT["tertiaryFixedDim"]
                )
            )
            warning_layout = QtGui.QVBoxLayout(self.ot_sync_warning_card)
            warning_layout.setContentsMargins(12, 8, 12, 8)
            warning_layout.setSpacing(5)
            self.ot_sync_warning_title = self.heading(
                "", 10, M3_LIGHT["onTertiaryContainer"]
            )
            warning_layout.addWidget(self.ot_sync_warning_title)
            self.ot_sync_warning_message = self.paragraph("")
            self.ot_sync_warning_message.setStyleSheet(
                "background:transparent;border:0;color:%s;" %
                M3_LIGHT["onTertiaryContainer"]
            )
            warning_layout.addWidget(self.ot_sync_warning_message)
            right_layout.addWidget(self.ot_sync_warning_card)
            self.ot_sync_warning_card.setVisible(False)
            self.ot_sync_glyph_table = QtGui.QTreeWidget()
            self.ot_sync_glyph_table.setColumnCount(3)
            _nt_ui(self.ot_sync_glyph_table, 'setHeaderLabels', 
                [_nt_tr("Select"), "Glyph", _nt_tr("Status")]
            )
            self.ot_sync_glyph_table.setRootIsDecorated(False)
            self.ot_sync_glyph_table.setAlternatingRowColors(True)
            self.configure_tree_columns(
                self.ot_sync_glyph_table, (46, 200, 122), (1,)
            )
            right_layout.addWidget(self.ot_sync_glyph_table, 1)
            grids.removeWidget(left_panel)
            split = QtGui.QSplitter(QtCore.Qt.Horizontal)
            split.setChildrenCollapsible(False)
            split.setHandleWidth(self.components.WORKSPACE_GAP)
            split.addWidget(left_panel)
            split.addWidget(right_panel)
            split.setStretchFactor(0, 4)
            split.setStretchFactor(1, 8)
            split.setSizes([340, 560])
            grids.addWidget(split, 1)
            layout.addLayout(grids, 1)

            preview_head = QtGui.QHBoxLayout()
            review_heading = self.heading(_nt_tr("Review OpenType changes"), 10)
            review_heading.setVisible(False)
            preview_head.addWidget(review_heading)
            preview_head.addStretch(1)
            self.ot_sync_selected_badge = self.paragraph(_nt_tr("0 selected"))
            self.ot_sync_selected_badge.setVisible(False)
            preview_head.addWidget(self.ot_sync_selected_badge)
            self.ot_preflight_button = _nt_new(QtGui.QPushButton, _nt_tr("Check changes"))
            _nt_ui(self.ot_preflight_button, 'setToolTip', 
                _nt_tr("Run a fresh FL8/FEA/Native safety check and show an exact "
                "diff. READ ONLY: this button never writes or saves.")
            )
            self.ot_preflight_button.setEnabled(False)
            self.ot_preflight_button.setVisible(False)
            preview_head.addWidget(self.ot_preflight_button)
            self.ot_writer_button = _nt_new(QtGui.QPushButton, _nt_tr("Add selected glyphs..."))
            _nt_ui(self.ot_writer_button, 'setToolTip', 
                _nt_tr("Saved FL8 font only. After PASS, choose a separate .fea "
                "backup and confirm. Exact readback; no automatic Compile or Save.")
            )
            self.ot_writer_button.setEnabled(False)
            self.ot_writer_button.setVisible(False)
            preview_head.addWidget(self.ot_writer_button)
            layout.addLayout(preview_head)
            self.ot_sync_latest_line = self.paragraph(
                _nt_tr("Latest: Nothing selected. Your font has not changed.")
            )
            # The contextual banner and summary already explain the next step.
            # Retain the internal status text, but avoid a duplicate UX line.
            self.ot_sync_latest_line.setVisible(False)
            layout.addWidget(self.ot_sync_latest_line)
            self.ot_sync_output = QtGui.QPlainTextEdit()
            self.ot_sync_output.setReadOnly(True)
            self.ot_sync_output.setMinimumHeight(96)
            self.ot_sync_output.setMaximumHeight(140)
            self.ot_sync_output.setPlainText(
                _nt_tr("READ ONLY / Run Cross-check, then build a preview. "
                "No automatic Apply or Save.")
            )
            self.ot_sync_output.setVisible(False)
            self.ot_sync_report_button.clicked.connect(self.toggle_ot_sync_report)
            layout.addWidget(self.ot_sync_output)

            self.ot_sync_build_button.clicked.connect(
                lambda *args: self.safe_ot_sync(self.build_ot_sync_from_audit)
            )
            self.ot_sync_fea_button.clicked.connect(
                lambda *args: self.safe_ot_sync(self.build_ot_sync_from_fea)
            )
            self.ot_preflight_button.clicked.connect(
                lambda *args: self.safe_ot_preflight()
            )
            self.ot_writer_button.clicked.connect(
                lambda *args: self.safe_ot_writer()
            )
            self.ot_sync_select_all_button.clicked.connect(
                lambda *args: self.safe_ot_sync(
                    lambda: self.set_ot_sync_all(True)
                )
            )
            self.ot_sync_clear_button.clicked.connect(
                lambda *args: self.safe_ot_sync(
                    lambda: self.set_ot_sync_all(False)
                )
            )
            class_changed = lambda item, old: self.safe_ot_sync(
                lambda: self.show_ot_sync_class(item)
            )
            glyph_changed = lambda item, col: self.safe_ot_sync(
                lambda: self.on_ot_sync_glyph_changed(item, col)
            )
            self.ot_sync_class_table.currentItemChanged.connect(class_changed)
            self.ot_sync_glyph_table.itemChanged.connect(glyph_changed)
            self.connections.extend([
                (self.ot_sync_class_table.currentItemChanged, class_changed),
                (self.ot_sync_glyph_table.itemChanged, glyph_changed),
            ])
            return page

        def toggle_ot_sync_report(self):
            self.show_readonly_details_dialog(
                _nt_tr("OpenType FEA details"),
                _nt_tr("Read-only FEA preview, safety checks and last writer result."),
                read_qt_value(self.ot_sync_output, "toPlainText", "")
            )

        def opentype_classes_page(self):
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(14, 13, 14, 13)
            layout.setSpacing(9)
            heading_row = QtGui.QHBoxLayout()
            heading_row.addWidget(self.heading(_nt_tr("OpenType Classes"), 12))
            heading_row.addStretch()
            search = QtGui.QLineEdit()
            _nt_ui(search, 'setPlaceholderText', _nt_tr("Search OT classes or glyphs..."))
            search.setEnabled(False)
            heading_row.addWidget(search)
            scan = _nt_new(QtGui.QPushButton, _nt_tr("Scan OT classes"))
            scan.setEnabled(False)
            _nt_ui(scan, 'setToolTip', _nt_tr("Enabled after verifying the OpenType reader API."))
            heading_row.addWidget(scan)
            layout.addLayout(heading_row)

            tables = QtGui.QHBoxLayout()
            tables.setSpacing(10)
            left = self.make_card(
                "otClassList", M3_LIGHT["surfaceContainerLow"],
                M3_LIGHT["outlineVariant"], 16
            )
            left_layout = QtGui.QVBoxLayout(left)
            left_layout.setContentsMargins(10, 10, 10, 10)
            left_layout.addWidget(self.heading(_nt_tr("CLASS DIRECTORY"), 10))
            left_layout.addWidget(self.paragraph(
                _nt_tr("Name, side, membership count, and linked features.")
            ))
            left_layout.addWidget(self.empty_ot_table(
                ["Class", "Type / Side", "Members", "Features"],
                [150, 110, 75, 120]
            ), 1)
            tables.addWidget(left, 7)
            right = self.make_card(
                "otClassInspect", M3_LIGHT["surfaceContainerLow"],
                M3_LIGHT["outlineVariant"], 16
            )
            right_layout = QtGui.QVBoxLayout(right)
            right_layout.setContentsMargins(10, 10, 10, 10)
            right_layout.addWidget(self.heading(_nt_tr("CLASS MEMBERS"), 10))
            right_layout.addWidget(self.paragraph(
                _nt_tr("Choose a class to inspect its glyphs and references.")
            ))
            right_layout.addWidget(self.empty_ot_table(
                ["Glyph name", "Unicode / Source"], [210, 130]
            ), 1)
            tables.addWidget(right, 5)
            layout.addLayout(tables, 1)
            layout.addWidget(self.paragraph(
                _nt_tr("READER NOT CONNECTED / No OpenType class data shown yet.")
            ))
            return page

        def opentype_features_page(self):
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(14, 13, 14, 13)
            layout.setSpacing(9)
            layout.addWidget(self.heading(_nt_tr("Feature Explorer"), 12))
            layout.addWidget(self.paragraph(
                _nt_tr("Planned coverage: kern, liga, locl, smcp, c2sc, aalt, "
                "ss01-ss20, and additional OpenType features.")
            ))
            columns = QtGui.QHBoxLayout()
            columns.setSpacing(10)
            feature_list = self.make_card(
                "otFeatureList", M3_LIGHT["surfaceContainerLow"],
                M3_LIGHT["outlineVariant"], 16
            )
            list_layout = QtGui.QVBoxLayout(feature_list)
            list_layout.addWidget(self.heading(_nt_tr("FEATURES"), 10))
            list_layout.addWidget(self.empty_ot_table(
                ["Tag", "Status", "Lookups"], [110, 120, 100]
            ), 1)
            columns.addWidget(feature_list, 5)
            feature_detail = self.make_card(
                "otFeatureDetail", M3_LIGHT["surfaceContainerLow"],
                M3_LIGHT["outlineVariant"], 16
            )
            detail_layout = QtGui.QVBoxLayout(feature_detail)
            detail_layout.addWidget(self.heading(_nt_tr("FEATURE DETAILS"), 10))
            details = QtGui.QPlainTextEdit()
            details.setReadOnly(True)
            details.setPlainText(
                _nt_tr("OpenType feature code and class references will appear here "
                "after the read-only feature scanner is verified.")
            )
            detail_layout.addWidget(details, 1)
            columns.addWidget(feature_detail, 7)
            layout.addLayout(columns, 1)
            return page

        def opentype_validation_page(self):
            page = QtGui.QWidget()
            layout = QtGui.QVBoxLayout(page)
            layout.setContentsMargins(14, 13, 14, 13)
            layout.addWidget(self.heading(_nt_tr("OpenType Validation"), 12))
            layout.addWidget(self.paragraph(
                _nt_tr("Future checks: missing glyphs, duplicate memberships, "
                "broken class references, unsupported lookups, and feature dependencies.")
            ))
            results = QtGui.QPlainTextEdit()
            results.setReadOnly(True)
            results.setPlainText(
                _nt_tr("No checks available in this section yet.\n\n"
                "To compare kerning groups or add glyphs to OpenType kern, "
                "open Kerning Studio. Other OpenType features are planned.")
            )
            layout.addWidget(results, 1)
            return page

        def opentype_page(self):
            filename = "OpenTypeUI.py"
            path = companion_script_hint(filename)
            if not path:
                picked = QtGui.QFileDialog.getOpenFileName(self, _nt_tr("Locate OpenType Studio tab module"), "", "Python scripts (*.py)")
                path = picked[0] if isinstance(picked, (tuple, list)) else picked
            if not path:
                page = QtGui.QWidget()
                layout = QtGui.QVBoxLayout(page)
                layout.addWidget(self.paragraph("OpenType Studio module not found: " + filename))
                return page
            try:
                module = load_exact_readonly_module(str(path), filename, "_nghiatype_opentype_studio_tab", ("create_tab",))
                return module.create_tab(self, fontlab, QtCore, QtGui)
            except Exception as exc:
                page = QtGui.QWidget()
                layout = QtGui.QVBoxLayout(page)
                layout.addWidget(self.paragraph("OpenType Studio unavailable: " + str(exc)))
                return page


        def glyph_studio_modular_page(self):
            """Use the isolated Glyph Studio tab; leave the old implementation and Kerning untouched."""
            filename = "GlyphUI.py"
            path = companion_script_hint(filename)
            if not path:
                picked = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Locate Glyph Studio tab module"), "", "Python scripts (*.py)")
                path = picked[0] if isinstance(picked, (tuple, list)) else picked
            if not path:
                raise RuntimeError("Glyph Studio requires " + filename + " in modules/glyph")
            module = load_exact_readonly_module(
                str(path), filename, "_nghiatype_glyph_studio_tab_v2", ("create_tab",))
            module.enable_native_minimize(self, QtCore)
            self._glyph_module_directory = os.path.dirname(os.path.abspath(str(path)))
            return module.create_tab(self, fontlab, QtCore, QtGui)

        def glyph_studio_page(self):
            """Unified Glyph Studio: discover -> preview -> guarded create/link."""
            self.glyph_engine = None
            self.glyph_plan = None
            self.glyph_preview_path = None
            self.glyph_preview_names = None
            self.glyph_write_attempted = False
            self.glyph_last_verified_apply = None  # Only set after an engine readback result.
            self.glyph_control_updating = False
            self.glyph_family_pairs = {}
            page = QtGui.QWidget()
            outer = QtGui.QVBoxLayout(page)
            outer.setContentsMargins(24, 20, 24, 19)
            outer.setSpacing(12)
            outer.addWidget(self.heading(_nt_tr('Glyph Studio \u00b7 Accented Alternates'), 16))
            outer.addWidget(self.paragraph(
                _nt_tr('Select an existing base and alternate. Create missing accented glyphs, '
                'remap their component recipes, and verify readback. '
                'Original accented glyphs are optional. No automatic Save.')
            ))

            selection = self.make_card('glyphScopeBand', M3_LIGHT['surfaceContainerLow'],
                                       M3_LIGHT['outlineVariant'], 10)
            select_layout = QtGui.QHBoxLayout(selection)
            select_layout.setContentsMargins(15, 12, 15, 12)
            select_layout.setSpacing(12)
            base_group = QtGui.QVBoxLayout()
            base_group.addWidget(self.paragraph(_nt_tr('BASE GLYPH')))
            self.glyph_base_combo = QtGui.QComboBox()
            self.components.combo_popup(self.glyph_base_combo, QtCore, QtGui, self.ui_font_family)
            self.glyph_base_combo.setMinimumWidth(150)
            base_group.addWidget(self.glyph_base_combo)
            select_layout.addLayout(base_group,1)
            alt_group = QtGui.QVBoxLayout()
            alt_group.addWidget(self.paragraph(_nt_tr('ALTERNATE GLYPH')))
            self.glyph_alt_combo = QtGui.QComboBox()
            self.components.combo_popup(self.glyph_alt_combo, QtCore, QtGui, self.ui_font_family)
            self.glyph_alt_combo.setMinimumWidth(180)
            alt_group.addWidget(self.glyph_alt_combo)
            select_layout.addLayout(alt_group,1)
            self.glyph_refresh_button = _nt_new(QtGui.QPushButton, _nt_tr('Refresh glyphs'))
            _nt_ui(self.glyph_refresh_button, 'setToolTip', _nt_tr('Read available alternate pairs in the active FontLab font'))
            select_layout.addWidget(self.glyph_refresh_button)
            outer.addWidget(selection)

            controls = QtGui.QHBoxLayout()
            self.glyph_source_link_checkbox = _nt_new(QtGui.QCheckBox, _nt_tr('Allow replacing source-linked recipes'))
            self.glyph_source_link_checkbox.setChecked(False)
            _nt_ui(self.glyph_source_link_checkbox, 'setToolTip', 
                _nt_tr('Only existing target recipes that directly link the source glyph. '
                'Custom drawn recipes remain protected.')
            )
            controls.addWidget(self.glyph_source_link_checkbox)
            self.glyph_create_sources_checkbox = _nt_new(QtGui.QCheckBox, _nt_tr('Also create missing source glyphs'))
            self.glyph_create_sources_checkbox.setChecked(False)
            _nt_ui(self.glyph_create_sources_checkbox, 'setToolTip', 
                _nt_tr('OFF (recommended): create accented ALTERNATES directly from the catalog recipe. '
                'Original accented source glyphs are not required or changed. '
                'ON: also create missing original accented source glyphs; source base anchors must exist.')
            )
            controls.addWidget(self.glyph_create_sources_checkbox)
            controls.addStretch(1)
            outer.addLayout(controls)

            bar = QtGui.QHBoxLayout()
            self.glyph_preview_button = _nt_new(QtGui.QPushButton, _nt_tr('Scan & Preview'))
            self.glyph_preview_button.setObjectName('nativeScan')
            self.glyph_apply_button = _nt_new(QtGui.QPushButton, _nt_tr('Apply...'))
            self.glyph_apply_button.setObjectName('glyphApply')
            self.glyph_apply_button.setEnabled(False)
            _nt_ui(self.glyph_apply_button, 'setToolTip', _nt_tr('Scan & Preview to see pending alternate glyphs.'))
            self.glyph_copy_button = _nt_new(QtGui.QPushButton, _nt_tr('Copy Glyphtext'))
            bar.addWidget(self.glyph_preview_button)
            bar.addWidget(self.glyph_apply_button)
            bar.addStretch(1)
            bar.addWidget(self.glyph_copy_button)
            outer.addLayout(bar)

            self.glyph_notice = self.paragraph(
                _nt_tr('Choose a base/alternate pair, then Scan & Preview. Scan never changes the font.')
            )
            self.glyph_notice.setWordWrap(True)
            self.glyph_notice.setStyleSheet(
                'color:%s;background:%s;border:1px solid %s;'
                'border-radius:8px;padding:11px 13px;' % (
                    M3_LIGHT['onSurface'], M3_LIGHT['surfaceContainerLow'],
                    M3_LIGHT['outlineVariant'])
            )
            outer.addWidget(self.glyph_notice)
            self.glyph_table = QtGui.QTreeWidget()
            self.glyph_table.setColumnCount(4)
            _nt_ui(self.glyph_table, 'setHeaderLabels', [_nt_tr('Source glyph'), _nt_tr('Alternate'), _nt_tr('Proposed recipe'), _nt_tr('Action')])
            self.glyph_table.setRootIsDecorated(False)
            self.glyph_table.setAlternatingRowColors(True)
            self.configure_tree_columns(self.glyph_table,[170,210,370,220],(2,))
            outer.addWidget(self.glyph_table,2)
            self.glyph_log = QtGui.QPlainTextEdit()
            self.glyph_log.setReadOnly(True)
            self.glyph_log.setPlainText(
                _nt_tr('Unified Glyph Studio \u00b7 Creates accented alternate glyphs directly. '
                'Optional: create original accented glyphs too. Existing drawings/recipes are protected. '
                'No automatic Save.')
            )
            self.glyph_log.setMinimumHeight(95)
            outer.addWidget(self.glyph_log,1)

            base_changed = lambda *args: self.on_glyph_base_changed()
            alt_changed = lambda *args: self.invalidate_glyph_preview()
            refresh_clicked = lambda *args: self.safe_glyph(self.refresh_glyph_families)
            preview_clicked = lambda *args: self.safe_glyph(self.scan_glyph_batch)
            apply_clicked = lambda *args: self.safe_glyph(self.apply_glyph_batch)
            copy_clicked = lambda *args: self.safe_glyph(self.copy_glyphtext)
            source_changed = lambda *args: self.invalidate_glyph_preview()
            for signal,callback in (
                (self.glyph_base_combo.currentIndexChanged,base_changed),
                (self.glyph_alt_combo.currentIndexChanged,alt_changed),
                (self.glyph_refresh_button.clicked,refresh_clicked),
                (self.glyph_preview_button.clicked,preview_clicked),
                (self.glyph_apply_button.clicked,apply_clicked),
                (self.glyph_copy_button.clicked,copy_clicked),
                (self.glyph_source_link_checkbox.toggled,source_changed),
                (self.glyph_create_sources_checkbox.toggled,source_changed),
            ):
                signal.connect(callback)
                self.connections.append((signal,callback))
            self.refresh_glyph_families()
            return page

        def invalidate_glyph_preview(self):
            if getattr(self,'glyph_control_updating',False):
                return
            self.glyph_plan = None
            self.glyph_apply_button.setEnabled(False)
            _nt_ui(self.glyph_notice, 'setText', _nt_tr('Selection changed. Scan & Preview again before applying.'))

        def refresh_glyph_families(self):
            font=fontlab.CurrentFont()
            if font is None:
                names=set()
            else:
                names=set(str(g.name) for g in font.glyphs)
            mapping={}
            # Never invent an alternate. Only list actual BASE and BASE.<suffix> pairs.
            for name in names:
                if '.' not in name: continue
                base,suffix=name.split('.',1)
                if not base or base not in names or not suffix: continue
                if re.match(r'^(?:[0-9]{3}|ss[0-9]{2})$',suffix,re.I):
                    mapping.setdefault(base,[]).append(name)
            old_base=str(read_qt_value(self.glyph_base_combo, 'currentText', '') or '')
            old_alt=str(read_qt_value(self.glyph_alt_combo, 'currentText', '') or '')
            self.glyph_family_pairs={k:sorted(set(v)) for k,v in mapping.items()}
            bases=sorted(mapping,key=lambda n:(n.casefold(),n))
            self.glyph_control_updating=True
            try:
                self.glyph_base_combo.clear()
                for b in bases: _nt_ui(self.glyph_base_combo, 'addItem', b)
                selected=old_base if old_base in bases else ('E' if 'E' in bases else ('A' if 'A' in bases else (bases[0] if bases else '')))
                if selected:
                    self.glyph_base_combo.setCurrentIndex(bases.index(selected))
                self._repopulate_glyph_alternates(selected,old_alt)
            finally:
                self.glyph_control_updating=False
            self.invalidate_glyph_preview()
            if not bases:
                _nt_ui(self.glyph_notice, 'setText', _nt_tr('No existing base + alternate pair found. Create an alternate base in FontLab, then Refresh glyphs.'))
            else:
                _nt_ui(self.glyph_notice, 'setText', _nt_tr('Found %d base families. Select a pair and Scan & Preview.') % len(bases))

        def _repopulate_glyph_alternates(self,base,preferred=''):
            alts=self.glyph_family_pairs.get(base,[])
            self.glyph_alt_combo.clear()
            for alt in alts: _nt_ui(self.glyph_alt_combo, 'addItem', alt)
            if alts:
                selected=preferred if preferred in alts else alts[0]
                self.glyph_alt_combo.setCurrentIndex(alts.index(selected))

        def on_glyph_base_changed(self):
            if self.glyph_control_updating: return
            self.glyph_control_updating=True
            try:
                self._repopulate_glyph_alternates(str(read_qt_value(self.glyph_base_combo, 'currentText', '') or ''))
            finally:
                self.glyph_control_updating=False
            self.invalidate_glyph_preview()

        def safe_glyph(self, action):
            try:
                action()
            except Exception:
                trace = traceback.format_exc()
                print('NGHIATYPE GLYPH STUDIO ERROR:\n' + trace)
                self.glyph_plan = None
                self.glyph_apply_button.setEnabled(False)
                verified = getattr(self, 'glyph_last_verified_apply', None)
                if verified is not None and verified.get('ok') is True:
                    _nt_ui(self.glyph_notice, 'setText', 
                        _nt_tr('Glyph creation PASS, but GUI display had an error. Scan again to refresh.'))
                    self.glyph_log.setPlainText(str(verified.get('log', '')) +
                        '\nGUI DISPLAY ERROR:\n' + trace[-4000:])
                else:
                    _nt_ui(self.glyph_notice, 'setText', 
                        _nt_tr('Operation stopped. See log; Scan again to continue. '
                        'If a glyph was left incomplete, review it manually.'))
                    self.glyph_log.setPlainText(trace[-8000:])
                self.glyph_write_attempted = False

        def get_glyph_engine(self):
            if self.glyph_engine is not None:
                return self.glyph_engine
            path=companion_script_hint(GLYPH_ENGINE_FILENAME)
            if not path:
                chosen=QtGui.QFileDialog.getOpenFileName(
                    self,_nt_tr('Select Unified Glyph Studio engine'),'', 'Python scripts (*.py)'
                )
                if isinstance(chosen,(tuple,list)): chosen=chosen[0]
                path=str(chosen or '').strip()
            if not path:
                raise RuntimeError('Missing '+GLYPH_ENGINE_FILENAME+'. Keep the project module folders intact.')
            module=load_exact_readonly_module(
                path, GLYPH_ENGINE_FILENAME, '_nghiatype_glyph_unified_ui',
                ('gui_preview','gui_apply','gui_audit_partial_resume','snapshot','inventory','plan_family')
            )
            self.glyph_engine=module
            return module

        def scan_glyph_batch(self):
            self.glyph_last_verified_apply=None
            self.glyph_plan=None
            self.glyph_apply_button.setEnabled(False)
            self.glyph_table.clear()
            base=str(read_qt_value(self.glyph_base_combo, 'currentText', '') or '')
            alt=str(read_qt_value(self.glyph_alt_combo, 'currentText', '') or '')
            if not base or not alt:
                _nt_ui(self.glyph_notice, 'setText', _nt_tr('Choose an existing base and alternate glyph first.'))
                return
            core=self.get_glyph_engine()
            plan=core.gui_preview([(base,alt)],
                allow_source_link=bool(read_qt_value(self.glyph_source_link_checkbox,'isChecked',False)),
                create_sources=bool(read_qt_value(self.glyph_create_sources_checkbox,'isChecked',False)))
            self.glyph_plan=plan
            counts={}
            for r in plan['rows']:
                state=r['status']
                counts[state]=counts.get(state,0)+1
                display={
                    'CREATE_TARGET':'Create source + target' if r.get('create_source') else 'Create alternate',
                    'FILL_BLANK':'Fill blank recipe',
                    'SOURCE_LINK':'Replace source link' if plan['allow_source_link'] else 'Source link (protected)',
                    'MATCHING':'Already linked',
                    'COMPONENTS_MATCH':'Components match (alias)',
                    'REVIEW':'Review manually',
                }.get(state,state)
                item=_nt_new(QtGui.QTreeWidgetItem, [r['source'],r['target'],r['proposal'],display])
                _nt_ui(item, 'setToolTip', 3,str(r.get('reason','') or display))
                _nt_ui(item, 'setToolTip', 2,str(r.get('proposal','')))
                self.glyph_table.addTopLevelItem(item)
            needed=plan['eligible']
            total=len(plan['rows'])
            review=counts.get('REVIEW',0)
            matched=counts.get('MATCHING',0)+counts.get('COMPONENTS_MATCH',0)
            _nt_ui(self.glyph_notice, 'setText', 
                _nt_tr('%d accented targets \u00b7 %d ready to create/link \u00b7 %d already correct \u00b7 '
                '%d review. %s No font changes.') % (
                    total,needed,matched,review,
                    'Preview complete.')
            )
            log_text=(
                'READ ONLY | %s -> %s | %s\n' % (base,alt,plan['filename'])+
                '\n'.join('%s | %s | %s => %s%s' % (
                    r['target'],r['status'],repr(r['old']),repr(r['proposal']),
                    ' | '+r['reason'] if r.get('reason') else '') for r in plan['rows'])
            )
            self.glyph_log.setPlainText(log_text)
            _nt_ui(self.glyph_apply_button, 'setText', _nt_tr('Apply %d target%s...') % (needed,_nt_plural(needed, 's')))
            # Every Scan is a fresh plan. Previous Apply errors cannot lock future work.
            can_apply = needed > 0
            self.glyph_apply_button.setEnabled(can_apply)
            _nt_ui(self.glyph_apply_button, 'setToolTip', 
                _nt_tr('Create or update the %d pending alternate glyph(s). No automatic Save.') % needed
                if can_apply else _nt_tr('All eligible glyphs already match, or need manual review.'))

        def refresh_fontlab_glyph_view(self):
            """Notify FontLab that its glyph LIST changed, not just outlines.

            Update()/UpdateAll() alone refresh previews, but in FL8 the Font
            Window chart may keep the old encoding until the user switches
            encodings. notifyPackageContentUpdated(package.id) is the proper
            FontLab notification for a changed glyph inventory. It does not
            change the selected encoding and does not Save the font.

            Return (content_notified, notes). A UI notification failure must
            never retroactively mark a successfully built recipe as failed.
            """
            notes = []
            notified = False
            font = None
            pkg = None
            try:
                font = fontlab.CurrentFont()
                if font is not None:
                    pkg = fontlab.flPackage(font)
            except Exception as exc:
                notes.append('font reference: %s: %s' % (type(exc).__name__, exc))

            items = getattr(fontlab, 'flItems', None)
            if items is not None and pkg is not None:
                # FontLab's flPackage ID, not a Unicode value/glyph index.
                package_id = read_qt_value(pkg, 'id', None)
                if isinstance(package_id, int) and not isinstance(package_id, bool) and package_id >= 0:
                    content_cb = getattr(items, 'notifyPackageContentUpdated', None)
                    if callable(content_cb):
                        try:
                            content_cb(package_id)
                            notified = True
                        except Exception as exc:
                            notes.append('notifyPackageContentUpdated: %s: %s' % (
                                type(exc).__name__, exc))
                    else:
                        notes.append('notifyPackageContentUpdated unavailable')
                else:
                    notes.append('flPackage.id unavailable')
                package_cb = getattr(items, 'notifyPackageUpdated', None)
                if callable(package_cb):
                    try:
                        package_cb(pkg)
                    except Exception as exc:
                        notes.append('notifyPackageUpdated: %s: %s' % (
                            type(exc).__name__, exc))
            else:
                notes.append('flItems or active package unavailable')

            # Keep preview updates, but target the ACTUAL font when possible.
            update = getattr(fontlab, 'Update', None)
            if callable(update):
                try:
                    if font is not None:
                        update(font)
                    else:
                        update()
                except Exception as exc:
                    notes.append('Update: %s: %s' % (type(exc).__name__, exc))
            update_all = getattr(fontlab, 'UpdateAll', None)
            if callable(update_all):
                try:
                    update_all()
                except Exception as exc:
                    notes.append('UpdateAll: %s: %s' % (type(exc).__name__, exc))
            return notified, '; '.join(notes)

        def apply_glyph_batch(self):
            plan = self.glyph_plan
            if not plan:
                raise RuntimeError('Scan & Preview before Apply.')
            if not plan['eligible']:
                _nt_ui(self.glyph_notice, 'setText', _nt_tr('Nothing to create or remap.'))
                return
            base = str(read_qt_value(self.glyph_base_combo, 'currentText', '') or '')
            alt = str(read_qt_value(self.glyph_alt_combo, 'currentText', '') or '')
            if (plan['families'] != [(base, alt)] or
                plan['allow_source_link'] != bool(read_qt_value(self.glyph_source_link_checkbox, 'isChecked', False)) or
                plan['create_sources'] != bool(read_qt_value(self.glyph_create_sources_checkbox, 'isChecked', False))):
                raise RuntimeError('Selection changed. Scan again.')
            # Apply button is explicit user consent; no additional checkbox dialog.
            # Engine rechecks font/recipes immediately before writing and will
            # preserve manually drawn glyphs and custom recipes.
            self.glyph_apply_button.setEnabled(False)
            self.glyph_write_attempted = True
            self.glyph_last_verified_apply = None
            result = self.get_glyph_engine().gui_apply(plan)
            self.glyph_last_verified_apply = result if result.get('ok') is True else None
            self.glyph_write_attempted = False
            self.glyph_plan = None  # A new Scan always builds a fresh plan.
            # Sync FontLab's Font Window after a real write so users do not
            # need to hit Refresh Font manually. Keep recipe PASS independent
            # of any optional UI refresh failure.
            chart_notified, refresh_note = self.refresh_fontlab_glyph_view()
            self.glyph_log.setPlainText(
                str(result.get('log', '')) + '\n' +
                ('FontLab notified: font glyph list changed; chart update requested.'
                 if chart_notified else
                 'FontLab chart notification not confirmed; see details.') +
                (' Details: ' + refresh_note if refresh_note else '')
            )
            count = int(read_qt_value(self.glyph_table, 'topLevelItemCount', 0) or 0)
            if result.get('ok'):
                for i in range(count):
                    item = self.glyph_table.topLevelItem(i)
                    if item is not None and str(item.text(3)).startswith(('Create', 'Fill', 'Replace')):
                        _nt_ui(item, 'setText', 3, _nt_tr('Created (unsaved)'))
                _nt_ui(self.glyph_notice, 'setText', 
                    _nt_tr('Done: %d/%d targets verified. Font Window update requested; not saved. '
                    'Check glyph placement, then Scan another family.') %
                    (result['partial'], result['expected']))
            else:
                _nt_ui(self.glyph_notice, 'setText', 
                    _nt_tr('%d/%d targets completed before an error. Check the log, then Scan again to continue. '
                    'Review any incomplete glyph before saving.') %
                    (result['partial'], result['expected']))
            _nt_ui(self.glyph_apply_button, 'setToolTip', _nt_tr('Scan again to refresh the remaining targets.'))

        def copy_glyphtext(self):
            chosen=read_qt_value(self.glyph_table,'selectedItems',[]) or []
            if not chosen:
                _nt_ui(self.glyph_notice, 'setText', _nt_tr('Select glyph rows, then Copy Glyphtext.'))
                return
            expression=''.join('/'+str(item.text(1)) for item in chosen)
            clipboard=read_qt_value(QtGui.QApplication,'clipboard')
            if clipboard is None:
                raise RuntimeError('Qt clipboard unavailable')
            _nt_ui(clipboard, 'setText', expression)
            _nt_ui(self.glyph_notice, 'setText', 'Copied Glyphtext: '+expression+' \u00b7 Paste in FontLab Text/Preview.')

        def repertoire_context(self):
            return current_font_context(fontlab)

        def repertoire_page(self):
            try:
                module = load_exact_readonly_module(companion_script_hint("RepertoireUI.py"), "RepertoireUI.py", "_nghiatype_repertoire_ui", ("create_tab",))
                return module.create_tab(self, fontlab, QtCore, QtGui)
            except Exception as exc:
                print(traceback.format_exc())
                page = QtGui.QWidget()
                layout = QtGui.QVBoxLayout(page)
                layout.addWidget(self.paragraph(_nt_tr("Workspace unavailable: ") + str(exc)))
                return page

        def variable_page(self):
            module = load_exact_readonly_module(companion_script_hint("VariableUI.py"), "VariableUI.py", "_nghiatype_variable_ui", ("create_tab",))
            return module.create_tab(self, fontlab, QtCore, QtGui)

        def metrics_page(self):
            try:
                module = load_exact_readonly_module(companion_script_hint("MetricsUI.py"), "MetricsUI.py", "_nghiatype_metrics_ui", ("create_tab",))
                return module.create_tab(self, fontlab, QtCore, QtGui)
            except Exception as exc:
                print(traceback.format_exc())
                page = QtGui.QWidget()
                layout = QtGui.QVBoxLayout(page)
                layout.addWidget(self.paragraph(_nt_tr("Workspace unavailable: ") + str(exc)))
                return page

        def record_event(self, module, operation, status, summary, details=""):
            # Reporting must never change the outcome of a Scan or Apply.
            try:
                ctx = current_font_context(fontlab)
                def log_text(value):
                    expression = getattr(value, 'expression', None)
                    return str(live_language.render(expression, 'en')) if expression is not None else str(value)
                self._report_events.append(dict(
                    time=time.strftime("%Y-%m-%d %H:%M:%S"), module=log_text(module),
                    operation=log_text(operation), status=log_text(status), summary=log_text(summary),
                    details=log_text(details), font=str(ctx.get("font", "--")),
                    master=str(ctx.get("master", "--"))))
            except Exception as exc:
                print("NghiaType report unavailable:", exc)

        def font_audit_page(self):
            Q=QtGui; T=QtCore.Qt; C=self.theme_colors; comp=self.components; R=comp.read_value
            page=Q.QWidget(); outer=Q.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
            header=Q.QFrame(); header.setObjectName('nativeTopBand'); header.setFixedHeight(comp.HEADER)
            hl=Q.QVBoxLayout(header); hl.setContentsMargins(16,8,16,8)
            hl.addWidget(self.heading('Font Audit',20)); hl.addWidget(self.paragraph('Inspect vertical metrics, font naming metadata, and PostScript hinting status.')); outer.addWidget(header)
            body=Q.QWidget(); layout=Q.QVBoxLayout(body); layout.setContentsMargins(comp.PAGE,comp.PAGE,comp.PAGE,comp.PAGE); layout.setSpacing(comp.WORKSPACE_GAP); outer.addWidget(body,1)
            toolbar=Q.QHBoxLayout(); toolbar.setSpacing(comp.WORKSPACE_GAP); layout.addLayout(toolbar); seg=Q.QFrame(); seg.setObjectName('fontAuditSegment'); sl=Q.QHBoxLayout(seg); toolbar.addWidget(seg)
            tabs=[]; tab_names=('Font Naming','Vertical Metrics','Hinting')
            for i,name in enumerate(tab_names):
                b=_nt_new(Q.QPushButton,_nt_tr('%02d  %s')%(i+1,_nt_tr(name))); b.setObjectName('fontAuditTab%d'%i); b.setCheckable(True); b.clicked.connect(lambda *a,k=i: select(k)); sl.addWidget(b); tabs.append(b)
            comp.segment(seg,sl,tabs,Q,self.theme,self.ui_font_family)
            _nt_ui(tabs[0],'setToolTip',_nt_tr('Source metadata and FEA declarations only. Verify exported font tables separately. File size refers to the saved file.'))
            _nt_ui(tabs[2],'setToolTip',_nt_tr('PostScript hint presence only; composite inheritance, TrueType instructions and hint quality are not verified. AutoHint is not executed by this audit.'))
            toolbar.addStretch(1)
            refresh=_nt_new(Q.QPushButton,_nt_tr('Refresh Audit')); comp.button_style(refresh,C,True); refresh.setFixedHeight(comp.ACTION); refresh.setMinimumWidth(140)
            comp.button_icon(refresh,QtCore,Q,self.system_icon_font_family,'\uE895',C['onPrimary']); toolbar.addWidget(refresh); self._audit_scan_button=refresh
            audit_counts=[]
            for i,name in enumerate(('Glyphs','Master')):
                metric=Q.QFrame(); metric.setObjectName('fontAuditMetric%d'%i); ml=Q.QHBoxLayout(metric)
                cap=self.paragraph(name); val=self.paragraph('--'); cap.setWordWrap(False); val.setWordWrap(False)
                ml.addWidget(cap); ml.addWidget(val); comp.metric(metric,ml,cap,val,self.theme,Q,self.ui_font_family)
                toolbar.insertWidget(toolbar.count()-1,metric); audit_counts.append(val)
            notice=Q.QFrame(); notice.setObjectName('fontAuditNotice'); nr=Q.QHBoxLayout(notice)
            ni=self.paragraph(''); ni.setAlignment(T.AlignCenter); nr.addWidget(ni,0,T.AlignVCenter)
            nt=Q.QVBoxLayout(); nr.addLayout(nt,1); notice_title=self.heading('Knowledge',14); note=self.paragraph('WinAscent = max(0, ceil(yMax)); WinDescent = max(0, ceil(-yMin)). Add your own margin if needed. Master bounds only; not a guarantee for instances or mark positioning.')
            nt.addWidget(notice_title); nt.addWidget(note); comp.banner(notice,nr,nt,ni,notice_title,note,self.theme,Q,self.ui_font_family)
            comp.label_icon(ni,QtCore,Q,self.system_icon_font_family,'\uE82F',C['primary'],19,'i'); layout.addWidget(notice); notice.hide()
            def panel(name):
                f=Q.QFrame(); f.setObjectName(name); f.setStyleSheet('QFrame#%s{background:%s;border:1px solid %s;border-radius:14px;}'%(name,C['surfaceContainerLowest'],C['outlineVariant'])); l=Q.QVBoxLayout(f); l.setContentsMargins(comp.PAGE,10,comp.PAGE,10); l.setSpacing(4); return f,l
            card_row=Q.QWidget(); cards=Q.QHBoxLayout(card_row); cards.setContentsMargins(0,0,0,0); cards.setSpacing(comp.WORKSPACE_GAP); layout.addWidget(card_row); summaries=[]; summary_cards=[]
            for i in range(3):
                f,l=panel('fontAuditCard%d'%i); f.setFixedHeight(92); f.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Fixed); cards.addWidget(f,1); summary_cards.append(f)
                cap=self.paragraph(''); val=self.heading('--',18); sub=self.paragraph(''); cap.setWordWrap(False); val.setWordWrap(False); sub.setWordWrap(True)
                for label in (cap,val,sub): label.setSizePolicy(Q.QSizePolicy.Ignored,Q.QSizePolicy.Preferred)
                l.addWidget(cap); l.addWidget(val); l.addWidget(sub); summaries.append((cap,val,sub))
            audit_scroll=Q.QScrollArea(); audit_scroll.setWidgetResizable(True); audit_scroll.setFrameShape(Q.QFrame.NoFrame); audit_scroll.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff)
            audit_scroll.setStyleSheet('QScrollArea{border:0;background:transparent;} QScrollArea > QWidget > QWidget{background:transparent;}')
            audit_body=Q.QWidget(); audit_body.setObjectName('fontAuditTableBody'); audit_body.setStyleSheet('QWidget#fontAuditTableBody{background:transparent;border:0;}'); audit_scroll.setWidget(audit_body)
            audit_layout=Q.QVBoxLayout(audit_body); audit_layout.setContentsMargins(0,0,0,2); audit_layout.setSpacing(comp.WORKSPACE_GAP); layout.addWidget(audit_scroll,1)
            frame,fl=panel('fontAuditTablePanel'); fl.setContentsMargins(1,1,1,8); fl.setSpacing(0); frame.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed); audit_layout.addWidget(frame)
            def section_band(parent,name,title):
                band=Q.QFrame(); band.setObjectName(name)
                band.setStyleSheet('QFrame#%s{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(name,C['surfaceContainerLow'],C['outlineVariant']))
                row=Q.QHBoxLayout(band); row.setContentsMargins(comp.PAGE,10,comp.PAGE,10); row.addWidget(title); row.addStretch(1); parent.addWidget(band)
                return band
            def audit_table():
                w=Q.QTreeWidget(); w.setRootIsDecorated(False); w.setAlternatingRowColors(False); w.setUniformRowHeights(True)
                w.setFrameShape(Q.QFrame.NoFrame); w.setIndentation(0); w.setHorizontalScrollBarPolicy(T.ScrollBarAsNeeded); w.setVerticalScrollBarPolicy(T.ScrollBarAlwaysOff)
                w.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed)
                w.setFont(self.theme.native_font(Q,self.ui_font_family,comp.ROW_TEXT,False))
                R(w,'header').setFixedHeight(comp.ROW)
                w.setStyleSheet('QTreeWidget{border:0;border-radius:0;background:%s;color:%s;outline:none;}'
                    'QHeaderView{border:0;border-radius:0;}'
                    'QHeaderView::section,QHeaderView::section:first,QHeaderView::section:last,QHeaderView::section:only-one{background:%s;color:%s;border:0;border-radius:0px;border-top-left-radius:0px;border-top-right-radius:0px;border-bottom:1px solid %s;padding:8px 10px;font-weight:bold;}'
                    'QTreeWidget::item{padding:0px 10px;height:%dpx;border-bottom:1px solid %s;}'
                    'QTreeWidget::item:selected{background:%s;color:%s;}' % (C['surfaceContainerLowest'],C['onSurface'],C['surfaceContainerLow'],C['onSurfaceVariant'],C['outlineVariant'],comp.ROW,C['outlineVariant'],C['primaryContainer'],C['onPrimaryContainer']))
                return w
            def audit_columns(w, widths, flexible, weights=None):
                # Reset the previous tab's stretch modes BEFORE assigning widths.
                # In PythonQt a section previously set to Stretch ignores resizeSection.
                h=R(w,'header'); count=len(widths)
                resize=getattr(h,'setSectionResizeMode',None) or getattr(h,'setResizeMode',None)
                try:
                    h.setStretchLastSection(False)
                    if callable(resize):
                        for i in range(count): resize(i,Q.QHeaderView.Fixed)
                except Exception: pass
                for i,width in enumerate(widths): w.setColumnWidth(i,width)
                try:
                    if callable(resize) and weights is None: resize(flexible,Q.QHeaderView.Stretch)
                except Exception: pass
                # Explicitly allocate spare width as a fallback for PythonQt header bindings.
                def settle():
                    try:
                        if not R(w,'isVisible',False) or R(w,'columnCount',0)!=count: return
                        viewport=R(w,'viewport'); available=int(R(viewport,'width',0))
                        if available<=0: return
                        if weights is not None:
                            for i,width in enumerate(comp.balanced_columns(widths,available,weights)): w.setColumnWidth(i,width)
                        else:
                            for i,width in enumerate(widths):
                                if i!=flexible: w.setColumnWidth(i,width)
                            w.setColumnWidth(flexible,max(widths[flexible],available-sum(v for i,v in enumerate(widths) if i!=flexible)))
                    except Exception: pass
                QtCore.QTimer.singleShot(0,settle)
            hint_title=self.heading('Hint Status',15); section_band(fl,'fontAuditResultHead',hint_title)
            table=audit_table(); fl.addWidget(table)
            naming_hero,nh=panel('fontAuditNamingHero'); nh.setContentsMargins(12,8,12,8); nh.setSpacing(4); layout.addWidget(naming_hero)
            naming_scroll=Q.QScrollArea(); naming_scroll.setWidgetResizable(True); naming_scroll.setFrameShape(Q.QFrame.NoFrame); naming_scroll.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); naming_scroll.setStyleSheet('QScrollArea{border:0;background:transparent;} QScrollArea > QWidget > QWidget{background:transparent;}')
            naming_body=Q.QWidget(); naming_body.setObjectName('auditNamingBody'); naming_body.setStyleSheet('QWidget#auditNamingBody{background:transparent;border:0;}'); naming_scroll.setWidget(naming_body)
            nl=Q.QVBoxLayout(naming_body); nl.setContentsMargins(0,0,0,0); nl.setSpacing(0)
            def plain_label(text, size=13, strong=False):
                w=Q.QLabel(); w.setTextFormat(T.PlainText); w.setWordWrap(True); w.setFont(self.theme.native_font(Q,self.ui_font_family,size,strong)); w.setStyleSheet('background:transparent;border:0;color:%s;'%C['onSurface']); w.setTextInteractionFlags(T.TextSelectableByMouse); _nt_ui(w,'setText',text); return w
            hero=plain_label('',21,True); hero.setAlignment(T.AlignCenter); nh.addWidget(hero)
            specimen=Q.QGraphicsView(); specimen.setScene(Q.QGraphicsScene(specimen)); specimen.setFrameShape(Q.QFrame.NoFrame); specimen.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); specimen.setVerticalScrollBarPolicy(T.ScrollBarAlwaysOff); specimen.setRenderHint(Q.QPainter.Antialiasing,True); specimen.setFixedHeight(64); specimen.setStyleSheet('QGraphicsView{background:%s;border:0;}'%C['surfaceContainerLowest']); nh.addWidget(specimen)
            naming_workspace=Q.QWidget(); naming_workspace_layout=Q.QVBoxLayout(naming_workspace); naming_workspace_layout.setContentsMargins(0,0,0,0); naming_workspace_layout.setSpacing(0); layout.addWidget(naming_workspace,1)
            metadata_frame,metadata_layout=panel('fontAuditMetadata'); metadata_layout.setContentsMargins(1,1,1,1); metadata_layout.setSpacing(0); naming_workspace_layout.addWidget(metadata_frame,1)
            metadata_header=Q.QWidget(); metadata_header.setFixedHeight(comp.ROW); metadata_header_grid=Q.QGridLayout(metadata_header); metadata_header_grid.setContentsMargins(0,0,0,0); metadata_header_grid.setSpacing(0); metadata_header_grid.setColumnMinimumWidth(0,190); metadata_header_grid.setColumnStretch(1,1); metadata_layout.addWidget(metadata_header,0)
            metadata_layout.addWidget(naming_scroll,1)
            metadata=Q.QGridLayout(); metadata.setContentsMargins(0,0,0,0); metadata.setSpacing(0); metadata.setColumnMinimumWidth(0,190); metadata.setColumnStretch(1,1); nl.addLayout(metadata)
            nl.addStretch(1)
            def clear_grid(grid):
                while R(grid,'count',0):
                    item=grid.takeAt(0); w=R(item,'widget')
                    if w is not None: w.hide(); w.deleteLater()
            def draw_naming_specimen(r):
                scene=R(specimen,'scene'); scene.clear(); specimen.hide(); hero.show(); _nt_ui(hero,'setToolTip',_nt_tr('Font name shown in interface font; outline preview unavailable.'))
                # Keep the naming table unchanged; use actual source artwork for the hero.
                audit=state['audit_engine']; titles=audit.specimen_titles(r); _nt_ui(hero,'setText',titles[-1])
                try:
                    preview=load_exact_readonly_module(os.path.join(PROJECT_ROOT,'modules','variable','GlyphPreview.py'),'GlyphPreview.py','_nt_audit_preview',('geometry','advance'))
                    font=fontlab.CurrentFont(); pkg=fontlab.flPackage(font); master=state['context']['master']
                    path,title,used=audit.naming_specimen(pkg,r,master,Q,QtCore,preview)
                    tr=Q.QTransform(); tr.scale(1,-1); path=tr.map(path); b=R(path,'boundingRect'); scene.setSceneRect(b); pen=Q.QPen(); pen.setStyle(T.NoPen); scene.addPath(path,pen,Q.QBrush(Q.QColor(C['onSurface']))); specimen.show(); hero.hide()
                    tip=_nt_tr('Active-master outlines (no shaping or kerning).') if used==master else _nt_tr('Default-master outlines (active master unavailable).')
                    _nt_ui(specimen,'setToolTip',title+' | '+used+' | '+tip); specimen.fitInView(b,T.KeepAspectRatio)
                except Exception:
                    specimen.hide(); hero.show()
            def render_naming(r):
                clear_grid(metadata); clear_grid(metadata_header_grid)
                specimen.hide(); hero.show(); _nt_ui(hero,'setToolTip',''); metadata_frame.setVisible(r is not None)
                _nt_ui(hero,'setText',_nt_tr('Scan to inspect font production data.') if r is None else '')
                if r is None: return
                src=r.get('source',{}); draw_naming_specimen(r)
                size=src.get('filesize'); fields=[('Filename',src.get('filename'),''),('Saved file size',('%.1f KB'%(size/1024.0)) if size is not None else None,''),('Source format',src.get('format'),'')]+r['naming']
                def metadata_cell(text,row,col,header=False,issue=False):
                    w=plain_label(text,comp.ROW_TEXT,header or col==0); w.setAlignment(T.AlignLeft|(T.AlignVCenter if header else T.AlignTop)); w.setWordWrap(not header)
                    w.setSizePolicy(Q.QSizePolicy.Ignored if col else Q.QSizePolicy.Preferred,Q.QSizePolicy.Preferred)
                    w.setMinimumHeight(comp.ROW)
                    if col==0: w.setFixedWidth(190)
                    _nt_ui(w,'setToolTip',text)
                    bg=C['surfaceContainerLow'] if header else C['surfaceContainerLowest']
                    edge='border-right:1px solid %s;'%C['outlineVariant'] if col==0 else ''
                    bottom='border-bottom:1px solid %s;'%C['outlineVariant'] if row<len(fields) else ''
                    corner=('border-top-left-radius:13px;' if col==0 else 'border-top-right-radius:13px;') if header else ('border-bottom-left-radius:13px;' if col==0 else 'border-bottom-right-radius:13px;') if row==len(fields) else ''
                    w.setStyleSheet('background:%s;color:%s;border:0;padding:8px 10px;%s%s%s'%(bg,C['error'] if issue else C['onSurface'],edge,bottom,corner))
                    (metadata_header_grid if header else metadata).addWidget(w,row if header else row-1,col); return w
                metadata_cell(_nt_tr('Property'),0,0,True); metadata_cell(_nt_tr('Value'),0,1,True)
                for i,(key,val,st) in enumerate(fields,1):
                    metadata_cell(_nt_tr('audit.naming.'+key),i,0)
                    issue=st in ('Missing','Invalid PostScript name','Not available')
                    val_label=metadata_cell(value(val),i,1,issue=issue)
                    if issue: _nt_ui(val_label,'setToolTip',_nt_tr(st))

            zone_frame,zl=panel('fontAuditZones'); zl.setContentsMargins(1,1,1,8); zl.setSpacing(0); zone_frame.setSizePolicy(Q.QSizePolicy.Expanding,Q.QSizePolicy.Fixed); audit_layout.addWidget(zone_frame)
            audit_layout.addStretch(1)
            zone_title=self.heading('Alignment Zones & Stems',15); section_band(zl,'fontAuditZonesHead',zone_title)
            zones=audit_table(); zones.setColumnCount(3); _nt_ui(zones,'setHeaderLabels',[_nt_tr('Parameter'),_nt_tr('Value'),_nt_tr('audit.hint.source')]); zl.addWidget(zones)
            audit_columns(zones,[140,180,145],1)
            state={'mode':0,'result':None,'context':None}
            def value(v):
                if v is None: return '--'
                if isinstance(v,(float,int)): return '%g'%v
                return str(v) or '--'
            def add(target,*cells):
                item=Q.QTreeWidgetItem()
                for i,cell in enumerate(cells):
                    _nt_ui(item,'setText',i,cell); _nt_ui(item,'setToolTip',i,cell); item.setSizeHint(i,QtCore.QSize(0,comp.ROW))
                if len(cells)==4: item.setTextAlignment(3,T.AlignCenter)
                _nt_ui(target,'addTopLevelItem',item); return item
            def fit_audit_table(w):
                # Fixed row heights are assigned by add(). Keep the table at
                # its actual content height and let the outer scroll area scroll.
                def content_height(measure=False):
                    count=int(R(w,'topLevelItemCount',0)); row=comp.ROW
                    if measure and count:
                        try:
                            rect=w.visualItemRect(w.topLevelItem(0))
                            row=max(row,int(R(rect,'height',0)))
                        except Exception: pass
                    header=max(comp.ROW,int(R(R(w,'header'),'height',0)))
                    return header+count*row+2
                def settle():
                    if not R(w,'isVisible',False): return
                    bar=R(w,'horizontalScrollBar'); extra=int(R(bar,'height',0)) if R(bar,'isVisible',False) else 0
                    w.setFixedHeight(content_height(True)+extra)
                w.setFixedHeight(content_height())
                QtCore.QTimer.singleShot(0,settle)
            def summary(i,cap,val='--',sub=''):
                for widget,text in zip(summaries[i],(_nt_tr(cap),val,sub)):
                    _nt_ui(widget,'setText',text); _nt_ui(widget,'setToolTip',text)
            def render():
                mode=state['mode']; r=state['result']
                if r is not None and state['context'] != current_font_context(fontlab):
                    state['result']=None; state['context']=None; r=None
                table.clear(); zones.clear(); zone_frame.setVisible(mode==2); frame.setVisible(mode!=0); audit_scroll.setVisible(mode!=0); card_row.setVisible(mode!=0); naming_workspace.setVisible(mode==0); metadata_frame.setVisible(mode==0 and r is not None); naming_scroll.setVisible(mode==0); naming_hero.setVisible(mode==0); _nt_ui(hint_title,'setText',_nt_tr('Hint Status' if mode==2 else 'Vertical Metrics')); notice.setVisible(mode==1)
                if mode==0: render_naming(r)
                headers=(('Property','Value','Status'),('Metric','Current','audit.metrics.details','audit.metrics.status'),('audit.hint.metric','audit.hint.count','audit.hint.details'))[mode]
                table.setColumnCount(len(headers)); _nt_ui(table,'setHeaderLabels',[_nt_tr(k) for k in headers]); widths=([180,230,120],[205,130,225,120],[205,105,240])[mode]
                if mode==1:
                    # Give Status a readable, compact width in both languages. Share extra width among the data columns.
                    fm=Q.QFontMetrics(self.theme.native_font(Q,self.ui_font_family,comp.ROW_TEXT,False))
                    advance=getattr(fm,'horizontalAdvance',None) or fm.width
                    keys=('audit.metrics.status','Valid','Potential clipping','Partial scan','Covered','Top bound','Bottom bound','Not available')
                    captions=[str(_nt_tr(k)) for k in keys]
                    live=sys.__dict__.get('_nghiatype_live_language')
                    if live is not None: captions.extend(str(live.render(['key',k],lang)) for k in keys for lang in ('en','vi'))
                    status_width=comp.text_control_width(captions,advance,chrome=28,minimum=122)
                    audit_columns(table,[220,115,255,status_width],2,weights=(4,2,4,0))
                    R(table,'headerItem').setTextAlignment(3,T.AlignCenter)
                else: audit_columns(table,widths,1 if mode==0 else 2)
                if mode==2: audit_columns(zones,[140,180,145],1)
                labels=((),('UPM','WinAscent / WinDescent'),('PS Hinted Layers','AutoHint API','PS Hinting Zones'))[mode]
                for i,card in enumerate(summary_cards):
                    card.setVisible(i<len(labels))
                    if i<len(labels): summary(i,labels[i])
                for w,n in zip(audit_counts,('--','--') if r is None else (str(r['glyph_count']),str(len(r['masters'])))): _nt_ui(w,'setText',n)
                if r is None:
                    _nt_ui(note,'setText',_nt_tr('WinAscent = max(0, ceil(yMax)); WinDescent = max(0, ceil(-yMin)). Add your own margin if needed. Master bounds only; not a guarantee for instances or mark positioning.'))
                    fit_audit_table(table); fit_audit_table(zones); return
                master_rows=list(r['masters'].values()); ink=sum(x['ink'] for x in master_rows); unknown=r['unknown']
                if mode==0: return
                elif mode==1:
                    m=r['metrics']; summary(0,labels[0],value(r['upm'])); summary(1,labels[1],value(m['WinAscent'])+' / '+value(m['WinDescent']),_nt_tr('Recommended minimum: %s')%(' / '.join(map(str,r['suggested'])) if r['suggested'] else '--'))
                    add(table,'UPM',value(r['upm']),_nt_tr('Design units'),_nt_tr('Valid' if r['upm'] is not None and r['upm']>0 else 'Not available'))
                    for i,k in enumerate(('WinAscent','WinDescent')):
                        current=m[k]; target=r['suggested'][i] if r['suggested'] else None
                        status='Not available' if current is None or target is None else 'Potential clipping' if current<target else 'Partial scan' if unknown else 'Covered'
                        detail=_nt_tr('Recommended minimum: %s')%value(target) if target is not None else '--'
                        if current is not None and target is not None: detail=detail+' / '+_nt_tr('Margin: %s')%value(current-target)
                        item=add(table,k,value(current),detail,_nt_tr(status))
                        if status=='Potential clipping': item.setForeground(3,Q.QBrush(Q.QColor(C['error'])))
                        elif status=='Covered': item.setForeground(3,Q.QBrush(Q.QColor(C['success'])))
                    for prefix,a,b,g in (('Typo','TypoAscender','TypoDescender','TypoLineGap'),('hhea','hhea Ascender','hhea Descender','hhea LineGap')):
                        add(table,prefix+' Ascender / Descender',value(m[a])+' / '+value(m[b]),'LineGap: '+value(m[g]),'')
                    for master,row in r['masters'].items():
                        for k,label in (('high','Highest glyph'),('low','Lowest glyph')):
                            pair=row[k]; add(table,_nt_tr(label)+' / '+master,value(pair[0]) if pair else '--',pair[1] if pair else '--',_nt_tr('Top bound' if k=='high' else 'Bottom bound') if pair else _nt_tr('Not available'))
                    msg=_nt_tr('WinAscent = max(0, ceil(yMax)); WinDescent = max(0, ceil(-yMin)). Add your own margin if needed. Master bounds only; not a guarantee for instances or mark positioning.')
                    if unknown: msg=_nt_tr('Partial scan: bounds unavailable for %d layers. Suggestions are provisional.')%unknown+'\n'+msg
                    _nt_ui(note,'setText',msg)
                else:
                    hinted=sum(x['hinted'] for x in master_rows); unhinted=sum(x['unhinted'] for x in master_rows); api=sum(x['auto_api'] for x in master_rows); unavailable=sum(x['hint_unknown']+x['unknown'] for x in master_rows)
                    summary(0,labels[0],'%d / %d'%(hinted,ink),_nt_tr('%d PS hinted / %d unhinted')%(hinted,unhinted)); summary(1,labels[1],str(api),_nt_tr('%d hint checks unavailable')%unavailable); summary(2,labels[2],'%d / %d'%(sum(v is not None and v!=[] and v!='' for k,v in r['zones']),len(r['zones'])),_nt_tr('audit.hint.metadata'))
                    for master,row in r['masters'].items():
                        for k,count in (('PS hinted',row['hinted']),('PS unhinted',row['unhinted']),('Not available',row['hint_unknown']+row['unknown']),('AutoHint API',row['auto_api'])):
                            detail=master
                            if k in ('PS hinted','PS unhinted') and row['ink']:
                                detail=master+' / '+('%.1f%%'%(100.0*count/row['ink']))
                            item=add(table,_nt_tr('audit.hint.unavailable' if k=='Not available' else k),str(count),detail)
                    for k,v in r['zones']: add(zones,k,value(v),_nt_tr('audit.hint.metadata'))
                fit_audit_table(table); fit_audit_table(zones)
            def select(i):
                state['mode']=i
                for j,b in enumerate(tabs): b.setChecked(i==j)
                render()
            def invalidate():
                state['result']=None; state['context']=None; render()
            def scan(*a):
                invalidate()
                try:
                    engine=load_exact_readonly_module(companion_script_hint('FontAudit.py'),'FontAudit.py','_nt_font_audit',('scan','context'))
                    state['audit_engine']=engine; state['result']=engine.scan(fontlab); state['context']=current_font_context(fontlab); render(); self.record_event('Font Audit','Scan','Completed','Read-only font production audit')
                except Exception as exc:
                    state['result']=None; render(); print(traceback.format_exc()); Q.QMessageBox.warning(page,_nt_tr('Report unavailable'),str(exc))
            refresh.clicked.connect(scan); self._invalidate_font_audit=invalidate; select(0)
            return page

        def reports_page(self):
            Q=QtGui; T=QtCore.Qt; C=self.theme_colors; comp=self.components; R=comp.read_value
            page=Q.QWidget(); outer=Q.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
            header=Q.QFrame(); header.setObjectName("nativeTopBand"); header.setFixedHeight(comp.HEADER)
            h=Q.QVBoxLayout(header); h.setContentsMargins(16,8,16,8); h.addWidget(self.heading(_nt_tr("Reports & Logs"),20)); h.addWidget(self.paragraph(_nt_tr("Export language support specs and review backup copies."))); outer.addWidget(header)
            body=Q.QWidget(); layout=Q.QVBoxLayout(body); layout.setContentsMargins(12,12,12,12); layout.setSpacing(comp.WORKSPACE_GAP); outer.addWidget(body,1)
            def button(text, fn, primary=False, icon=None):
                b=_nt_new(Q.QPushButton, text); comp.button_style(b,C,primary); b.setMinimumHeight(comp.ACTION); b.setFont(self.theme.native_font(Q,self.ui_font_family,13,False)); 
                if icon: comp.button_icon(b,QtCore,Q,self.system_icon_font_family,icon,C['onPrimary'] if primary else C['primary'])
                comp.fit_button(b,Q,self.theme,self.ui_font_family,padding=40 if icon else 28); b.clicked.connect(fn); return b
            toolbar=Q.QHBoxLayout(); layout.addLayout(toolbar); seg=Q.QFrame(); seg.setObjectName("reportSegment"); sl=Q.QHBoxLayout(seg); toolbar.addWidget(seg)
            tabs=[]
            for i,name in enumerate(("Language Report","Backup && Log")):
                b=_nt_new(Q.QPushButton, _nt_tr("%02d  %s")%(i+1,_nt_tr(name))); b.setObjectName("reportSegment%d"%i); b.setCheckable(True); b.clicked.connect(lambda *a,idx=i: select_tab(idx)); sl.addWidget(b); tabs.append(b)
            comp.segment(seg,sl,tabs,Q,self.theme,self.ui_font_family)
            toolbar.setSpacing(comp.WORKSPACE_GAP); toolbar.addStretch(1)
            metrics=[]; metric_frames=[]
            for name in ("Glyphs","OT Features","Backups"):
                f=Q.QFrame(); f.setObjectName("reportMetric%d"%len(metrics)); ml=Q.QHBoxLayout(f); cap=self.paragraph(name); val=self.paragraph("--"); cap.setWordWrap(False); val.setWordWrap(False); ml.addWidget(cap); ml.addWidget(val); comp.metric(f,ml,cap,val,self.theme,Q,self.ui_font_family); toolbar.addWidget(f); metrics.append(val); metric_frames.append(f)
            refresh_btn=button(_nt_tr("Refresh Report"),lambda *a: scan_report(),True,"\uE895"); toolbar.addWidget(refresh_btn)
            stack=Q.QStackedWidget(); layout.addWidget(stack,1)
            report=Q.QWidget(); rv=Q.QVBoxLayout(report); rv.setContentsMargins(0,0,0,0); rv.setSpacing(comp.WORKSPACE_GAP); stack.addWidget(report)
            def panel(name):
                f=Q.QFrame(); f.setObjectName(name); f.setStyleSheet("QFrame#%s{background:%s;border:1px solid %s;border-radius:14px;}"%(name,C['surfaceContainerLowest'],C['outlineVariant'])); l=Q.QVBoxLayout(f); l.setContentsMargins(12,10,12,10); l.setSpacing(8); return f,l
            hero,hl=panel("reportHero"); rv.addWidget(hero); hr=Q.QHBoxLayout(); hr.setSpacing(8); hl.addLayout(hr); hs=Q.QVBoxLayout(); hs.setSpacing(4); hr.addLayout(hs,1)
            counts=Q.QHBoxLayout(); counts.setSpacing(8); hs.addLayout(counts)
            title=self.heading(_nt_tr("Scan to view language support"),18); title.setWordWrap(False); counts.addWidget(title)
            audit=self.paragraph(""); audit.setWordWrap(False); counts.addWidget(audit)
            percent=_nt_new(Q.QLabel, ""); percent.setAlignment(T.AlignCenter); percent.setMinimumWidth(40); percent.setFixedHeight(24)
            percent.setFont(self.theme.native_font(Q,self.ui_font_family,12,False)); percent.setStyleSheet('QLabel{background:%s;color:%s;border:0;border-radius:12px;padding:0 8px;font-size:12px;font-weight:normal;}'%(C['primaryContainer'],C['onPrimaryContainer']))
            counts.addWidget(percent); counts.addStretch(1); audit.hide(); percent.hide()
            meta=self.paragraph("Master: --"); hs.addWidget(meta)
            copy=button(_nt_tr("Copy List"),lambda *a: copy_list(),True,"\uE8C8"); spec_btn=button(_nt_tr("View Spec Sheet"),lambda *a: view_spec(),False,"\uE8A5"); hr.addWidget(spec_btn); hr.addWidget(copy)
            cards=Q.QHBoxLayout(); cards.setSpacing(comp.WORKSPACE_GAP); rv.addLayout(cards); card_buttons={}; card_values={}; card_notes={}
            for sc in ('Latin','Cyrillic','Greek'):
                card=_nt_new(Q.QPushButton); card.setObjectName('reportScriptCard'); card.setMinimumHeight(76); card.setAutoDefault(False); card.clicked.connect(lambda *a,key=sc:change_script(key)); cv=Q.QVBoxLayout(card); cv.setContentsMargins(12,10,12,10)
                top=Q.QHBoxLayout(); cv.addLayout(top); name=self.heading(sc,15); count=self.paragraph('-- / --'); top.addWidget(name); top.addStretch(1); top.addWidget(count)
                bottom=Q.QHBoxLayout(); cv.addLayout(bottom); complete_label=self.paragraph(_nt_tr('-- complete')); partial_label=self.paragraph(_nt_tr('-- almost ready')); bottom.addWidget(complete_label); bottom.addStretch(1); bottom.addWidget(partial_label)
                for label in (name,count,complete_label,partial_label): label.setAttribute(T.WA_TransparentForMouseEvents,True)
                cards.addWidget(card,1); card_buttons[sc]=card; card_values[sc]=count; card_notes[sc]=(complete_label,partial_label)
            directory,dl=panel('reportDirectory'); dl.setContentsMargins(1,1,1,8); dl.setSpacing(0); rv.addWidget(directory,1)
            drframe=Q.QFrame(); drframe.setObjectName('reportFilterBand'); drframe.setStyleSheet('QFrame#reportFilterBand{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(C['surfaceContainerLow'],C['outlineVariant'])); dr=Q.QHBoxLayout(drframe); dr.setContentsMargins(12,10,12,10); dl.addWidget(drframe)
            search=Q.QLineEdit(); _nt_ui(search, 'setPlaceholderText', _nt_tr('Filter languages...')); search.setMaximumWidth(250); dr.addWidget(search,1); dr.addStretch(1)
            state={'rows':[],'row_codes':[],'ctx':None,'tags':[],'id':None,'script':'All Scripts','status':'Supported (100%)'}; backups=[]; filters={}
            for label in ('All','Supported (100%)','Almost Ready'):
                btn=_nt_new(Q.QPushButton, _nt_tr(label)); btn.setAutoDefault(False); btn.setFixedHeight(28); btn.clicked.connect(lambda *a,k=label:set_status(k)); dr.addWidget(btn); filters[label]=btn
            listing=Q.QListWidget(); listing.setViewMode(Q.QListView.ListMode); listing.setFlow(Q.QListView.LeftToRight); listing.setWrapping(True); listing.setResizeMode(Q.QListView.Adjust); listing.setMovement(Q.QListView.Static); listing.setSelectionMode(Q.QAbstractItemView.NoSelection); listing.setHorizontalScrollBarPolicy(T.ScrollBarAlwaysOff); listing.setSpacing(4); listing.setIconSize(QtCore.QSize(14,14)); listing.setStyleSheet(comp.chip_list_style(C)); dl.addWidget(listing,1)
            logpage=Q.QWidget(); lv=Q.QHBoxLayout(logpage); lv.setContentsMargins(0,0,0,0); lv.setSpacing(comp.WORKSPACE_GAP); stack.addWidget(logpage)
            def report_panel_header(parent, key):
                parent.setContentsMargins(0,0,0,0); parent.setSpacing(0)
                band=Q.QFrame(); band.setObjectName(key); band.setStyleSheet('QFrame#%s{background:%s;border:0;border-bottom:1px solid %s;border-top-left-radius:13px;border-top-right-radius:13px;border-bottom-left-radius:0;border-bottom-right-radius:0;}'%(key,C['surfaceContainerLow'],C['outlineVariant']))
                row=Q.QHBoxLayout(band); row.setContentsMargins(14,12,14,12); parent.addWidget(band); return row
            bk,bl=panel('reportBackups'); lv.addWidget(bk,7); br=report_panel_header(bl,'reportBackupHead'); bs=Q.QVBoxLayout(); bs.setSpacing(2); br.addLayout(bs,1); bs.addWidget(self.heading(_nt_tr('Backup Snapshots'),16)); bk_note=self.paragraph(_nt_tr('Copies the last saved font only.')); bk_note.setWordWrap(True); bs.addWidget(bk_note); br.addWidget(button(_nt_tr('Copy saved font'),lambda *a:backup_saved(),True)); bk_list=Q.QListWidget(); bl.addWidget(bk_list,1)
            activity,al=panel('reportActivity'); lv.addWidget(activity,5); ar=report_panel_header(al,'reportActivityHead'); ac=Q.QVBoxLayout(); ac.setSpacing(2); ar.addLayout(ac,1); ac.addWidget(self.heading(_nt_tr('Session Activity'),16)); ac.addWidget(self.paragraph(_nt_tr('Recent actions across NghiaType modules.'))); activity_list=Q.QListWidget(); al.addWidget(activity_list,1)
            export_row=Q.QHBoxLayout(); export_row.setContentsMargins(12,8,12,8); al.addLayout(export_row); export_row.addStretch(1); export_row.addWidget(button(_nt_tr('Export JSON'),lambda *a:export_activity()))
            for w in (bk_list,activity_list):
                w.setWordWrap(True); w.setStyleSheet('QListWidget{border:0;background:%s;color:%s;} QListWidget::item{padding:6px;border-bottom:1px solid %s;color:%s;} QListWidget::item:selected{background:%s;color:%s;}'%(C['surfaceContainerLowest'],C['onSurface'],C['outlineVariant'],C['onSurface'],C['primaryContainer'],C['onPrimaryContainer']))
            events=[]
            def refresh_activity(*a):
                activity_list.clear(); events[:]=list(reversed(self._report_events))
                for ev in events:
                    item=_nt_new(Q.QListWidgetItem, '%s   %s\n%s | %s'%(ev['module'].upper(),ev['time'][-8:],ev['status'],ev['summary'])); item.setSizeHint(QtCore.QSize(0,68)); _nt_ui(item, 'setToolTip', '%s | %s | %s'%(ev['operation'],ev['status'],ev['details'])); _nt_ui(activity_list, 'addItem', item)
                _nt_ui(metrics[2], 'setText', str(len(backups)))
            self._refresh_session_logs=refresh_activity
            def show_event(item):
                try: ev=events[activity_list.row(item)]
                except Exception: return
                dlg=Q.QDialog(page); comp.prepare_dialog(dlg,QtCore); _nt_ui(dlg, 'setWindowTitle', _nt_tr('Session Activity')); dlg.resize(480,330); lay=Q.QVBoxLayout(dlg); text=Q.QPlainTextEdit(); text.setReadOnly(True); text.setPlainText(json.dumps(ev,ensure_ascii=False,indent=2)); lay.addWidget(text,1)
                tools=Q.QHBoxLayout(); lay.addLayout(tools); tools.addStretch(1); tools.addWidget(button(_nt_tr('Copy details'),lambda *a:_nt_ui(R(Q.QApplication,'clipboard'), 'setText', str(R(text,'toPlainText',''))))); tools.addWidget(button(_nt_tr('Export JSON'),lambda *a:export_activity())); tools.addWidget(button(_nt_tr('Close'),lambda *a:dlg.accept(),True)); (getattr(dlg,'exec_',None) or getattr(dlg,'exec'))()
            def export_activity():
                path=Q.QFileDialog.getSaveFileName(page,_nt_tr('Export session logs'),'NghiaTypeReports.json','JSON (*.json)')
                if isinstance(path,(tuple,list)): path=path[0]
                if not path: return
                try:
                    path=str(path); path=path if path.lower().endswith('.json') else path+'.json'
                    with open(path,'w',encoding='utf-8') as stream: json.dump(self._report_events,stream,ensure_ascii=False,indent=2)
                except Exception as exc: print('Report export:',exc)
            activity_list.itemDoubleClicked.connect(show_event)
            def copy_backup_path(item):
                if item is not None: _nt_ui(R(Q.QApplication,'clipboard'), 'setText', str(R(item,'toolTip','')))
            bk_list.itemDoubleClicked.connect(copy_backup_path)
            backup_footer=Q.QHBoxLayout(); backup_footer.setContentsMargins(12,8,12,8); bl.addLayout(backup_footer); backup_footer.addStretch(1)
            def open_backup_folder(*a):
                item=R(bk_list,'currentItem')
                if item is None: return
                path=str(R(item,'toolTip',''))
                if os.path.isfile(path): Q.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(os.path.dirname(path)))
            open_backup=button(_nt_tr('Open folder'),open_backup_folder); open_backup.setEnabled(False); backup_footer.addWidget(open_backup)
            bk_list.currentItemChanged.connect(lambda *a:open_backup.setEnabled(R(bk_list,'currentItem') is not None))
            def almost(g,n): return n>0 and 0.9<=float(g)/n<1.0
            def backup_saved():
                import shutil
                try:
                    font=fontlab.CurrentFont(); src=str(R(font,"path","") or "")
                    if not src or not os.path.isfile(src): raise ValueError("Save your font manually first.")
                    folder=Q.QFileDialog.getExistingDirectory(page,_nt_tr("Choose backup folder"))
                    if not folder: return
                    stem,ext=os.path.splitext(os.path.basename(src)); dest=os.path.join(str(folder),stem+"_"+time.strftime("%Y%m%d_%H%M%S")+ext)
                    i=1
                    while os.path.exists(dest):
                        dest=os.path.join(str(folder),stem+"_"+time.strftime("%Y%m%d_%H%M%S")+"_%d"%i+ext); i+=1
                    # Exclusive creation: never overwrite any existing backup.
                    with open(src,"rb") as inp:
                        with open(dest,"xb") as out:
                            try: shutil.copyfileobj(inp,out)
                            except Exception:
                                out.close(); os.remove(dest); raise
                    backups.append(dest); it=_nt_new(Q.QListWidgetItem, os.path.basename(dest)+"\nSaved font copy \u00b7 "+time.strftime("%H:%M")); _nt_ui(it, 'setToolTip', dest); it.setSizeHint(QtCore.QSize(0,62)); _nt_ui(bk_list, 'addItem', it); _nt_ui(bk_note, 'setText', _nt_tr("Double-click a copy to copy its path.")); self.record_event("Reports & Logs","Backup","Completed",dest); self._refresh_session_logs()
                except Exception as exc: _nt_ui(bk_note, 'setText', "Backup unavailable: "+str(exc))
            def select_tab(i):
                stack.setCurrentIndex(i)
                for j,b in enumerate(tabs): b.setChecked(j==i)
                if i==1: self._refresh_session_logs()
            def change_script(sc):
                state['script']='All Scripts' if state['script']==sc else sc; filter_rows()
            def set_status(st):
                state['status']=st; filter_rows()
            def filter_rows(*a):
                listing.clear(); q=str(R(search,'text','')).strip().lower(); sc=state['script']; st=state['status']
                fm=Q.QFontMetrics(self.theme.native_font(Q,self.ui_font_family,13))
                for language_code,(name,script,good,total) in zip(state['row_codes'],state['rows']):
                    if (sc!='All Scripts' and sc!=script) or q not in (name+' '+script).lower(): continue
                    if st=='Supported (100%)' and good!=total or st=='Almost Ready' and not almost(good,total): continue
                    text=name if good==total else '%s  -%d'%(name,total-good); item=_nt_new(Q.QListWidgetItem, text); item.setData(T.UserRole,language_code); _nt_ui(item, 'setToolTip', _nt_tr('%s | %d/%d \u2014 Open in Language Coverage')%(script,good,total)); icon,_,_=comp.preview_status_icon(QtCore,Q,self.system_icon_font_family,'success' if good==total else 'confirmed missing',C,16); item.setIcon(icon)
                    try: width=fm.horizontalAdvance(text)
                    except Exception: width=fm.width(text)
                    item.setSizeHint(QtCore.QSize(int(width)+44,32)); _nt_ui(listing, 'addItem', item)
                for key,b in filters.items():
                    active=key==st; b.setStyleSheet('QPushButton{background:%s;color:%s;border:0;border-radius:14px;padding:4px 10px;font-weight:normal;}'%(C['primary'] if active else C['surfaceContainer'],C['onPrimary'] if active else C['onSurfaceVariant']))
                for key,b in card_buttons.items():
                    active=key==sc; b.setStyleSheet('QPushButton#reportScriptCard{background:%s;border:1px solid %s;border-radius:9px;} QPushButton#reportScriptCard:hover{border-color:%s;}'%(C['primaryContainer'] if active else C['surfaceContainerLowest'],C['primary'] if active else C['outlineVariant'],C['primary']))
            def open_language(item):
                if item is None: return
                code=str(item.data(T.UserRole) or '')
                if not code: return
                self.navigate_to(3)
                navigate=getattr(self,'_open_coverage_language',None)
                if callable(navigate): navigate(code)
                else: Q.QMessageBox.warning(page,_nt_tr('Language Coverage'),_nt_tr('Language workspace unavailable.'))
            listing.itemClicked.connect(open_language)
            listing.setCursor(T.PointingHandCursor)
            def scan_report():
                state.update(rows=[],row_codes=[],ctx=None,tags=[],id=None); audit.hide(); percent.hide(); copy.setEnabled(False); spec_btn.setEnabled(False); filter_rows()
                try:
                    ctx=self.repertoire_context(); data=load_exact_readonly_module(companion_script_hint("Repertoire.py"),"Repertoire.py","_nt_report_data",("scan","stats")); inv=data.scan(ctx['master']); _,font,pkg=data.glyph_engine._font_context(); ident=data.document_id(font,pkg)
                    records=sorted(((name,script,data.stats(pts,inv)[0],len(pts)),code) for code,(name,script,pts) in data.LANGUAGES.items()); rows=[row for row,code in records]; features=R(font,"features"); tags=sorted(str(k) for k in (R(features,"keys",[]) or []) if len(str(k))==4); state.update(rows=rows,row_codes=[code for row,code in records],ctx=ctx,tags=tags,id=ident)
                    complete=sum(g==n for _,_,g,n in rows); _nt_ui(title, 'setText', _nt_tr("%d Languages Supported")%complete); _nt_ui(audit, 'setText', _nt_tr("out of %d audited")%len(rows)); audit.show(); _nt_ui(percent, 'setText', "%d%%"%round(100*complete/max(1,len(rows)))); percent.show(); _nt_ui(meta, 'setText', "Master: %s"%ctx['master']); _nt_ui(metrics[0], 'setText', str(ctx['glyphs'])); _nt_ui(metrics[1], 'setText', str(len(tags)) if features is not None else "--"); _nt_ui(copy, 'setText', _nt_tr("Copy List (%d)")%complete); comp.fit_button(copy,Q,self.theme,self.ui_font_family,padding=40); copy.setEnabled(True); spec_btn.setEnabled(True)
                    for sc,b in card_buttons.items():
                        subset=[r for r in rows if r[1]==sc]; good=sum(g==n for _,_,g,n in subset); partial=sum(almost(g,n) for _,_,g,n in subset); _nt_ui(card_values[sc], 'setText', "%d/%d"%(good,len(subset))); _nt_ui(card_notes[sc][0], 'setText', _nt_tr("%d complete")%good); _nt_ui(card_notes[sc][1], 'setText', _nt_tr("%d almost ready")%partial)
                    filter_rows(); self.record_event("Reports & Logs","Language report","Completed","%d/%d complete"%(complete,len(rows)))
                except Exception as exc:
                    _nt_ui(title, 'setText', _nt_tr("Report unavailable")); audit.hide(); percent.hide(); _nt_ui(meta, 'setText', str(exc)); _nt_ui(metrics[0], 'setText', "--"); _nt_ui(metrics[1], 'setText', "--")
                    for sc in card_buttons: _nt_ui(card_values[sc], 'setText', "-- / --"); _nt_ui(card_notes[sc][0], 'setText', _nt_tr("-- complete")); _nt_ui(card_notes[sc][1], 'setText', _nt_tr("-- almost ready"))
            def copy_list():
                if state['ctx'] is None: return
                _nt_ui(R(Q.QApplication,"clipboard"), 'setText', ", ".join(n for n,_,g,t in state['rows'] if g==t))
            def export_spec(content, ctx, rows, tags):
                import html
                e=html.escape
                base=os.path.splitext(os.path.basename(str(ctx['font'])))[0] or 'Font'
                path=Q.QFileDialog.getSaveFileName(page,_nt_tr('Export font support spec'),base+'-Spec.html','HTML (*.html);;Text (*.txt)')
                if isinstance(path,(tuple,list)): path=path[0]
                if not path: return
                path=str(path)
                if not path.lower().endswith(('.html','.htm','.txt')): path+='.html'
                try:
                    if path.lower().endswith('.txt'):
                        output=content
                    else:
                        complete=sum(g==n for _,_,g,n in rows)
                        sections=[]
                        for script in ('Latin','Cyrillic','Greek'):
                            group=[r for r in rows if r[1]==script]; names=[n for n,_,g,t in group if g==t]
                            sections.append('<section><h2>%s <small>%d / %d</small></h2><p>%s</p></section>'%(e(script),len(names),len(group),e(', '.join(names) or 'None')))
                        output=('<!doctype html><html lang="en"><meta charset="utf-8"><title>Font Support Spec Sheet</title>'
                                '<style>body{font:16px/1.6 Segoe UI Variable,Segoe UI,Arial,sans-serif;color:#222;max-width:960px;margin:48px auto;padding:0 24px}h1,h2{line-height:1.2}h1{font-size:40px}h2{font-size:21px}small{font-weight:400;color:#666}section{border-top:1px solid #ddd;padding:16px 0}footer{color:#666;font-size:13px} @media print{body{margin:0;padding:0}section{break-inside:avoid}}</style>'
                                '<body><header><small>FONT LANGUAGE SUPPORT SPEC</small><h1>%s</h1><p>Master: %s &nbsp; &middot; &nbsp; %s glyphs</p><h2>%d languages supported <small>out of %d audited</small></h2></header>%s<section><h2>OpenType features</h2><p>%s</p></section><footer>Character coverage in the scanned master; shaping not verified. Generated by NghiaType Plugin.</footer></body></html>'
                                %(e(str(ctx['font'])),e(str(ctx['master'])),e(str(ctx['glyphs'])),complete,len(rows),''.join(sections),e(', '.join(tags) or 'None')))
                    with open(path,'w',encoding='utf-8') as stream: stream.write(output)
                    self.record_event('Reports & Logs','Export spec','Completed',path)
                    Q.QMessageBox.information(page,_nt_tr('Export Spec'),'Saved: '+path)
                except Exception as exc:
                    Q.QMessageBox.warning(page,_nt_tr('Export Spec'),str(exc))
            def view_spec():
                if state['ctx'] is None: return
                ctx=state['ctx']; rows=state['rows']; spec_tags=list(state['tags']); complete=sum(g==n for _,_,g,n in rows); lines=[ctx['font']+" | "+ctx['master'],"Languages supported: %d / %d"%(complete,len(rows))]
                for sc in ("Latin","Cyrillic","Greek"):
                    names=[n for n,s,g,t in rows if s==sc and g==t]; lines.append("%s (%d): %s"%(sc,len(names),", ".join(names)))
                lines.extend(["Glyphs: "+str(ctx['glyphs']),"OT features: "+", ".join(spec_tags),"Character coverage in the scanned master; shaping not verified. Refresh Report after editing the font."]); content="\n\n".join(lines)
                dlg=Q.QDialog(page); comp.prepare_dialog(dlg,QtCore); _nt_ui(dlg, 'setWindowTitle', _nt_tr("Font Support Spec Sheet")); dlg.resize(580,420); l=Q.QVBoxLayout(dlg); ed=Q.QPlainTextEdit(); ed.setReadOnly(True); ed.setPlainText(content); l.addWidget(ed,1); r=Q.QHBoxLayout(); l.addLayout(r); r.addStretch(1); r.addWidget(button(_nt_tr("Close"),lambda *a: dlg.reject())); r.addWidget(button(_nt_tr("Copy Spec"),lambda *a:_nt_ui(R(Q.QApplication,"clipboard"), 'setText', content),False,"\uE8C8")); r.addWidget(button(_nt_tr("Export Spec"),lambda *a:export_spec(content,ctx,rows,spec_tags),True,"\uE74E")); (getattr(dlg,"exec_",None) or getattr(dlg,"exec"))()
            def refresh(*a):
                # Never present a previous font/master report as current.
                if state['ctx'] is not None:
                    try:
                        data=load_exact_readonly_module(companion_script_hint("Repertoire.py"),"Repertoire.py","_nt_report_check",("scan",)); _,f,p=data.glyph_engine._font_context(); valid=data.document_id(f,p)==state['id'] and self.repertoire_context()['master']==state['ctx']['master']
                    except Exception: valid=False
                    if not valid:
                        state.update(rows=[],row_codes=[],ctx=None,tags=[],id=None); _nt_ui(title, 'setText', _nt_tr("Refresh Report")); audit.hide(); percent.hide(); _nt_ui(meta, 'setText', _nt_tr("Font or master changed.")); copy.setEnabled(False); spec_btn.setEnabled(False); _nt_ui(metrics[0], 'setText', "--"); _nt_ui(metrics[1], 'setText', "--")
                        for sc in card_buttons: _nt_ui(card_values[sc], 'setText', "-- / --"); _nt_ui(card_notes[sc][0], 'setText', _nt_tr("-- complete")); _nt_ui(card_notes[sc][1], 'setText', _nt_tr("-- almost ready"))
                        filter_rows()
                self._refresh_session_logs()
            search_timer=QtCore.QTimer(page); search_timer.setSingleShot(True); search_timer.timeout.connect(filter_rows); search.textChanged.connect(lambda *a:search_timer.start(120)); copy.setEnabled(False); spec_btn.setEnabled(False); select_tab(0); filter_rows(); refresh_activity(); self._refresh_reports=refresh
            return page

        def session_logs_page(self):
            page = QtGui.QWidget()
            outer = QtGui.QVBoxLayout(page); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
            header = QtGui.QFrame(); header.setObjectName("nativeTopBand"); header.setFixedHeight(self.components.HEADER)
            hl = QtGui.QVBoxLayout(header); hl.setContentsMargins(16,8,16,8)
            hl.addWidget(self.heading(_nt_tr("Session Activity"),20)); hl.addWidget(self.paragraph(_nt_tr("Review scan and writeback results from this session."))); outer.addWidget(header); header.hide()
            body = QtGui.QWidget(); layout = QtGui.QVBoxLayout(body); layout.setContentsMargins(12,12,12,12); layout.setSpacing(10); outer.addWidget(body,1)
            tools = QtGui.QHBoxLayout(); layout.addLayout(tools)
            module = QtGui.QComboBox(); module_keys=["All modules","Kerning Studio","Glyph Studio","OpenType Studio","Language Coverage","Metrics & Anchors","Font Audit","Variable Check","Reports & Logs"]; _nt_ui(module, 'addItems', [_nt_tr(k) for k in module_keys]); self.components.prepare_combo_popup(module,QtCore,QtGui); tools.addWidget(module)
            status = QtGui.QComboBox(); status_keys=["All results","Completed","Verified","Review","Failed"]; _nt_ui(status, 'addItems', [_nt_tr(k) for k in status_keys]); self.components.prepare_combo_popup(status,QtCore,QtGui); tools.addWidget(status)
            tools.addStretch(1)
            count = self.paragraph(_nt_tr("0 events")); tools.addWidget(count)
            copy = _nt_new(QtGui.QPushButton, _nt_tr("Copy details")); self.components.button_style(copy,M3_LIGHT); tools.addWidget(copy)
            export = _nt_new(QtGui.QPushButton, _nt_tr("Export JSON")); self.components.button_style(export,M3_LIGHT,True); tools.addWidget(export)
            split = QtGui.QSplitter(QtCore.Qt.Horizontal); split.setHandleWidth(self.components.WORKSPACE_GAP); layout.addWidget(split,1)
            table = QtGui.QTreeWidget(); table.setRootIsDecorated(False); table.setAlternatingRowColors(True); _nt_ui(table, 'setHeaderLabels', [_nt_tr("Time"),"Module",_nt_tr("Action"),_nt_tr("Result")]); table.setMinimumWidth(410); split.addWidget(table)
            table.setColumnWidth(0,75); table.setColumnWidth(1,142); table.setColumnWidth(2,112)
            detail = QtGui.QPlainTextEdit(); detail.setReadOnly(True); detail.setFont(self.theme.native_font(QtGui,self.code_font_family,12)); split.addWidget(detail); split.setStretchFactor(0,1); split.setStretchFactor(1,1)
            footer = self.paragraph(_nt_tr("Session only. Export manually to retain the history. No font changes.")); layout.addWidget(footer)
            visible = []
            def show_detail(*a):
                item = table.currentItem(); event = None
                if item is not None:
                    try: event = visible[int(item.data(0,QtCore.Qt.UserRole))]
                    except Exception: pass
                if event is None:
                    detail.setPlainText(_nt_tr("No recorded results. Run Scan or Apply in a Studio to begin."))
                else:
                    detail.setPlainText("{time} | {module} | {operation}\n{font} | {master}\n{status}: {summary}\n\n{details}".format(**event))
                copy.setEnabled(event is not None)
            def refresh(*a):
                mod = module_keys[max(0,int(read_qt_value(module,"currentIndex",0) or 0))]; st = status_keys[max(0,int(read_qt_value(status,"currentIndex",0) or 0))]
                visible[:] = [e for e in reversed(self._report_events) if (mod=="All modules" or e["module"]==mod) and (st=="All results" or e["status"]==st)]
                table.blockSignals(True); table.clear()
                for i,event in enumerate(visible):
                    item = _nt_new(QtGui.QTreeWidgetItem, table); item.setData(0,QtCore.Qt.UserRole,i)
                    for j,value in enumerate((event["time"][-8:],event["module"],event["operation"],event["status"])):
                        _nt_ui(item, 'setText', j,_nt_tr(value) if j in (1,2,3) else value); item.setSizeHint(j,QtCore.QSize(0,self.components.ROW)); _nt_ui(item, 'setToolTip', j,event["summary"])
                    tone = M3_LIGHT["error"] if event["status"]=="Failed" else M3_LIGHT["warning"] if event["status"]=="Review" else M3_LIGHT["success"]
                    item.setForeground(3,QtGui.QBrush(QtGui.QColor(tone)))
                if visible: table.setCurrentItem(table.topLevelItem(0))
                table.blockSignals(False); _nt_ui(count, 'setText', _nt_tr("%d events")%len(visible)); export.setEnabled(bool(visible)); show_detail()
            def export_json(*a):
                path = QtGui.QFileDialog.getSaveFileName(page,_nt_tr("Export session reports"),"NghiaTypeReports.json","JSON (*.json)")
                if isinstance(path,(tuple,list)): path=path[0]
                if not path: return
                path=str(path); path=path if path.lower().endswith(".json") else path+".json"
                try:
                    with open(path,"w",encoding="utf-8") as stream: json.dump(list(reversed(visible)),stream,ensure_ascii=False,indent=2)
                    _nt_ui(footer, 'setText', _nt_tr("Exported selected filters. No font changes."))
                except Exception as exc: _nt_ui(footer, 'setText', "Export unavailable: "+str(exc))
            copy.clicked.connect(lambda *a: _nt_ui(read_qt_value(QtGui.QApplication,"clipboard"), 'setText', str(read_qt_value(detail,"toPlainText",""))))
            export.clicked.connect(export_json); module.currentIndexChanged.connect(refresh); status.currentIndexChanged.connect(refresh); table.currentItemChanged.connect(show_detail)
            self._refresh_session_logs = refresh; refresh()
            return page

        def refresh_context(self):
            self.refresh_variable_availability()
            snap = current_font_context(fontlab)
            _nt_ui(self.context_label, 'setText', snap["font"])
            _nt_ui(self.context_label, 'setToolTip', snap["font"])
            _nt_ui(self.context_detail, 'setText', 
                _nt_tr("%s \u00B7 %s %s \u00B7 %s glyphs") %
                (snap["master"], snap["masters"], "master" if str(snap["masters"]) == "1" else "masters", snap["glyphs"])
            )
            self.align_native_bands()
            self.refresh_mini()

        def safe_native(self, callback):
            try:
                callback()
            except Exception as exc:
                print("NGHIATYPE V3 NATIVE PREVIEW ERROR:\n" + traceback.format_exc())
                self.record_event("Kerning Studio","Native operation","Failed",str(exc),traceback.format_exc())
                self.native_diagnostics.setPlainText(traceback.format_exc()[-4000:])
                _nt_ui(self.native_live_badge, 'setText', _nt_tr("SCAN NEEDS ATTENTION"))
                self.native_report_expanded = True
                self.native_preview_body.setVisible(True)
                self.native_diagnostics.setVisible(True)
                _nt_ui(self.native_report_button, 'setText', _nt_tr("Report"))
                _nt_ui(self.status_label, 'setText', 
                    _nt_tr("Native scan stopped. See the detailed report; font unchanged.")
                )
                self.set_native_latest(
                    _nt_tr("Scan stopped. See report for details. Font unchanged.")
                )

        def get_native_backend(self):
            """Load the V2 reader/planner and companion Core, but NOT its GUI."""
            if self.native_backend is not None and self.native_core is not None:
                return self.native_backend, self.native_core
            path = native_gui_hint()
            if not path:
                selected = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Select the verified Native Kerning V2 GUI"),
                    "", "Python scripts (*.py)"
                )
                if isinstance(selected, (tuple, list)):
                    selected = selected[0]
                path = str(selected or "").strip()
            if not path:
                return None, None
            backend = load_existing_native_gui(path)
            core_path = backend.native_core_path_hint()
            if not core_path:
                selected = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Select the Native Core V2 Alpha.1.4.1"),
                    "", "Python scripts (*.py)"
                )
                if isinstance(selected, (tuple, list)):
                    selected = selected[0]
                core_path = str(selected or "").strip()
            if not core_path:
                return None, None
            core = backend.load_native_core(core_path)
            self.native_backend = backend
            self.native_core = core
            return backend, core

        def safe_ot_crosscheck(self, callback):
            """Show scanner failures without ever offering a write action."""
            try:
                callback()
            except Exception as exc:
                trace = traceback.format_exc()
                print("NGHIATYPE V3 KERN CROSS-CHECK ERROR:\n" + trace)
                self.record_event("Kerning Studio","Cross-check","Failed",str(exc),trace)
                self.ot_crosscheck_report = None
                self.ot_crosscheck_error = True
                self.ot_crosscheck_rows = {}
                self.reset_ot_sync_preview()
                self.ot_audit_table.clear()
                self.ot_audit_glyph_table.clear()
                _nt_ui(self.ot_audit_detail, 'setText', _nt_tr("No comparison available"))
                _nt_ui(self.ot_audit_reason, 'setText', _nt_tr("No valid read-only comparison available."))
                self.set_ot_audit_status_badge("--")
                _nt_ui(self.ot_audit_count_label, 'setText', _nt_tr("Not compared"))
                self.ot_audit_to_sync.setEnabled(False)
                _nt_ui(self.ot_audit_summary, 'setText', 
                    _nt_tr("Could not compare the classes. Open technical details "
                    "for the reason. Cross-check did not change the font.")
                )
                self.ot_audit_notes.setPlainText(trace[-5000:])
                _nt_ui(self.status_label, 'setText', 
                    "Cross-check failed; font unchanged. " + type(exc).__name__
                )
                self.update_kerning_tab_header(1)
                self.refresh_kerning_guidance()

        def get_ot_crosscheck_cores(self):
            """Reuse V1's FEA parser and V2's reader without calling main()."""
            backend, native_core = self.get_native_backend()
            if backend is None or native_core is None:
                return None

            def choose_exact(filename, title):
                path = companion_script_hint(filename)
                if not path:
                    chosen = QtGui.QFileDialog.getOpenFileName(
                        self, title, "", "Python scripts (*.py)"
                    )
                    if isinstance(chosen, (tuple, list)):
                        chosen = chosen[0]
                    path = str(chosen or "").strip()
                return path

            if self.ot_v1_core is None:
                path = choose_exact(
                    OT_V1_CORE_FILENAME, "Select the verified V1 OpenType kern reader"
                )
                if not path:
                    return None
                self.ot_v1_core = load_exact_readonly_module(
                    path, OT_V1_CORE_FILENAME, "_nghiatype_v1_kern_reader",
                    ("read_kern", "parse_classes", "pair_roles")
                )

            if self.ot_crosscheck_core is None:
                path = choose_exact(
                    CROSSCHECK_FILENAME, "Select the V3 read-only cross-check engine"
                )
                if not path:
                    return None
                self.ot_crosscheck_core = load_exact_readonly_module(
                    path, CROSSCHECK_FILENAME, "_nghiatype_v3_kern_audit",
                    ("compare_kerning",)
                )
            return backend, native_core, self.ot_v1_core, self.ot_crosscheck_core

        def reset_ot_sync_preview(self):
            """Invalidate stale preview data after a new read-only audit."""
            self.ot_sync_applied = False
            self.ot_last_applied_count = 0
            self.ot_sync_verified_by_class = {}
            self.ot_ui_issue = None
            self.ot_last_preflight = None
            self.ot_last_preflight_selection = frozenset()
            self.ot_sync_preview = None
            self.ot_sync_rows = {}
            self.ot_sync_selected = set()
            self.ot_sync_source_kern = None
            self.ot_sync_expected_native = None
            self.ot_sync_expected_pairs = None
            self.ot_sync_original_issues = None
            self.ot_sync_original_master_count = None
            self.ot_sync_expected_glyphs = None
            self.ot_sync_original_prefix = None
            self.ot_sync_original_font_path = None
            self.ot_sync_original_master = None
            self.ot_sync_updating = True
            try:
                self.ot_sync_class_table.clear()
                self.ot_sync_glyph_table.clear()
            finally:
                self.ot_sync_updating = False
            _nt_ui(self.ot_sync_glyph_heading, 'setText', _nt_tr("Glyphs you can add"))
            _nt_ui(self.ot_sync_classes_title, 'setText', _nt_tr("OT classes update"))
            _nt_ui(self.ot_sync_class_table, 'setHeaderLabels', 
                [_nt_tr("OpenType class"), _nt_tr("Glyphs to add"), _nt_tr("Result")]
            )
            _nt_ui(self.ot_sync_glyph_table, 'setHeaderLabels', 
                [_nt_tr("Select"), "Glyph", _nt_tr("Status")]
            )
            self.ot_sync_select_all_button.setEnabled(False)
            self.ot_sync_clear_button.setEnabled(False)
            self.ot_sync_select_all_button.setVisible(True)
            self.ot_sync_clear_button.setVisible(True)
            self.ot_sync_build_button.setEnabled(True)
            self.ot_sync_fea_button.setEnabled(True)
            self.ot_sync_fea_button.setVisible(True)
            self.ot_preflight_button.setEnabled(False)
            self.ot_writer_button.setEnabled(False)
            _nt_ui(self.ot_sync_selected_badge, 'setText', _nt_tr("0 selected"))
            _nt_ui(self.ot_sync_source_label, 'setText', 
                _nt_tr("No comparison loaded yet. An older .fea file is only for review.")
            )
            self.ot_sync_source_label.setVisible(False)
            _nt_ui(self.ot_sync_summary, 'setText', 
                _nt_tr("First compare both sides, then find the missing OpenType glyphs.")
            )
            self.ot_sync_output.setPlainText(
                _nt_tr("READ ONLY / No proposal loaded. Font unchanged.")
            )
            _nt_ui(self.ot_sync_latest_line, 'setText', 
                _nt_tr("Latest: Waiting for a comparison. Your font has not changed.")
            )

        def safe_ot_sync(self, callback):
            try:
                callback()
            except Exception as exc:
                print("NGHIATYPE V3 SELECTIVE OT PREVIEW ERROR:\n" +
                      traceback.format_exc())
                if self.ot_sync_applied:
                    # This callback can be just a read-only click in the
                    # verified results table. A display problem must never
                    # erase the already confirmed writer/readback state.
                    self.ot_sync_output.setPlainText(
                        "Verified OpenType edits are unchanged. "
                        "Could not display the selected result row.\n\n" +
                        traceback.format_exc()[-3000:]
                    )
                    _nt_ui(self.status_label, 'setText', 
                        _nt_tr("Verified edits kept; result display needs attention.")
                    )
                    return
                self.reset_ot_sync_preview()
                _nt_ui(self.ot_sync_summary, 'setText', 
                    _nt_tr("Could not prepare the OpenType list. See details for help. "
                    "Your font has not changed.")
                )
                self.ot_ui_issue = (
                    "Could not prepare the list",
                    "Open FEA details for the reason, then try again.",
                    "find_ot",
                )
                self.ot_sync_output.setPlainText(traceback.format_exc()[-3500:])
                _nt_ui(self.ot_sync_latest_line, 'setText', 
                    _nt_tr("Latest: Something went wrong while checking the list. "
                    "No changes were made.")
                )
                _nt_ui(self.status_label, 'setText', 
                    _nt_tr("Selective OT Preview failed; font unchanged.")
                )
                self.refresh_kerning_guidance()

        def get_ot_sync_core(self):
            if self.ot_sync_core is not None:
                return self.ot_sync_core
            path = companion_script_hint(OT_SYNC_FILENAME)
            if not path:
                chosen = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Select the V3 Selective OT Sync Preview engine"),
                    "", "Python scripts (*.py)"
                )
                if isinstance(chosen, (tuple, list)):
                    chosen = chosen[0]
                path = str(chosen or "").strip()
            if not path:
                return None
            self.ot_sync_core = load_exact_readonly_module(
                path, OT_SYNC_FILENAME, "_nghiatype_v3_ot_sync_preview",
                ("build_ot_sync_preview", "render_selected_fea_preview",
                 "extract_kern_feature_text")
            )
            return self.ot_sync_core

        def get_ot_preflight_core(self):
            if self.ot_preflight_core is not None:
                return self.ot_preflight_core
            path = companion_script_hint(OT_PREFLIGHT_FILENAME)
            if not path:
                chosen = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Select the V3 Guarded OT Preflight engine"),
                    "", "Python scripts (*.py)"
                )
                if isinstance(chosen, (tuple, list)):
                    chosen = chosen[0]
                path = str(chosen or "").strip()
            if not path:
                return None
            self.ot_preflight_core = load_exact_readonly_module(
                path, OT_PREFLIGHT_FILENAME, "_nghiatype_v3_ot_preflight",
                ("prepare_ot_preflight", "render_preflight_report")
            )
            return self.ot_preflight_core

        def get_ot_writer_core(self):
            if self.ot_writer_core is not None:
                return self.ot_writer_core
            path = companion_script_hint(OT_WRITER_FILENAME)
            if not path:
                chosen = QtGui.QFileDialog.getOpenFileName(
                    self, _nt_tr("Select the V3 FL8 guarded writer engine"),
                    "", "Python scripts (*.py)"
                )
                if isinstance(chosen, (tuple, list)):
                    chosen = chosen[0]
                path = str(chosen or "").strip()
            if not path:
                return None
            self.ot_writer_core = load_exact_ot_writer_module(path)
            return self.ot_writer_core

        def build_ot_sync_from_audit(self):
            """Create a selectable report from the last READ-ONLY snapshot."""
            if self.ot_crosscheck_report is None:
                _nt_ui(self.ot_sync_summary, 'setText', 
                    _nt_tr("Start with step 02: Compare both sides. Then come back "
                    "here to find the missing glyphs.")
                )
                _nt_ui(self.ot_sync_latest_line, 'setText', 
                    _nt_tr("Latest: Waiting for step 02. No OpenType edits were made.")
                )
                return
            core = self.get_ot_sync_core()
            if core is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("OT preview cancelled; font unchanged."))
                return
            preview = core.build_ot_sync_preview(self.ot_crosscheck_report)
            preview["source_mode"] = "LIVE_CROSSCHECK_SNAPSHOT"
            self.populate_ot_sync_preview(preview)
            self.remember_ot_sync_source(
                self.ot_crosscheck_source_kern,
                self.ot_crosscheck_native_snapshot,
                self.ot_crosscheck_original_prefix
            )

        def build_ot_sync_from_fea(self):
            """Compare an exported FEA with current Native READ-ONLY groups.

            This is a test harness only: the external FEA is NOT the active
            feature, and its proposal must NEVER be applied to the live font.
            """
            chosen = QtGui.QFileDialog.getOpenFileName(
                self, _nt_tr("Choose an older exported .fea for READ-ONLY comparison"),
                "", "OpenType FEA (*.fea);;Text files (*.txt)"
            )
            if isinstance(chosen, (tuple, list)):
                chosen = chosen[0]
            path = os.path.abspath(str(chosen or "").strip()) if chosen else ""
            if not path:
                return
            if not os.path.isfile(path):
                raise RuntimeError("Cannot read the selected .fea snapshot.")
            if os.path.getsize(path) > 5 * 1024 * 1024:
                raise RuntimeError("FEA snapshot exceeds the 5 MiB read-only limit.")

            components = self.get_ot_crosscheck_cores()
            if components is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("FEA comparison cancelled; font unchanged."))
                return
            backend, native_core, ot_core, audit_core = components
            sync_core = self.get_ot_sync_core()
            if sync_core is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("FEA comparison cancelled; font unchanged."))
                return

            with open(path, "r", encoding="utf-8-sig") as stream:
                exported = stream.read()
            kern_text = sync_core.extract_kern_feature_text(exported)
            ot_classes, issues = ot_core.parse_classes(kern_text)
            ot_roles = ot_core.pair_roles(kern_text)
            native_snapshot = backend.scan_native(fontlab, native_core)
            report = audit_core.compare_kerning(
                native_snapshot["groups"], ot_classes, ot_roles, issues
            )
            preview = sync_core.build_ot_sync_preview(report)
            preview["source_mode"] = "EXTERNAL_FEA_SNAPSHOT"
            preview["source_label"] = ntpath.basename(path)
            self.populate_ot_sync_preview(preview)
            self.remember_ot_sync_source(kern_text, native_snapshot)
            _nt_ui(self.status_label, 'setText', 
                _nt_tr("Compared external FEA / test preview only / active font unchanged.")
            )

        def remember_ot_sync_source(self, kern_text, native_snapshot,
                                    source_prefix=None):
            """Freeze the exact source context; all values re-read on preflight."""
            self.ot_sync_source_kern = kern_text
            if native_snapshot is None:
                return
            self.ot_sync_expected_native = native_snapshot["groups"]
            self.ot_sync_expected_pairs = native_snapshot["pairs"]
            self.ot_sync_original_issues = native_snapshot["issues"]
            self.ot_sync_original_master_count = native_snapshot["master_count"]
            self.ot_sync_expected_glyphs = frozenset(native_snapshot["available"])
            self.ot_sync_original_font_path = native_snapshot["font_path"]
            self.ot_sync_original_master = native_snapshot["master"]
            font = fontlab.CurrentFont()
            layout = read_qt_value(font, "features") if font else None
            self.ot_sync_original_prefix = (
                source_prefix if source_prefix is not None else
                read_qt_value(layout, "get_prefix", "")
            )

        def populate_ot_sync_preview(self, preview):
            """Display checked glyph suggestions from either read-only source."""
            self.reset_ot_sync_preview()
            self.ot_sync_preview = preview
            external = preview.get("source_mode") == "EXTERNAL_FEA_SNAPSHOT"
            if external:
                _nt_ui(self.ot_sync_source_label, 'setText', 
                    _nt_tr("Older .fea for comparison: %s. This is NOT your current "
                    "font's OpenType feature; you cannot apply from this file.") %
                    preview.get("source_label", "exported .fea")
                )
            else:
                _nt_ui(self.ot_sync_source_label, 'setText', 
                    _nt_tr("Based on your latest comparison of the open font. "
                    "Compare again if you edit the font.")
                )
            self.ot_sync_source_label.setVisible(external)
            self.ot_sync_rows = {
                group["ot_class"]: group for group in preview["groups"]
            }
            # Proposed FEA remains read-only, so every safe candidate may be
            # checked initially. Apply is deliberately NOT implemented.
            self.ot_sync_selected = {
                (group["ot_class"], name)
                for group in preview["groups"] for name in group["proposed"]
            }
            self.ot_sync_updating = True
            try:
                for group in preview["groups"]:
                    item = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_class_table)
                    _nt_ui(item, 'setText', 0, "@" + group["ot_class"])
                    _nt_ui(item, 'setText', 1, "+%d" % len(group["proposed"]))
                    _nt_ui(item, 'setText', 2, {
                        "READY": _nt_tr("Ready to add"), "BLOCKED": _nt_tr("Needs review")
                    }.get(group["status"], "See details"))
                    self.install_row_pill(
                        self.ot_sync_class_table, item, 2,
                        "%d glyphs ready" % len(group["proposed"])
                        if group["status"] == "READY" else "Needs review",
                        "ready" if group["status"] == "READY" else "warning"
                    )
                    _nt_ui(item, 'setToolTip', 
                        0, "Linked Native classes: " +
                        ", ".join(group["native_sources"])
                    )
            finally:
                self.ot_sync_updating = False
            can_select = bool(preview["candidate_unique_memberships"])
            self.ot_sync_select_all_button.setEnabled(can_select)
            self.ot_sync_clear_button.setEnabled(can_select)
            self.ot_preflight_button.setEnabled(can_select)
            first = self.ot_sync_class_table.topLevelItem(0)
            if first is not None:
                self.ot_sync_class_table.setCurrentItem(first)
                self.show_ot_sync_class(first)
            self.refresh_ot_sync_output()
            self.record_event("Kerning Studio","Compare FEA" if external else "OT sync scan","Review" if any(g["warnings"] or g["blocked"] for g in preview["groups"]) else "Completed","%d candidate memberships; %d blocked"%(preview["candidate_unique_memberships"],preview["blocked_memberships"]),read_qt_value(self.ot_sync_output,"toPlainText",""))
            self.update_kerning_tab_header(2)
            _nt_ui(self.status_label, 'setText', 
                ("Older .fea compared" if external
                 else "Missing OpenType glyphs listed") +
                (". Native edits are not saved yet."
                 if self.native_applied else ". No changes were made.")
            )

        def show_ot_applied_summary(self):
            """Display the verified OT additions, with no stale Add checkboxes.

            The guarded writer has already performed exact readback. This
            method only presents the confirmed selection and closes editing
            until a fresh Scan / Cross-check establishes new source data.
            """
            groups = {}
            for key, name in self.ot_sync_selected:
                groups.setdefault(key, []).append(name)
            self.ot_sync_verified_by_class = {
                key: tuple(sorted(names, key=lambda name: (
                    name.casefold(), name
                ))) for key, names in groups.items()
            }
            self.ot_sync_updating = True
            try:
                self.ot_sync_class_table.clear()
                self.ot_sync_glyph_table.clear()
                _nt_ui(self.ot_sync_class_table, 'setHeaderLabels', 
                    [_nt_tr("OpenType class"), _nt_tr("Glyphs added"), _nt_tr("Result")]
                )
                _nt_ui(self.ot_sync_glyph_table, 'setHeaderLabels', 
                    ["", _nt_tr("Added glyph"), _nt_tr("Result")]
                )
                for key in sorted(groups, key=lambda value: (
                        value.casefold(), value)):
                    item = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_class_table)
                    _nt_ui(item, 'setText', 0, "@" + key)
                    _nt_ui(item, 'setText', 1, "+%d" % len(groups[key]))
                    _nt_ui(item, 'setText', 2, _nt_tr("Verified"))
                    item.setForeground(2, QtGui.QBrush(
                        QtGui.QColor(SUCCESS_COLOR)
                    ))
                    self.install_row_pill(
                        self.ot_sync_class_table, item, 2, "Verified", "match"
                    )
                first = self.ot_sync_class_table.topLevelItem(0)
                if first is not None:
                    # Signals may fire here. Keep the updater guard active so
                    # a nested class-change signal cannot rebuild old rows.
                    self.ot_sync_class_table.setCurrentItem(first)
            finally:
                self.ot_sync_updating = False
            _nt_ui(self.ot_sync_classes_title, 'setText', _nt_tr("Updated OpenType classes"))
            _nt_ui(self.ot_sync_glyph_heading, 'setText', _nt_tr("Added glyphs - verified"))
            self.ot_sync_select_all_button.setEnabled(False)
            self.ot_sync_clear_button.setEnabled(False)
            self.ot_sync_select_all_button.setVisible(False)
            self.ot_sync_clear_button.setVisible(False)
            self.ot_preflight_button.setEnabled(False)
            self.ot_writer_button.setEnabled(False)
            self.ot_sync_build_button.setEnabled(False)
            self.ot_sync_fea_button.setEnabled(False)
            self.ot_sync_fea_button.setVisible(False)
            _nt_ui(self.ot_sync_selected_badge, 'setText', 
                _nt_tr("%d added and verified") % self.ot_last_applied_count
            )
            if first is not None:
                self.show_ot_sync_class(first)

        def show_ot_sync_class(self, item):
            if self.ot_sync_updating:
                return
            key = str(item.text(0)).lstrip("@") if item is not None else ""
            warning_card = getattr(self, "ot_sync_warning_card", None)
            if warning_card is not None:
                warning_card.setVisible(False)
            if self.ot_sync_applied:
                # Verified readback stays browsable, but cannot be edited.
                # Do not resurrect old "Ready" checkboxes after Apply.
                self.ot_sync_updating = True
                try:
                    self.ot_sync_glyph_table.clear()
                    names = self.ot_sync_verified_by_class.get(key, ())
                    _nt_ui(self.ot_sync_glyph_heading, 'setText', 
                        _nt_tr("@%s / %d added and verified") % (key, len(names))
                        if key else _nt_tr("OpenType changes verified")
                    )
                    for name in names:
                        glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_glyph_table)
                        self.set_verified_mark(glyph)
                        _nt_ui(glyph, 'setText', 1, name)
                        _nt_ui(glyph, 'setText', 2, _nt_tr("Added"))
                finally:
                    self.ot_sync_updating = False
                return
            group = self.ot_sync_rows.get(key)
            self.ot_sync_updating = True
            try:
                self.ot_sync_glyph_table.clear()
                _nt_ui(self.ot_sync_glyph_heading, 'setText', 
                    _nt_tr("@%s / Missing glyphs") % key
                    if group else _nt_tr("Glyphs you can add")
                )
                if group is not None:
                    if group.get("blocking_warnings") and warning_card is not None:
                        linked = list(group.get("native_sources") or ())
                        shared = len(linked) > 1
                        _nt_ui(self.ot_sync_warning_title, 'setText', 
                            _nt_tr("Why @%s is locked") % key if shared else
                            _nt_tr("Why @%s needs review") % key
                        )
                        if shared:
                            explanation = (
                                "This OpenType class is linked to %s. "
                                "Updating it could affect more than one "
                                "Native kerning group. Review these links "
                                "in OpenType Studio before making changes."
                            ) % ", ".join(linked[:4])
                        else:
                            explanation = (
                                "NghiaType cannot confirm a safe automatic "
                                "update for this class. Review it manually "
                                "in OpenType Studio."
                            )
                        _nt_ui(self.ot_sync_warning_message, 'setText', explanation)
                        self.ot_sync_warning_card.setVisible(True)
                    for name in group["proposed"]:
                        glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_glyph_table)
                        glyph.setFlags(glyph.flags() | QtCore.Qt.ItemIsUserCheckable)
                        glyph.setCheckState(
                            0, QtCore.Qt.Checked
                            if (key, name) in self.ot_sync_selected
                            else QtCore.Qt.Unchecked
                        )
                        _nt_ui(glyph, 'setText', 1, name)
                        _nt_ui(glyph, 'setText', 2, _nt_tr("Will add to @%s") % key)
                    for name in group["ot_only"]:
                        glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_glyph_table)
                        _nt_ui(glyph, 'setText', 0, "--")
                        _nt_ui(glyph, 'setText', 1, name)
                        _nt_ui(glyph, 'setText', 2, _nt_tr("Only in OT"))
                    for name in group["blocked"]:
                        glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_sync_glyph_table)
                        _nt_ui(glyph, 'setText', 0, "--")
                        _nt_ui(glyph, 'setText', 1, name)
                        _nt_ui(glyph, 'setText', 2, _nt_tr("Needs review"))
                        _nt_ui(glyph, 'setToolTip', 
                            1, _nt_tr("Needs review") + ": " + ", ".join(
                                group.get("blocked_reasons", {}).get(name, group["warnings"]))
                        )
            finally:
                self.ot_sync_updating = False

        def on_ot_sync_glyph_changed(self, item, column):
            if self.ot_sync_updating or self.ot_sync_applied or column != 0:
                return
            active = self.ot_sync_class_table.currentItem()
            if active is None:
                return
            key = str(active.text(0)).lstrip("@")
            name = str(item.text(1))
            group = self.ot_sync_rows.get(key)
            if group is None or name not in group["proposed"]:
                return
            choice = (key, name)
            if item.checkState(0) == QtCore.Qt.Checked:
                self.ot_sync_selected.add(choice)
            else:
                self.ot_sync_selected.discard(choice)
            self.refresh_ot_sync_output()

        def set_ot_sync_all(self, checked):
            if self.ot_sync_preview is None or self.ot_sync_applied:
                return
            self.ot_sync_selected = (
                {(group["ot_class"], name)
                 for group in self.ot_sync_preview["groups"]
                 for name in group["proposed"]}
                if checked else set()
            )
            self.show_ot_sync_class(self.ot_sync_class_table.currentItem())
            self.refresh_ot_sync_output()

        def refresh_ot_sync_output(self):
            preview = self.ot_sync_preview
            if preview is None or self.ot_sync_core is None:
                return
            # Any checkbox change invalidates consent for the previous plan.
            self.ot_ui_issue = None
            self.ot_last_preflight = None
            self.ot_last_preflight_selection = frozenset()
            self.ot_writer_button.setEnabled(False)
            self.ot_preflight_button.setEnabled(bool(self.ot_sync_selected))
            _nt_ui(self.ot_sync_selected_badge, 'setText', 
                _nt_tr("%d glyphs selected") % len(self.ot_sync_selected)
            )
            ready_count = preview["candidate_unique_memberships"]
            review_count = preview["blocked_memberships"]
            _nt_ui(self.ot_sync_summary, 'setText', 
                _nt_tr("%d glyphs ready in %d OpenType classes. %s") % (
                    ready_count, preview["candidate_ot_classes"],
                    ("%d glyphs need a closer look." % review_count)
                    if review_count else "Choose which glyphs to add."
                )
            )
            _nt_ui(self.ot_writer_button, 'setText', _nt_tr("Add selected glyphs..."))
            _nt_ui(self.ot_sync_latest_line, 'setText', 
                _nt_tr("%d selected. Nothing changed yet.") % len(self.ot_sync_selected)
            )
            rendered = self.ot_sync_core.render_selected_fea_preview(
                preview, self.ot_sync_selected
            )
            if preview.get("source_mode") == "EXTERNAL_FEA_SNAPSHOT":
                rendered = (
                    "# EXTERNAL FEA SNAPSHOT / TEST DISPLAY ONLY\n"
                    "# THIS IS NOT YOUR CURRENT FONT'S OPENTYPE FEATURE.\n"
                    "# NO APPLY IS AVAILABLE FOR HISTORICAL SNAPSHOTS.\n\n"
                    + rendered
                )
            for group in preview["groups"]:
                if group["warnings"]:
                    rendered += "\n# %s @%s: %s" % (
                        "REVIEW" if group["blocked"] or group.get("blocking_warnings") else "INFO",
                        group["ot_class"], ", ".join(group["warnings"])
                    )
                    if group["ot_only"]:
                        rendered += " / only in OT (preserved): " + ", ".join(group["ot_only"])
                    if group["blocked"]:
                        rendered += " / blocked glyphs: " + ", ".join(group["blocked"])
            self.ot_sync_output.setPlainText(rendered)
            self.refresh_kerning_guidance()

        def safe_ot_preflight(self):
            """Keep the selected plan visible even if preflight itself fails."""
            try:
                self.run_ot_preflight()
            except Exception as exc:
                self.ot_last_preflight = None
                self.ot_writer_button.setEnabled(False)
                trace = traceback.format_exc()
                print("NGHIATYPE V3 OT PREFLIGHT ERROR:\n" + trace)
                self.ot_sync_output.setPlainText(
                    "PREFLIGHT FAILED / FONT UNCHANGED / NO APPLY\n\n" + trace[-3500:]
                )
                _nt_ui(self.ot_sync_summary, 'setText', 
                    _nt_tr("Could not check these changes. Nothing was added. "
                    "Open FEA details for the reason.")
                )
                self.ot_ui_issue = (
                    "Could not check these changes",
                    "Nothing was added. Open FEA details, then check again.",
                    "check_ot",
                )
                _nt_ui(self.ot_sync_latest_line, 'setText', 
                    _nt_tr("Latest: Check failed. No OpenType edits were made.")
                )
                _nt_ui(self.status_label, 'setText', 
                    "OT preflight failed / " + type(exc).__name__ + ": " + str(exc)
                )
                self.refresh_kerning_guidance()

        def run_ot_preflight(self):
            """Re-read Native and live kern; compute a dry-run diff only."""
            if self.native_write_failed:
                raise RuntimeError(
                    "The previous Native write could not be verified. "
                    "DO NOT SAVE this font or proceed to OpenType."
                )
            # A verified Native in-memory write may feed a fresh live
            # Cross-check and OT preflight in this FontLab session.
            # Preflight still re-reads Native groups/pairs and live FEA.
            if self.ot_sync_preview is None or not self.ot_sync_selected:
                raise RuntimeError("Select proposed glyphs before preflight.")
            engine = self.get_ot_preflight_core()
            if engine is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("OT preflight cancelled. No changes."))
                return
            components = self.get_ot_crosscheck_cores()
            if components is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("OT preflight cancelled. No changes."))
                return
            backend, native_core, v1_core, unused_audit_core = components
            font = fontlab.CurrentFont()
            if font is None:
                raise RuntimeError("No active font for OT safety preflight.")
            layout = read_qt_value(font, "features")
            if layout is None or "kern" not in list(layout.keys()):
                raise RuntimeError("Active font has no text kern feature.")
            live_kern = v1_core.read_kern(layout)
            if not isinstance(live_kern, str):
                raise RuntimeError("Cannot read active kern feature as text.")
            fresh = backend.scan_native(fontlab, native_core)
            report = engine.prepare_ot_preflight(
                self.ot_sync_preview, self.ot_sync_selected,
                self.ot_sync_source_kern, live_kern, v1_core,
                self.ot_sync_expected_native, fresh["groups"],
                self.ot_sync_expected_glyphs, set(font.keys()),
                self.ot_sync_original_prefix,
                read_qt_value(layout, "get_prefix", ""),
                self.ot_sync_original_font_path, fresh["font_path"],
                self.ot_sync_original_master, fresh["master"],
                detect_fontlab_major(fontlab, QtCore),
                original_native_pairs=self.ot_sync_expected_pairs,
                live_native_pairs=fresh["pairs"],
                original_native_issues=self.ot_sync_original_issues,
                live_native_issues=fresh["issues"],
                original_master_count=self.ot_sync_original_master_count,
                live_master_count=fresh["master_count"],
                saved_copy_exists=os.path.isfile(fresh["font_path"])
            )
            self.ot_last_preflight = report
            self.ot_last_preflight_selection = frozenset(self.ot_sync_selected)
            self.ot_writer_button.setEnabled(
                bool(report["ready_for_writer_integration_test"])
            )
            self.ot_sync_output.setPlainText(engine.render_preflight_report(report))
            allowed = bool(report["ready_for_writer_integration_test"])
            if allowed:
                self.ot_ui_issue = None
                message = (
                    _nt_tr("%d glyph%s ready. Safety checks passed. "
                    "Confirm the OpenType change and its FEA backup. "
                    "Nothing has been saved.") % (
                        report["selected_memberships"],
                        _nt_plural(report["selected_memberships"], 's')
                    )
                )
                _nt_ui(self.ot_writer_button, 'setText', 
                    _nt_tr("Add %d glyph%s...") % (
                        report["selected_memberships"],
                        _nt_plural(report["selected_memberships"], 's')
                    )
                )
            else:
                self.ot_ui_issue = (
                    "These changes need review",
                    "The safety check found %d issue(s). See FEA details "
                    "and adjust your selection." % len(report["blockers"]),
                    None,
                )
                message = (
                    "Needs attention: %d issue(s) found. The Add button "
                    "will stay disabled. Open FEA details to see why. "
                    "No OpenType edits were made." % len(report["blockers"])
                )
            _nt_ui(self.ot_sync_summary, 'setText', message)
            _nt_ui(self.ot_sync_latest_line, 'setText', "Latest: " + message)
            _nt_ui(self.status_label, 'setText', 
                "" if allowed else _nt_tr("Some issues need your review.")
            )
            self.refresh_kerning_guidance()
            return report

        def safe_ot_writer(self):
            """Treat uncertain runtime failures as DO NOT SAVE, never as success."""
            try:
                self.run_ot_writer()
            except Exception as exc:
                # Fail closed even when it is unclear whether the writer ran.
                self.ot_write_failed = True
                trace = traceback.format_exc()
                print("NGHIATYPE V3 GUARDED OT WRITER ERROR:\n" + trace)
                self.record_event("Kerning Studio","OT sync apply","Review",str(exc),trace)
                self.ot_writer_button.setEnabled(False)
                self.ot_last_preflight = None
                self.ot_sync_output.setPlainText(
                    "WRITER STOPPED / DO NOT SAVE UNTIL REVIEWED\n\n" + trace[-3500:]
                )
                _nt_ui(self.ot_sync_summary, 'setText', 
                    _nt_tr("Could not confirm that the changes were added correctly. "
                    "DO NOT SAVE this font. Check the details or close the "
                    "font without saving.")
                )
                _nt_ui(self.ot_sync_latest_line, 'setText', 
                    _nt_tr("Latest: Add stopped. DO NOT SAVE the test font.")
                )
                _nt_ui(self.status_label, 'setText', 
                    "Guarded OT writer stopped: " + type(exc).__name__
                )
                self.refresh_kerning_guidance()

        def run_ot_writer(self):
            """Explicitly confirmed FL8 guarded in-memory kern write."""
            approved = self.ot_last_preflight
            if (approved is None or
                    not approved["ready_for_writer_integration_test"] or
                    frozenset(self.ot_sync_selected) !=
                    self.ot_last_preflight_selection):
                raise RuntimeError("Run a PASS Safety Preflight for this selection first.")
            approved_choices = frozenset(self.ot_sync_selected)
            writer = self.get_ot_writer_core()
            if writer is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("OT writer cancelled. No font changes."))
                return

            def matching_pass():
                current = self.run_ot_preflight()
                if (current is None or
                        not current["ready_for_writer_integration_test"] or
                        any(current[field] != approved[field] for field in (
                            "original_sha256", "proposed_sha256",
                            "original_prefix_sha256", "selected_memberships",
                            "changed_classes", "source_mode"
                        )) or frozenset(self.ot_sync_selected) !=
                        approved_choices):
                    raise RuntimeError(
                        "Preflight changed since review; re-scan and review. NO WRITE."
                    )
                return current

            matching_pass()
            copy_path = self.ot_sync_original_font_path
            count = approved["selected_memberships"]
            accepted = self.confirm_glyph_additions(
                _nt_tr("Add %d glyph%s to OpenType?") % (
                    count, _nt_plural(count, 's')
                ),
                [
                    "Font: %s  \u00b7  Master: %s" % (
                        ntpath.basename(copy_path), self.ot_sync_original_master
                    ),
                    (_nt_tr("NghiaType will save a NEW .fea backup in Settings folder.") if fea_folder() else
                     _nt_tr("NghiaType will ask where to save a NEW .fea backup.")),
                    _nt_tr("The backup stores the original OpenType kern feature, "
                    "not a copy of the font file."),
                    _nt_tr("After the backup, %d glyph%s will be added to %d "
                    "OpenType class%s. The font will not be saved or "
                    "compiled automatically.") % (
                        count, _nt_plural(count, 's'),
                        approved["changed_classes"],
                        _nt_plural(approved["changed_classes"], 'es')
                    ),
                ],
                count,
                _nt_tr("I have a backup of the font and will save manually.")
            )
            if not accepted:
                _nt_ui(self.status_label, 'setText', _nt_tr("Add cancelled. Nothing changed."))
                return

            # A configured folder means automatic, unique backup naming.
            # Without a preference, retain the manual destination dialog.
            matching_pass()
            configured_folder = fea_folder()
            if configured_folder:
                backup_path = next_fea_backup_path(configured_folder)
            else:
                suggested = os.path.join(os.path.dirname(copy_path),
                    "NghiaType_OT_kern_original_%s.fea" % time.strftime("%Y%m%d_%H%M%S"))
                selected_path = QtGui.QFileDialog.getSaveFileName(
                    self, _nt_tr("Save an OpenType kern BACKUP (.fea), not the font"),
                    suggested, "OpenType kern backup (*.fea)"
                )
                if isinstance(selected_path, (tuple, list)):
                    selected_path = selected_path[0]
                backup_path = str(selected_path or "").strip()
                if not backup_path:
                    _nt_ui(self.status_label, 'setText', _nt_tr("Backup cancelled. No glyphs added."))
                    return
                if not backup_path.lower().endswith(".fea"):
                    backup_path += ".fea"
            if os.path.lexists(backup_path):
                raise RuntimeError("Backup file already exists. Re-scan and try again.")

            verified = matching_pass()  # Fresh safety gate before backup and write.
            components = self.get_ot_crosscheck_cores()
            if components is None:
                raise RuntimeError("Native and OT readers unavailable; NO WRITE.")
            backend, native_core, v1_core, unused = components
            font = fontlab.CurrentFont()
            if font is None:
                raise RuntimeError("No active FontLab font; NO WRITE.")
            layout = read_qt_value(font, "features")
            if layout is None:
                raise RuntimeError("Live FEA layout missing; NO WRITE.")
            current_native = backend.scan_native(fontlab, native_core)

            def other_fea_snapshot():
                reader = getattr(layout, "get_feature", None)
                return {
                    str(tag): reader(tag) if callable(reader) else layout[tag]
                    for tag in list(layout.keys()) if str(tag) != "kern"
                }

            other_fea_before = other_fea_snapshot()

            def verify_after_write():
                fresh = backend.scan_native(fontlab, native_core)
                problems = []
                if fresh["font_path"] != self.ot_sync_original_font_path:
                    problems.append("ACTIVE_FONT_CHANGED")
                if fresh["master"] != self.ot_sync_original_master:
                    problems.append("MASTER_CHANGED")
                if fresh["master_count"] != 1:
                    problems.append("MASTER_COUNT_CHANGED")
                if fresh["groups"] != self.ot_sync_expected_native:
                    problems.append("NATIVE_GROUPS_CHANGED")
                if fresh["pairs"] != self.ot_sync_expected_pairs:
                    problems.append("NATIVE_PAIRS_CHANGED")
                if set(fresh["available"]) != self.ot_sync_expected_glyphs:
                    problems.append("GLYPH_SET_CHANGED")
                if fresh["issues"] != self.ot_sync_original_issues:
                    problems.append("NATIVE_SCAN_ISSUES_CHANGED")
                if other_fea_snapshot() != other_fea_before:
                    problems.append("OTHER_OPENTYPE_FEATURES_CHANGED")
                return problems

            result = writer.guarded_write_to_copy(
                layout=layout, v1=v1_core, preflight=verified,
                backup_path=backup_path,
                fontlab_major=detect_fontlab_major(fontlab, QtCore),
                active_font_path=str(getattr(font, "path", "") or ""),
                expected_font_path=copy_path,
                active_master=current_native["master"],
                expected_master=self.ot_sync_original_master,
                master_count=current_native["master_count"],
                live_glyph_names=set(font.keys()),
                get_prefix=lambda: layout.get_prefix(),
                verify_after=verify_after_write,
                confirmed_by_user=True
            )
            try:
                register_fea_backup(result.get("backup_path", ""), result.get("backup_sha256", ""))
            except Exception as exc:
                print("NghiaType backup index unavailable:", exc)
            self.ot_sync_output.setPlainText(writer.render_writer_result(result))
            if result["status"] == "READBACK_PASS_NOT_SAVED_OR_COMPILED":
                self.ot_sync_applied = True
                self.ot_last_applied_count = result["memberships"]
                self.show_ot_applied_summary()
                # A verified round is locked. Do not show an editable Native
                # proposal from before OT Apply as though it were a new plan.
                # The next Native Scan explicitly unlocks these controls.
                for widget in (
                    self.native_class_table, self.native_glyph_table,
                    self.native_filter, self.native_all_button,
                    self.native_clear_button, self.native_check_button,
                    self.native_apply_button,
                ):
                    widget.setEnabled(False)
                for button, label in self.native_language_buttons.values():
                    button.setEnabled(False)
                # An older read-only comparison is also stale after writing.
                self.ot_crosscheck_rows = {}
                self.ot_audit_table.clear()
                self.ot_audit_glyph_table.clear()
                _nt_ui(self.ot_audit_count_label, 'setText', _nt_tr("Compare again to refresh"))
                _nt_ui(self.ot_audit_summary, 'setText', 
                    _nt_tr("OpenType changes verified. Run a new Cross-check "
                    "to see the current class differences.")
                )
                self.ot_audit_to_sync.setEnabled(False)
                message = (
                    "Added %d glyphs to %d OpenType classes. Verified. "
                    "A kern backup was saved. The font itself is not saved yet. "
                    "Return to Native Classes and scan again to add more." % (
                        result["memberships"], len(result["classes"])
                ))
            else:
                self.ot_write_failed = True
                message = (
                    "The result could not be confirmed. DO NOT SAVE your "
                    "font. Open FEA details to find out what happened."
                )
            _nt_ui(self.ot_sync_summary, 'setText', message)
            _nt_ui(self.ot_sync_latest_line, 'setText', "Latest: " + message)
            self.ot_writer_button.setEnabled(False)
            self.ot_preflight_button.setEnabled(False)
            self.ot_last_preflight = None
            self.ot_crosscheck_report = None  # No stale plan may be reused.
            _nt_ui(self.status_label, 'setText', "" if self.ot_sync_applied else message)
            self.record_event("Kerning Studio","OT sync apply","Verified" if self.ot_sync_applied else "Review",message,read_qt_value(self.ot_sync_output,"toPlainText",""))
            self.update_kerning_tab_header(2)
            self.refresh_kerning_guidance()

        def show_ot_crosscheck_unavailable(self, reason):
            """An absent or empty kern source is an expected read-only state."""
            self.ot_crosscheck_report = None
            self.ot_crosscheck_error = reason
            self.ot_crosscheck_rows = {}
            self.ot_crosscheck_source_kern = None
            self.ot_crosscheck_native_snapshot = None
            self.ot_crosscheck_original_prefix = None
            self.ot_audit_table.clear()
            self.ot_audit_glyph_table.clear()
            self.ot_audit_glyph_table.setVisible(False)
            self.ot_audit_notice.setVisible(False)
            self.ot_audit_reason.setVisible(True)
            self.ot_audit_to_sync.setEnabled(False)
            self.ot_sync_build_button.setEnabled(False)
            self.set_ot_audit_status_badge("--")
            for key in ("ot_classes", "differences"):
                _nt_ui(self.native_metrics[key], 'setText', "--")
            _nt_ui(self.ot_audit_detail, 'setText', _nt_tr("No comparison available"))
            _nt_ui(self.ot_audit_reason, 'setText', _nt_tr(reason))
            _nt_ui(self.ot_audit_reason, 'setToolTip', _nt_tr(reason))
            _nt_ui(self.ot_audit_count_label, 'setText', _nt_tr("Not compared"))
            _nt_ui(self.ot_audit_footer_note, 'setText', _nt_tr("Not compared"))
            _nt_ui(self.ot_audit_summary, 'setText', _nt_tr(reason))
            _nt_ui(self.ot_audit_notes, 'setPlainText', _nt_tr(reason))
            _nt_ui(self.status_label, 'setText', _nt_tr(reason))
            self.record_event("Kerning Studio", "Cross-check", "Review", reason)
            self.update_kerning_tab_header(1)
            self.refresh_kerning_guidance()

        def run_ot_crosscheck(self):
            """Read live Native and OT 'kern' text, then compare in memory."""
            self.ot_crosscheck_report = None
            self.ot_crosscheck_error = False
            self.ot_crosscheck_rows = {}
            self.ot_crosscheck_source_kern = None
            self.ot_crosscheck_native_snapshot = None
            self.ot_crosscheck_original_prefix = None
            self.reset_ot_sync_preview()
            font = fontlab.CurrentFont()
            if font is None:
                raise RuntimeError("Open a font before running Cross-check.")
            components = self.get_ot_crosscheck_cores()
            if components is None:
                _nt_ui(self.status_label, 'setText', 
                    _nt_tr("Cross-check cancelled; font unchanged.")
                )
                return
            backend, native_core, ot_core, audit_core = components

            layout = read_qt_value(font, "features")
            if layout is None:
                self.show_ot_crosscheck_unavailable(
                    "OpenType feature data is unavailable. Check the Features panel in FontLab, then compare again. Native kerning is unchanged."
                )
                return
            if "kern" not in list(layout.keys()):
                self.show_ot_crosscheck_unavailable(
                    "No OpenType kern feature found. Native kerning may still exist. If needed, create the kern feature in FontLab, then compare again."
                )
                return
            original = ot_core.read_kern(layout)
            if original is None or (isinstance(original, str) and not original.strip()):
                self.show_ot_crosscheck_unavailable(
                    "The OpenType kern feature has no text. Check it in FontLab, then compare again. Native kerning is unchanged."
                )
                return
            if not isinstance(original, str):
                raise RuntimeError("The OpenType kern reader did not return text.")
            ot_classes, parse_issues = ot_core.parse_classes(original)
            ot_roles = ot_core.pair_roles(original)
            native_snapshot = backend.scan_native(fontlab, native_core)

            result = audit_core.compare_kerning(
                native_snapshot["groups"], ot_classes, ot_roles, parse_issues
            )
            self.ot_crosscheck_source_kern = original
            self.ot_crosscheck_native_snapshot = native_snapshot
            self.ot_crosscheck_original_prefix = read_qt_value(
                layout, "get_prefix", ""
            )
            self.ot_crosscheck_report = result
            self.ot_crosscheck_rows = {
                row["native_class"]: row for row in result["rows"]
            }
            statuses = result["statuses"]
            needs_review = len(result["rows"]) - statuses.get("MATCH", 0)
            self.record_event("Kerning Studio","Cross-check","Review" if needs_review else "Completed","%d classes need review"%needs_review,"%d compared; %d matching"%(len(result["rows"]),statuses.get("MATCH",0)))
            _nt_ui(self.native_metrics["glyphs"], 'setText', 
                str(len(native_snapshot["available"]))
            )
            _nt_ui(self.native_metrics["classes"], 'setText', 
                str(result["native_classes"])
            )
            _nt_ui(self.native_metrics["ot_classes"], 'setText', 
                str(result["ot_classes"])
            )
            _nt_ui(self.native_metrics["differences"], 'setText', str(needs_review))
            _nt_ui(self.ot_audit_summary, 'setText', crosscheck_summary_html(result))
            _nt_ui(self.ot_audit_count_label, 'setText', 
                _nt_tr("%d classes compared") % result["native_classes"]
            )
            self.ot_audit_to_sync.setEnabled(True)
            _nt_ui(self.ot_audit_footer_note, 'setText', 
                _nt_tr("Native edits not saved yet") if self.native_applied
                else _nt_tr("Comparison only")
            )

            self.ot_audit_table.clear()
            self.ot_audit_glyph_table.clear()
            priority = {
                "DIFFERENT": 0, "AMBIGUOUS": 1, "UNMAPPED": 2,
                "UNKNOWN_NATIVE_MODE": 3, "EMPTY_NATIVE_CLASS": 4,
                "MATCH": 5,
            }
            displayed = sorted(
                result["rows"],
                key=lambda row: (
                    priority.get(row["status"], 9),
                    row["native_class"].casefold(), row["native_class"]
                )
            )
            for row in displayed:
                item = _nt_new(QtGui.QTreeWidgetItem, self.ot_audit_table)
                side = (
                    "left" if row["mode"] == "KernLeft" else
                    "right" if row["mode"] == "KernRight" else "unknown"
                )
                _nt_ui(item, 'setText', 0, "%s (%s)" % (row["native_class"], side))
                _nt_ui(item, 'setText', 
                    1, "@" + row["ot_class"] if row["ot_class"] else "--"
                )
                self.install_audit_class_cell(
                    item, row["native_class"], side
                )
                if row["status"] == "MATCH":
                    result_text = "In sync"
                elif row["status"] == "DIFFERENT":
                    missing = len(row["native_only"])
                    result_text = (
                        "Differs - %d missing" % missing if missing
                        else "Differs"
                    )
                else:
                    result_text = "Needs review"
                _nt_ui(item, 'setText', 2, result_text)
                status_code, foreground, status_fallback = self.components.status_spec(
                    'matching' if row['status'] == 'MATCH' else 'review', self.theme_colors)

                item.setForeground(2, QtGui.QBrush(QtGui.QColor(foreground)))
                item.setFont(2, theme.native_font(QtGui, self.ui_font_family, self.components.ROW_TEXT))
                item.setTextAlignment(2, QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft)
                try:
                    status_icon = _nt_new(QtGui.QLabel)
                    status_icon.setAlignment(QtCore.Qt.AlignCenter)
                    status_icon.setStyleSheet("background:transparent;border:0;")
                    status_icon.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
                    self.components.label_icon(status_icon, QtCore, QtGui, self.system_icon_font_family, status_code, foreground, 16, status_fallback)
                    _nt_ui(status_icon, 'setToolTip', result_text)
                    _nt_ui(item, 'setToolTip', 2, result_text)
                    self.ot_audit_table.setItemWidget(item, 2, status_icon)
                    _nt_ui(item, 'setText', 2, "")
                except Exception:
                    pass
                # Left/right are readable in the label. Their old lavender/
                # coral cell fills obscured the important In sync / Differs.
                # Neutral zebra stripes and one selected row carry hierarchy.
                ot_count = (str(row["ot_count"])
                            if row["ot_count"] is not None else "--")
                _nt_ui(item, 'setText', 3, "%d / %s" % (row["native_count"], ot_count))
                self.components.install_browse_count(self.ot_audit_table, item, 3,
                    "%d / %s" % (row["native_count"], ot_count), QtCore, QtGui, self.ui_font_family)
                try:
                    item.setSizeHint(3, QtCore.QSize(75, 36))
                except Exception:
                    pass

            lines = [
                "READ ONLY / font unchanged / no Apply or Save.",
                "Scope: V1 parses simple @class = [...] declarations and "
                "two-position pos statements INSIDE the text 'kern' feature.",
                "OT class may serve BOTH sides; compare separate Native Left "
                "and Right groups against the same OT class, per side.",
                "Links require the first Native glyph, the corresponding "
                "OT pair role, and NO competing Native group on that side.",
                "Class names alone and compiled GPOS lookups are NOT checked.",
                "Different/unmapped does not authorize modifying either side.",
                "Confirmed dual-side OT classes: %d / Native side links: %d" % (
                    result["dual_side_ot_classes"],
                    result["dual_side_native_links"]
                ),
                "Native master: %s / path: %s" % (
                    native_snapshot.get("master", "--"),
                    native_snapshot.get("font_path", "")
                ),
            ]
            if native_snapshot.get("issues"):
                issues = native_snapshot["issues"]
                lines.append("Native scan warnings (%d):" % len(issues))
                lines.extend(str(issue) for issue in issues[:12])
            if result["parse_issues"]:
                lines.append("OpenType V1 parser warnings (%d):" %
                             len(result["parse_issues"]))
                lines.extend(str(issue) for issue in result["parse_issues"][:12])
            if result["unmatched_ot_classes"]:
                lines.append("Unlinked OT classes (%d): %s" % (
                    len(result["unmatched_ot_classes"]),
                    ", ".join("@" + name for name in
                              result["unmatched_ot_classes"][:16])
                ))
            if result["uncovered_ot_sides"]:
                lines.append("Uncovered OT sides (%d): %s" % (
                    len(result["uncovered_ot_sides"]),
                    ", ".join(
                        "@%s:%s" % (entry["ot_class"],
                                    "+".join(entry["missing_roles"]))
                        for entry in result["uncovered_ot_sides"][:16]
                    )
                ))
            self.ot_audit_notes.setPlainText("\n".join(lines))
            first = self.ot_audit_table.topLevelItem(0)
            if first is not None:
                self.ot_audit_table.setCurrentItem(first)
                self.show_ot_audit_class(first)
            else:
                _nt_ui(self.ot_audit_detail, 'setText', _nt_tr("NO NATIVE CLASSES"))
                _nt_ui(self.ot_audit_reason, 'setText', _nt_tr("There are no Native groups to audit."))
            _nt_ui(self.status_label, 'setText', "")
            self.update_kerning_tab_header(1)
            self.refresh_kerning_guidance()
            self.refresh_context()

        def show_ot_audit_class(self, item):
            """Inspect evidence or differences; never link/write from UI hints."""
            self.ot_audit_glyph_table.clear()
            self.ot_audit_notice.setVisible(False)
            self.ot_audit_glyph_table.setVisible(True)
            # A successful badge replaces display text in column zero; the
            # stable key is stored in Qt.UserRole for the selection handler.
            visual_key = str(item.text(0)) if item is not None else ""
            key = visual_key.rsplit(" (", 1)[0]
            if item is not None:
                try:
                    stored = item.data(0, QtCore.Qt.UserRole)
                    if stored and str(stored) in self.ot_crosscheck_rows:
                        key = str(stored)
                except Exception:
                    pass
                if key not in self.ot_crosscheck_rows:
                    try:
                        hint_key = str(item.toolTip(0))
                        if hint_key in self.ot_crosscheck_rows:
                            key = hint_key
                    except Exception:
                        pass
            row = self.ot_crosscheck_rows.get(key)
            if row is None:
                _nt_ui(self.ot_audit_detail, 'setText', _nt_tr("Select a class"))
                _nt_ui(self.ot_audit_reason, 'setText', _nt_tr("Select a Native class to inspect."))
                self.ot_audit_reason.setVisible(True)
                self.ot_audit_glyph_table.setVisible(False)
                self.set_ot_audit_status_badge("--")
                return
            reason_text = getattr(
                self.ot_crosscheck_core, "REASON_TEXT", {}
            ).get(row["reason"], row["reason"])
            _nt_ui(self.ot_audit_reason, 'setToolTip', reason_text)
            self.set_ot_audit_status_badge(row["status"])
            if row["ot_class"] is None:
                _nt_ui(self.ot_audit_glyph_table, 'setHeaderLabels', 
                    [_nt_tr("OT class hint"), _nt_tr("Rep glyph"), _nt_tr("Detected OT roles")]
                )
                candidates = row["inspected_candidates"]
                _nt_ui(self.ot_audit_detail, 'setText', 
                    _nt_tr("%s (%s) / No clear OT link") % (
                        key, row["mode"]
                    )
                )
                _nt_ui(self.ot_audit_reason, 'setText', 
                    _nt_tr("NghiaType could not match this Native class to one "
                    "OpenType class. Review the suggested classes before syncing.")
                )
                self.ot_audit_reason.setVisible(True)
                self.set_ot_audit_notice(
                    _nt_tr("No safe OpenType match"),
                    _nt_tr("This Native class cannot be synced automatically. "
                    "Check its suggested OpenType links first."),
                    warning=True
                )
                for candidate in candidates:
                    glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_audit_glyph_table)
                    _nt_ui(glyph, 'setText', 0, "@" + candidate["ot_class"])
                    _nt_ui(glyph, 'setText', 1, (
                        _nt_tr("YES") if candidate["representative_present"] else _nt_tr("NO")
                    ))
                    _nt_ui(glyph, 'setText', 2, "+".join(candidate["ot_roles"]) or "NOT FOUND")
                    _nt_ui(glyph, 'setToolTip', 
                        0, _nt_tr("Name hint only") if candidate["name_hint"]
                        and not candidate["representative_present"]
                        else _nt_tr("Contains the Native representative")
                    )
                return
            _nt_ui(self.ot_audit_glyph_table, 'setHeaderLabels', 
                ["Glyph", "Native", "OpenType"]
            )
            _nt_ui(self.ot_audit_detail, 'setText', 
                _nt_tr("%s (%s) vs @%s") % (
                    key,
                    _nt_tr("left") if row["mode"] == "KernLeft" else _nt_tr("right"),
                    row["ot_class"]
                )
            )
            if row["status"] == "MATCH":
                explanation = (
                    _nt_tr("In sync. Both classes contain the same glyphs.")
                )
            elif row["status"] == "DIFFERENT":
                explanation = (
                    _nt_tr("Native has %d glyphs; OpenType @%s has %d. ") % (
                        row["native_count"], row["ot_class"],
                        row["ot_count"]
                    )
                )
                missing = len(row["native_only"])
                extra = len(row["ot_only"])
                if missing:
                    explanation += _nt_tr("%d missing from OpenType. ") % missing
                if extra:
                    explanation += _nt_tr("%d only in OpenType. ") % extra
            else:
                explanation = (
                    _nt_tr("This class needs review. NghiaType could not confirm "
                    "that its OpenType match is safe to update.")
                )
            _nt_ui(self.ot_audit_reason, 'setText', explanation)
            # The matching notice below already explains success. Avoid
            # repeating the same sentence in the panel header.
            self.ot_audit_reason.setVisible(row["status"] != "MATCH")
            if (row["mapping"] == "SHARED_BOTH_SIDES" and
                    row["status"] != "MATCH"):
                self.set_ot_audit_notice(
                    _nt_tr("Shared OpenType class - review both sides"),
                    _nt_tr("@%s is used by the left and right kerning groups. "
                    "Updating it can affect both. Check both linked Native "
                    "classes before making changes.") % row["ot_class"],
                    warning=True
                )
            elif row["status"] == "MATCH":
                self.set_ot_audit_notice(
                    _nt_tr("Native and OpenType match"),
                    _nt_tr("All %d glyphs are present in @%s.") % (
                        row["native_count"], row["ot_class"]
                    ),
                    warning=False
                )
                self.ot_audit_glyph_table.setVisible(False)
            native_members = set(row["native_members"])
            ot_members = set(row["ot_members"])
            for name in sorted(native_members ^ ot_members,
                               key=lambda value: (value.casefold(), value)):
                glyph = _nt_new(QtGui.QTreeWidgetItem, self.ot_audit_glyph_table)
                _nt_ui(glyph, 'setText', 0, name)
                _nt_ui(glyph, 'setText', 1, _nt_tr("YES") if name in native_members else "--")
                _nt_ui(glyph, 'setText', 
                    2, _nt_tr("Missing in OT") if name in native_members else
                    _nt_tr("Only in OT")
                )
                if name in native_members:
                    glyph.setForeground(1, QtGui.QBrush(QtGui.QColor(SUCCESS_COLOR)))
                glyph.setForeground(2, QtGui.QBrush(QtGui.QColor(
                    M3_LIGHT["onTertiaryContainer"]
                )))

        def set_ot_audit_notice(self, title, description, warning=False):
            """Show a separate comparison result or manual-review warning."""
            surface = (M3_LIGHT["tertiaryContainer"] if warning else
                       M3_LIGHT["surfaceContainerLowest"])
            border = (M3_LIGHT["tertiaryFixedDim"] if warning else
                      SUCCESS_COLOR)
            ink = (M3_LIGHT["onTertiaryContainer"] if warning else
                   SUCCESS_COLOR)
            self.ot_audit_notice.setStyleSheet(
                "QFrame#otAuditReviewCard{background:%s;border:1px solid %s;"
                "border-radius:9px;}" % (surface, border)
            )
            self.ot_audit_notice_title.setStyleSheet(
                "background:transparent;border:0;color:%s;" % ink
            )
            _nt_ui(self.ot_audit_notice_title, 'setText', title)
            _nt_ui(self.ot_audit_notice_description, 'setText', description)
            self.ot_audit_notice.setVisible(True)

        def scan_native_tab(self):
            """Start a NEW read-only cycle after any verified Native Apply."""
            if self.native_write_failed or self.ot_write_failed:
                raise RuntimeError(
                    "A previous write could not be verified. DO NOT SAVE this "
                    "font; close it without saving before retrying."
                )
            backend, core = self.get_native_backend()
            if backend is None or core is None:
                _nt_ui(self.status_label, 'setText', _nt_tr("Native scan cancelled; font unchanged."))
                self.set_native_latest(_nt_tr("Scan cancelled; no font changes."))
                return
            # A new Native scan makes earlier OT comparison/selection stale.
            # Never leave an old proposal apparently ready after fresh data.
            self.ot_crosscheck_report = None
            self.ot_crosscheck_error = False
            self.ot_crosscheck_rows = {}
            self.ot_crosscheck_source_kern = None
            self.ot_crosscheck_native_snapshot = None
            self.reset_ot_sync_preview()
            self.ot_audit_to_sync.setEnabled(False)
            self.ot_audit_table.clear()
            self.ot_audit_glyph_table.clear()
            _nt_ui(self.ot_audit_summary, 'setText', 
                _nt_tr("Native data refreshed. Run 'Compare both sides' again "
                "to check OpenType.")
            )
            _nt_ui(self.native_metrics["ot_classes"], 'setText', "--")
            _nt_ui(self.native_metrics["differences"], 'setText', "--")
            self.native_snapshot = None
            self.update_native_language_counts()
            for button, label in self.native_language_buttons.values():
                button.setEnabled(False)
            self.native_preview = None
            self.native_checked_token = None
            self.native_check_issue = None
            self.native_check_button.setEnabled(False)
            self.native_apply_button.setEnabled(False)
            _nt_ui(self.native_apply_badge, 'setText', _nt_tr("CHECK FIRST"))
            _nt_ui(self.native_apply_note, 'setText', 
                _nt_tr("Select glyphs, check your selection, then confirm. "
                "You will save the font yourself.")
            )
            self.native_selected = set()
            self.native_entries = []
            self.native_rows = {}
            self.native_visible_counts = {}
            self.native_unicode_map = {}
            self.native_active_class = None
            self.native_updating = True
            try:
                self.native_class_table.clear()
                self.native_glyph_table.clear()
                # A previous Apply may have displayed a locked readback view.
                # Fresh Scan restores editable candidate columns and flags.
                _nt_ui(self.native_class_table, 'setHeaderLabels', 
                    [_nt_tr("Select"), "Class", _nt_tr("Side"), _nt_tr("Can add")]
                )
                _nt_ui(self.native_glyph_table, 'setHeaderLabels', 
                    [_nt_tr("Select"), _nt_tr("Glyph to add"), _nt_tr("Base & accents"), "Unicode", _nt_tr("Lang")]
                )
            finally:
                self.native_updating = False
            self.native_all_button.setEnabled(False)
            self.native_clear_button.setEnabled(False)
            self.native_export_button.setEnabled(False)
            _nt_ui(self.native_live_badge, 'setText', _nt_tr("SCANNING CLASSES"))
            self.set_native_latest(_nt_tr("Looking through the Native classes..."))
            snap = backend.scan_native(fontlab, core)
            self.native_snapshot = snap
            self.update_native_language_counts()
            try:
                scanned_font = fontlab.CurrentFont()
            except Exception:
                scanned_font = None
            self.native_unicode_map = read_glyph_codepoints(
                scanned_font,
                (name for names in snap["safe_all"].values() for name in names)
            )
            _nt_ui(self.native_metrics["glyphs"], 'setText', str(len(snap["available"])))
            _nt_ui(self.native_metrics["classes"], 'setText', str(len(snap["groups"])))
            self.native_updating = True
            try:
                for key in sorted(snap["safe_all"],
                                  key=lambda text: (text.casefold(), text)):
                    names = snap["safe_all"][key]
                    members, mode = snap["groups"][key]
                    row = _nt_new(QtGui.QTreeWidgetItem, self.native_class_table)
                    row.setFlags(row.flags() | QtCore.Qt.ItemIsUserCheckable)
                    row.setCheckState(0, QtCore.Qt.Unchecked)
                    _nt_ui(row, 'setText', 1, key)
                    _nt_ui(row, 'setText', 2, (
                        _nt_tr("Left") if mode == "KernLeft" else
                        _nt_tr("Right") if mode == "KernRight" else mode
                    ))
                    _nt_ui(row, 'setText', 3, "+" + str(len(names)))
                    self.install_row_pill(
                        self.native_class_table, row, 2,
                        "Left" if mode == "KernLeft" else
                        "Right" if mode == "KernRight" else mode,
                        "neutral"
                    )
                    self.install_row_pill(
                        self.native_class_table, row, 3,
                        "+" + str(len(names)), "accent"
                    )
                    _nt_ui(row, 'setToolTip', 1, _nt_tr("%d glyphs already in this class") % (
                        len(members)
                    ))
                    self.native_rows[key] = row
                    self.native_visible_counts[key] = len(names)
                    self.native_entries.extend((key, glyph) for glyph in names)
                first = next(iter(self.native_rows.values()), None)
                if first is not None:
                    self.native_class_table.setCurrentItem(first)
            finally:
                self.native_updating = False
            self.show_native_class(first)
            # A completed fresh Scan invalidates the previous selection and
            # unlocks only the new cycle. Keep cumulative native_applied=True
            # to accurately mark earlier in-memory changes as unsaved.
            self.native_cycle_applied = False
            self.native_write_result = None
            self.native_selection_locked = False
            self.native_class_table.setEnabled(True)
            self.native_glyph_table.setEnabled(True)
            self.native_filter.setEnabled(True)
            self.native_all_button.setEnabled(bool(self.native_entries))
            self.native_clear_button.setEnabled(bool(self.native_entries))
            self.native_export_button.setEnabled(True)
            self.set_native_selection_locked(False)
            self.native_diagnostics.setPlainText(
                _nt_tr("READ ONLY / %d available classes / %d memberships\n"
                "%d conflicts, %d scan issues.\n"
                "Select a class or glyph. Preview updates automatically.\n"
                "Run Check selection before adding. Font unchanged.")
                % (len(snap["safe_all"]), len(self.native_entries),
                   len(snap["blocked"]), len(snap["issues"]))
            )
            self.record_event("Kerning Studio","Native scan","Review" if snap["blocked"] or snap["issues"] else "Completed","%d proposed memberships" % len(self.native_entries),read_qt_value(self.native_diagnostics,"toPlainText",""))
            _nt_ui(self.native_live_badge, 'setText', _nt_tr("READY TO CHOOSE"))
            _nt_ui(self.status_label, 'setText', _nt_tr("Native scan complete; font unchanged."))
            self.set_native_latest(
                _nt_tr("Found %d classes with %d glyphs you can add. %s") % (
                    len(snap["safe_all"]), len(self.native_entries),
                    "Earlier changes are still not saved."
                    if self.native_applied else "Nothing was changed."
                )
            )
            self.update_kerning_tab_header(0)
            self.refresh_native_selection_count()
            self.filter_native_classes()
            self.refresh_context()

        def show_native_class(self, item):
            if self.native_updating or self.native_snapshot is None:
                return
            key = str(item.text(1)) if item is not None else ""
            if key not in self.native_snapshot["safe_all"]:
                key = None
            self.native_active_class = key
            self.render_native_glyphs()

        def set_native_language_tags(self, row, name):
            tag_map = self.native_snapshot.get('language_tags', {})
            tags = tuple(tag_map.get(name, tag_map.get(name.split('.',1)[0], ())))
            self.components.inline_language_tags(self.native_glyph_table, row, 1, name, tags, QtCore, QtGui, M3_LIGHT, self.ui_font_family)

        def render_native_glyphs(self):
            self.native_updating = True
            try:
                self.native_glyph_table.clear()
                key = self.native_active_class
                if key is None or self.native_snapshot is None:
                    _nt_ui(self.native_glyph_title, 'setText', 
                        _nt_tr("Glyphs to add  /  Choose a class")
                    )
                    return
                names = self.native_scope_names(key)
                checked = sum((key, name) in self.native_selected for name in names)
                _nt_ui(self.native_glyph_title, 'setText', 
                    _nt_tr("Class %s / %d glyphs to add / %d selected") %
                    (key, len(names), checked)
                )
                for glyph in names:
                    row = _nt_new(QtGui.QTreeWidgetItem, self.native_glyph_table)
                    row.setFlags(row.flags() | QtCore.Qt.ItemIsUserCheckable)
                    row.setCheckState(
                        0, QtCore.Qt.Checked if (key, glyph) in self.native_selected
                        else QtCore.Qt.Unchecked
                    )
                    _nt_ui(row, 'setText', 1, glyph)
                    row.setSizeHint(1, QtCore.QSize(0, 36))
                    codepoints = self.native_unicode_map.get(glyph, ())
                    _nt_ui(row, 'setText', 2, describe_unicode_components(codepoints))
                    _nt_ui(row, 'setText', 3, format_unicode_values(codepoints))
                    origin = self.native_snapshot["origin"].get(glyph, self.native_snapshot["origin"].get(
                        glyph.split(".", 1)[0], (None, "name")
                    ))[1]
                    try:
                        _nt_ui(row, 'setToolTip', 
                            1, (
                                _nt_tr("Unicode: %s\nComponents: %s\n%s") % (
                                    format_unicode_values(codepoints),
                                    describe_unicode_components(codepoints),
                                    "Unicode-backed proposal" if origin == "unicode"
                                    else "Ligature family proposal" if origin == "ligature"
                                    else "Name-only proposal / not authorized for Apply"
                                )
                            )
                        )
                    except Exception:
                        pass
                    self.set_native_language_tags(row, glyph)
            finally:
                self.native_updating = False

        def show_native_applied_summary(self, result):
            """Replace old checked proposals with non-editable verified results."""
            steps = result.get("steps_passed", ())
            count = sum(len(step["added"]) for step in steps)
            self.native_updating = True
            try:
                self.native_class_table.clear()
                self.native_glyph_table.clear()
                _nt_ui(self.native_class_table, 'setHeaderLabels', 
                    ["", "Class", _nt_tr("Side"), _nt_tr("Added")]
                )
                _nt_ui(self.native_glyph_table, 'setHeaderLabels', 
                    ["", _nt_tr("Added glyph"), "Class", "Unicode", _nt_tr("Lang")]
                )
                for step in steps:
                    key = step["class"]
                    mode = self.native_snapshot["groups"][key][1]
                    item = _nt_new(QtGui.QTreeWidgetItem, self.native_class_table)
                    self.set_verified_mark(item)
                    _nt_ui(item, 'setText', 1, key)
                    _nt_ui(item, 'setText', 2, (
                        _nt_tr("Left") if mode == "KernLeft" else
                        _nt_tr("Right") if mode == "KernRight" else mode
                    ))
                    _nt_ui(item, 'setText', 3, "+%d" % len(step["added"]))
                    self.install_row_pill(
                        self.native_class_table, item, 2,
                        "Left" if mode == "KernLeft" else
                        "Right" if mode == "KernRight" else mode,
                        "neutral"
                    )
                    self.install_row_pill(
                        self.native_class_table, item, 3,
                        "+%d" % len(step["added"]), "accent"
                    )
                    for name in step["added"]:
                        glyph = _nt_new(QtGui.QTreeWidgetItem, self.native_glyph_table)
                        self.set_verified_mark(glyph)
                        _nt_ui(glyph, 'setText', 1, name)
                        glyph.setSizeHint(1, QtCore.QSize(0, 36))
                        self.set_native_language_tags(glyph, name)
                        _nt_ui(glyph, 'setText', 2, key)
                        _nt_ui(glyph, 'setText', 3, format_unicode_values(
                            self.native_unicode_map.get(name, ())
                        ))
                _nt_ui(self.native_glyph_title, 'setText', 
                    _nt_tr("Added %d glyph%s to %d class%s - verified") % (
                        count, _nt_plural(count, 's'), len(steps),
                        _nt_plural(len(steps), 'es')
                    )
                )
            finally:
                self.native_updating = False

            _nt_ui(self.native_class_hint, 'setText', 
                _nt_tr("Verified additions. Start a fresh Scan to add more classes.")
            )
            _nt_ui(self.native_glyph_hint, 'setText', 
                _nt_tr("Read-only result. These glyphs were verified in FontLab.")
            )
            self.refresh_native_selection_count()

        def sync_native_class_checks(self):
            if self.native_snapshot is None:
                return
            self.native_updating = True
            try:
                for key, row in self.native_rows.items():
                    names = self.native_scope_names(key)
                    chosen = sum((key, name) in self.native_selected for name in names)
                    state = (QtCore.Qt.Checked if names and chosen == len(names)
                             else QtCore.Qt.Unchecked if not chosen
                             else QtCore.Qt.PartiallyChecked)
                    row.setCheckState(0, state)
            finally:
                self.native_updating = False

        def on_native_class_toggled(self, item, column):
            if (self.native_updating or self.native_selection_locked or
                    column != 0 or self.native_snapshot is None):
                return
            key = str(item.text(1))
            if key not in self.native_snapshot["safe_all"]:
                return
            state = item.checkState(0)
            if state == QtCore.Qt.PartiallyChecked:
                return
            pairs = {(key, glyph) for glyph in self.native_scope_names(key)}
            if state == QtCore.Qt.Checked:
                self.native_selected.update(pairs)
            else:
                self.native_selected.difference_update(pairs)
            self.sync_native_class_checks()
            self.render_native_glyphs()
            self.refresh_native_preview()
            self.set_native_latest(
                _nt_tr("Class %s / %s %d proposed glyphs. Font unchanged.") %
                (key, "selected" if state == QtCore.Qt.Checked else "cleared",
                 len(pairs))
            )

        def on_native_glyph_toggled(self, item, column):
            if (self.native_updating or self.native_selection_locked or
                    column != 0 or
                    self.native_active_class is None or self.native_snapshot is None):
                return
            key = self.native_active_class
            glyph = self.components.glyph_name_value(item, 1, QtCore)
            if glyph not in self.native_snapshot["safe_all"][key]:
                return
            if item.checkState(0) == QtCore.Qt.Checked:
                self.native_selected.add((key, glyph))
            else:
                self.native_selected.discard((key, glyph))
            self.sync_native_class_checks()
            # This is called from QTreeWidget.itemChanged. Re-rendering here
            # clears/deletes the emitting item while Qt is still dispatching
            # its checkbox change and can terminate the FontLab host process.
            # Keep the tree intact; only its selection count needs refreshing.
            names = self.native_scope_names(key)
            checked = sum((key, name) in self.native_selected for name in names)
            _nt_ui(self.native_glyph_title, 'setText', 
                _nt_tr("Class %s / %d glyphs to add / %d selected") %
                (key, len(names), checked)
            )
            self.refresh_native_preview()
            self.set_native_latest(
                _nt_tr("%s / %s / class %s. Font unchanged.") %
                (glyph, "selected" if (key, glyph) in self.native_selected
                 else "deselected", key)
            )

        def select_all_native(self, select):
            if self.native_snapshot is None or self.native_selection_locked:
                return
            if select:
                self.native_selected.update((key, glyph) for key in self.native_rows
                                            for glyph in self.native_scope_names(key))
            else:
                self.native_selected.clear()
            self.sync_native_class_checks()
            self.render_native_glyphs()
            self.refresh_native_preview()
            self.set_native_latest(
                _nt_tr("%s / %d memberships selected. Font unchanged.") %
                ("Select all" if select else "Clear all", len(self.native_selected))
            )

        def native_scope_names(self, key):
            if self.native_snapshot is None:
                return ()
            names = self.native_snapshot['safe_all'].get(key, ())
            if self.native_language == 'all':
                return names
            tags = self.native_snapshot.get('language_tags', {})
            return tuple(name for name in names if self.native_core.latin.tags_match_group(
                tags.get(name, tags.get(name.split('.', 1)[0], ())), self.native_language))

        def update_native_language_counts(self):
            snap = self.native_snapshot
            tags = snap.get('language_tags', {}) if snap else {}
            names = [name for group in snap['safe_all'].values() for name in group] if snap else []
            for code, (button, label) in self.native_language_buttons.items():
                count = sum(self.native_core.latin.tags_match_group(
                    tags.get(name, tags.get(name.split('.', 1)[0], ())), code) for name in names)
                text = '%s (%s)' % (label, count if snap is not None else '--')
                self.components.language_filter_button(button, text, QtGui, theme,
                                                       self.ui_font_family, M3_LIGHT)
                button.setChecked(code == self.native_language)

        def switch_native_language(self, code):
            if (self.native_snapshot is None or self.native_selection_locked or
                    self.native_cycle_applied or self.native_write_failed or self.ot_write_failed):
                return
            if code not in self.native_language_buttons:
                return
            self.native_language = code
            for key, (button, label) in self.native_language_buttons.items():
                button.setChecked(key == code)
            self.filter_native_classes()

        def filter_native_classes(self):
            if (self.native_snapshot is None or self.native_selection_locked or
                    self.native_cycle_applied or self.native_write_failed or self.ot_write_failed):
                return
            query = str(read_qt_value(self.native_filter, "text", "")).strip().casefold()
            first = None
            self.native_updating = True
            try:
                for key, row in self.native_rows.items():
                    names = self.native_scope_names(key)
                    if query.startswith('lang:'):
                        tag = query[5:].strip().upper()
                        tag_map = self.native_snapshot.get('language_tags', {})
                        visible = any(tag in tag_map.get(glyph, tag_map.get(glyph.split('.',1)[0], ()))
                                      for glyph in names)
                    else:
                        visible = (not query or query in key.casefold()
                                   or any(query in glyph.casefold() for glyph in names))
                    visible = bool(names) and visible
                    row.setHidden(not visible)
                    if self.native_visible_counts.get(key) != len(names):
                        _nt_ui(row, 'setText', 3, '+' + str(len(names)))
                        self.install_row_pill(self.native_class_table, row, 3,
                                              '+' + str(len(names)), 'accent')
                        self.native_visible_counts[key] = len(names)
                    if visible and first is None:
                        first = row
                current = self.native_rows.get(self.native_active_class)
                if current is None or bool(read_qt_value(current, "isHidden", False)):
                    current = first
                    if current is not None:
                        self.native_class_table.setCurrentItem(current)
            finally:
                self.native_updating = False
            self.sync_native_class_checks()
            self.show_native_class(current)

        def refresh_native_selection_count(self):
            count = len(self.native_selected)
            if self.native_cycle_applied:
                label = "%d added - locked" % count
            elif self.native_selection_locked:
                label = "%d checked - locked" % count
            else:
                label = "%d glyphs selected" % count
            _nt_ui(self.native_selection_label, 'setText', label)

        def dim_native_selection_workspace(self, dimmed):
            """Keep white list surfaces; mute disabled rows without compositing.

            A QGraphicsOpacityEffect on FontLab's embedded QTreeWidget caused
            old table contents to be painted over the next stacked tab.
            Disabled state stays enforced by setEnabled(False); theme colors
            provide the visual lock without an offscreen graphics effect.
            Native QTreeWidgetItem checkboxes remain untouched.
            """
            for table in (self.native_class_table, self.native_glyph_table):
                self.style_workflow_table(table, bool(dimmed))

        def set_native_selection_locked(self, locked):
            """Freeze checkbox selections after Check without changing font."""
            self.native_selection_locked = bool(locked)
            editable = bool(self.native_snapshot is not None and not locked and
                            not self.native_cycle_applied and
                            not self.native_write_failed and
                            not self.ot_write_failed)
            for widget in (self.native_class_table, self.native_glyph_table,
                           self.native_filter):
                widget.setEnabled(editable)
            for button, label in self.native_language_buttons.values():
                button.setEnabled(editable)
            self.dim_native_selection_workspace(
                bool(locked or self.native_cycle_applied or
                     self.native_write_failed or self.ot_write_failed)
            )
            self.native_all_button.setEnabled(editable and bool(self.native_entries))
            self.native_clear_button.setEnabled(editable and bool(self.native_entries))
            _nt_ui(self.native_class_hint, 'setText', 
                _nt_tr("Selection locked. Use Edit selection above to change it.")
                if locked else
                _nt_tr("Click a row to preview. Tick it to select all its glyphs.")
            )
            _nt_ui(self.native_glyph_hint, 'setText', 
                _nt_tr("Checked glyphs are locked until you choose Edit selection.")
                if locked else
                _nt_tr("Tick individual glyphs; switching classes preserves selections.")
            )
            self.refresh_native_selection_count()

        def unlock_native_selection(self):
            """Explicitly discard Check approval before allowing edits again."""
            if (not self.native_selection_locked or self.native_cycle_applied or
                    self.native_write_failed or self.ot_write_failed):
                return
            self.native_checked_token = None
            self.native_apply_button.setEnabled(False)
            _nt_ui(self.native_apply_badge, 'setText', _nt_tr("CHECK FIRST"))
            self.set_native_selection_locked(False)
            self.refresh_native_preview()
            self.set_native_latest(
                _nt_tr("Selection unlocked. Review your glyphs and run Check again.")
            )

        def refresh_native_preview(self):
            self.native_check_issue = None
            self.native_preview = None
            self.native_checked_token = None
            self.native_apply_button.setEnabled(False)
            self.native_check_button.setEnabled(False)
            _nt_ui(self.native_apply_button, 'setText', _nt_tr("Add selected glyphs..."))
            _nt_ui(self.native_apply_badge, 'setText', _nt_tr("CHECK FIRST"))
            self.refresh_native_selection_count()
            snap = self.native_snapshot
            if snap is None:
                return
            if not self.native_selected:
                _nt_ui(self.native_live_badge, 'setText', _nt_tr("NOTHING SELECTED"))
                _nt_ui(self.native_apply_note, 'setText', 
                    _nt_tr("Select one or more glyphs, then click Check selection.")
                )
                self.native_diagnostics.setPlainText(
                    _nt_tr("READ ONLY / no proposed glyphs selected.\n"
                    "Tick a class or individual glyph. V3 font unchanged.")
                )
                self.set_native_latest(_nt_tr("No glyphs selected. Font unchanged."))
                return
            preview = self.native_backend.selected_preview(
                self.native_core, snap, frozenset(self.native_selected)
            )
            self.native_preview = preview
            self.native_check_button.setEnabled(
                not (self.native_cycle_applied or self.native_write_failed or
                     self.ot_write_failed)
            )
            _nt_ui(self.native_apply_note, 'setText', 
                _nt_tr("%d glyphs selected. Check this selection before adding "
                "anything to the font.") % preview["count"]
            )
            lines = [
                "PROPOSED CHANGES / NOT YET APPLIED",
                "Selected: %d classes / %d memberships" %
                (len(preview["selected"]), preview["count"]), "",
            ]
            for key, names in sorted(preview["selected"].items()):
                lines.append("%s  |  +%d  |  %s" %
                             (key, len(names), ", ".join(names)))
            if snap["blocked"] or preview["issues"] or preview["name_only"]:
                lines.append("")
                lines.append("REVIEW: excluded proposals / scan issues / name-only proposals")
                if snap["blocked"]:
                    lines.append("Conflicting proposals excluded: %d" % len(snap["blocked"]))
                if preview["issues"]:
                    lines.extend(preview["issues"][:8])
                if preview["name_only"]:
                    lines.append("Name-only: " + ", ".join(preview["name_only"]))
            lines.extend(["", "Run Check selection before adding.",
                          "Font unchanged. No automatic writes or saves."])
            self.native_diagnostics.setPlainText("\n".join(lines))
            _nt_ui(self.native_live_badge, 'setText', 
                _nt_tr("%d GLYPHS SELECTED") % preview["count"]
            )
            _nt_ui(self.status_label, 'setText', 
                _nt_tr("Selection ready. Check it before adding.")
            )
            self.set_native_latest(
                _nt_tr("%d glyphs selected across %d classes. Nothing changed yet.") %
                (preview["count"], len(preview["selected"]))
            )

        def native_live_safety_check(self):
            """Reuse the verified V2 fail-closed preflight; never write here."""
            if (self.native_snapshot is None or self.native_preview is None or
                    self.native_cycle_applied or self.native_write_failed or
                    self.ot_write_failed):
                return None, ["Scan Native classes and select glyphs first."]
            snap = self.native_snapshot
            major, unused_paths = self.native_backend.detect_major(fontlab, QtCore)
            font_name = ntpath.basename(snap["font_path"])
            if not snap["font_path"] or not os.path.isfile(snap["font_path"]):
                return None, [
                    "Save the font on disk before adding glyphs."
                ]
            return self.native_backend.fresh_preflight(
                fontlab, self.native_core, snap, self.native_preview,
                major, font_name, snap["master"], True
            )

        def check_native_write_plan(self):
            """Manual check only; enable the action for THIS exact plan."""
            self.native_checked_token = None
            self.native_apply_button.setEnabled(False)
            live, blockers = self.native_live_safety_check()
            if blockers:
                self.set_native_selection_locked(False)
                # Snapshot issues are only summarized here; full technical
                # details stay in Report. Never interpret this as permission
                # to ignore the backend's global safety blockers.
                first_issue = next(
                    (str(issue) for issue in
                     (self.native_preview or {}).get("issues", ())
                     if str(issue).startswith("Missing glyphs in class ")),
                    None
                )
                self.native_check_issue = (
                    first_issue if first_issue is not None else
                    str(blockers[0])
                )[:320]
                reason = "; ".join(str(issue) for issue in blockers[:3])
                _nt_ui(self.native_apply_badge, 'setText', _nt_tr("NEEDS ATTENTION"))
                _nt_ui(self.native_apply_note, 'setText', 
                    "Cannot add yet: " + reason
                )
                self.native_diagnostics.setPlainText(
                    "NATIVE CHECK / NO FONT CHANGES\n\n" +
                    "\n".join(str(issue) for issue in blockers)
                )
                self.set_native_latest(
                    "Checks need attention. No font changes. " + reason
                )
                _nt_ui(self.status_label, 'setText', 
                    _nt_tr("Native check found an issue. Nothing was added.")
                )
                self.refresh_kerning_guidance()
                return False
            if live is None:
                raise RuntimeError("Native check returned no live font snapshot.")
            self.native_check_issue = None
            self.native_checked_token = self.native_preview["token"]
            self.native_apply_button.setEnabled(True)
            self.set_native_selection_locked(True)
            _nt_ui(self.native_apply_button, 'setText', 
                _nt_tr("Add %d glyph%s...") % (
                    self.native_preview["count"],
                    _nt_plural(self.native_preview["count"], 's')
                )
            )
            _nt_ui(self.native_apply_badge, 'setText', _nt_tr("READY TO CONFIRM"))
            _nt_ui(self.native_live_badge, 'setText', _nt_tr("SELECTION LOCKED / CHECK PASSED"))
            _nt_ui(self.native_apply_note, 'setText', 
                _nt_tr("%d glyphs ready. You can now confirm the changes "
                "to your font.") % self.native_preview["count"]
            )
            self.set_native_latest(
                _nt_tr("Checks passed. You can confirm adding to your font.")
            )
            _nt_ui(self.status_label, 'setText', 
                _nt_tr("Native check passed. The font has not changed yet.")
            )
            return True

        def safe_native_writer(self):
            """Treat an unexpected exception after a write as DO NOT SAVE."""
            self.native_write_attempted = False
            try:
                self.run_native_guarded_apply()
            except Exception as exc:
                trace = traceback.format_exc()
                print("NGHIATYPE V3 NATIVE GUARDED APPLY ERROR:\n" + trace)
                self.record_event("Kerning Studio","Native apply","Review",str(exc),trace)
                self.native_checked_token = None
                self.native_apply_button.setEnabled(False)
                if self.native_write_attempted:
                    self.native_applied = True
                    self.native_cycle_applied = True
                    self.native_write_failed = True
                    _nt_ui(self.native_apply_badge, 'setText', _nt_tr("DO NOT SAVE"))
                    self.native_check_button.setEnabled(False)
                    self.native_class_table.setEnabled(False)
                    self.native_glyph_table.setEnabled(False)
                    self.native_all_button.setEnabled(False)
                    self.native_clear_button.setEnabled(False)
                    self.native_filter.setEnabled(False)
                    for button, label in self.native_language_buttons.values():
                        button.setEnabled(False)
                    self.native_scan_button.setEnabled(False)
                    self.ot_crosscheck_report = None
                    self.reset_ot_sync_preview()
                    message = (
                        "Could not verify the Native changes. DO NOT SAVE "
                        "this font; close it without saving."
                    )
                else:
                    self.set_native_selection_locked(False)
                    _nt_ui(self.native_apply_badge, 'setText', _nt_tr("NEEDS ATTENTION"))
                    message = (
                        "Native Apply stopped before writing. Review the "
                        "error and check the selection again."
                    )
                _nt_ui(self.native_apply_note, 'setText', message)
                self.native_diagnostics.setPlainText(trace[-4000:])
                self.native_report_expanded = True
                self.native_preview_body.setVisible(True)
                self.native_diagnostics.setVisible(True)
                _nt_ui(self.native_report_button, 'setText', _nt_tr("Report"))
                self.set_native_latest(message)
                _nt_ui(self.status_label, 'setText', message)

        def run_native_guarded_apply(self):
            """Explicit FL8 guarded Native write using verified V2 backend."""
            preview = self.native_preview
            snap = self.native_snapshot
            if (preview is None or snap is None or self.native_cycle_applied or
                    self.native_write_failed or self.ot_write_failed or
                    self.native_checked_token != preview["token"] or
                    frozenset(self.native_selected) != preview["pairs"]):
                raise RuntimeError("Check this exact Native selection again first.")
            live, blockers = self.native_live_safety_check()
            if blockers:
                self.native_checked_token = None
                self.native_apply_button.setEnabled(False)
                self.set_native_selection_locked(False)
                _nt_ui(self.native_apply_note, 'setText', 
                    _nt_tr("Something changed since the last check. Check again. ") +
                    "; ".join(str(issue) for issue in blockers[:2])
                )
                return

            font_name = ntpath.basename(snap["font_path"])
            classes = sorted(preview["selected"], key=str.casefold)
            shown = ", ".join(classes[:6])
            if len(classes) > 6:
                shown += _nt_tr(" (+%d more)") % (len(classes) - 6)
            accepted = self.confirm_glyph_additions(
                _nt_tr("Add %d glyph%s to Native classes?") % (
                    preview["count"],
                    _nt_plural(preview["count"], 's')
                ),
                [
                    "Font: %s  \u00b7  Master: %s" % (font_name, snap["master"]),
                    _nt_tr("%d glyph%s will be added to %d existing class%s: %s.") % (
                        preview["count"],
                        _nt_plural(preview["count"], 's'),
                        len(classes), _nt_plural(len(classes), 'es'),
                        shown
                    ),
                    _nt_tr("Only these class members will change in the open font. "
                    "Nothing will be saved or compiled automatically.")
                ],
                preview["count"],
                _nt_tr("I have a backup of the font.")
            )
            if not accepted:
                _nt_ui(self.status_label, 'setText', _nt_tr("Add cancelled. Nothing changed."))
                return
            # The active font can change while a modal dialog is open.
            live, blockers = self.native_live_safety_check()
            if blockers:
                self.native_checked_token = None
                self.native_apply_button.setEnabled(False)
                self.set_native_selection_locked(False)
                _nt_ui(self.native_apply_note, 'setText', 
                    _nt_tr("Font data changed before adding. Check again.")
                )
                return
            if (self.native_preview is not preview or
                    self.native_checked_token != preview["token"] or
                    frozenset(self.native_selected) != preview["pairs"]):
                self.native_checked_token = None
                self.native_apply_button.setEnabled(False)
                self.set_native_selection_locked(False)
                _nt_ui(self.native_apply_note, 'setText', 
                    _nt_tr("The selection changed during confirmation. Check again.")
                )
                return

            self.native_apply_button.setEnabled(False)
            self.native_check_button.setEnabled(False)
            self.native_write_attempted = True
            record = {"write_attempted": False}
            result = self.native_backend.stepwise_native_apply(
                fontlab, self.native_core, live, preview, record
            )
            self.native_write_result = result
            self.native_checked_token = None
            self.native_applied = True
            self.native_cycle_applied = True
            self.native_write_failed = not bool(result["ok"])
            self.native_class_table.setEnabled(False)
            self.native_glyph_table.setEnabled(False)
            self.native_all_button.setEnabled(False)
            self.native_clear_button.setEnabled(False)
            self.native_filter.setEnabled(False)
            for button, label in self.native_language_buttons.values():
                button.setEnabled(False)
            # Keep the just-verified readback visible until a deliberate Scan.
            # A successful write must not permanently disable future cycles.
            self.update_kerning_tab_header(0)
            self.ot_crosscheck_report = None
            self.ot_crosscheck_rows = {}
            self.ot_audit_table.clear()
            self.ot_audit_glyph_table.clear()
            _nt_ui(self.native_metrics["ot_classes"], 'setText', "--")
            _nt_ui(self.native_metrics["differences"], 'setText', "--")
            _nt_ui(self.ot_audit_summary, 'setText', 
                _nt_tr("Native classes updated and verified in memory. Go to "
                "Cross-check to compare with OpenType. Save manually later.")
            )
            self.reset_ot_sync_preview()

            if result["ok"]:
                self.show_native_applied_summary(result)
                lines = [
                    "NATIVE WRITE / RESULT VERIFIED / NOT SAVED",
                    "%d glyphs added to %d Native classes" % (
                        preview["count"], len(result["steps_passed"])), "",
                ]
                for step in result["steps_passed"]:
                    lines.append("%s  +%d  %s" % (
                        step["class"], len(step["added"]),
                        ", ".join(step["added"])
                    ))
                lines.extend(["", "Other Native classes and pair values: unchanged.",
                              "Continue to Cross-check. Save FONT manually."])
                self.native_diagnostics.setPlainText("\n".join(lines))
                _nt_ui(self.native_live_badge, 'setText', 
                    _nt_tr("%d GLYPHS ADDED") % preview["count"]
                )
                _nt_ui(self.native_apply_badge, 'setText', _nt_tr("ADDED - NOT SAVED"))
                label = (
                    _nt_tr("Added %d glyph%s to %d class%s. "
                    "Verified in FontLab, not saved yet.") % (
                        preview["count"],
                        _nt_plural(preview["count"], 's'),
                        len(result["steps_passed"]),
                        _nt_plural(len(result["steps_passed"]), 'es')
                    )
                )
            else:
                _nt_ui(self.native_apply_badge, 'setText', _nt_tr("DO NOT SAVE"))
                self.native_diagnostics.setPlainText(
                    "NATIVE WRITE / COULD NOT VERIFY / POSSIBLE PARTIAL CHANGES\n"
                    "DO NOT SAVE. CLOSE FONT WITHOUT SAVING.\n\n" +
                    result.get("error", "Unknown readback error")
                )
                label = (
                    "Native change could not be verified. DO NOT SAVE; "
                    "close this font without saving."
                )
            _nt_ui(self.native_apply_note, 'setText', label)
            # Leave the diagnostics available, without forcing a verbose
            # technical report into the workspace after a successful write.
            self.native_report_expanded = not bool(result["ok"])
            self.native_preview_body.setVisible(self.native_report_expanded)
            self.native_diagnostics.setVisible(self.native_report_expanded)
            _nt_ui(self.native_report_button, 'setText', _nt_tr("Report"))
            self.set_native_latest(label)
            _nt_ui(self.status_label, 'setText', "" if result["ok"] else label)
            self.record_event("Kerning Studio","Native apply","Verified" if result["ok"] else "Review",label,read_qt_value(self.native_diagnostics,"toPlainText",""))

        def export_native_report(self):
            if self.native_snapshot is None or self.native_backend is None:
                raise RuntimeError("Scan native classes first.")
            data = self.native_backend.report_data(
                self.native_snapshot, self.native_preview,
                detect_fontlab_major(fontlab, QtCore), self.native_write_result
            )
            selected = QtGui.QFileDialog.getSaveFileName(
                self, _nt_tr("Export V3 native preview JSON"),
                "NghiaType_V3_Native_Preview.json", "JSON (*.json)"
            )
            if isinstance(selected, (tuple, list)):
                selected = selected[0]
            path = str(selected or "").strip()
            if not path:
                return
            if not path.lower().endswith(".json"):
                path += ".json"
            with open(path, "x", encoding="utf-8") as output:
                json.dump(data, output, indent=2, sort_keys=True, ensure_ascii=True)
                output.write("\n")
            _nt_ui(self.status_label, 'setText', _nt_tr("Preview JSON exported; font unchanged."))
            self.set_native_latest(_nt_tr("Preview JSON exported. Font unchanged."))

        def closeEvent(self, event):
            timer = getattr(self, '_variable_context_timer', None)
            if timer is not None:
                timer.stop()
            cache = sys.__dict__.setdefault(WINDOW_CACHE_KEY, {})
            if cache.get("window") is self:
                cache.pop("window", None)
            QtGui.QDialog.closeEvent(self, event)

    cache = sys.__dict__.setdefault(WINDOW_CACHE_KEY, {})
    previous = cache.pop("window", None)
    if previous is not None:
        try:
            previous.close()
        except Exception:
            pass
    try:
        parent = fontlab.MainWindow()
    except Exception:
        parent = None
    window = ToolsShell(parent)
    cache["window"] = window
    window.show()
    window.raise_()
    return window


def main():
    try:
        import fontlab
        from PythonQt import QtCore, QtGui
        if not resolve_project_root(QtGui):
            return None
        return start_gui(fontlab, QtCore, QtGui)
    except Exception:
        print("NghiaType Tools V3 shell startup failure:")
        print(traceback.format_exc())
        return None


if __name__ == "__main__":
    main()
