# -*- coding: utf-8 -*-
#FLM: NghiaType Glyph Studio | modular recipe engine
"""Glyph Studio module for FontLab 8 (Python 3 / FontLab fl* API).

Does not import or modify Kerning, OpenType, or original Glyph Studio engine.
No I/O, Save, Compile, or automatic font changes on import/preview.
Build primitives are those demonstrated by the supplied Alpha 09 engine:
flPackage.addGlyph, flGlyph.findLayerCreate, flLayer.recipe/autoLayer/buildAuto.
Multi-master and extra aliases MUST be verified in a real FontLab font.
"""
from __future__ import print_function
import re
import unicodedata

# Shared read-only Latin data, loaded by path for FontLab's PythonQt macro host.
import importlib.util as _latin_import
import os as _latin_os
_latin_spec = _latin_import.spec_from_file_location('_nghiatype_latin', _latin_os.path.join(_latin_os.path.dirname(_latin_os.path.dirname(_latin_os.path.abspath(__file__))), 'GlyphLatin.py'))
latin = _latin_import.module_from_spec(_latin_spec)
_latin_spec.loader.exec_module(latin)

_lig_spec = _latin_import.spec_from_file_location('_nghiatype_ligature_names', _latin_os.path.join(_latin_os.path.dirname(_latin_os.path.dirname(_latin_os.path.abspath(__file__))), 'LigatureNames.py'))
ligature = _latin_import.module_from_spec(_lig_spec)
_lig_spec.loader.exec_module(ligature)

ENGINE_VERSION = '1.9.5 Glyph Studio module 2'
VALID_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_.-]*$')
TONE_MARKS = (('', ''), ('grave', '\u0300'), ('acute', '\u0301'),
              ('tilde', '\u0303'), ('hoi', '\u0309'), ('dotbelow', '\u0323'))
HORN_CHARACTERS = {'Ohorn': '\u01A0', 'ohorn': '\u01A1',
                   'Uhorn': '\u01AF', 'uhorn': '\u01B0'}
ACCENT_SERIES = {
    'A': (('', ''), ('circumflex', '\u0302'), ('breve', '\u0306')),
    'E': (('', ''), ('circumflex', '\u0302')),
    'I': (('', ''),),
    'O': (('', ''), ('circumflex', '\u0302'), ('horn', '\u031b')),
    'U': (('', ''), ('horn', '\u031b')),
    'Y': (('', ''),),
}
# Default mark recipes reflect the original user's FontLab alias.dat conventions;
# when a composite mark is absent, fall back to individual marks if present.
MARKS = {
    'grave': ('gravecomb', 'grave', 'uni0300'),
    'acute': ('acutecomb', 'acute', 'uni0301'),
    'tilde': ('tildecomb', 'tilde', 'uni0303'),  # fixed ytilde typo
    'hoi': ('hookabovecomb', 'hookabove', 'hoicomb', 'hoi', 'uni0309'),
    'dotbelow': ('dotbelow', 'dotbelowcomb', 'uni0323'),
    'circumflex': ('circumflexcomb', 'circumflex', 'uni0302'),
    'breve': ('brevecomb', 'breve', 'uni0306'),
    'horn': ('horncomb', 'horn', 'uni031B', 'uni031b'),
    'dieresis': ('dieresiscomb', 'dieresis', 'uni0308'),
    'ring': ('ringcomb', 'ring', 'uni030A'),
    'caron': ('caroncomb', 'caron', 'uni030C'),
    'cedilla': ('cedillacomb', 'cedilla', 'uni0327'),
    'ogonek': ('ogonekcomb', 'ogonek', 'uni0328'),
    'macron': ('macroncomb', 'macron', 'uni0304'),
    'dotaccent': ('dotaccentcomb', 'dotaccent', 'uni0307'),
    'commaaccent': ('commabelowcomb', 'commaaccentcomb', 'uni0326'),
    'hungarumlaut': ('hungarumlautcomb', 'hungarumlaut', 'uni030B'),
}


def value(obj, name, default=None):
    try:
        v = getattr(obj, name)
        return v() if callable(v) else v
    except Exception:
        return default


def glyph(pkg, name):
    try:
        item = pkg.findName(name)
        if item is not None and str(value(item, 'name', '')) == name:
            return item
    except Exception:
        pass
    return None


def glyph_names(font):
    try:
        return {str(value(g, 'name', '')) for g in font.glyphs}
    except Exception:
        raise RuntimeError('Cannot read FontLab glyph inventory')


def master_names(pkg, base_glyph):
    """Prefer real package masters; never assume that the master is DISPLAY."""
    names = list(value(pkg, 'masters', ()) or value(pkg, 'fontLayerOrder', ()) or ())
    names = [str(x) for x in names if str(x)]
    count = value(pkg, 'mastersCount', None)
    if not names:
        names = [str(value(l, 'name', '')) for l in (value(base_glyph, 'layers', ()) or ())
                 if bool(value(l, 'isMasterLayer', False)) and not bool(value(l, 'isService', False))]
    if not names:
        raise RuntimeError('Cannot find any FontLab master layers')
    if len(names) != len(set(names)) or (isinstance(count, int) and count > 0 and len(names) != count):
        raise RuntimeError('FontLab master names/count inconsistent; inspect this font')
    return tuple(names)


def selected_masters(pkg, base_glyph, all_masters):
    names = master_names(pkg, base_glyph)
    if all_masters:
        return names
    active = str(value(pkg, 'getLayerName', '') or value(pkg, 'master', '') or '')
    return (active,) if active in names else (names[0],)


def layer(g, master_name):
    if g is None:
        return None
    try:
        found = [l for l in g.layers if str(value(l, 'name', '')) == master_name
                 and bool(value(l, 'isMasterLayer', False))
                 and not bool(value(l, 'isService', False))]
        return found[0] if len(found) == 1 else None
    except Exception:
        return None


def fresh_layer(ly):
    if ly is None:
        return True
    try:
        return (len(ly.shapes) == 0 and len(ly.anchors) == 0 and
                str(value(ly, 'recipe', '') or '') == '' and
                not bool(value(ly, 'autoLayer', False)))
    except Exception:
        return False


def refs(ly, max_shapes=300):
    """Read component names, including components inside composite containers."""
    if ly is None:
        return None
    result = []
    seen = [0]
    def walk(shape, depth):
        seen[0] += 1
        if seen[0] > max_shapes or depth > 10:
            raise RuntimeError('component traversal exceeded')
        if bool(value(shape, 'isComponent', False)):
            part = value(value(shape, 'shapeData', None), 'componentGlyph', None)
            if part is not None:
                result.append(str(part))
        if bool(value(shape, 'isComposite', False)):
            for sub in value(shape, 'includesList', ()) or ():
                walk(sub, depth + 1)
    try:
        for s in ly.shapes:
            walk(s, 0)
        return result
    except Exception:
        return None


def layer_signature(ly):
    if ly is None:
        return None
    try:
        return (str(value(ly, 'name', '')), bool(value(ly, 'isMasterLayer', False)),
                bool(value(ly, 'autoLayer', False)), str(value(ly, 'recipe', '') or ''),
                len(ly.shapes), tuple(sorted(str(value(a, 'name', '')) for a in ly.anchors)),
                tuple(refs(ly) or ()))
    except Exception:
        return ('UNREADABLE',)


def glyph_signature(g):
    if g is None:
        return None
    try:
        return tuple(sorted(layer_signature(l) for l in g.layers))
    except Exception:
        return ('UNREADABLE',)


def unicodes_of(g):
    if g is None:
        return set()
    points = value(g, 'unicodes', None)
    if points is None:
        points = [value(g, 'unicode', None)]
    try:
        return {int(x) for x in points if isinstance(x, int) and x > 0}
    except Exception:
        return set()


def unicode_glyph_map(pkg, names):
    found = {}
    for n in sorted(names):
        for cp in unicodes_of(glyph(pkg, n)):
            found.setdefault(cp, n)
    return found


def character_for_base(base, g):
    known = {'idotless': 'i', 'Idotless': 'I'}
    known.update(HORN_CHARACTERS)
    if base in known:
        return known[base]
    if len(base) == 1 and base.upper() in ACCENT_SERIES:
        return base
    for cp in sorted(unicodes_of(g)):
        c = chr(cp)
        if c.upper() in ACCENT_SERIES or c in HORN_CHARACTERS.values():
            return c
    try:
        if re.match(r'^uni[0-9A-Fa-f]{4}$', base):
            c = chr(int(base[3:], 16))
        elif re.match(r'^u[0-9A-Fa-f]{4,6}$', base):
            c = chr(int(base[1:], 16))
        else:
            c = ''
        return c if c.upper() in ACCENT_SERIES or c in HORN_CHARACTERS.values() else ''
    except Exception:
        return ''


def preferred_name(uni, preferred, inv, cpmap, base):
    cp = ord(uni)
    existing = cpmap.get(cp)
    if existing and '.' not in existing:
        return existing
    for name in (preferred, 'uni%04X' % cp, 'u%04X' % cp):
        if name in inv:
            return name
    if base.startswith('uni'):
        return 'uni%04X' % cp
    if re.match(r'^u[0-9A-Fa-f]{4,6}$', base):
        return 'u%04X' % cp
    return preferred


