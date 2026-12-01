# -*- coding: utf-8 -*-
"""In-place UI retranslation. Bind display text, not glyph names or engine data."""
import json
import sys

ROLE = 0x0100 + 739
ATTRS = ('text', 'toolTip', 'windowTitle', 'placeholderText', 'title', 'statusTip', 'whatsThis')
SETTERS = {'set'+x[0].upper()+x[1:]:x for x in ATTRS}

def read(obj, name, default=None):
    try:
        value = getattr(obj, name)
        return value() if callable(value) else value
    except Exception:
        return default

def inherits(obj, name):
    try: return bool(obj.inherits(name))
    except Exception: return False

def node(value):
    if isinstance(value, LiveText): return value.expression
    if isinstance(value, tuple): return ['tuple', [node(v) for v in value]]
    if isinstance(value, (str, int, float, bool)) or value is None: return ['literal', value]
    return ['literal', str(value)]

class LiveText(str):
    def __new__(cls, language, expression):
        obj = str.__new__(cls, language.render(expression))
        obj.language, obj.expression = language, expression
        return obj
    def __mod__(self, args):
        return LiveText(self.language, ['format', self.expression, node(args)])
    def __add__(self, other):
        if not isinstance(other, str): return NotImplemented
        return LiveText(self.language, ['concat', self.expression, node(other)])
    def __radd__(self, other):
        if not isinstance(other, str): return NotImplemented
        return LiveText(self.language, ['concat', node(other), self.expression])

