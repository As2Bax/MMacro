"""Accounts page data for multi_sol, read every second on the Tk thread."""
import time


def live(app):
    import multi_fish
    import multi_sol
    now, names = time.monotonic(), multi_sol._names(app)
    nxt = {}
    for (uid, item), at in list(multi_sol.DUE.items()):
        nxt.setdefault(names.get(uid, uid), []).append('%s in %dm' % (item.title(), max(0, at - now) // 60))
    return {'sol_items': multi_sol.SAID['items'], 'sol_chat': multi_sol.SAID['chat'], 'sol_fish': multi_fish.SAID['fish'],
            'sol_due': '   '.join('%s: %s' % (n, ', '.join(v)) for n, v in sorted(nxt.items()))}
