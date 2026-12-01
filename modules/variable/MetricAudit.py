# -*- coding: utf-8 -*-
"""Stored width and sidebearing inventory, combining marks and named tabular sets."""
import importlib.util
from pathlib import Path
import unicodedata
from collections import defaultdict
spec=importlib.util.spec_from_file_location('_nt_metric_stored',Path(__file__).with_name('StoredAudit.py'))
s=importlib.util.module_from_spec(spec); spec.loader.exec_module(s)
OK=frozenset(('Metrics checked',))
DIGITS=('zero','one','two','three','four','five','six','seven','eight','nine')
TOL=0.5


def extract(layer):
    width=s.number(layer,'advanceWidth'); box=s.read(layer,'inkBox')
    x,w,h=(s.number(box,k) for k in ('x','width','height'))
    if w<0 or h<0: raise ValueError('Invalid ink bounds')
    return width,x,width-x-w,w>0 and h>0


def combining(points):
    return bool(points) and all(unicodedata.category(chr(c)) in ('Mn','Me') for c in points)


def extract_width(layer):
    return s.number(layer,'advanceWidth'),None,None,None


def scan_steps(font,pkg,include_bounds=True):
    snap=yield from s.collect_steps(font,pkg,extract if include_bounds else extract_width); data=snap['data']; rows=[]
    if not include_bounds: snap['stats']['sidebearing bounds not checked']=len(data)
    for (n,m),e in snap['faults'].items(): rows.append((n,m,'Metrics unverified',e))
    mark_names={n for n,points in snap['points'].items() if combining(points)}
    for i,((n,m),(w,l,r,ink)) in enumerate(data.items()):
        if i%256==0: yield 'Checking widths and spacing',i,len(data)
        ev='Advance=%g; LSB=%g; RSB=%g'%(w,l,r) if ink else 'Advance=%g; no resolved ink; sidebearings not assessed'%w
        if not include_bounds: ev='Advance=%g; sidebearing bounds not checked (quick scan)'%w
        findings=[]
        if w < -1e-6: findings.append(('Negative advance review',ev))
        if n in mark_names:
            snap['stats']['encoded combining mark layers']+=1
            if abs(w)>1e-6: findings.append(('Combining width review',ev+'; source width only, export normalization unverified'))
        if not findings: findings=[('Metrics checked',ev)]
        for status,e in findings: rows.append((n,m,status,e))
    # Suffix is a naming heuristic, not actual tnum feature coverage.
    groups=defaultdict(dict)
    for n in snap['points']:
        base,sep,suffix=n.partition('.')
        if sep and base in DIGITS and any(t in ('tf','tnum') for t in suffix.split('.')): groups[suffix][base]=n
    for suffix,glyphs in sorted(groups.items()):
        for m in snap['masters']:
            present=[(glyphs[d],data[glyphs[d],m][0]) for d in DIGITS if d in glyphs and (glyphs[d],m) in data]
            if len(present)!=10:
                snap['stats']['incomplete tabular sets skipped']+=1; continue
            snap['stats']['complete tabular sets checked']+=1
            lo=min(v for _,v in present); hi=max(v for _,v in present)
            if hi-lo>TOL:
                rows.append((present[0][0],m,'Tabular width review','Named .%s set; spread=%g; %s'%(suffix,hi-lo,', '.join('%s=%g'%p for p in present))))
    return s.result(snap,rows)


def scan(font,pkg,include_bounds=True):
    return s.master.drain(scan_steps(font,pkg,include_bounds))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
