# -*- coding: utf-8 -*-
"""Read-only axis/instance inventory. Never index, copy or mutate native locations."""
import math
import re
import ast
from collections import Counter
from itertools import product

OK=frozenset(('Axis checked','Master location checked','Instance checked','Not applicable','Instance inventory'))
EPS=1e-6
NUM=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'


def read(obj,key):
    v=getattr(obj,key)
    return v() if callable(v) else v


def optional(obj,key,default=None):
    try: return read(obj,key)
    except Exception: return default


def state(pkg): return tuple(optional(pkg,k) for k in ('isChanged','hasHistoryStates'))


def number(v):
    if isinstance(v,bool): raise ValueError('Boolean coordinate')
    v=float(v)
    if not math.isfinite(v): raise ValueError('Nonfinite coordinate')
    return v


def text_location(loc):
    # Plain Python dict (if returned by host), otherwise native display string only.
    return repr(loc) if type(loc) is dict else str(loc)


def parse_location(raw,axes):
    # Accept only complete, explicit scalar locations; never infer omitted axes.
    raw=raw.strip(); pairs=None
    # FL8.4.3 native display verified by CDA report: <flLocation sl=0,sr=10,wt=300>.
    # Unwrap only the exact known type; keep strict key/number/completeness checks below.
    wrapped=re.fullmatch(r'<flLocation\s+([^<>]+)>',raw)
    if wrapped: raw=wrapped.group(1).strip()
    if raw.startswith('{') and raw.endswith('}'):
        try:
            node=ast.parse(raw,mode='eval').body
            if isinstance(node,ast.Dict): pairs=[(ast.literal_eval(k),ast.literal_eval(v)) for k,v in zip(node.keys,node.values)]
        except Exception: pass
    if pairs is None:
        s=raw.strip()
        if s.startswith(('#',':')): s=s[1:]
        if s.startswith('{') and s.endswith('}'): s=s[1:-1]
        pairs=[]
        for part in s.split(','):
            match=re.fullmatch(r'\s*([A-Za-z0-9_ ]+)\s*=\s*('+NUM+r')\s*',part)
            if not match: raise ValueError('Unsupported location display format')
            pairs.append(match.groups())
    aliases={}
    for a in axes:
        for k in (a['tag'],a['short']):
            if k: aliases.setdefault(k,set()).add(a['tag'])
    coords={}
    for key,val in pairs:
        tags=aliases.get(key,set()) if isinstance(key,str) else set()
        if len(tags)!=1: raise ValueError('Unknown or ambiguous axis key')
        tag=next(iter(tags))
        if tag in coords: raise ValueError('Duplicate axis coordinate')
        coords[tag]=number(val)
    if set(coords)!={a['tag'] for a in axes}: raise ValueError('Incomplete axis coordinates')
    return tuple(coords[a['tag']] for a in axes)


def duplicate_locations(locations):
    items=list(locations)
    if len(items)<2: return [[] for _ in items]
    dim=max(range(len(items[0][1])),key=lambda k:len({c[k] for _,c in items}))
    order=sorted(range(len(items)),key=lambda i:items[i][1][dim]); matches=[[] for _ in items]
    for p,i in enumerate(order):
        c=items[i][1]
        for q in range(p+1,len(order)):
            j=order[q]; d=items[j][1]
            if d[dim]-c[dim]>EPS: break
            if all(abs(x-y)<=EPS for x,y in zip(c,d)):
                matches[i].append(j); matches[j].append(i)
    return [[items[j][0] for j in sorted(js)] for js in matches]


