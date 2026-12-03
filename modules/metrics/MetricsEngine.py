# -*- coding: utf-8 -*-
"""Native layer metrics and missing-anchor copy. No writes on import or Scan."""
import math
import re


def read(obj, key, default=None):
    try:
        v = getattr(obj, key)
        return v() if callable(v) else v
    except Exception:
        return default


def context(fl, master):
    font = fl.CurrentFont()
    if font is None:
        raise RuntimeError('Open a font first.')
    pkg = fl.flPackage(font)
    ident = read(pkg, 'fgId')
    if ident is None or master in ('', '--', None):
        raise RuntimeError('Font or active master unavailable.')
    return pkg, (ident, str(read(font, 'path', '')), str(master))


def layer(pkg, name, master):
    g = pkg.findName(name)
    if g is None or read(g, 'name') != name:
        raise ValueError('Glyph not found: ' + name)
    layers = [l for l in read(g, 'layers', ()) if read(l, 'name') == master
              and read(l, 'isMasterLayer', False) and not read(l, 'isService', False)]
    if len(layers) != 1:
        raise ValueError('Master layer unavailable: ' + name + ' / ' + master)
    return g, layers[0]


def num(v):
    n = float(v)
    if not math.isfinite(n):
        raise ValueError('Invalid metric')
    return n


def anchors(ly):
    raw = read(ly, 'anchors')
    if raw is None:
        raise ValueError('Cannot read anchors')
    result = {}
    for a in raw:
        name = str(read(a, 'name', '') or '')
        p = read(a, 'point')
        if not name or name in result or p is None:
            raise ValueError('Unnamed, duplicate or unreadable anchor')
        result[name] = (a, (num(read(p, 'x')), num(read(p, 'y')),
                            bool(read(a, 'hasExpression', False)), bool(read(a, 'isLatch', False)),
                            read(a, 'cloudEnabled'), read(a, 'markEnabled'), read(a, 'anchor'),
                            read(a, 'expressionX', ''), read(a, 'expressionY', '')))
    return result


def component_refs(ly):
    """Read existing linked component names, including nested containers."""
    refs=[]
    count=[0]
    def walk(shape, depth=0):
        count[0]+=1
        if count[0]>300 or depth>10:
            raise ValueError('Component traversal limit')
        if read(shape, 'isComponent', False):
            name=read(read(shape, 'shapeData'), 'componentGlyph')
            if name is None: raise ValueError('Cannot read component reference')
            refs.append(str(name))
        if read(shape, 'isComposite', False):
            for child in read(shape, 'includesList', ()) or (): walk(child, depth+1)
    shapes=read(ly, 'shapes')
    if shapes is None: raise ValueError('Cannot read shapes')
    for shape in shapes: walk(shape)
    return tuple(refs)


def dynamic_anchor(v):
    return bool(v[2] or v[3] or v[7] or v[8])


def anchor_copy_matches(actual, expected):
    # A latched/expression-driven source is copied at its resolved location,
    # not with a binding to the source glyph's contour or formula.
    return (abs(actual[0]-expected[0])<=0.01 and abs(actual[1]-expected[1])<=0.01
            and actual[4:7]==expected[4:7]
            and (not dynamic_anchor(actual) if dynamic_anchor(expected) else actual==expected))


def prepare_anchor(fl, name, original):
    """Create a fresh free-position anchor from resolved scalar data only.

    Do not use the flPinPoint copy constructor: copied native identity or
    history may interfere with editing anchors on independent glyphs.
    """
    from PythonQt.QtCore import QPointF
    _, v=original
    a=fl.flPinPoint(QPointF(float(v[0]), float(v[1])))
    a.name=name
    for key, value in zip(('anchor','cloudEnabled','markEnabled'), (v[6],v[4],v[5])):
        if value is not None: setattr(a,key,value)
    return a


