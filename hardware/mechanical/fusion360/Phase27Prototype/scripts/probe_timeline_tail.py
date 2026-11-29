"""Probe timeline tail after guest audit (read-only)."""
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
    t = m.d.timeline
    n = t.count
    out = []
    for i in range(max(0, n - 8), n):
        e = t.item(i)
        ent = e.entity
        name = getattr(ent, 'name', '*moved-entity*') if ent else '*no-entity*'
        parent = getattr(ent, 'parentComponent', None) if ent else None
        out.append({'idx': i, 'feature_name': e.name,
                    'entity_name': str(name),
                    'parent_component': parent.name if parent else '?',
                    'isOK': not bool(e.errorOrWarningMessage)})
    print(json.dumps({'count': n, 'tail': out}))
