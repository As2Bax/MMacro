"""Credits page data."""
import base64
import os

from webui.settings import mod

PEOPLE = (('axolotl.png', 'Manas', 'Solo developer and creator of MMacro'),
          ('coteab.png', '@criticize.', 'Fishing logic from Coteab',
           'took like 2% but he wants to aurafarm so hes on here now ig'))


def _picture(m, name):
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(m.__file__)), name), 'rb') as f:
            return 'data:image/png;base64,' + base64.b64encode(f.read()).decode()
    except OSError:
        return None  # tk card also drops the picture


def credits(app, args):
    m = mod(app)
    return {
        'people': [{'name': name, 'picture': _picture(m, pfp), 'lines': list(what),
                    'link': m.INVITE.split('//')[-1] if name == 'Manas' else None}
                   for pfp, name, *what in PEOPLE],
        'testers': list(m.TESTERS),
    }


ACTIONS = {'credits': credits}
