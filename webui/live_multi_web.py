"""Accounts page data for multi_web, read every second on the Tk thread."""
from webui.actions_multi_web import job


def live(app):
    j = job(app)
    return {'web_job': {'busy': j['busy'], 'what': j['what'], 'lines': list(j['lines'])},
            'web_alts': [[str(a.get('user_id')), a.get('name') or str(a.get('user_id'))] for a in app.alts if a.get('cookie')]}