def candidates_for(base, base_character, pkg, inv):
    """132 Vietnamese combining-mark forms; Dcroat requires an outline, not a mark."""
    cc = base_character.upper()
    cpmap = unicode_glyph_map(pkg, inv)
    choices = []
    is_horn_base = base_character in HORN_CHARACTERS.values()
    if not is_horn_base and cc not in ACCENT_SERIES:
        return choices
    series = (('', ''),) if is_horn_base else ACCENT_SERIES[cc]
    name_stem = base if is_horn_base else base_character
    for accent, accent_cp in series:
        for tone, tone_cp in TONE_MARKS:
            if not accent and not tone:
                continue
            named = name_stem + accent + tone
            composed = unicodedata.normalize('NFC', base_character + accent_cp + tone_cp)
            if len(composed) != 1:
                continue
            source = preferred_name(composed, named, inv, cpmap, base)
            choices.append((source, accent, tone))
    return choices


# Language groups are determined from Unicode decomposition, not demo rows.
# The region labels are practical character groups, not a claim that a fixed
# number of glyphs exists in the active font.
COMBINING_NAMES = {
    '\u0300': 'grave', '\u0301': 'acute', '\u0302': 'circumflex',
    '\u0303': 'tilde', '\u0304': 'macron', '\u0306': 'breve',
    '\u0307': 'dotaccent', '\u0308': 'dieresis', '\u0309': 'hoi',
    '\u030A': 'ring', '\u030B': 'hungarumlaut', '\u030C': 'caron',
    '\u0323': 'dotbelow', '\u0326': 'commaaccent',
    '\u0327': 'cedilla', '\u0328': 'ogonek',
}
# Do not claim Turkish has 14 generated glyphs. These are the precomposed
# combinations among its alphabet that have combining-mark decompositions.
TURKISH_PRECOMPOSED = set('\u00c7\u00e7\u011e\u011f\u0130\u00d6\u00f6\u015e\u015f\u00dc\u00fc')


def character_for_language(base, glyph_obj, language):
    if language == 'vi':
        return character_for_base(base, glyph_obj)
    allowed = latin.base_characters(language)
    points = unicodes_of(glyph_obj)
    if points:
        return next((chr(cp) for cp in sorted(points) if chr(cp) in allowed), '')
    if base in allowed:
        return base
    cp = latin.codepoint(base)
    return chr(cp) if cp is not None and chr(cp) in allowed else ''


def accented_name(uni, base, modifiers):
    """AGLFN-like names for conventional combining marks; not arbitrary guesses."""
    cp_name = unicodedata.name(uni, '')
    if ' WITH ' not in cp_name or not modifiers:
        return 'uni%04X' % ord(uni)
    # Complex Unicode names are represented using their defined combining
    # mark sequence; prefer an existing Unicode-encoded glyph if present.
    suffix = ''.join(modifiers)
    return base + suffix


def candidates_for_language(base, base_character, pkg, inv, language='vi'):
    if language == 'vi':
        return candidates_for(base, base_character, pkg, inv)
    if language not in dict(latin.FILTER_GROUPS):
        raise RuntimeError('Unsupported language set: ' + str(language))
    if not base_character or len(base_character) != 1 or base_character not in latin.base_characters(language):
        return []
    result, cpmap, seen = [], unicode_glyph_map(pkg, inv), set()
    for cp, (letter, modifiers, preferred) in sorted(latin.RECORDS.items()):
        if letter != base_character or not modifiers or not latin.group_contains(cp, language):
            continue
        c = chr(cp)
        conventional = letter + ''.join(modifiers)
        # Honor conventional names already in the font, otherwise use AGL or uniXXXX.
        fallback = conventional if conventional in inv and latin.codepoint(conventional) == cp else preferred
        target = preferred_name(c, fallback, inv, cpmap, base)
        points = unicodes_of(glyph(pkg, target)) if target in inv else set()
        if points and cp not in points:
            continue  # a name match must never override contradictory Unicode
        if target in seen or target == base:
            continue
        seen.add(target)
        result.append((target, modifiers[0], modifiers[1] if len(modifiers) == 2 else ''))
    return result

# Extend aliases from Unicode; prefer explicit combining glyph names over spacing marks.
for _cp, _mark in latin.MARK_NAMES.items():
    if _mark not in MARKS:
        MARKS[_mark] = (_mark+'comb', 'uni%04X'%ord(_cp))
    else:
        MARKS[_mark] = tuple(dict.fromkeys(MARKS[_mark] + ('uni%04X'%ord(_cp), 'uni%04x'%ord(_cp))))

def language_tags_for(pkg, name):
    cps = unicodes_of(glyph(pkg, name))
    return tuple(dict.fromkeys(t for cp in sorted(cps) for t in latin.tags(cp))) if cps else latin.name_tags(name)

# A suffix is a glyph-name suffix, not a hard-coded OpenType feature tag.
MARK_SUFFIX = re.compile(r'^(?:\.[A-Za-z0-9_-]+)+$')
STACKED_ACCENTS = ('circumflex', 'breve')
STACKED_TONES = ('grave', 'acute', 'tilde', 'hoi')


def _stack_roots(accent, tone):
    left = accent + 'comb'
    right = 'hookabovecomb' if tone == 'hoi' else tone + 'comb'
    return left, right, left + '_' + right, left + right


def discover_mark_suffixes(names):
    """Discover suffixes only on recognized mark glyph names, never letters."""
    roots = {name for aliases in MARKS.values() for name in aliases}
    roots.update(('caroncomb.alt', 'commaaccentcomb.alt'))
    for a in STACKED_ACCENTS:
        for t in STACKED_TONES:
            roots.update(_stack_roots(a, t)[2:])
    result = set()
    for name in names:
        name = str(name)
        if '.' not in name:
            continue
        # Historical stacks used left.suffixright.suffix (no underscore).
        legacy_suffix = ''
        for a in STACKED_ACCENTS:
            for t in STACKED_TONES:
                left, right, _, _ = _stack_roots(a, t)
                if name.startswith(left + '.') and right + '.' in name:
                    tail = name.rsplit(right, 1)[-1]
                    if MARK_SUFFIX.fullmatch(tail) and name == left + tail + right + tail:
                        legacy_suffix = tail
                        break
            if legacy_suffix:
                break
        if legacy_suffix:
            result.add(legacy_suffix)
            continue
        if name in roots:
            continue
        # Longest recognized root keeps dedicated Latin .alt drawings intact.
        parts = name.split('.')
        for i in range(len(parts) - 1, 0, -1):
            if '.'.join(parts[:i]) in roots:
                suffix = '.' + '.'.join(parts[i:])
                if MARK_SUFFIX.fullmatch(suffix):
                    result.add(suffix)
                    break
    return sorted(result, key=lambda v: (v.casefold(), v))


def valid_tone_style(style):
    if style in ('auto', 'hoi', 'hookabove', 'case_auto', 'case_force'):
        return True
    if not isinstance(style, str):
        return False
    mode, sep, suffix = style.partition(':')
    return bool(sep and mode in ('suffix_upper', 'suffix_all') and MARK_SUFFIX.fullmatch(suffix))


def selected_mark_suffix(style, base):
    if style == 'case_force' or (style == 'case_auto' and base[:1].isupper()):
        return '.case'
    mode, _, suffix = style.partition(':')
    if valid_tone_style(style) and (mode == 'suffix_all' or
                                  (mode == 'suffix_upper' and base[:1].isupper())):
        return suffix
    return ''


def pick_mark(mark, inv, tone_style='auto', auto_horn=True, use_case=False, suffix=''):
    options = list(MARKS[mark])
    if mark == 'hoi' and tone_style == 'hoi':
        options = ['hoi', 'hoicomb', 'hookabovecomb', 'hookabove', 'uni0309']
    if mark == 'hoi' and tone_style == 'hookabove':
        options = ['hookabovecomb', 'hookabove', 'hoicomb', 'hoi', 'uni0309']
    if mark == 'horn' and not auto_horn:
        options = ['horn', 'horncomb', 'uni031B', 'uni031b']
    suffix = suffix or ('.case' if use_case else '')
    if suffix:
        options = [name + suffix for name in options if name + suffix in inv] + options
    return next((s for s in options if s in inv), options[0])


def stacked_mark_name(accent, tone, inv, use_case=False, suffix='', fallback=True):
    """Prefer current alias/encoding names; accept existing legacy drawings."""
    if accent not in STACKED_ACCENTS or tone not in STACKED_TONES:
        return None
    left, right, canonical, legacy = _stack_roots(accent, tone)
    suffix = suffix or ('.case' if use_case else '')
    candidates = ((canonical + suffix, legacy + suffix, left + suffix + right + suffix)
                  if suffix else ())
    if fallback:
        candidates += (canonical, legacy)
    return next((name for name in candidates if name in inv), None)


def direct_recipe(names):
    """Serialize glyph names, not Legacy recipe operators."""
    if not all(VALID_NAME.fullmatch(name) for name in names):
        raise ValueError('Invalid direct recipe glyph name')
    return '+'.join("'" + name + "'" if '_' in name else name for name in names)


# Canonically decomposed Latin i/j accents above the letter replace its dot.
DOTLESS_ALIASES = {'i': ('dotlessi', 'idotless', 'uni0131', 'u0131'),
                   'j': ('dotlessj', 'jdotless', 'uni0237', 'u0237')}
DOTTED_ALIASES = {'i': ('i', 'uni0069', 'u0069'), 'j': ('j', 'uni006A', 'uni006a', 'u006A', 'u006a')}
ABOVE_DOT_MARKS = frozenset(('grave', 'acute', 'circumflex', 'tilde', 'macron', 'breve',
                             'dotaccent', 'dieresis', 'hoi', 'ring', 'hungarumlaut', 'caron',
                             'doublegrave', 'invertedbreve'))


