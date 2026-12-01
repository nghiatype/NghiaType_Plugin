# -*- coding: utf-8 -*-
"""Read-only one-glyph preview. No layer writes or decomposition. Custom locations are explicit, experimental requests."""
import importlib.util
import math
from functools import lru_cache
from pathlib import Path
import re
import unicodedata


def read(obj,key):
    v=getattr(obj,key)
    return v() if callable(v) else v


def optional(obj,key,default=None):
    try: return read(obj,key)
    except Exception: return default


def advance(layer):
    if layer is None or optional(layer,'isNull') is True or optional(layer,'isValid') is False:
        raise ValueError('Invalid preview layer')
    width=float(read(layer,'advanceWidth'))
    if not math.isfinite(width): raise ValueError('Invalid advance width')
    return width


_latin_aliases = None


def alias_codepoint(name):
    # Reuse the bundled Latin repertoire, but never strip alternate suffixes.
    global _latin_aliases
    if '.' in name or '_' in name: return None
    if _latin_aliases is None:
        spec=importlib.util.spec_from_file_location('_nt_preview_latin',Path(__file__).resolve().parents[1]/'GlyphLatin.py')
        _latin_aliases=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_latin_aliases)
    return _latin_aliases.codepoint(name)


def resolve_name(font,pkg,sample):
    """Exact name, Unicode scalar, production name, or known Latin alias."""
    if not isinstance(sample,str) or not sample: raise ValueError('Enter a glyph name or Unicode character.')
    names={str(n) for n in read(font,'keys')}
    if sample in names: return sample
    raw=sample if len(sample)==1 else sample.strip()
    if raw in names: return raw
    normalized=unicodedata.normalize('NFC',raw)
    if len(normalized)==1: cp=ord(normalized)
    elif re.fullmatch(r'uni[0-9a-fA-F]{4}|u[0-9a-fA-F]{4,6}',raw): cp=int(raw[3:] if raw.startswith('uni') else raw[1:],16)
    else:
        cp=alias_codepoint(raw)
        if cp is None: raise ValueError('Glyph name not found')
    if not 0<=cp<=0x10ffff or 0xd800<=cp<=0xdfff: raise ValueError('Invalid Unicode codepoint')
    def encoded(name):
        try: return cp in read(font[name],'unicodes')
        except Exception: return False
    # A native lookup is preferred only when it agrees with source Unicode metadata.
    try:
        glyph=pkg.findUnicode(cp)
        name=str(optional(glyph,'name','') or '') if glyph is not None and not optional(glyph,'isNull',False) else ''
        if name in names and encoded(name): return name
    except Exception: pass
    # Some bindings cannot return a usable package glyph for an encoded character.
    # Fall back to actual source Unicode ownership, never an assumed production name.
    matches=[name for name in names if encoded(name)]
    if len(matches)==1: return matches[0]
    if len(matches)>1: raise ValueError('Multiple glyphs share this Unicode. Enter an exact glyph name.')
    raise ValueError('Unicode character not found in font')


def custom_values(axes,coordinates):
    if not axes or len(axes)!=len(coordinates): raise ValueError('Incomplete axis coordinates')
    values={}
    for a,v in zip(axes,coordinates):
        short=a['short']; lo,_,hi=a['design']; v=float(v)
        if not short or short in values or not math.isfinite(v) or not lo<=v<=hi:
            raise ValueError('Invalid custom coordinates')
        values[short]=v
    return values


def custom_location(fl,coordinates,axes,parse):
    # Fresh dict only; never copy/index/modify a native package location.
    values=custom_values(axes,coordinates)
    loc=fl.flLocation(values)
    actual=parse(repr(loc) if type(loc) is dict else str(loc),axes)
    if len(actual)!=len(coordinates) or any(abs(a-b)>1e-6 for a,b in zip(actual,coordinates)):
        raise ValueError('Custom location readback differs')
    return loc


def custom_layer(fl,glyph,coordinates,axes,parse):
    result=glyph.interpolateInstance(custom_location(fl,coordinates,axes,parse),False)
    advance(result)
    return result


