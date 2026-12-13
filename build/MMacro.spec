"""The GitHub release build: one folder, MMacro.exe next to _internal (app.folder_build() checks it).

    pyinstaller build/MMacro.spec --noconfirm

Run it from the repo root with Python 3.12 and requirements.txt + build/requirements-build.txt.
"""
import glob
import os

# PyInstaller runs this file with the repo root as the working directory (SPECPATH is this folder)
ROOT = os.path.dirname(os.path.abspath(SPECPATH))
NAME = 'MMacro'


def where(path):
    """The _internal folder that matches the repo's: webui/static stays under webui/static (_MEIPASS itself)."""
    parts = os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/').split('/')[:-1]
    return '/'.join(parts) if parts else '.'


# the program files the code opens by name (app.py, clipper.py, eden.py, memmatch.py, points.py, webui/server.py)
DATA = ['auras.json', 'gui_points.json', 'buttons_data.py', 'labels_data.py', 'craftpath.py', 'fishing_paths.py']
DATA += ['*.png', '*.ico', '*.gif']
DATA += glob.glob(os.path.join(ROOT, 'memory_items', '*'))
DATA += glob.glob(os.path.join(ROOT, 'webui', 'static', '**', '*'), recursive=True)
DATA += glob.glob(os.path.join(ROOT, 'LICENSES', '*'))
DATA += [os.path.join(ROOT, 'LICENSE'), os.path.join(ROOT, 'NOTICE')]     # the GPL and the AGPL files ship with the exe

# run.py and webui/server.py start "MMacro.exe --webui-window", bgmode.py "MMacro.exe --bg-host"; multi_web.py
# is Python only. Settings, actions and live pages are imported by name from their page lists.
EXTRA = ['PIL._tkinter_finder']


def imported():
    """Every app module from the repo, as 'pkg.module': Analysis then follows the dynamic 'multi_*' and 'webui.*'."""
    top = glob.glob(os.path.join(ROOT, '[!_]*.py'))                # _private modules aren't imported by name
    pages = glob.glob(os.path.join(ROOT, 'webui', '*.py'))
    mods = [os.path.splitext(os.path.basename(p))[0] for p in top if os.path.basename(p) != '__init__.py']
    mods += ['webui.' + os.path.splitext(os.path.basename(p))[0] for p in pages
             if os.path.basename(p) != '__init__.py']
    return mods + EXTRA


HIDDEN = imported()

a = Analysis(
    [os.path.join(ROOT, 'run.py')],
    pathex=[ROOT],
    binaries=[],
    datas=[(os.path.abspath(p), where(p)) for p in DATA],
    hiddenimports=HIDDEN,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkmacosx', 'pytest', 'setuptools', 'pip'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,              # a windowed app: no console flashes for its helper processes
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(ROOT, 'icon.ico'),
)