def dotless_letter(base):
    stem = base.split('.', 1)[0]
    return next((letter for letter, names in DOTLESS_ALIASES.items() if stem in names), '')


def recipe_base_for(base, accent, tone, inv, character=None):
    stem, sep, tail = base.partition('.')
    letter = character or next((c for c, names in DOTTED_ALIASES.items() if stem in names), '')
    if letter not in DOTLESS_ALIASES or not ({accent, tone} & ABOVE_DOT_MARKS):
        return base
    if dotless_letter(base) == letter:
        return base
    suffix = sep + tail
    choices = [name + suffix for name in DOTLESS_ALIASES[letter]]
    # Missing alternate artwork is a review item, never a regular-base fallback.
    return next((name for name in choices if name in inv), choices[0])


def recipe_tokens(recipe):
    base = recipe.split('+', 1)[0].strip("'")
    return parse_direct(recipe, base)


def _dotless_base_ready(pkg, master, base):
    source = layer(glyph(pkg, base), master)
    return source is not None and bool(value(source, 'shapes', ()))


def make_recipe(base, accent, tone, inv, tone_style='auto', auto_horn=True, character=None):
    """Try an existing stacked mark; respect an explicitly selected suffix."""
    pieces = []
    letter = base.split('.', 1)[0]
    suffix = selected_mark_suffix(tone_style, base)
    special = ()
    if accent == 'caron' and letter in ('d', 't', 'l', 'L'):
        special = ('caroncomb.alt.case', 'caroncomb.alt') if letter == 'L' else ('caroncomb.alt',)
    elif accent == 'cedilla' and letter in ('G','g','K','k','L','l','N','n','R','r'):
        special = (('commaaccentcomb.alt',) if letter == 'g' else
                   ('commaaccentcomb.case','commaaccentcomb') if letter.isupper() else ('commaaccentcomb',))
    elif accent == 'commaaccent' and letter in ('S','s','T','t'):
        special = ('commaaccentcomb.case','commaaccentcomb') if letter.isupper() else ('commaaccentcomb',)
    if special and not tone:
        # Only try suffixes on the dedicated drawing, never substitute an
        # ordinary caron/cedilla for a special Latin correction.
        custom = tuple(mark + suffix for mark in special if not mark.endswith('.case')) if suffix and tone_style.startswith('suffix_') else ()
        return direct_recipe([base, next((mark for mark in custom + special if mark in inv), special[0])])
    a = pick_mark(accent, inv, tone_style, auto_horn, suffix=suffix) if accent else ''
    t = pick_mark(tone, inv, tone_style, auto_horn, suffix=suffix) if tone else ''
    if a and t and tone != 'dotbelow':
        # A suffixed individual mark must not be silently replaced by an
        # unsuffixed stack. Use a matching suffixed stack if it exists.
        custom_parts = bool(suffix and (a.endswith(suffix) or t.endswith(suffix)))
        # Preserve legacy API semantics for old case_* callers.
        explicit = tone_style.startswith('suffix_')
        candidate = stacked_mark_name(accent, tone, inv, suffix=suffix,
                                      fallback=not (explicit and custom_parts)) or a + t
        if candidate in inv:
            pieces = [candidate]
        else:
            pieces = [a, t]
    else:
        pieces = [s for s in (a, t) if s]
    return direct_recipe([recipe_base_for(base, accent, tone, inv, character)] + pieces)


def remap_source_marks(recipe, alt, inv, tone_style, auto_horn=True):
    """Explicit suffix selection affects new alternate recipes, not sources.

    Keep unknown/custom components verbatim; only substitute recognized marks.
    """
    suffix = selected_mark_suffix(tone_style, alt)
    if not suffix or not tone_style.startswith('suffix_'):
        return recipe
    tokens = parse_direct(recipe, alt)
    if not tokens:
        return recipe
    result = [alt]
    for token in tokens[1:]:
        # Preserve special Latin correction shapes when changing suffix.
        special = next((r for r in ('caroncomb.alt', 'commaaccentcomb.alt')
                        if token == r or token.startswith(r + '.')), None)
        if special:
            result.append(special + suffix if special + suffix in inv else token)
            continue
        stack = next(((a, t) for a in STACKED_ACCENTS for t in STACKED_TONES
                      if any(token == r or token.startswith(r + '.')
                             for r in _stack_roots(a, t)[2:]) or
                      (token.startswith(_stack_roots(a, t)[0] + '.') and
                       any(token == _stack_roots(a, t)[0] + old + _stack_roots(a, t)[1] + old
                           for old in discover_mark_suffixes((token,))))), None)
        if stack:
            a, t = stack
            custom = stacked_mark_name(a, t, inv, suffix=suffix, fallback=False)
            if custom:
                result.append(custom)
                continue
            parts = [pick_mark(k, inv, tone_style, auto_horn, suffix=suffix) for k in stack]
            if all(p in inv for p in parts) and any(p.endswith(suffix) for p in parts):
                result.extend(parts)
            else:
                result.append(token)
            continue
        # Prefer exact root/suffix first, then equivalent known aliases.
        mark = next((k for k, roots in MARKS.items() if any(
            token == r or token.startswith(r + '.') for r in roots)), None)
        if mark:
            root = next((r for r in sorted(MARKS[mark], key=len, reverse=True)
                         if token == r or token.startswith(r + '.')), '')
            exact = root + suffix
            candidate = exact if exact in inv else pick_mark(mark, inv, tone_style, auto_horn, suffix=suffix)
            result.append(candidate if candidate.endswith(suffix) and candidate in inv else token)
        else:
            result.append(token)
    return direct_recipe(result)


def parse_direct(text, base):
    if not isinstance(text, str) or text != text.strip() or any(c.isspace() for c in text):
        return None
    raw = text.split('+')
    if not 2 <= len(raw) <= 8:
        return None
    tokens = [t[1:-1] if t.startswith("'") and t.endswith("'") else t for t in raw]
    # Also read old unquoted names for migration; never emit them anew.
    if tokens[0] != base or not all(VALID_NAME.fullmatch(t) for t in tokens):
        return None
    return tokens


def direct_from_source(source_layer, source_base, alternate):
    recipe = value(source_layer, 'recipe', None)
    parsed = parse_direct(recipe, source_base)
    if parsed:
        # An unquoted underscore is ambiguous in Legacy syntax. Only
        # migrate recognized stacked marks; do not reinterpret arbitrary joins.
        for raw, name in zip(recipe.split('+'), parsed):
            if '_' in name and not raw.startswith("'") and not _is_stack_name(name):
                return None, None
        return direct_recipe([alternate] + parsed[1:]), recipe
    return None, None


def _same_mark_alias(left, right):
    """Only known aliases for the SAME combining mark are equivalent."""
    if left == right:
        return True
    return any(left in variants and right in variants for variants in MARKS.values())


def _verified_alias_recipe(target_layer, old, proposed, alt):
    """Respect a working Auto Layer even when mark aliases use different names.

    Require the same base, same number/order of marks, a confirmed alternate
    component, AND actual mark components in the finished layer. Never infer
    that an arbitrary different recipe or manually drawn glyph is a match.
    """
    if not bool(value(target_layer, 'autoLayer', False)):
        return False
    before = parse_direct(old, alt)
    after = parse_direct(proposed, alt)
    if not before or not after or len(before) != len(after):
        return False
    if not all(_same_mark_alias(a, b) for a, b in zip(before[1:], after[1:])):
        return False
    components = refs(target_layer)
    if not components or components.count(alt) != 1 or len(components) < 2:
        return False
    other_parts = [x for x in components if x != alt]
    return direct_stack_verified(target_layer, proposed, alt) and all(any(_same_mark_alias(mark, part) for part in other_parts)
               for mark in after[1:])


def _mark_identity(token):
    """Recognize mark roles independently of user-defined naming suffixes."""
    def matches(root):
        return token == root or (token.startswith(root + '.') and
                                 MARK_SUFFIX.fullmatch(token[len(root):]))
    for special in ('caroncomb.alt', 'commaaccentcomb.alt'):
        if matches(special):
            return (special,)
    for accent in STACKED_ACCENTS:
        for tone in STACKED_TONES:
            left, right, canonical, legacy = _stack_roots(accent, tone)
            if matches(canonical) or matches(legacy):
                return (accent, tone)
            if token.startswith(left + '.') and right in token:
                tail = token.rsplit(right, 1)[-1]
                if MARK_SUFFIX.fullmatch(tail) and token == left + tail + right + tail:
                    return (accent, tone)
    # Prefer the longest known root, including Unicode aliases.
    roots = sorted(((root, mark) for mark, names in MARKS.items() for root in names),
                   key=lambda pair: -len(pair[0]))
    for root, mark in roots:
        if matches(root):
            return (mark,)
    return None


def _is_stack_name(name):
    role = _mark_identity(name)
    return bool(role and len(role) == 2 and role[0] in STACKED_ACCENTS and role[1] in STACKED_TONES)


def direct_stack_verified(ly, recipe, base):
    """Check direct references for stacked marks, not nested descendants."""
    tokens = parse_direct(recipe, base)
    if not tokens or not (dotless_letter(base) or any(_is_stack_name(t) for t in tokens[1:])):
        return True
    parts = []
    def walk(shape, depth):
        if depth > 10:
            raise RuntimeError('Component nesting exceeded')
        if value(shape, 'isComponent', False):
            name = value(value(shape, 'shapeData', None), 'componentGlyph', None)
            if not name:
                raise RuntimeError('Missing component reference')
            parts.append(str(name))
            return
        if value(shape, 'isComposite', False):
            for child in value(shape, 'includesList', ()) or ():
                walk(child, depth + 1)
    try:
        for shape in ly.shapes:
            walk(shape, 0)
        return parts == tokens
    except Exception:
        return False