def named_location(pkg,name,coordinates,axes,parse):
    # Resolve by name AND all scanned design coordinates, never by nearest master.
    # Keep the instance wrapper alive during interpolation, do not retain its location.
    candidates=[]
    for inst in read(pkg,'instances'):
        if read(inst,'name')!=name: continue
        loc=read(inst,'location')
        current=parse(repr(loc) if type(loc) is dict else str(loc),axes)
        if len(current)==len(coordinates) and all(abs(a-b)<=1e-6 for a,b in zip(current,coordinates)):
            candidates.append((inst,loc))
    if len(candidates)!=1: raise ValueError('Named instance changed or ambiguous; scan again')
    return candidates[0]


def named_layer(pkg,glyph,name,coordinates,axes,parse):
    inst,loc=named_location(pkg,name,coordinates,axes,parse)
    result=glyph.interpolateInstance(loc,False)
    advance(result)
    return result


def preview_nodes(contours):
    """Preview needs coordinates and on/off flags, not audit topology metadata."""
    result=[]
    for c in contours:
        nodes=[]
        for n in read(c,'nodes'):
            x,y=float(read(n,'x')),float(read(n,'y'))
            on=optional(n,'isOn'); off=optional(n,'isOff')
            if on not in (True,False,0,1) and off in (True,False,0,1): on=not off
            if on not in (True,False,0,1) or not all(math.isfinite(v) for v in (x,y)):
                raise ValueError('Node data unavailable')
            nodes.append((x,y,bool(on),False,''))
        if nodes: result.append((bool(optional(c,'closed',False)),tuple(nodes)))
    return tuple(result) or None


def path_points(path):
    """Qt path control points, not original FontLab nodes (e.g. converted quadratics)."""
    result=[]; curve=0
    for i in range(int(read(path,'elementCount'))):
        e=path.elementAt(i); kind=int(read(e,'type')); x,y=float(read(e,'x')),float(read(e,'y'))
        if kind==2: curve=2; on=False
        elif kind==3 and curve: on=curve==1; curve-=1
        elif kind in (0,1): on=True; curve=0
        else: raise ValueError('Unknown path element')
        if not all(math.isfinite(v) for v in (x,y)): raise ValueError('Nonfinite path point')
        result.append((x,y,on,False,''))
    return ((False,tuple(result)),) if result else None


