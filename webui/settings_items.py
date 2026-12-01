"""Items page keys saved outside the tk vars: Memory Match rewards to skip."""
import os

from webui.settings import _names, mod


_skip = {'key': None, 'v': []}


def _skip_get(app):
    """Re-read only when the settings file changes (this runs every poll)."""
    game = mod(app).game
    try:
        st = os.stat(game.CONFIG_FILE)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        key = None
    if key != _skip['key']:
        _skip['key'], _skip['v'] = key, sorted(game.load_settings().get('memory_skip') or [])
    return _skip['v']


def _skip_set(app, v):
    m = mod(app)
    _names(v, set(m.memmatch.rewards()))
    m.game.save_settings({'memory_skip': sorted(v)})     # same format as the tk picker


EXTRA = {
    'memory_skip': dict(kind='list', get=_skip_get, set=_skip_set, items=lambda app: mod(app).memmatch.rewards()),
    'quest_dismiss': dict(kind='bool'),
    'chalice_on': dict(kind='bool'),
    'chalice_biomes': dict(kind='multi', attr='chalice_pick',
                           choices=lambda app: [(b, mod(app).pretty(b)) for b in app.chalice_pick]),
}
