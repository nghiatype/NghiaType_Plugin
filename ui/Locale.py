# -*- coding: utf-8 -*-
"""Display-only localization; never translates font data or FEA source."""
import json
import os
import re

def placeholders(value):
    return re.findall(r"%(?:\([^)]+\))?[#0 +\-]*\d*(?:\.\d+)?[sdfir%]|\{[\w.]+(?::[^}]*)?\}", value)

LANGUAGES = ('en', 'vi')

def load(root, language='en'):
    base = os.path.join(root, 'locales')
    with open(os.path.join(base, 'en.json'), encoding='utf-8') as stream:
        english = json.load(stream)
    result = dict(english)
    result['messages'] = dict(english.get('messages', {}))
    if language not in LANGUAGES or language == 'en':
        return result
    try:
        with open(os.path.join(base, language + '.json'), encoding='utf-8') as stream:
            candidate = json.load(stream)
        for key, value in candidate.items():
            if key != 'messages' and key in english and isinstance(value, str):
                result[key] = value
        for key, value in candidate.get('messages', {}).items():
            if key in result['messages'] and isinstance(value, str) and value and placeholders(key) == placeholders(value):
                result['messages'][key] = value
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return result
