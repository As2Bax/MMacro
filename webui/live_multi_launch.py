"""Accounts page data for multi_launch, read every second on the Tk thread."""
from webui.settings import mod


def _state(a, run, main=None):
    if main and str(a.get('user_id')) == main:
        return 'Your main account: not started as an alt'
    if run:
        return ('Joining' if not run.get('in', True) else 'In the main menu' if run.get('menu')
                else 'In game' if run.get('play') else 'In the server')
    if a.get('bad'):
        return 'Flagged: bad sign-in'
    if a.get('cap'):
        return 'Flagged: may need a captcha'
    return 'Waiting' if a.get('on', True) else 'Off'


def live(app):
    m = mod(app)
    ma = m.multi_accounts
    cfg = m.game.load_settings()
    rows = [{'id': str(a.get('user_id')), 'name': a.get('name', ''), 'priority': ma.prio(a),
             'last': bool(a.get('last_once')), 'flag': bool(a.get('bad') or a.get('cap')),
             'state': _state(a, ma.RUN.get(str(a.get('user_id'))), ma.MAIN['uid']),
             'streak': ma.STREAK.get(str(a.get('user_id')), 0), 'window': 2 if a.get('window') == 2 else 1,
             'main': bool(a.get('main')) or str(a.get('user_id')) == ma.MAIN['uid']} for a in ma.order(list(app.alts))]
    left = m.multi_launch.close_in() if app.multi_live() else None
    return {'launch_rows': rows, 'launch_paused': ma.PAUSED, 'launch_close_in': None if left is None else max(0, int(left)),
            'windows': all(cfg.get(k) is True for k in ('bg_on', 'bg_second_on', 'bg_second_multi'))}
