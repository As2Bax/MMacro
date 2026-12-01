"""Buttons for the Macro, core and Accounts pages. Run on the Tk thread."""
import threading

from webui.settings import CTRL, mod

COOKIE_MAX = 8192


def clip_keys_capture(app, args):
    """Tk key box: the next key pressed becomes the clip key."""
    if app.running:  # skip our own keys
        raise ValueError('Stop the macro first, then set the clip key')
    app._set_clip_keys()
    return 'press it now'


def _alt(app, args):
    uid = args.get('user_id')
    if isinstance(uid, str):
        for a in app.alts:
            if str(a.get('user_id')) == uid:
                return a
    raise ValueError('no such alt')


def _job(app):
    return app.__dict__.setdefault('_web_add', {'id': 0, 'busy': False, 'error': ''})


def add_alt(app, args):
    """Add an account from a cookie. The cookie is never logged or returned."""
    cookie = args.get('cookie')
    if not isinstance(cookie, str) or not cookie.strip():
        raise ValueError('paste the cookie first')
    if len(cookie) > COOKIE_MAX:
        raise ValueError('that is too long for a cookie')
    m, job = mod(app), _job(app)
    if job['busy']:
        raise ValueError('still adding the last one')
    job.update(id=job['id'] + 1, busy=True, error='')

    def done(got):
        job['busy'] = False
        if isinstance(got, Exception):
            job['error'] = str(got) if isinstance(got, (OSError, ValueError)) else 'could not add it (%s)' % type(got).__name__
            return
        app._reload_alts()
        app.notice('Added %s' % got.get('name'), m.GOOD)

    def run():
        try:
            got = m.multi_accounts.add(cookie)
        except Exception as e:
            got = e
        app._set(call=lambda: done(got))
    threading.Thread(target=run, daemon=True).start()
    return {'id': job['id']}


def alt_on(app, args):
    a = _alt(app, args)
    if not isinstance(args.get('on'), bool):
        raise ValueError('on is true or false')
    app._alt_on(a, args['on'])
    app._reload_alts()
    return args['on']


def remove_alt(app, args):
    """Remove an account."""
    mod(app).multi_accounts.remove(_alt(app, args).get('user_id'))
    app._reload_alts()
    return True


def alt_up(app, args):
    """Move an account one place earlier in start order."""
    a = _alt(app, args)
    i = app.alts.index(a)
    if i:
        order = list(app.alts)
        order[i - 1], order[i] = order[i], order[i - 1]
        mod(app).multi_accounts.save(order)
        app._reload_alts()
    return i > 0


def alt_link(app, args):
    """Alt's own server link. Empty = the main's server. Never sent back to the page."""
    m, a, link = mod(app), _alt(app, args), args.get('link')
    if not isinstance(link, str) or len(link) > 600 or CTRL.search(link):
        raise ValueError('needs a link up to 600 characters')
    link = m.game.tidy_link(link)
    if link and not m.game.deeplink(link):
        raise ValueError('not a Roblox game or private server link')
    a['link'] = link
    m.multi_accounts.save(app.alts)
    app._reload_alts()
    return bool(link)


def import_alts(app, args):
    app._import_alts()  # runs on its own thread
    return 'started'


def tile_alts(app, args):
    app._tile_alts()
    return bool(app._alt_pids())


def merchant_fix(app, args):
    on = args.get('on')
    if not isinstance(on, bool):
        raise ValueError('needs true or false')
    try:
        return app._merchant_fix(on)
    except OSError as e:
        raise ValueError('Merchant fix not changed: %s' % e)


ACTIONS = {
    'clip_keys_capture': clip_keys_capture,
    'add_alt': add_alt,
    'alt_on': alt_on,
    'remove_alt': remove_alt,
    'alt_up': alt_up,
    'alt_link': alt_link,
    'import_alts': import_alts,
    'tile_alts': tile_alts,
    'merchant_fix': merchant_fix,
}
