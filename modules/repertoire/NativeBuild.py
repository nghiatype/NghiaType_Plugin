# -*- coding: utf-8 -*-
"""Direct FontLab 8 glyph builder. No dialog, clipboard, or font save.
Native calls must be verified in the installed FontLab runtime.
"""
import math
import json
import os
import re
import unicodedata as ud

# Fallback from the project's supplied standard.nam (preferred >, then unique bare name).
with open(os.path.join(os.path.dirname(__file__), 'NativeNames.json'), encoding='utf-8') as _f:
    NATIVE_NAMES = json.load(_f)

# Explicit unencoded Vietnamese stacked marks; mirrors Resources/Encoding/NghiaType.enc.
STACKED_RECIPES = {base + separator + tone + suffix: (base, tone, bool(suffix))
                   for base in ('circumflexcomb', 'brevecomb')
                   for tone in ('gravecomb', 'acutecomb', 'tildecomb', 'hookabovecomb')
                   for suffix in ('', '.case')
                   for separator in ('', '_')}

FLAG_HUES = {'Pink': 330, 'Orange': 34, 'Green': 120,
             'Cyan': 185, 'Purple': 260, 'Blue': 218}

def flag_hint(code, script):
    if code in ('VI', 'NT_STACKED_MARKS'): return 'Pink'
    if script == 'Greek': return 'Blue'
    if script == 'Cyrillic': return 'Purple'
    if code == 'TR': return 'Cyan'
    if code in ('PL', 'CS', 'SK', 'HU', 'RO', 'HR', 'SL', 'LT', 'LV', 'ET'): return 'Green'
    return 'Orange'


def _name(g, read):
    return str(read(g, 'name', '') or '')


def _lookup(g, read):
    return g if g is not None and not read(g, 'isNull', False) and _name(g, read) else None

def _codes(font, name, read):
    raw = read(font[name], 'unicodes', None)
    if raw is None: raise RuntimeError('Unicode readback unavailable')
    return set(raw)

def _art(layer, read):
    """Never interpret an unreadable shape collection as an empty layer."""
    shapes = read(layer, 'shapes', None)
    counts = [read(layer, k, None) for k in ('shapesCount', 'componentsCount')]
    if shapes is not None:
        return bool(len(shapes) or any(isinstance(n, int) and n > 0 for n in counts))
    if all(isinstance(n, int) and n >= 0 for n in counts):
        return any(counts)
    raise RuntimeError('Cannot read artwork')


def _width(ly, read):
    v = float(read(ly, 'advanceWidth', None))
    if not math.isfinite(v): raise RuntimeError('Invalid advance width')
    return v


def _update(obj):
    fn = getattr(obj, 'update', None)
    if callable(fn): fn()


def _positive_width(pkg, fl, master, cp, read, engine):
    # Per-master base metrics, then space, then half an em. No guessed 1000 UPM.
    candidates = []
    if cp is not None:
        parts = ud.normalize('NFD', chr(cp))
        if len(parts) > 1:
            base = pkg.findUnicode(ord(parts[0]))
            if base is not None: candidates.append(base)
    space = pkg.findUnicode(0x20)
    if space is not None: candidates.append(space)
    for g in candidates:
        ly = engine.layer(g, master)
        if ly is not None:
            try:
                w = _width(ly, read)
                if w > 0: return w
            except Exception: pass
    upm = read(pkg, 'upm', None)
    if not isinstance(upm, (int, float)) or not math.isfinite(upm) or upm <= 0:
        upm = read(fl.FontMetrics(pkg, master), 'upm', None)
    if not isinstance(upm, (int, float)) or not math.isfinite(upm) or upm <= 0:
        raise RuntimeError('Cannot read UPM for blank width')
    return round(upm / 2)


def _category(cp):
    return ud.category(chr(cp)) if cp is not None else ''


def _build_order(row):
    name, cp = row
    cat = _category(cp)
    nfd = ud.normalize('NFD', chr(cp)) if cp is not None else ''
    # Base/mark first; then canonical compounds, then remaining compounds.
    return (1 if len(nfd) > 1 else 0, len(nfd), 0 if cat in ('Mn', 'Me') else 1, name)


def _native_name(fl, name, cp, read):
    # Preserve explicit friendly names. A native symbol may expose the preferred
    # name for production-name fallbacks; its behavior is build-dependent.
    if cp is not None and re.fullmatch(r'(?:uni[0-9A-Fa-f]{4}|u[0-9A-Fa-f]{4,6})', name):
        try:
            symbol = fl.fgSymbol(cp)
            candidate = _name(symbol, read)
            if candidate and candidate != name and not re.fullmatch(r'(?:uni[0-9A-Fa-f]{4}|u[0-9A-Fa-f]{4,6})', candidate) and re.fullmatch(r'[A-Za-z_.][A-Za-z0-9_.-]*', candidate):
                return candidate
        except Exception: pass
        return NATIVE_NAMES.get(str(cp), name)
    return name


def _layer(engine, glyph, master, read):
    found = engine.layer(glyph, master)
    if found is not None: return found
    # findLayerCreate is already used by the tested FL8 Glyph Studio writer.
    if any(_name(l, read) == master for l in (read(glyph, 'layers', ()) or ())):
        raise RuntimeError('Ambiguous/non-master layer with this name')
    glyph.findLayerCreate(master)
    found = engine.layer(glyph, master)
    if found is None: raise RuntimeError('Master layer not registered')
    return found


def _spacing_recipe(fl, pkg, name, master, ly, read):
    recipe = str(read(ly, 'recipe', '') or '')
    if not recipe: return False
    try:
        result = pkg.generateGlyph(name, master, fl.FontMetrics(pkg, master), False)
        return result is not None and len(result) == 2 and float(result[1]) > 0 and _width(ly, read) > 0
    except Exception: return False