def _mark_roles(tokens):
    roles = []
    for token in tokens:
        part = _mark_identity(token)
        if part is None:
            return None
        roles.extend(part)
    return tuple(roles)


def _can_update_recipe(ly, proposed, base):
    """Opt-in mark recipe changes use the recipe, not the current shape layout.

    A valid direct recipe with the same base and mark roles is enough to
    offer an update, regardless of the old Auto Layer state. An empty or
    unrelated recipe remains protected. Apply explicitly rebuilds the layer.
    """
    old = str(value(ly, 'recipe', '') or '')
    before, after = parse_direct(old, base), parse_direct(proposed, base)
    # Only explicitly selected Auto Layers can change a dotted base to dotless.
    if not before and after and dotless_letter(base) and bool(value(ly, 'autoLayer', False)):
        prior = recipe_tokens(old)
        letter = dotless_letter(base)
        if prior:
            stem, sep, suffix = prior[0].partition('.')
            if (stem in DOTTED_ALIASES[letter] and sep + suffix == base[len(base.split('.', 1)[0]):]
                    and _mark_roles(prior[1:]) and _mark_roles(prior[1:]) == _mark_roles(after[1:])
                    and set(_mark_roles(after[1:])) & ABOVE_DOT_MARKS):
                return True
    if old == proposed or not before or not after:
        return False
    # Offer a quote-only repair for the old stacked-mark bug, but only
    # for Auto Layers, never for manually edited artwork.
    if (before == after and direct_recipe(after) == proposed and
            any(_is_stack_name(t) and '_' in t for t in after[1:]) and
            old != direct_recipe(before)):
        return bool(value(ly, 'autoLayer', False))
    roles = _mark_roles(before[1:])
    return bool(roles and roles == _mark_roles(after[1:]) and
                any('.' in token for token in before[1:] + after[1:]))


def _update_state(pkg, master, ly, proposed, base, state, reason, target):
    if state != 'REVIEW' or not _can_update_recipe(ly, proposed, base):
        return state, reason
    tokens = parse_direct(proposed, base)
    if target in tokens:
        return state, reason
    for token in (tokens if dotless_letter(base) else tokens[1:]):
        part = layer(glyph(pkg, token), master)
        if part is None or not value(part, 'shapes', None):
            return 'REVIEW', 'Missing mark artwork: ' + token
    return 'UPDATE_RECIPE', 'Mark recipe update available; select this row to approve'


def master_state(target_layer, proposed, source, alt, allow_source_link):
    if target_layer is None or fresh_layer(target_layer):
        return 'FILL_BLANK', ''
    old = str(value(target_layer, 'recipe', '') or '')
    comp = refs(target_layer)
    if old == proposed and bool(value(target_layer, 'autoLayer', False)) and comp and comp.count(alt) == 1 and len(comp) >= 2 and direct_stack_verified(target_layer, proposed, alt):
        return 'MATCHING', ''
    if old != proposed and _verified_alias_recipe(target_layer, old, proposed, alt):
        return 'MATCHING', 'mark aliases equivalent; existing working recipe preserved'
    # Incomplete recipe from interrupted Apply: allow rebuilding only if no shapes.
    if old == proposed and bool(value(target_layer, 'autoLayer', False)) and not value(target_layer, 'shapes', []):
        return 'FILL_BLANK', 'incomplete Auto Layer; retry buildAuto'
    if old == source and bool(value(target_layer, 'autoLayer', False)):
        return ('SOURCE_LINK' if allow_source_link else 'REVIEW'), 'existing source-linked recipe'
    return 'REVIEW', 'hand-drawn or custom target preserved'


def plan_family(pkg, inv, base, alt, masters, allow_source_link=False,
                create_sources=False, auto_horn=True, tone_style='auto', language='vi'):
    if not (isinstance(base, str) and isinstance(alt, str) and
            VALID_NAME.fullmatch(base) and VALID_NAME.fullmatch(alt) and
            alt.startswith(base + '.') and len(alt) > len(base) + 1):
        raise RuntimeError('Invalid glyph family: %s -> %s' % (base, alt))
    bg = glyph(pkg, base)
    ag = glyph(pkg, alt)
    if bg is None or ag is None:
        raise RuntimeError('Base/alternate glyph missing: %s -> %s' % (base, alt))
    character = character_for_language(base, bg, language)
    if not character:
        raise RuntimeError('Family %s has no supported Latin Unicode' % base)
    for m in masters:
        if layer(bg, m) is None or layer(ag, m) is None:
            raise RuntimeError('Base/alternate layer unavailable for master %s (%s)' % (m, base))
    suffix = alt[len(base):]
    result = []
    for source, accent, tone in candidates_for_language(base, character, pkg, inv, language):
        target = source + suffix
        sg, tg = glyph(pkg, source), glyph(pkg, target)
        per_master = {}
        source_recipes = {}
        proposed_recipes = {}
        warnings = []
        recipe_base = recipe_base_for(alt, accent, tone, inv, character)
        source_base = recipe_base_for(base, accent, tone, inv, character)
        for m in masters:
            sl = layer(sg, m)
            tl = layer(tg, m)
            direct, original = direct_from_source(sl, source_base, recipe_base)
            if not direct and source_base != base:
                direct, original = direct_from_source(sl, base, recipe_base)
            # Default: preserve working per-master source recipes. Explicit
            # suffix selection remaps recognized marks in the new alternate only.
            # Derive a direct alternate recipe if no accented source exists.
            recipe = (remap_source_marks(direct, recipe_base, inv, tone_style, auto_horn) if direct
                      else make_recipe(alt, accent, tone, inv, tone_style, auto_horn, character))
            src_recipe = make_recipe(base, accent, tone, inv, tone_style, auto_horn, character) if source_base != base else (original or make_recipe(base, accent, tone, inv, tone_style, auto_horn))
            if recipe_base != alt and (recipe_base not in inv or not _dotless_base_ready(pkg, m, recipe_base)):
                state, reason = 'REVIEW', 'Missing dotless base artwork: ' + recipe_base
            elif not parse_direct(recipe, recipe_base):
                state, reason = 'REVIEW', 'Invalid remapped recipe'
            elif (recipe_base != alt or language != 'vi' or tone_style.startswith('suffix_')) and any(
                    t not in inv for t in parse_direct(recipe, recipe_base)[1:]):
                state, reason = 'REVIEW', 'Missing mark glyph(s)'
            elif sg is not None and sl is None and create_sources:
                state, reason = 'REVIEW', 'Existing accented source master unreadable'
            else:
                state, reason = master_state(tl, recipe, source, recipe_base, allow_source_link)
                state, reason = _update_state(pkg, m, tl, recipe, recipe_base, state, reason, target)
            per_master[m] = dict(status=state, reason=reason, old=value(tl, 'recipe', '') if tl else '',
                                 recipe=recipe, source_recipe=src_recipe)
            source_recipes[m] = src_recipe
            proposed_recipes[m] = recipe
            if reason:
                warnings.append('%s: %s' % (m, reason))
        states = set(x['status'] for x in per_master.values())
        if 'REVIEW' in states:
            status = 'REVIEW'
        elif states <= {'MATCHING'}:
            status = 'MATCHING'
        elif 'UPDATE_RECIPE' in states:
            status = 'REVIEW' if 'SOURCE_LINK' in states and not allow_source_link else 'UPDATE_RECIPE'
        elif states <= {'MATCHING', 'SOURCE_LINK'}:
            status = 'SOURCE_LINK'
        elif tg is None:
            status = 'CREATE_TARGET'
        else:
            status = 'FILL_BLANK'
        row = dict(base=base, alt=alt, recipe_base=recipe_base, source_base=source_base, source=source, target=target, language_tags=language_tags_for(pkg, source),
                   source_unicode=composed_codepoint(character, accent, tone, language),
                   source_missing=sg is None, create_source=bool(create_sources and sg is None),
                   proposal=proposed_recipes[masters[0]],
                   source_recipe=source_recipes[masters[0]],
                   proposals=proposed_recipes, sources=source_recipes,
                   layers=per_master, status=status, reason='; '.join(warnings),
                   old=per_master[masters[0]]['old'])
        result.append(row)
    return result


def _font_context():
    import fontlab as fl
    font = fl.CurrentFont()
    if font is None:
        raise RuntimeError('Open a font in FontLab before Scan')
    return fl, font, fl.flPackage(font)


def identity(font, pkg):
    # FontGate id is stable across flPackage wrappers; path may be blank for new fonts.
    return (value(pkg, 'fgId', None), str(value(font, 'path', '') or ''),
            str(value(pkg, 'fileName', '') or ''))


def planned_rows(pkg, inv, families, masters, **options):
    result = []
    seen = {}
    selected_alternates = {a for b, a in families}
    for base, alt in families:
        for r in plan_family(pkg, inv, base, alt, masters, **options):
            if r['target'] in selected_alternates:
                # Never transform an alternate glyph that the designer selected
                # as an independent base for another family.
                r['status'] = 'REVIEW'
                r['reason'] = 'Selected alternate base is preserved'
            if r['target'] in seen:
                old = seen[r['target']]
                if old['proposals'] != r['proposals']:
                    # More specific family (e.g. Ohorn.001 rather than O.001)
                    # owns horn+tone targets when both bases were selected.
                    # No global Apply lock for two overlapping families.
                    if len(r['base']) > len(old['base']):
                        result[result.index(old)] = r
                        seen[r['target']] = r
                    elif len(r['base']) == len(old['base']):
                        old['status'] = 'REVIEW'
                        old['reason'] = 'Conflicting recipes from selected families'
                    continue
                continue
            seen[r['target']] = r
            result.append(r)
    return result


