"""Accounts page data for multi_admin, read every second on the Tk thread."""
import time

import multi_admin as A
from webui.settings import mod


def live(app):
    m = mod(app)
    if not app.multi_on.get():
        return {'admin_rows': None, 'admin_backups': []}
    where = {n: r for r in m.multi_scope.servers() for n in r['accounts']}
    afk = getattr(m.multi_tools, 'AFK_LAST', {})
    now, rows = time.time(), []
    for a in app.alts:
        uid = str(a.get('user_id'))
        run, r, s = m.multi_accounts.RUN.get(uid), A.of(uid), where.get(a.get('name')) or {}
        joined = A.JOINED.get(uid)
        merch = max((s.get('merchants') or {}).items(), key=lambda x: x[1], default=None)
        rows.append({'id': uid, 'name': a.get('name', ''), 'on': bool(a.get('on', True)), 'running': run is not None,
                     'in': bool(run and run.get('in')), 'hidden': uid in A.HIDDEN, 'bad': A.flag(a, 'bad'),
                     'exempt': bool(r.get('exempt')), 'group': r.get('group', ''), 'note': r.get('note', ''),
                     'ping': ' '.join(r.get('ping', [])), 'link': bool(a.get('link')),
                     'biome': m.pretty(s['biome']) if s.get('biome') else '',
                     'launched': r.get('launched') or 0, 'active': now if run and run.get('in') else r.get('active') or 0,
                     'ingame': int(now - joined[1]) if run and run.get('in') and joined and joined[0] == run['at'] else 0,
                     'merchant': ['Sinister S.' if merch[0] == 'Boss' else merch[0], merch[1]] if merch else None,
                     'afk': afk.get(run['pid']) if run else None})
    return {'admin_rows': rows, 'admin_backups': A.backups()[:12]}
