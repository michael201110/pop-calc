"""State probe after USB integration + save (read-only)."""
import json
import sys
from pathlib import Path

ROOT = Path(r'C:/Users/michael/Documents/GitHub/popcalc')
sys.path.insert(0, str(ROOT / 'hardware/mechanical/fusion360/Phase26CSidePower/scripts'))
from p26c_common import Power  # noqa: E402


def run(_context: str):
    m = Power()
    doc = m.app.activeDocument
    errors = m.errors()
    print(json.dumps({
        'name': doc.name,
        'version': doc.dataFile.versionNumber,
        'is_modified': bool(doc.isModified),
        'parameters': m.d.userParameters.count,
        'timeline': m.d.timeline.count,
        'usb_x_mm': m.n('usb_x'),
        'feature_errors_warnings': errors[:6],
        'physical_interferences': m.hits(m.physical()),
    }))
