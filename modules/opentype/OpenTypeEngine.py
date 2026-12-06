# -*- coding: utf-8 -*-
"""OpenType Studio Alpha 37: scoped shared lookup writer; preserves Native Signal Writer."""
import re
from collections import Counter, defaultdict
import importlib.util
from pathlib import Path

_lig_spec = importlib.util.spec_from_file_location(
    "_nghiatype_ot_ligature_names", Path(__file__).resolve().parent.parent / "LigatureNames.py")
ligature = importlib.util.module_from_spec(_lig_spec)
_lig_spec.loader.exec_module(ligature)

_latin_spec = importlib.util.spec_from_file_location(
    "_nghiatype_ot_latin_names", Path(__file__).resolve().parent.parent / "GlyphLatin.py")
latin_names = importlib.util.module_from_spec(_latin_spec)
_latin_spec.loader.exec_module(latin_names)


def read_qt_value(obj, name, default=None):
    try:
        v = getattr(obj, name)
        return v() if callable(v) else v
    except Exception:
        return default


def clean(code):
    return re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', lambda m: ' ' * len(m.group()), code)

CLASS = re.compile(r'@([\w.\-]+)\s*=\s*\[([^\]]*)\]\s*;')
RULE = re.compile(r'\b(?:sub|substitute)\s+([^;]+?)\s+by\s+([^;]+);')
NAME = re.compile(r'^[A-Za-z_][\w.\-]*$')
SIMPLE = re.compile(r'^(?:ss(?:0[1-9]|1\d|20)|smcp|c2sc|numr|dnom|onum|lnum|pnum|tnum|sups|subs|sinf|zero|salt)$')


def snapshot(font, fontlab=None):
    if font is None:
        raise ValueError('Open a font in FontLab first.')
    names = read_qt_value(font, 'keys', None)
    if names is None:
        raise RuntimeError('Cannot read font glyph names.')
    names = [str(n) for n in names]
    layout = read_qt_value(font, 'features')
    if layout is None:
        raise RuntimeError('Cannot read font.features.')
    keys = read_qt_value(layout, 'keys', None)
    if keys is None:
        raise RuntimeError('Cannot read feature tags.')
    warnings = []
    prefix = read_qt_value(layout, 'get_prefix', None)
    if not isinstance(prefix, str):
        warnings.append('FEA prefix unavailable; scan is incomplete.')
        prefix = ''
    features = {}
    for tag in keys:
        tag = str(tag)
        try:
            getter = getattr(layout, 'get_feature', None)
            value = getter(tag) if callable(getter) else layout[tag]
            if not isinstance(value, str):
                raise TypeError('Expected text, got ' + type(value).__name__)
            features[tag] = value
        except Exception as e:
            warnings.append('Feature %s: %s' % (tag, e))
    native = {}
    native_origins = {}
    package_records = None
    if fontlab is not None:
        try: package_records = native_package_records(current_package(fontlab))
        except Exception as exc: warnings.append("Native package reader unavailable: " + str(exc))
    groups = read_qt_value(font, 'groups')
    raw = read_qt_value(groups, 'asDict', None)
    if not isinstance(raw, dict):
        warnings.append('Classes panel route font.groups.asDict() unavailable.')
    else:
        prefix_classes = {m[1]:m[2].split() for m in CLASS.finditer(clean(prefix))}
        for key, item in raw.items():
            name = str(key).lstrip('@')
            if isinstance(item, (tuple, list)) and len(item) == 2:
                members, mode = item
                is_fea = str(mode) == 'FeaClassGroupMode'
                if not is_fea: continue
                if isinstance(members, (tuple, list)) and all(isinstance(g, str) for g in members):
                    native[name] = list(members); native_origins[name] = 'Classes panel'; continue
            else:
                is_fea = read_qt_value(item, 'isFeaGroup', None)
                mode = str(read_qt_value(item, 'mode', ''))
                if is_fea is False or mode in ('KernLeftGroupMode','KernRightGroupMode','KernBothSideGroupMode'): continue
                if not (is_fea is True or mode == 'FeaClassGroupMode'):
                    warnings.append('Unrecognized native group type: ' + name); continue
            try:
                direct=groups[key]
                if isinstance(direct,(tuple,list)) and len(direct)==2 and str(direct[1])=='FeaClassGroupMode' and isinstance(direct[0],(tuple,list)) and all(isinstance(g,str) for g in direct[0]):
                    native[name]=list(direct[0]); native_origins[name]='Classes panel'; continue
            except Exception: pass
            # FontLab 8: independent ordered package records, joined by group ID.
            if package_records is not None:
                gid = read_qt_value(item, 'id', None)
                try: gid = int(gid)
                except (TypeError, ValueError): gid = None
                rec = package_records.get(gid)
                if rec is not None and not rec[0] and rec[1].lstrip('@') == name:
                    native[name] = list(rec[3]); native_origins[name] = 'Classes panel'; continue
                warnings.append('Native package record unavailable for @' + name)
            # fgGroup objects are documented; their ordered member getter is not.
            # A matching prefix gives a usable FEA representation, NOT independent native readback.
            if name in prefix_classes:
                native_origins[name] = 'Classes panel / FEA view'
            else:
                warnings.append('Native OpenType class has no readable member list: ' + name)
    result = inspect(names, prefix, features, native, warnings)
    for c in result['classes'].values():
        if c['origin'] == 'FEA prefix' and c['name'] in native_origins:
            c['display_origin'] = native_origins[c['name']]
    for c in result['classes'].values():
        c['native_confirmed'] = c['origin']=='Classes panel' or (c['origin']=='FEA prefix' and c['name'] in native_origins)
        c['member_source'] = 'native' if c['origin']=='Classes panel' else 'fea'
    # Prefer direct native records to their generated FEA mirror.
    result['native_keys'] = {k for k,c in result['classes'].items() if c['native_confirmed'] and (c['origin']=='Classes panel' or 'Classes panel:'+c['name'] not in result['classes'])}
    return result


def visible_classes(data):
    """Native OpenType only; FEA declarations remain available to the parser."""
    keys=data.get('native_keys')
    if keys is None:
        keys={k for k,c in data['classes'].items() if c['origin']=='Classes panel'}
    return {k:c for k,c in data['classes'].items() if k in keys}


def visible_issues(data):
    # FEA class issues are relevant to Features/Validation, even if not editable.
    return [r for r in data['issues'] if r[1]!='kern' and not r[1].startswith('kern:') and not (r[1] in data['classes'] and data['classes'][r[1]]['used']==['kern'])]


# Lightweight FEA structure reader; no FontTools dependency inside FontLab.
RULE_TYPES = {'Single', 'Class mapping', 'Multiple', 'Alternate', 'Ligature',
              'Contextual', 'Exception', 'Positioning', 'Lookup reference',
              'Feature reference', 'Unsupported rule'}
READONLY_RULES = RULE_TYPES - {'Single', 'Ligature'}
RULE_HELP = {
    'Class mapping':'Ordered class substitution: members at the same index are paired.',
    'Multiple':'One glyph is replaced by a sequence of glyphs.',
    'Alternate':'One glyph has several selectable alternatives.',
    'Contextual':'A rule applies only in the specified surrounding glyph context.',
    'Exception':'Context in which a substitution must not be applied.',
    'Positioning':'Adjusts glyph positions, not glyph identities.',
    'Lookup reference':'Named lookup is referenced; inspect its definition and dependencies.',
    'Feature reference':'Refers to another feature rather than a direct substitution.',
    'Unsupported rule':'Not fully interpreted by this reader; not necessarily invalid.',
    'Ligature':'A sequence of glyphs is replaced by one glyph.',
}


def fea_nodes(code):
    """Return (header, children) for blocks and (statement, None) otherwise."""
    root=[]; stack=[root]; start=0; closing=False
    text=clean(code)
    for m in re.finditer(r'[{};]',text):
        part=text[start:m.start()].strip(); start=m.end(); ch=m.group()
        if ch=='{':
            child=[]; stack[-1].append((part,child)); stack.append(child); closing=False
        elif ch=='}':
            if len(stack)>1: stack.pop()
            closing=True
        elif closing:
            closing=False
        elif part:
            stack[-1].append((part,None))
    return root