def writable(rows, allow_source_link):
    return [r for r in rows if r['status'] in ('CREATE_TARGET', 'FILL_BLANK') or
            r['status'] == 'UPDATE_RECIPE' or
            (r['status'] == 'SOURCE_LINK' and allow_source_link)]


def gui_preview(families, max_targets=None, allow_source_link=False, create_sources=False,
                all_masters=True, auto_horn=True, tone_style='auto', language='vi'):
    """Read-only. A single Scan covers as many families and targets as selected."""
    if not valid_tone_style(tone_style):
        raise RuntimeError('Unknown tone mode: ' + str(tone_style))
    if not isinstance(families, (list, tuple)) or not families:
        raise RuntimeError('Choose at least one glyph family')
    families = [tuple(x) for x in families]
    if len(set(families)) != len(families) or any(len(x) != 2 for x in families):
        raise RuntimeError('Duplicate/invalid family selection')
    fl, font, pkg = _font_context()
    inv = glyph_names(font)
    base = glyph(pkg, families[0][0])
    names = selected_masters(pkg, base, all_masters)
    # Single consistent list of selected masters for every chosen family.
    options = dict(allow_source_link=bool(allow_source_link),
                   create_sources=bool(create_sources), auto_horn=bool(auto_horn),
                   tone_style=tone_style, language=language)
    rows = planned_rows(pkg, inv, families, names, **options)
    live_names = {r['base'] for r in rows} | {r['alt'] for r in rows} | {
        r['source'] for r in rows} | {r['target'] for r in rows} | {r['recipe_base'] for r in rows} | {r['source_base'] for r in rows}
    snapshots = {n: glyph_signature(glyph(pkg, n)) for n in live_names}
    todo = writable(rows, options['allow_source_link'])
    return dict(ok=True, mode='alternates', language=language, filename=str(value(pkg, 'fileName', '') or 'Unsaved font'),
                font_identity=identity(font, pkg), families=families, rows=rows,
                eligible=len(todo), names=frozenset(inv), masters=names,
                all_masters=bool(all_masters), auto_horn=bool(auto_horn),
                tone_style=tone_style, allow_source_link=options['allow_source_link'],
                create_sources=options['create_sources'], protected=snapshots)


# Base Diacritics uses the SAME native layer/recipe build operations as
# Accented Alternates, but plans conventional (non-suffixed) target names.
# Its source glyphs are not required to exist: recipes are base + marks.
def _base_planned_rows(pkg, inv, families, masters, auto_horn=True, tone_style='auto', language='vi'):
    result = []
    cpmap = unicode_glyph_map(pkg, inv)
    by_target = set()
    for base, _label in families:
        bg = glyph(pkg, base)
        char = character_for_language(base, bg, language)
        if bg is None or not char:
            raise RuntimeError('Unsupported/missing base: ' + base)
        for m in masters:
            if layer(bg, m) is None:
                raise RuntimeError('Base layer unavailable: %s [%s]' % (base, m))
        for target, accent, tone in candidates_for_language(base, char, pkg, inv, language):
            if target == base or target in by_target:
                continue
            by_target.add(target)
            tg = glyph(pkg, target)
            per_master, proposed, warnings, recipe_bases = {}, {}, [], {}
            # Horned letters can have designer-specific joins. Use the actual
            # horned base, not a new o/u + horn assembly for every tone.
            recipe_base, recipe_accent = base, accent
            if accent == 'horn' and tone and char in 'OoUu':
                horn_char = unicodedata.normalize('NFC', char + '\u031b')
                recipe_base = preferred_name(horn_char, char + 'horn', inv, cpmap, base)
                recipe_accent = ''
            recipe_base = recipe_base_for(recipe_base, recipe_accent, tone, inv, char)
            for m in masters:
                recipe = make_recipe(recipe_base, recipe_accent, tone, inv,
                                     tone_style=tone_style, auto_horn=auto_horn)
                tokens = parse_direct(recipe, recipe_base)
                recipe_bases[m] = recipe_base
                horn_layer = layer(glyph(pkg, recipe_base), m) if recipe_base != base else None
                horn_ready = (recipe_base == base or (horn_layer is not None and
                              bool(value(horn_layer, 'shapes', ()) or ())))
                # A candidate must resolve to *existing* mark glyphs; do not
                # present an invented mark token as ready to build.
                missing_marks = ([t for t in tokens[1:] if t not in inv] if tokens else [])
                tl = layer(tg, m)
                if not tokens:
                    status, why = 'REVIEW', 'Invalid base recipe'
                elif not horn_ready:
                    status, why = 'REVIEW', ('Missing dotless base artwork: ' if dotless_letter(recipe_base) else 'Build and prepare horn base first: ') + recipe_base
                elif missing_marks:
                    status, why = 'REVIEW', 'Missing mark glyph(s): ' + ', '.join(missing_marks)
                else:
                    status, why = master_state(tl, recipe, recipe_base, recipe_base, False)
                    status, why = _update_state(pkg, m, tl, recipe, recipe_base, status, why, target)
                per_master[m] = dict(status=status, reason=why,
                                     old=value(tl, 'recipe', '') if tl else '',
                                     recipe=recipe)
                proposed[m] = recipe
                if why:
                    warnings.append('%s: %s' % (m, why))
            states = set(v['status'] for v in per_master.values())
            if 'REVIEW' in states or 'SOURCE_LINK' in states:
                full_status = 'REVIEW'
            elif states <= {'MATCHING'}:
                full_status = 'MATCHING'
            elif 'UPDATE_RECIPE' in states:
                if target in {b for b, _ in families}:
                    full_status = 'REVIEW'
                    warnings.append('Selected base glyph is preserved')
                else:
                    full_status = 'UPDATE_RECIPE'
            elif tg is None:
                full_status = 'CREATE_TARGET'
            else:
                full_status = 'FILL_BLANK'
            result.append(dict(base=base, alt='Diacritics', source=recipe_base, recipe_bases=recipe_bases, language_tags=language_tags_for(pkg, target),
                               target=target, status=full_status,
                               unicode=composed_codepoint(char, accent, tone, language),
                               proposal=proposed[masters[0]],
                               proposals=proposed, layers=per_master,
                               reason='; '.join(warnings),
                               old=per_master[masters[0]]['old']))
    return result


def gui_preview_base(families, all_masters=True, auto_horn=True, tone_style='auto',
                     language='vi', **unused_options):
    """Read-only Vietnamese base glyph recipe plan; no glyph changes."""
    if not valid_tone_style(tone_style):
        raise RuntimeError('Unknown tone mode: ' + str(tone_style))
    if not isinstance(families, (tuple, list)) or not families:
        raise RuntimeError('Select at least one base letter')
    families = [(str(x[0]), 'Diacritics') if isinstance(x, (tuple, list))
                else (str(x), 'Diacritics') for x in families]
    if len(set(families)) != len(families):
        raise RuntimeError('Duplicate base letter selection')
    fl, font, pkg = _font_context()
    inv = glyph_names(font)
    masters = selected_masters(pkg, glyph(pkg, families[0][0]), all_masters)
    rows = _base_planned_rows(pkg, inv, families, masters, auto_horn, tone_style, language)
    watched = ({b for b, _ in families} | {r['target'] for r in rows}
               | {b for r in rows for b in r['recipe_bases'].values()})
    return dict(ok=True, mode='base', language=language,
                filename=str(value(pkg, 'fileName', '') or 'Unsaved font'),
                font_identity=identity(font, pkg), families=families,
                rows=rows, eligible=len(writable(rows, False)),
                names=frozenset(inv), masters=masters,
                all_masters=bool(all_masters), auto_horn=bool(auto_horn),
                tone_style=tone_style, allow_source_link=False,
                create_sources=False,
                protected={n: glyph_signature(glyph(pkg, n)) for n in watched})


def _same_doc(expected):
    fl, font, pkg = _font_context()
    if identity(font, pkg) != expected:
        raise RuntimeError('Active FontLab font changed; Scan again')
    return fl, font, pkg


def composed_codepoint(character, accent, tone, language):
    """Resolve the actual candidate, not the glyph name or alternate suffix."""
    if language == 'vi':
        marks = {name: cp for series in ACCENT_SERIES.values() for name, cp in series}
        marks.update(dict(TONE_MARKS))
        text = unicodedata.normalize('NFC', character + marks[accent] + marks[tone])
        if len(text) == 1:
            return ord(text)
    else:
        matches = [cp for cp, (base, mods, _) in latin.RECORDS.items()
                   if base == character and mods and mods[0] == accent
                   and (mods[1] if len(mods) == 2 else '') == tone
                   and latin.group_contains(cp, language)]
        if len(matches) == 1:
            return matches[0]
    raise RuntimeError('Cannot resolve composed Unicode: %s %s %s' % (character, accent, tone))


def _raw_codes(font, name):
    raw = value(font[name], 'unicodes', None)
    if raw is None:
        raise RuntimeError('Unicode readback unavailable: ' + name)
    return set(raw)


