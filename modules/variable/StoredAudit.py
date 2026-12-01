# -*- coding: utf-8 -*-
"""Read-only stored-layer inventory for anchor and metric checks."""
import importlib.util
from pathlib import Path
from collections import Counter
import math
spec=importlib.util.spec_from_file_location('_nt_stored_master',Path(__file__).with_name('MasterAudit.py'))
master=importlib.util.module_from_spec(spec); spec.loader.exec_module(master)
read=master.read


def number(obj,key):
    v=float(read(obj,key))
    if not math.isfinite(v): raise ValueError('Nonfinite '+key)
    return v


def collect_steps(font,pkg,extract):
    masters=tuple(str(m) for m in read(pkg,'masters'))
    names=sorted(str(n) for n in read(font,'keys'))
    if not masters or not names or len(set(masters))!=len(masters) or len(set(names))!=len(names):
        raise ValueError('Ambiguous master or glyph inventory')
    default=master.optional(pkg,'defaultMaster')
    default=str(default) if default is not None else None
    if default not in masters: default=None
    before=master.state(pkg); data={}; faults={}; points={}; stats=Counter(); master_index={m:i for i,m in enumerate(masters)}
    for i,n in enumerate(names):
        yield 'Reading stored layers',i,len(names)
        if master.state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
        g=None; old=None
        try:
            g=pkg.findName(n)
            if g is None or str(read(g,'name'))!=n: raise ValueError('Glyph unavailable')
            old=master.state(g)
            if master.noexport(g) is True:
                stats['explicit noexport glyphs skipped']+=1; continue
            points[n]=master.codepoints(font,n)
            if points[n] is None: stats['Unicode unavailable glyphs']+=1
            layers=master.inventory(g)
            present=sorted((m for m in layers if m in master_index),key=master_index.__getitem__)
            missing=len(masters)-len(present)
            if missing: stats['missing stored layers skipped']+=missing
            for m in present:
                group=layers[m]
                try:
                    if len(group)!=1: raise ValueError('Duplicate stored master layer')
                    data[n,m]=extract(group[0]); stats['stored layers read']+=1
                except Exception as e: faults[n,m]=str(e); stats['unverified layers']+=1
        except Exception as e:
            for m in masters: faults[n,m]=str(e); stats['unverified layers']+=1
        finally:
            if old is not None and master.state(g)!=old: raise RuntimeError('Observed glyph state changed; scan stopped')
            g=None; layers=None; group=None
    if master.state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    return dict(masters=masters,names=names,default=default,data=data,faults=faults,points=points,stats=stats)


def collect(font,pkg,extract):
    return master.drain(collect_steps(font,pkg,extract))

def result(s,rows):
    counts={m:Counter() for m in s['masters']}
    for _,m,status,_ in rows: counts[m][status]+=1
    return dict(masters=s['masters'],glyphs=len(s['names']),rows=rows,counts={m:dict(c) for m,c in counts.items()},stats=dict(s['stats']),default_master=s['default'])