def geometry(layer,Q,T,outline,include_nodes=True):
    """Build a Qt path from native contour/element paths, verifying composite placement.

    Uses the existing Coverage approach: compare placed element and final layer ink
    bounds. Never replace a missing component with a nearby master or partial path.
    Native contours provide node overlays where available; unresolved element
    geometry may use explicitly labelled Qt path control points in the UI.
    """
    def union(paths):
        p=Q.QPainterPath(); p.setFillRule(T.Qt.WindingFill)
        for part in paths: p.addPath(part)
        return p
    def contours(obj): return union(read(c,'path') for c in read(obj,'getContours'))
    def rect(b):
        if b is None: return None
        v=tuple(float(read(b,k)) for k in ('x','y','width','height'))
        if not all(math.isfinite(x) for x in v) or min(v[2:])<=0: return None
        return v
    def bounds(p): return rect(read(p,'boundingRect'))
    def ink(obj): return rect(optional(obj,'inkBox'))
    def error(a,b): return max(abs(x-y) for x,y in zip(a,b))
    def tolerance(b): return max(2.,.003*max(b[2:]))
    def element(sh,depth=0):
        if depth>16: raise ValueError('Nested element depth exceeded')
        target=ink(sh)
        if target is None: raise ValueError('Element ink bounds unavailable')
        paths=[]
        children=list(optional(sh,'includesList',[]) or [])
        if children:
            try: paths.append(union(element(ch,depth+1) for ch in children))
            except Exception: pass
        cached=optional(sh,'closedPath')
        if cached is not None: paths.append(cached)
        try: paths.append(contours(sh))
        except Exception: pass
        tx=optional(sh,'transform')
        if tx is not None: paths.extend(tx.map(p) for p in list(paths))
        pairs=[(p,bounds(p)) for p in paths]; pairs=[(p,b) for p,b in pairs if b is not None]
        exact=[(p,b) for p,b in pairs if error(b,target)<=tolerance(target)]
        if exact: return min(exact,key=lambda pair:error(pair[1],target))[0]
        same=[(p,b) for p,b in pairs if max(abs(b[i]-target[i]) for i in (2,3))<=tolerance(target)]
        if same:
            p,b=min(same,key=lambda pair:error(pair[1],target)); move=Q.QTransform(); move.translate(target[0]-b[0],target[1]-b[1]); return move.map(p)
        raise ValueError('Component placement unverified')
    shapes=list(read(layer,'shapes'))
    native=list(optional(layer,'getContours',[]) or [])
    composite=bool(optional(layer,'components',[]) or optional(layer,'componentsCount',0) or optional(layer,'hasComponents',False) or any(optional(sh,'isComponent') is True or optional(sh,'hasComponents',False) or optional(sh,'isComposite',False) for sh in shapes))
    target=ink(layer)
    flat=union(read(c,'path') for c in native)
    flat_bounds=bounds(flat)
    # Temporary layers may expose native contours without a populated shape list.
    # For composites accept a flattened path only when native ink bounds agree.
    if flat_bounds is not None and ((target is None and not composite) or (target is not None and error(flat_bounds,target)<=tolerance(target))):
        if not include_nodes: return flat,None
        try: nodes=outline(layer)
        except Exception: nodes=None
        if not nodes:
            try: nodes=preview_nodes(native)
            except Exception: nodes=None
        return flat,nodes
    if not shapes and not composite: return union([]),()
    if not composite:
        # Some interpolated shapes expose their path on the element rather than layer.
        parts=[]; source=[]; node_safe=True
        for sh in shapes:
            cs=list(optional(sh,'getContours',[]) or []); part=union(read(c,'path') for c in cs)
            if bounds(part) is None:
                part=optional(sh,'closedPath'); node_safe=False
            if part is not None and bounds(part) is not None: parts.append(part); source.extend(cs)
        p=union(parts); b=bounds(p)
        if b is not None and target is not None and error(b,target)>tolerance(target): raise ValueError('Outline bounds mismatch')
        try: nodes=preview_nodes(source) if node_safe and include_nodes else None
        except Exception: nodes=None
        return p,nodes
    if target is None: raise ValueError('Composite ink bounds unavailable')
    parts=[]
    for sh in shapes:
        if ink(sh) is None and not optional(sh,'haveData',False) and not (optional(sh,'isComponent',False) or optional(sh,'isComposite',False) or optional(sh,'hasComponents',False)):
            continue
        parts.append(element(sh))
    p=union(parts); b=bounds(p)
    if b is None or error(b,target)>tolerance(target): raise ValueError('Composite layer bounds mismatch')
    return p,None


def layer_diagnostic(layer):
    """Small read-only inventory for reporting unresolved temporary geometry."""
    def count(key):
        value=optional(layer,key)
        try: return len(value)
        except Exception: return '?'
    return 'shapes=%s; contours=%s; components=%s; nodes=%s'%(count('shapes'),count('getContours'),optional(layer,'componentsCount',count('components')),optional(layer,'nodesCount','?'))


def same_coordinates(a,b):
    return len(a)==len(b) and all(math.isfinite(x) and math.isfinite(y) and abs(x-y)<=1e-6 for x,y in zip(a,b))


def exact_stored_layer(pkg,glyph,coordinates,axes,parse,inventory,entries):
    """Resolve exact stored geometry from the scanned master locations, verify live."""
    ls=inventory(glyph)
    candidates=[m for kind,m,c in entries if kind=='Master' and m in ls and same_coordinates(c,coordinates)]
    if len(candidates)>1 or (candidates and len(ls[candidates[0]])!=1):
        raise ValueError('Ambiguous exact master location')
    if not candidates: return None
    m=candidates[0]; loc=pkg.location(m)
    current=parse(repr(loc) if type(loc) is dict else str(loc),axes)
    if not same_coordinates(current,coordinates): raise ValueError('Font state changed. Scan again.')
    return ls[m][0]


@lru_cache(maxsize=16)
def variation_model(axis_order, normalized_locations):
    # Cache only mathematical supports, never FontLab layers or artwork.
    try:
        from fontTools.varLib.models import VariationModel
    except ImportError:
        from fontlab_private.fontTools.varLib.models import VariationModel
    return VariationModel([dict(c) for c in normalized_locations],axisOrder=list(axis_order))


