# -*- coding: utf-8 -*-
"""Read-only native kerning parity. Compare explicit keys, not effective GPOS."""
import importlib.util
from pathlib import Path
from collections import Counter, defaultdict
import math


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

root=Path(__file__).resolve().parent
native=load('_nt_qa_native_reader',root.parent/'kerning'/'NativeCore.py')
master=load('_nt_qa_kerning_master',root/'MasterAudit.py')
OK=frozenset(('Kerning checked',))


def pair_reference_findings(groups,pairs,names):
    # Check identity only. Do not infer effective values or group side semantics.
    problems=defaultdict(set)
    endpoints=set()
    for left,lmode,right,rmode in pairs:
        endpoints.add((left,lmode)); endpoints.add((right,rmode))
    for name,mode in endpoints:
        if mode in ('glyphMode','glyph'):
            if name not in names: problems[(name,mode)].add('Glyph not found')
        elif mode in ('groupMode','group'):
            if name not in groups: problems[(name,mode)].add('Class not found')
        else: problems[(name,mode)].add('Unknown pair mode')
    return [(name,'Pair reference review' if reason!='Unknown pair mode' else 'Pair reference unverified',mode+': '+reason) for (name,mode),reasons in sorted(problems.items()) for reason in sorted(reasons)]


def scan_steps(font,pkg):
    masters=tuple(str(m) for m in master.read(pkg,'masters'))
    names=set(str(n) for n in master.read(font,'keys'))
    if not masters or len(set(masters))!=len(masters): raise ValueError('Ambiguous master inventory')
    before=master.state(pkg); data={}; rows=[]; stats=Counter(); inventory={}
    default=master.optional(pkg,'defaultMaster'); default=str(default) if default is not None else None
    for i,m in enumerate(masters):
        yield 'Reading native kerning',i,len(masters)
        if master.state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
        try:
            k=pkg.kerning(m)
            groups=native.snapshot_groups(k); raw=k.items()
            pairs=set()
            for pair,amount in raw:
                left,right=pair.left,pair.right
                key=(str(left.id),str(left.mode),str(right.id),str(right.mode)); value=float(amount)
                if key in pairs or not math.isfinite(value): raise ValueError('Duplicate explicit pair or nonfinite value: %r'%(key,))
                pairs.add(key)
            data[m]=(groups,pairs); stats['masters read']+=1
            inventory[m]={'classes':len(groups),'explicit pairs':len(pairs),'pair modes':sorted(set((x[1],x[3]) for x in pairs))}
        except Exception as exc:
            rows.append(('[kerning]',m,'Kerning unverified',str(exc))); stats['masters unverified']+=1
        finally: k=None; raw=None; pairs=None; pair=None; left=None; right=None
    if master.state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    ref=default if default in data else next(iter(data),None)
    for i,(m,(groups,pairs)) in enumerate(data.items()):
        yield 'Checking kerning classes and pairs',i,len(data)
        start=len(rows); owners=defaultdict(set)
        for n,(members,mode) in sorted(groups.items()):
            sides=native.MODE_SIDES.get(mode)
            if sides is None: rows.append((n,m,'Kerning class mode review','Unknown group mode: '+mode))
            if len(set(members))!=len(members): rows.append((n,m,'Kerning class member review','Duplicate members'))
            missing=sorted(set(members)-names)
            if missing: rows.append((n,m,'Kerning class member review','Missing glyphs: '+', '.join(missing)))
            if not members: rows.append((n,m,'Kerning class member review','Empty class'))
            for glyph in members:
                for side in sides or (): owners[glyph,side].add(n)
        for (glyph,side),classes in sorted(owners.items()):
            if len(classes)>1: rows.append((glyph,m,'Kerning class overlap review','Side %s: %s'%(side,', '.join(sorted(classes)))))
        for name,status,evidence in pair_reference_findings(groups,pairs,names):
            rows.append((name,m,status,evidence))
        if m!=ref:
            base,bpairs=data[ref]
            for n in sorted(set(base)|set(groups)):
                if n not in groups or n not in base:
                    rows.append((n,m,'Kerning class parity review','Reference %s; %s class'%(ref,'missing' if n not in groups else 'extra'))); continue
                a,am=base[n]; b,bm=groups[n]; missing=sorted(set(a)-set(b)); extra=sorted(set(b)-set(a))
                if missing or extra or am!=bm:
                    rows.append((n,m,'Kerning class parity review','Reference %s; mode %s -> %s; missing: %s; extra: %s'%(ref,am,bm,', '.join(missing) or '-',', '.join(extra) or '-')))
            # Explicit absent pairs may be zero, inherited or intentional exceptions.
            # Report differences grouped by left key; never infer effective kerning.
            delta=defaultdict(lambda:[[],[]])
            for key in sorted(bpairs-pairs): delta[key[:2]][0].append(key[2:])
            for key in sorted(pairs-bpairs): delta[key[:2]][1].append(key[2:])
            stats['missing explicit pair keys']+=sum(len(v[0]) for v in delta.values())
            stats['extra explicit pair keys']+=sum(len(v[1]) for v in delta.values())
            stats['common explicit pair keys compared']+=len(bpairs&pairs)
            for (left,mode),(missing,extra) in sorted(delta.items()):
                fmt=lambda seq:', '.join('%s (%s)'%x for x in seq) or '-'
                rows.append((left,m,'Explicit pair coverage review','Reference %s; left mode=%s; missing (%d): %s; extra (%d): %s; effective kerning unverified'%(ref,mode,len(missing),fmt(missing),len(extra),fmt(extra))))
        if len(rows)==start: rows.append(('[kerning]',m,'Kerning checked','%d classes; %d explicit pairs; values may vary'%(len(groups),len(pairs))))
    counts={m:Counter() for m in masters}
    for _,m,status,_ in rows: counts[m][status]+=1
    return dict(masters=masters,glyphs=len(names),rows=rows,counts={m:dict(c) for m,c in counts.items()},stats=dict(stats),default_master=default,reference=ref,inventory=inventory)


def scan(font,pkg):
    return master.drain(scan_steps(font,pkg))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
