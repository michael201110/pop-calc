"""Restore usb_x to 47.5 mm after an aborted USB integration attempt."""
import json
import sys
from pathlib import Path

import adsk.core
import adsk.fusion

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power  # noqa: E402


def run(_context: str):
    m = Power()
    d = m.d
    p = d.userParameters.itemByName('usb_x')
    p.expression = '47.5 mm'
    adsk.doEvents()
    d.computeAll()
    adsk.doEvents()
    print(json.dumps({'usb_x_value_mm': p.value * 10, 'expression': p.expression,
                      'timeline': d.timeline.count,
                      'is_modified': bool(m.app.activeDocument.isModified)}))
