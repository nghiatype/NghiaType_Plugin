# -*- coding: utf-8 -*-
"""Pairwise linear geometry from stored layers; no font writers."""
import math
import importlib.util
from pathlib import Path
from collections import Counter
spec=importlib.util.spec_from_file_location('_nt_mid_snapshot',Path(__file__).with_name('SharedSnapshot.py'))
shared=importlib.util.module_from_spec(spec); spec.loader.exec_module(shared)
read=shared.read
OK=frozenset(('Midpoint checked',))


def outline(layer,shapes=None):
    if shapes is None: shapes=read(layer,'shapes')
    if not shapes or any(read(sh,'isComponent') is not False for sh in shapes):
        raise ValueError('Not a verified pure-outline layer')
    contours=[]
    native_contours=read(layer,'getContours')
    for c in native_contours:
        closed=read(c,'closed'); nodes=[]
        if type(closed) is not bool: raise ValueError('Contour closure unavailable')
        native_nodes=read(c,'nodes')
        for n in native_nodes:
            x,y=float(read(n,'x')),float(read(n,'y'))
            on,off=read(n,'isOn'),read(n,'isOff')
            smooth=read(n,'smooth'); kind=str(read(n,'type'))
            if not all(math.isfinite(v) for v in (x,y)) or type(on) is not bool or type(off) is not bool or on==off or type(smooth) is not bool:
                raise ValueError('Node data unavailable')
            nodes.append((x,y,on,smooth,kind))
        if len(nodes)!=int(read(c,'nodesCount')) or len(nodes)<2: raise ValueError('Invalid node inventory')
        contours.append((closed,tuple(nodes)))
    if not contours: raise ValueError('No contours')
    return tuple(contours)


def signature(cs):
    return tuple((closed,tuple((n[2],n[4]) for n in ns)) for closed,ns in cs)


def turn(ns,i):
    a,b,c=ns[(i-1)%len(ns)],ns[i],ns[(i+1)%len(ns)]
    u=(b[0]-a[0],b[1]-a[1]); v=(c[0]-b[0],c[1]-b[1])
    lu,lv=math.hypot(*u),math.hypot(*v)
    if min(lu,lv)<1: return None
    return math.degrees(math.atan2(abs(u[0]*v[1]-u[1]*v[0]),u[0]*v[0]+u[1]*v[1]))


def inspect(a,b,mid):
    if signature(a)!=signature(b) or signature(a)!=signature(mid):
        return [('Midpoint topology review','Endpoint/midpoint contour or node sequence differs')],0
    findings=[]; checked=0
    for ci,((closed,na),(_,nb),(_,nm)) in enumerate(zip(a,b,mid)):
        for i,(p,q,r) in enumerate(zip(na,nb,nm)):
            if not p[2] or (not closed and i in (0,len(na)-1)): continue
            # Require explicit smooth flags on both endpoints.
            if not (p[3] and q[3]): continue
            aa,bb=turn(na,i),turn(nb,i)
            if aa is None or bb is None or max(aa,bb)>2: continue
            mm=turn(nm,i); checked+=1
            if mm is None:
                findings.append(('Midpoint tangent review','Contour %d, node %d: tangent leg below 1 unit at midpoint'%(ci+1,i+1)))
            elif mm>5:
                findings.append(('Midpoint kink review','Contour %d, node %d: %.2f° → %.2f° → %.2f° (midpoint x=%.2f y=%.2f)'%(ci+1,i+1,aa,mm,bb,r[0],r[1])))
    return findings,checked


def linear_sample(a,b,t):
    if signature(a)!=signature(b): raise ValueError('Endpoint contour or node sequence differs')
    return tuple((closed,tuple((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t,p[2],p[3] and q[3],p[4])
        for p,q in zip(na,nb))) for (closed,na),(_,nb) in zip(a,b))


def linear_midpoint(a,b):
    return linear_sample(a,b,0.5)


SAMPLES=(0.25,0.5,0.75)


