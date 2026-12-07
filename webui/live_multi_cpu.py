"""Accounts page data for multi_cpu, read every second on the Tk thread."""
import multi_cpu


def live(app):
    return {'cpu_status': multi_cpu.STATE['status']}
