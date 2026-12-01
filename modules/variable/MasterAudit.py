# -*- coding: utf-8 -*-
"""Read-only master audit. No repair, layer creation, or compatibility certification."""
import math
import unicodedata

OK = frozenset(('Stored artwork','Interpolated artwork','Blank artwork allowed','Interpolated blank','Stored shapes present','Sparse layer (unchecked)'))
ZERO = frozenset((0x034F,0x200B,0x200C,0x200D,0x200E,0x200F,0x2060,0xFEFF))
# Only explicitly invisible controls and selectors. Do not exempt all Cf/Mn.
INVISIBLE = ZERO | frozenset(range(0x202A,0x202F)) | frozenset(range(0x2066,0x206A)) | frozenset(range(0xFE00,0xFE10)) | frozenset(range(0xE0100,0xE01F0))


def read(obj, key):
    v = getattr(obj,key)
    return v() if callable(v) else v


def optional(obj,key,default=None):
    try: return read(obj,key)
    except Exception: return default


def blank_kind(name,points):
    if points is None: return None
    if not points: return 'zero' if name in ('.null','nonmarkingreturn','NULL','CR') else None
    if all(cp in INVISIBLE or unicodedata.category(chr(cp))=='Cc' for cp in points): return 'zero'
    if all(unicodedata.category(chr(cp))=='Zs' for cp in points): return 'space'
    if all(cp in (0x00AD,0x2028,0x2029) for cp in points): return 'optional'
    return None


def codepoints(font,name):
    try:
        points=tuple(read(font[name],'unicodes'))
        if any(type(cp) is not int or not 0<=cp<=0x10ffff or 0xD800<=cp<=0xDFFF for cp in points): return None
        return points
    except Exception: return None


def noexport(g):
    # Explicit tag only, not a prediction of the effective export profile.
    tags=optional(g,'tags')
    if tags is None or isinstance(tags,(str,bytes)): return None
    try:
        tags=tuple(tags)
        if any(not isinstance(t,str) for t in tags): return None
        return 'noexport' in tags
    except Exception: return None


def inventory(g):
    out={}
    for l in read(g,'layers'):
        if read(l,'isMasterLayer') and not read(l,'isService'):
            out.setdefault(str(read(l,'name')),[]).append(l)
    return out


def state(obj):
    return tuple(optional(obj,key) for key in ('isChanged','hasHistoryStates'))


def snapshot(g,stored=None):
    if stored is None: stored=inventory(g)
    return (tuple(sorted((k,len(v)) for k,v in stored.items())), state(g))


def detail(layer):
    if layer is None or optional(layer,'isNull') is True or optional(layer,'isValid') is False:
        raise ValueError('Invalid layer')
    shapes=list(read(layer,'shapes'))
    b=read(layer,'inkBox'); w,h=(float(read(b,k)) for k in ('width','height'))
    adv=float(read(layer,'advanceWidth'))
    if not all(math.isfinite(x) for x in (w,h,adv)) or w<0 or h<0:
        raise ValueError('Invalid metrics')
    refs=[]
    for sh in shapes:
        if optional(sh,'isComponent') is True or optional(sh,'isComposite') is True:
            sd=read(sh,'shapeData'); refs.append((str(read(sd,'componentGlyph')),str(optional(sd,'componentLayer',''))))
    return dict(shapes=len(shapes), ink=w>0 and h>0, width=adv, refs=refs)


def describe(d):
    return 'shapes=%d; ink=%s; width=%g; refs=%s' % (d['shapes'], 'yes' if d['ink'] else 'no', d['width'], ', '.join('%s@%s'%x for x in d['refs']) or '-')


def assess(d,blank,origin,names):
    if any(not r[0] or r[0] not in names for r in d['refs']): return 'Unverified'
    if d['ink'] and d['shapes'] and blank in ('zero','space'): return 'Blank artwork review'
    if d['ink'] and d['shapes']: return 'Stored artwork' if origin=='stored' else 'Interpolated artwork'
    if blank and not d['shapes']:
        width=d['width']; good=(abs(width)<1e-6 if blank=='zero' else width>0 if blank=='space' else width>=0)
        return ('Blank artwork allowed' if origin=='stored' else 'Interpolated blank') if good else 'Blank width review'
    return None


