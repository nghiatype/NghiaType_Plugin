# -*- coding: utf-8 -*-
"""Shared read-only Google Fonts Latin extension for Glyph and Kerning Studio."""
import importlib.util
import json
import os
_root = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('_nt_glyph_legacy_latin', os.path.join(_root, 'Latin.py'))
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)
with open(os.path.join(_root, 'data', 'GlyphLatinData.json'), encoding='utf-8') as _f:
    _data = json.load(_f)
RECORDS = dict(_legacy.RECORDS)
RECORDS.update({int(cp): (v[0], tuple(v[1]), v[2]) for cp,v in _data['records'].items()})
MARK_NAMES = dict(_legacy.MARK_NAMES)
MARK_NAMES.update(_data['mark_names'])
GROUPS = _legacy.GROUPS
FILTER_GROUPS = _legacy.FILTER_GROUPS + (('other', 'Other Latin'),)
_NAMED_GROUP_TAGS = frozenset(t for group in GROUPS.values() for t in group)
LANGUAGES = _legacy.LANGUAGES
# Additional canonical bases use the native FontLab friendly and production names.
EXTRA_BASE_NAMES = {
    '\u00c6': ('AE','uni00C6','u00C6'), '\u00e6': ('ae','uni00E6','u00E6'),
    '\u00d8': ('Oslash','uni00D8','u00D8'), '\u00f8': ('oslash','uni00F8','u00F8'),
    '\u01b7': ('Ezh','uni01B7','u01B7'), '\u0292': ('ezh','uni0292','u0292'),
}
_EXTRA_NAMES = {n:ord(c) for c,names in EXTRA_BASE_NAMES.items() for n in names}
_EXTRA_NAMES.update({v[2]:int(cp) for cp,v in _data['records'].items()})

def codepoint(name):
    stem = str(name).split('.',1)[0]
    return _EXTRA_NAMES.get(stem, _legacy.codepoint(stem))

def base_names(character):
    return EXTRA_BASE_NAMES.get(character, (character,))

def base_characters(group):
    return {r[0] for cp,r in RECORDS.items() if r[1] and group_contains(cp,group)}

def tags(cp):
    # Keep the existing priority (VI, etc.) for the first visible badges.
    return tuple(dict.fromkeys(_legacy.tags(cp) + tuple(t.upper() for t in _data['tags'].get(str(cp), ()))))

def name_tags(name):
    return tags(codepoint(name))

def group_contains(cp, group):
    if group == 'all': return cp in RECORDS
    if group == 'other' and cp not in RECORDS: return False
    return tags_match_group(tags(cp), group)

def bases(group):
    return {name for c in base_characters(group) for name in base_names(c)}

def repertoire_count(group):
    return sum(group_contains(cp,group) for cp in RECORDS)

def tags_match_group(language_tags, group):
    if group == 'other':
        # Only records outside all four named groups, including untagged Latin.
        return not bool({str(t).lower() for t in language_tags} & _NAMED_GROUP_TAGS)
    return _legacy.tags_match_group(language_tags, group)
