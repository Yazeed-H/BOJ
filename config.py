"""Replace get_baseline() with validated Japan calibration from Member 4.

In particular, do NOT treat the temporary values as observed BOJ data.
"""
from model import make_demo_baseline

BASELINE_LABEL = 'Demo baseline — awaiting Japan calibration'
BASELINE_PERIOD = 'Not yet calibrated'


def get_baseline():
    return make_demo_baseline()
