"""Import a plain AutoHotkey v1.1 walk script into fishing_paths.json.

Unlike import_fishsol (which understands FishSol's function layout), this reads ANY .ahk
whose walking is plain lines of:
    Send, {w Down}
    Sleep, 1200
    Send, {w Up}
Simultaneous holds (diagonals / jump-strafes) are preserved as raw timed key events, same
format import_fishsol produces. Mouse/camera lines are ignored - the app clicks its own
calibrated points.

Comment markers structure the file (case-insensitive, `=` decoration allowed):

    ; PATH Fish
        The walk to the FISHING SPOT (spawn -> spot). One per file.

    ; PATH Shop
        A walk to a SELL SHOP. The fish are sold at the END of the section's movement -
        or at an optional ; SELL line inside it, in which case the movement after ; SELL
        is the walk back to the fishing spot. With no walk-back, the app resets (respawn)
        after selling and replays the Fish walk. Add more shops with more sections
        (; PATH Shop 2, ; PATH Shop East, ...) - the app can rotate through them
        (multi-path mode).

    ; SELL
        "Sell the fish HERE." Also usable without ; PATH headers: movement before the
        marker walks to the shop, movement after it (optional) walks back.

    ; SHOP ... ; FISH   (continuous, sell first)
        One take that sells on the way to the spot. Movement after ; SHOP walks
        spawn -> shop (the app respawns first, walks it, sells there); movement after
        ; FISH walks shop -> fishing spot, where the fishing then happens:
            ; SHOP / spawn-to-shop moves / ; FISH / shop-to-spot moves

    ; FISH   (continuous, fish first)
        One take that fishes before selling: movement before the marker is the walk to
        the fishing spot; movement after it walks from the SPOT to the shop (the app
        skips its usual pre-sell respawn for such a route) and sells at the end or at a
        ; SELL line:  spawn-walk / ; FISH / shop-walk / ; SELL / walk-back.

        Markers must be the word alone on the line - "; SHOP" is a marker, a plain
        comment like "; shop to fish location" is not.

Sections with other names (or none) fall back to: has a ; SELL marker = sell route,
no marker = the fish walk. No markers at all = the whole file is the fish walk.

Written keys in fishing_paths.json (the previous import's walk keys are dropped, other keys kept):
    walk_to_fish        fish walk; falls back to the first sell route's return leg
    walk_to_sell_fish   first sell route's shop walk (single-path mode keeps working)
    sell_paths          [{"name", "walk_to_sell", "walk_to_fish" | null}, ...]

CLI:  python import_ahk.py path\\to\\walk.ahk
"""
import json
import re
from pathlib import Path

from import_fishsol import _events, _paths_json_file

PATH_KEYS = ("walk_to_fish", "walk_to_fish_steps", "walk_to_sell_fish", "walk_to_sell_fish_steps",
             "sell_paths", "sell_from_spot", "continuous_path")

# Markers are the word alone on the line, so "; shop to fish location" is not one.
_SELL_MARK = re.compile(r"^\s*;+\s*=*\s*sell\s*=*\s*$", re.IGNORECASE)
_FISH_MARK = re.compile(r"^\s*;+\s*=*\s*fish\s*=*\s*$", re.IGNORECASE)
_SHOP_MARK = re.compile(r"^\s*;+\s*=*\s*shop\s*=*\s*$", re.IGNORECASE)
_PATH_MARK = re.compile(r"^\s*;+\s*=*\s*path\b[:\s=]*(.*?)\s*=*\s*$", re.IGNORECASE)


def _sections(text: str) -> list[tuple[str, list[str]]]:
    """Split the file into (name, lines) sections at ; PATH markers. Content before the first
    marker is an unnamed section. Comment lines are dropped (so commented-out Send lines don't
    walk the character), except the ; SELL marker, kept for splitting."""
    sections: list[tuple[str, list[str]]] = [("", [])]
    for line in text.splitlines():
        pm = _PATH_MARK.match(line)
        if pm:
            sections.append((pm.group(1).strip(), []))
            continue
        if (line.strip().startswith(";") and not _SELL_MARK.match(line)
                and not _FISH_MARK.match(line) and not _SHOP_MARK.match(line)):
            continue
        sections[-1][1].append(line)
    return [(n, ls) for n, ls in sections if any(s.strip() for s in ls)]


def _split_at(lines: list[str], mark: re.Pattern) -> tuple[list[str], list[str]] | None:
    """(before, after) around the first marker line, or None if the section has none."""
    for i, line in enumerate(lines):
        if mark.match(line):
            return lines[:i], lines[i + 1:]
    return None


def _split_at_sell(lines: list[str]) -> tuple[list[str], list[str]] | None:
    return _split_at(lines, _SELL_MARK)