def inspect(names, prefix, features, native=None, warnings=None):
    names=set(names); warnings=list(warnings or []); classes={}; issues=[]; rules={}; pairs=[]
    lookup_defs={}; lookup_usage={}; mark_classes=set(); roles={}; rule_types={}; lookup_refs={}
    def issue(kind,scope,detail):
        row=(kind,scope,detail)
        if row not in issues: issues.append(row)
    def add_class(name,members,origin):
        key=origin+':'+name
        if key in classes: issue('Review',origin,'Repeated definition @'+name); return
        classes[key]=dict(name=name,members=list(members),origin=origin,used=[])
        for g in set(members):
            if NAME.fullmatch(g) and g not in names: issue('Error',key,'Unknown glyph '+g)
    for n,members in (native or {}).items(): add_class(n,members,'Classes panel')
    for origin,code in [('FEA prefix',prefix)]+list(features.items()):
        for m in CLASS.finditer(clean(code)): add_class(m[1],m[2].split(),origin)
        mark_classes.update(re.findall(r'\bmarkClass\s+[^;]*?@([\w.\-]+)\s*;',clean(code)))
    def resolve(token,tag):
        if not token.startswith('@'): return None
        name=token[1:]; local=[k for k,c in classes.items() if c['name']==name and c['origin']==tag]
        glob=[k for k,c in classes.items() if c['name']==name and c['origin'] in ('Classes panel','FEA prefix')]
        candidates=local or glob
        if candidates and all(classes[k]['members']==classes[candidates[0]]['members'] for k in candidates): return candidates[0]
        if candidates: issue('Review',tag,'Conflicting definitions @'+name)
        return None
    def parse_tree(code):
        # Strip class declarations before reading rules, but retain source text separately.
        return fea_nodes(CLASS.sub('',clean(code)))
    trees={tag:parse_tree(code) for tag,code in features.items()}; prefix_tree=parse_tree(prefix)
    def collect(nodes,origin):
        for head,children in nodes:
            if children is None: continue
            m=re.fullmatch(r'lookup\s+([\w.\-]+)(?:\s+useExtension)?',head)
            if m:
                n=m[1]
                if n in lookup_defs: issue('Review',origin,'Repeated lookup definition '+n)
                else: lookup_defs[n]=(origin,children)
            collect(children,origin)
    collect(prefix_tree,'FEA prefix')
    for tag,tree in trees.items(): collect(tree,tag)
    def use_class(n,tag):
        for c in classes.values():
            if c['name']==n and c['origin'] in (tag,'Classes panel','FEA prefix') and tag not in c['used']: c['used'].append(tag)
        if n not in mark_classes and not resolve('@'+n,tag): issue('Review',tag,'Unresolved or ambiguous class @'+n)
    def expand(expr,tag):
        if expr.startswith('@') and re.fullmatch(r'@[\w.\-]+',expr):
            k=resolve(expr,tag); return (classes[k]['members'],k) if k else (None,None)
        if expr.startswith('[') and expr.endswith(']'):
            values=expr[1:-1].split()
            return (values,None) if values and all(NAME.fullmatch(g) for g in values) else (None,None)
        return ([expr],None) if NAME.fullmatch(expr) else (None,None)
    def glyph_check(gs,tag):
        for g in gs:
            if g not in names: issue('Error',tag,'Unknown glyph '+g)
    def analyze(tag,nodes,rows,stack=(),origin=None):
        def row(a,b,kind,typ=None,count=True):
            rows.append((a,b,kind))
            if count: rule_types.setdefault(tag,Counter())[typ or kind]+=1
        def reference(n,contextual=False):
            lookup_usage.setdefault(n,set()).add(tag); lookup_refs.setdefault(tag,set()).add(n)
            if n not in lookup_defs: issue('Review',tag,'Unresolved lookup '+n); return False
            if n in stack: issue('Review',tag,'Cyclic lookup reference '+n); return False
            if not contextual:
                o,child=lookup_defs[n]; analyze(tag,child,rows,stack+(n,),o)
            else:
                # Traverse dependency only; do not turn context-dependent rules into unconditional mappings.
                o,child=lookup_defs[n]
                def dependencies(nodes,seen):
                    for h,k in nodes:
                        for cn in re.findall(r'@([\w.\-]+)',h): use_class(cn,tag)
                        for ref in re.findall(r'\blookup\s+([\w.\-]+)',h):
                            lookup_usage.setdefault(ref,set()).add(tag); lookup_refs.setdefault(tag,set()).add(ref)
                            if ref not in lookup_defs: issue('Review',tag,'Unresolved lookup '+ref)
                            elif ref not in seen: dependencies(lookup_defs[ref][1],seen|{ref})
                        if k is not None: dependencies(k,seen)
                dependencies(child,set(stack)|{n})
            return True
        for head,children in nodes:
            if children is not None:
                if head.startswith(('featureNames','cvParameters','parameters','table ')): continue
                m=re.fullmatch(r'lookup\s+([\w.\-]+)(?:\s+useExtension)?',head)
                if m: reference(m[1])
                elif head.startswith('feature '): analyze(tag,children,rows,stack,origin)
                else: row(head,'\u2014','Unsupported rule')
                continue
            if not head: continue
            for n in set(re.findall(r'@([\w.\-]+)',head)): use_class(n,tag)
            if head.startswith(('script ','language ','lookupflag ','markClass ','parameters ','name ','subtable','sizemenuname ')): continue
            m=re.fullmatch(r'lookup\s+([\w.\-]+)',head)
            if m:
                if not reference(m[1]): row(head,'\u2014','Lookup reference')
                continue
            if head.startswith('feature '): row(head,'\u2014','Feature reference'); continue
            if re.match(r'ignore\s+(?:sub|substitute|pos|position)\b',head): row(head,'\u2014','Exception'); continue
            if re.match(r'(?:pos|position|enum\s+pos|enumerate\s+position)\b',head): row(head,'\u2014','Positioning'); continue
            if re.match(r'(?:sub|substitute|rsub|reversesub)\b',head):
                if "'" in head or re.match(r'(?:rsub|reversesub)\b',head):
                    for n in re.findall(r'\blookup\s+([\w.\-]+)',head): reference(n,True)
                    row(head,'\u2014','Contextual'); continue
                m=re.fullmatch(r'(?:sub|substitute)\s+(.+?)\s+(by|from)\s+(.+)',head,re.S)
                if not m: row(head,'\u2014','Unsupported rule'); continue
                a,op,b=(v.strip() for v in m.groups()); aa,x=expand(a,tag); bb,y=expand(b,tag)
                if op=='from':
                    if aa and bb: glyph_check(aa+bb,tag)
                    row(a,b,'Alternate'); continue
                if aa and bb:
                    glyph_check(aa+bb,tag)
                    if len(aa)==len(bb) or len(bb)==1:
                        if x: roles.setdefault(classes[x]['name'],set()).add('source')
                        if y: roles.setdefault(classes[y]['name'],set()).add('target')
                        if x and y and len(aa)==len(bb):
                            pair=(tag,x,y)
                            if pair not in pairs: pairs.append(pair)
                        typ='Class mapping' if x or y or a.startswith('[') or b.startswith('[') else 'Single'
                        for i,(u,v) in enumerate(zip(aa,bb if len(bb)>1 else bb*len(aa))): row(u,v,'Included',typ,count=(i==0))
                        continue
                    if len(aa)==1 and len(bb)>1 and not (x or y or a.startswith('[') or b.startswith('[')):
                        row(a,b,'Multiple'); continue
                    if x or y or a.startswith('[') or b.startswith('['):
                        issue('Review',tag,'Class length mismatch: '+a+' / '+b); row(a,b,'Unsupported rule'); continue
                if all(NAME.fullmatch(t) for t in a.split()+b.split()):
                    glyph_check(a.split()+b.split(),tag)
                    if len(b.split())==1: row(a,b,'Included','Ligature' if len(a.split())>1 else 'Single'); continue
                    if len(a.split())==1: row(a,b,'Multiple'); continue
                row(a,b,'Unsupported rule'); continue
            row(head,'\u2014','Unsupported rule')
    for tag,tree in trees.items():
        if tag=='kern':
            for n in set(re.findall(r'@([\w.\-]+)',CLASS.sub('',clean(features[tag])))):
                for c in classes.values():
                    if c['name']==n and tag not in c['used']: c['used'].append(tag)
            continue
        rows=[]; analyze(tag,tree,rows); rules[tag]=rows
        # Repeated substitutions may be intentional across script/lookup scopes.
        if simple_editable(features[tag],rows):
            for pair,count in Counter((a,b) for a,b,k in rows if k=='Included').items():
                if count>1: issue('Review',tag,'Repeated substitution: '+' -> '.join(pair))
    for key,c in classes.items():
        # A repeated output is legal for positional class-to-class mappings.
        if roles.get(c['name'])=={'target'} and any(c['members']==classes[b]['members'] and c['name']==classes[b]['name'] for _,a,b in pairs): continue
        for g,count in Counter(c['members']).items():
            if count>1: issue('Review',key,'Duplicate member '+g)
    suggestions=discover(names)
    # For the new accented families, an authored base rule takes precedence
    # over existing suffix-based discovery, including a deliberately different
    # feature tag. Keep unrelated discovery behavior unchanged.
    family_bases = ligature.class_candidates(names)
    authored_bases = {b for tag in ('liga','dlig') for a,b,k in rules.get(tag, ())
                      if k == 'Included' and len(a.split()) > 1}
    for tag in ('liga','dlig'):
        if tag in suggestions:
            suggestions[tag] = [(a,b) for a,b in suggestions[tag]
                                if family_bases.get(b) not in authored_bases]
            if not suggestions[tag]:
                del suggestions[tag]
    # Feature ownership comes from an authored base rule, not the glyph name.
    for tag in ('liga', 'dlig'):
        if tag not in features or not simple_editable(features[tag], rules[tag]):
            continue
        if re.search(r'(?m)^\s*#\s*>', features[tag]):
            continue
        inferred = ligature_suggestions(names, rules[tag])
        if inferred:
            combined = set(suggestions.get(tag, ())) | set(inferred)
            # Do not offer two different substitutions for the same input.
            outputs = defaultdict(set)
            for a,b in combined:
                outputs[a].add(b)
            suggestions[tag] = sorted(((a,b) for a,b in combined if len(outputs[a]) == 1),
                                      key=lambda pair: (-len(pair[0].split()), pair))
    for tag,candidates in suggestions.items():
        rows=rules.setdefault(tag,[])
        if tag in features and not simple_editable(features[tag],rows): continue
        existing={(' '.join(a.split()),b) for a,b,k in rows if k=='Included'}
        existing_sources={a for a,b in existing}
        for a,b in candidates:
            if (a,b) not in existing and a not in existing_sources:
                rows.append((a,b,'Candidate')); issue('Suggestion',tag,'Candidate '+a+' -> '+b)
    return dict(names=names,prefix=prefix,features=features,classes=classes,rules=rules,pairs=pairs,issues=issues,warnings=warnings,suggestions=suggestions,
                rule_types={k:dict(v) for k,v in rule_types.items()},lookups={n:dict(origin=o,used=sorted(lookup_usage.get(n,())),nodes=nodes) for n,(o,nodes) in lookup_defs.items()},lookup_refs={k:sorted(v) for k,v in lookup_refs.items()})



# Names are conventions, not proof. Use independent feature evidence and a
# narrow set of recognized naming patterns; otherwise leave the row uncertain.
def _case_key(name):
    import unicodedata
    m=re.fullmatch(r'uni((?:[0-9A-Fa-f]{4})+)',name)
    if m:
        name=''.join(chr(int(m[1][i:i+4],16)) for i in range(0,len(m[1]),4))
    return unicodedata.normalize('NFC',name).casefold()


def _parts(name):
    base,sep,suffix=name.partition('.')
    return base,suffix if sep else ''


def _alternate_stem_key(name):
    """Case-sensitive, alias-aware display key; never rename actual glyphs.

    The shared Latin repertoire recognizes friendly and production names.
    Preserve all ligature components and their order, and keep unrecognized
    tokens literal. Do not fold accents, case or compatibility characters.
    """
    stem, _ = _parts(name)
    result = []
    for token in stem.split('_'):
        cp = ord(token) if re.fullmatch(r'[A-Za-z0-9]', token) else latin_names.codepoint(token)
        if cp is not None and 0 <= cp <= 0x10FFFF and not 0xD800 <= cp <= 0xDFFF:
            result.append(('unicode', cp))
        else:
            result.append(('name', token))
    return tuple(result)


def _name_options(source,tag,pool):
    base,suffix=_parts(source); key=_case_key(base)
    if tag in ('smcp','c2sc'):
        if suffix: return set() # language-specific variants need independent evidence
        return {g for g in pool if _case_key(_parts(g)[0])==key and _parts(g)[1] in ('sc','smcp','c2sc','small')}
    if tag in ('tnum','pnum','onum','lnum'):
        if base not in 'zero one two three four five six seven eight nine'.split(): return set()
        # Default figures have no explicit width/height semantics. Never guess it.
        style={'lf':('lining','prop'),'osf':('old','prop'),'tosf':('old','tab'),
               'lnum':('lining',None),'onum':('old',None),'tnum':(None,'tab'),
               'tf':(None,'tab'),'pnum':(None,'prop'),'':(None,None),
               # Explicit two-axis figure naming used by some FontLab fonts.
               'LP':('lining','prop'),'LT':('lining','tab'),
               'OP':('old','prop'),'OT':('old','tab')}
        if suffix not in style:return set()
        old=style[suffix]; axis=0 if tag in ('onum','lnum') else 1
        goal={'onum':'old','lnum':'lining','pnum':'prop','tnum':'tab'}[tag]
        result=set()
        for g in pool:
            b,v=_parts(g)
            if b!=base or g==source or v not in style:continue
            new=style[v]
            if new[axis] not in (goal,None):continue
            if old[1-axis] and new[1-axis] and old[1-axis]!=new[1-axis]:continue
            result.add(g)
        return result
    if tag=='aalt': return set() # can contain unrelated styles; use actual independent evidence
    suffixes={'case':('case','cap'),'sinf':('sinf','subs'),'subs':('subs','sinf'),'zero':('zero','slash'),
              'numr':('numr',),'dnom':('dnom',),'sups':('sups',),'ordn':('ordn','sups')}.get(tag,(tag,) if SIMPLE.fullmatch(tag) else ())
    if not suffixes or suffix:return set()
    return {base+'.'+v for v in suffixes if base+'.'+v in pool}


def mapping_expectations(data,tag,source_key,target_key,reference_key,reference,target,*,allow_aalt_naming=False):
    """Expected editable members relative to a reference. None means uncertain.

    Never learn order from the very pair being inspected. Cross-feature evidence
    is corroboration, not proof; only use aalt or its constituent feature rules.
    Display-only callers may additionally use unique alias-aware alternate stems.
    Auto Align retains its stricter independent-evidence policy.
    """
    reference=list(reference); target=list(target); names=set(data['names']); forward=reference_key==source_key
    sources=reference if forward else target; destinations=target if forward else reference
    pool=set(destinations); evidence={}
    for other,rows in data['rules'].items():
        if other==tag or not (tag=='aalt' or other=='aalt' or {tag,other}<= {'smcp','c2sc'}): continue
        # Do not use another feature that directly shares either class: it would
        # simply reflect the same ordering mistake.
        same_names={data['classes'][k]['name'] for k in (source_key,target_key) if k in data['classes']}
        if any(t==other and (data['classes'][a]['name'] in same_names or data['classes'][b]['name'] in same_names) for t,a,b in data['pairs']):continue
        for a,b,k in rows:
            if k=='Included' and NAME.fullmatch(a) and NAME.fullmatch(b): evidence.setdefault(a,set()).add(b)
            elif k=='Alternate' and NAME.fullmatch(a):
                if b.startswith('[') and b.endswith(']'): values=b[1:-1].split()
                elif b.startswith('@'):
                    variants=[c['members'] for c in data['classes'].values() if c['name']==b[1:]]
                    values=variants[0] if variants and all(v==variants[0] for v in variants) else []
                else: values=[]
                evidence.setdefault(a,set()).update(values)
    def options(g):
        convention=_name_options(g,tag,pool); known=evidence.get(g,set()) & pool
        if tag=='aalt':
            if known or not allow_aalt_naming:
                return known
            # A unique same-stem alternate in the paired class is naming
            # evidence, not proof of design intent. Do not learn positional
            # order from the mapping being checked or guess between suffixes.
            _,suffix=_parts(g)
            stem_key=_alternate_stem_key(g)
            return {v for v in pool if v!=g and _alternate_stem_key(v)==stem_key
                    and _parts(v)[1]!=suffix}
        if known and convention:
            common=known & convention
            # A naming disagreement is not evidence of an error.
            return common if common else set()
        if known:return known
        if convention:return convention
        # Existing members did not supply a candidate: offer only a unique
        # name-based suggestion that actually exists in the font.
        if tag not in ('tnum','pnum','lnum','onum'):
            return _name_options(g,tag,names)
        return set()
    if forward:
        return [next(iter(v)) if len(v)==1 else None for v in map(options,reference)]
    inverse={}
    for g in set(sources):
        for v in options(g): inverse.setdefault(v,set()).add(g)
    return [next(iter(inverse[g])) if len(inverse.get(g,()))==1 else None for g in reference]


def _accent_pair_variants(left, right):
    """Expand a known positional pair, preserving each side's case and suffix."""
    l, ls = ligature.parts(left); r, rs = ligature.parts(right)
    if l or r:
        if not l or not r or tuple(x.lower() for x in l)!=tuple(x.lower() for x in r): return
        for i, _ in ligature.positions(left):
            a = ligature.variants(left,i); b = ligature.variants(right,i)
            for x,y in zip(a,b):
                if x[2:]==y[2:]: yield x[0],y[0]
    else:
        l,ls=_parts(left); r,rs=_parts(right)
        if len(l)!=1 or len(r)!=1 or l.lower()!=r.lower() or l.upper() not in ligature.SERIES: return
        for accent in ligature.SERIES[l.upper()]:
            for tone in ligature.TONES:
                if accent or tone:
                    yield l+accent+tone+('.'+ls if ls else ''), r+accent+tone+('.'+rs if rs else '')