class LiveLanguage:
    def __init__(self, catalogs, code):
        self.catalogs = catalogs
        self.code = code
    def render(self, e, code=None):
        code = code or self.code
        op = e[0]
        if op == 'literal': return e[1]
        if op == 'tuple': return tuple(self.render(v, code) for v in e[1])
        if op == 'key':
            cat = self.catalogs[code]
            return cat.get(e[1], cat['messages'].get(e[1], e[1]))
        if op == 'plural': return '' if code == 'vi' or e[1] == 1 else e[2]
        if op == 'format': return self.render(e[1], code) % self.render(e[2], code)
        if op == 'concat': return self.render(e[1], code) + self.render(e[2], code)
        raise ValueError('Unknown UI text expression')
    def text(self, value):
        if isinstance(value, LiveText) or not isinstance(value, str): return value
        cat = self.catalogs['en']
        if value in cat['messages'] or (value in cat and isinstance(cat[value], str)):
            return LiveText(self, ['key', value])
        return value
    def plural(self, count, suffix): return LiveText(self, ['plural', int(count), suffix])
    @staticmethod
    def plain(value):
        if isinstance(value, LiveText): return str(value)
        if isinstance(value, list): return [LiveLanguage.plain(v) for v in value]
        if isinstance(value, tuple): return tuple(LiveLanguage.plain(v) for v in value)
        return value
    def get_bindings(self, obj):
        try: return json.loads(str(obj.property('ntLanguageBindings') or '{}'))
        except Exception: return {}
    def put(self, obj, attr, value):
        if not inherits(obj, 'QWidget'): return
        if attr == 'text' and not any(inherits(obj, k) for k in ('QLabel','QAbstractButton')): return
        try:
            data = self.get_bindings(obj)
            if isinstance(value, LiveText): data[attr] = value.expression
            elif attr in data: del data[attr]
            else: return
            obj.setProperty('ntLanguageBindings', json.dumps(data, ensure_ascii=True))
        except Exception: pass
    def item_bind(self, item, column, attr, value):
        # Dedicated role: never modify UserRole, edit data or glyph/class keys.
        try:
            tree = column is not None
            args = (column, ROLE) if tree else (ROLE,)
            data = json.loads(str(item.data(*args) or '{}'))
            if isinstance(value, LiveText): data[attr] = value.expression
            elif attr in data: del data[attr]
            else: return
            owner = read(item, 'treeWidget') or read(item, 'tableWidget') or read(item, 'listWidget')
            old = owner.blockSignals(True) if owner is not None else None
            try: item.setData(*args, json.dumps(data, ensure_ascii=True))
            finally:
                if owner is not None: owner.blockSignals(bool(old))
        except Exception: pass
    def new(self, factory, *args, **kw):
        obj = factory(*(self.plain(v) for v in args), **kw)
        if args:
            first = args[0]
            if isinstance(first, LiveText) and inherits(obj, 'QWidget'):
                self.put(obj, 'title' if inherits(obj, 'QGroupBox') else 'text', first)
            elif isinstance(first, LiveText): self.item_bind(obj, None, 'text', first)
            # Tree constructors have a QStringList as first or second arg.
            else:
                for arg in args[:2]:
                    if isinstance(arg, (list, tuple)):
                        for i, value in enumerate(arg):
                            if isinstance(value, LiveText): self.item_bind(obj, i, 'text', value)
        return obj
    def call(self, obj, method, *args, **kw):
        before = read(obj, 'count', 0) if method in ('addItem','addItems') else 0
        result = getattr(obj, method)(*(self.plain(v) for v in args), **kw)
        if method in SETTERS and args:
            attr = SETTERS[method]
            if inherits(obj, 'QWidget'):
                self.put(obj, attr, args[0])
            elif len(args) == 2 and isinstance(args[0], int): self.item_bind(obj, args[0], attr, args[1])
            elif len(args) == 1: self.item_bind(obj, None, attr, args[0])
        elif method in ('setHeaderLabels','setHorizontalHeaderLabels') and args:
            for i, v in enumerate(args[0]):
                try:
                    if method == 'setHeaderLabels': self.item_bind(obj.headerItem(), i, 'text', v)
                    else: self.item_bind(obj.horizontalHeaderItem(i), None, 'text', v)
                except Exception: pass
        elif method in ('addItem','addItems','setItemText') and inherits(obj,'QComboBox') and args:
            entries = list(enumerate(args[0], int(before))) if method=='addItems' else [(int(args[0]),args[1])] if method=='setItemText' else [(int(before), args[1] if len(args)>1 and isinstance(args[1],LiveText) and not isinstance(args[0],str) else args[0])]
            for i,v in entries:
                try:
                    if isinstance(v,LiveText) or method=='setItemText':
                        blocked=obj.blockSignals(True)
                        try: obj.setItemData(i,json.dumps(v.expression,ensure_ascii=True) if isinstance(v,LiveText) else None,ROLE)
                        finally: obj.blockSignals(blocked)
                except Exception: pass
        elif method in ('addTab','setTabText') and inherits(obj,'QTabWidget'):
            try:
                i = result if method=='addTab' else args[0]
                v = args[-1]; data=self.get_bindings(obj); key='tab:'+str(i)
                if isinstance(v,LiveText): data[key]=v.expression
                else: data.pop(key,None)
                obj.setProperty('ntLanguageBindings',json.dumps(data,ensure_ascii=True))
            except Exception: pass
        return result
    def refresh_item(self, item, column, old, new):
        if item is None: return
        args = (column, ROLE) if column is not None else (ROLE,)
        try: data = json.loads(str(item.data(*args) or '{}'))
        except Exception: return
        for attr, e in data.items():
            if attr not in ('text','toolTip','statusTip','whatsThis'): continue
            try:
                getter = getattr(item,attr)
                value = getter(column) if column is not None else read(item,attr)
                if str(value) != self.render(e,old): continue
                setter=getattr(item,'set'+attr[0].upper()+attr[1:]); target=self.render(e,new)
                if target!=str(value): setter(column,target) if column is not None else setter(target)
            except Exception: pass
    def refresh(self, root, new):
        old = self.code
        if new == old: return []
        self.code = new
        sys.__dict__['_nghiatype_ui_language']=new
        sys.__dict__['_nghiatype_ui_messages']=self.catalogs[new]['messages']
        todo=[root]; widgets=[]; warnings=[]
        while todo:
            obj=todo.pop(); todo.extend(read(obj,'children',[]) or [])
            if inherits(obj,'QWidget'): widgets.append(obj)
        for obj in widgets:
            try:
                for attr,e in self.get_bindings(obj).items():
                    if attr.startswith('tab:'):
                        i=int(attr[4:]); value=obj.tabText(i); setter=lambda x:obj.setTabText(i,x)
                    else:
                        value=read(obj,attr); setter=getattr(obj,'set'+attr[0].upper()+attr[1:])
                    if str(value)==self.render(e,old):
                        target=self.render(e,new)
                        if target!=str(value): setter(target)
                if inherits(obj,'QComboBox'):
                    blocked=obj.blockSignals(True)
                    try:
                        for i in range(int(read(obj,'count',0))):
                            raw=obj.itemData(i,ROLE)
                            if raw:
                                e=json.loads(str(raw))
                                if str(obj.itemText(i))==self.render(e,old): obj.setItemText(i,self.render(e,new))
                    finally: obj.blockSignals(blocked)
                elif any(inherits(obj,k) for k in ('QTreeWidget','QTableWidget','QListWidget')):
                    blocked=obj.blockSignals(True)
                    try:
                        if inherits(obj,'QTreeWidget'):
                            cols=int(read(obj,'columnCount',0)); header=obj.headerItem()
                            for j in range(cols): self.refresh_item(header,j,old,new)
                            items=[obj.topLevelItem(i) for i in range(int(read(obj,'topLevelItemCount',0)))];
                            while items:
                                item=items.pop(); items.extend(item.child(i) for i in range(int(read(item,'childCount',0))))
                                for j in range(cols): self.refresh_item(item,j,old,new)
                        elif inherits(obj,'QTableWidget'):
                            cols=int(read(obj,'columnCount',0))
                            for j in range(cols): self.refresh_item(obj.horizontalHeaderItem(j),None,old,new)
                            for i in range(int(read(obj,'rowCount',0))):
                                for j in range(cols): self.refresh_item(obj.item(i,j),None,old,new)
                        else:
                            for i in range(int(read(obj,'count',0))): self.refresh_item(obj.item(i),None,old,new)
                    finally: obj.blockSignals(blocked)
            except Exception as exc: warnings.append(str(exc))
        return warnings
