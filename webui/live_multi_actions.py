"""Accounts page data for multi_actions, read every second on the Tk thread."""
import multi_actions as ma


def live(app):
    return {'act_paused': ma.PAUSED, 'act_last': dict(ma.LAST), 'act_pick': dict(ma.PICK), 'act_presets': sorted(ma.presets())}