def class_sync_plan(data,tag,source,target):
    """Append complete Vietnamese pairs only; do not reinterpret existing slots."""
    visible=visible_classes(data)
    if source==target or source not in visible or target not in visible or (tag,source,target) not in data.get('pairs',[]):
        raise ValueError('Class Sync requires an existing native class-to-class substitution.')
    a,b=visible[source],visible[target]; x,y=list(a['members']),list(b['members']); names=set(data['names'])
    if not x or len(x)!=len(y) or len(set(x))!=len(x) or len(set(y))!=len(y) or not set(x+y)<=names:
        raise ValueError('Class Sync requires equal class lengths, unique members and existing glyphs. Review order first.')
    # Any other use may change a different substitution, class length or positioning.
    # Permit only the same direct ordered mapping, even if repeated in other features.
    n,m=a['name'],b['name']; tokens=r'@(?:'+re.escape(n)+'|'+re.escape(m)+r')(?![\w.\-])'
    exact=re.compile(r'\b(?:sub|substitute)\s+@'+re.escape(n)+r'\s+by\s+@'+re.escape(m)+r'\s*;')
    linked_tags=set()
    for scope, code in [('FEA prefix',data['prefix'])]+list(data['features'].items()):
        code=clean(code)
        if scope not in ('FEA prefix','kern') and exact.search(code): linked_tags.add(scope)
        # Only the existing global class declarations are allowed. A local shadow is ambiguous.
        if scope=='FEA prefix':
            code=CLASS.sub(lambda match: '' if match[1] in (n,m) else match[0],code)
        if re.search(tokens,exact.sub('',code) if scope not in ('FEA prefix','kern') else code):
            raise ValueError('Class Sync: classes have other references. Review manually: '+scope)
    old=dict(zip(x,y)); inverse=dict(zip(y,x)); suggestions={}; skipped=set()
    families=[]; candidates=set(); missing=set(); existing=set()
    mapped=defaultdict(set)
    for linked_tag in linked_tags:
        for p,q,kind in data['rules'].get(linked_tag,()):
            if kind in ('Included','Alternate'):
                mapped[p].add(q)
    for left,right in zip(x,y):
        variants=list(_accent_pair_variants(left,right))
        if variants: families.append((left,right))
        for p,q in variants:
            if p==q: continue
            candidates.add((p,q))
            if p not in names or q not in names:
                missing.add((p,q,p in names,q in names)); continue
            if p in old or q in inverse:
                if old.get(p)!=q: skipped.add((p,q))
                else: existing.add((p,q))
                continue
            if mapped.get(p):
                skipped.add((p,q)); continue
            suggestions.setdefault(p,set()).add(q)
    counts=Counter(q for values in suggestions.values() for q in values)
    added=[]
    for p,values in suggestions.items():
        if len(values)==1 and counts[next(iter(values))]==1:
            added.append((p,next(iter(values))))
        else: skipped.update((p,q) for q in values)
    return dict(source=source,target=target,before=(x,y),after=(x+[p for p,q in added],y+[q for p,q in added]),added=added,skipped=sorted(skipped),families=families,candidate_count=len(candidates),missing=sorted(missing),existing=sorted(existing))


def write_class_sync(font, data, tag, source, target, plan, fontlab, QtGui=None):
    """Update both ordered native classes, then any existing explicit FEA mirrors."""
    fresh=snapshot(font,fontlab)
    if fresh['prefix']!=data['prefix'] or fresh['features']!=data['features'] or class_sync_plan(fresh,tag,source,target)!=plan:
        raise RuntimeError('Class Sync: font changed since Scan. Re-scan.')
    if not plan['added']: return
    names=[fresh['classes'][k]['name'] for k in (source,target)]
    return _write_native_memberships(font, list(zip(names,plan['before'],plan['after'])),fontlab,QtGui)


def feature_status(data,tag):
    types=data.get('rule_types',{}).get(tag,{})
    for kind in ('Unsupported rule','Lookup reference','Contextual','Positioning','Multiple','Alternate','Feature reference','Exception'):
        if types.get(kind): return kind
    if data.get('lookup_refs',{}).get(tag): return 'Lookup'
    return ''

def expected_target(g, tag):
    if not SIMPLE.fullmatch(tag) or '.' in g: return None
    if tag=='c2sc': return g.lower()+'.smcp' if g!=g.lower() else None
    return g+'.'+tag


def align(reference, target, tag):
    remaining=list(target); ordered=[]; missing=[]
    for g in reference:
        e=expected_target(g,tag)
        if e and e in remaining: ordered.append(remaining.pop(remaining.index(e)))
        else: missing.append((g,e))
    # Preserve original draft when gaps would shift positional mapping.
    return (list(target) if missing else ordered+remaining), missing, remaining


# Naming conventions are heuristics, not an OpenType specification requirement.
# Context-sensitive recipes are intentionally review-only until implemented.
FEATURE_NAMES = {
    'aalt':'Access All Alternates','c2sc':'Capitals to Small Caps','calt':'Contextual Alternates',
    'case':'Case-Sensitive Forms','ccmp':'Glyph Composition/Decomposition','cpsp':'Capital Spacing',
    'dlig':'Discretionary Ligatures','dnom':'Denominators','fina':'Terminal Forms','frac':'Fractions',
    'hist':'Historical Forms','hlig':'Historical Ligatures','init':'Initial Forms','liga':'Standard Ligatures',
    'lnum':'Lining Figures','locl':'Localized Forms','medi':'Medial Forms','numr':'Numerators',
    'onum':'Oldstyle Figures','ordn':'Ordinals','ornm':'Ornaments','pnum':'Proportional Figures',
    'rlig':'Required Ligatures','salt':'Stylistic Alternates','sinf':'Scientific Inferiors',
    'smcp':'Small Capitals','subs':'Subscript','sups':'Superscript','swsh':'Swash',
    'titl':'Titling Alternates','tnum':'Tabular Figures','zero':'Slashed Zero',
    'size':'Optical Size','mark':'Mark Positioning','mkmk':'Mark to Mark','clig':'Contextual Ligatures','afrc':'Alternative Fractions',
}
FEATURE_NAMES.update(('ss%02d'%i,'Stylistic Set %d'%i) for i in range(1,21))
FEATURE_NAMES.update(('cv%02d'%i,'Character Variant %d'%i) for i in range(1,100))
ALIASES={'sc':'smcp','small':'smcp','smcp':'smcp','case':'case','numr':'numr','dnom':'dnom',
         'onum':'onum','osf':'onum','lnum':'lnum','lf':'lnum','pnum':'pnum','tnum':'tnum',
         'tf':'tnum','sups':'sups','subs':'subs','sinf':'sinf','zero':'zero',
         'swsh':'swsh','titl':'titl','hist':'hist','salt':'salt'}
DIRECT_TAGS=set(ALIASES.values())|{'c2sc','liga','dlig','hlig','rlig'}|{'ss%02d'%i for i in range(1,21)}

def ligature_suggestions(names, rows):
    """Derive one-vowel variants of existing literal substitutions.

    The shared glyph naming model defines the variants. Input tokens must
    match the base ligature name positionally (optional input suffix retained).
    Never guess a substitution from an unreferenced bare ligature glyph.
    """
    names = set(names)
    occupied = defaultdict(set)
    proposed = defaultdict(set)
    for source, target, status in rows:
        if status == 'Included':
            occupied[' '.join(source.split())].add(target)
    for source, target, status in rows:
        if status != 'Included':
            continue
        tokens = source.split()
        if len(occupied[' '.join(tokens)]) != 1:
            continue
        base, _ = ligature.parts(target)
        if target not in names or len(tokens) != len(base) or len(base) < 2:
            continue
        if any(t not in names or not NAME.fullmatch(t) for t in tokens):
            continue
        if tuple(t.partition('.')[0] for t in tokens) != base:
            continue
        for index, _ in ligature.positions(target):
            for variant, vowel, accent, tone in ligature.variants(target, index):
                if variant not in names:
                    continue
                _, dot, suffix = tokens[index].partition('.')
                new_token = vowel + accent + tone + dot + suffix
                if new_token not in names:
                    continue
                sequence = list(tokens)
                sequence[index] = new_token
                proposed[' '.join(sequence)].add(variant)
    return sorted(((a, next(iter(targets))) for a,targets in proposed.items()
                   if a not in occupied and len(targets) == 1),
                  key=lambda pair: (-len(pair[0].split()), pair))


def discover(names):
    names=set(names); out={}
    def add(tag,a,b):
        if a!=b and all(g in names and NAME.fullmatch(g) for g in a.split()+[b]):
            out.setdefault(tag,set()).add((a,b))
    for g in sorted(names):
        base,sep,suf=g.rpartition('.')
        if sep:
            tag=ALIASES.get(suf,suf if re.fullmatch(r'ss(?:0[1-9]|1[0-9]|20)',suf) else None)
            if tag:
                # small caps are lowercase-to-small caps, not uppercase-to-small caps
                if tag!='smcp' or base.islower(): add(tag,base,g)
                if tag=='smcp' and base.islower() and base.isascii():
                    # Only unambiguous ASCII case mapping; non-ASCII names require manual review.
                    upper=base[0].upper()+base[1:] if base else ''
                    add('c2sc',upper,g)
            elif suf=='c2sc': add('c2sc',base,g)
            elif suf in ('liga','dlig','hlig','rlig') and '_' in base:
                add(suf,' '.join(base.split('_')),g)
        # Common Latin f-ligatures, including j/t forms. Other bare
        # underscore names may be discretionary or contextual; do not guess.
        elif re.fullmatch(r'(?:f_f(?:_[ijlt])?|f_[ijlt]|ff[ijlt]?|f[ijlt])',g):
            add('liga',' '.join(g.split('_') if '_' in g else g),g)
    return {t:sorted(p,key=lambda x:(-len(x[0].split()),x)) for t,p in sorted(out.items())}

STYLISTIC_SET = re.compile(r'ss(?:0[1-9]|1[0-9]|20)')
# clean() masks quoted strings/comments. Accept only a leading name-only block;
# never strip a lookup, a rule or unknown metadata from the flat-rule guard.
SS_NAMES_MASK = re.compile(r'\s*featureNames\s*\{(?:\s*name(?:\s+(?:0[xX][0-9a-fA-F]+|[0-9]+)){0,3}\s*;)+\s*\}\s*;')


def strip_stylistic_metadata(masked_body):
    m=SS_NAMES_MASK.match(masked_body)
    return masked_body[m.end():] if m else masked_body


def stylistic_name_block(tag, name):
    name=name.strip()
    if not name: return ''
    if not STYLISTIC_SET.fullmatch(tag): raise ValueError('Only ss01\u2013ss20 support this name field.')
    if any(not c.isprintable() for c in name): raise ValueError('Use a printable, single-line name.')
    # AFDKO Windows name strings use four-digit UTF-16 code-unit escapes.
    units=name.encode('utf-16-be')
    value=''.join(chr(n) if 32<=n<=126 and n not in (34,92) else '\\%04X'%n
                  for n in (int.from_bytes(units[i:i+2],'big') for i in range(0,len(units),2)))
    return 'featureNames {\n  name 3 1 0x409 "'+value+'";\n};'


def with_stylistic_name(tag, code, name):
    block=stylistic_name_block(tag,name)
    if not block: return code
    if code is None: return new_feature_block(tag,block)
    head=re.match(r'\s*feature\s+'+re.escape(tag)+r'\s*\{',clean(code))
    start=head.end() if head else 0
    if re.search(r'\bfeatureNames\b',clean(code)): raise ValueError('Feature already has name metadata.')
    indent='  ' if head else ''
    return code[:start]+('\n' if head else '')+ '\n'.join(indent+x for x in block.splitlines())+'\n'+code[start:].lstrip('\r\n')


def stylistic_display_name(tag, code):
    if not STYLISTIC_SET.fullmatch(tag) or not code: return ''
    masked=clean(code)
    head=re.match(r'\s*feature\s+'+re.escape(tag)+r'\s*\{',masked)
    start=head.end() if head else 0
    block=SS_NAMES_MASK.match(masked[start:])
    if not block:return ''
    raw=code[start:start+block.end()]
    # Prefer the default/English record; do not guess another locale.
    m=re.search(r'\bname\s+(?:3\s+1\s+(?:0[xX]0*409|1033)\s+)?"([^"\n]*)"\s*;',raw)
    if not m:return ''
    try:
        text=re.sub(r'\\([0-9a-fA-F]{4})',lambda v:chr(int(v[1],16)),m[1])
        return text.encode('utf-16-be','surrogatepass').decode('utf-16-be')
    except UnicodeError:return ''


