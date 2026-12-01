# -*- coding: utf-8 -*-
"""Stored anchor inventory and parity, not shaping or interpolated anchor QA."""
import importlib.util
from pathlib import Path
from collections import Counter
spec=importlib.util.spec_from_file_location('_nt_anchor_stored',Path(__file__).with_name('StoredAudit.py'))
s=importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
OK=frozenset(('Anchor checked','No stored anchors'))


def extract(layer):
    anchors=s.read(layer,'anchors')
    if anchors is None: raise ValueError('Anchor inventory unavailable')
    values=[]
    for a in anchors:
        name=s.read(a,'name'); p=s.read(a,'point')
        if not isinstance(name,str): raise ValueError('Anchor name unavailable')
        values.append((name,s.number(p,'x'),s.number(p,'y')))
    return tuple(values)


def scan_steps(font,pkg):
    snap=yield from s.collect_steps(font,pkg,extract); data=snap['data']; rows=[]
    for (n,m),e in snap['faults'].items(): rows.append((n,m,'Anchor unverified',e))
    for i,n in enumerate(snap['names']):
        yield 'Checking anchor names',i,len(snap['names'])
        available=[m for m in snap['masters'] if (n,m) in data]
        if not available: continue
        ref=snap['default'] if snap['default'] in available else available[0]
        if ref!=snap['default']: snap['stats']['fallback reference glyphs']+=1
        base={a[0] for a in data[n,ref] if a[0]}
        for m in available:
            v=data[n,m]; names=Counter(a[0] for a in v); here=set(names)-{''}; evidence=[]
            if '' in names: evidence.append(('Unnamed anchor review','Unnamed anchors: %d'%names['']))
            dup=sorted(k for k,c in names.items() if k and c>1)
            if dup: evidence.append(('Duplicate anchor review',', '.join('%s ×%d'%(k,names[k]) for k in dup)))
            missing=sorted(base-here); extra=sorted(here-base)
            if missing or extra:
                evidence.append(('Anchor parity review','Reference %s; missing: %s; extra: %s'%(ref,', '.join(missing) or '-',', '.join(extra) or '-')))
            if not evidence:
                evidence=[('Anchor checked' if v else 'No stored anchors','; '.join('%s (%g, %g)'%a for a in v) or 'No stored anchor; not a shaping pass')]
            for status,e in evidence: rows.append((n,m,status,e))
    return s.result(snap,rows)


def scan(font,pkg):
    return s.master.drain(scan_steps(font,pkg))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
