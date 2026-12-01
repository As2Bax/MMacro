"""Tracks several accounts' Roblox logs at once, grouped by the server each one is in."""
import json
import os
import re
import threading
import time

import game

COUNTS = os.path.join(game.APP_DIR, 'scope_counts.json')
MERCHANTS = {'18247420806': 'Jester', '18247165978': 'Mari', '97148159887178': 'Rin', '138220970463286': 'Sinister P.',
             '136698315787897': 'Boss', '79637662709262': 'Boss'}
MERCHANT_S = 300.0                  # one visit per server
_JOB = re.compile(r"Joining game '([0-9a-fA-F-]+)'")
_ASSET = re.compile(r'rbxassetid://(\d+)')

_lock = threading.RLock()
_accounts = {}                      # name -> path, pos, tail, quiet, job, pending, menu
_servers = {}                       # job -> biome, since, merchants
# ponytail: servers are never dropped (a rejoin keeps its biome); a few bytes each
_sent = {}
_counts = None


def _load():
    global _counts
    if _counts is None:
        try:
            with open(COUNTS, encoding='utf-8') as f:
                _counts = json.load(f)
        except (OSError, ValueError):
            _counts = {}
    return _counts


def counts():
    """All-time {'biome': {name: n}, 'merchant': {name: n}}."""
    with _lock:
        return {k: dict(v) for k, v in _load().items()}


def _bump(kind, name):
    c = _load().setdefault(kind, {})
    c[name] = c.get(name, 0) + 1
    try:
        os.makedirs(os.path.dirname(COUNTS), exist_ok=True)
        with open(COUNTS + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(_counts, f)
        os.replace(COUNTS + '.tmp', COUNTS)
    except OSError:
        pass


def allow(kind, name, server='', every=300.0, now=None):
    """True at most once per `every` seconds for this event on this server; call before posting."""
    now = time.time() if now is None else now
    key = (kind, name, server)
    with _lock:
        if now - _sent.get(key, -1e18) < every:
            return False
        _sent[key] = now
        return True


def servers():
    """Servers with an account in them: [{server, accounts, menu, biome, since, merchants}]."""
    with _lock:
        rows = []
        for job, s in _servers.items():
            who = sorted(n for n, a in _accounts.items() if a['job'] == job)
            if who:
                rows.append({'server': job, 'accounts': who, 'menu': [n for n in who if _accounts[n]['menu']],
                             'biome': s['biome'], 'since': s['since'], 'merchants': dict(s['merchants'])})
        return rows


def _leave(name, a, why, out):
    if a['job']:
        if not a['quiet']:
            out.append(('left', name, a['job'], why))
        a['job'], a['menu'] = None, False


def _line(name, a, line, out):
    def emit(kind, data):
        if not a['quiet']:
            out.append((kind, name, a['job'], data))
            if kind in ('biome', 'merchant'):
                _bump(kind, data)

    t = game.time_from_line(line) or time.time()
    s = _servers.get(a['job'])
    m = _ASSET.search(line)
    who = MERCHANTS.get(m.group(1)) if m else None
    if who and s and t - s['merchants'].get(who, -1e18) >= MERCHANT_S:
        s['merchants'][who] = t
        emit('merchant', who)
    if game.RPC_MARKER in line:
        if game.aura_from_line(line) is not None:
            a['menu'] = False
        elif 'In Main Menu' in line:
            a['menu'] = True
        biome = game.biome_from_line(line)
        if biome and s and biome.upper() != s['biome']:
            s['biome'], s['since'] = biome.upper(), t
            emit('biome', s['biome'])
        return
    m = _JOB.search(line)
    if m:
        a['pending'] = m.group(1).lower()
    elif game.GAME_OUTPUT in line:
        return
    elif any(k in line for k in game.LOST):
        _leave(name, a, game._lost_reason(line), out)
    elif any(k in line for k in game.JOINED) and a['pending'] and a['pending'] != a['job']:
        _leave(name, a, 'moved server', out)
        a['job'] = a['pending']
        _servers.setdefault(a['job'], {'biome': None, 'since': t, 'merchants': {}})
        emit('joined', None)


def poll(logs, on_event, began=0.0):
    """One pass over every account's log. Logs made before `began` are read silently."""
    out = []
    with _lock:
        for name in [n for n in _accounts if n not in logs]:
            _leave(name, _accounts.pop(name), 'no longer watched', out)
        for name, where in list(logs.items()):
            path = game.newest_log(where) if os.path.isdir(where) else where
            a = _accounts.setdefault(name, {'path': None, 'pos': 0, 'tail': b'', 'quiet': False,
                                            'job': None, 'pending': None, 'menu': False})
            if not path or not os.path.exists(path):
                continue
            if path != a['path']:
                _leave(name, a, 'the client started again', out)
                a.update(path=path, pos=0, tail=b'', pending=None, quiet=game._stat(path, 'st_ctime') < began)
            try:
                size = os.path.getsize(path)
                if size < a['pos']:
                    a['pos'], a['tail'] = 0, b''
                if size == a['pos']:
                    a['quiet'] = False
                    continue
                with open(path, 'rb') as f:
                    f.seek(a['pos'])
                    data = f.read()
                    a['pos'] = f.tell()
            except OSError:
                continue
            lines = (a['tail'] + data).split(b'\n')        # bytes: a character cut between reads stays whole
            a['tail'] = lines.pop()
            for line in lines:
                _line(name, a, line.decode('utf-8', 'replace'), out)
            a['quiet'] = False
    for ev in out:
        on_event(*ev)


def watch(logs, halt, on_event, every=1.0):
    """Thread body. logs = {account: log file or log folder}, may change while running.
    on_event(kind, account, server, data): 'joined', 'left' (data = why), 'biome', 'merchant' (data = name)."""
    stop = getattr(halt, 'is_set', halt)
    began = time.time()
    while not stop():
        poll(logs, on_event, began)
        time.sleep(every)