def simple_editable(code, rows):
    # Scan can expose simple-looking rows in complex features, but cannot infer
    # missing contextual rules. Keep proposals out of those features.
    text=clean(code)
    if any(r[2] not in ('Included','Candidate') for r in rows): return False
    if re.search(r"['\[\]]|\b(?:lookup|script|language|ignore|rsub|reversesub|pos|position)\b",text): return False
    if '@' in text: return False
    body=re.sub(r'\bfeature\s+[A-Za-z0-9]{4}\s*\{|\}\s*[A-Za-z0-9]{4}\s*;', '', text)
    body=strip_stylistic_metadata(body)
    body=re.sub(r'\b(?:sub|substitute)\s+[^;]+;', '', body)
    return not body.strip()

def numeric_alternates(names):
    names=set(names); return sorted((g.rsplit('.',1)[0],g) for g in names if re.search(r'\.00[1-9]$',g) and g.rsplit('.',1)[0] in names)

def make_draft(data, tag, selected):
    """Return review text; never writes. Only known candidate rows may be emitted."""
    if tag=='kern' or tag not in DIRECT_TAGS: raise ValueError('This feature needs a manual/context-specific recipe.')
    allowed={(a,b) for a,b,k in data['rules'].get(tag,[]) if k=='Candidate'}
    chosen=set(selected)
    if not chosen or not chosen.issubset(allowed): raise ValueError('Select available candidates first.')
    if any(g not in data['names'] for a,b in chosen for g in a.split()+b.split()):
        raise ValueError('A selected glyph is missing. Scan again.')
    lines=['sub %s by %s;'%pair for pair in sorted(chosen,key=lambda x:(-len(x[0].split()),x))]
    return '\n'.join(lines)

# Scoped writers. FontLab 8 fgGroup copy/index/assignment was verified
# on Source Serif 4 Display by the user's Native Write Test V2.
def current_package(fontlab):
    package = read_qt_value(fontlab.flWorkspace.instance(), 'currentPackage')
    if package is None: raise RuntimeError('No current FontLab package.')
    return package


def native_package_records(package):
    result = {}
    for kern, name, gid, mark, members in package.getAllGroups():
        gid = int(gid)
        if gid in result: raise RuntimeError('Duplicate native group ID: %s' % gid)
        result[gid] = (bool(kern), str(name), int(mark), tuple(str(g) for g in members))
    return result


def native_layout_state(font):
    layout = read_layout(font)
    return layout.get_prefix(), {str(k): layout.get_feature(str(k)) for k in layout.keys()}


def prefix_except_class(text, name):
    # Mask only the target class body, not surrounding code or other classes.
    pattern = re.compile(r'(?m)(^[ \t]*@'+re.escape(name.lstrip('@'))+r'\s*=\s*\[)[^\]]*(\]\s*;)')
    return pattern.sub(r'\1<target members>\2', text)


# Native UI membership route, based on FL8 signal and selection V2 probes.
def validate_member_draft(font, before, after):
    after = tuple(after)
    if not after:
        raise ValueError('Keep at least one member in an OpenType class.')
    names = set(font.keys())
    if any(g not in names or not isinstance(g,str) or len(g.split()) != 1 or g.strip()!=g for g in after):
        raise ValueError('Invalid or nonexistent glyph in draft.')
    counts = Counter(before)
    if any(n > max(1, counts[g]) for g,n in Counter(after).items()):
        raise ValueError('New duplicate glyph in draft.')
    return after


def _ui_require(ok, message):
    if not ok: raise RuntimeError(message)


def _ui_val(obj, name):
    value = getattr(obj, name)
    return value() if callable(value) else value


def _ui_widgets(QtGui):
    app = QtGui.QApplication.instance()
    widgets = read_qt_value(app, 'allWidgets')
    if widgets is None: widgets = QtGui.QApplication.allWidgets()
    return list(widgets)


def _ui_objects(QtGui):
    roots = [w for w in _ui_widgets(QtGui) if str(read_qt_value(w,'objectName','')) == 'ClassesPanel']
    _ui_require(len(roots)==1, 'Open the native FontLab Classes panel (one panel required).')
    def walk(obj):
        yield obj
        for child in read_qt_value(obj,'children',[]) or []:
            yield from walk(child)
    return list(walk(roots[0]))


def _ui_group(snapshot, name):
    matches = [(k,r) for k,r in snapshot['groups'].items() if k.lstrip('@')==name]
    _ui_require(len(matches)==1, 'Native class is missing or ambiguous: '+name)
    key, rec = matches[0]
    _ui_require(rec[2]=='FeaClassGroupMode', 'Select a native OpenType class, not a kerning group: '+name)
    _ui_require(rec[0] in snapshot['package'], 'Native package group not found: '+name)
    p = snapshot['package'][rec[0]]
    _ui_require(not p[0] and p[1].lstrip('@')==name and p[3]==rec[3], 'Native package membership mismatch: '+name)
    return key, rec


def _ui_snapshot(fontlab, package_id):
    font = fontlab.CurrentFont()
    _ui_require(font is not None, 'No active font.')
    package = current_package(fontlab)
    _ui_require(int(_ui_val(package,'id'))==package_id, 'Active package changed. Scan again.')
    groups = {str(k):(int(_ui_val(g,'id')),str(_ui_val(g,'name')),str(_ui_val(g,'mode')),tuple(g[i] for i in range(len(g))))
              for k,g in font.groups.asDict().items()}
    pairs = {}
    for p,amount in font.kerning.items():
        key = tuple((str(_ui_val(side,'id')),str(_ui_val(side,'mode'))) for side in (_ui_val(p,'left'),_ui_val(p,'right')))
        _ui_require(key not in pairs, 'Duplicate exposed kerning pair key.')
        pairs[key]=float(amount)
    layout = read_layout(font)
    return dict(groups=groups, pairs=pairs, package=native_package_records(package),
                features=tuple((str(k),layout.get_feature(k)) for k in layout.keys()),
                prefix=layout.get_prefix(), names=tuple(sorted(str(k) for k in font.keys())))


def _ui_class_name(objects, allow_empty=False):
    names = set()
    for w in objects:
        if str(read_qt_value(w,'objectName',''))=='className':
            for prop in ('text','textValue'):
                v=read_qt_value(w,prop)
                if v is not None and str(v).strip(): names.add(str(v).strip().lstrip('@'))
    _ui_require(len(names)==1 or (allow_empty and not names), 'Select one OpenType class in the native Classes panel first.')
    return next(iter(names),'')


def _ui_editor(objects, name, members):
    _ui_require(_ui_class_name(objects)==name, 'Native class selection differs: '+name)
    fields=[]
    for w in objects:
        if str(read_qt_value(w,'objectName','')) not in ('classText','classText2'): continue
        text=read_qt_value(w,'toPlainText')
        ro=read_qt_value(w,'isReadOnly')
        if (text is not None and tuple(str(text).split())==tuple(members) and
            read_qt_value(w,'isVisible',False) and read_qt_value(w,'isEnabled',False) and
            ro is not None and not ro and callable(getattr(w,'setPlainText',None))): fields.append(w)
    _ui_require(len(fields)==1, 'Native class editor is hidden, not editable, or has pending text. Check Classes panel.')
    field=fields[0]
    _ui_require(callable(getattr(field,'editingFinished',None)) and read_qt_value(field,'signalsBlocked') is not None and not read_qt_value(field,'signalsBlocked'), 'Native editingFinished signal unavailable or blocked.')
    return field


def _ui_label(item,col): return str(item.text(col)).strip().lstrip('@')


def _ui_tree(objects, name):
    # The FL8 activation probe identified listClasses as the native class list.
    # CurrentItem and the exact editor name/members identify the write target;
    # selectedItems can be empty during native refresh/focus changes.
    tree,col,item=_ui_initial_row(objects,name)
    current=_ui_val(tree,'currentItem')
    _ui_require(current is not None and _ui_label(current,col)==name,
                'Native class current row differs from editor: '+name+'. Re-scan or select the class in FontLab.')
    selected=_ui_val(tree,'selectedItems') or []
    _ui_require(not any(_ui_label(row,col)!=name for row in selected),
                'Multiple native class rows selected. Select only '+name+'.')
    return tree,col


def _ui_row_matches(tree,col,destination):
    def walk(item, hidden):
        hidden=hidden or bool(_ui_val(item,'isHidden'))
        yield item,hidden
        for i in range(int(_ui_val(item,'childCount'))): yield from walk(item.child(i),hidden)
    matches=[]
    for i in range(int(_ui_val(tree,'topLevelItemCount'))):
        for item,hidden in walk(tree.topLevelItem(i),False):
            if _ui_label(item,col)==destination: matches.append((item,hidden))
    return matches


def _ui_available_row(matches):
    return len(matches)==1 and not matches[0][1] and not _ui_val(matches[0][0],'isDisabled')


def _ui_select(objects, source, destination):
    # The source editor has already been verified against the package. Locate
    # the destination afresh, not through a possibly reset source selection.
    tree,col,item=_ui_initial_row(objects,destination)
    current=_ui_val(tree,'currentItem')
    if source==destination and current is not None and _ui_label(current,col)==destination:
        return
    tree.setCurrentItem(item)


def _ui_initial_row(objects,destination):
    matches=[]
    for tree in objects:
        if str(read_qt_value(tree,'objectName',''))!='listClasses': continue
        if not all(callable(getattr(tree,a,None)) for a in ('topLevelItem','selectedItems','currentItem','setCurrentItem')): continue
        if not (read_qt_value(tree,'isVisible',False) and read_qt_value(tree,'isEnabled',False)): continue
        for col in range(int(_ui_val(tree,'columnCount'))):
            hits=_ui_row_matches(tree,col,destination)
            if _ui_available_row(hits): matches.append((tree,col,hits[0][0]))
    _ui_require(len(matches)==1, 'Target class is missing, filtered, hidden, or ambiguous. Clear native Classes filter.')
    return matches[0]


def _ui_prepare(QtGui,fontlab,package_id,base,name,members):
    """Activate the verified FL8 native editor without editing membership text."""
    def unchanged():
        _ui_require(_ui_snapshot(fontlab,package_id)==base,'Font changed during native class preparation. Check font and re-scan.')
    unchanged()
    objects=_ui_objects(QtGui)
    if not read_qt_value(objects[0],'isVisible',False):
        actions=[]
        for widget in _ui_widgets(QtGui):
            for action in read_qt_value(widget,'actions',[]) or []:
                if str(read_qt_value(action,'objectName',''))=='actionGroupsPanel' and action not in actions:
                    actions.append(action)
        _ui_require(len(actions)==1 and read_qt_value(actions[0],'isEnabled',False) and callable(getattr(actions[0],'trigger',None)), 'Cannot open native Classes automatically. Open the Classes panel manually.')
        actions[0].trigger()
        QtGui.QApplication.processEvents()
        unchanged()
        objects=_ui_objects(QtGui)
        _ui_require(read_qt_value(objects[0],'isVisible',False),'Native Classes did not open. Open the panel manually.')
    source=_ui_class_name(objects,allow_empty=True)
    if source:
        _,rec=_ui_group(base,source)
        _ui_editor(objects,source,rec[3])
        unchanged()
        _ui_select(objects,source,name)
    else:
        # A default current row can exist without an active editor. Do not
        # leave an editable field containing uncommitted membership text.
        for w in objects:
            if str(read_qt_value(w,'objectName','')) not in ('classText','classText2') or not read_qt_value(w,'isVisible',False): continue
            ro=read_qt_value(w,'isReadOnly'); text=read_qt_value(w,'toPlainText')
            _ui_require(ro is not None and text is not None and (ro or not str(text).strip()), 'Native Classes has pending or unreadable text. Check Classes panel.')
        tree,col,item=_ui_initial_row(objects,name)
        current=_ui_val(tree,'currentItem')
        if current is not None and _ui_label(current,col)==name:
            # A real row transition is needed if the default row is the target.
            alternate=None
            for key,rec in sorted(base['groups'].items()):
                other=key.lstrip('@')
                if other==name or rec[2]!='FeaClassGroupMode' or not rec[3]: continue
                _ui_group(base,other)
                hits=_ui_row_matches(tree,col,other)
                if _ui_available_row(hits):
                    alternate=(other,rec[3],hits[0][0]); break
            _ui_require(alternate is not None,'Native default row has no active editor. Select another OpenType class manually.')
            unchanged()
            tree.setCurrentItem(alternate[2]); QtGui.QApplication.processEvents(); QtGui.QApplication.processEvents()
            unchanged()
            objects=_ui_objects(QtGui)
            _ui_editor(objects,alternate[0],alternate[1])
            _ui_select(objects,alternate[0],name)
        else:
            unchanged()
            tree.setCurrentItem(item)
    # Match the successful activation probe; reacquire editor after UI changes.
    QtGui.QApplication.processEvents(); QtGui.QApplication.processEvents()
    unchanged()
    objects=_ui_objects(QtGui); _ui_tree(objects,name)
    field=_ui_editor(objects,name,members)
    unchanged()
    return field


