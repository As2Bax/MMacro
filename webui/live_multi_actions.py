"""Accounts page data, read every second."""
import multi_actions as ma


def live(app):
    return {'act_paused': ma.PAUSED, 'act_last': dict(ma.LAST), 'act_pick': dict(ma.PICK), 'act_presets': sorted(ma.presets())}
