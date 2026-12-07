"""Accounts page data for multi_windows, read every second on the Tk thread."""
import multi_tools
import multi_windows as mw


def live(app):
    runs = mw.multi_accounts.RUN
    names = {str(a.get('user_id')): a.get('name') for a in list(app.alts)}
    late = multi_tools.afk_late([r['pid'] for r in list(runs.values())])
    who = {r['pid']: names.get(uid, uid) for uid, r in list(runs.items())}
    return {
        'win_afk_late': ['%s %d min' % (who.get(p, p), m) for p, m in late],
        'win_multi': mw.MI['say'] or ('working' if mw.multi_accounts._mutex else ''),
        'win_rs_locked': multi_tools.locked(),
        'win_rs_profiles': mw.profiles(),
        'win_heap': mw.heap_now()[1],
    }
