# -*- coding: utf-8 -*-
"""In-place palette refresh for the Studio only. Never rebuild or scan a font."""
import re
import json

_HEX = re.compile(r'#[0-9A-Fa-f]{6}(?![0-9A-Fa-f])')
# Prefer the original visible role when identical colors share a value.
_PRIORITY = ('primary', 'primaryContainer', 'secondaryContainer', 'errorContainer',
             'tertiaryContainer', 'background', 'onSurface', 'surfaceContainerLowest')


def read(obj, attr, default=None):
    try:
        value = getattr(obj, attr, default)
        return value() if callable(value) else value
    except Exception:
        return default


def replacement_map(source, target, legacy=None):
    result = {}
    for key in _PRIORITY + tuple(source):
        if key in source and key in target:
            result.setdefault(source[key].upper(), target[key])
    for color, role in (legacy or {}).items():
        if role in target:
            result.setdefault(color.upper(), target[role])
    return result


def recolor(text, source, target, legacy=None):
    if source == target:
        return text
    mapping = replacement_map(source, target, legacy)
    return _HEX.sub(lambda m: mapping.get(m.group().upper(), m.group()), text)


def is_type(obj, QtGui, name):
    try:
        if obj.inherits(name):
            return True
    except Exception:
        pass
    try:
        return isinstance(obj, getattr(QtGui, name))
    except Exception:
        return False


def descendants(root):
    """Qt object traversal works with PythonQt's property/method getters."""
    todo = [root]
    while todo:
        obj = todo.pop()
        yield obj
        todo.extend(read(obj, 'children', []) or [])