def _nonspacing_mark(name, cp):
    # Do not force zero width on Unicode spacing combining marks (Mc).
    return _category(cp) in ('Mn', 'Me') or (cp is None and (name.endswith('comb') or name in STACKED_RECIPES))


def _zero_auto_width(ly, read, engine):
    """Override generated width without replacing the native component recipe."""
    if not read(ly, 'autoLayer', False):
        raise RuntimeError('Expected AutoLayer for combining mark')
    recipe = str(read(ly, 'recipe', '') or '')
    refs = engine.refs(ly)
    if refs is None:
        raise RuntimeError('Combining component readback unavailable')
    failures = []
    for expression in ('=0', '0+0'):
        try:
            ly.metricsWidth = expression
            _update(ly)
            if not read(ly, 'autoLayer', False) or engine.refs(ly) != refs or str(read(ly, 'recipe', '') or '') != recipe:
                raise RuntimeError('AutoLayer recipe or components changed')
            if _width(ly, read) == 0:
                return
            failures.append('%s -> %s' % (expression, _width(ly, read)))
        except Exception as exc:
            failures.append('%s: %s' % (expression, exc))
            # Never try another edit if the component link or recipe changed.
            if not read(ly, 'autoLayer', False) or engine.refs(ly) != refs or str(read(ly, 'recipe', '') or '') != recipe:
                raise RuntimeError('Combining AutoLayer changed while setting width') from exc
    raise RuntimeError('Combining zero-width override failed: ' + '; '.join(failures))


def _ink_center(ly, read):
    box = read(ly, 'inkBox', None)
    x, w = float(read(box, 'x', None)), float(read(box, 'width', None))
    if not math.isfinite(x) or not math.isfinite(w) or w <= 0:
        raise RuntimeError('Combining ink bounds unavailable')
    return x + w / 2.0


def _center_auto_mark(ly, read, engine):
    # Documented FontLab extended recipe: center the single component at
    # x=0 and set zero advance. Do not mix ^ metrics with expression overrides.
    # Only for newly generated single-component marks; stacked marks keep
    # their original positioning/recipe.
    refs = engine.refs(ly)
    if not refs or len(refs) != 1 or not re.fullmatch(r'[A-Za-z_.][A-Za-z0-9_.-]*', refs[0]):
        _zero_auto_width(ly, read, engine)
        return False, None
    original = str(read(ly, 'recipe', '') or '')
    original_metrics = str(read(ly, 'metricsWidth', '') or '')
    recipe = '= %s@center, ^ 0' % refs[0]
    try:
        if original_metrics: ly.metricsWidth = ''
        ly.recipe = recipe
        ly.buildAuto(); _update(ly)
        if not read(ly, 'autoLayer', False) or engine.refs(ly) != refs or not _art(ly, read):
            raise RuntimeError('Centered recipe did not retain component')
        if _width(ly, read) != 0 or abs(_ink_center(ly, read)) > 0.5:
            raise RuntimeError('Centered recipe readback mismatch: width=%s centerX=%s' % (_width(ly, read), _ink_center(ly, read)))
        return True, None
    except Exception as exc:
        # Restore the original working AutoLayer, not a detached component.
        ly.recipe = original; ly.buildAuto(); _update(ly)
        if not read(ly, 'autoLayer', False) or engine.refs(ly) != refs or not _art(ly, read):
            raise RuntimeError('Could not restore original combining recipe') from exc
        _zero_auto_width(ly, read, engine)
        return False, str(exc)


def _blank(fl, pkg, name, cp, master, ly, read, engine, initial_width):
    # Only called for a layer that had no artwork before this operation.
    ly.autoLayer = False
    ly.recipe = ''
    if _art(ly, read):
        # A failed build may leave partial components. Remove only artwork
        # generated by this invocation, never artwork present at entry.
        ly.removeAllShapes()
    if _nonspacing_mark(name, cp) or _category(cp) == 'Cf':
        ly.advanceWidth = 0
    elif initial_width != 0:
        ly.advanceWidth = initial_width
    elif _width(ly, read) <= 0:
        ly.advanceWidth = _positive_width(pkg, fl, master, cp, read, engine)
    _update(ly)
    if (read(ly, 'autoLayer', None) != False or read(ly, 'recipe', None) != '' or _art(ly, read)):
        raise RuntimeError('Blank layer readback failed')
    if (_nonspacing_mark(name, cp) or _category(cp) == 'Cf') and _width(ly, read) != 0:
        raise RuntimeError('Zero-width readback failed')
    if not (_nonspacing_mark(name, cp) or _category(cp) == 'Cf') and initial_width == 0 and _width(ly, read) <= 0:
        raise RuntimeError('Default width readback failed')


def _stacked_letter_recipe(pkg, cp, master, read, engine):
    if cp is None: return None
    parts = ud.normalize('NFD', chr(cp))
    if len(parts) != 3 or parts[0] not in 'AaEeOo': return None
    accents = {'\u0302': 'circumflex', '\u0306': 'breve'}
    tones = {'\u0300': 'grave', '\u0301': 'acute', '\u0303': 'tilde', '\u0309': 'hoi'}
    accent, tone = accents.get(parts[1]), tones.get(parts[2])
    if not accent or not tone or (accent == 'breve' and parts[0] not in 'Aa'): return None
    base_g = _lookup(pkg.findName(parts[0]), read)
    if base_g is None: return None
    base_layer = engine.layer(base_g, master)
    if base_layer is None or not _art(base_layer, read): return None
    # Use only existing, populated marks; legacy names remain usable.
    base = accent + 'comb'
    ending = 'hookabovecomb' if tone == 'hoi' else tone + 'comb'
    names = [base + '_' + ending, base + ending]
    if parts[0].isupper(): names = [n + '.case' for n in names] + names
    for candidate in names:
        g = _lookup(pkg.findName(candidate), read)
        if g is not None and _name(g, read) == candidate:
            source = engine.layer(g, master)
            if source is not None and _art(source, read):
                return engine.direct_recipe([parts[0], candidate])
    return None


