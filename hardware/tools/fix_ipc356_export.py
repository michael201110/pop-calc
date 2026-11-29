"""Repair the mask columns of a KiCad 10.0 IPC-D-356 export for a through-via board."""

import argparse
from collections import Counter
from pathlib import Path
import re

import pcbnew


def decimil(nanometres):
    """Use the same rounding as KiCad at 0.0001 inch per unit."""
    rounded = (abs(nanometres) + 1270) // 2540
    return rounded if nanometres >= 0 else -rounded


def via_tenting(board):
    origin = board.GetDesignSettings().GetAuxOrigin()
    positions = {}
    for via in board.GetTracks():
        if not isinstance(via, pcbnew.PCB_VIA):
            continue
        if via.TopLayer() != pcbnew.F_Cu or via.BottomLayer() != pcbnew.B_Cu:
            raise ValueError("Through vias are supported by this correction")
        point = via.GetPosition()
        key = decimil(point.x - origin.x), decimil(origin.y - point.y)
        mask = int(via.IsTented(pcbnew.F_Mask)) + 2 * int(via.IsTented(pcbnew.B_Mask))
        if key in positions:
            raise ValueError(f"More than one via maps to test point {key}")
        positions[key] = mask
    return positions


def corrected_export(source, board):
    lines = source.splitlines()
    if "P  UNITS CUST 0" not in lines or not lines or lines[-1] != "999":
        raise ValueError("Expected a KiCad IPC-D-356 export in decimils")

    via_masks = via_tenting(board)
    found = set()
    corrected = []
    positions = Counter()
    for line in lines:
        if line[:3] not in ("317", "327", "367"):
            corrected.append(line)
            continue
        match = re.fullmatch(r"(.*R\d{3}) ?S(-?\d+)\s*", line)
        if not match or len(match[1]) != 71:
            raise ValueError(f"Invalid test record: {line}")
        if re.search(r"\bVIA\s+MD", match[1]):
            xy = re.search(r"A00X([+-]\d{6})Y([+-]\d{6})", match[1])
            if xy is None:
                raise ValueError(f"Invalid through via: {line}")
            key = int(xy[1]), int(xy[2])
            if key in found or key not in via_masks:
                raise ValueError(f"Via record fails native board match at {key}")
            mask = via_masks[key]
            found.add(key)
        else:
            mask = int(match[2])
            if mask not in range(4):
                raise ValueError(f"Invalid pad mask value: {line}")
        corrected.append(f"{match[1]} S{mask}      ")
        positions[mask] += 1

    if found != via_masks.keys():
        raise ValueError(f"Expected all native vias, matched {len(found)} of {len(via_masks)}")
    return "\n".join(corrected) + "\n", len(found), dict(positions)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("board", type=Path)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if args.input.resolve() == args.output.resolve():
        cli.error("Specify a separate output to preserve the raw export")
    board = pcbnew.LoadBoard(str(args.board.resolve()))
    text, vias, masks = corrected_export(args.input.read_text(encoding="utf-8-sig"), board)
    args.output.write_text(text, encoding="ascii", newline="\n")
    print(f"Matched {vias} native vias and validated {sum(masks.values())} test records.")
    print(f"Mask records by code: {masks}")


if __name__ == "__main__":
    main()
