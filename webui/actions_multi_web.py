"""Accounts page buttons for multi_web. Each runs on the Tk thread with (app, args)."""
import threading

import multi_accounts
import multi_web as mw
from webui import settings

TEXT_MAX = 4000
PRICE_MAX = 10000


def job(app):
    return app.__dict__.setdefault('_web_job', {'busy': False, 'what': '', 'lines': []})


def keep(app, accounts):
    """Tk thread: rotated cookies and new links (only where there was none) go into the saved alts."""
    new = {str(a.get('user_id')): a for a in accounts}
    changed = False
    for a in app.alts:
        n = new.get(str(a.get('user_id')))
        if n and n.get('cookie') and n['cookie'] != a.get('cookie'):
            a['cookie'] = n['cookie']
            changed = True
        if n and n.get('link') and not a.get('link'):
            a['link'] = n['link']
            changed = True
    if changed:
        multi_accounts.save(app.alts)
    app._reload_alts()


def _start(app, what, work, need_alts=True):
    """work(accounts, say) on its own thread with copies of the alts; one run at a time."""
    j = job(app)
    if j['busy']:
        raise ValueError('still busy with %s' % j['what'])
    accounts = [dict(a) for a in app.alts if a.get('cookie')]
    if need_alts and not accounts:
        raise ValueError('add an account first')
    j.update(busy=True, what=what, lines=[])

    def say(line):
        j['lines'] = (j['lines'] + [line])[-80:]

    def run():
        try:
            work(accounts, say)
        except Exception as e:      # Roblox answers never carry the cookie
            say('Stopped: %s' % (e if isinstance(e, (OSError, ValueError)) else type(e).__name__))

        def done():
            j['busy'] = False
            keep(app, accounts)
        app._set(call=done)
    threading.Thread(target=run, daemon=True).start()
    return what


def _closed(code):
    if code == 3:
        return 'The browser window needs Microsoft Edge WebView2. Paste the cookie with Add instead'
    return 'The window closed before Roblox signed you in' if code == 0 else 'The window did not open (code %s). Paste the cookie with Add instead' % code


def login(app, args):
    """Roblox's own sign-in page; the user signs in there. Nothing typed is read or kept."""
    def work(accounts, say):
        got = []
        code = mw.browser({'url': mw.LOGIN, 'title': 'Sign in to Roblox'}, got.append)
        if not got:
            say(_closed(code))
            return
        say('Added %s' % multi_accounts.add(got[0])['name'])
    return _start(app, 'sign-in', work, need_alts=False)


def open_browser(app, args):
    uid = args.get('user_id')
    acct = next((dict(a) for a in app.alts if isinstance(uid, str) and str(a.get('user_id')) == uid and a.get('cookie')), None)
    if not acct:
        raise ValueError('no such alt')
    m = settings.mod(app)

    def rotated(cookie):            # only a sign-in that is still this alt
        try:
            same = multi_accounts.whoami(cookie)[0] == uid
        except (OSError, ValueError):
            same = False
        if same:
            acct['cookie'] = cookie
            app._set(call=lambda: keep(app, [{'user_id': uid, 'cookie': cookie}]))

    def run():
        code = mw.browser({'url': mw.HOME, 'title': 'Roblox - %s' % acct['name'], 'cookie': acct['cookie']}, rotated)
        if code:
            app._set(call=lambda: app.notice(_closed(code), m.BAD, 5000))
    threading.Thread(target=run, daemon=True).start()
    return acct['name']


def block(app, args):
    text, unblock = args.get('names'), args.get('unblock')
    if not isinstance(text, str) or len(text) > TEXT_MAX or not isinstance(unblock, bool):
        raise ValueError('needs a list of players')
    names = mw.parse_names(text)
    if not names:
        raise ValueError('type some usernames or user ids first')
    return _start(app, 'unblocking' if unblock else 'blocking', lambda acc, say: mw.block_all(acc, names, unblock, say))


def links(app, args):
    """Finds each alt's own private server. Makes one only with create=True and the price the page showed."""
    create, price = args.get('create'), args.get('price')
    if create is True:
        if not isinstance(price, int) or isinstance(price, bool) or not 0 <= price <= PRICE_MAX:
            raise ValueError('price is a whole number of Robux')
    else:
        price = None
    return _start(app, 'private servers', lambda acc, say: mw.grab_links(acc, price, say))


ACTIONS = {'web_login': login, 'web_browser': open_browser, 'web_block': block, 'web_links': links}