@lru_cache(maxsize=16)
def design_support_model(axis_design, locations):
    """Normalize unchanged mathematical source supports only once.

    The key includes complete axis ranges and all source coordinates, so a
    different designspace or support set cannot reuse an incorrect model.
    No native objects or glyph geometry are retained.
    """
    try:
        from fontTools.varLib.models import normalizeValue
    except ImportError:
        from fontlab_private.fontTools.varLib.models import normalizeValue
    order=tuple(tag for tag,_ in axis_design)
    supports=tuple(tuple((tag,normalizeValue(x,design)) for (tag,design),x in zip(axis_design,c)) for c in locations)
    return variation_model(order,supports)


def master_interpolator(model, location):
    # One set of weights for all matrix entries and advance width.
    if callable(getattr(model,'getMasterScalars',None)):
        weights=tuple((i,w) for i,w in enumerate(model.getMasterScalars(location)) if w!=0)
        return lambda values: sum(w*values[i] for i,w in weights)
    return lambda values: model.interpolateFromMasters(location,values)


def composite_preview(pkg,glyph_name,coordinates,axes,parse,location,Q,T,inventory,snapshot,root_layer,source_cache=None,include_nodes=True,root_inventory=None,root_snapshot=None,snapshot_inventory=None,root_empty=False):
    """Experimental component-transform fallback; native leaf geometry, no font edits.

    Only consistent, component-only stored layers are accepted. Model interpolation
    is not a certification of FontLab's native auto-anchor/recipe evaluation.
    """
    masters=tuple(str(m) for m in read(pkg,'masters'))
    if not masters or len(set(masters))!=len(masters): raise ValueError('Ambiguous master inventory')
    master_set=set(masters); models={}
    # Source cache is gesture-local and contains only immutable numerical data.
    key=(glyph_name,masters,tuple((a['tag'],tuple(a['design'])) for a in axes))
    shared=source_cache.setdefault(key,{}) if source_cache is not None else {}
    coords=shared.setdefault('coordinates',{}); records=shared.setdefault('records',{})
    defaults=tuple(a['design'][1] for a in axes)
    def coordinate(m):
        if m not in coords:
            loc=pkg.location(m)
            coords[m]=parse(repr(loc) if type(loc) is dict else str(loc),axes)
        return coords[m]
    def interpolate_for(names):
        # Each glyph has its own source support. Missing package masters are not
        # synthetic zero deltas and must not be added to its variation model.
        if names not in models:
            locations=[coordinate(m) for m in names]
            if len(set(locations))!=len(locations): raise ValueError('Duplicate master locations')
            exact=[i for i,c in enumerate(locations) if same_coordinates(c,coordinates)]
            if len(exact)>1: raise ValueError('Ambiguous exact master location')
            if exact:
                scalar=lambda values: values[exact[0]]
            else:
                if defaults not in locations: raise ValueError('Missing designspace default in stored composite masters')
                if any(len(c)!=len(axes) or any(not a['design'][0]<=x<=a['design'][2] for a,x in zip(axes,c)) for c in locations):
                    raise ValueError('Master outside design range')
                try:
                    from fontTools.varLib.models import normalizeValue
                except ImportError:
                    from fontlab_private.fontTools.varLib.models import normalizeValue
                def normalize(c): return {a['tag']:normalizeValue(x,a['design']) for a,x in zip(axes,c)}
                axis_design=tuple((a['tag'],tuple(a['design'])) for a in axes)
                model=design_support_model(axis_design,tuple(locations)); norm=normalize(coordinates)
                scalar=master_interpolator(model,norm)
            def interpolate(values):
                v=float(scalar(values))
                if not math.isfinite(v): raise ValueError('Invalid interpolated component value')
                return v
            models[names]=interpolate
        return models[names]
    def record(layer):
        refs=[]
        for sh in read(layer,'shapes'):
            sd=optional(sh,'shapeData')
            if not (optional(sh,'isComponent') or optional(sd,'isComponent')):
                raise ValueError('Mixed or unsupported composite shapes')
            name=optional(sd,'componentGlyph'); target=optional(sd,'componentLayer','')
            if not isinstance(name,str) or not name: raise ValueError('Component reference unavailable')
            target=str(target or '')
            tx=read(sh,'transform'); mat=tuple(float(read(tx,k)) for k in ('m11','m12','m21','m22','dx','dy'))
            if not all(math.isfinite(v) for v in mat): raise ValueError('Invalid component transform')
            if optional(tx,'isAffine') is False: raise ValueError('Non-affine component transform')
            refs.append((name,target,mat))
        if not refs: raise ValueError('Stored component references unavailable')
        return refs
    def empty(path): return bool(read(path,'isEmpty'))
    def native(layer): return geometry(layer,Q,T,lambda l:preview_nodes(read(l,'getContours')),include_nodes=include_nodes)
    cache={}
    def resolve(name,stack,provided=None):
        if name in stack or len(stack)>=16: raise ValueError('Component dependency cycle or depth limit')
        if name in cache: return cache[name]
        g=pkg.findName(name)
        if g is None or str(optional(g,'name',''))!=name: raise ValueError('Component glyph not found: '+name)
        ls=root_inventory if not stack and root_inventory is not None else inventory(g)
        before=root_snapshot if not stack and root_snapshot is not None else (snapshot_inventory(g,ls) if snapshot_inventory is not None else snapshot(g))
        try:
            # Exact stored layers also work for nested component glyphs.
            candidates=[m for m in ls if m in master_set and same_coordinates(coordinate(m),coordinates)]
            if len(candidates)>1 or (candidates and len(ls[candidates[0]])!=1):
                raise ValueError('Ambiguous exact master location')
            layer=ls[candidates[0]][0] if candidates else (provided if provided is not None else g.interpolateInstance(location,False))
            try:
                if not stack and root_empty and not candidates: p,ns=Q.QPainterPath(),None
                else: p,ns=native(layer)
            except ValueError:
                # A stored reference-only layer can have no readable ink bounds.
                # Reconstruct only from verified component references below.
                if not candidates: raise
                record(layer)
                p,ns=Q.QPainterPath(),None
            if not empty(p):
                result=(p,ns,advance(layer))
            else:
                names=tuple(m for m in masters if m in ls)
                if not names: raise ValueError('Stored component references unavailable')
                layers=[]
                for m in names:
                    group=ls[m]
                    if len(group)!=1: raise ValueError('Missing or ambiguous composite master: '+m)
                    layers.append(group[0])
                interpolate=interpolate_for(names)
                source_key=(name,names,before)
                data=records.get(source_key)
                if data is None:
                    rows=[record(l) for l in layers]
                    signature=tuple(r[0] for r in rows[0])
                    if any(tuple(r[0] for r in row)!=signature for row in rows): raise ValueError('Component order or references differ between masters')
                    for m,row in zip(names,rows):
                        if any(target not in ('',m) for _,target,_ in row): raise ValueError('Fixed or special component layer unsupported')
                    matrices=tuple(tuple(tuple(row[i][2][j] for row in rows) for j in range(6)) for i in range(len(signature)))
                    widths=tuple(advance(l) for l in layers)
                    data=(signature,matrices,widths); records[source_key]=data
                signature,matrices,widths=data
                p=Q.QPainterPath(); p.setFillRule(T.Qt.WindingFill); nodes=[]; have_nodes=include_nodes
                for i,child in enumerate(signature):
                    mat=[interpolate(values) for values in matrices[i]]
                    tx=Q.QTransform(*mat)
                    cp,cn,_=resolve(child,stack+(name,))
                    if empty(cp): raise ValueError('Empty component outline: '+child)
                    p.addPath(tx.map(cp))
                    if include_nodes and cn:
                        for closed,points in cn:
                            mapped=[]
                            for x,y,on,smooth,kind in points:
                                point=tx.map(T.QPointF(x,y)); mapped.append((float(read(point,'x')),float(read(point,'y')),on,smooth,kind))
                            nodes.append((closed,tuple(mapped)))
                    else: have_nodes=False
                result=(p,tuple(nodes) if have_nodes else None,interpolate(widths))
            cache[name]=result
            return result
        finally:
            if snapshot(g)!=before: raise ValueError('Observed component state changed during preview')
    return resolve(glyph_name,(),root_layer)