def scan(font,pkg):
    masters=tuple(str(m) for m in read(pkg,'masters'))
    names=sorted(str(n) for n in read(font,'keys')); name_set=set(names)
    if not masters or len(masters)!=len(set(masters)) or not names or len(names)!=len(name_set):
        raise RuntimeError('Ambiguous glyph or master inventory')
    count=optional(pkg,'mastersCount')
    if isinstance(count,int) and count!=len(masters): raise RuntimeError('Master count mismatch')
    default=optional(pkg,'defaultMaster')
    default=str(default) if default is not None else None
    if default not in masters: default=None
    flags={}; owners={}; metadata=[]; anchor=default or masters[0]
    locs={}; rows=[]; counts={m:{} for m in masters}; pkg_before=state(pkg)
    for name in names:
        points=codepoints(font,name)
        blank=blank_kind(name,points)
        try:
            g=pkg.findName(name)
            if g is None or str(read(g,'name'))!=name: raise ValueError('Glyph unavailable')
            stored=inventory(g); before=snapshot(g)
        except Exception: g=None; stored={}; before=None
        flags[name]=noexport(g) if g is not None else None
        if flags[name] is not True:
            if points is None: metadata.append((name,anchor,'Unicode inventory unverified','Unicode metadata unavailable'))
            else:
                for cp in set(points): owners.setdefault(cp,[]).append(name)
        if default and flags[name] is not True and g is not None and not stored.get(default):
            metadata.append((name,default,'Default layer review','No stored default layer; effective artwork and export eligibility require verification'))
        for m in masters:
            msg=''; status='Unverified'; layers=stored.get(m,[])
            if g is None: msg='Glyph inventory unavailable'
            elif len(layers)>1: msg='Duplicate stored layer'
            else:
                try:
                    d=detail(layers[0]) if layers else None
                    if d is not None:
                        msg='stored: '+describe(d)
                        status=assess(d,blank,'stored',name_set)
                    else: status=None; msg='no stored layer'
                    if status is None:
                        if m not in locs: locs[m]=pkg.location(m)
                        temp=g.interpolateInstance(locs[m],False)
                        try:
                            eff=detail(temp); msg+=' | interpolated: '+describe(eff)
                            status=assess(eff,blank,'interp',name_set)
                            if status is None:
                                status='Stored / interpolation empty' if layers else 'Missing / interpolation empty'
                        finally: del temp
                except Exception as exc:
                    status='Unverified'; msg+=' | '+type(exc).__name__+': '+str(exc)
                # Only interpolation is called on uncertain rows; stop if observed source state changes.
                if status not in ('Stored artwork','Blank artwork allowed'):
                    if snapshot(g)!=before or state(pkg)!=pkg_before:
                        raise RuntimeError('Observed source state changed; scan stopped')
            rows.append((name,m,status,msg))
            counts[m][status]=counts[m].get(status,0)+1
    if default is None: metadata.append(('[Font]',anchor,'Default master unverified','Default master unavailable; no completeness claim'))
    if '.notdef' not in name_set: metadata.append(('.notdef',anchor,'Notdef review','No source .notdef; exporter may synthesize one'))
    elif flags['.notdef'] is True: metadata.append(('.notdef',anchor,'Notdef review','Source .notdef has noexport tag'))
    elif default:
        row=next((r for r in rows if r[:2]==('.notdef',default)),None)
        if row is None or row[2]!='Stored artwork': metadata.append(('.notdef',default,'Notdef review','Default stored artwork not verified; inspect exported glyph zero'))
    for cp,ns in sorted(owners.items()):
        if len(ns)>1:
            for n in ns: metadata.append((n,anchor,'Duplicate Unicode review','U+%04X: %s; source mappings, export profile not evaluated'%(cp,', '.join(ns))))
    if any(f is None for f in flags.values()): metadata.append(('[Font]',anchor,'Export tags unverified','Explicit noexport tags unavailable for %d glyphs'%sum(f is None for f in flags.values())))
    for n,m,status,e in metadata:
        rows.append((n,m,status,e)); counts[m][status]=counts[m].get(status,0)+1
    if state(pkg)!=pkg_before: raise RuntimeError('Observed package state changed; scan stopped')
    return dict(masters=masters,glyphs=len(names),rows=rows,counts=counts,default_master=default)


def issues(result): return [r for r in result['rows'] if r[2] not in OK]


# Quick audit deliberately does not resolve component artwork or ink bounds.
def quick_shape_presence(layer):
    if optional(layer,'isNull') is True or optional(layer,'isValid') is False:
        raise ValueError('Invalid layer')
    a,b=(optional(layer,k) for k in ('shapesCount','componentsCount'))
    valid=lambda n: type(n) is int and n>=0
    if any(valid(n) and n>0 for n in (a,b)): return True
    if valid(a) and valid(b): return False
    return bool(len(read(layer,'shapes')))


