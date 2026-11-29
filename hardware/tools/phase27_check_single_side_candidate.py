"""Verify a Quilter PCB candidate against pop!calc's one-face SMT requirement.

Run with KiCad's bundled Python. A candidate is rejected if any SMD footprint is
on B.Cu, if its 49 key locations move, if pad/net memberships change, or if its
board outline/layer count differ from the prepared review input. This checker
does not assess electrical correctness, routing quality, or mechanical fit.
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as pcb

DEFAULT_REFERENCE = Path('D:/popcalc-offload/phase27-single-side-review/popcalc.kicad_pcb')
KEYS = {f'SW{i}' for i in range(1, 50)}


def footprint_map(board):
    return {f.GetReference(): f for f in board.GetFootprints()}


def key_positions(board):
    return {ref: (fp.GetPosition().x, fp.GetPosition().y,
                  fp.GetOrientationDegrees(), fp.GetLayer())
            for ref, fp in footprint_map(board).items() if ref in KEYS}


def pad_memberships(board):
    return sorted((fp.GetReference(), pad.GetNumber(), pad.GetNetname())
                  for fp in board.GetFootprints() for pad in fp.Pads())


def outline(board):
    box = board.GetBoardEdgesBoundingBox()
    return (box.GetX(), box.GetY(), box.GetWidth(), box.GetHeight())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--reference', type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()

    reference = pcb.LoadBoard(str(args.reference))
    candidate = pcb.LoadBoard(str(args.candidate))
    smt_refs = defaultdict(list)
    smt_faces = Counter()
    for fp in candidate.GetFootprints():
        if any(pad.GetAttribute() == pcb.PAD_ATTRIB_SMD for pad in fp.Pads()):
            face = pcb.LayerName(fp.GetLayer())
            smt_faces[face] += 1
            smt_refs[face].append(fp.GetReference())

    ref_fp, cand_fp = footprint_map(reference), footprint_map(candidate)
    area_items = list(candidate.Zones())
    rule_area_count = sum(bool(area.GetIsRuleArea()) for area in area_items)
    # HasKeepoutParametersSet() is true for ordinary copper zones too in the
    # KiCad 10 Python API. Treat net-assigned non-rule areas as copper zones;
    # unnetted areas with keepout settings remain placement/track keepouts.
    copper_zone_count = sum(
        not area.GetIsRuleArea() and area.GetNetCode() != 0
        for area in area_items
    )
    keepout_area_count = sum(
        not area.GetIsRuleArea()
        and area.GetNetCode() == 0
        and area.HasKeepoutParametersSet()
        for area in area_items
    )
    unclassified_area_count = len(area_items) - rule_area_count - keepout_area_count - copper_zone_count
    checks = {
        'all_49_keys_present': set(key_positions(candidate)) == KEYS,
        'key_positions_preserved': key_positions(reference) == key_positions(candidate),
        'same_component_references': set(ref_fp) == set(cand_fp),
        'same_pad_net_memberships': pad_memberships(reference) == pad_memberships(candidate),
        'same_board_outline': outline(reference) == outline(candidate),
        'four_copper_layers': candidate.GetCopperLayerCount() == 4,
        'all_smt_on_front': set(smt_faces) <= {'F.Cu'},
        'no_unclassified_areas': unclassified_area_count == 0,
    }
    report = {
        'candidate': str(args.candidate.resolve()),
        'reference': str(args.reference.resolve()),
        'footprint_count': len(cand_fp),
        'smt_footprints_by_side': dict(smt_faces),
        'smt_references_by_side': {side: sorted(refs) for side, refs in smt_refs.items()},
        'tracks': sum(1 for item in candidate.GetTracks() if not item.Type() == pcb.PCB_VIA_T),
        'vias': sum(1 for item in candidate.GetTracks() if item.Type() == pcb.PCB_VIA_T),
        # KiCad stores placement rule areas in the same collection as copper
        # zones. Report them separately so a front-side placement region is
        # never mistaken for a copper pour.
        'area_objects': len(area_items),
        'rule_areas': rule_area_count,
        'keepout_areas': keepout_area_count,
        'copper_zones': copper_zone_count,
        'unclassified_areas': unclassified_area_count,
        'checks': checks,
        'limitations': [
            'J1 was staged off-board in the review input and is not constrained to the case USB datum',
            'Electrical routing quality, regulator-loop placement, fabrication rules, and mechanical fit require separate review',
        ],
        'status': 'PASS — one-face SMT and preserved key/net/outline constraints'
                  if all(checks.values()) else 'REJECT — one or more acceptance checks failed',
    }
    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + '\n', encoding='utf-8')
    return 0 if all(checks.values()) else 2


if __name__ == '__main__':
    raise SystemExit(main())
