"""Accounts page buttons. Each takes (app, args)."""
import multi_hooks
from webui import settings


def test(app, args):
    """Send a test post to one webhook, by its list number or key."""
    m = settings.mod(app)
    if 'index' in args:
        hooks = settings.get(app, 'multi_hooks') or []
        i = args['index']
        if not isinstance(i, int) or not 0 <= i < len(hooks):
            raise ValueError('no such webhook')
        url = hooks[i].get('url')
    elif args.get('key') in ('multi_hook_merchant', 'multi_hook_sinister', 'multi_hook_players', 'multi_hook_report'):
        url = settings.get(app, args['key'])
    else:
        raise ValueError('no such webhook')
    url = multi_hooks.clean(url)
    if not url:
        raise ValueError('add the webhook link first')
    multi_hooks._post(app, url, 'Test from MMacro', 'Your webhook works', m.EMBED_GOOD, 'Accounts')
    return True


def report(app, args):
    if not multi_hooks.send_report(app):
        raise ValueError('add a report webhook or your Discord webhook first')
    return True


ACTIONS = {'hooks_test': test, 'hooks_report': report}