def quick_glyph(font,pkg,name,masters,default):
    # All native glyph/layer handles remain local to this call, not a timer yield.
    points=codepoints(font,name); blank=blank_kind(name,points)
    try:
        g=pkg.findName(name)
        if g is None or str(read(g,'name'))!=name: raise ValueError('Glyph unavailable')
        before=state(g); stored=inventory(g); flag=noexport(g)
    except Exception: return points,None,[(name,m,'Unverified','Glyph inventory unavailable') for m in masters]
    rows=[]
    for m in masters:
        layers=stored.get(m,[])
        if not layers:
            status='Default layer review' if m==default and flag is not True else 'Sparse layer (unchecked)'
            msg='No stored layer; interpolation not checked'
        elif len(layers)!=1: status,msg='Unverified','Duplicate stored layer'
        else:
            try:
                present=quick_shape_presence(layers[0])
                if present:
                    status='Blank artwork review' if blank in ('zero','space') else 'Stored shapes present'
                    msg='Stored shapes/components present; visible ink not checked'
                elif blank:
                    width=float(read(layers[0],'advanceWidth'))
                    good=math.isfinite(width) and (abs(width)<1e-6 if blank=='zero' else width>0 if blank=='space' else width>=0)
                    status='Blank artwork allowed' if good else 'Blank width review'; msg='Stored blank; width=%g'%width
                else: status,msg='Stored empty review','No stored shapes; interpolation not checked'
            except Exception as exc: status,msg='Unverified',type(exc).__name__+': '+str(exc)
        rows.append((name,m,status,msg))
    if state(g)!=before: raise RuntimeError('Observed glyph state changed; scan stopped')
    return points,flag,rows


def quick_steps(font,pkg):
    """Yield progress after each glyph. Return a complete primitive result only."""
    masters=tuple(str(m) for m in read(pkg,'masters')); names=sorted(str(n) for n in read(font,'keys'))
    if not masters or len(set(masters))!=len(masters) or not names or len(set(names))!=len(names):
        raise RuntimeError('Ambiguous glyph or master inventory')
    count=optional(pkg,'mastersCount')
    if isinstance(count,int) and count!=len(masters): raise RuntimeError('Master count mismatch')
    default=str(optional(pkg,'defaultMaster','')); default=default if default in masters else None
    anchor=default or masters[0]; before=state(pkg); counts={m:{} for m in masters}; rows=[]; flags={}; owners={}; metadata=[]; sparse=0
    def add(row):
        rows.append(row); m,status=row[1:3]; counts[m][status]=counts[m].get(status,0)+1
    for i,name in enumerate(names,1):
        if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
        points,flag,items=quick_glyph(font,pkg,name,masters,default); flags[name]=flag
        for row in items:
            add(row); sparse+=row[2]=='Sparse layer (unchecked)'
        if flag is not True:
            if points is None: metadata.append((name,anchor,'Unicode inventory unverified','Unicode metadata unavailable'))
            else:
                for cp in set(points): owners.setdefault(cp,[]).append(name)
        yield i,len(names)
    if default is None: metadata.append(('[Font]',anchor,'Default master unverified','Default master unavailable; no completeness claim'))
    if '.notdef' not in flags: metadata.append(('.notdef',anchor,'Notdef review','No source .notdef; exporter may synthesize one'))
    elif flags['.notdef'] is True: metadata.append(('.notdef',anchor,'Notdef review','Source .notdef has noexport tag'))
    elif default and not any(r[:3]==('.notdef',default,'Stored shapes present') for r in rows):
        metadata.append(('.notdef',default,'Notdef review','Default stored shapes not verified; inspect exported glyph zero'))
    for cp,ns in sorted(owners.items()):
        if len(ns)>1:
            for n in ns: metadata.append((n,anchor,'Duplicate Unicode review','U+%04X: %s; source mappings, export profile not evaluated'%(cp,', '.join(ns))))
    unknown=sum(f is None for f in flags.values())
    if unknown: metadata.append(('[Font]',anchor,'Export tags unverified','Explicit noexport tags unavailable for %d glyphs'%unknown))
    for row in metadata: add(row)
    if state(pkg)!=before: raise RuntimeError('Observed package state changed; scan stopped')
    return dict(masters=masters,glyphs=len(names),rows=rows,counts=counts,default_master=default,sparse_unchecked=sparse,quick=True)


def quick_scan(font,pkg):
    steps=quick_steps(font,pkg)
    while True:
        try: next(steps)
        except StopIteration as done: return done.value


def drain(steps):
    """Consume a cooperative scan without Qt (offline callers/tests)."""
    while True:
        try: next(steps)
        except StopIteration as done: return done.value