def _prefix_class_bodies(text, names):
    """Return exact body spans for active declarations; comments are not definitions."""
    wanted=set(names)
    return [(m[1],m.start(2),m.end(2)) for m in CLASS.finditer(clean(text)) if m[1] in wanted]


def class_prefix_counts(text, names):
    return Counter(n for n,_,_ in _prefix_class_bodies(text,names))


def _prefix_class_state(text, names):
    hits=_prefix_class_bodies(text,names)
    masked=text
    values=[]
    for name,start,end in hits:
        body=text[start:end]
        # Do not destroy a comment, range, nested class or quoted token when rewriting.
        _ui_require(clean(body)==body,'Complex FEA class body: '+name+'. Edit manually.')
        values.append((name,tuple(body.split())))
    for name,start,end in reversed(hits):
        masked=masked[:start]+'<TARGET:'+name+'>'+masked[end:]
    return masked,values


def _class_prefix_draft(text, changes):
    """Only replace bodies of existing literal class definitions; never create one."""
    _,values=_prefix_class_state(text,changes)
    for name,members in values:
        _ui_require(members==changes[name][0],'Different FEA class mirror: '+name+'. Align Native and Prefix first.')
    for name,start,end in reversed(_prefix_class_bodies(text,changes)):
        before,after=changes[name]
        if before==after: continue
        body=text[start:end]
        leading=body[:len(body)-len(body.lstrip())]
        trailing=body[len(body.rstrip()):]
        text=text[:start]+leading+' '.join(after)+trailing+text[end:]
    return text


def _ui_verify_native(base, actual, desired):
    expected=dict(base['groups']); expected_p=dict(base['package'])
    for name,members in desired.items():
        key,rec=_ui_group(base,name)
        expected[key]=rec[:3]+(tuple(members),)
        p=base['package'][rec[0]]; expected_p[rec[0]]=p[:3]+(tuple(members),)
    _ui_require(actual['groups']==expected,'Native group readback differs.')
    _ui_require(actual['package']==expected_p,'Native package readback differs.')
    for k in ('pairs','features','names'):
        _ui_require(actual[k]==base[k], 'Unexpected change to '+k+'.')


def _repeated_prefix_unit(text, feature_count):
    """Recognize only identical, complete class blocks repeated per feature.

    FL8 get_prefix() exposed six identical blocks; the exported FEA had one.
    Do not collapse arbitrary duplicate declarations or mixed prefix content.
    """
    if feature_count < 2: return None
    blocks=re.split(r'(?m)(?=^#/> classes[ \t]*\r?$)',text)
    if len(blocks)!=feature_count+1 or blocks[0]: return None
    units=[b.rstrip('\r\n') for b in blocks[1:]]
    if not all(b==units[0] for b in units): return None
    if not units[0].endswith('#/< classes'): return None
    if len(re.findall(r'(?m)^#/< classes[ \t]*\r?$',units[0]))!=1: return None
    return blocks[1]


def _check_class_prefix(base, actual, changes, final=False, feature_count=0):
    shape,old=_prefix_class_state(base,changes)
    actual_shape,values=_prefix_class_state(actual,changes)
    if shape!=actual_shape:
        # Only permit normalization of the proven whole-block repeated API view.
        unit=_repeated_prefix_unit(base,feature_count)
        actual_unit=_repeated_prefix_unit(actual,feature_count)
        if unit is not None:
            shape,old=_prefix_class_state(unit.rstrip('\r\n'),changes)
            actual_shape,values=_prefix_class_state((actual_unit or actual).rstrip('\r\n'),changes)
    _ui_require(shape==actual_shape,'Prefix outside target changed, or declaration count changed.')
    for name,members in values:
        before,after=changes[name]
        _ui_require(members==after or (not final and members==before),'Different FEA class mirror: '+name)


def _set_class_prefix(font, current, target, feature_count):
    layout=read_layout(font)
    _ui_require(layout.get_prefix()==current,'Prefix changed before write. Re-scan.')
    layout.set_prefix(_repeated_prefix_unit(target,feature_count) or target)


def _ui_verify(base, actual, name, after):
    _,rec=_ui_group(base,name)
    changes={name:(rec[3],tuple(after))}
    _class_prefix_draft(base['prefix'],changes)
    _ui_verify_native(base,actual,{name:after})
    _check_class_prefix(base['prefix'],actual['prefix'],changes,final=True)


def _ui_commit_membership(fontlab,QtGui,package_id,base,name,before,after):
    """Verified native signal path; defer Prefix verification to the transaction."""
    _,rec=_ui_group(base,name)
    _ui_require(rec[3]==before,'Native class changed since Scan. Re-scan.')
    if before==after: return base
    field=_ui_prepare(QtGui,fontlab,package_id,base,name,before)
    _ui_require(_ui_snapshot(fontlab,package_id)==base,'Font changed before native text edit.')
    field.setPlainText(' '.join(after))
    del field
    actual=_ui_snapshot(fontlab,package_id)
    if actual==base:
        objects=_ui_objects(QtGui); _ui_tree(objects,name); field=_ui_editor(objects,name,after)
        _ui_require(_ui_snapshot(fontlab,package_id)==base,'Font changed before signal commit. Check native editor.')
        field.editingFinished()
        del field,objects
        actual=_ui_snapshot(fontlab,package_id)
    _ui_require(actual!=base,'No native commit observed. Check pending text in Classes panel.')
    _ui_verify_native(base,actual,{name:after})
    return actual


def _write_native_memberships(font, edits, fontlab, QtGui=None):
    """One Apply: preflight, all native writes, optional Prefix write, final readback.

    Roll back both membership lists and the original Prefix on failure. FontLab
    does not expose an atomic transaction here; a failed rollback is explicit.
    """
    if QtGui is None:
        from PythonQt import QtGui
    package_id=int(_ui_val(current_package(fontlab),'id'))
    base=_ui_snapshot(fontlab,package_id)
    changes={}
    for name,before,after in edits:
        before=tuple(before); after=validate_member_draft(font,before,after)
        _ui_require(name not in changes,'Duplicate class in transaction: '+name)
        _,rec=_ui_group(base,name)
        _ui_require(rec[3]==before,'Native class changed since Scan: '+name)
        changes[name]=(before,after)
    if not any(a!=b for a,b in changes.values()): return
    draft=_class_prefix_draft(base['prefix'],changes)
    feature_count=len(base['features'])
    if draft!=base['prefix']:
        _ui_require(callable(getattr(read_layout(font),'set_prefix',None)),'Prefix writer unavailable. No write attempted.')
    for name,(before,after) in changes.items():
        _ui_prepare(QtGui,fontlab,package_id,base,name,before)
    current=base; touched=[]; prefix_attempted=False
    try:
        for name,(before,after) in changes.items():
            if before==after: continue
            touched.append(name) # a host call can mutate and then raise
            current=_ui_commit_membership(fontlab,QtGui,package_id,current,name,before,after)
            _check_class_prefix(base['prefix'],current['prefix'],changes,feature_count=feature_count)
        _ui_verify_native(base,current,{n:a for n,(_,a) in changes.items()})
        # Re-read after both native writes: some hosts synchronize the Prefix themselves.
        # Preserve existing definition count and all unrelated text. Never add an absent class.
        if current['prefix']!=draft:
            # Accept host formatting changes confined to the class bodies if already synced.
            try: _check_class_prefix(base['prefix'],current['prefix'],changes,final=True,feature_count=feature_count)
            except RuntimeError:
                _,values=_prefix_class_state(current['prefix'],changes)
                for name,members in values:
                    _ui_require(members in changes[name],'Unexpected Prefix members: '+name)
                # Use current Prefix to preserve any formatting already produced by the host.
                target=current['prefix']
                for name,start,end in reversed(_prefix_class_bodies(target,changes)):
                    body=target[start:end]; after=changes[name][1]
                    if tuple(body.split())==after: continue
                    leading=body[:len(body)-len(body.lstrip())]; trailing=body[len(body.rstrip()):]
                    target=target[:start]+leading+' '.join(after)+trailing+target[end:]
                prefix_attempted=True
                _set_class_prefix(fontlab.CurrentFont(),current['prefix'],target,feature_count)
        final=_ui_snapshot(fontlab,package_id)
        _ui_verify_native(base,final,{n:a for n,(_,a) in changes.items()})
        _check_class_prefix(base['prefix'],final['prefix'],changes,final=True,feature_count=feature_count)
    except Exception as exc:
        errors=[]
        # Re-read even the class whose commit raised; a mutation may have occurred.
        for name in reversed(touched):
            try:
                live=_ui_snapshot(fontlab,package_id)
                old,new=changes[name]; actual=_ui_group(live,name)[1][3]
                if actual!=old:
                    _ui_require(actual==new,'Unexpected membership during rollback: '+name)
                    _ui_commit_membership(fontlab,QtGui,package_id,live,name,actual,old)
            except Exception as rollback_exc: errors.append(name+': '+str(rollback_exc))
        try:
            live=_ui_snapshot(fontlab,package_id)
            if live['prefix']!=base['prefix'] or (touched and draft!=base['prefix']):
                # Restore explicit Prefix even when the API view still looks old:
                # native edits have previously changed the exported FEA independently.
                if not prefix_attempted: _check_class_prefix(base['prefix'],live['prefix'],changes,feature_count=feature_count)
                _set_class_prefix(fontlab.CurrentFont(),live['prefix'],base['prefix'],feature_count)
            restored=_ui_snapshot(fontlab,package_id)
            _ui_verify_native(base,restored,{})
            _check_class_prefix(base['prefix'],restored['prefix'],{n:(a,a) for n,(a,b) in changes.items()},final=True,feature_count=feature_count)
        except Exception as rollback_exc: errors.append('Prefix / snapshot: '+str(rollback_exc))
        if errors:
            raise RuntimeError('Class update failed; rollback incomplete. Do not compile or save. Re-scan and check Native Classes and Prefix. '+str(exc)+' | '+'; '.join(errors)) from exc
        raise RuntimeError('Class update failed; original Native Classes and Prefix restored. '+str(exc)) from exc


def write_native_membership(font,name,before,after,fontlab,QtGui=None):
    return _write_native_memberships(font,[(name,before,after)],fontlab,QtGui)


def write_fg_group_order(font, name, before, after, fontlab, groups, key, original):
    import fontgate
    if not read_qt_value(original, 'isFeaGroup', False) or read_qt_value(original, 'mode') != 'FeaClassGroupMode':
        raise RuntimeError('Target is not a Native OpenType class.')
    package = current_package(fontlab)
    records = native_package_records(package)
    gid = int(read_qt_value(original, 'id'))
    rec = records.get(gid)
    if rec is None or rec[0] or rec[1].lstrip('@') != name or rec[3] != tuple(before):
        raise RuntimeError('Native class changed since scan or package mismatch. Re-scan.')
    after = tuple(after)
    if Counter(after) != Counter(before):
        raise ValueError('This FontLab group writer currently supports reordering only. Add/remove members in FontLab for now.')
    if after == rec[3]: return
    layout_before = native_layout_state(font)
    candidate = fontgate.fgGroup(original)
    if candidate is original: raise RuntimeError('Group copy returned original object.')
    def members(group): return [group[i] for i in range(len(group))]
    items = members(original)
    if len(items) != len(before) or members(candidate) != items:
        raise RuntimeError('Detached group copy does not match native members.')
    if all(isinstance(x,str) for x in items):
        actual_names = list(before)
        if items != actual_names: raise RuntimeError('Native member names differ from package.')
    elif all(isinstance(x,int) for x in items):
        actual_names = [int(read_qt_value(font[g], 'id')) for g in before]
        if items != actual_names: raise RuntimeError('Native member IDs differ from package.')
    else: raise RuntimeError('Unsupported native group member type.')
    by_name = dict(zip(before,items)); desired = [by_name[g] for g in after]
    changed = [i for i,(a,b) in enumerate(zip(items,desired)) if a!=b]
    for n,i in enumerate(changed):
        candidate[i] = desired[i]
        if n==0 and (native_package_records(package)!=records or members(original)!=items):
            raise RuntimeError('Detached edit unexpectedly affected live font. Check font before saving.')
    if members(candidate)!=desired: raise RuntimeError('Detached order readback differs from draft.')
    if int(read_qt_value(candidate,'id'))!=gid: candidate.id=gid
    if int(read_qt_value(candidate,'id'))!=gid or read_qt_value(candidate,'mode')!=read_qt_value(original,'mode'):
        raise RuntimeError('Detached group metadata differs.')
    if native_package_records(package)!=records or members(original)!=items or native_layout_state(font)!=layout_before:
        raise RuntimeError('Live state changed during preparation. Check font and re-scan.')
    # Exactly one live assignment, no full dictionary replacement or retry.
    groups[key] = candidate
    expected = dict(records); expected[gid] = (rec[0],rec[1],rec[2],after)
    actual = native_package_records(package)
    found = package.findGroup(gid)
    layout_after = native_layout_state(fontlab.CurrentFont())
    if (actual != expected or not found or
        (bool(found[0]),str(found[1]),int(found[2]),int(found[3]),tuple(str(g) for g in found[4])) != (rec[0],rec[1],gid,rec[2],after) or
        layout_after[1] != layout_before[1] or
        prefix_except_class(layout_after[0],name) != prefix_except_class(layout_before[0],name)):
        raise RuntimeError('Native writeback verification failed. Check the font before saving; re-scan.')
    # A generated FEA mirror, if present, must reflect the native order.
    mirrors = [tuple(m[2].split()) for m in CLASS.finditer(clean(layout_after[0])) if m[1]==name]
    if mirrors and any(m!=after for m in mirrors):
        raise RuntimeError('Native group updated but FEA mirror differs. Check FontLab before saving.')