def _check_unicode_owner(font, name, cp):
    if '.' in name or not isinstance(cp, int) or not 0 < cp <= 0x10ffff or 0xd800 <= cp <= 0xdfff:
        raise RuntimeError('Invalid encoded base glyph: ' + name)
    names = set(str(n) for n in font.keys())
    for other in names:
        if other != name and cp in _raw_codes(font, other):
            raise RuntimeError('U+%04X already belongs to %s' % (cp, other))
    if name in names:
        codes = _raw_codes(font, name)
        if codes and cp not in codes:
            raise RuntimeError('Existing Unicode differs: ' + name)


def _assign_base_unicode(expected_doc, name, cp):
    _, font, pkg = _same_doc(expected_doc)
    _check_unicode_owner(font, name, cp)
    if cp not in _raw_codes(font, name):
        font[name].addUnicode(cp)
    _, font, pkg = _same_doc(expected_doc)
    if cp not in _raw_codes(font, name):
        raise RuntimeError('Unicode assignment readback failed: ' + name)
    _check_unicode_owner(font, name, cp)


def _ensure_new_glyph(fl, pkg, name, cp=None, sync_registration=False):
    if glyph(pkg, name) is not None:
        return
    if cp is None:
        orphan = fl.flGlyph()
        orphan.name = name
        pkg.addGlyph(orphan)
    else:
        # Reuse Language Coverage's exercised FontGate creation path.
        _, font, _ = _font_context()
        _check_unicode_owner(font, name, cp)
        raw = font.createGlyph(name, cp)
        if raw is None:
            raise RuntimeError('createGlyph returned no glyph: ' + name)
        _, _, live_pkg = _font_context()
        live_glyph = glyph(live_pkg, name)
        if live_glyph is None:
            live_glyph = fl.flGlyph(raw, font)
            for obj in (live_glyph, live_pkg):
                update = getattr(obj, 'update', None)
                if callable(update): update()
        if sync_registration:
            _update_object(raw)
            _update_object(live_glyph)
            rebuild = getattr(font, 'rebuildMaps', None)
            if callable(rebuild):
                rebuild()
            _update_object(live_pkg)
    _, live_font, live_pkg = _font_context()
    if glyph(live_pkg, name) is None:
        raise RuntimeError('FontLab did not register new glyph ' + name)
    if cp is not None and cp not in _raw_codes(live_font, name):
        raise RuntimeError('New glyph Unicode readback failed: ' + name)


def _new_master_layer(g, m):
    ly = layer(g, m)
    if ly is None:
        g.findLayerCreate(m)
        ly = layer(g, m)
    if ly is None:
        raise RuntimeError('Missing master layer %s after create' % m)
    return ly


def _build_one(fl, doc_identity, glyph_name, master_name, recipe, expected_base):
    _, _, pkg = _same_doc(doc_identity)
    g = glyph(pkg, glyph_name)
    if g is None:
        raise RuntimeError('Glyph vanished: ' + glyph_name)
    ly = _new_master_layer(g, master_name)
    if not (fresh_layer(ly) or
            (str(value(ly, 'recipe', '') or '') == recipe and
             bool(value(ly, 'autoLayer', False)) and not (value(ly, 'shapes', ()) or ()))):
        raise RuntimeError('Protected drawing/custom recipe on %s [%s]' % (glyph_name, master_name))
    ly.recipe = recipe
    ly.autoLayer = True
    built = ly.buildAuto()
    _, _, pkg = _same_doc(doc_identity)
    new_layer = layer(glyph(pkg, glyph_name), master_name)
    components = refs(new_layer)
    if (built not in (True, 1) or new_layer is None or
        str(value(new_layer, 'recipe', '') or '') != recipe or
        not bool(value(new_layer, 'autoLayer', False)) or
        components is None or components.count(expected_base) != 1 or len(components) < 2 or
        not direct_stack_verified(new_layer, recipe, expected_base)):
        raise RuntimeError('buildAuto/readback unsuccessful: %s [%s] recipe=%s refs=%r' %
                           (glyph_name, master_name, recipe, components))
    return components


def _rebuild_mark_recipe(doc_identity, name, master, old, recipe, base):
    """Only called for an explicitly checked UPDATE_RECIPE row."""
    _, _, pkg = _same_doc(doc_identity)
    ly = layer(glyph(pkg, name), master)
    if (str(value(ly, 'recipe', '') or '') != old or
            not _can_update_recipe(ly, recipe, base)):
        raise RuntimeError('Existing component recipe changed: %s [%s]' % (name, master))
    state, reason = _update_state(pkg, master, ly, recipe, base, 'REVIEW', '', name)
    if state != 'UPDATE_RECIPE':
        raise RuntimeError('Cannot update %s [%s]: %s' % (name, master, reason))
    ly.recipe = recipe
    ly.autoLayer = True
    built = ly.buildAuto()
    _, _, pkg = _same_doc(doc_identity)
    if built not in (True, 1) or not _base_layer_verified(layer(glyph(pkg, name), master), recipe, base):
        raise RuntimeError('Recipe update readback failed: %s [%s]; inspect layer before saving' % (name, master))


def _chosen_rows(rows, allow_source_link, selected_targets):
    """Reject fabricated/non-writable targets; do not impose batch limits."""
    permitted = writable(rows, allow_source_link)
    if selected_targets is None:  # backward-compatible engine API
        return [r for r in permitted if r['status'] != 'UPDATE_RECIPE']
    chosen = set(selected_targets)
    if not chosen:
        raise RuntimeError('Select at least one pending target after Scan')
    available = {r['target'] for r in permitted}
    if not chosen <= available:
        raise RuntimeError('Selected target is not writable; Scan again')
    return [r for r in permitted if r['target'] in chosen]


def _update_object(obj):
    update = getattr(obj, 'update', None)
    if callable(update):
        update()


def _sync_base_glyph(doc_identity, name, rebuild_maps=False):
    """Refresh native wrappers and raw glyph after a Base Letters mutation."""
    fl, font, pkg = _same_doc(doc_identity)
    g = glyph(pkg, name)
    if g is None:
        raise RuntimeError('Glyph unavailable for update: ' + name)
    raw = font[name]
    _update_object(raw)
    _update_object(g)
    if rebuild_maps:
        rebuild = getattr(font, 'rebuildMaps', None)
        if callable(rebuild):
            rebuild()
    _update_object(pkg)
    return _same_doc(doc_identity)


def _notify_base_glyph(fl, font, name):
    """Best-effort glyph-level refresh, using the same FontGate IDs as Coverage."""
    raw = font[name]
    notes = []
    update = getattr(fl, 'Update', None)
    if callable(update):
        try: update(raw)
        except Exception as exc: notes.append('Update: ' + str(exc))
    pid, gid = value(font, 'id', None), value(raw, 'id', None)
    valid = lambda x: isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 0xffffffff
    notified = False
    if valid(pid) and valid(gid):
        items = getattr(fl, 'flItems', None)
        single = getattr(items, 'notifyGlyphUpdated', None)
        if callable(single):
            try: single(pid, gid); notified = True
            except Exception as exc: notes.append('notifyGlyphUpdated: ' + str(exc))
    if valid(gid) and not notified:
        changed = getattr(getattr(fl, 'flModel', None), 'notifyGlyphChanged', None)
        if callable(changed):
            try: changed(gid)
            except Exception as exc: notes.append('notifyGlyphChanged: ' + str(exc))
    return notes


def _base_layer_verified(ly, recipe, expected_base):
    if ly is None or not bool(value(ly, 'autoLayer', False)):
        return False
    if str(value(ly, 'recipe', '') or '') != recipe:
        return False
    components = refs(ly)
    return bool(components and components.count(expected_base) == 1 and len(components) >= 2
                and direct_stack_verified(ly, recipe, expected_base))


def _build_base_layer(doc_identity, name, master, recipe, expected_base):
    """Build after Unicode registration; retry only our still-empty recipe once."""
    fl, _, pkg = _same_doc(doc_identity)
    ly = _new_master_layer(glyph(pkg, name), master)
    if not (fresh_layer(ly) or (str(value(ly, 'recipe', '') or '') == recipe
            and bool(value(ly, 'autoLayer', False)) and not (value(ly, 'shapes', ()) or ()))):
        raise RuntimeError('Protected drawing/custom recipe on %s [%s]' % (name, master))
    ly.recipe = recipe
    ly.autoLayer = True
    ly.buildAuto()
    _update_object(ly)
    fl, font, pkg = _sync_base_glyph(doc_identity, name)
    ly = layer(glyph(pkg, name), master)
    if not _base_layer_verified(ly, recipe, expected_base):
        if (ly is not None and str(value(ly, 'recipe', '') or '') == recipe
                and bool(value(ly, 'autoLayer', False)) and not (value(ly, 'shapes', ()) or ())):
            # Registration and package updates can materialize an initially
            # empty auto layer; do not retry on existing artwork.
            ly.buildAuto()
            _update_object(ly)
            fl, font, pkg = _sync_base_glyph(doc_identity, name)
    notes = _notify_base_glyph(fl, font, name)
    _, _, pkg = _same_doc(doc_identity)
    ly = layer(glyph(pkg, name), master)
    if not _base_layer_verified(ly, recipe, expected_base):
        raise RuntimeError('Base build/readback failed: %s [%s] recipe=%r refs=%r' %
                           (name, master, value(ly, 'recipe', ''), refs(ly)))
    return notes


