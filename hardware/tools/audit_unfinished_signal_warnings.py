"""Trace every isolated-label ERC record to its source and physical endpoint.

Consumes actual native ERC/netlist evidence. Does not suppress warnings, change
pin types or mistake repeated hierarchy labels for independent circuit faults.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from phase27_sch_common import ROOT, H, load, kids, one, sha
from phase27_complete_endpoints import netlist_semantics


def describe_endpoint(signal, pins):
    """Identify the existing physical endpoint without assuming its type."""
    assert len(pins) == 1
    ref, pin = pins[0]
    subsystem = ('display' if signal.startswith(('DSI_', 'LCD_', 'TOUCH_')) else
                 'camera_control_bus' if signal.startswith(('CTRL_', 'CAM_SCL_', 'CAM_SDA_')) else
                 'camera_control' if signal.startswith(('CAM_ENABLE_', 'CAM_RESET_', 'CAM_PWDN')) else
                 'camera_motor')
    reason = (f'Only {ref} pin {pin} exists on this net; a qualified matching endpoint '
              'and its required supporting circuit are still needed.')
    return subsystem, reason


def source_objects():
    objects = {}
    for path in [H/'popcalc.kicad_sch', *sorted((H/'schematics').glob('*.kicad_sch'))]:
        tree = load(path)
        for kind in ['label', 'global_label', 'hierarchical_label']:
            for item in kids(tree, kind):
                uid = str(one(item, 'uuid')[1])
                assert uid not in objects
                objects[uid] = dict(source=path.relative_to(ROOT).as_posix(),
                                    object_type=kind, signal=str(item[1]),
                                    location_mm=one(item, 'at')[1:3])
    return objects


def audit(evidence, output, previous=None, removal=None):
    output.mkdir(parents=True, exist_ok=False)
    components, nets = netlist_semantics(evidence/'production.net')
    by_signal = {name.rsplit('/', 1)[-1]: (name, sorted(pins)) for name, pins in nets.items()}
    objects = source_objects()
    erc = json.loads((evidence/'erc-default.json').read_text(encoding='utf8'))
    warnings = [v for sheet in erc['sheets'] for v in sheet['violations']]
    rows = []
    for violation in warnings:
        assert violation['type'] == 'isolated_pin_label', violation['type']
        assert violation['severity'] == 'warning'
        for item in violation['items']:
            uid = item['uuid']
            assert uid in objects, ('warning source not found', uid)
            record = dict(objects[uid])
            signal = record['signal']
            assert signal in by_signal, ('no physical endpoint found', signal)
            net, pins = by_signal[signal]
            assert len(pins) == 1, ('warning no longer reflects one physical pin', signal, pins)
            subsystem, reason = describe_endpoint(signal, pins)
            rows.append(dict(uuid=uid, **record, net=net, physical_pins=pins,
                             subsystem=subsystem, disposition='UNFINISHED_ENDPOINT_RETAINED',
                             reason=reason))
    current_ids = {r['uuid'] for r in rows}
    assert len(rows) == len(warnings) == len(current_ids)
    resolved = []
    if previous:
        old = json.loads(previous.read_text(encoding='utf8'))
        old_items = [item for sheet in old['sheets'] for v in sheet['violations'] for item in v['items']]
        old_ids = {item['uuid'] for item in old_items}
        assert current_ids <= old_ids, 'New warning records require independent classification'
        permitted = set(json.loads(removal.read_text(encoding='utf8'))['removed_dedicated_hierarchy_objects'])
        for item in old_items:
            if item['uuid'] not in current_ids:
                assert item['uuid'] in permitted, ('unexplained warning disappearance', item)
                resolved.append(dict(uuid=item['uuid'], description=item['description'],
                                     disposition='REMOVED_OBSOLETE_STORAGE_I2C_HIERARCHY',
                                     reason='No I2C storage load; native pre/post physical netlists exactly equal.'))
        assert len(old_items) == len(rows)+len(resolved)
    grouped = []
    for signal in sorted({r['signal'] for r in rows}):
        entries = [r for r in rows if r['signal'] == signal]
        grouped.append(dict(signal=signal, warnings=len(entries), net=entries[0]['net'],
                            physical_pins=entries[0]['physical_pins'], subsystem=entries[0]['subsystem']))
    with (output/'warnings.csv').open('w', encoding='utf8', newline='') as stream:
        fields=['uuid','source','object_type','signal','location_mm','net','physical_pins','subsystem','disposition','reason']
        writer=csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    report=dict(components=len(components), current_warning_records=len(rows),
                distinct_unfinished_signals=len(grouped), resolved_warning_records=len(resolved),
                all_original_warning_records_accounted_for=len(rows)+len(resolved),
                by_subsystem=dict(Counter(r['subsystem'] for r in rows)),
                signals=grouped, resolved=resolved, warnings=rows,
                source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in
                               [H/'popcalc.kicad_sch',*sorted((H/'schematics').glob('*.kicad_sch'))]},
                suppressions_added=False, functional_schematic_complete=False)
    (output/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_hashes','warnings','resolved','signals']},indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--previous-erc', type=Path)
    parser.add_argument('--removal-receipt', type=Path)
    args=parser.parse_args()
    assert bool(args.previous_erc) == bool(args.removal_receipt)
    audit(args.evidence, args.output, args.previous_erc, args.removal_receipt)