def _dotless_letter_recipe(pkg, cp, master, read, engine):
    # None = not a dotless compound; empty string = required artwork missing.
    if cp is None:
        return None
    parts = ud.normalize('NFD', chr(cp))
    if len(parts) < 2 or parts[0] not in engine.DOTLESS_ALIASES:
        return None
    roles = [engine.latin.MARK_NAMES.get(c) or engine.COMBINING_NAMES.get(c) for c in parts[1:]]
    if not set(roles) & engine.ABOVE_DOT_MARKS:
        return None
    if not all(roles) or len(roles) > 2:
        return ''
    def ready(names):
        result = set()
        for name in names:
            g = _lookup(pkg.findName(name), read)
            if g is not None and _name(g, read) == name:
                ly = engine.layer(g, master)
                if ly is not None and _art(ly, read):
                    result.add(name)
        return result
    bases = ready(engine.DOTLESS_ALIASES[parts[0]])
    marks = [ready(engine.MARKS[role]) for role in roles]
    if not bases or not all(marks):
        return ''
    inv = bases.union(*marks)
    return engine.make_recipe(parts[0], roles[0], roles[1] if len(roles) > 1 else '', inv)


def _try_build(fl, pkg, name, cp, master, ly, read, engine):
    # Only new/empty layers reach this writer. Other recipes still use FontLab.
    old = str(read(ly, 'recipe', '') or '')
    dotless = _dotless_letter_recipe(pkg, cp, master, read, engine)
    if dotless == '':
        # No dotted-i native fallback; leave blank and retry when sources exist.
        return False
    recipe = _stacked_letter_recipe(pkg, cp, master, read, engine)
    expected = None
    if dotless is not None:
        ly.recipe = dotless
        expected = dotless
    elif recipe and (not old or old == recipe.replace("'", '') or old == recipe):
        ly.recipe = recipe
        expected = recipe
    elif cp is not None:
        # An existing empty layer may carry a different .case/regular
        # choice. Preserve that choice, correcting only known stack names.
        base = ud.normalize('NFD', chr(cp))[0]
        tokens = engine.parse_direct(old, base)
        if tokens and len(tokens) == 2 and engine._is_stack_name(tokens[1]) and '_' in tokens[1]:
            part = _lookup(pkg.findName(tokens[1]), read)
            source = engine.layer(part, master) if part is not None else None
            if source is not None and _art(source, read):
                expected = engine.direct_recipe(tokens)
                ly.recipe = expected
    ly.autoLayer = True
    built = ly.buildAuto()
    if dotless is None and built not in (True, 1) and not _art(ly, read) and not str(read(ly, 'recipe', '') or ''):
        # FontLab recipe syntax accepts a glyph name for its built-in recipe.
        # Only try it if the default resolver returns usable data.
        try:
            generated = pkg.generateGlyph(name, master, fl.FontMetrics(pkg, master), False)
        except Exception:
            generated = None
        if generated is not None and len(generated) == 2 and (generated[0] or _category(cp) == 'Zs'):
            ly.recipe = name
            built = ly.buildAuto()
    if built not in (True, 1) or not read(ly, 'autoLayer', False): return False
    if _art(ly, read):
        # Verify that a quoted stacked mark was not expanded into two marks.
        if expected and (str(read(ly, 'recipe', '') or '') != expected or
                         not engine.direct_stack_verified(ly, expected, expected.split('+', 1)[0])):
            raise RuntimeError('Explicit letter component readback mismatch: ' + expected)
        # Reject self-references and unresolved/empty component dependencies.
        refs = engine.refs(ly)
        if refs is None: return False
        for ref in refs:
            if ref == name: return False
            source = engine.layer(pkg.findName(ref), master)
            if source is None: return False
            if not _art(source, read):
                if _category(cp) != 'Zs' or _width(source, read) <= 0: return False
        return True
    return _category(cp) == 'Zs' and _spacing_recipe(fl, pkg, name, master, ly, read)


def _stacked_sources(pkg, name, master, read, engine, masters):
    base, tone, upper = STACKED_RECIPES[name]
    options = []
    for regular in (base, tone):
        # Prefer named combining glyphs, including common native aliases.
        codes = {'brevecomb':0x0306, 'circumflexcomb':0x0302, 'gravecomb':0x0300,
                 'acutecomb':0x0301, 'tildecomb':0x0303, 'hookabovecomb':0x0309}
        aliases = [regular]
        if regular == 'hookabovecomb': aliases.append('hoicomb')
        encoded = _lookup(pkg.findUnicode(codes[regular]), read)
        if encoded is not None: aliases.append(_name(encoded, read))
        options.append(tuple(dict.fromkeys(aliases)))

    def populated(candidates, check_masters):
        for candidate in candidates:
            g = _lookup(pkg.findName(candidate), read)
            if g is None or _name(g, read) != candidate:
                continue
            sources = [engine.layer(g, m) for m in check_masters]
            if all(source is not None and _art(source, read) for source in sources):
                return candidate
        return None

    # Match the supplied alias: .case + .case first, then regular + regular.
    # Never mix case and regular parts in a newly generated stacked mark.
    if upper:
        refs = [populated(tuple(n + '.case' for n in aliases), masters) for aliases in options]
        if all(refs): return refs
    refs = [populated(aliases, (master,)) for aliases in options]
    if not all(refs):
        raise RuntimeError('Missing populated component: ' + (base if not refs[0] else tone))
    return refs


