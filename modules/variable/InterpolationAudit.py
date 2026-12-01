# -*- coding: utf-8 -*-
"""Stored-layer native compatibility, with component context from the same snapshot."""
import importlib.util
from pathlib import Path
from collections import defaultdict

def _load(filename):
    spec=importlib.util.spec_from_file_location('_nt_variable_'+filename,Path(__file__).with_name(filename+'.py'))
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

shared=_load('SharedSnapshot')
component=_load('ComponentAudit')
OK=frozenset(('Compatibility checked','Component checked','Blank geometry deferred'))

def scan_steps(font,pkg):
    snap=yield from shared.capture_steps(font,pkg)
    result=yield from component.scan_steps(font,pkg,snapshot=snap,context_only=True)
    # Only structural/dependency evidence from Component Audit is shown here.
    context={'Component structure review','Mixed layer review','Transform parity review','Missing component','Dependent missing component','Component cycle'}
    rows=[r for r in result['rows'] if r[2] in context]
    unsafe={r[:2] for r in result['rows'] if r[2] in ('Missing component','Dependent missing component','Component cycle','Dependency unverified','Unverified')}
    counts={m:{} for m in snap['masters']}
    refs={}; tested=0
    def emit(n,m,s,e): rows.append((n,m,s,e))
    for i,n in enumerate(snap['names']):
        yield 'Checking master compatibility',i,len(snap['names'])
        shared.verify(snap)
        g=None; layers={}
        if n in snap['snapshots']:
            g,layers=shared.current_layers(snap,n)
        default_layers=layers.get(snap['default'],())
        blank=shared.blank_geometry(snap,n,default_layers[0]) if len(default_layers)==1 else False
        base=shared.baseline(snap,n)
        if base: refs[n]=base[0]
        for m in snap['masters']:
            key=(n,m); r=snap['records'].get(key)
            if key in snap['faults']:
                emit(n,m,'Compatibility unverified',snap['faults'][key]); continue
            if not r:
                if blank: emit(n,m,'Blank geometry deferred','Intentional blank at default; effective width and artwork remain in Master Audit')
                else: emit(n,m,'Sparse interpolation review','No stored layer; native comparison not performed')
                continue
            if r['unknown'] or base is None:
                emit(n,m,'Compatibility unverified','Stored shape type or reference unavailable'); continue
            bm,br=base
            if m==bm: continue
            if key in unsafe or (n,bm) in unsafe:
                emit(n,m,'Compatibility unverified','Stored dependency unavailable or unsafe; comparison skipped'); continue
            if not r['sig'] and not br['sig']: continue
            tested+=1
            try:
                a,b=layers.get(bm,()),layers.get(m,())
                if len(a)!=1 or len(b)!=1: raise RuntimeError('Stored layer inventory changed')
                value=a[0].isCompatible(b[0],True)
            except Exception: value=None
            if value is False: emit(n,m,'Native compatibility review','isCompatible(strong=True) returned False vs '+bm)
            elif value is True: emit(n,m,'Compatibility checked','isCompatible(strong=True) returned True vs '+bm)
            else: emit(n,m,'Compatibility unverified','Native API unavailable vs '+bm)
        if g is not None and shared.state(g)!=snap['snapshots'][n]: raise RuntimeError('Observed glyph state changed; scan stopped')
        g=None; layers=None; a=None; b=None; default_layers=None
    yield from shared.verify_steps(snap)
    for _,m,s,_ in rows: counts[m][s]=counts[m].get(s,0)+1
    result.update(rows=rows,counts=counts,references=refs,tested_pairs=tested)
    return result

def scan(font,pkg):
    return shared.master.drain(scan_steps(font,pkg))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
