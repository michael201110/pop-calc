"""Explore a proposed TS comparator window; this never enables charging.

The pack's NTC beta tolerance and reference points are not published in the
available drawing. The resistance values here are assumptions, not guarantees.
This model cannot establish safe startup, partial power, or hardware integrity.
"""
import itertools
import json
from phase27_battery_ts import resistance


def corners(temp_c, beta_values=(3380,)):
    """BQ TS source, comparator input currents and 1% divider corner sweep."""
    for bias, r25, top, bottom, ia, ib, beta in itertools.product(
        (72e-6, 78e-6), (9900, 10100), (3.267e6, 3.333e6),
        (990000, 1010000), (-25e-9, 25e-9), (-15e-9, 15e-9), beta_values
    ):
        ntc = resistance(temp_c, r25, beta)
        k = bottom / (top + bottom)
        # Positive input currents are defined as currents into the device.
        ts = (bias - ia - k * ib) / (1 / ntc + 1 / (top + bottom))
        comp_b = k * ts - ib * top * bottom / (top + bottom)
        yield ts, comp_b


def result():
    temperatures = {}
    for t in (0, 5, 25, 40, 45):
        rows = list(corners(t))
        temperatures[str(t)] = {
            'ts_min_V': min(x[0] for x in rows),
            'ts_max_V': max(x[0] for x in rows),
            'inb_min_V': min(x[1] for x in rows),
            'inb_max_V': max(x[1] for x in rows),
        }
    hot = temperatures['45']['ts_max_V'] < .387
    cold = temperatures['0']['inb_min_V'] > .404
    middle = temperatures['25']['ts_min_V'] > .404 and temperatures['25']['inb_max_V'] < .387
    return {'temperature_points': temperatures,
            'assumed_model_hot_trip_at_45C': hot,
            'assumed_model_cold_trip_at_0C': cold,
            'assumed_model_25C_inside_window': middle,
            'illustrative_5pct_beta_sensitivity_hot_max_V': max(x[0] for x in corners(45, (3380 * .95, 3380 * 1.05))),
            'beta_sensitivity_is_not_manufacturer_specification': True,
            'qualified': False,
            'limitations': ['assumed R25 and beta curve, no beta tolerance or pack R/T table',
                            'comparator input-current test conditions must be verified across full common mode',
                            'no startup, partial-power, fail-off, wiring, hysteresis or thermal lag analysis',
                            'TS current during charge disable is not established',
                            'not a production circuit; JP1 must remain open'],
            'sources': ['https://www.ti.com/lit/ds/symlink/bq24074.pdf',
                        'https://www.ti.com/lit/ds/symlink/tps3700.pdf']}


if __name__ == '__main__':
    print(json.dumps(result(), indent=2))
