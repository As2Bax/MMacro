"""Accounts page data, read every second."""
import multi_cpu


def live(app):
    return {'cpu_status': multi_cpu.STATE['status']}
