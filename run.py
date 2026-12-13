import os
import sys

if getattr(sys, 'frozen', False) and sys.argv[1:2] != ['--webui-window']:
    # numpy and opencv pull every CPU thread in at import; opening the window isn't in a hurry
    for _name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ.setdefault(_name, '1')


def _splash_off():
    os.environ.setdefault('_PYI_SPLASH_IPC', '0')   # 0 = no picture to close: pyi_splash then stays quiet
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
elif len(sys.argv) > 2 and sys.argv[1] == '--bg-admin':        # Background mode's machine-wide switches, as admin
    _splash_off()
    import bgmode
    sys.exit(bgmode.admin(sys.argv[2] == 'on'))
elif len(sys.argv) > 4 and sys.argv[1] == '--bg-host':         # the window that shows a background session
    _splash_off()
    import bgmode
    sys.exit(bgmode.host_main(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
else:
    import ctypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenMutexW.restype = ctypes.c_void_p
    if '--bg-worker' in sys.argv:
        _splash_off()                                           # started by Windows at sign-in: no picture
        if k.OpenMutexW(0x00100000, False, r'Local\MMacroRun'): # MMacro is open in this session: not a background one
            sys.exit(0)
        _run = None                                             # app.main takes the lock once this is the background
    else:                                                       # copy, so MMacro opened meanwhile is not shut out
        _run = k.CreateMutexW(None, False, r'Local\MMacroRun')  # held for good: a second copy stops here, before loading
    if _run is not None and ctypes.get_last_error() == 183:
        _splash_off()
        u = ctypes.windll.user32
        w = u.FindWindowW(None, 'MMacro')
        if w:
            u.ShowWindow(w, 9)
            u.SetForegroundWindow(w)
        sys.exit(0)
    import app
    app.main()
