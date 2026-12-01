"""Every saved setting the web page can read or change."""
import re
import sys

CTRL = re.compile(r'[\x00-\x1f\x7f]')


def mod(app):
    """The module App came from (app, or __main__ when run as a script). Never import it twice."""
    return sys.modules[type(app).__module__]


def _bool(var, v):
    if not isinstance(v, bool):
        raise ValueError('needs true or false')
    var.set(v)


def _int_of(text):
    try:
        return int(str(text).strip().replace(',', ''))
    except ValueError:
        return None


def _num(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise ValueError('needs a number from %s to %s' % (lo, hi))
    return v


def _text(v, s):
    if not isinstance(v, str) or len(v) > s.get('max', 300) or CTRL.search(v):
        raise ValueError('needs text up to %d characters' % s.get('max', 300))
    if s.get('pattern') and v.strip() and not re.fullmatch(s['pattern'], v.strip()):
        raise ValueError('not a valid value')
    return v


def _names(v, allowed):
    if not isinstance(v, list) or not all(isinstance(n, str) for n in v) or len(set(v)) != len(v):
        raise ValueError('needs a list of names')
    bad = [n for n in v if n not in allowed]
    if bad:
        raise ValueError('unknown: %s' % ', '.join(bad[:3]))
    return v


# ------------------------------------------------------------------ row lists
def _craft_get(app):
    return app._craft_picked()


def _craft_set(app, v):
    have = app._craft_picked()
    _names(v, set(mod(app).crafter.CRAFTABLE) | set(have))
    if have == v:
        return
    for n in have:                      # turns go in list order, so rebuild it
        app._craft_set(n, False)
    for n in v:
        app._craft_set(n, True)


def _pop_biomes(app):
    m = mod(app)
    return [b for b in m.BIOME_COLOURS if b not in ('NORMAL',) + m.HALLOWEEN]


def _pop_get(app):
    return {b: {n: _int_of(a) or 1 for n, a in items.items()} for b, items in app.pop_sets.items()}


def _entry_var(row):
    """The StringVar name of a row's amount box."""
    for w in row.winfo_children():
        if w.winfo_class() == 'Entry':
            return str(w.cget('textvariable'))
    return None


def _pop_set(app, v):
    m = mod(app)
    if not isinstance(v, dict):
        raise ValueError('needs {biome: {potion: amount}}')
    _names(list(v), set(_pop_biomes(app)) | set(app.pop_sets))
    for items in v.values():
        if not isinstance(items, dict):
            raise ValueError('needs {potion: amount} for each biome')
        _names(list(items), set(m.potions.POTIONS))
        for a in items.values():
            _num(a, 1, 9999)
            if not isinstance(a, int):
                raise ValueError('amounts are whole numbers')
    for b in list(app.pop_sets):
        if b not in v:
            app._drop_pop_biome(b)
    for b, items in v.items():
        if b not in app.pop_sets:
            app._add_pop_biome(b)
        for n in list(app.pop_sets[b]):
            if n not in items:
                app._drop_pop(b, n)
        for n, a in items.items():
            if n not in app.pop_sets[b]:
                app._add_pop(b, n)
            if app.pop_sets[b][n] != str(a):
                name = _entry_var(app.pop_frames[b][1][n])
                if name:
                    app.root.setvar(name, str(a))       # its trace saves it, as typing would
                else:
                    app.pop_sets[b][n] = str(a)
                    app._autosave_later()


def _buy_get(app):
    return {m: {n: _int_of(q) or '' for n, q in items.items()} for m, items in app.buy_lists.items()}


def _buy_set(app, v):
    """{merchant: {item: amount or ''}}; merchants left out keep their list."""
    if not isinstance(v, dict):
        raise ValueError('needs {merchant: {item: amount}}')
    _names(list(v), set(app.buy_lists))
    shop = mod(app).shop
    lists = {}
    for m, items in v.items():
        if not isinstance(items, dict) or len(items) > 100:
            raise ValueError('needs {item: amount} for each merchant')
        out = {}
        for n, q in items.items():
            _text(n, {'max': 80})
            if not n.strip():
                raise ValueError('item names cannot be empty')
            if q not in ('', None):
                _num(q, 1, 10 ** 6)
                if not isinstance(q, int):
                    raise ValueError('amounts are whole numbers')
            n = ' '.join(n.split())
            n = shop.identify(n, shop.KNOWN_ITEMS) or n          # a typo becomes the real item name
            n = next((k for k in out if k.lower() == n.lower()), n)
            out[n] = '' if q in ('', None) else str(q)
        lists[m] = out
    app.buy_lists.update(lists)
    if app.buy_for.get() in lists:
        app._show_buy_list()
    app._autosave_later()


def _clip_keys(app, v):
    mod(app).clipper.parse_keys(v)                  # ValueError if not a key combo


# ------------------------------------------------------------------ the registry
# kind: bool | int (StringVar holding a whole number) | float | text | choice | multi (dict of BooleanVars) | list
# Saved key -> how to reach it.
SETTINGS = {
    # macro and core
    'anti_afk': dict(kind='bool'),
    'clip_on': dict(kind='bool'),
    'clip_min': dict(kind='text', attr='clip_from', max=20, pattern=r'[\d,\s_]+'),
    'clip_quality': dict(kind='choice', choices=lambda app: [(q, q) for q in mod(app).clipper.HEIGHTS]),
    'clip_key_on': dict(kind='bool'),
    'clip_keys': dict(kind='text', max=40, check=_clip_keys),
    'equip_on': dict(kind='bool'),
    'equip_aura': dict(kind='text', attr='equip_name', max=80, after=lambda app: app._correct_aura()),
    'auto_reconnect': dict(kind='bool'),
    'rejoin_browser': dict(kind='bool'),
    'pc_speed': dict(kind='float', attr='pc_fast', lo=0.4, hi=4.0, step=0.1),
    'multi_on': dict(kind='bool'),
    # accounts
    'multi_limit': dict(kind='int', lo=1, hi=50),
    'multi_afk': dict(kind='bool'),
    'multi_afk_min': dict(kind='int', lo=1, hi=1440),
    'multi_afk_action': dict(kind='choice', choices=lambda app: [('jump', 'Jump'), ('ws', 'Walk'), ('zoom', 'Zoom')]),
    'multi_trim': dict(kind='bool'),
    'multi_low': dict(kind='bool'),
    # fishing
    'fish_on': dict(kind='bool'),
    'fish_vip': dict(kind='bool'),
    'fish_sell': dict(kind='int', lo=0, hi=100000),
    'fish_sell_all': dict(kind='bool'),
    'fish_full_check': dict(kind='bool'),
    'fish_sell_amount': dict(kind='int', lo=1, hi=1000),
    # items and potions
    'auto_items': dict(kind='bool'),
    'hold_biomes': dict(kind='multi', attr='hold_pick',
                        choices=lambda app: [(n, mod(app).pretty(n)) for n in app.hold_pick]),
    'selector_on': dict(kind='bool'),
    'selector_biome': dict(kind='choice', attr='selector_pick',
                           choices=lambda app: [(n, mod(app).pretty(n)) for n in mod(app).selector.DRIVES]),
    'pop_on': dict(kind='bool'),
    'pop_items': dict(kind='list', get=_pop_get, set=_pop_set,
                      choices=lambda app: [(b, mod(app).pretty(b)) for b in _pop_biomes(app)],
                      items=lambda app: list(mod(app).potions.POTIONS)),
    'craft_hp': dict(kind='bool'),
    'craft_on': dict(kind='bool'),
    'craft_names': dict(kind='list', get=_craft_get, set=_craft_set,
                        choices=lambda app: [(n, n) for n in mod(app).crafter.CRAFTABLE]),
    'craft_every': dict(kind='int', lo=5, hi=1440),
    'craft_readd': dict(kind='bool'),
    'memory_on': dict(kind='bool'),
    'quest_on': dict(kind='bool'),
    'quest_kinds': dict(kind='multi', choices=lambda app: list(mod(app).questboard.KINDS.items())),
    'hunt_aura': dict(kind='text', max=80),
    # merchants and eden
    'merchant_on': dict(kind='bool'),
    'collect_on': dict(kind='bool'),
    'collect_merchants': dict(kind='multi', attr='collect_from', choices=lambda app: [(n, n) for n in app.collect_from]),
    'buy_items': dict(kind='list', get=_buy_get, set=_buy_set, choices=lambda app: [(m, m) for m in app.buy_lists],
                      items=lambda app: list(mod(app).shop.KNOWN_ITEMS)),
    'eden_on': dict(kind='bool'),
    'eden_path': dict(kind='bool'),
    'eden_record': dict(kind='bool'),
    'eden_ping': dict(kind='text', max=40, pattern=r'\d{5,25}'),
    # discord and server
    'webhook_url': dict(kind='text', attr='webhook', max=400),
    'private_server': dict(kind='text', attr='server', max=600),
}


SECRET = ('webhook_url',)       # never in /api/state; the page asks for it with discord.reveal


def _var(app, key):
    return getattr(app, SETTINGS[key].get('attr', key))


def get(app, key):
    s = SETTINGS[key]
    if s['kind'] == 'list':
        return s['get'](app)
    var = _var(app, key)
    if s['kind'] == 'multi':
        return [n for n, v in var.items() if v.get()]
    if s['kind'] == 'int':
        return _int_of(var.get())
    if s['kind'] == 'float':
        return round(float(var.get()), 2)
    return var.get()


def put(app, key, v):
    """Check v (ValueError says why), then set it like the tk widget does."""
    if key not in SETTINGS:
        raise ValueError('unknown setting')
    s = SETTINGS[key]
    kind = s['kind']
    if kind == 'list':
        s['set'](app, v)
        return get(app, key)
    var = _var(app, key)
    if kind == 'bool':
        _bool(var, v)
    elif kind == 'int':
        if not isinstance(_num(v, s['lo'], s['hi']), int):
            raise ValueError('needs a whole number')
        var.set(str(v))
    elif kind == 'float':
        var.set(round(round(_num(v, s['lo'], s['hi']) / s['step']) * s['step'], 2))
    elif kind == 'text':
        _text(v, s)
        if s.get('check'):
            s['check'](app, v)
        var.set(v)
    elif kind == 'choice':
        if v not in [c for c, _ in s['choices'](app)]:
            raise ValueError('not one of the choices')
        var.set(v)
    elif kind == 'multi':
        _names(v, set(var))
        for n, b in var.items():
            if b.get() != (n in v):
                b.set(n in v)
    if s.get('after'):
        s['after'](app)
    return get(app, key)


def meta(app):
    """Kinds, limits and choices (as [value, label]) for the page to draw."""
    out = {}
    for key, s in SETTINGS.items():
        m = {'kind': s['kind']}
        for k in ('lo', 'hi', 'step', 'max'):
            if k in s:
                m[k] = s[k]
        if 'choices' in s:
            m['choices'] = [list(c) for c in s['choices'](app)]
        if 'items' in s:
            m['items'] = s['items'](app)
        out[key] = m
    return out


def _merge_extras():
    """webui/settings_<page>.py may add keys: EXTRA = {key: spec}, same spec format as SETTINGS."""
    import importlib
    for page in ('macro', 'accounts', 'fishing', 'items', 'merchant', 'discord', 'biomes', 'credits', 'dashboard'):
        name = 'webui.settings_' + page
        try:
            extra = importlib.import_module(name).EXTRA
        except ModuleNotFoundError as e:
            if e.name != name:
                raise
            continue
        clash = set(extra) & set(SETTINGS)
        if clash:
            raise KeyError('%s redefines %s' % (name, ', '.join(sorted(clash))))
        SETTINGS.update(extra)


_merge_extras()
