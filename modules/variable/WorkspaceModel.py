# -*- coding: utf-8 -*-
"""Primitive-only presentation model; engine results remain unchanged."""
from collections import defaultdict

INFO=frozenset(('Sparse layer (unchecked)','Sparse component review','Sparse interpolation review','Nested component','Transformed component','Transform parity review','Explicit pair coverage review','Designspace coverage review'))
GROUPS=((0,1,2,3),(4,5,6),(7,))
# UI selector -> engine IDs; all engine reports are retained.
SELECTORS=((0,3),(4,6),())
SELECTOR_ENGINES={0:(0,1,2),3:(3,),4:(4,5),6:(6,)}
SELECTOR_NAMES={0:'Master Compatibility',3:'Curve Smoothness',4:'Glyph Consistency',6:'Kerning Consistency'}
METADATA=frozenset(('Duplicate Unicode review','Unicode inventory unverified'))
SPARSE=frozenset(('Sparse layer (unchecked)','Sparse component review','Sparse interpolation review'))

def selected_engines(group,selected):
    if group==2: return [7]
    return [k for selector in SELECTORS[group] if selector in selected for k in SELECTOR_ENGINES[selector]]

def review_count(index,selector):
    return sum(any(r[0] in SELECTOR_ENGINES[selector] and r[4]=='Review' for r in rs) for rs in index.values())


def severity(status,ok):
    if status in INFO: return 'Info'
    if status in ok: return None
    return 'Review'

def index_results(results, engines):
    index=defaultdict(list); seen=set()
    for k,r in sorted(results.items()):
        for n,m,s,e in r['rows']:
            sev=severity(s,engines[k].OK)
            if not sev or (k==0 and s in METADATA): continue
            # Interpolation carries exact copies of some component evidence.
            # Sparse evidence across the three engines describes the same slot.
            key=(n,m,'sparse slot') if s in SPARSE else (n,m,s,e)
            if key in seen: continue
            seen.add(key); index[n].append((k,m,s,e,sev))
    return dict(index)

def matching(index,checks,sev='Review',query='',master=None):
    q=query.strip().casefold(); checks=set(checks); out=[]
    for n,rows in index.items():
        visible=[r for r in rows if r[0] in checks and (master is None or r[1]==master) and (sev=='All' or r[4]==sev)]
        if visible and (not q or q in n.casefold() or any(q in ' '.join(r[1:4]).casefold() for r in visible)):
            out.append((n,visible))
    return sorted(out,key=lambda p:(not any(r[4]=='Review' for r in p[1]),p[0].casefold(),p[0]))

def marker_clusters(entries,axis,span,kind,width=244,gap=13):
    """Merge visually overlapping positions, preserve all underlying coordinates."""
    lo,_,hi=span
    if hi<=lo: return []
    counts=defaultdict(int)
    for typ,n,coords in entries:
        if typ==kind and lo<=coords[axis]<=hi: counts[coords[axis]]+=1
    groups=[]
    for v,count in sorted(counts.items()):
        x=round(width*(v-lo)/(hi-lo))
        if groups and x-groups[-1][0]<gap:
            groups[-1][1].append(v); groups[-1][2]+=count
        else: groups.append([x,[v],count])
    return groups


def detail_groups(rows):
    """Group identical findings across masters without losing any evidence."""
    groups={}
    for k,m,status,evidence,level in rows:
        key=(k,status,evidence,level)
        masters=groups.setdefault(key,[])
        if m not in masters: masters.append(m)
    return [(k,status,evidence,level,tuple(ms)) for (k,status,evidence,level),ms in groups.items()]


def detail_message(status,evidence):
    """Return localized message keys and literal evidence values; no inferred causes."""
    if status=='Native compatibility review':
        prefix='isCompatible(strong=True) returned False vs '
        if evidence.startswith(prefix):
            return ('FontLab found that these masters are not compatible with %s. The exact cause is not yet known.', (evidence[len(prefix):],))
        return ('FontLab found incompatible master structures. The exact cause is not yet known.', ())
    if status in SPARSE:
        return ('No stored layer here. It may be intentional; the interpolated artwork has not been checked.', ())
    if status in ('Stored empty review','Default layer review'):
        return ('No stored artwork was found in this layer. Check whether the glyph is meant to be empty.', ())
    if status=='Component structure review':
        ref=evidence.split(':',1)[0].removeprefix('Reference ')
        return ('The stored shape or component structure differs from %s. Compare the source layers.',(ref,)) if evidence.startswith('Reference ') else ('Stored shape or component structures differ.',())
    if status in ('Missing component','Dependent missing component','Component cycle','Dependency unverified','Nested component','Noexport dependency review'):
        return ('Related component: %s',(evidence,))
    if status in ('Combining width review','Negative advance review','Blank width review'):
        import re
        match=re.search(r'(?:Advance|width)=([^; ]+)',evidence)
        if match: return ('Stored advance width: %s units.',(match.group(1),))
    if status=='Anchor parity review':
        import re
        match=re.fullmatch(r'Reference (.*?); missing: (.*?); extra: (.*)',evidence)
        if match: return ('Compared with %s — missing: %s; extra: %s.',match.groups())
    if status=='Kerning class parity review':
        import re
        match=re.fullmatch(r'Reference (.*?); mode (.*?) -> (.*?); missing: (.*?); extra: (.*)',evidence)
        if match:
            ref,a,b,missing,extra=match.groups()
            return ('Compared with %s — side/mode: %s → %s; missing: %s; extra: %s.',(ref,a,b,missing,extra))
        match=re.fullmatch(r'Reference (.*?); (missing|extra) class',evidence)
        if match: return (('Class missing compared with %s.' if match[2]=='missing' else 'Extra class compared with %s.'),(match[1],))
    if status.startswith('Midpoint '):
        import re
        match=re.search(r'Contour (\d+), node (\d+)',evidence)
        samples=re.findall(r't=(0\.25|0\.5|0\.75):',evidence)
        if match and samples: return ('Contour %s, node %s — review at %s of the selected master pair.',(*match.groups(),', '.join(str(int(float(t)*100))+'%' for t in samples)))
    if status=='Tabular width review':
        return ('The ten named tabular digits have unequal widths in this master. %s',(evidence.split('; ',2)[-1],))
    if status=='Explicit pair coverage review':
        return ('Stored pair keys differ. This does not establish that effective kerning is missing.',())
    return ('See technical evidence for the exact stored observation.',())


def scan_status(index, selected, results):
    """Counts are global to selected engines, never affected by UI filters."""
    selected=set(selected)
    complete=bool(selected) and selected<=set(results)
    reviews=sum(any(r[0] in selected and r[4]=='Review' for r in rs) for rs in index.values())
    infos=sum(any(r[0] in selected and r[4]=='Info' for r in rs) for rs in index.values())
    return complete,reviews,infos
