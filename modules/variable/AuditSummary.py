# -*- coding: utf-8 -*-
"""Pure presentation helpers. No FontLab or Qt access."""
from collections import defaultdict

PRIORITY=(
    ('Missing component','Dependent missing component','Component cycle'),
    ('Component structure review','Native compatibility review','Mixed layer review','Transform parity review'),
    ('Unverified','Compatibility unverified','Dependency unverified','Transform unverified','Noexport dependency review'),
    ('Sparse component review','Sparse interpolation review'),
    ('Nested component','Transformed component'),
    ('Component checked','Compatibility checked','Blank geometry deferred'),
)
FILTERS=(('All findings',None),('Compatibility',PRIORITY[1]),
         ('Missing & cycles',PRIORITY[0]),('Unverified & sparse',PRIORITY[2]+PRIORITY[3]),
         ('Nested & transformed',PRIORITY[4]))

def priority(status):
    return next((i for i,group in enumerate(PRIORITY) if status in group),2)

def summarize(result):
    rows=result['rows']; findings=[r for r in rows if r[2] not in PRIORITY[-1]]
    native={n for n,_,s,_ in findings if s=='Native compatibility review'}
    structural={n for n,_,s,_ in findings if s=='Component structure review'}
    # Traverse reverse edges across the stored glyph graph, including intermediary glyphs.
    # Cross-master union is evidence of dependency only, not evidence of causality.
    reverse=defaultdict(set)
    for n,refs in result.get('dependencies',{}).items():
        for ref in refs: reverse[ref].add(n)
    roots={}; links=defaultdict(set)
    for root in sorted(structural):
        seen={root}; stack=[root]
        while stack:
            for n in reverse.get(stack.pop(),()):
                if n not in seen: seen.add(n); stack.append(n)
        affected=sorted((seen & native)-structural)
        roots[root]=affected
        for n in affected: links[n].add(root)
    return dict(roots=roots,links={n:tuple(sorted(v)) for n,v in links.items()},
                review_glyphs=len({r[0] for r in findings}),findings=len(findings),
                compatibility=len(native|structural),affected=len(links))

def groups(result,summary,master=None,query='',only=True,category=None):
    grouped=defaultdict(list); q=query.strip().casefold()
    # Search matches a glyph, its evidence, or a known suspected source; display all matching filtered evidence.
    matching=set()
    for n,m,s,e in result['rows']:
        if not q or q in n.casefold() or q in e.casefold() or any(q in x.casefold() for x in summary['links'].get(n,())):
            matching.add(n)
    for r in result['rows']:
        n,m,s,e=r
        if n not in matching or (master and m!=master) or (only and s in PRIORITY[-1]) or (category is not None and s not in category): continue
        grouped[n].append(r)
    out=[]
    for n,rows in grouped.items():
        statuses=sorted({r[2] for r in rows},key=lambda s:(priority(s),s))
        out.append(dict(name=n,rows=rows,statuses=statuses,masters=len({r[1] for r in rows}),
                        root=n in summary['roots'] and any(r[2]=='Component structure review' for r in rows),
                        affected=summary['roots'].get(n,[]),sources=summary['links'].get(n,())))
    return sorted(out,key=lambda g:(priority(g['statuses'][0]),not g['root'],g['name'].casefold(),g['name']))

def report(result,summary):
    lines=['Grouped findings: %d glyphs | %d findings | %d compatibility glyphs'%(summary['review_glyphs'],summary['findings'],summary['compatibility']),
           'Default master: '+(result.get('default_master') or 'unavailable; first readable stored layer fallback'),
           'Suspected structural sources (stored dependency union, not proven cause):']
    for root,affected in summary['roots'].items():
        lines.append('%s | %d dependent compatibility glyphs: %s'%(root,len(affected),', '.join(affected) or '-'))
    lines.append('Grouped glyphs:')
    for g in groups(result,summary):
        lines.append('%s | %d masters | %d findings | %s | reference=%s'%(g['name'],g['masters'],len(g['rows']),', '.join(g['statuses']),result.get('references',{}).get(g['name'],'-')))
    return '\n'.join(lines)