def snapshot(ly):
    width = num(read(ly, 'advanceWidth'))
    box = read(ly, 'inkBox')
    if box is None:
        raise ValueError('Cannot read ink bounds')
    x, w = num(read(box, 'x')), num(read(box, 'width'))
    expr = tuple(read(ly, k) for k in ('metricsLeft', 'metricsRight', 'metricsWidth'))
    if any(v is None for v in expr):
        raise ValueError('Cannot read metric expressions')
    return {'metrics': (x, width-x-w, width), 'ink': w,
            'expressions': tuple(str(v) for v in expr),
            'anchors': {n: v[1] for n,v in anchors(ly).items()},
            'auto': bool(read(ly, 'autoLayer', False)),
            'locked': bool(read(ly, 'isLocked', False))}


def names(text):
    return list(dict.fromkeys(n.lstrip('/') for n in re.split(r'[\s,/]+', text.strip()) if n.lstrip('/')))


def linked(s):
    # Native numeric expressions are allowed; nonnumeric expressions are existing links.
    for v in s['expressions']:
        if v.strip():
            try: num(v.strip())
            except Exception: return True
    return False


def same(a,b):
    return abs(a-b) < 0.51


def plan(fl, master, source, targets, mode, all_masters=False, side_scope="Both", anchor_filter=None):
    pkg, ident = context(fl, master)
    if not source or not targets:
        raise ValueError('Enter one source and at least one target glyph name.')
    if mode not in ('Sidebearings','Width','Anchors'):
        raise ValueError('Unknown operation')
    if side_scope not in ('Both', 'LSB', 'RSB'): raise ValueError('Unknown sidebearing scope')
    g, _ = layer(pkg, source, master)
    masters = [master]
    if all_masters:
        masters = [str(v) for v in (read(pkg, 'masters', ()) or ())]
        if not masters or master not in masters or len(set(masters)) != len(masters):
            raise ValueError('Master list unavailable.')
    rows=[]
    for m in masters:
        _, src = layer(pkg, source, m)
        s = snapshot(src)
        for target in targets:
            if target == source: continue
            row={'target':target, 'master':m, 'source':s, 'before':None, 'pending':(), 'status':''}
            try:
                _, dest = layer(pkg,target,m); d=snapshot(dest); row['before']=d
                if d['locked']:
                    row['status']='Skip: locked / auto layer'
                elif mode=='Anchors':
                    wanted=tuple(n for n in s['anchors'] if anchor_filter is None or n==anchor_filter)
                    p=tuple(n for n in wanted if n not in d['anchors'])
                    if not wanted:
                        row['status']='Review: No source anchors found'
                    elif not p:
                        row['status']=('Matching' if all(d['anchors'][n]==s['anchors'][n] or anchor_copy_matches(d['anchors'][n],s['anchors'][n]) for n in wanted)
                                       else 'Review: Existing anchors differ; not overwritten')
                    else:
                        if d['auto']:
                            refs=component_refs(dest)
                            if not refs:
                                row['status']='Review: AutoLayer has no materialized components'
                                rows.append(row); continue
                            row['auto_refs']=refs
                        row['pending']=p
                        notes=[]
                        if d['auto']: notes.append('AutoLayer off; keep component links')
                        if any(dynamic_anchor(s['anchors'][n]) for n in p): notes.append('Copy resolved anchor coordinates')
                        row['status']='Ready'+(' — '+'; '.join(notes) if notes else '')
                elif d['auto']:
                    row['status']='Skip: locked / auto layer'
                elif linked(d):
                    row['status']='Skip: existing metric link'
                elif mode=='Sidebearings' and d['expressions'][2].strip():
                    row['status']='Skip: fixed width expression'
                elif mode=='Width' and any(v.strip() for v in d['expressions'][:2]):
                    row['status']='Skip: fixed sidebearing expression'
                elif mode=='Sidebearings' and (s['ink']<=0 or d['ink']<=0):
                    row['status']='Skip: empty ink bounds'
                else:
                    ids={'Both':(0,1),'LSB':(0,),'RSB':(1,)}[side_scope] if mode=='Sidebearings' else (2,)
                    row['pending']=tuple(i for i in ids if not same(s['metrics'][i],d['metrics'][i]))
                    row['status']='Ready' if row['pending'] else 'Matching'
            except Exception as exc:
                row['status']='Review: '+str(exc)
            rows.append(row)
    return {'identity':ident,'source':source,'targets':tuple(targets),'mode':mode,'all':all_masters,'side_scope':side_scope,'anchor_filter':anchor_filter,'rows':rows}


