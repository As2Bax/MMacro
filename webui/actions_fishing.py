"""Auto fishing page: import the fish and sell paths from .ahk files."""
import os

import fishing_paths


def _part(args):
    part = args.get('part')
    if part not in fishing_paths.PARTS:
        raise ValueError('part must be fish or sell')
    return part


def import_path(app, args):
    path = str(args.get('path') or '').strip().strip('"')
    if not path.lower().endswith('.ahk') or not os.path.isfile(path):
        raise ValueError('Pick an .ahk file')
    return fishing_paths.import_part(path, _part(args))


ACTIONS = {
    'fishing.paths': lambda app, args: fishing_paths.status(),
    'fishing.import_path': import_path,
    'fishing.clear_path': lambda app, args: fishing_paths.clear_part(_part(args)),
}
