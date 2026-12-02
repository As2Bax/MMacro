"""Accounts page settings, saved in the config file."""

EXTRA = {
    'multi_sol_items': dict(kind='bool', store='cfg', default=False),
    'multi_sol_skip': dict(kind='multi', store='cfg', default=[],
                           choices=lambda app: [(str(a.get('user_id')), a.get('name') or str(a.get('user_id')))
                                                for a in list(app.alts)]),
    'multi_sol_chat': dict(kind='bool', store='cfg', default=False),
}
