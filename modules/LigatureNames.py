# -*- coding: utf-8 -*-
"""Shared Vietnamese ligature naming, independent of FontLab and Unicode ownership."""
import re

SERIES = {'A': ('', 'circumflex', 'breve'), 'E': ('', 'circumflex'),
          'I': ('',), 'O': ('', 'circumflex', 'horn'), 'U': ('', 'horn'), 'Y': ('',)}
TONES = ('', 'grave', 'acute', 'tilde', 'hoi', 'dotbelow')
LETTERS = re.compile(r'^[A-Za-z]$')
NAME = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]*$')

def parts(name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        return (), ''
    stem, dot, suffix = name.partition('.')
    tokens = tuple(stem.split('_'))
    return (tokens, dot + suffix) if len(tokens) >= 2 else ((), '')

def positions(name):
    tokens, _ = parts(name)
    if not tokens or not all(LETTERS.fullmatch(t) for t in tokens):
        return ()
    return tuple((i, t) for i, t in enumerate(tokens) if t.upper() in SERIES)

def variants(name, index):
    tokens, suffix = parts(name)
    if (index, tokens[index] if 0 <= index < len(tokens) else '') not in positions(name):
        return ()
    vowel = tokens[index]
    result = []
    for accent in SERIES[vowel.upper()]:
        for tone in TONES:
            if not accent and not tone:
                continue
            target = list(tokens)
            target[index] = vowel + accent + tone
            result.append(('_'.join(target) + suffix, vowel, accent, tone))
    return tuple(result)

def families(names):
    return [(name, '%d · %s' % (i + 1, vowel), suffix)
            for name in sorted(set(names), key=lambda x: (x.casefold(), x))
            for i, vowel in positions(name) for _, suffix in (parts(name),)]

def class_candidates(names):
    """Match exactly one accented token to an existing unaccented ligature.
    Preserve suffix and case; never match a single-letter class by inference.
    """
    available = set(names)
    return {target: base for base in sorted(available) for i, _ in positions(base)
            for target, _, _, _ in variants(base, i) if target in available}