def inspect_samples(a,b):
    # One row per affected join and kind; retain all sampled evidence.
    grouped={}; checked=0
    for t in SAMPLES:
        findings,count=inspect(a,b,linear_sample(a,b,t)); checked+=count
        for status,evidence in findings:
            key=(status,evidence.split(':',1)[0])
            grouped.setdefault(key,[]).append('t=%g: %s'%(t,evidence))
    return [(status,'; '.join(details)) for (status,_),details in grouped.items()],checked


def scan_steps(font,pkg,fl,master_a=None,master_b=None):
    # Explicit pair selection; no native location access, writes or interpolation.
    masters=tuple(str(m) for m in read(pkg,'masters'))
    names=sorted(str(n) for n in read(font,'keys'))
    if not masters or len(set(masters))!=len(masters) or len(set(names))!=len(names):
        raise ValueError('Ambiguous glyph or master inventory')
    if master_a not in masters or master_b not in masters or master_a==master_b:
        raise ValueError('Select two distinct stored masters from the current font')
    a,b=master_a,master_b; before_pkg=shared.state(pkg)
    rows=[]; stat=Counter(); checked_nodes=0
    def emit(n,status,evidence): rows.append((n,b,status,evidence))
    for i,n in enumerate(names):
        yield 'Checking curve smoothness',i,len(names)
        if shared.state(pkg)!=before_pkg: raise RuntimeError('Observed package state changed; scan stopped')
        g=None; before=None
        try:
            g=pkg.findName(n)
            if g is None or str(read(g,'name'))!=n: raise ValueError('Glyph unavailable')
            before=shared.state(g)
            if shared.master.noexport(g) is True: stat['noexport skipped']+=1; continue
            layers=read(g,'layers'); selected={}
            for l in layers:
                name=str(read(l,'name'))
                if name not in (a,b) or not read(l,'isMasterLayer') or read(l,'isService'): continue
                if name in selected: raise ValueError('Duplicate stored master layer '+name)
                selected[name]=l
            if len(selected)!=2: stat['sparse skipped']+=1; continue
            la,lb=selected[a],selected[b]
            shapes_a,shapes_b=read(la,'shapes'),read(lb,'shapes')
            if not shapes_a or not shapes_b: stat['empty skipped']+=1; continue
            if any(read(sh,'isComponent') is not False for sh in list(shapes_a)+list(shapes_b)):
                stat['component/unknown skipped']+=1; continue
            if la.isCompatible(lb,True) is not True:
                stat['native compatibility skipped']+=1; continue
            oa,ob=outline(la,shapes_a),outline(lb,shapes_b)
            if signature(oa)!=signature(ob):
                stat['endpoint topology review']+=1
                emit(n,'Midpoint topology review','Stored contour or node sequence differs; no midpoint computed'); continue
            issues,count=inspect_samples(oa,ob); checked_nodes+=count
            stat['sampled glyphs']+=1
            if issues:
                for status,evidence in issues: emit(n,status,evidence)
            elif count: emit(n,'Midpoint checked','%d eligible tangent samples checked'%count)
            else: stat['no eligible tangent joins']+=1
        except Exception as exc:
            stat['unverified glyphs']+=1; emit(n,'Midpoint unverified',type(exc).__name__+': '+str(exc))
        finally:
            if (before is not None and shared.state(g)!=before) or shared.state(pkg)!=before_pkg:
                raise RuntimeError('Observed source state changed; scan stopped')
            g=None; layers=None; selected=None; l=None; la=None; lb=None; shapes_a=None; shapes_b=None
    counts={b:dict(Counter(r[2] for r in rows))}
    return dict(rows=rows,counts=counts,masters=(b,),glyphs=len(names),default_master=shared.optional(pkg,'defaultMaster'),
                edge=(a,b,'linear t=0.25, 0.5, 0.75'),stats=dict(stat),checked_nodes=checked_nodes,total_masters=len(masters))


def scan(font,pkg,fl,master_a=None,master_b=None):
    return shared.master.drain(scan_steps(font,pkg,fl,master_a,master_b))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
