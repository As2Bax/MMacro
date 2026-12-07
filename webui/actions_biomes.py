"""Stats page: pick the run stats view, as the tk view buttons (App.pick_stats) do."""
import re

from webui.live_biomes import run_stats
from webui.settings import mod

DAY = re.compile(r'\d{4}-\d{2}-\d{2}')


def stats_view(app, args):
    st = mod(app).stats
    view = args.get('view')
    if view not in st.VIEWS:
        raise ValueError('not a stats view')
    if view != 'Custom':
        app.pick_stats(view)
        return run_stats(app)
    a, b = args.get('from'), args.get('to')
    span = st.custom_span(a, b) if isinstance(a, str) and isinstance(b, str) and DAY.fullmatch(a) and DAY.fullmatch(b) else None
    if span is None:
        raise ValueError('Dates are YYYY-MM-DD, with To on or after From.')
    app.stats_custom = span                 # pick_stats('Custom') would ask with tk boxes
    app.stats_view = view
    mod(app).note('stats', 'stats_view view="%s"' % view)
    app.show_stats()
    return run_stats(app)


ACTIONS = {'stats_view': stats_view}
