"""Accounts page keys for multi_cpu. store=cfg: kept in config.json, no tk var."""
from multi_cpu import DEFAULTS as D


def _alts(app):
    return [(str(a.get('user_id')), a.get('name') or str(a.get('user_id'))) for a in list(app.alts)]


EXTRA = {
    'multi_cpu_on': dict(kind='bool', store='cfg', default=D['multi_cpu_on']),
    'multi_cpu_game_pct': dict(kind='int', store='cfg', default=D['multi_cpu_game_pct'], lo=0, hi=95),
    'multi_cpu_menu_pct': dict(kind='int', store='cfg', default=D['multi_cpu_menu_pct'], lo=0, hi=95),
    'multi_cpu_min_fps': dict(kind='int', store='cfg', default=D['multi_cpu_min_fps'], lo=0, hi=60),
    'multi_cpu_exempt': dict(kind='multi', store='cfg', default=D['multi_cpu_exempt'], choices=_alts),
    'multi_cpu_wait_name': dict(kind='bool', store='cfg', default=D['multi_cpu_wait_name']),
    'multi_cpu_hold_biome': dict(kind='bool', store='cfg', default=D['multi_cpu_hold_biome']),
    'multi_cpu_hold_merchant': dict(kind='bool', store='cfg', default=D['multi_cpu_hold_merchant']),
    'multi_cpu_edge': dict(kind='bool', store='cfg', default=D['multi_cpu_edge']),
}