def _stacked_ink_bounds(ly, read):
    box = read(ly, 'inkBox', None)
    values = tuple(float(read(box, k, None)) for k in ('x', 'y', 'width', 'height'))
    if not all(math.isfinite(v) for v in values) or values[2] <= 0 or values[3] <= 0:
        raise RuntimeError('Stacked ink bounds unavailable')
    return values


def _stacked_refs(ly, read):
    """Read immediate references, not descendants of a referenced glyph."""
    result = []
    def walk(shape, depth):
        if depth > 10:
            raise RuntimeError('Stacked component nesting exceeded')
        if read(shape, 'isComponent', False):
            part = read(read(shape, 'shapeData', None), 'componentGlyph', None)
            if part:
                result.append(str(part))
                return
        if read(shape, 'isComposite', False):
            for child in read(shape, 'includesList', ()) or ():
                walk(child, depth + 1)
    shapes = read(ly, 'shapes', None)
    if shapes is None:
        raise RuntimeError('Stacked shape readback unavailable')
    for shape in shapes:
        walk(shape, 0)
    return result


def _stacked_recipe(refs):
    # The comma in a single-mark @center, recipe separates X and Y.
    # Without an @ positioning clause, ^ follows the component expression.
    return '= %s ^ 0' % ' + '.join(refs)


def _stacked_recipe_matches(ly, read, refs):
    actual = str(read(ly, 'recipe', '') or '').replace(' ', '')
    return actual == _stacked_recipe(refs).replace(' ', '')


def _stacked_valid(ly, read, refs):
    try:
        return (ly is not None and read(ly, 'autoLayer', False)
                and _stacked_recipe_matches(ly, read, refs)
                and _stacked_refs(ly, read) == refs and _art(ly, read)
                and _width(ly, read) == 0
                and bool(_stacked_ink_bounds(ly, read)))
    except Exception:
        return False


def _mark_snapshot(ly, read, engine):
    refs = engine.refs(ly)
    if refs is None or not _art(ly, read) or _width(ly, read) != 0:
        raise RuntimeError('Mark is not materialized at zero width')
    return (tuple(refs), tuple(_stacked_refs(ly, read)), _stacked_ink_bounds(ly, read))


def _verify_frozen_mark(ly, read, engine, snapshot):
    current = _mark_snapshot(ly, read, engine)
    if (read(ly, 'autoLayer', None) != False or current[:2] != snapshot[:2]
            or any(abs(a-b) > 0.01 for a,b in zip(current[2], snapshot[2]))):
        raise RuntimeError('Editable mark readback changed components, ink bounds or AutoLayer')


def _freeze_mark(ly, read, engine):
    """Only after successful materialization; keep native component references."""
    before = _mark_snapshot(ly, read, engine)
    if read(ly, 'autoLayer', False):
        ly.autoLayer = False
        _update(ly)
    # Some bindings restore metrics when AutoLayer is disabled.
    if _width(ly, read) != 0:
        ly.advanceWidth = 0
        _update(ly)
    _verify_frozen_mark(ly, read, engine, before)
    return before


def _stacked_recipe_zero(ly, read, engine, refs):
    # Build explicit width from the beginning. Do not compare against a
    # possibly unbuilt legacy layer, or restore a known nonzero recipe.
    if read(ly, 'metricsWidth', ''):
        ly.metricsWidth = ''
    ly.recipe = _stacked_recipe(refs)
    ly.autoLayer = True
    built = ly.buildAuto()
    _update(ly)
    print('NghiaType stacked build: return=%r width=%s recipe=%r direct=%r all=%r' %
          (built, _width(ly, read), read(ly, 'recipe', ''),
           _stacked_refs(ly, read), engine.refs(ly)))
    # Some host builds populate shapes only after glyph/package update.
    # Leave the explicit recipe intact and verify on a fresh live layer.


def _build_stacked(pkg, name, master, ly, read, engine, masters):
    refs = _stacked_sources(pkg, name, master, read, engine, masters)
    _stacked_recipe_zero(ly, read, engine, refs)
    return _stacked_recipe(refs), refs


def _stacked_retryable(pkg, name, master, ly, read, engine, masters):
    recipe = str(read(ly, 'recipe', '') or '')
    if not recipe: return True
    if not read(ly, 'autoLayer', False): return False
    try:
        refs = _stacked_sources(pkg, name, master, read, engine, masters)
    except Exception:
        return False
    return recipe.replace(' ', '') in ('+'.join(refs), _stacked_recipe(refs).replace(' ', ''))


def _flag_layers(g, masters, read, engine):
    """Resolve only real, valid master layers; never silently skip one."""
    layers = {}
    for master in masters:
        ly = engine.layer(g, master)
        if ly is None or not read(ly, 'isValid', True) or not read(ly, 'isMasterLayer', False):
            raise RuntimeError('Invalid or missing master layer: ' + master)
        layers[master] = ly
    return layers


def _set_flag(g, masters, value, read, engine):
    """FL8: persist FontGate integer and explicit float on each master."""
    raw = read(g, 'fgGlyph', None)
    if raw is None or read(raw, 'isNull', False):
        raise RuntimeError('Underlying fgGlyph unavailable')
    layers = _flag_layers(g, masters, read, engine)
    raw.mark = int(value)
    for ly in layers.values():
        ly.mark = float(value)
        _update(ly)
    _update(g)


def _read_flag(g, masters, read, engine):
    raw = read(g, 'fgGlyph', None)
    if raw is None or read(raw, 'isNull', False):
        raise RuntimeError('Underlying fgGlyph unavailable for readback')
    return (read(raw, 'mark', None),
            {m: read(ly, 'mark', None) for m, ly in _flag_layers(g, masters, read, engine).items()})