def native_record(font, name, groups=None):
    if groups is None: groups=read_qt_value(font,'groups')
    if groups is None: raise RuntimeError('Native groups unavailable.')
    raw=groups.asDict()
    key=next((k for k in raw if str(k).lstrip('@')==name),None)
    if key is None: raise RuntimeError('Native class no longer exists.')
    record=raw[key]
    if not isinstance(record,(list,tuple)):
        try: record=groups[key]
        except Exception: pass
    if not isinstance(record,(list,tuple)) or len(record)!=2 or str(record[1])!='FeaClassGroupMode' or not isinstance(record[0],(list,tuple)) or not all(isinstance(g,str) for g in record[0]):
        raise RuntimeError('Native class exposes an fgGroup/FEA mirror, not the V2 ordered tuple contract. No write attempted.')
    return groups,key,tuple(record[0]),record[1]

def write_native_order(font, name, before, after, fontlab=None):
    if Counter(before)!=Counter(after):
        if fontlab is None: raise RuntimeError('Native Classes panel is required for membership changes.')
        return write_native_membership(font,name,before,after,fontlab)
    if fontlab is not None:
        groups = read_qt_value(font, 'groups')
        if groups is not None:
            raw = groups.asDict()
            keys = [k for k in raw if str(k).lstrip('@') == name]
            if len(keys)>1: raise RuntimeError('Ambiguous native class name.')
            if keys:
                original = raw[keys[0]]
                if not isinstance(original,(list,tuple)):
                    return write_fg_group_order(font,name,before,after,fontlab,groups,keys[0],original)
    try: groups,key,old,mode=native_record(font,name)
    except RuntimeError as original:
        # V2 used currentPackage.kerning(master).groups. Reuse that route
        # only if it exposes this exact FeaClassGroupMode record.
        if fontlab is None: raise
        try:
            package=fontlab.flWorkspace.instance().currentPackage
            if package is None: package=fontlab.flPackage(font)
            kerning=package.kerning(str(package.getLayerName()))
            groups,key,old,mode=native_record(font,name,kerning.groups)
        except Exception: raise original
    if old!=tuple(before): raise RuntimeError('Native class changed since scan. Re-scan.')
    after=list(after)
    if not all(g in set(font.keys()) for g in after): raise ValueError('Nonexistent glyph in draft.')
    if any(n>max(1,Counter(old)[g]) for g,n in Counter(after).items()): raise ValueError('New duplicate glyph in draft; edit mapping manually in FontLab.')
    if tuple(after)==old: return
    groups[key]=(after,mode)
    _,_,actual,actual_mode=native_record(font,name,groups)
    if actual!=tuple(after) or actual_mode!=mode: raise RuntimeError('Native writeback differs from draft. Check the font and re-scan.')

def read_layout(font):
    layout=read_qt_value(font,'features')
    if layout is None: raise RuntimeError('OpenType layout unavailable.')
    return layout

def new_feature_block(tag, body):
    return 'feature %s {\n%s\n} %s;' % (tag, '\n'.join('  '+line for line in body.splitlines()), tag)


def creation_readback_matches(tag, expected, actual):
    """Allow only a matching simple wrapper/body and line-edge whitespace.

    Do not discard comments, change rule order, or ignore lookup flags.
    """
    if not isinstance(expected, str) or not isinstance(actual, str): return False
    wrapper = re.compile(r'\s*feature\s+'+re.escape(tag)+r'\s*\{(.*?)\}\s*'+re.escape(tag)+r'\s*;\s*', re.S)
    def body_lines(text):
        match=wrapper.fullmatch(text)
        body=match.group(1) if match else text
        if not match and ('{' in body or '}' in body):
            flat=strip_stylistic_metadata(clean(body)) if STYLISTIC_SET.fullmatch(tag) else body
            if '{' in flat or '}' in flat: return None
        return tuple(line.strip() for line in body.splitlines() if line.strip())
    a,b=body_lines(expected),body_lines(actual)
    return a is not None and b is not None and bool(a) and a==b


def write_feature(font,tag,before,after):
    if tag=='kern' or not re.fullmatch(r'[A-Za-z0-9]{4}',tag): raise ValueError('Unsupported feature tag.')
    layout=read_layout(font); keys=list(layout.keys())
    current=layout.get_feature(tag) if tag in keys else None
    if current!=before: raise RuntimeError('Feature changed since scan. Re-scan.')
    if after==before:return
    if after is None: layout.remove(tag)
    else: layout.set_feature(tag,after)
    # Reacquire the host layout rather than relying on a cached wrapper.
    live=read_layout(font); live_keys=list(live.keys())
    actual=live.get_feature(tag) if tag in live_keys else None
    if actual==after: return
    if before is None and after is not None and creation_readback_matches(tag,after,actual): return
    raise RuntimeError('Feature readback differs for %s. Check the font and re-scan before retrying.\n\nPresent after write: %s\n\nExpected:\n%r\n\nActual:\n%r' % (tag,tag in live_keys,after,actual))

# The host prefix can include generated class definitions and shared lookups.
# The Language Systems editor exposes only declarations; never write its text
# back as the entire host prefix.
LANGUAGE_SYSTEM = re.compile(r'\blanguagesystem\s+([A-Za-z0-9]{4})\s+([A-Za-z0-9]{2,4})\s*;')


def language_systems(prefix):
    return [(m.group(1), m.group(2)) for m in LANGUAGE_SYSTEM.finditer(clean(prefix))]


def language_system_text(prefix):
    return '\n'.join('languagesystem %s %s;' % pair for pair in language_systems(prefix))


def merge_language_systems(prefix, draft):
    """Replace only language declarations, retaining all other source text."""
    masked = clean(draft)
    matches = list(LANGUAGE_SYSTEM.finditer(masked))
    if LANGUAGE_SYSTEM.sub('', masked).strip():
        raise ValueError('Enter only languagesystem declarations, e.g. languagesystem latn VIT;')
    pairs = [(m.group(1), m.group(2)) for m in matches]
    if len(set(pairs)) != len(pairs):
        raise ValueError('Duplicate languagesystem declaration.')
    old = list(LANGUAGE_SYSTEM.finditer(clean(prefix)))
    if pairs == [(m.group(1), m.group(2)) for m in old]:
        return prefix
    nl = '\r\n' if '\r\n' in prefix else '\n'
    lines = ['languagesystem %s %s;' % pair for pair in pairs]
    if not old:
        return nl.join(lines) + nl + prefix if lines else prefix
    # Keep the original positions, comments and formatting of other statements.
    chunks = []; pos = 0
    for i, m in enumerate(old):
        chunks.append(prefix[pos:m.start()])
        if i < len(lines):
            if pairs[i] == (m.group(1), m.group(2)):
                chunks.append(prefix[m.start():m.end()])
            else:
                chunks.append(lines[i])
        pos = m.end()
        if i == len(old)-1 and len(lines)>len(old):
            # Insert after the original declaration's line, including any comment.
            end = prefix.find('\n', pos)
            if end >= 0 and not clean(prefix[pos:end]).strip():
                chunks.append(prefix[pos:end+1]); pos=end+1
                chunks.append(nl.join(lines[len(old):]) + nl)
            else:
                chunks.append(nl + nl.join(lines[len(old):]) + nl)
    chunks.append(prefix[pos:])
    return ''.join(chunks)


def write_prefix(font,before,after):
    layout=read_layout(font)
    if layout.get_prefix()!=before: raise RuntimeError('Prefix changed since scan. Re-scan.')
    if after==before:return
    layout.set_prefix(after)
    if layout.get_prefix()!=after: raise RuntimeError('Prefix readback differs. Check the font and re-scan.')

def feature_draft(data,tag,selected,link=None):
    old=data['features'].get(tag)
    if tag=='kern': raise ValueError('Kerning is managed in Kerning Studio.')
    if old is not None and re.search(r'(?m)^\s*#\s*>',old): raise ValueError('Auto-generated block: edit its source or FEA manually; no automatic write.')
    if link:
        a,b=link
        if tag in FEATURE_NAMES and tag not in DIRECT_TAGS and tag not in ('aalt',): raise ValueError('This feature cannot safely be expressed as a generic class substitution.')
        if old is not None and old.strip(): raise ValueError('Existing feature: class links are not automatically replaced.')
        ca,cb=data['classes'][a],data['classes'][b]
        if not ca['members'] or len(ca['members'])!=len(cb['members']): raise ValueError('Class lengths must match.')
        for c in (ca,cb):
            if len(set(c['members']))!=len(c['members']) or not set(c['members']).issubset(data['names']): raise ValueError('Class contains duplicate or missing glyphs.')
        body='sub @%s by @%s;'%(ca['name'],cb['name'])
        return new_feature_block(tag,body) if old is None else body
    if old is not None and not simple_editable(old,data['rules'].get(tag,[])):
        raise ValueError('Contextual/class-based feature: automatic insertion is not supported.')
    lines=make_draft(data,tag,selected)
    # Reject competing substitutions. In flat ligature features, insert a
    # longer missing rule before shorter prefixes without reordering old rules.
    chosen=list(selected); existing=[(' '.join(a.split()),b) for a,b,k in data['rules'].get(tag,[]) if k=='Included']
    for a,b in chosen:
        if any(x==a and y!=b for x,y in existing+chosen): raise ValueError('Conflicting substitutions for '+a)
    if old is None: return new_feature_block(tag,lines)
    if not old.strip(): return lines
    overlaps = [(a,b) for a,b in chosen if any(a.startswith(x+' ') for x,y in existing)]
    if overlaps:
        if tag not in ('liga','dlig','hlig','rlig') or not all(len(a.split())>1 and len(b.split())==1 for a,b in existing+chosen):
            raise ValueError('Overlapping substitutions require manual review.')
        return insert_ligature_rules(old,tag,chosen)
    return append_feature_rules(old, tag, lines)


def insert_ligature_rules(old, tag, chosen):
    """Insert longer ligatures before existing shorter prefixes, without moving old rules.

    Only called for a simple, flat ligature-only feature. Inline or otherwise
    ambiguous insertion points are left for manual editing.
    """
    masked=clean(old); nl='\r\n' if '\r\n' in old else '\n'
    rules=[(m,' '.join(m[1].split())) for m in RULE.finditer(masked)]
    inserts={}; tail=[]
    for a,b in sorted(chosen,key=lambda x:(-len(x[0].split()),x)):
        m=next((m for m,x in rules if a.startswith(x+' ')),None)
        line='sub %s by %s;'%(a,b)
        if m is None:
            tail.append(line); continue
        start=old.rfind('\n',0,m.start())+1
        indent=old[start:m.start()]
        if indent.strip():
            raise ValueError('Shorter ligature is inline; review insertion manually.')
        inserts.setdefault(start,[]).append(indent+line+nl)
    for start, additions in sorted(inserts.items(),reverse=True):
        old=old[:start]+''.join(additions)+old[start:]
    return append_feature_rules(old,tag,'\n'.join(tail)) if tail else old


def append_feature_rules(old, tag, lines):
    """Append after existing rules, retaining their indent and trailing layout."""
    masked = clean(old)
    nl = '\r\n' if '\r\n' in old else '\n'
    closing = re.search(r'\}\s*'+re.escape(tag)+r'\s*;\s*$', masked)
    rules = list(RULE.finditer(masked))
    indent = '  ' if closing else ''
    if rules:
        last = rules[-1]
        start = old.rfind('\n', 0, last.start()) + 1
        leading = old[start:last.start()]
        if not leading.strip():
            indent = leading
        rendered = nl.join(indent + line for line in lines.splitlines())
        end = old.find('\n', last.end())
        limit = end if end >= 0 else len(old)
        # Keep a comment on the last rule's line attached to that rule.
        if not masked[last.end():limit].strip():
            if end >= 0:
                return old[:end+1] + rendered + nl + old[end+1:]
            return old + nl + rendered
    else:
        rendered = nl.join(indent + line for line in lines.splitlines())
    # Inline or comment-only block: retain the original text and wrapper.
    if closing:
        start = old.rfind('\n', 0, closing.start()) + 1
        if not old[start:closing.start()].strip():
            return old[:start] + rendered + nl + old[start:]
        return old[:closing.start()] + nl + rendered + nl + old[closing.start():]
    return old + ('' if old.endswith('\n') else nl) + rendered


