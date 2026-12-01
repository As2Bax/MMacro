"""Stats page data. Files are re-read only when they change."""
import os
import time

from webui.settings import mod

_files = {}


def _cached(path, read):
    try:
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        key = None
    got = _files.get(path)
    if got is None or got[0] != key:
        got = _files[path] = (key, read())
    return got[1]


def _day(ts):
    return time.strftime('%Y-%m-%d', time.localtime(ts))


def run_stats(app):
    st = mod(app).stats
    now = time.monotonic()
    view = app.stats_view
    records = _cached(st.HISTORY, lambda: st.load(st.HISTORY))
    if view == 'Last run':
        label = 'Last run' + (' (running)' if app.running and app.stats else '')
        last = st.last_run(records)
        d = app.stats.summary(now) if app.stats else st.total(last, 0, float('inf')) if last else None
    else:
        since, until = st.span(view, custom=app.stats_custom)
        records = records + ([app.stats.pending(now)] if app.stats else [])
        label = view if view != 'Custom' else '%s to %s' % (_day(since), _day(until - 1))
        d = st.total(records, since, until)
    custom = app.stats_custom
    out = {'view': view, 'views': list(st.VIEWS), 'label': label,
           'from': _day(custom[0]) if custom else '', 'to': _day(custom[1] - 1) if custom else '',
           'tiles': [], 'sections': []}
    if d is not None:
        tiles, sections = st.layout(d)
        out['tiles'] = [list(t) for t in tiles]
        out['sections'] = [[title, [list(r) for r in rows], wide] for title, rows, wide in sections]
    out['empty'] = d is None
    return out


def biome_counts(app):
    m = mod(app)
    seen = {}
    for _, name in _cached(m.game.HISTORY_FILE, app.history):
        seen[name] = seen.get(name, 0) + 1
    top = max(seen.values()) if seen else 1
    colour = lambda n: m.hexcolour(m.BIOME_COLOURS[n])
    return {
        'total': sum(seen.values()),
        'seen': [{'name': m.pretty(n), 'colour': colour(n), 'n': c, 'f': c / top}
                 for n, c in sorted(seen.items(), key=lambda kv: -kv[1])],
        'unseen': [{'name': m.pretty(n), 'colour': colour(n)}
                   for n in m.BIOME_COLOURS if n not in seen and n not in m.HALLOWEEN],
    }


def live(app):
    return {'stats': run_stats(app), 'biome_counts': biome_counts(app)}