def refresh_coverage_view(fl, font, pkg):
    """Request repaint without the failing FL8 content notification.
    Registry verification is separate; a repaint request is not proof of UI state.
    """
    notes = []
    requested = False
    items = getattr(fl, 'flItems', None)
    package_update = getattr(items, 'notifyPackageUpdated', None)
    if callable(package_update):
        try:
            package_update(pkg)
            requested = True
        except Exception as exc:
            notes.append('notifyPackageUpdated: %s' % exc)
    for name in ('Update', 'UpdateAll'):
        fn = getattr(fl, name, None)
        if callable(fn):
            try:
                if name == 'Update':
                    try: fn(font)
                    except TypeError: fn()
                else: fn()
                requested = True
            except Exception as exc:
                notes.append('%s: %s' % (name, exc))
    return requested, '; '.join(notes)


def refresh_stacked_glyphs(fl, font, names, read):
    """Refresh only changed stacked glyphs, using FontGate IDs, not flObject IDs.

    A successful call is a refresh request, not proof that FL8 painted the cell.
    Do not touch recipes, open glyph windows, or accept/save changes here.
    """
    notes = []
    ids = set()
    updated = 0
    update = getattr(fl, 'Update', None)
    for name in sorted(set(names)):
        try:
            raw = font[name]
            if raw is None or read(raw, 'isNull', False) or _name(raw, read) != name:
                raise RuntimeError('Glyph unavailable for refresh')
            gid = read(raw, 'id', None)
            if isinstance(gid, int) and not isinstance(gid, bool) and 0 <= gid <= 0xffffffff:
                ids.add(gid)
            else:
                notes.append(name + ': FontGate glyph ID unavailable')
            if callable(update):
                update(raw)
                updated += 1
        except Exception as exc:
            notes.append('%s Update: %s' % (name, exc))
    pid = read(font, 'id', None)
    items = getattr(fl, 'flItems', None)
    batch = getattr(items, 'notifyGlyphsUpdated', None)
    single = getattr(items, 'notifyGlyphUpdated', None)
    notified = 0
    if ids and isinstance(pid, int) and not isinstance(pid, bool) and 0 <= pid <= 0xffffffff:
        if callable(batch):
            try:
                batch(pid, ids)
                notified = len(ids)
            except Exception as exc:
                notes.append('notifyGlyphsUpdated: %s (trying individual IDs)' % exc)
        if not notified and callable(single):
            for gid in sorted(ids):
                try:
                    single(pid, gid)
                    notified += 1
                except Exception as exc:
                    notes.append('notifyGlyphUpdated %s: %s' % (gid, exc))
    if ids and notified != len(ids):
        # FL8 may not marshal QSet or expose the flItems signatures; use the
        # documented model notification as a fallback for preview regeneration.
        model = getattr(fl, 'flModel', None)
        changed = getattr(model, 'notifyGlyphChanged', None)
        if callable(changed):
            model_count = 0
            for gid in sorted(ids):
                try:
                    changed(gid)
                    model_count += 1
                except Exception as exc:
                    notes.append('notifyGlyphChanged %s: %s' % (gid, exc))
            notified = max(notified, model_count)
    print('NghiaType stacked refresh: Update=%d, notified=%d/%d' %
          (updated, notified, len(set(names))))
    if notes:
        print('NghiaType stacked refresh diagnostic: ' + '; '.join(notes))
    return updated, notified


