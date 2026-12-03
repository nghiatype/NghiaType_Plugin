# -*- coding: utf-8 -*-
"""Shared character repertoire, live FontLab inventory and explicit glyph-slot writer.
Starter letter sets are not a certification of language or shaping support.
"""
import importlib.util
import os
import string
import unicodedata
import json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(path, key):
    spec = importlib.util.spec_from_file_location(key, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
latin = load(os.path.join(ROOT, 'Latin.py'), '_nt_repertoire_latin')
glyph_engine = load(os.path.join(ROOT, 'glyph', 'GlyphEngine.py'), '_nt_repertoire_glyph')
def cps(s): return set(map(ord, s))
ASCII = cps(string.ascii_letters)
NAMES = dict(zip('vi fr de es pt it nl da nb sv fi is ca eu ga cy pl cs sk hu ro hr sl lt lv et tr az mt sq'.split(), 'Vietnamese French German Spanish Portuguese Italian Dutch Danish Norwegian Swedish Finnish Icelandic Catalan Basque Irish Welsh Polish Czech Slovak Hungarian Romanian Croatian Slovenian Lithuanian Latvian Estonian Turkish Azerbaijani Maltese Albanian'.split()))
# Generated from the supplied Google Fonts Languages snapshot and GF Latin Kernel.
# This is a practical character-repertoire profile, not shaping certification.
with open(os.path.join(ROOT, 'data', 'GoogleLanguages.json'), encoding='utf-8') as _f:
    _google = json.load(_f)
LANGUAGES = {key: (row['name'], row['script'], set(row['points']))
             for key, row in _google.items()}
with open(os.path.join(os.path.dirname(__file__), 'CoverageProfile.json'), encoding='utf-8') as _f:
    PROFILE = json.load(_f)
SPACING = {cp for _, _, points in LANGUAGES.values() for cp in points
           if unicodedata.category(chr(cp)) == 'Zs'}
# A separate Unicode category view, not a language or script.
with open(os.path.join(ROOT, 'data', 'GoogleGlyphsets.json'), encoding='utf-8') as _f:
    _glyphsets = json.load(_f)
MARK_NONSPACING = {cp for cp in ({cp for _, _, points in LANGUAGES.values() for cp in points}
                  | {cp for points in _glyphsets.values() for cp in points})
                  if unicodedata.category(chr(cp)) == 'Mn'}
MARK_PROFILE = 'NT_MARK_NONSPACING'
MARK_LABEL = 'Mark Nonspacing'
STACKED_PROFILE = 'NT_STACKED_MARKS'
# One logical slot per design; both spellings count toward coverage.
# New missing slots default to the native alias-compatible spelling.
STACKED_ALIASES = {base + tone + suffix: base + '_' + tone + suffix
                   for base in ('circumflexcomb', 'brevecomb')
                   for tone in ('gravecomb', 'acutecomb', 'tildecomb', 'hookabovecomb')
                   for suffix in ('', '.case')}
STACKED_NAMES = set(STACKED_ALIASES)
STACKED_INVENTORY_NAMES = STACKED_NAMES | set(STACKED_ALIASES.values())
MARK_PROFILES = {MARK_PROFILE: (MARK_LABEL, 'Mn', MARK_NONSPACING),
                 STACKED_PROFILE: ('Stacked Marks', 'Unencoded', STACKED_NAMES)}
COVERAGE_PROFILES = dict(LANGUAGES, **MARK_PROFILES)


SAMPLES={'EN':'The quick brown fox jumps over the lazy dog.','VI':'Tr\u0103m n\u0103m trong c\u00f5i ng\u01b0\u1eddi ta, ch\u1eef t\u00e0i ch\u1eef m\u1ec7nh.','FR':'Portez ce vieux whisky au juge blond qui fume.','DE':'Falsches \u00dcben von Xylophonmusik qu\u00e4lt jeden gr\u00f6\u00dferen Zwerg.','UK':'\u041a\u0438\u0457\u0432 \u2014 \u0454\u0434\u0438\u043d\u0430 \u0456 \u0440\u0456\u0434\u043d\u0430 \u0441\u0442\u043e\u043b\u0438\u0446\u044f \u0423\u043a\u0440\u0430\u0457\u043d\u0438, \u0491\u0440\u0443\u043d\u0442.','RU':'\u0421\u044a\u0435\u0448\u044c \u0435\u0449\u0451 \u044d\u0442\u0438\u0445 \u043c\u044f\u0433\u043a\u0438\u0445 \u0444\u0440\u0430\u043d\u0446\u0443\u0437\u0441\u043a\u0438\u0445 \u0431\u0443\u043b\u043e\u043a.','SR':'\u0402\u043e\u0440\u0452\u0435 \u0459\u0443\u0431\u0438 \u045a\u0435\u043d \u043e\u0441\u043c\u0435\u0445 \u0443 \u0458\u0443\u0442\u0430\u0440\u045a\u0435\u043c \u0441\u043d\u0443.','EL':'\u039a\u03b1\u03bb\u03b7\u03bc\u03ad\u03c1\u03b1, \u03c0\u03ce\u03c2 \u03b5\u03af\u03c3\u03b1\u03b9 \u03c3\u03ae\u03bc\u03b5\u03c1\u03b1 \u03c3\u03c4\u03b7\u03bd \u0391\u03b8\u03ae\u03bd\u03b1;','TR':'Pijamal\u0131 hasta ya\u011f\u0131z \u015fof\u00f6re \u00e7abucak g\u00fcvendi.'}
# Names for the common ASCII set. Other glyphs use production names unless already encoded.
ASCII_NAMES=dict(zip(map(ord,string.digits),('zero','one','two','three','four','five','six','seven','eight','nine')))
ASCII_NAMES.update({ord(c):c for c in string.ascii_letters})
ASCII_NAMES.update({int(cp): name for cp, name in PROFILE['names'].items()})
def name_for(cp):
    return latin.RECORDS[cp][2] if cp in latin.RECORDS else ASCII_NAMES.get(cp, ('uni%04X' if cp<=0xFFFF else 'u%X') % cp)
def codepoints(g):
    raw = g.unicodes
    raw = raw() if callable(raw) else raw
    return {cp for cp in (raw or ()) if isinstance(cp, int) and not isinstance(cp, bool)
            and 0 <= cp <= 0x10FFFF and not 0xD800 <= cp <= 0xDFFF}

def encoding(font):
    return {str(n): codepoints(font[str(n)]) for n in font.keys()}

def scan(master, include_stacked=False):
    """Read encoding from fgFont, and artwork from flGlyph master layers."""
    if not master or master == '--':
        raise RuntimeError('Cannot identify the active master.')
    _, font, pkg = glyph_engine._font_context()
    inventory = {}
    names = sorted(str(n) for n in font.keys())
    failures = []
    for name in names:
        try:
            points = codepoints(font[name])
        except Exception as exc:
            failures.append('%s: %s' % (name, type(exc).__name__))
            continue
        if not points and not (include_stacked and name in STACKED_INVENTORY_NAMES):
            continue
        g = glyph_engine.glyph(pkg, name)
        ly = glyph_engine.layer(g, master)
        status = 'Unknown'
        width = None
        if ly is not None:
            try:
                shapes = ly.shapes
                shapes = shapes() if callable(shapes) else shapes
                status = 'Present' if len(shapes) else 'Empty'
                width = glyph_engine.value(ly, 'advanceWidth', None)
            except Exception:
                pass
        if include_stacked and name in STACKED_INVENTORY_NAMES:
            # Existing artwork is protected; a nonzero or unreadable advance
            # is not a completed nonspacing stack. Do not offer overwrite.
            if status == 'Present':
                try:
                    if width is None or float(width) != 0: status = 'Unknown'
                except (TypeError, ValueError): status = 'Unknown'
            inventory[name] = [(name, 'Unknown' if points else status)]
        for cp in points:
            cp_status = status
            # Spacing glyphs are valid without outlines if their width is positive.
            if cp in SPACING and status == 'Empty' and width is not None:
                try:
                    if float(width) > 0: cp_status = 'Present'
                except (TypeError, ValueError): pass
            inventory.setdefault(cp, []).append((name, cp_status))
    if failures:
        raise RuntimeError('Unicode read failed for %d glyphs (%s).' % (len(failures), failures[0]))
    return inventory

def stacked_points(mode='either'):
    """Return the 16 logical designs or the 16 exact names for a chosen style."""
    if mode == 'underscore': return set(STACKED_ALIASES.values())
    if mode in ('either', 'joined'): return set(STACKED_NAMES)
    raise ValueError('Unknown stacked mark naming mode')


def entry(cp, inventory, exact=False):
    names=inventory.get(cp,[])
    if not exact and cp in STACKED_ALIASES:
        names = list(names) + list(inventory.get(STACKED_ALIASES[cp], []))
        # An existing usable drawing wins. Reuse an empty existing slot before
        # proposing a new name; never create the other spelling just for coverage.
        if names:
            return min(names, key=lambda item: {'Present':0, 'Empty':1, 'Unknown':2}.get(item[1],3))
    if not names: return (cp if isinstance(cp,str) else name_for(cp)), 'Missing'
    # Never report empty or unknown as complete; choose a populated encoding first.
    return next((p for p in names if p[1]=='Present'),names[0])
def stats(points,inventory):
    present=sum(entry(cp,inventory)[1]=='Present' for cp in points)
    return present,len(points)-present


def document_id(font, pkg):
    ident = glyph_engine.identity(font, pkg)
    if ident[0] is None:
        raise RuntimeError('Cannot verify font identity. No writes allowed.')
    return ident


def plan_slots(points, enc):
    """Only create missing encodings. Never remap existing glyphs."""
    owners = {}
    for name, codes in enc.items():
        for cp in codes:
            owners.setdefault(cp, set()).add(name)
    rows = []
    reserved = set()
    for cp in sorted(set(points)):
        if not isinstance(cp, int) or isinstance(cp, bool) or not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
            raise ValueError('Invalid Unicode scalar')
        if cp in owners:
            continue
        name = name_for(cp)
        if not glyph_engine.VALID_NAME.fullmatch(name):
            raise ValueError('Invalid glyph name: ' + name)
        if name in reserved:
            rows.append((cp, name, 'Conflict: duplicate name'))
        elif name in enc and enc[name]:
            rows.append((cp, name, 'Conflict: name already encoded'))
        elif name in enc:
            rows.append((cp, name, 'Assign Unicode'))
        else:
            rows.append((cp, name, 'Create slot'))
        reserved.add(name)
    return rows


def prepare_slots(points, expected_id):
    _, font, pkg = glyph_engine._same_doc(expected_id)
    enc = encoding(font)
    return plan_slots(points, enc), enc


def apply_slots(rows, expected_encoding, expected_id, native_auto=False):
    """Explicit in-memory write; stop on native failure and report partial state.
    Existing unencoded exact-name glyphs are assigned only when previewed.
    Optional native AutoLayer build on newly created glyphs only. No Save.
    """
    fl, font, pkg = glyph_engine._same_doc(expected_id)
    if encoding(font) != expected_encoding:
        raise RuntimeError('Font encoding changed; reopen preview.')
    if rows != plan_slots([cp for cp, _, _ in rows], expected_encoding):
        raise RuntimeError('Creation plan changed; reopen preview.')
    expected = {n: set(v) for n, v in expected_encoding.items()}
    passed, skipped, log = 0, 0, []
    attempted = False
    for cp, name, action in rows:
        if action.startswith('Conflict'):
            skipped += 1; log.append('SKIP %s U+%04X: %s' % (name, cp, action)); continue
        try:
            _, font, pkg = glyph_engine._same_doc(expected_id)
            # Validate actual registry before each new native mutation.
            if encoding(font) != expected:
                raise RuntimeError('Live encoding changed unexpectedly')
            if action == 'Create slot':
                attempted = True
                glyph_engine._ensure_new_glyph(fl, pkg, name)
            _, font, pkg = glyph_engine._same_doc(expected_id)
            current = encoding(font)
            if name not in current:
                raise RuntimeError('Glyph not registered in fgFont')
            allowed = dict(expected); allowed[name] = current[name]
            if current != allowed or current[name] not in (set(), {cp}):
                raise RuntimeError('Unexpected Unicode assignment; inspect glyph')
            if any(cp in codes for n, codes in current.items() if n != name):
                raise RuntimeError('Unicode already assigned elsewhere')
            if cp not in current[name]:
                attempted = True
                fn = getattr(font[name], 'addUnicode', None)
                if not callable(fn):
                    raise RuntimeError('fgGlyph.addUnicode unavailable')
                fn(cp)
            _, font, pkg = glyph_engine._same_doc(expected_id)
            expected[name] = {cp}
            if encoding(font) != expected:
                raise RuntimeError('Unicode readback differs from plan')
            passed += 1; log.append('PASS %s U+%04X (%s)' % (name, cp, action))
            if native_auto and action == 'Create slot':
                g = glyph_engine.glyph(pkg, name)
                for master in glyph_engine.master_names(pkg, g):
                    try:
                        ly = glyph_engine._new_master_layer(g, master)
                        if not glyph_engine.fresh_layer(ly):
                            log.append('SKIP native build %s [%s]: layer not fresh' % (name, master)); continue
                        ly.autoLayer = True
                        built = ly.buildAuto()
                        if glyph_engine.value(ly, 'shapes', ()) and glyph_engine.value(ly, 'autoLayer', False):
                            log.append('BUILT %s [%s] (native AutoLayer)' % (name, master))
                        else:
                            ly.autoLayer = False
                            log.append('EMPTY %s [%s]: native recipe did not build artwork' % (name, master))
                    except Exception as exc:
                        log.append('REVIEW native build %s [%s]: %s' % (name, master, exc))
                if encoding(font) != expected:
                    raise RuntimeError('Unicode changed during native build')
        except Exception as exc:
            log.append('STOP %s U+%04X: %s' % (name, cp, exc))
            log.append('A slot may already exist. Scan again to resume; no automatic Save.')
            return dict(passed=passed, skipped=skipped, attempted=attempted, ok=False, log='\n'.join(log))
    return dict(passed=passed, skipped=skipped, attempted=attempted, ok=True, log='\n'.join(log))