def sort_ligature_rules(tag, code):
    """Stable long-first ordering of a single flat literal ligature block.

    No lookup/scope edits, no class or contextual rules, no ambiguous duplicate
    sources. Keep all whitespace slots and move inline comments with their rule.
    """
    if tag not in ('liga','dlig','hlig','rlig') or not isinstance(code,str):
        raise ValueError('Auto Sort supports flat ligature features only.')
    if re.search(r'(?m)^\s*#\s*>',code):
        raise ValueError('Auto-generated feature: edit its source instead.')
    masked=clean(code)
    wrapper=re.fullmatch(r'\s*feature\s+'+re.escape(tag)+r'\s*\{(.*?)\}\s*'+re.escape(tag)+r'\s*;\s*',masked,re.S)
    body=wrapper.group(1) if wrapper else masked
    if not wrapper and any(c in body for c in '{}'):
        raise ValueError('Nested lookup or non-flat feature.')
    if not simple_editable(body,[]):
        raise ValueError('Lookup, context, class or other statements: manual review.')
    lines=code.splitlines(keepends=True); matches=[]; seen=set()
    pattern=re.compile(r'^[ \t]*(?:sub|substitute)[ \t]+([A-Za-z_][\w.\-]*(?:[ \t]+[A-Za-z_][\w.\-]*)+)[ \t]+by[ \t]+([A-Za-z_][\w.\-]*)[ \t]*;[ \t]*(?:#[^\r\n]*)?(?:\r\n|\n|\r)?$')
    for i,line in enumerate(lines):
        m=pattern.fullmatch(line)
        if not m: continue
        src=tuple(m[1].split())
        if src in seen: raise ValueError('Repeated source sequence: manual review.')
        seen.add(src); matches.append((i,src))
    if len(matches)!=len(list(RULE.finditer(body))) or not matches:
        raise ValueError('Only one literal ligature rule per line is supported.')
    for i in range(matches[0][0],matches[-1][0]+1):
        if not pattern.fullmatch(lines[i]) and lines[i].strip():
            raise ValueError('Interleaved comments or statements: manual review.')
    slots=[i for i,_ in matches]
    ordered=sorted(matches,key=lambda x:-len(x[1]))
    original=list(lines)
    for slot,(i,_) in zip(slots,ordered):
        # Retain newline convention at destination (including final no-newline).
        ending=re.search(r'(?:\r\n|\n|\r)$',original[slot])
        lines[slot]=original[i].rstrip('\r\n')+(ending.group() if ending else '')
    return ''.join(lines)


# Alpha 35: verified detached fgOTLayout remove/append contract. The order
# is source order, not a guarantee of shaping order in every application.
def full_feature_order(features, order):
    old=tuple(features); order=tuple(order)
    expected=tuple(t for t in old if t!='kern')
    if len(order)!=len(expected) or set(order)!=set(expected):
        raise ValueError('Feature order must contain each existing non-kern tag once. Scan first.')
    it=iter(order)
    return tuple(t if t=='kern' else next(it) for t in old)


def order_literals(tag, code):
    # Do not infer dependencies through aalt, required shaping features,
    # contextual rules, class mappings, shared lookups or auto-generated code.
    if tag not in ('liga','dlig','hlig','salt','smcp','c2sc','zero','pnum','tnum','onum','lnum') and not re.fullmatch(r'ss(?:0[1-9]|1\d|20)',tag): return None
    if re.search(r'(?m)^\s*#\s*>',code) or not simple_editable(code,[]): return None
    pairs=[]
    for m in RULE.finditer(clean(code)):
        a=tuple(m[1].split()); b=tuple(m[2].split())
        if not a or len(b)!=1 or not all(NAME.fullmatch(g) for g in a+b): return None
        pairs.append((a,b[0]))
    if not pairs or len({a for a,b in pairs})!=len(pairs): return None
    return pairs


# Editorial convention for Latin-oriented fonts, not an OpenType execution spec.
# Known feature blocks may move as units; no edits to their contents or prefix.
REFERENCE_FEATURE_ORDER = (
    'aalt','size','ccmp','locl','rlig','rclt','calt','liga','clig','dlig','hlig',
    'rvrn','c2sc','smcp','c2pc','pcap','unic','titl','case','salt','swsh','cswh','hist',
) + tuple('ss%02d'%i for i in range(1,21)) + tuple('cv%02d'%i for i in range(1,100)) + (
    'lnum','onum','pnum','tnum','zero','numr','dnom','frac','afrc','ordn','sups','subs','sinf',
    'curs','dist','mark','mkmk',
)
REFERENCE_FEATURE_RANK = {t:i for i,t in enumerate(REFERENCE_FEATURE_ORDER)}


def suggest_feature_order(features, order, prefix=''):
    """Preview editorial source order; prefer identifiable literal dependencies.

    Unknown tags and kern retain their slots. Known opaque features may move as
    complete blocks; their lookup dependencies are NOT verified. Non-Latin-like
    explicit script declarations are left for manual ordering.
    """
    full=full_feature_order(features,order); original=[t for t in full if t!='kern']
    script_re=r'\b(?:languagesystem|script)\s+([A-Za-z0-9]{4})\b'
    scripts={x.lower() for x in re.findall(script_re,clean(prefix+'\n'+'\n'.join(features.values())))}
    unsupported=scripts-{'dflt','latn','grek','cyrl'}
    if unsupported:
        return original,['Manual review: reference order not enabled for scripts '+', '.join(sorted(unsupported))]
    known=[t for t in full if t in REFERENCE_FEATURE_RANK]
    rules={t:order_literals(t,features[t]) for t in known}
    literal=[t for t in known if rules[t] is not None]
    ins={t:{g for a,b in rules[t] for g in a} for t in literal}
    outs={t:{b for a,b in rules[t]} for t in literal}
    edges={t:set() for t in known}; reasons={}; notes=[]
    for i,a in enumerate(literal):
        for b in literal[i+1:]:
            ab=outs[a]&ins[b]; ba=outs[b]&ins[a]
            if (ab or ba) and (ins[a]&ins[b] or outs[a]&outs[b]):
                # Preserve the original relative order for competing chains.
                edges[b].add(a)
                notes.append('Review competing mappings: %s / %s; relative order retained.'%(a,b))
                continue
            if ab: edges[b].add(a); reasons[a,b]=', '.join(sorted(ab))
            if ba: edges[a].add(b); reasons[b,a]=', '.join(sorted(ba))
    remaining=list(known); sorted_tags=[]
    while remaining:
        ready=[t for t in remaining if not edges[t].intersection(remaining)]
        if not ready:
            return original,notes+['Review dependency cycle: '+', '.join(remaining)+'; source order unchanged.']
        t=min(ready,key=REFERENCE_FEATURE_RANK.__getitem__)
        sorted_tags.append(t); remaining.remove(t)
    it=iter(sorted_tags)
    result=[next(it) if t in REFERENCE_FEATURE_RANK else t for t in full]
    for (a,b),glyphs in reasons.items():
        if known.index(a)>known.index(b):notes.append('%s before %s: produces %s used by %s'%(a,b,glyphs,b))
    if result!=list(full):
        moved=[t for i,t in enumerate(full) if t!=result[i] and t in REFERENCE_FEATURE_RANK]
        notes.append('Reference organization: '+', '.join(moved)+' (editorial suggestion).')
        opaque=[t for t in moved if rules[t] is None]
        if opaque:notes.append('Review moved blocks with unverified dependencies: '+', '.join(opaque)+'.')
        fixed=[t for t in full if t!='kern' and t not in REFERENCE_FEATURE_RANK]
        if fixed:notes.append('Unrecognized tags retain their slots: '+', '.join(fixed)+'. Review interactions across these slots.')
    return [t for t in result if t!='kern'],notes


def layout_order_state(font):
    layout=read_layout(font); tags=tuple(str(t) for t in layout.keys())
    return tags,layout.get_prefix(),{t:layout.get_feature(t) for t in tags}


def replay_order(font, target, blocks):
    layout=read_layout(font); live=tuple(str(t) for t in layout.keys())
    # Retain the longest exact prefix. Only the remaining suffix is replayed.
    n=0
    while n<min(len(live),len(target)) and live[n]==target[n] and layout.get_feature(live[n])==blocks[target[n]]:n+=1
    for t in live[n:]:layout.remove(t)
    for t in target[n:]:layout.set_feature(t,blocks[t])


def write_feature_order(font, before, prefix, order, refresh=None):
    old=tuple(before); target=full_feature_order(before,order)
    if not isinstance(prefix,str) or not all(isinstance(v,str) for v in before.values()):raise ValueError('Incomplete scan. Scan again.')
    expected=(old,prefix,dict(before)); actual=layout_order_state(font)
    if actual!=expected:raise RuntimeError('Feature order, code or prefix changed since scan. Re-scan.')
    if target==old:return
    try:
        replay_order(font,target,before)
        if layout_order_state(font)!=(target,prefix,dict(before)):raise RuntimeError('Order or FEA readback differs.')
        if refresh is not None:
            refresh(font)
            if layout_order_state(font)!=(target,prefix,dict(before)):raise RuntimeError('Order or FEA changed after FontLab refresh.')
    except Exception as exc:
        try:
            replay_order(font,old,before)
            if layout_order_state(font)[1]!=prefix:read_layout(font).set_prefix(prefix)
            if refresh is not None:refresh(font)
            restored=layout_order_state(font)==expected
        except Exception:restored=False
        raise RuntimeError('Feature order write failed: %s. Text/order rollback %s. Check font and re-scan.'%(exc,'verified' if restored else 'NOT verified')) from exc

# Alpha 37: scoped edits of existing, flat glyph substitution lookup blocks.
def _lookup_block(prefix, name):
    if not NAME.fullmatch(name): raise ValueError('Invalid lookup name.')
    masked=clean(prefix)
    matches=list(re.finditer(r'\blookup\s+'+re.escape(name)+r'\s*(?:useExtension\s*)?\{',masked))
    if len(matches)!=1: raise ValueError('Lookup definition missing or ambiguous.')
    m=matches[0]
    if masked[:m.start()].count('{')!=masked[:m.start()].count('}'): raise ValueError('Nested lookup is read-only.')
    end=re.search(r'[{}]',masked[m.end():])
    if not end or end.group()!='}': raise ValueError('Nested or unclosed lookup is read-only.')
    close=m.end()+end.start(); tail=re.match(r'\}\s*'+re.escape(name)+r'\s*;',masked[close:])
    if not tail: raise ValueError('Lookup closing name does not match.')
    return m.start(),m.end(),close,close+tail.end()


def _lookup_flat_rules(body, names):
    masked=clean(body); pos=0; kind=None; seen=set(); rows=[]
    for m in re.finditer(r'([^;]*);',masked):
        text=m[1].strip(); pos=m.end()
        match=re.fullmatch(r'(?:sub|substitute)\s+(.+?)\s+by\s+(.+)',text,re.S)
        if not match: raise ValueError('Only flat glyph substitution rules are editable in this release.')
        a,b=map(str.split,match.groups())
        if not a or not b or any(not NAME.fullmatch(g) or g not in names for g in a+b):
            raise ValueError('Unsupported expression or unknown glyph: '+text)
        k='Single' if len(a)==len(b)==1 else 'Multiple' if len(a)==1 else 'Ligature' if len(b)==1 else None
        if not k or (kind and k!=kind): raise ValueError('Mixed lookup types are read-only.')
        kind=k; key=tuple(a)
        if key in seen: raise ValueError('Duplicate or conflicting source: '+' '.join(a))
        seen.add(key); rows.append((key,tuple(b)))
    if masked[pos:].strip() or not rows: raise ValueError('Keep at least one complete substitution rule.')
    return kind,rows


def _lookup_edit_context(data,name):
    if any('prefix unavailable' in str(w).lower() for w in data.get('warnings',[])):
        raise ValueError('Prefix unavailable; scan again.')
    prefix=data['prefix']; features=data['features']; names=set(data['names'])
    # The ordinary reader deliberately skips kern lookup traversal. Independently
    # follow named references from kern, conservatively including indirect uses.
    refs=lambda t: set(re.findall(r'\blookup\s+([\w.\-]+)',clean(t)))
    todo=list(refs(features.get('kern',''))); protected=set()
    while todo:
        n=todo.pop()
        if n in protected: continue
        protected.add(n)
        try:
            a,b,c,d=_lookup_block(prefix,n); todo.extend(refs(prefix[b:c])-protected)
        except ValueError:
            # Unknown/nested definition: cannot certify its transitive uses.
            # Conservatively look at all definitions in the raw prefix below.
            if n==name: raise ValueError('Kerning lookup is read-only.')
            # Refuse if the unresolved dependency appears as a named prefix block.
            if re.search(r'\blookup\s+'+re.escape(n)+r'\s*(?:useExtension\s*)?\{',clean(prefix)):
                raise ValueError('Cannot resolve kerning lookup dependencies.')
    if name in protected or name.startswith('kern_') or 'kern' in data.get('lookups',{}).get(name,{}).get('used',[]):
        raise ValueError('Kerning lookup is read-only.')
    if any(re.search(r'\blookup\s+'+re.escape(name)+r'\s*(?:useExtension\s*)?\{',clean(t)) for t in features.values()):
        raise ValueError('Duplicate lookup definition in feature.')
    a,b,c,d=_lookup_block(prefix,name)
    kind,_=_lookup_flat_rules(prefix[b:c],names)
    return (a,b,c,d),kind