class LiveTheme:
    def __init__(self, QtCore, QtGui, palettes, name, legacy=None):
        self.Q = QtGui
        self.QtCore = QtCore
        self.T = QtCore.Qt
        self.palettes = palettes
        self.name = name
        self.legacy = legacy or {}
        self.icons = {}
        self.converted = {}
        self._maps = {}
        self._recolored = {}

    def _map(self, old, new):
        key = (old, new)
        if key not in self._maps:
            self._maps[key] = replacement_map(self.palettes[old], self.palettes[new],
                                              self.legacy if old == "Tropical" else None)
        return self._maps[key]

    def _recolor(self, text, old, new):
        if old == new:
            return text
        key = (old, new, text)
        if key not in self._recolored:
            mapping = self._map(old, new)
            self._recolored[key] = _HEX.sub(
                lambda m: mapping.get(m.group().upper(), m.group()), text)
        return self._recolored[key]

    def remember_icon(self, icon, factory, color=None):
        key = read(icon, 'cacheKey')
        if key is not None and not read(icon, 'isNull', True):
            self.icons[key] = (self.name, color, factory)
        return icon

    def remember_label(self, widget, family, code, color, size, fallback):
        try:
            widget.setProperty('ntLiveLabelIcon', json.dumps([self.name, family, code, color, size, fallback]))
        except Exception:
            pass

    def _icon(self, icon):
        key = read(icon, 'cacheKey')
        if key not in self.icons:
            return None
        if key not in self.converted:
            origin, color, factory = self.icons[key]
            if origin == self.name:
                return None
            if color is not None:
                color = self._recolor(color, origin, self.name)
            self.converted[key] = factory(color)
        candidate = self.converted[key]
        return candidate if not read(candidate, 'isNull', True) else None

    def _style(self, widget, old, new):
        if not callable(getattr(widget, 'setStyleSheet', None)):
            return
        # Swatches represent all six palettes, not the active workspace color.
        if widget.property('ntLiveThemeSwatch'):
            return
        current = str(read(widget, 'styleSheet', '') or '')
        if not current or not _HEX.search(current):
            return
        # Preserve the original source for repeated switches through palettes
        # with equal-valued roles. A later workflow style change replaces it.
        previous = widget.property('ntLiveThemeRendered')
        origin = str(widget.property('ntLiveThemeOrigin') or '')
        if previous == current and origin in self.palettes:
            base = str(widget.property('ntLiveThemeSource') or current)
        else:
            base, origin = current, old
            widget.setProperty('ntLiveThemeOrigin', origin)
            widget.setProperty('ntLiveThemeSource', base)
        result = self._recolor(base, origin, new)
        if previous != result:
            widget.setProperty('ntLiveThemeRendered', result)
        if current != result:
            widget.setStyleSheet(result)

    def _color(self, color, mapping):
        if color is None or not read(color, 'isValid', False):
            return None
        name = str(read(color, 'name', '')).upper()
        new = mapping.get(name)
        if not new or new.upper() == name:
            return None
        result = self.Q.QColor(new)
        result.setAlpha(int(read(color, 'alpha', 255)))
        return result

    def _brush(self, brush, mapping):
        if brush is None or read(brush, 'style') != self.T.SolidPattern:
            return None
        color = self._color(read(brush, 'color'), mapping)
        if color is None:
            return None
        result = self.Q.QBrush(brush)
        result.setColor(color)
        return result

    def _item(self, item, columns, mapping):
        if item is None:
            return
        for args in columns:
            brush = self._brush(item.foreground(*args), mapping)
            if brush is not None:
                item.setForeground(*args, brush)
            icon = self._icon(item.icon(*args))
            if icon is not None:
                item.setIcon(*args, icon)

    def _view(self, widget, mapping):
        Q = self.Q
        tree = is_type(widget, Q, "QTreeWidget")
        table = is_type(widget, Q, "QTableWidget")
        listing = is_type(widget, Q, "QListWidget")
        if not (tree or table or listing):
            return
        # itemChanged handlers drive Scan/Apply state; theme changes must not
        # invoke them. The model still emits ordinary painting updates.
        blocked = widget.blockSignals(True)
        try:
            if tree:
                cols = [(i,) for i in range(int(read(widget, 'columnCount', 0)))]
                pending = [widget.topLevelItem(i) for i in range(int(read(widget, 'topLevelItemCount', 0)))]
                while pending:
                    item = pending.pop()
                    self._item(item, cols, mapping)
                    pending.extend(item.child(i) for i in range(int(read(item, 'childCount', 0))))
            elif table:
                for row in range(int(read(widget, 'rowCount', 0))):
                    for col in range(int(read(widget, 'columnCount', 0))):
                        self._item(widget.item(row, col), [()], mapping)
            else:
                for i in range(int(read(widget, 'count', 0))):
                    self._item(widget.item(i), [()], mapping)
        finally:
            widget.blockSignals(blocked)

    def _scene(self, widget, mapping):
        scene = read(widget, 'scene')
        if scene is None:
            return
        for item in read(scene, 'items', []) or []:
            if callable(getattr(item, 'setBrush', None)):
                brush = self._brush(read(item, 'brush'), mapping)
                if brush is not None:
                    item.setBrush(brush)
            if callable(getattr(item, 'setDefaultTextColor', None)):
                color = self._color(read(item, 'defaultTextColor'), mapping)
                if color is not None:
                    item.setDefaultTextColor(color)

    def refresh(self, root, old, new, components):
        self.name = new
        self.converted = {}
        self._recolored.clear()
        mapping = self._map(old, new)
        # Read descendants before repolishing; Qt may add private children.
        widgets = [w for w in descendants(root) if is_type(w, self.Q, "QWidget")]
        warnings = []
        for widget in widgets:
            try:
                if widget is not root:
                    self._style(widget, old, new)
                if is_type(widget, self.Q, "QAbstractButton"):
                    icon = self._icon(read(widget, 'icon'))
                    if icon is not None:
                        widget.setIcon(icon)
                if is_type(widget, self.Q, "QLabel"):
                    meta = widget.property('ntLiveLabelIcon')
                    if meta:
                        origin, family, code, color, size, fallback = json.loads(str(meta))
                        color = self._recolor(color, origin, new)
                        components.label_icon(widget, self.QtCore, self.Q, family, code, color, size, fallback)
                    # OpenType's elided label paints its own foreground.
                    ink = getattr(widget, 'ink', None)
                    if isinstance(ink, str):
                        widget.ink = self._recolor(ink, old, new)
                self._view(widget, mapping)
                if is_type(widget, self.Q, "QGraphicsView"):
                    self._scene(widget, mapping)
                widget.update()
            except Exception as exc:
                warnings.append('%s: %s' % (read(widget, 'objectName', ''), exc))
        self._recolored.clear()
        return warnings
