"""The web UI's native window (pywebview + WebView2), run as its own process:
pythonw -m webui.window <url> <app pid>   or   MMacro.exe --webui-window <url> <app pid>.
Exits 3 when WebView2 is missing so the app falls back to its tk window."""
import ctypes
import json
import os
import sys
import threading
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BG = '#141415'


def _post(url, body):
    u = urllib.parse.urlsplit(url)
    token = urllib.parse.parse_qs(u.query)['t'][0]
    req = urllib.request.Request('%s://%s/api/do' % (u.scheme, u.netloc), json.dumps(body).encode(),
                                 {'Content-Type': 'application/json', 'X-Token': token})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)


class Api:
    """window.pywebview.api for the page."""

    def __init__(self, pid):
        self.pid = pid

    def lend_focus(self):
        """Let the app's dialogs come to the front after a click."""
        ctypes.windll.user32.AllowSetForegroundWindow(self.pid)
        return True


def _when_app_dies(pid, window):
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x00100000, False, pid)           # SYNCHRONIZE
    if h:
        k.WaitForSingleObject(h, 0xFFFFFFFF)
    try:
        window.destroy()
    finally:
        threading.Timer(3, lambda: os._exit(0)).start()


def main(url, pid):
    import webview
    from webview.platforms import winforms
    if winforms.renderer != 'edgechromium':
        sys.stderr.write('WebView2 runtime not found (renderer=%s)\n' % winforms.renderer)
        sys.exit(3)
    at = os.environ.get('MMACRO_WEBUI_AT', '')          # "x,y" to place the window on another monitor
    x, y = (int(v) for v in at.split(',')) if at else (None, None)
    window = webview.create_window('MMacro', url, js_api=Api(pid), width=1140, height=760, x=x, y=y,
                                   min_size=(900, 560), background_color=BG)

    def closing():
        try:
            return _post(url, {'action': 'close'}).get('result') != 'stopping'     # False keeps it open
        except Exception:
            return True                                 # app already gone

    def shown():
        try:
            hwnd = window.native.Handle.ToInt32()
            on = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), 4)   # dark title bar
        except Exception:
            pass

    window.events.closing += closing
    window.events.shown += shown
    threading.Thread(target=_when_app_dies, args=(pid, window), daemon=True).start()
    icon = os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(HERE)), 'icon.ico')
    webview.start(gui='edgechromium', icon=icon if os.path.isfile(icon) else None, private_mode=True)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]))
