"""Screen reads put right: each read word that is a known word's look-alike ('Roiny' -> 'Rainy', 'Purchose' ->
'Purchase'), two known words read as one ('RoinyBreokthrough' -> 'Rainy Breakthrough'), and long words with the
last letter cut off ('ENTROP'). Short words, plurals and words with digits or symbols are left as read."""
import functools
import re
import sys

import game

UI = ('Purchase', 'Confirm', 'Sell', 'All', 'Claim', 'Rewards', 'Accept', 'Dismiss', 'Offer', 'required', 'Inventory',
      'Quests', 'Quest', 'Collection', 'Exit', 'Open', 'Shop', 'Buy', 'Amount', 'Search', 'Equip', 'Unequip', 'Close',
      'Auto', 'Craft', 'Cauldron', 'Biome', 'Selector', 'Fishing', 'Catch', 'Daily', 'Skip', 'Click', 'Leave',
      'Teleport', 'Merchant', 'Lucky', 'Points', 'Aura', 'Storage', 'Items', 'Potions', 'Hour', 'Glass', 'Essence',
      'Bottle', 'Eternal', 'Feather', 'Grail', 'Resonance', 'Breakthrough', 'Delivery', 'Player', 'Hunt', 'Meditation',
      'Fisher', 'Angler', 'Hunter', 'Legendary', 'Uncommon', 'Common', 'Rare', 'Epic', 'Mythic', 'Exotic', 'Divine')
LONG = 6                    # cut-off fixes only for reads this long
SHORT = 5                   # look-alike swaps only for words this long (Roman numerals aside)

_vocab = None               # fold -> word, None for a fold two different words share


def _words():
    """Every name MMacro knows, as single words."""
    import chalice, clipper, crafter, merchant, potions, questboard, selector, stats
    names = [*UI, *merchant.KNOWN_ITEMS, *potions.POTIONS, *crafter.CRAFTABLE, *questboard.NAME_WORDS,
             *stats.MERCHANTS, *stats.ITEMS, *questboard.NPCS.values(), *selector.DRIVES, *selector.DRIVES.values(), *chalice.BOOST,
             *(v[0] for v in chalice.BOOST.values())]
    try:
        names += list(clipper.names())
    except Exception:
        pass
    app = sys.modules.get('app')
    names += list(getattr(app, 'BIOME_COLOURS', ()))
    return [w for n in names for w in re.split(r"[^A-Za-z']+", str(n)) if len(w) >= 2]


def vocab():
    # ponytail: built once per run; an aura added by the live list mid-run waits for the next start
    global _vocab
    if _vocab is None:
        out = {}
        for w in _words():
            f = game.fold(w)
            if not f:
                continue
            old = out.get(f, w)
            if old is None or old.lower() != w.lower():
                out[f] = None
            else:                                   # same word in two cases: keep the non-capitals one
                out[f] = old if w.isupper() else w
        _vocab = out
    return _vocab


def _style(read, word):
    """The known word in the read word's case: SELL stays shouty, sell stays small."""
    if read.isupper() and len(read) > 1:
        return word.upper()
    if read.islower():
        return word.lower()
    if read[:1].isupper() and (word.islower() or word.isupper() and len(word) > 3):
        return word[:1].upper() + word[1:].lower() if word.isupper() else word[:1].upper() + word[1:]
    return word


@functools.lru_cache(maxsize=4096)
def word(w):
    """One read word put right, or as read."""
    core = w.strip('.,!?:;"()[]')
    if len(core) < 2 or not re.fullmatch(r"[A-Za-z']+", core):    # digits, Shift+S, -ON: as read
        return w
    v, f = vocab(), game.fold(core)
    fix = v.get(f)
    if fix and len(f) < SHORT and not re.fullmatch('[IVX]+', fix):   # an/on, Last/Lost: too short to tell
        fix = None
    if not fix and len(f) >= 6:                                 # two known words run together
        for i in range(3, len(f) - 2):
            a, b = v.get(f[:i]), v.get(f[i:])
            if a and b:
                fix = a + ' ' + b
                break
    if not fix and len(f) >= LONG:                              # last letter cut off: ENTROP, cauldro
        ends = {v[k] for k in v if v[k] and len(k) == len(f) + 1 and k.startswith(f)}
        fix = ends.pop() if len(ends) == 1 else None
    if not fix or fix.lower() == core.lower():
        return w
    return w.replace(core, _style(core, fix), 1)


def fix(text):
    """A read line with every word put right."""
    if not text:
        return text
    try:
        return ' '.join(word(w) for w in text.split(' '))
    except Exception:                       # a bad word list must never stop a read
        return text


if __name__ == '__main__':
    assert fix('Roiny Breokthrough') == 'Rainy Breakthrough', fix('Roiny Breokthrough')
    assert fix('RoinyBreokthrough') == 'Rainy Breakthrough', fix('RoinyBreokthrough')
    assert fix('Confirm Purchose') == 'Confirm Purchase'
    assert fix('SELL ALL') == 'SELL ALL' and fix('Ployer Hunt #1') == 'Player Hunt #1'
    assert fix('x1 Hour Gloss required Offer') == 'x1 Hour Glass required Offer'
    assert fix('1 in 1,000,000') == '1 in 1,000,000' and fix('Sells for 1,250') == 'Sells for 1,250'
    assert fix('Inventory [12 / 40]') == 'Inventory [12 / 40]'
    assert fix('Heovenly Potion') == 'Heavenly Potion' and fix('Breakthroug') == 'Breakthrough'
    assert fix('Fortune Spoid Il') == 'Fortune Spoid II', fix('Fortune Spoid Il')
    assert fix('ENTROP') == 'ENTROPY' and fix('DoilyRewords') == 'Daily Rewards'
    for w in ('Forest', 'Portal', 'an', 'Last', 'The', 'Your', 'Merchants', 'biomes', 'crafts', 'Shift+S', '-ON',
              '[xi]', 'obtainable', '/hour'):
        assert fix(w) == w, (w, fix(w))
    for w in ('Lucky', 'the', 'and', 'to', 'of', 'Click to skip.'):
        assert game.fold(fix(w)) == game.fold(w), w
    print('ok autocorrect, %d known words' % len(vocab()))
