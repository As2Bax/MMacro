"""Accounts page keys for multi_sol. store=cfg: kept in config.json."""

EXTRA = {
    'multi_sol_items': dict(kind='bool', store='cfg', default=False),
    'multi_sol_skip': dict(kind='multi', store='cfg', default=[],
                           choices=lambda app: [(str(a.get('user_id')), a.get('name') or str(a.get('user_id')))
                                                for a in list(app.alts)]),
    'multi_sol_chat': dict(kind='bool', store='cfg', default=False),
    'multi_fish': dict(kind='bool', store='cfg', default=False),
    'multi_fish_vip': dict(kind='multi', store='cfg', default=[],
                            choices=lambda app: [(str(a.get('user_id')), a.get('name') or str(a.get('user_id')))
                                                 for a in list(app.alts)]),
}
