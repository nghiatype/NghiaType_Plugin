# -*- coding: utf-8 -*-
"""Ephemeral UI-thread inventory; never retain native objects in UI results."""
import math
import importlib.util
from pathlib import Path
_spec=importlib.util.spec_from_file_location("_nt_blank",Path(__file__).with_name("MasterAudit.py"))
master=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(master)
from collections import defaultdict

def read(obj, key):
    v = getattr(obj, key)
    return v() if callable(v) else v


def optional(obj, key, default=None):
    try: return read(obj, key)
    except Exception: return default


def state(obj):
    return tuple(optional(obj,k) for k in ('isChanged','hasHistoryStates'))


def matrix(shape):
    # QTransform linear part only; translation is expected in composites.
    for key in ('transform','fl_transform'):
        t=optional(shape,key)
        if t is None: continue
        try:
            a=tuple(float(read(t,k)) for k in ('m11','m12','m21','m22'))
            if all(math.isfinite(v) for v in a): return a
        except Exception: pass
    return None


def layer_record(layer):
    refs=[]; sig=[]; unknown=[]
    for i,sh in enumerate(read(layer,'shapes')):
        c=optional(sh,'isComponent'); composite=True if c is True else optional(sh,'isComposite')
        if c is True or composite is True:
            sd=optional(sh,'shapeData')
            n=optional(sd,'componentGlyph'); target=optional(sd,'componentLayer')
            n=str(n) if n else ''; target=str(target) if target else ''
            if not n:
                unknown.append('shape %d: component reference unavailable'%(i+1)); sig.append(('unknown','')); continue
            refs.append((n,target,matrix(sh))); sig.append(('component',n))
        elif c is False and composite in (False,None): sig.append(('outline',''))
        else: unknown.append('shape %d: type unavailable'%(i+1)); sig.append(('unknown',''))
    return dict(refs=refs,sig=tuple(sig),unknown=unknown)



def capture_steps(font,pkg):
    masters=tuple(str(m) for m in read(pkg,'masters'))
    names=sorted(str(n) for n in read(font,'keys')); known=set(names)
    if not masters or not names or len(set(masters))!=len(masters) or len(known)!=len(names):
        raise RuntimeError('Ambiguous glyph or master inventory')
    default=optional(pkg,'defaultMaster')
    default=str(default) if default is not None else None
    if default not in masters: default=None
    order=((default,)+tuple(m for m in masters if m!=default)) if default else masters
    before=state(pkg); records={}; faults={}; candidates=set(); snapshots={}; points={}; flags={}; master_index={m:i for i,m in enumerate(masters)}
    for i,n in enumerate(names):
        yield 'Reading component layers',i,len(names)
        if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
        g=None; old=None
        try:
            g=pkg.findName(n)
            if g is None or str(read(g,'name'))!=n: raise ValueError('Glyph unavailable')
            layers=defaultdict(list)
            for l in read(g,'layers'):
                if read(l,'isMasterLayer') and not read(l,'isService'): layers[str(read(l,'name'))].append(l)
            old=state(g); snapshots[n]=old; points[n]=master.codepoints(font,n); flags[n]=master.noexport(g)
            for m in sorted((m for m in layers if m in master_index),key=master_index.__getitem__):
                group=layers[m]
                if len(group)>1: faults[n,m]='Duplicate stored layer'; continue
                try:
                    r=layer_record(group[0]); records[n,m]=r
                    if r['refs'] or r['unknown']: candidates.add(n)
                except Exception as exc: faults[n,m]='Layer unreadable: '+str(exc)
        except Exception as exc:
            for m in masters: faults[n,m]='Glyph inventory unavailable: '+str(exc)
        finally:
            if old is not None and state(g)!=old: raise RuntimeError('Observed glyph state changed; scan stopped')
            # Do not keep glyph/layer handles alive across GUI event batches.
            g=None; layers=None; l=None; group=None
    if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    yield 'Reading component layers',len(names),len(names)
    return dict(masters=masters,names=names,known=known,default=default,order=order,records=records,faults=faults,candidates=candidates,before=before,snapshots=snapshots,pkg=pkg,points=points,flags=flags)


def capture(font,pkg):
    return master.drain(capture_steps(font,pkg))


def verify(s):
    if state(s['pkg'])!=s['before']:
        raise RuntimeError('Observed package state changed; scan stopped')


def verify_steps(s):
    verify(s)
    for i,(n,old) in enumerate(s['snapshots'].items()):
        yield 'Verifying source state',i,len(s['snapshots'])
        verify(s)
        g=s['pkg'].findName(n)
        if g is None or str(read(g,'name'))!=n or state(g)!=old:
            raise RuntimeError('Observed glyph state changed; scan stopped')
        g=None
    verify(s)


def current_layers(s,n):
    # Fresh handles, local to a single comparison batch.
    g=s['pkg'].findName(n)
    if g is None or str(read(g,'name'))!=n or state(g)!=s['snapshots'][n]:
        raise RuntimeError('Observed glyph state changed; scan stopped')
    return g,master.inventory(g)


def baseline(s,n):
    records=s['records']
    return next(((m,records[n,m]) for m in s['order'] if (n,m) in records and not records[n,m]['unknown']),None)


def blank_geometry(s,n,layer):
    # No inference of a missing layer's width. Master Audit owns effective blank/width checks.
    default=s['default']; r=s['records'].get((n,default))
    kind=master.blank_kind(n,s['points'].get(n))
    if kind not in ('zero','space') or not r or r['sig'] or r['unknown']: return False
    if any((n,m) in s['faults'] or s['records'].get((n,m),{}).get('sig') for m in s['masters']): return False
    try: return master.assess(master.detail(layer),kind,'stored',s['known'])=='Blank artwork allowed'
    except Exception: return False
