"""Accounts page buttons for multi_launch. Each runs on the Tk thread with (app, args)."""
from webui.actions_macro import _alt
from webui.settings import mod


def _save(app):
    mod(app).multi_accounts.save(app.alts)
    app._reload_alts()


def priority(app, args):
    a, v = _alt(app, args), args.get('value')
    if not isinstance(v, int) or isinstance(v, bool) or not -3 <= v <= 3:
        raise ValueError('priority is a whole number from -3 to 3')
    a['priority'] = v
    _save(app)
    return v


def last_once(app, args):
    a = _alt(app, args)
    a['last_once'] = not a.get('last_once')
    _save(app)
    return a['last_once']


def clear_flags(app, args):
    a = _alt(app, args)
    a.pop('bad', None), a.pop('cap', None)
    mod(app).multi_accounts.STREAK.pop(str(a.get('user_id')), None)
    _save(app)
    return True


def pause(app, args):
    if not isinstance(args.get('on'), bool):
        raise ValueError('on is true or false')
    mod(app).multi_accounts.set_paused(args['on'])
    return args['on']


def close_all(app, args):
    return mod(app).multi_launch.close_all()


def orphans(app, args):
    return mod(app).multi_launch.kill_orphans()


ACTIONS = {'launch_priority': priority, 'launch_last_once': last_once, 'launch_clear_flags': clear_flags,
           'launch_pause': pause, 'launch_close_all': close_all, 'launch_orphans': orphans}