def lookup_edit_reason(data,name):
    try: _lookup_edit_context(data,name); return ''
    except (ValueError,KeyError,TypeError) as exc: return str(exc)


def lookup_draft(data,name,draft):
    (a,b,c,d),kind=_lookup_edit_context(data,name)
    prefix=data['prefix']; old=prefix[a:d]
    x,y,z,w=_lookup_block(draft,name)
    if draft[:x].strip() or draft[w:].strip(): raise ValueError('Edit only the selected lookup block.')
    if draft[x:y]!=prefix[a:b] or draft[z:w]!=prefix[c:d]:
        raise ValueError('Keep the lookup name, header and closing declaration unchanged.')
    newkind,_=_lookup_flat_rules(draft[y:z],set(data['names']))
    if kind!=newkind: raise ValueError('Keep the existing lookup substitution type.')
    return prefix[:a]+draft[x:w]+prefix[d:]


def write_lookup(font,fontlab,data,name,draft):
    after=lookup_draft(data,name,draft)
    before=data['prefix']; expected_features=tuple(data['features'].items())
    pid=int(_ui_val(current_package(fontlab),'id'))
    baseline=_ui_snapshot(fontlab,pid)
    if baseline['prefix']!=before or baseline['features']!=expected_features or set(baseline['names'])!=set(data['names']):
        raise RuntimeError('Font source changed since Scan. Re-scan.')
    if after==before: return
    write_prefix(font,before,after)
    actual=_ui_snapshot(fontlab,pid)
    expected=dict(baseline,prefix=after)
    different=[k for k in expected if expected[k]!=actual[k]]
    if different: raise RuntimeError('Lookup writeback differs in '+', '.join(different)+'. Check the font and re-scan; no retry or Save.')

# Preview 26: literal substitutions authored with the Glyph Picker.
# No new FontLab mutation API: the existing scoped write_feature is reused.
MANUAL_KINDS = ('Single', 'Ligature', 'Multiple', 'Alternate', 'Contextual')
MANUAL_TAGS = DIRECT_TAGS | {'aalt','calt','ordn','init','medi','fina','ornm','clig','ccmp'}


def manual_rule_parts(line):
    m = re.fullmatch(r"sub(?:stitute)?\s+(.+?)\s+(by|from)\s+(.+?)\s*;", line.strip(), re.S)
    if not m: raise ValueError('Only literal substitution statements are supported.')
    left, op, right = m.groups(); source = left.split(); before=(); after=()
    if op == 'from':
        if not (right.startswith('[') and right.endswith(']') and len(source)==1):
            raise ValueError('Alternate substitution needs one source and a list of targets.')
        target=right[1:-1].split(); kind='Alternate'
    else:
        target=right.split(); marked=[i for i,g in enumerate(source) if g.endswith("'")]
        if marked:
            if len(marked)!=1: raise ValueError('Only one marked contextual glyph is supported.')
            i=marked[0]; before=tuple(source[:i]); after=tuple(source[i+1:]); source=[source[i][:-1]]; kind='Contextual'
            if not (before or after): raise ValueError('Enter a before or after context.')
        else: kind='Ligature' if len(source)>1 else 'Multiple' if len(target)>1 else 'Single'
        if kind!='Multiple' and len(target)!=1: raise ValueError('Only one substitute glyph is supported for this rule.')
    if not source or not target or not all(NAME.fullmatch(g) for g in (*before,*source,*after,*target)):
        raise ValueError('Choose literal glyph names; classes and FEA expressions are not accepted here.')
    if kind=='Alternate' and len(set(target))!=len(target): raise ValueError('Duplicate alternate target.')
    return kind,tuple(source),tuple(target),before,after


def manual_line(kind, source, target, before=(), after=()):
    source=tuple(source); target=tuple(target); before=tuple(before); after=tuple(after)
    if kind not in MANUAL_KINDS: raise ValueError('Choose a substitution type.')
    if kind=='Ligature' and len(source)<2: raise ValueError('Choose at least two source glyphs.')
    if kind!='Ligature' and len(source)!=1: raise ValueError('Choose one source glyph.')
    if kind=='Multiple' and len(target)<2: raise ValueError('Choose at least two substitute glyphs.')
    if kind not in ('Alternate','Multiple') and len(target)!=1: raise ValueError('Choose one substitute glyph.')
    if kind=='Contextual' and not (before or after): raise ValueError('Choose a before or after glyph.')
    left=' '.join(source)
    if kind=='Contextual': left=' '.join((*before,source[0]+"'",*after))
    right='['+' '.join(target)+']' if kind=='Alternate' else ' '.join(target)
    line='sub '+left+(' from ' if kind=='Alternate' else ' by ')+right+';'
    manual_rule_parts(line)
    return line


def manual_existing(tag, old):
    masked=clean(old or '').strip()
    if '@' in masked: raise ValueError('Class-based feature. Manage members in Classes.')
    if re.search(r'(?m)^\s*#\s*>',old or ''): raise ValueError('Auto-generated feature: edit its source instead.')
    wrapper=re.fullmatch(r'feature\s+'+re.escape(tag)+r'\s*\{(.*?)\}\s*'+re.escape(tag)+r'\s*;',masked,re.S)
    body=wrapper[1] if wrapper else masked
    if STYLISTIC_SET.fullmatch(tag): body=strip_stylistic_metadata(body)
    if '{' in body or '}' in body: raise ValueError('Nested lookup or metadata blocks require manual FEA editing.')
    if body.strip() and not body.rstrip().endswith(';'): raise ValueError('Incomplete feature source.')
    return [manual_rule_parts(x.strip()+';') for x in body.split(';') if x.strip()]


def manual_reason(data,tag):
    if not data or not tag or tag.startswith('__'): return 'Select a feature first.'
    if any(tag in c.get('used',[]) for c in data['classes'].values()) or any(p[0]==tag for p in data['pairs']):
        return 'Class-based feature. Manage members in Classes.'
    if tag not in MANUAL_TAGS: return 'Add is not supported for this feature type.'
    try: manual_existing(tag,data['features'].get(tag))
    except ValueError as exc: return str(exc)
    return ''


def manual_types(data,tag):
    if manual_reason(data,tag): return ()
    existing={r[0] for r in manual_existing(tag,data['features'].get(tag))}
    allowed={'Single'}
    if tag in ('liga','dlig','hlig','rlig','clig'): allowed={'Ligature'}
    elif tag in ('aalt','salt','swsh','ornm'): allowed={'Single','Alternate'}
    elif tag in ('calt','ordn'): allowed={'Contextual','Single'}
    elif tag=='ccmp':
        # Flat composition/decomposition only. Existing mixed ccmp blocks can
        # retain their literal ligature and multiple substitutions in source order.
        allowed={'Ligature','Multiple'}
        if existing-allowed: return ()
        return tuple(k for k in MANUAL_KINDS if k in allowed)
    # Keep one rule family per other flat feature.
    if existing: allowed &= existing if len(existing)==1 else set()
    return tuple(k for k in MANUAL_KINDS if k in allowed)


def manual_draft(data,tag,lines,old=None):
    reason=manual_reason(data,tag)
    if reason: raise ValueError(reason)
    original=data['features'].get(tag) if old is None else old
    existing=manual_existing(tag,original); allowed=manual_types(data,tag); names=set(data['names'])
    if not lines: raise ValueError('Add a rule first.')
    def compatible(a,b):
        n=min(len(a),len(b)); return a[:n]==b[:n]
    pending=[]
    for line in lines:
        r=manual_rule_parts(line); kind,src,dst,before,after=r
        if kind not in allowed: raise ValueError('This rule type is not supported in the selected feature.')
        if not set((*src,*dst,*before,*after)).issubset(names): raise ValueError('A glyph no longer exists in the font.')
        if src==dst: raise ValueError('Source and substitute are identical.')
        for prev in existing+pending:
            if prev==r: raise ValueError('This substitution already exists.')
            pk,ps,pd,pb,pa=prev
            if pk!=kind and tag!='ccmp': raise ValueError('Mixed rule types need manual FEA editing.')
            if tag=='ccmp' and pk==kind=='Ligature' and ps!=src and compatible(ps,src):
                raise ValueError('Overlapping composition rules need manual FEA review.')
            if ps==src and (kind!='Contextual' or (compatible(pb[::-1],before[::-1]) and compatible(pa,after))):
                raise ValueError('Conflicting substitution for '+' '.join(src))
        pending.append(r)
    if original is None:
        ordered=sorted(lines,key=lambda line:-len(manual_rule_parts(line)[1])) if tag!='ccmp' and pending[0][0]=='Ligature' else lines
        return new_feature_block(tag,'\n'.join(ordered))
    if tag!='ccmp' and pending[0][0]=='Ligature':
        for kind,src,dst,before,after in sorted(pending,key=lambda r:-len(r[1])):
            original=insert_ligature_rules(original,tag,[(' '.join(src),dst[0])])
        return original
    # Append at the end of the flat block, never inside a lookup or language scope.
    nl='\r\n' if '\r\n' in original else '\n'
    closing=re.search(r'\}\s*'+re.escape(tag)+r'\s*;\s*$',clean(original))
    rendered=nl.join(('  ' if closing else '')+line for line in lines)
    if closing:
        i=closing.start(); return original[:i]+('' if original[:i].endswith('\n') else nl)+rendered+nl+original[i:]
    return original+('' if not original or original.endswith('\n') else nl)+rendered+nl


def picker_tokens(text,names,cmap,mode='names'):
    names=set(names); text=text.strip()
    if not text: return ()
    if mode=='names':
        tokens=text.split()
        if not all(g in names for g in tokens): raise ValueError('Unknown glyph name: '+next(g for g in tokens if g not in names))
        return tuple(tokens)
    result=[]
    for ch in text:
        if ch.isspace(): continue
        matches=tuple(cmap.get(ord(ch),()))
        if len(matches)!=1: raise ValueError('Choose an explicit glyph name for U+%04X.'%ord(ch))
        result.append(matches[0])
    return tuple(result)


def picker_suggestions(source,tag,names):
    names=set(names); source=tuple(source)
    if not source: return []
    if len(source)>1: return [g for g in dict.fromkeys(('_'.join(source),''.join(source),'_'.join(source)+'.'+tag)) if g in names]
    g=source[0]; options=[g+'.'+tag]+[n for n in sorted(names) if n.startswith(g+'.')]
    return [n for n in dict.fromkeys(options) if n in names]


# Preview 27: identify exact literal rules in a flat feature; retain all other source.
def editable_rule_line(data, tag, a, b, status):
    if manual_reason(data, tag): return None
    old=data['features'].get(tag) or ''
    matches=[]
    for m in re.finditer(r"\b(?:sub|substitute)\s+[^;]+;",clean(old)):
        try:
            k,src,dst,before,after=manual_rule_parts(m.group())
            canonical=manual_line(k,src,dst,before,after)
            left=' '.join(src); right=' '.join(dst)
            if k=='Contextual':
                if status!='Contextual' or manual_rule_parts(a.rstrip(';')+';')!=(k,src,dst,before,after): continue
            elif k=='Alternate':
                if status!='Alternate' or ' '.join(a.split())!=left or ' '.join(b.strip('[]').split())!=right: continue
            elif status!=('Multiple' if k=='Multiple' else 'Included') or ' '.join(a.split())!=left or ' '.join(b.split())!=right: continue
            if '#' in old[m.start():m.end()]: return None
            matches.append(canonical)
        except ValueError: continue
    return matches[0] if len(matches)==1 else None


def manual_change_base(data, tag, changes, replace=False):
    reason=manual_reason(data,tag)
    if reason: raise ValueError(reason)
    old=data['features'].get(tag)
    if old is None: raise ValueError('Feature is not present.')
    spans={}
    for m in re.finditer(r"\b(?:sub|substitute)\s+[^;]+;",clean(old)):
        parts=manual_rule_parts(m.group()); line=manual_line(*parts)
        spans.setdefault(line,[]).append(m.span())
    removals=[]
    for line in changes:
        found=spans.get(line,[])
        if len(found)!=1: raise ValueError('Rule is not uniquely identifiable. Scan again.')
        start,end=found[0]
        if '#' in old[start:end]: raise ValueError('Rule contains an embedded comment; edit FEA manually.')
        # Remove only the statement, leaving comments and surrounding source intact.
        removals.append((start,end,changes[line] if replace and changes[line] else ''))
    for start,end,replacement in sorted(removals,reverse=True): old=old[:start]+replacement+old[end:]
    manual_existing(tag,old)
    return old
