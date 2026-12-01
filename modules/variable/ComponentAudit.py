# -*- coding: utf-8 -*-
"""Read-only stored component structure and dependency graph."""
import importlib.util
from pathlib import Path
from collections import defaultdict

def _load(filename):
    spec=importlib.util.spec_from_file_location('_nt_variable_'+filename,Path(__file__).with_name(filename+'.py'))
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

shared=_load('SharedSnapshot')
OK=frozenset(('Component checked',))

def scan_steps(font,pkg,snapshot=None,context_only=False):
    snap=snapshot if snapshot is not None else (yield from shared.capture_steps(font,pkg))
    masters,names,known,default,records,faults,candidates=(snap[k] for k in ('masters','names','known','default','records','faults','candidates'))
    references={}; rows=[]; counts={m:{} for m in masters}
    retained={'Component structure review','Mixed layer review','Transform parity review','Missing component','Dependent missing component','Component cycle','Dependency unverified','Unverified'}
    def emit(n,m,s,e):
        if context_only and s not in retained: return
        rows.append((n,m,s,e)); counts[m][s]=counts[m].get(s,0)+1
    # Only follow a stored master reference. Missing stored layer is not a missing glyph.
    def edges(key):
        r=records.get(key)
        if not r: return []
        n,m=key
        return [(ref,target or m) for ref,target,_ in r['refs'] if ref in known and (ref,target or m) in records]
    def inspect_graph(root):
        # Iterative DFS avoids recursion limits; reports one path for each finding type.
        children=edges(root)
        # Root direct references are checked by caller. A terminal child without
        # references/unknowns cannot have nested, cycle or dependent findings.
        if all(not records[k]['refs'] and not records[k]['unknown'] for k in children): return {}
        seen=set(); active={root}; stack=[(root,iter(children))]; paths={}; unresolved=None
        while stack:
            key,it=stack[-1]
            if key not in seen:
                seen.add(key)
                r=records[key]
                if r['unknown'] and key!=root and unresolved is None: unresolved=' -> '.join(x[0] for x,_ in stack)+' (reference unreadable)'
                for ref,t,_ in r['refs']:
                    target=(ref,t or key[1]); path=' -> '.join([x[0] for x,_ in stack]+[ref])
                    if ref not in known and key!=root: paths.setdefault('Dependent missing component',path)
                    elif ref in known and target not in records and key!=root and unresolved is None: unresolved=path+' (stored target unavailable)'
            try: nxt=next(it)
            except StopIteration: active.remove(key); stack.pop(); continue
            path=' -> '.join([x[0] for x,_ in stack]+[nxt[0]])
            if nxt in active: paths.setdefault('Component cycle',path); continue
            if len(stack)>=2: paths.setdefault('Nested component',path)
            if nxt not in seen: active.add(nxt); stack.append((nxt,iter(edges(nxt))))
        if unresolved: paths['Dependency unverified']=unresolved
        return paths
    for n,m in sorted(faults): emit(n,m,'Unverified',faults[n,m])
    for i,n in enumerate(sorted(candidates)):
        yield 'Checking component references',i,len(candidates)
        shared.verify(snap)
        baseline=shared.baseline(snap,n)
        if baseline: references[n]=baseline[0]
        for m in masters:
            key=n,m; r=records.get(key)
            if not r:
                if not context_only and key not in faults: emit(n,m,'Sparse component review','No stored layer; effective component structure unverified')
                continue
            start=len(rows)
            if r['refs'] and any(t=='outline' for t,_ in r['sig']): emit(n,m,'Mixed layer review','Stored outlines and components coexist; TT export conversion may be needed')
            for msg in r['unknown']: emit(n,m,'Unverified',msg)
            for ref,target,t in r['refs']:
                label='%s -> %s@%s'%(n,ref,target or m)
                if ref not in known: emit(n,m,'Missing component',label+' (glyph absent)')
                elif snap['flags'].get(n) is not True and snap['flags'].get(ref) is True: emit(n,m,'Noexport dependency review',label+' (source tagged noexport; legal if materialized during export)')
                if ref in known and (ref,target or m) not in records: emit(n,m,'Dependency unverified',label+' (stored target unavailable)')
                if not context_only:
                    if t is None: emit(n,m,'Transform unverified',label)
                    elif any(abs(a-b)>1e-6 for a,b in zip(t,(1,0,0,1))): emit(n,m,'Transformed component',label+' matrix='+str(t))
            if r['refs']:
                for s,e in inspect_graph(key).items(): emit(n,m,s,e)
            if baseline and baseline[0]!=m and not r['unknown']:
                bm,br=baseline
                if r['sig']!=br['sig']: emit(n,m,'Component structure review','Reference %s: %s | current: %s'%(bm,br['sig'],r['sig']))
                elif len(r['refs'])==len(br['refs']):
                    for i,((ref,_,t),(_,_,bt)) in enumerate(zip(r['refs'],br['refs'])):
                        if t is not None and bt is not None and any(abs(x-y)>1e-6 for x,y in zip(t,bt)):
                            emit(n,m,'Transform parity review','Component %d %s: linear matrix %s vs %s at %s'%(i+1,ref,t,bt,bm))
            if len(rows)==start: emit(n,m,'Component checked','Stored references inspected; not export certification')
    if snapshot is None: yield from shared.verify_steps(snap)
    else: shared.verify(snap)
    # Glyph-level dependency union across observed stored layers; not an effective-instance graph.
    dependencies=defaultdict(set)
    for (n,m),r in records.items():
        dependencies[n].update(ref for ref,_,_ in r['refs'] if ref in known)
    return dict(masters=masters,glyphs=len(names),rows=rows,counts=counts,component_glyphs=len(candidates),
                default_master=default,references=references,dependencies={n:tuple(sorted(v)) for n,v in dependencies.items()})


def scan(font,pkg,snapshot=None):
    return shared.master.drain(scan_steps(font,pkg,snapshot))

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