def scan_steps(font,pkg):
    before=state(pkg); masters=tuple(str(m) for m in read(pkg,'masters')); glyphs=len(read(font,'keys'))
    default=optional(pkg,'defaultMaster'); default=str(default) if default is not None else None
    rows=[]; axes=[]; master_locations={}; instance_locations=[]; raw_locations={}; stats=Counter()
    def add(n,m,s,e): rows.append((str(n),str(m),s,str(e)))
    try: native_axes=list(read(pkg,'axes'))
    except Exception as exc:
        native_axes=[]; add('Axes','','Axis metadata unverified',exc)
    for i,a in enumerate(native_axes):
        label='Axis %d'%(i+1)
        try:
            tag=str(read(a,'tag')); short=str(read(a,'shortName')); name=str(read(a,'name')); label=tag or label
            user=tuple(number(read(a,k)) for k in ('minimal','default','maximum'))
            design=tuple(number(read(a,k)) for k in ('designMin','designDef','designMax'))
            record=dict(tag=tag,short=short,name=name,user=user,design=design); axes.append(record)
            e='%s (%s); user=%s; design=%s'%(name,short,user,design)
            bad=False
            if not re.fullmatch(r'[\x20-\x7e]{4}',tag) or tag.startswith(' ') or not tag.strip():
                add(label,'','Axis tag review',e); bad=True
            for kind,r in (('User',user),('Design',design)):
                if not r[0]<=r[1]<=r[2] or r[0]==r[2]: add(label,'','Axis range review',kind+' range: '+str(r)); bad=True
            if not bad: add(label,'','Axis checked',e)
        except Exception as exc: add(label,'','Axis metadata unverified',exc)
    for field in ('tag','short'):
        for value,c in Counter(a[field] for a in axes).items():
            if c>1 or not value: add(value or 'Axes','','Axis identifier review','%s occurs %d times'%(field,c))
    axis_count=len(native_axes); native_axes=None; a=None
    stats['axes read']=len(axes)
    usable=bool(axes) and len(axes)==axis_count and len({a['tag'] for a in axes})==len(axes) and all(a['tag'] for a in axes)
    if default not in masters and (len(masters)>1 or axis_count): add('Default master','','Default master review','Not found in master inventory: %s'%default)
    if not axis_count and len(masters)<=1 and not rows: add('Axes','','Not applicable','No variation axes in single-master font')
    elif not axis_count and len(masters)>1: add('Axes','','Axis metadata unverified','Multiple masters but no readable axes')
    if usable:
        for i,m in enumerate(masters):
            yield 'Reading master coordinates',i,len(masters)
            if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
            try:
                loc=pkg.location(m); raw=text_location(loc); raw_locations[m]=raw
                coords=parse_location(raw,axes); master_locations[m]=coords
                add(m,m,'Master location checked',raw)
            except Exception as exc: add(m,m,'Master location unverified',str(exc)+'; raw='+raw_locations.get(m,'unavailable'))
            finally: loc=None
        stats['master locations parsed']=len(master_locations)
        if default in master_locations and any(abs(x-a['design'][1])>EPS for x,a in zip(master_locations[default],axes)):
            add(default,default,'Default location review','Stored design location differs from axis designDef; verify coordinate domain')
        for m,c in master_locations.items():
            if any(x<a['design'][0]-EPS or x>a['design'][2]+EPS for x,a in zip(c,axes)):
                add(m,m,'Master range review','Outside documented design range; verify source coordinate domain: '+str(c))
        if len(master_locations)==len(masters):
            yield 'Checking master coordinates',0,len(master_locations)
            for m,duplicates in zip(master_locations,duplicate_locations(master_locations.items())):
                if duplicates: add(m,m,'Duplicate master location review',', '.join(duplicates))
            # Geometric coverage is advisory only; sparse designspaces need not have all corners.
            if len(axes)<=8 and all(a['design'][0]<a['design'][2] for a in axes):
                corners=list(product(*[(a['design'][0],a['design'][2]) for a in axes]))
                missing=[c for c in corners if not any(all(abs(x-y)<=EPS for x,y in zip(c,d)) for d in master_locations.values())]
                stats['design range corners']=len(corners); stats['unrepresented corners']=len(missing)
                if missing: add('Designspace','','Designspace coverage review','%d/%d range corners have no named master; not proof of extrapolation or invalid interpolation'%(len(missing),len(corners)))
    elif axis_count: add('Designspace','','Master location unverified','Axis identifiers incomplete; locations not read')
    yield 'Reading named instances',0,1
    if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    try:
        instances=list(read(pkg,'instances')); stats['instances read']=len(instances)
    except Exception as exc: instances=None; add('Instances','','Instance metadata unverified',exc)
    if instances is not None:
        if not instances: add('Instances','','Instance inventory','No named instances; optional')
        names=[]
        for i,inst in enumerate(instances):
            label='Instance %d'%(i+1); raw='unavailable'
            try:
                name=read(inst,'name')
                if not isinstance(name,str): raise ValueError('Instance name is not text')
                label=name or label; names.append(name)
                if not name.strip(): add(label,'','Instance name review','Empty instance name')
                if not axis_count and len(masters)<=1 and not any(r[2]=='Axis metadata unverified' for r in rows):
                    add(label,'','Instance inventory','Static font; location check not applicable'); continue
                if not usable: raise ValueError('Axis metadata incomplete')
                loc=read(inst,'location'); raw=text_location(loc); coords=parse_location(raw,axes)
                instance_locations.append((name,coords)); stats['instance locations parsed']+=1
                if any(x<a['design'][0]-EPS or x>a['design'][2]+EPS for x,a in zip(coords,axes)):
                    add(label,'','Instance range review','Outside documented design range; verify coordinate domain: '+raw)
                else: add(label,'','Instance checked',raw)
            except Exception as exc: add(label,'','Instance metadata unverified',str(exc)+'; raw='+raw)
        for n,c in Counter(x for x in names if x.strip()).items():
            if c>1: add(n,'','Instance name review','Name occurs %d times; export naming not verified'%c)
        for (n,c),others in zip(instance_locations,duplicate_locations(instance_locations)):
            if others: add(n or 'Instance','','Duplicate instance location review',', '.join(others))
    if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    counts={m:Counter() for m in masters}; counts['']=Counter()
    for _,m,s,_ in rows: counts[m][s]+=1
    return dict(glyphs=glyphs,masters=masters,rows=rows,counts={m or 'Axes / Instances':dict(c) for m,c in counts.items() if c},stats=dict(stats),default_master=default,axes=axes,raw_locations=raw_locations)


def scan(font,pkg):
    steps=scan_steps(font,pkg)
    while True:
        try: next(steps)
        except StopIteration as done: return done.value

def issues(result): return [r for r in result['rows'] if r[2] not in OK]
