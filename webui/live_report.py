def live(app):
    return {'report': getattr(app, 'report', None) or {'state': '', 'text': ''}}
