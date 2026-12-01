import sys

if len(sys.argv) > 3 and sys.argv[1] == '--webui-window':      # window process: skip the app's imports
    from webui import window
    window.main(sys.argv[2], int(sys.argv[3]))
else:
    import app
    app.main()
