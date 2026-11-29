"""Build an isolated KiCad candidate with only the 49 fixed key switches aligned.

The canonical production board is read-only. Non-key board content is verified
by the Phase 27 protected-content fingerprint before the candidate is accepted.
Run with the Python bundled with KiCad 10 so pcbnew matches the board version.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ALIGNMENT_SCRIPT = ROOT / "hardware/tools/phase27_keyboard_alignment.py"
spec = importlib.util.spec_from_file_location("phase27_keyboard_alignment", ALIGNMENT_SCRIPT)
alignment = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(alignment)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_proposal(path: Path) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    result = {row["switch"]: row for row in rows}
    expected = {f"SW{i}" for i in range(1, 50)}
    if len(rows) != 49 or set(result) != expected:
        raise ValueError("Proposal must contain exactly SW1..SW49")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "hardware/popcalc.kicad_pcb")
    parser.add_argument("--proposal", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, proposal, output = args.source.resolve(), args.proposal.resolve(), args.output.resolve()
    if output == source or output.exists():
        raise ValueError("Output must be a new path separate from the canonical source")
    output.parent.mkdir(parents=True, exist_ok=True)
    source_hash, proposal_hash = sha256(source), sha256(proposal)
    rows = read_proposal(proposal)

    import pcbnew as pcb

    board = pcb.LoadBoard(str(source))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    expected = {f"SW{i}" for i in range(1, 50)}
    if not expected <= fps.keys():
        raise ValueError(f"Missing fixed key switches: {sorted(expected - fps.keys())}")
    if board.GetCopperLayerCount() != 4:
        raise ValueError("Candidate source is no longer the approved four-layer board")

    original = {}
    moved = []
    for ref in sorted(expected, key=lambda x: int(x[2:])):
        fp, row = fps[ref], rows[ref]
        x0, y0 = pcb.ToMM(fp.GetPosition().x), pcb.ToMM(fp.GetPosition().y)
        if abs(x0 - float(row["original_pcb_x_mm"])) > 0.000001 or abs(y0 - float(row["original_pcb_y_mm"])) > 0.000001:
            raise ValueError(f"Stale proposal origin for {ref}: board=({x0},{y0}), proposal=({row['original_pcb_x_mm']},{row['original_pcb_y_mm']})")
        footprint_id = f"{fp.GetFPID().GetLibNickname()}:{fp.GetFPID().GetLibItemName()}"
        if fp.GetLayerName() != "F.Cu" or footprint_id != row["footprint_preserve"]:
            raise ValueError(f"Unapproved side or footprint at {ref}")
        original[ref] = (fp.GetOrientationDegrees(), fp.GetLayerName(), footprint_id)
        tx, ty = float(row["target_pcb_x_mm"]), float(row["target_pcb_y_mm"])
        dx, dy = pcb.FromMM(tx - x0), pcb.FromMM(ty - y0)
        if dx or dy:
            fp.Move(pcb.VECTOR2I(dx, dy))
            moved.append(ref)

    if len(moved) != 44:
        raise ValueError(f"Expected exactly 44 fixed-switch moves, got {len(moved)}")
    if sha256(source) != source_hash or sha256(proposal) != proposal_hash:
        raise ValueError("Canonical source or proposal changed during candidate construction")
    if not pcb.SaveBoard(str(output), board):
        raise IOError(f"KiCad failed to save candidate {output}")

    candidate = pcb.LoadBoard(str(output))
    c_fps = {fp.GetReference(): fp for fp in candidate.GetFootprints()}
    for ref in sorted(expected, key=lambda x: int(x[2:])):
        fp, row = c_fps[ref], rows[ref]
        pos = fp.GetPosition()
        actual = (pcb.ToMM(pos.x), pcb.ToMM(pos.y))
        target = (float(row["target_pcb_x_mm"]), float(row["target_pcb_y_mm"]))
        if max(abs(a - b) for a, b in zip(actual, target)) > 0.000001:
            raise ValueError(f"Saved candidate target mismatch at {ref}: {actual} != {target}")
        footprint_id = f"{fp.GetFPID().GetLibNickname()}:{fp.GetFPID().GetLibItemName()}"
        if (fp.GetOrientationDegrees(), fp.GetLayerName(), footprint_id) != original[ref]:
            raise ValueError(f"Orientation, copper side, or footprint changed at {ref}")

    source_tree = alignment.parse_sexpr(source.read_text(encoding="utf-8"))
    candidate_tree = alignment.parse_sexpr(output.read_text(encoding="utf-8"))
    source_fp_count = len(alignment.footprints(source_tree))
    candidate_fp_count = len(alignment.footprints(candidate_tree))
    source_fingerprint = alignment.protected_fingerprint(source_tree)
    candidate_fingerprint = alignment.protected_fingerprint(candidate_tree)
    if source_fp_count != candidate_fp_count or source_fingerprint != candidate_fingerprint:
        raise ValueError("Candidate changed protected board data beyond rigid SW1..SW49 translation")
    if sha256(source) != source_hash:
        raise ValueError("Canonical PCB changed; refusing to report success")

    metadata = {
        "status": "ISOLATED_FIXED_KEY_PLACEMENT_CANDIDATE_REVIEW_ONLY",
        "canonical_pcb_modified": False,
        "source": str(source),
        "source_sha256": source_hash,
        "proposal": str(proposal),
        "proposal_sha256": proposal_hash,
        "candidate": str(output),
        "candidate_sha256": sha256(output),
        "moved_switches": moved,
        "moved_count": len(moved),
        "stationary_switch_count": 49 - len(moved),
        "all_49_targets_verified": True,
        "orientation_layer_footprint_preserved": True,
        "protected_board_fingerprint_before": source_fingerprint,
        "protected_board_fingerprint_after": candidate_fingerprint,
        "quilter_or_drc_accepted": False,
        "manufacturing_or_actuation_qualified": False,
    }
    report_path = output.with_suffix(".placement.json")
    report_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metadata.items() if k != "moved_switches"}, indent=2))
    print(f"moved_switches={','.join(moved)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, AssertionError, OSError, KeyError) as error:
        print(f"Fixed-key placement candidate failed: {error}", file=sys.stderr)
        raise SystemExit(1)
