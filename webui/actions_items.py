"""Items page: the lookups its pickers need (biome colours, Drive names, hints) and the reward pictures."""
import base64
import io
import os

from webui.settings import mod

_pics = {}


def info(app, args):
    m = mod(app)
    return {
        'colours': {n: m.hexcolour(c) for n, c in m.BIOME_COLOURS.items()},
        'drives': dict(m.selector.DRIVES),
        'quest_hints': dict(m.QUEST_HINTS),
        'luckies': m.CRAFT_LUCKIES,
    }


def rewards(app, args):
    """[{name, label, pic}] for the skip picker; pic is a small PNG data URL cut above the amount."""
    m = mod(app)
    out = []
    for name in m.memmatch.rewards():
        if name not in _pics:
            try:
                img = m.Image.open(m.memmatch.path_of(name)).convert('RGB')
                img = img.crop((0, 0, img.width, int(0.76 * img.height)))
                img.thumbnail((64, 64))
                buf = io.BytesIO()
                img.save(buf, 'PNG')
                _pics[name] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
            except OSError:
                _pics[name] = ''
        out.append({'name': name, 'label': os.path.splitext(name)[0], 'pic': _pics[name]})
    return out


ACTIONS = {'items.info': info, 'items.rewards': rewards}