def gui_apply_base(preview, selected_targets=None):
    """Apply only checked base target recipes, using the same native primitives."""
    if not isinstance(preview, dict) or preview.get('mode') != 'base' or not preview.get('ok'):
        raise RuntimeError('Scan Base Diacritics before Apply')
    fl, font, pkg = _same_doc(preview['font_identity'])
    masters = selected_masters(pkg, glyph(pkg, preview['families'][0][0]), preview['all_masters'])
    if masters != tuple(preview['masters']):
        raise RuntimeError('Master selection changed; Scan again')
    rows = _base_planned_rows(pkg, glyph_names(font), preview['families'], masters,
                              preview['auto_horn'], preview['tone_style'], preview.get('language','vi'))
    snapshots = {n: glyph_signature(glyph(pkg, n)) for n in preview['protected']}
    if rows != preview['rows'] or snapshots != preview['protected']:
        raise RuntimeError('Font or glyph recipes changed after Scan; Scan again')
    todo = _chosen_rows(rows, False, selected_targets)
    lines = ['Base Diacritics | %d selected targets | %s master(s)' %
             (len(todo), len(masters))]
    changed, passed = [], 0
    try:
        for r in todo:
            _, _, pkg = _same_doc(preview['font_identity'])
            if glyph(pkg, r['base']) is None:
                raise RuntimeError('Base glyph vanished: ' + r['base'])
            name = r['target']
            cp = r['unicode']
            _check_unicode_owner(_same_doc(preview['font_identity'])[1], name, cp)
            if glyph(pkg, name) is None:
                # Use the same package-native registration as working alternates.
                # Do not rebuild FontGate maps or update the package mid-build.
                _ensure_new_glyph(fl, pkg, name)
                changed.append(name)
            for m in masters:
                if r['layers'][m]['status'] == 'MATCHING':
                    continue
                if r['layers'][m]['status'] == 'UPDATE_RECIPE':
                    _rebuild_mark_recipe(preview['font_identity'], name, m, r['layers'][m]['old'],
                                         r['proposals'][m], r['recipe_bases'][m])
                else:
                    _build_one(fl, preview['font_identity'], name, m,
                               r['proposals'][m], r['recipe_bases'][m])
            # Assign Unicode after artwork, as in the alternate source path.
            _assign_base_unicode(preview['font_identity'], name, cp)
            _, font, pkg = _same_doc(preview['font_identity'])
            for m in masters:
                tl = layer(glyph(pkg, name), m)
                expected_base = r['recipe_bases'][m]
                if r['layers'][m]['status'] == 'MATCHING':
                    verified = master_state(tl, r['proposals'][m], expected_base, expected_base, False)[0] == 'MATCHING'
                elif r['layers'][m]['status'] == 'UPDATE_RECIPE':
                    verified = _base_layer_verified(tl, r['proposals'][m], expected_base)
                else:
                    verified = _base_layer_verified(tl, r['proposals'][m], expected_base)
                if not verified:
                    raise RuntimeError('Readback failed: %s [%s]' % (name, m))
            if cp not in _raw_codes(font, name):
                raise RuntimeError('Unicode lost after build: ' + name)
            passed += 1
            if name not in changed:
                changed.append(name)
            lines.append('PASS %s U+%04X%s' % (name, cp,
                         ' | recipe updated' if r['status'] == 'UPDATE_RECIPE' else ''))
        # Recheck the whole batch against the live document before reporting PASS.
        _, font, pkg = _same_doc(preview['font_identity'])
        verified_count = 0
        for r in todo:
            name = r['target']
            if r['unicode'] not in _raw_codes(font, name):
                passed = verified_count
                raise RuntimeError('Final batch Unicode readback failed: ' + name)
            for m in masters:
                tl = layer(glyph(pkg, name), m)
                expected_base = r['recipe_bases'][m]
                if r['layers'][m]['status'] == 'MATCHING':
                    ok = master_state(tl, r['proposals'][m], expected_base, expected_base, False)[0] == 'MATCHING'
                elif r['layers'][m]['status'] == 'UPDATE_RECIPE':
                    ok = _base_layer_verified(tl, r['proposals'][m], expected_base)
                else:
                    ok = _base_layer_verified(tl, r['proposals'][m], expected_base)
                if not ok:
                    passed = verified_count
                    raise RuntimeError('Final batch layer readback failed: %s [%s]' % (name, m))
            verified_count += 1
    except Exception as exc:
        lines.append('STOP: %s: %s' % (type(exc).__name__, exc))
        lines.append('Partial %d/%d; Scan again to resume' % (passed, len(todo)))
        return dict(ok=False, changed=changed, partial=passed,
                    expected=len(todo), log='\n'.join(lines), error=str(exc))
    lines.append('PASS %d/%d. Check outlines/anchors before saving.' % (passed, len(todo)))
    return dict(ok=True, changed=changed, partial=passed,
                expected=len(todo), log='\n'.join(lines))


def gui_apply(preview, selected_targets=None):
    if isinstance(preview, dict) and preview.get('mode') == 'ligatures':
        return gui_apply_ligatures(preview, selected_targets)
    if isinstance(preview, dict) and preview.get('mode') == 'base':
        return gui_apply_base(preview, selected_targets)
    """Explicit Apply, no Save. Stops on first native error; re-scan is unlocked."""
    if not isinstance(preview, dict) or not preview.get('ok'):
        raise RuntimeError('Run Scan & Preview before Apply')
    fl, font, pkg = _same_doc(preview['font_identity'])
    inv = glyph_names(font)
    opts = dict(allow_source_link=preview['allow_source_link'],
                create_sources=preview['create_sources'], auto_horn=preview['auto_horn'],
                tone_style=preview['tone_style'], language=preview.get('language','vi'))
    masters = selected_masters(pkg, glyph(pkg, preview['families'][0][0]), preview['all_masters'])
    if masters != tuple(preview['masters']):
        raise RuntimeError('Master selection changed; Scan again')
    rows = planned_rows(pkg, inv, preview['families'], masters, **opts)
    protected = {n: glyph_signature(glyph(pkg, n)) for n in preview['protected']}
    if rows != preview['rows'] or protected != preview['protected']:
        raise RuntimeError('Relevant glyphs/recipes changed since Scan; Scan again')
    todo = _chosen_rows(rows, preview['allow_source_link'], selected_targets)
    log = ['Glyph Studio | %d target(s), %d master(s); unsaved' % (len(todo), len(masters))]
    changed = []
    passed = 0
    try:
        for r in todo:
            # Re-fetch the active doc and target for each glyph, never hold stale wrappers.
            _, font, pkg = _same_doc(preview['font_identity'])
            if glyph(pkg, r['base']) is None or glyph(pkg, r['alt']) is None:
                raise RuntimeError('Base glyph changed: ' + r['base'])
            target = r['target']
            source = r['source']
            if r['create_source'] and glyph(pkg, source) is None:
                _ensure_new_glyph(fl, pkg, source, r['source_unicode'])
                changed.append(source)
            if r['create_source']:
                for m in masters:
                    _, _, pkg = _same_doc(preview['font_identity'])
                    sl = layer(glyph(pkg, source), m)
                    if fresh_layer(sl) or (sl is not None and
                                           value(sl, 'recipe', '') == r['sources'][m] and not value(sl, 'shapes', [])):
                        _build_one(fl, preview['font_identity'], source, m, r['sources'][m], r['source_base'])
                _assign_base_unicode(preview['font_identity'], source, r['source_unicode'])
            _, _, pkg = _same_doc(preview['font_identity'])
            if glyph(pkg, target) is None:
                _ensure_new_glyph(fl, pkg, target)
                changed.append(target)
            for m in masters:
                state = r['layers'][m]['status']
                if state == 'MATCHING':
                    continue
                if state == 'UPDATE_RECIPE':
                    _rebuild_mark_recipe(preview['font_identity'], target, m, r['layers'][m]['old'],
                                         r['proposals'][m], r['recipe_base'])
                elif state == 'SOURCE_LINK' and preview['allow_source_link']:
                    # Explicit user opt-in to replace an existing source-link Auto Layer.
                    _, _, pkg = _same_doc(preview['font_identity'])
                    ly = layer(glyph(pkg, target), m)
                    if ly is None or value(ly, 'recipe', '') != source or not value(ly, 'autoLayer', False):
                        raise RuntimeError('Source link changed: ' + target)
                    ly.recipe = r['proposals'][m]
                    ly.autoLayer = True
                    if ly.buildAuto() not in (True, 1):
                        raise RuntimeError('Cannot rebuild source link: ' + target)
                    _, _, pkg = _same_doc(preview['font_identity'])
                    got = layer(glyph(pkg, target), m)
                    got_refs = refs(got)
                    if (value(got, 'recipe', '') != r['proposals'][m] or
                        not got_refs or got_refs.count(r['recipe_base']) != 1 or len(got_refs) < 2 or
                        not direct_stack_verified(got, r['proposals'][m], r['recipe_base'])):
                        raise RuntimeError('Source link readback failed: ' + target)
                else:
                    _build_one(fl, preview['font_identity'], target, m, r['proposals'][m], r['recipe_base'])
            # Target is complete only if every selected master verifies.
            _, _, pkg = _same_doc(preview['font_identity'])
            for m in masters:
                tl = layer(glyph(pkg, target), m)
                got = refs(tl)
                state = r['layers'][m]['status']
                if state == 'UPDATE_RECIPE':
                    ok = _base_layer_verified(tl, r['proposals'][m], r['recipe_base'])
                elif state == 'MATCHING' and r['status'] == 'UPDATE_RECIPE':
                    ok = master_state(tl, r['proposals'][m], source, r['recipe_base'], False)[0] == 'MATCHING'
                else:
                    ok = (value(tl, 'recipe', '') == r['proposals'][m] and bool(got) and
                          got.count(r['recipe_base']) == 1 and len(got) >= 2 and
                          direct_stack_verified(tl, r['proposals'][m], r['recipe_base']))
                if not ok:
                    raise RuntimeError('Final target readback failed: %s [%s]' % (target, m))
            passed += 1
            if target not in changed:
                changed.append(target)
            log.append('PASS %s (%s)%s' % (target, ', '.join(masters),
                       ' | recipe updated' if r['status'] == 'UPDATE_RECIPE' else ''))
    except Exception as exc:
        log.append('STOP: %s: %s' % (type(exc).__name__, exc))
        log.append('Partial %d/%d. Scan again to continue; inspect incomplete target.' % (passed, len(todo)))
        return dict(ok=False, partial=passed, expected=len(todo), log='\n'.join(log),
                    changed=changed, error=str(exc))
    log.append('PASS %d/%d; inspect diacritic positioning before saving' % (passed, len(todo)))
    return dict(ok=True, partial=passed, expected=len(todo), log='\n'.join(log), changed=changed)


