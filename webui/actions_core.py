"""Buttons every page can use. Run on the Tk thread, return JSON-able data."""
import os

from webui.settings import mod


def pop_up(win):
    """Tk Toplevel for the hidden tk window, shown in front of the web window."""
    if win is None or not win.winfo_exists():
        return
    win.wm_transient('')  # else it follows the hidden master and never shows
    win.deiconify()
    win.lift()
    win.attributes('-topmost', True)
    win.after(400, lambda: win.winfo_exists() and win.attributes('-topmost', False))
    win.focus_force()


def later(app, fn):
    """For anything that may open a dialog: answer the page now, run it next Tk turn."""
    app.root.after(0, fn)
    return 'started'


def start(app, args):
    if not app.running:
        app.start()
    return {'running': app.running}


def stop(app, args):
    if app.running:
        app.stop()
    return {'running': app.running}


def close(app, args):
    """Window close: stops a run, else quits."""
    if app.running:
        app.stop()
        return 'stopping'
    app.root.after(50, app.close)
    return 'quit'


def calibrate(app, args):
    m = mod(app)
    only = {None: None, 'play': m.game.PLAY_POINT, 'contract': m.eden.POINTS}
    if args.get('only') not in only:
        raise ValueError('only is play or contract')
    points = only[args.get('only')]

    def go():
        app.calibrate(points)
        pop_up(app._cal_window)
    return later(app, go)


def open_folder(app, args):
    m = mod(app)
    where = {'logs': m.game.APP_DIR, 'clips': m.clipper.CLIP_DIR}
    if args.get('what') not in where:
        raise ValueError('what is logs or clips')
    os.makedirs(where[args['what']], exist_ok=True)
    os.startfile(where[args['what']])
    return True


def open_link(app, args):
    m = mod(app)
    links = {'invite': m.INVITE, 'releases': m.RELEASE_PAGE}
    if args.get('to') not in links:
        raise ValueError('to is invite or releases')
    m.webbrowser.open(links[args['to']])
    return True


ACTIONS = {
    'start': start,
    'stop': stop,
    'close': close,
    'send_test': lambda app, args: app.send_test(),
    'calibrate': calibrate,
    'open_folder': open_folder,
    'open_link': open_link,
}
