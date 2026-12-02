import sys


def _splash_off():
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass


if len(sys.argv) > 3 and sys.argv[1] == '--webui-window':      # window process: keep the app's imports out of it
    _splash_off()
    from webui import window
    window.main(sys.argv[2], int(sys.argv[3]))
elif len(sys.argv) > 1 and sys.argv[1] == '--web-browser':     # an alt's Roblox sign-in window
    _splash_off()
    import multi_web
    multi_web.browser_main()
else:
    import ctypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    _run = k.CreateMutexW(None, False, r'Local\MMacroRun')      # held until exit: a second copy stops here
    if ctypes.get_last_error() == 183:
        _splash_off()
        u = ctypes.windll.user32
        w = u.FindWindowW(None, 'MMacro')
        if w:
            u.ShowWindow(w, 9)
            u.SetForegroundWindow(w)
        sys.exit(0)
    import app
    app.main()
