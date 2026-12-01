# -*- coding: utf-8 -*-
"""Read-only font production audit. No font mutations, builds or export."""
import math
import os
import ntpath
import re


def read(obj, name, default=None):
    try:
        value = getattr(obj, name)
        return value() if callable(value) else value
    except Exception:
        return default


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError, OverflowError):
        return None


def context(fl):
    font = fl.CurrentFont()
    if font is None:
        raise ValueError('No font open')
    pkg = fl.flPackage(font)
    ident = read(pkg, 'fgId')
    return font, pkg, (ident, str(read(font, 'path', '')))


def scan(fl):
    font, pkg, ident = context(fl)
    info = read(pkg, 'info')
    masters = [str(m) for m in (read(pkg, 'masters', ()) or ())]
    if not masters or len(set(masters)) != len(masters):
        raise ValueError('Master list unavailable')
    raw = read(font, 'glyphs')
    if raw is None:
        raise ValueError('Glyph list unavailable')
    names = sorted(set(str(read(g, 'name', '')) for g in raw) - {''})
    if not names:
        raise ValueError('Glyph list unavailable')
    metrics = {k: number(read(info, v)) for k,v in (
        ('WinAscent','openTypeOS2WinAscent'), ('WinDescent','openTypeOS2WinDescent'),
        ('TypoAscender','openTypeOS2TypoAscender'), ('TypoDescender','openTypeOS2TypoDescender'),
        ('TypoLineGap','openTypeOS2TypoLineGap'), ('hhea Ascender','openTypeHheaAscender'),
        ('hhea Descender','openTypeHheaDescender'), ('hhea LineGap','openTypeHheaLineGap'))}
    naming = []
    for label, attr, required in (
        ('Family Name','familyName',True), ('Style Name','styleName',True),
        ('CFF Full Name','postscriptFullName',False), ('PostScript Name','postscriptFontName',True),
        ('Typographic Family','openTypeNamePreferredFamilyName',False),
        ('Typographic Subfamily','openTypeNamePreferredSubfamilyName',False),
        ('Version','openTypeNameVersion',False), ('Unique ID','openTypeNameUniqueID',False), ('Designer','openTypeNameDesigner',False), ('Copyright','copyright',False),
        ('Trademark','trademark',False), ('Manufacturer','openTypeNameManufacturer',False),
        ('Vendor URL','openTypeNameManufacturerURL',False), ('Designer URL','openTypeNameDesignerURL',False),
        ('Description','openTypeNameDescription',False), ('License','openTypeNameLicense',False),
        ('License URL','openTypeNameLicenseURL',False), ('Weight class','openTypeOS2WeightClass',False),
        ('Width class','openTypeOS2WidthClass',False)):
        val = read(info,attr)
        text = None if val is None else str(val).strip()
        status = 'Not available' if text is None else 'Missing' if not text and required else 'Optional' if not text else 'Present'
        if label == 'PostScript Name' and text and (len(text)>63 or any(not 33<=ord(c)<=126 or c in '[](){}<>/%' for c in text)):
            status = 'Invalid PostScript name'
        naming.append((label, text, status))
    zones = [(label,read(info,attr)) for label,attr in (
        ('BlueValues','postscriptBlueValues'), ('OtherBlues','postscriptOtherBlues'),
        ('StemSnapH','postscriptStemSnapH'), ('StemSnapV','postscriptStemSnapV'))]
    rows = {m:{'high':None,'low':None,'ink':0,'empty':0,'unknown':0,'hinted':0,'unhinted':0,'hint_unknown':0,'auto_api':0} for m in masters}
    for name in names:
        g = None
        try: g = pkg.findName(name)
        except Exception: pass
        layers = read(g, 'layers')
        by_master = {}
        if layers is not None:
            for ly in layers:
                if read(ly,'isMasterLayer',False) and not read(ly,'isService',False):
                    by_master.setdefault(str(read(ly,'name','')),[]).append(ly)
        for m,r in rows.items():
            found = by_master.get(m,[])
            if len(found)!=1:
                r['unknown']+=1; continue
            ly=found[0]; box=read(ly,'inkBox')
            y,h,w = (number(read(box,k)) for k in ('y','height','width'))
            if y is None or h is None or w is None or h<0 or w<0:
                r['unknown']+=1; continue
            if h==0 or w==0:
                # A populated layer with zero ink can indicate an unresolved component.
                shapes=number(read(ly,'shapesCount'))
                if shapes == 0: r['empty']+=1
                else: r['unknown']+=1
                continue
            r['ink']+=1
            high,low=y+h,y
            if r['high'] is None or high>r['high'][0]: r['high']=(high,name)
            if r['low'] is None or low<r['low'][0]: r['low']=(low,name)
            flag=read(ly,'hasHints')
            if flag is True or flag==1: r['hinted']+=1
            elif flag is False or flag==0: r['unhinted']+=1
            else: r['hint_unknown']+=1
            try:
                if callable(getattr(ly,'autohint',None)): r['auto_api']+=1
            except Exception: pass
    high=max((r['high'][0],r['high'][1],m) for m,r in rows.items() if r['high'] is not None) if any(r['high'] is not None for r in rows.values()) else None
    low=min((r['low'][0],r['low'][1],m) for m,r in rows.items() if r['low'] is not None) if any(r['low'] is not None for r in rows.values()) else None
    suggested=(max(0,math.ceil(high[0])), max(0,math.ceil(-low[0]))) if high and low else None
    upm=number(read(info,'unitsPerEm'))
    if upm is None: upm=number(read(pkg,'upm'))
    path = str(read(font, 'path', '') or '')
    try: size = os.path.getsize(path) if path and os.path.isfile(path) else None
    except OSError: size = None
    chars=set(); encoding_unknown=0; char_map={}
    for name in names:
        try:
            codes=read(font[name], 'unicodes')
            if codes is None: raise ValueError('Unicode unavailable')
            for cp in codes:
                if isinstance(cp,int) and not isinstance(cp,bool) and 0<=cp<=0x10FFFF and not 0xD800<=cp<=0xDFFF:
                    chars.add(cp); char_map.setdefault(cp,name)
        except Exception: encoding_unknown+=1
    layout=read(font,'features'); keys=read(layout,'keys')
    tags=None
    if keys is not None:
        try: tags=list(dict.fromkeys(str(k) for k in keys if re.fullmatch(r'[A-Za-z0-9]{4}',str(k))))
        except Exception: pass
    prefix=read(layout,'get_prefix')
    def clean(code):
        return re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', ' ', code)
    systems=None
    if isinstance(prefix,str):
        systems=list(dict.fromkeys('%s / %s'%m for m in re.findall(r'\blanguagesystem\s+(\w{4})\s+(\w{3,4})\s*;',clean(prefix))))
    locl=None
    if tags is not None:
        if 'locl' not in tags: locl=[]
        else:
            try:
                getter=getattr(layout,'get_feature',None); code=getter('locl') if callable(getter) else layout['locl']
                if isinstance(code,str): locl=list(dict.fromkeys(re.findall(r'\blanguage\s+(\w{3,4})\b',clean(code))))
            except Exception: pass
    source=dict(filename=ntpath.basename(path) or None, filesize=size, format=ntpath.splitext(path)[1].lstrip('.').upper() or None,
                characters=len(chars), encoding_unknown=encoding_unknown, features=tags, systems=systems, locl=locl)
    return dict(source=source, char_map=char_map, identity=ident, glyph_count=len(names), masters=rows, metrics=metrics, naming=naming,
                zones=zones, high=high,low=low,suggested=suggested,upm=upm,
                unknown=sum(r['unknown'] for r in rows.values()))


