# -*- coding: utf-8 -*-
"""Primitive-only views over completed audit results. No FontLab access."""
from collections import defaultdict

LAYER_STATES=frozenset(('Stored shapes present','Sparse layer (unchecked)','Blank artwork allowed','Blank artwork review','Blank width review','Stored empty review','Default layer review','Unverified'))
NORMAL=frozenset(('Stored shapes present','Blank artwork allowed','Sparse layer (unchecked)'))


def matrix_index(result):
    cells=defaultdict(dict)
    for n,m,s,e in result['rows']:
        if s in LAYER_STATES:
            cells[n][m]=(s,e)
    return dict(cells)


def matrix_names(cells,masters,query='',kind=0):
    query=query.casefold(); scope=set(masters)
    return [n for n,ms in cells.items() if query in n.casefold() and (kind==0 or any(m in scope and (s not in NORMAL if kind==1 else s=='Sparse layer (unchecked)') for m,(s,e) in ms.items()))]


def window(items,offset,size):
    offset=max(0,min(offset,((len(items)-1)//size)*size)) if items else 0
    return offset,items[offset:offset+size]


def axis_entries(result,parse):
    axes=result['axes']; entries=[]; unknown=0
    for m in result['masters']:
        try: entries.append(('Master',m,parse(result['raw_locations'][m],axes)))
        except Exception: unknown+=1
    for n,m,s,e in result['rows']:
        if s in ('Instance checked','Instance range review'):
            raw=e if s=='Instance checked' else e.split('verify coordinate domain: ',1)[-1]
            try: entries.append(('Instance',n,parse(raw,axes)))
            except Exception: unknown+=1
        elif s=='Instance metadata unverified': unknown+=1
    return entries,unknown


def axis_slice(entries,axes,index,defaults_only=False,query=''):
    query=query.casefold()
    return sorted((r for r in entries if query in r[1].casefold() and (not defaults_only or all(i==index or abs(v-axes[i]['design'][1])<=1e-6 for i,v in enumerate(r[2])))),key=lambda r:(r[2][index],r[0],r[1]))


def map_slice(entries, axes, x, y, fixed):
    """Only real complete locations on this slice; no Cartesian product."""
    if x==y or not (0<=x<len(axes) and 0<=y<len(axes)): return []
    return [r for r in entries if len(r[2])==len(axes) and all(i in (x,y) or abs(v-fixed[i])<=1e-6 for i,v in enumerate(r[2]))]


def map_display_entries(entries, axes, x, y, defaults_only=False):
    """Project real locations; default-only is an explicit, stable slice."""
    if x==y or not (0<=x<len(axes) and 0<=y<len(axes)): return []
    if defaults_only:
        return map_slice(entries,axes,x,y,{i:a['design'][1] for i,a in enumerate(axes) if i not in (x,y)})
    return [r for r in entries if len(r[2])==len(axes)]


def nearest_location(entries, axes, current, preferred_kind=None):
    """Select an actual complete location, never fabricate a master."""
    rows=[e for e in entries if len(e[2])==len(axes)]
    if not rows: return None
    preferred=[e for e in rows if e[0]==preferred_kind]
    if preferred: rows=preferred
    if current is None or len(current)!=len(axes): current=tuple(a['design'][1] for a in axes)
    def rank(e):
        distance=sum(((v-c)/(a['design'][2]-a['design'][0]))**2 for a,v,c in zip(axes,e[2],current) if a['design'][2]>a['design'][0])
        return distance,e[0]!='Master',e[1].casefold(),e[1]
    return min(rows,key=rank)


def slice_values(entries, axes, i):
    lo,d,hi=axes[i]['design']
    if not lo<=d<=hi: return []
    return sorted({d}|{r[2][i] for r in entries if len(r[2])==len(axes) and lo<=r[2][i]<=hi})


def map_clusters(entries, axes, x, y, width=238, height=160, gap=13):
    """Pixel clusters retain every actual location, including coincident types."""
    if x==y: return []
    lx,_,hx=axes[x]['design']; ly,_,hy=axes[y]['design']
    if hx<=lx or hy<=ly: return []
    groups=[]
    for entry in sorted(entries,key=lambda r:(r[2][x],r[2][y],r[0],r[1])):
        kind,name,c=entry
        if not (lx<=c[x]<=hx and ly<=c[y]<=hy): continue
        px=round(width*(c[x]-lx)/(hx-lx)); py=round(height*(hy-c[y])/(hy-ly))
        near=next((g for g in groups if abs(g[0]-px)<gap and abs(g[1]-py)<gap),None)
        if near is None: groups.append([px,py,[entry]])
        else: near[2].append(entry)
    return groups


# Continuous preview coordinates are independent of the discrete map slice.
PREVIEW_STEPS=1000

def preview_value(design, position):
    lo,_,hi=design
    if not hi>lo or not 0<=position<=PREVIEW_STEPS: raise ValueError('Invalid preview slider range')
    if position==0: return lo
    if position==PREVIEW_STEPS: return hi
    # Native location strings may display only six significant digits.
    return min(hi,max(lo,float('%.6g'%(lo+(hi-lo)*position/PREVIEW_STEPS))))

def preview_position(design, value):
    lo,_,hi=design
    if not hi>lo: raise ValueError('Invalid preview slider range')
    return max(0,min(PREVIEW_STEPS,round((value-lo)/(hi-lo)*PREVIEW_STEPS)))


def map_preview_coordinates(axes, coordinates, x, y, px, py, width, height):
    """Inverse map projection; retain every axis outside the two plotted axes."""
    if x==y or not (0<=x<len(axes) and 0<=y<len(axes)) or len(coordinates)!=len(axes) or width<=0 or height<=0:
        raise ValueError('Invalid map projection')
    result=list(coordinates)
    result[x]=preview_value(axes[x]['design'],round(PREVIEW_STEPS*min(1,max(0,px/width))))
    result[y]=preview_value(axes[y]['design'],round(PREVIEW_STEPS*min(1,max(0,1-py/height))))
    return tuple(result)


def map_preview_point(axes, coordinates, x, y, width, height):
    if x==y or not (0<=x<len(axes) and 0<=y<len(axes)) or len(coordinates)!=len(axes) or width<=0 or height<=0:
        raise ValueError('Invalid map projection')
    return (round(width*preview_position(axes[x]['design'],coordinates[x])/PREVIEW_STEPS),
            round(height*(1-preview_position(axes[y]['design'],coordinates[y])/PREVIEW_STEPS)))