def parse(text: str) -> dict:
    """Parse .ahk text into {"walk_to_fish": events|None, "sell_paths": [...], "notes": [...]}."""
    notes: list[str] = []
    fish: list[dict] | None = None
    sell_paths: list[dict] = []

    for idx, (name, lines) in enumerate(_sections(text), start=1):
        label = name or f"path {idx}"
        kind = name.strip().lower()
        is_fish = kind.startswith("fish")
        is_shop = kind.startswith("shop") or kind.startswith("sell")

        # ; SHOP ... ; FISH: sell first, then walk to the spot. After ; SHOP = spawn -> shop;
        # after ; FISH = shop -> spot. Moves before ; SHOP = a separate fish walk.
        shsplit = _split_at(lines, _SHOP_MARK)
        if shsplit is not None:
            pre, rest = shsplit
            fsplit = _split_at(rest, _FISH_MARK)
            to_shop_lines, back_lines = fsplit if fsplit is not None else (rest, [])
            to_shop = _events(to_shop_lines)
            back = _events(back_lines)
            pre_ev = _events(pre)
            if pre_ev and fish is None:
                fish = pre_ev
            if to_shop:
                sell_paths.append({"name": name or f"Shop {len(sell_paths) + 1}",
                                   "walk_to_sell": to_shop,
                                   "walk_to_fish": back or None})
            else:
                notes.append(f"'{label}': no movement after its ; SHOP marker - skipped.")
            continue

        # Continuous recording: ; FISH splits spawn->spot from the spot->shop sell route.
        fsplit = _split_at(lines, _FISH_MARK)
        if fsplit is not None:
            pre, post = fsplit
            ev = _events(pre)
            if ev:
                if fish is None:
                    fish = ev
                else:
                    notes.append(f"'{label}': a Fish walk was already found - its spawn walk is skipped.")
            ssplit = _split_at_sell(post)
            before, after = ssplit if ssplit is not None else (post, [])
            to_shop = _events(before)
            back = _events(after)
            if to_shop:
                sell_paths.append({"name": name or f"Shop {len(sell_paths) + 1}",
                                   "walk_to_sell": to_shop,
                                   "walk_to_fish": back or None,
                                   "from_spot": True})
            elif not ev:
                notes.append(f"'{label}': no Send/Sleep movement found - skipped.")
            continue

        split = _split_at_sell(lines)

        if is_fish:
            ev = _events(lines)   # a stray ; SELL here is ignored
            if not ev:
                notes.append(f"'{label}': no Send/Sleep movement found - skipped.")
            elif fish is None:
                fish = ev
            else:
                notes.append(f"'{label}': a Fish walk was already found - section skipped.")
            continue

        if split is None and not is_shop:
            ev = _events(lines)
            if not ev:
                notes.append(f"'{label}': no Send/Sleep movement found - skipped.")
            elif fish is None:
                fish = ev
            else:
                notes.append(f"'{label}': second section without a ; SELL marker - only one "
                             "fish walk is used, section skipped.")
            continue

        # Sell route: a ; PATH Shop section (sells at the end, or at its ; SELL line),
        # or any section containing a ; SELL marker.
        before, after = split if split is not None else (lines, [])
        to_shop = _events(before)
        back = _events(after)
        if not to_shop:
            notes.append(f"'{label}': no movement to walk to the shop - skipped.")
            continue
        sell_paths.append({"name": name or f"Shop {len(sell_paths) + 1}",
                           "walk_to_sell": to_shop,
                           "walk_to_fish": back or None})
    return {"walk_to_fish": fish, "sell_paths": sell_paths, "notes": notes}


def import_file(src: str | Path) -> dict:
    """Parse `src` and merge the result into fishing_paths.json. Returns a summary dict
    matching import_fishsol.import_file: {out, fish_steps, sell_steps, paths, notes}."""
    src = Path(src)
    parsed = parse(src.read_text(encoding="utf-8", errors="replace"))
    fish, sell_paths, notes = parsed["walk_to_fish"], parsed["sell_paths"], parsed["notes"]
    if fish is None and sell_paths and sell_paths[0]["walk_to_fish"]:
        fish = sell_paths[0]["walk_to_fish"]
        notes.append("No fish-walk section; using the first sell route's return leg as the "
                     "walk to the fishing spot.")
    if fish is None and not sell_paths:
        raise ValueError("No walkable movement found (no Send {key Down}/Sleep lines).")

    out = _paths_json_file()
    data: dict = {}
    if out.exists():
        try:
            loaded = json.loads(out.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            pass
    # Drop the previous import's walk keys: a fish-only file over a FishSol import must not keep
    # FishSol's shop walk and continuous flag (the walk would splice the two). Other keys stay.
    data = {k: v for k, v in data.items() if k not in PATH_KEYS}
    if fish is not None:
        data["walk_to_fish"] = fish
    if sell_paths:
        data["walk_to_sell_fish"] = sell_paths[0]["walk_to_sell"]
        data["sell_paths"] = sell_paths
        data["sell_from_spot"] = bool(sell_paths[0].get("from_spot"))
    data["_comment"] = (f"Imported from {src.name} (plain AHK). "
                        f"{len(sell_paths)} sell path(s). Raw timed key events; "
                        "mouse/camera not replayed. Used from the next walk to the spot.")
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _downs(ev):
        return sum(1 for e in (ev or []) if e.get("type") == "key_down")
    return {"out": str(out),
            "fish_steps": _downs(data.get("walk_to_fish")),
            "sell_steps": _downs(sell_paths[0]["walk_to_sell"]) if sell_paths else 0,
            "paths": [p["name"] for p in sell_paths],
            "notes": notes}


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    r = import_file(sys.argv[1])
    print(json.dumps(r, indent=2))