def specimen_titles(result):
    """Display names only: preserve all original metadata in the audit table."""
    values={key:value for key,value,_ in result['naming']}
    family=values.get('Typographic Family') or values.get('Family Name') or values.get('PostScript Name') or result.get('source',{}).get('filename') or '--'
    full=values.get('CFF Full Name') or family
    def clean(value):
        # FontLab can generate synthetic style names such as :op=18,wd=100,wt=400.
        return re.split(r'\s*:\s*[A-Za-z0-9_]+\s*[=<>]',str(value),maxsplit=1)[0].strip()
    family=clean(family) or '--'; full=clean(full) or family
    return tuple(dict.fromkeys((full,family)))


def naming_specimen(pkg,result,active,Q,T,preview):
    """Try actual glyph outlines for one master at a time; never mix masters.

    Sparse layers use native interpolation at the requested master. If that
    fails, a complete specimen at the design default is explicitly identified.
    No font writes, export, installation, or OS font selection.
    """
    masters=tuple(str(m) for m in (read(pkg,'masters',()) or ()))
    default=str(read(pkg,'defaultMaster','') or '')
    candidates=tuple(dict.fromkeys(m for m in (active,default) if m in masters))
    for master in candidates:
        location=None
        glyph_cache={}
        for title in specimen_titles(result):
            if not title or len(title)>100: continue
            try:
                path=Q.QPainterPath(); path.setFillRule(T.Qt.WindingFill); x=0.0
                for ch in title:
                    name=result['char_map'].get(ord(ch))
                    if not name: raise ValueError('Missing character')
                    if name not in glyph_cache:
                        g=pkg.findName(name)
                        if g is None: raise ValueError('Missing glyph')
                        layers=[ly for ly in (read(g,'layers',[]) or []) if str(read(ly,'name',''))==master and read(ly,'isMasterLayer',False) and not read(ly,'isService',False)]
                        if len(layers)>1: raise ValueError('Ambiguous layer')
                        if layers: ly=layers[0]
                        else:
                            if location is None: location=pkg.location(master)
                            ly=g.interpolateInstance(location,False)
                        advance=preview.advance(ly)
                        part,_=preview.geometry(ly,Q,T,lambda _:None,include_nodes=False)
                        glyph_cache[name]=(part,advance)
                    part,advance=glyph_cache[name]
                    if not read(part,'isEmpty',True):
                        tx=Q.QTransform(); tx.translate(x,0); path.addPath(tx.map(part))
                    elif not ch.isspace(): raise ValueError('Outline unavailable')
                    x+=advance
                if read(path,'isEmpty',True): raise ValueError('Empty specimen')
                return path,title,master
            except Exception:
                continue
    raise ValueError('Outline specimen unavailable')