def build_glyphs(rows, verify_context, encoding, read, engine, hint, auto=True, notify=None):
    """Return per-master outcomes. Existing artwork and Unicode owners are kept.
    verify_context returns (fontlab, fgFont, flPackage) for the scanned document.
    No save, global rebuild, or automatic deletion of glyphs on partial failure.
    """
    fl, font, pkg = verify_context()
    masters = engine.master_names(pkg, None)
    before = encoding(font)
    owners = {}
    for n, codes in before.items():
        for cp in codes: owners.setdefault(cp, set()).add(n)
    seen = set(); selected = []
    for name, cp in rows:
        if cp is not None and (not isinstance(cp, int) or isinstance(cp, bool) or not 0 <= cp <= 0x10ffff or 0xd800 <= cp <= 0xdfff):
            raise ValueError('Invalid Unicode scalar')
        if not re.fullmatch(r'[A-Za-z_.][A-Za-z0-9_.-]*', name): raise ValueError('Invalid glyph name: '+name)
        key = ('cp', cp) if cp is not None else ('name', name)
        if key not in seen: selected.append((name, cp)); seen.add(key)
    result = dict(created=[], assigned=[], built=[], blank=[], kept=[], skipped=[], errors=[], warnings=[], flags=[], masters=masters)
    work = []; glyphs = {}; secondary_spaces = {}; centered_ids = set(); stacked_built = {}
    def log_error(label, exc): result['errors'].append('%s: %s' % (label, exc))
    def context():
        f, ff, p = verify_context()
        if engine.master_names(p, None) != masters: raise RuntimeError('Master list changed; Scan again')
        return f, ff, p
    # Pass 1: create all glyphs and all master slots before building anything.
    for requested, cp in sorted(selected, key=_build_order):
        label = '%s%s' % (requested, ' U+%04X'%cp if cp is not None else '')
        try:
            fl, font, pkg = context()
            matches = owners.get(cp, set()) if cp is not None else set()
            if len(matches) > 1:
                result['skipped'].append(label + ': duplicate Unicode owners'); continue
            by_unicode = _lookup(pkg.findUnicode(cp), read) if cp is not None else None
            if by_unicode is not None and _name(by_unicode, read) not in matches:
                raise RuntimeError('Unicode registry disagrees with scan')
            # Special case only for NBSP: reuse a real U+0020 space when
            # there is no existing separate NBSP glyph or Unicode owner.
            if (cp == 0x00A0 and not matches and by_unicode is None
                    and 0x0020 in before.get('space', set())
                    and owners.get(0x0020) == {'space'}
                    and not any(n in before for n in (requested, 'nbspace', 'nonbreakingspace', 'uni00A0', 'space_') if n != 'space')):
                g = _lookup(pkg.findName('space'), read)
                if g is None or _name(g, read) != 'space':
                    raise RuntimeError('Existing space unavailable')
                raw = read(g, 'fgGlyph', None)
                if raw is None or read(raw, 'isNull', False):
                    raise RuntimeError('Underlying space fgGlyph unavailable')
                original = list(read(raw, 'unicodes', ()) or ())
                if set(original) != before['space'] or not original or original[0] != 0x0020:
                    raise RuntimeError('Space Unicode registry or primary code disagrees with scan')
                live_space = _lookup(pkg.findUnicode(0x0020), read)
                if live_space is None or _name(live_space, read) != 'space':
                    raise RuntimeError('U+0020 registry disagrees with scan')
                if _lookup(pkg.findUnicode(cp), read) is not None:
                    raise RuntimeError('U+00A0 already has an owner; Scan again')
                expected = original + [cp]
                secondary_spaces['space'] = expected
                raw.addUnicode(int(cp))
                _update(raw); _update(g)
                font.rebuildMaps()
                _update(pkg)
                if list(read(raw, 'unicodes', ()) or ()) != expected or _codes(font, 'space', read) != set(expected):
                    raise RuntimeError('Space secondary Unicode readback failed')
                before['space'] = set(expected); owners.setdefault(cp, set()).add('space')
                result['assigned'].append('space')
                print('NghiaType Unicode space: U+0020 + U+00A0 (secondary)')
                # Unicode only: never rebuild geometry, widths or existing flags.
                continue
            name = next(iter(matches)) if matches else requested
            if not matches and name not in before:
                name = _native_name(fl, name, cp, read)
            by_name = _lookup(pkg.findName(name), read)
            if name in before:
                codes = before[name]
                if cp is None and name in STACKED_RECIPES and codes:
                    result['skipped'].append(label+': stacked mark must be unencoded'); continue
                if cp is not None and codes and cp not in codes:
                    result['skipped'].append(label+': name already encoded'); continue
                if by_name is None or _name(by_name, read) != name:
                    raise RuntimeError('Existing glyph not found in package')
                if cp is not None and cp not in codes:
                    font[name].addUnicode(cp)
                    if cp not in _codes(font, name, read): raise RuntimeError('Unicode assignment readback failed')
                    before[name] = set(codes) | {cp}; owners.setdefault(cp,set()).add(name)
                    result['assigned'].append(name)
                g = by_name
            else:
                if by_name is not None or name in font.keys(): raise RuntimeError('Name already exists in font or package')
                if cp is None and name in STACKED_RECIPES:
                    # Match Glyph Studio's previously exercised unencoded creation API.
                    orphan = fl.flGlyph()
                    orphan.name = name
                    pkg.addGlyph(orphan)
                    _, font, pkg = context()
                    g = _lookup(pkg.findName(name), read)
                    if g is None: raise RuntimeError('addGlyph did not register stacked mark in package')
                    result['created'].append(name)
                    if name not in font.keys():
                        font.rebuildMaps(); _update(pkg)
                        _, font, pkg = context(); g = _lookup(pkg.findName(name), read)
                    live_encoding = encoding(font)
                    if name not in live_encoding: raise RuntimeError('Stacked mark absent from fgFont after addGlyph')
                    actual = live_encoding[name]
                else:
                    raw = font.createGlyph(name, cp) if cp is not None else font.createGlyph(name)
                    if raw is None: raise RuntimeError('createGlyph returned no glyph')
                    result['created'].append(name)
                    wrapped = fl.flGlyph(raw, font)
                    g = _lookup(pkg.findName(name), read)
                    if g is None:
                        _update(wrapped); _update(pkg)
                        _, font, pkg = context(); g = _lookup(pkg.findName(name), read)
                    actual = _codes(font, name, read)
                if g is None or _name(g, read) != name: raise RuntimeError('New glyph not registered in package')
                if (cp is not None and actual != {cp}) or (name in STACKED_RECIPES and cp is None and actual): raise RuntimeError('New Unicode readback failed')
                before[name] = set(actual)
                if cp is not None: owners.setdefault(cp,set()).add(name)
            glyphs[name] = cp
            for master in masters:
                ident = '%s [%s]' % (name, master)
                try:
                    ly = _layer(engine, g, master, read)
                    if _art(ly, read): result['kept'].append(ident); continue
                    if cp is None and name in STACKED_RECIPES and not _stacked_retryable(pkg, name, master, ly, read, engine, masters):
                        result['skipped'].append(ident+': existing recipe preserved'); continue
                    if read(ly, 'locked', False) or read(ly, 'isLocked', False):
                        result['skipped'].append(ident+': locked'); continue
                    # Existing valid spaces are intentional empty layers.
                    if name not in result['created'] and _category(cp)=='Zs' and _width(ly,read)>0:
                        result['kept'].append(ident); continue
                    work.append((name, cp, master, _width(ly, read)))
                except Exception as exc: log_error(ident, exc)
            _update(g)
        except Exception as exc: log_error(label, exc)
    # Pass 2: build, then retry unsuccessful layers after other dependencies exist.
    pending = list(work)
    for attempt in range(2 if auto else 0):
        retry = []
        for name, cp, master, width in pending:
            ident = '%s [%s]' % (name, master)
            try:
                fl, font, pkg = context(); g = pkg.findName(name); ly = engine.layer(g, master)
                if ly is None: raise RuntimeError('Layer vanished')
                if _art(ly, read): result['kept'].append(ident); continue
                is_stack = cp is None and name in STACKED_RECIPES
                try:
                    if is_stack:
                        stacked_built[ident] = _build_stacked(pkg,name,master,ly,read,engine,masters)
                        ok = True
                    else:
                        ok = _try_build(fl,pkg,name,cp,master,ly,read,engine)
                except Exception as exc:
                    ok = False
                    # Record diagnostic, even if the fallback succeeds.
                    print('NghiaType AutoLayer %s: %s' % (ident,exc))
                    if is_stack: log_error(ident, exc)
                if ok:
                    if is_stack:
                        recipe, refs = stacked_built[ident]
                        print('NghiaType stacked %s: %s' % (ident, recipe))
                        if name.endswith('.case') and not all(ref.endswith('.case') for ref in refs):
                            result['warnings'].append(ident+': regular component fallback; review uppercase placement ('+recipe+')')
                    elif _nonspacing_mark(name, cp):
                        centered, issue = _center_auto_mark(ly, read, engine)
                        if centered: centered_ids.add(ident)
                        if issue: log_error(ident+' center (zero-width retained)', issue)
                    _update(ly); _update(g)
                    result['built'].append(ident)
                elif is_stack:
                    # Never remove generated shapes as an error recovery step.
                    # Preserve the explicit recipe and any materialized components.
                    _update(g)
                    result['warnings'].append(ident+': stacked build incomplete; inspect recipe and sources, then Scan again')
                else:
                    _blank(fl,pkg,name,cp,master,ly,read,engine,width)
                    _update(g); retry.append((name,cp,master,width))
            except Exception as exc: log_error(ident,exc)
        pending = retry
        if not pending: break
    # Final blank state, also used when AutoLayer is explicitly disabled.
    for name, cp, master, width in pending:
        ident = '%s [%s]' % (name,master)
        try:
            fl,font,pkg=context(); g=pkg.findName(name); ly=engine.layer(g,master)
            if ly is None: raise RuntimeError('Layer vanished')
            if _art(ly,read): result['kept'].append(ident); continue
            _blank(fl,pkg,name,cp,master,ly,read,engine,width); _update(g)
            result['blank'].append(ident)
        except Exception as exc: log_error(ident,exc)
    # Mark new glyphs only, after all geometry/AutoLayer updates. FontLab
    # stores hue + 1 (zero means no mark). Keep the existing palette.
    fl,font,pkg=context()
    flag_value=FLAG_HUES[hint]+1
    for name in result['created']:
        try:
            g=_lookup(pkg.findName(name), read)
            if g is None: raise RuntimeError('Glyph unavailable')
            _set_flag(g, masters, flag_value, read, engine)
        except Exception as exc: log_error(name+' flag',exc)
    try: _update(pkg)
    except Exception as exc: log_error('Package update',exc)
    # New stacked glyphs may remain visually blank in the Font Window until
    # activation unless the glyph-level preview cache receives a notification.
    # One pass per glyph, after all masters and flags are finished.
    refresh_names = {name for name, cp in glyphs.items()
                     if cp is None and name in STACKED_RECIPES
                     and (name in result['created'] or any(
                         '%s [%s]' % (name, m) in stacked_built for m in masters))}
    if refresh_names:
        try:
            updated, notified_count = refresh_stacked_glyphs(fl, font, refresh_names, read)
            if notified_count != len(refresh_names):
                result['warnings'].append('Stacked glyph preview notification: %d/%d; inspect Font Window' %
                                          (notified_count, len(refresh_names)))
        except Exception as exc:
            result['warnings'].append('Stacked glyph preview refresh: %s' % exc)
    try:
        notified, notes = notify() if notify is not None else refresh_coverage_view(fl, font, pkg)
        if not notified:
            result['warnings'].append('Font Window refresh request unavailable' + (': '+notes if notes else ''))
        elif notes:
            result['warnings'].append('Optional refresh diagnostic: '+notes)
    except Exception as exc:
        result['warnings'].append('Font Window refresh: %s' % exc)
    # One bounded retry on a fresh live layer if width was restored by refresh.
    # Only touch layers built by this Apply, never pre-existing artwork.
    retried_names = set()
    for name in sorted(refresh_names):
        for master in masters:
            ident = '%s [%s]' % (name, master)
            if ident not in stacked_built: continue
            try:
                fl, font, pkg = context()
                g = pkg.findName(name); ly = engine.layer(g, master)
                recipe, refs = stacked_built[ident]
                if (ly is None or not read(ly, 'autoLayer', False)
                        or not _stacked_recipe_matches(ly, read, refs)):
                    continue
                direct = _stacked_refs(ly, read)
                if direct and direct != refs: continue
                if _stacked_valid(ly, read, refs): continue
                print('NghiaType stacked %s post-refresh retry: width=%s metricsWidth=%r' %
                      (ident, _width(ly, read), read(ly, 'metricsWidth', None)))
                _stacked_recipe_zero(ly, read, engine, refs)
                stacked_built[ident] = (str(read(ly, 'recipe', '') or ''), refs)
                _update(g)
                retried_names.add(name)
            except Exception as exc:
                log_error(ident+' post-refresh width', exc)
    if retried_names:
        try:
            fl, font, pkg = context(); _update(pkg)
            refresh_stacked_glyphs(fl, font, retried_names, read)
            notified, notes = notify() if notify is not None else refresh_coverage_view(fl, font, pkg)
            if not notified: result['warnings'].append('Stacked width refresh unavailable: '+str(notes or ''))
        except Exception as exc:
            log_error('Stacked width retry refresh', exc)
    # Freeze only newly built nonspacing layers, after the successful live
    # AutoLayer/zero-width readback. Existing source and target art stays intact.
    frozen_marks = {}
    frozen_names = set()
    for name, cp in glyphs.items():
        if not _nonspacing_mark(name, cp): continue
        for master in masters:
            ident = '%s [%s]' % (name, master)
            if ident not in result['built']: continue
            try:
                fl, font, pkg = context()
                g = pkg.findName(name); ly = engine.layer(g, master)
                if ident in stacked_built and not _stacked_valid(ly, read, stacked_built[ident][1]):
                    raise RuntimeError('Stack not ready; check source t / _t anchors and width')
                if ident in centered_ids and abs(_ink_center(ly, read)) > 0.5:
                    raise RuntimeError('Combining mark not centered')
                frozen_marks[ident] = _freeze_mark(ly, read, engine)
                _update(g)
                frozen_names.add(name)
                print('NghiaType editable mark %s: AutoLayer=False width=0' % ident)
            except Exception as exc:
                result['built'].remove(ident)
                log_error(ident+' editable mark', exc)
    if frozen_names:
        try:
            fl, font, pkg = context(); _update(pkg)
            refresh_stacked_glyphs(fl, font, frozen_names, read)
            notified, notes = notify() if notify is not None else refresh_coverage_view(fl, font, pkg)
            if not notified: result['warnings'].append('Editable mark refresh unavailable: '+str(notes or ''))
        except Exception as exc:
            log_error('Editable mark refresh', exc)
    # Confirm registry and all requested master layers after refresh.
    fl,font,pkg=context(); final=encoding(font)
    # Read back the live wrapper *after* package notification. A write on a
    # temporary wrapper alone is not enough to report success.
    for name in result['created']:
        try:
            g=_lookup(pkg.findName(name), read)
            if g is None: raise RuntimeError('Glyph unavailable after refresh')
            actual,layer_marks=_read_flag(g, masters, read, engine)
            print('NghiaType flag %s: expected=%s fgGlyph=%r layers=%r' % (name,flag_value,actual,layer_marks))
            if actual==flag_value and all(v==float(flag_value) for v in layer_marks.values()):
                result['flags'].append(name)
            else:
                result['errors'].append('%s flag: live readback mismatch (fgGlyph=%r, layers=%r)' % (name,actual,layer_marks))
        except Exception as exc: log_error(name+' flag readback',exc)
    final_counts = {}
    for codes in final.values():
        for cp in codes: final_counts[cp] = final_counts.get(cp,0)+1
    for name, expected in secondary_spaces.items():
        try:
            g = _lookup(pkg.findName(name), read)
            raw = read(g, 'fgGlyph', None) if g is not None else None
            if (raw is None or list(read(raw, 'unicodes', ()) or ()) != expected
                    or final.get(name) != set(expected)
                    or any(final_counts.get(cp) != 1 for cp in (0x0020, 0x00A0))
                    or any(_name(_lookup(pkg.findUnicode(cp), read), read) != name for cp in (0x0020, 0x00A0))):
                raise RuntimeError('Final Unicode mapping or primary order mismatch')
        except Exception as exc: log_error(name+' secondary Unicode', exc)
    built_ids,blank_ids=set(result['built']),set(result['blank'])
    for name,cp in glyphs.items():
        if name not in final or (cp is not None and (cp not in final[name] or final_counts.get(cp) != 1)) or (cp is None and name in STACKED_RECIPES and final.get(name)):
            result['errors'].append(name+': final Unicode readback failed')
        g=pkg.findName(name)
        for master in masters:
            ident = '%s [%s]'%(name,master)
            ly = engine.layer(g,master)
            if ly is None: result['errors'].append(ident+': master layer missing after refresh'); continue
            try:
                if ident in frozen_marks:
                    _verify_frozen_mark(ly, read, engine, frozen_marks[ident])
                if ident in built_ids and ident not in stacked_built and ident not in frozen_marks and (not read(ly,'autoLayer',False) or (not _art(ly,read) and not (_category(cp)=='Zs' and _width(ly,read)>0))):
                    result['built'].remove(ident); result['errors'].append(ident+': built state changed after refresh')
                if ident in blank_ids and (read(ly,'autoLayer',None)!=False or read(ly,'recipe',None)!='' or _art(ly,read)):
                    result['blank'].remove(ident); result['errors'].append(ident+': blank state changed after refresh')
                if _nonspacing_mark(name, cp) and (ident in built_ids or ident in blank_ids):
                    actual_width = _width(ly, read)
                    print('NghiaType combining %s: width=%s autoLayer=%s metricsWidth=%r components=%r' % (
                        ident, actual_width, read(ly, 'autoLayer', False),
                        read(ly, 'metricsWidth', None), engine.refs(ly)))
                    if ident in stacked_built:
                        recipe, refs = stacked_built[ident]
                        if ident not in frozen_marks and not _stacked_valid(ly, read, refs):
                            if ident in result['built']: result['built'].remove(ident)
                            result['errors'].append(ident+': stacked build incomplete after refresh (width=%s, recipe=%r, direct=%r)' % (actual_width, read(ly, 'recipe', ''), _stacked_refs(ly, read)))
                    if ident in centered_ids:
                        center = _ink_center(ly, read)
                        print('NghiaType combining center %s: centerX=%s' % (ident, center))
                        if abs(center) > 0.5:
                            result['errors'].append(ident+': center changed after refresh (%s)' % center)
                    if actual_width != 0:
                        if ident in result['built']: result['built'].remove(ident)
                        if ident in result['blank']: result['blank'].remove(ident)
                        result['errors'].append(ident+': combining width changed after refresh (%s)' % actual_width)
            except Exception as exc:
                if ident in result['built']:
                    result['built'].remove(ident)
                log_error(ident+' final readback',exc)
    return result