def apply(fl, master, preview, selected=None):
    live=plan(fl,master,preview['source'],preview['targets'],preview['mode'],preview['all'],preview.get('side_scope','Both'),preview.get('anchor_filter'))
    if live!=preview:
        raise RuntimeError('Font, metrics or anchors changed. Scan again.')
    pkg,_=context(fl,master)
    results=[]
    for row in live['rows']:
        if not row['pending'] or (selected is not None and (row['target'],row['master']) not in selected): continue
        target,m=row['target'],row['master']; prefix=target+' ['+m+'] '
        try:
            srcg,src=layer(pkg,live['source'],m); g,dest=layer(pkg,target,m)
            if snapshot(src)!=row['source'] or snapshot(dest)!=row['before']:
                raise RuntimeError('Layer changed since Scan; skipped')
            if live['mode']=='Anchors':
                orig=anchors(src)
                prepared={n:prepare_anchor(fl,n,orig[n]) for n in row['pending']}
                if row['before']['auto']:
                    if component_refs(dest)!=row['auto_refs']:
                        raise RuntimeError('Component links changed since Scan')
                    dest.autoLayer=False
                    converted=snapshot(dest)
                    if (converted['auto'] or component_refs(dest)!=row['auto_refs']
                            or converted['anchors']!=row['before']['anchors']
                            or not all(same(a,b) for a,b in zip(converted['metrics'],row['before']['metrics']))):
                        raise RuntimeError('AutoLayer conversion needs review; no anchors added')
                for n in row['pending']:
                    if n in anchors(dest): raise RuntimeError('Anchor appeared; skipped')
                    dest.addAnchor(prepared[n])
            elif live['mode']=='Width':
                dest.advanceWidth=row['source']['metrics'][2]
            else:
                # Numeric native metric expressions, not links; FontLab applies spacing.
                for i in row['pending']:
                    setattr(dest,('metricsLeft','metricsRight')[i],format(row['source']['metrics'][i],'.10g'))
            changed=getattr(g,'changed',None)
            if callable(changed): changed()
            fl.Update()
            after=snapshot(dest)
            if live['mode']=='Anchors':
                ok=all(n in after['anchors'] and anchor_copy_matches(after['anchors'][n],row['source']['anchors'][n]) for n in row['pending'])
                ok=ok and all(after['anchors'].get(n)==v for n,v in row['before']['anchors'].items())
                # Verify that adding destination pins did not alter source anchors.
                ok=ok and snapshot(src)['anchors']==row['source']['anchors']
                if row['before']['auto']:
                    ok=ok and not after['auto'] and component_refs(dest)==row['auto_refs']
                    ok=ok and all(same(a,b) for a,b in zip(after['metrics'],row['before']['metrics']))
            else:
                ids={'Both':(0,1),'LSB':(0,),'RSB':(1,)}[live['side_scope']] if live['mode']=='Sidebearings' else (2,)
                ok=all(same(after['metrics'][i],row['source']['metrics'][i]) for i in ids)
                if live['mode']=='Sidebearings':
                    ok=ok and all(same(after['metrics'][i],row['before']['metrics'][i]) for i in (0,1) if i not in ids)
            results.append(prefix+('PASS' if ok else 'REVIEW: readback mismatch'))
        except Exception as exc:
            results.append(prefix+'REVIEW: '+str(exc)+' (check for partial changes)')
    return results


def find_action(menu, target):
    for action in read(menu,'actions',[]) or []:
        if read(action,'objectName')==target: return action
        sub=read(action,'menu')
        if sub is not None:
            found=find_action(sub,target)
            if found is not None: return found
    return None