# Ligatures use independent, unencoded target names and the existing direct
# native recipe builder. No Unicode assignments or class/feature writes.
def ligature_families(names):
    return ligature.families(names)


def ligature_recipe(base, vowel, accent, tone, inv, tone_style):
    # Use selected vowel case rather than the first glyph of a mixed-case ligature.
    style = 'case_auto' if tone_style == 'auto' else tone_style
    recipe = make_recipe(vowel, accent, tone, inv, style)
    tokens = recipe_tokens(recipe)
    return direct_recipe([base] + tokens[1:])


def _ligature_direct_refs(ly):
    parts = []
    def walk(shape, depth=0):
        if depth > 10:
            raise RuntimeError('Component nesting exceeded')
        if value(shape, 'isComponent', False):
            name = value(value(shape, 'shapeData', None), 'componentGlyph', None)
            if not name:
                raise RuntimeError('Missing component reference')
            parts.append(str(name))
        elif value(shape, 'isComposite', False):
            for child in value(shape, 'includesList', ()) or ():
                walk(child, depth + 1)
        else:
            raise RuntimeError('Unexpected non-component artwork')
    try:
        for shape in value(ly, 'shapes', ()) or ():
            walk(shape)
        return parts
    except Exception:
        return None


def _ligature_verified(ly, base_layer, recipe, base):
    if ly is None or base_layer is None or not value(ly, 'autoLayer', False):
        return False
    if value(ly, 'recipe', '') != recipe or _ligature_direct_refs(ly) != parse_direct(recipe, base):
        return False
    try:
        return abs(float(value(ly, 'advanceWidth')) - float(value(base_layer, 'advanceWidth'))) <= 1.0
    except (TypeError, ValueError):
        return False


def _ligature_rows(pkg, inv, families, masters, tone_style):
    rows = []
    seen = set()
    # Resolve artwork per selected master once, including suffixed/stacked marks.
    mark_names = {n for n in inv if _mark_identity(n)}
    ready = {m: {n for n in mark_names if value(layer(glyph(pkg,n),m), 'shapes', ())} for m in masters}
    for base, label in families:
        valid = {'%d · %s' % (i + 1, v): i for i, v in ligature.positions(base)}
        if base not in inv or label not in valid:
            raise RuntimeError('Invalid ligature family: ' + base)
        for target, vowel, accent, tone in ligature.variants(base, valid[label]):
            if target in seen:
                continue
            seen.add(target)
            tg = glyph(pkg, target)
            # Horn + tone must inherit the actual horned ligature, as in
            # Base Diacritics. The designer may refine its artwork/anchors.
            recipe_base, recipe_accent = base, accent
            if accent == 'horn' and tone:
                tokens, suffix = ligature.parts(base)
                parts = list(tokens)
                parts[valid[label]] = vowel + 'horn'
                recipe_base = '_'.join(parts) + suffix
                recipe_accent = ''
            per_master, notes, proposals = {}, [], {}
            for m in masters:
                recipe = ligature_recipe(recipe_base, vowel, recipe_accent, tone, ready[m], tone_style)
                tokens = parse_direct(recipe, recipe_base)
                proposals[m] = recipe
                bl = layer(glyph(pkg, recipe_base), m)
                tl = layer(tg, m)
                missing = [n for n in tokens[1:] if n not in ready[m]]
                if recipe_base != base and not value(bl, 'shapes', ()):
                    state, why = 'REVIEW', 'Build and prepare horn base first: ' + recipe_base
                elif not value(bl, 'shapes', ()):
                    state, why = 'REVIEW', 'Missing ligature artwork'
                elif missing:
                    state, why = 'REVIEW', 'Missing mark artwork: ' + ', '.join(missing)
                elif tg is not None and unicodes_of(tg):
                    state, why = 'REVIEW', 'Encoded target preserved'
                elif _ligature_verified(tl, bl, recipe, recipe_base):
                    state, why = 'MATCHING', ''
                elif tl is None or fresh_layer(tl) or (value(tl, 'recipe', '') == recipe and value(tl, 'autoLayer', False) and not value(tl, 'shapes', ())):
                    state, why = 'FILL_BLANK', ''
                else:
                    state, why = 'REVIEW', 'Existing artwork or recipe preserved'
                if vowel == 'i' and tone and tone != 'dotbelow':
                    why = (why + '; ' if why else '') + 'Check dotless i artwork before building'
                if why:
                    notes.append(m + ': ' + why)
                per_master[m] = dict(status=state, reason=why, old=value(tl, 'recipe', '') or '', recipe=recipe)
            states = {d['status'] for d in per_master.values()}
            status = ('REVIEW' if 'REVIEW' in states else 'MATCHING' if states == {'MATCHING'} else 'CREATE_TARGET' if tg is None else 'FILL_BLANK')
            rows.append(dict(base=base, alt=label, source=recipe_base, target=target, status=status,
                             proposal=proposals[masters[0]], proposals=proposals, layers=per_master,
                             language_tags=('VI',), reason='; '.join(notes), old=per_master[masters[0]]['old']))
    return rows


def gui_preview_ligatures(families, all_masters=True, tone_style='auto', **unused):
    if not families or not valid_tone_style(tone_style):
        raise RuntimeError('Select a ligature family and valid mark style')
    families = [tuple(f) for f in families]
    if len(set(families)) != len(families):
        raise RuntimeError('Duplicate ligature family')
    _, font, pkg = _font_context()
    inv = glyph_names(font)
    masters = selected_masters(pkg, glyph(pkg, families[0][0]), all_masters)
    rows = _ligature_rows(pkg, inv, families, masters, tone_style)
    watched = {r['base'] for r in rows} | {r['source'] for r in rows} | {r['target'] for r in rows} | {n for r in rows for recipe in r['proposals'].values() for n in parse_direct(recipe, r['source'])[1:]}
    return dict(ok=True, mode='ligatures', language='vi', families=families, rows=rows,
                eligible=len(writable(rows, False)), masters=masters, all_masters=all_masters,
                tone_style=tone_style, allow_source_link=False, create_sources=False,
                filename=str(value(pkg, 'fileName', '') or 'Unsaved font'),
                font_identity=identity(font, pkg), names=frozenset(inv),
                protected={n:glyph_signature(glyph(pkg,n)) for n in watched})


def gui_apply_ligatures(preview, selected_targets=None):
    if not preview.get('ok'):
        raise RuntimeError('Scan Ligature Diacritics before Apply')
    fl, font, pkg = _same_doc(preview['font_identity'])
    masters = selected_masters(pkg, glyph(pkg, preview['families'][0][0]), preview['all_masters'])
    if masters != tuple(preview['masters']):
        raise RuntimeError('Master selection changed; Scan again')
    rows = _ligature_rows(pkg, glyph_names(font), preview['families'], masters, preview['tone_style'])
    if rows != preview['rows'] or {n:glyph_signature(glyph(pkg,n)) for n in preview['protected']} != preview['protected']:
        raise RuntimeError('Relevant glyphs changed since Scan; Scan again')
    todo = _chosen_rows(rows, False, selected_targets)
    changed, passed, log = [], 0, ['Ligature Diacritics | %d targets' % len(todo)]
    try:
        for row in todo:
            _, _, pkg = _same_doc(preview['font_identity'])
            name, base = row['target'], row['source']
            if glyph(pkg, name) is None:
                _ensure_new_glyph(fl, pkg, name)
            changed.append(name)
            for m in masters:
                recipe = row['proposals'][m]
                if row['layers'][m]['status'] != 'MATCHING':
                    _build_base_layer(preview['font_identity'], name, m, recipe, base)
                _, font, pkg = _same_doc(preview['font_identity'])
                if not _ligature_verified(layer(glyph(pkg,name),m), layer(glyph(pkg,base),m), recipe, base):
                    raise RuntimeError('Component/width readback failed: %s [%s]' % (name,m))
            if _raw_codes(font,name):
                raise RuntimeError('Unexpected Unicode on ligature: ' + name)
            passed += 1
            log.append('PASS ' + name)
    except Exception as exc:
        log.append('STOP: ' + str(exc))
        return dict(ok=False, partial=passed, expected=len(todo), changed=changed, log='\n'.join(log), error=str(exc))
    log.append('Inspect anchor placement before saving. No class or feature changes.')
    return dict(ok=True, partial=passed, expected=len(todo), changed=changed, log='\n'.join(log))
