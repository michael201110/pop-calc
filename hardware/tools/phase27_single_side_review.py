"""Prepare an isolated single-face SMT input; never edit production sources.

Run with KiCad's bundled Python. Only the 49 mechanically fixed switches remain
on-board. Other placements are deliberately released for a new layout review.
This is not proof of mechanical fit or enforcement by the external router.
"""
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path('D:/popcalc-offload/phase27-quilter-sync-flash-series/upload-annotated')
OUT = Path('D:/popcalc-offload/phase27-single-side-review')
GUARD = Path('D:/popcalc-offload/phase27-power-annotations/electrical-audit/source-after.json')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def members(board):
    return sorted((f.GetReference(), p.GetNumber(), p.GetNetname())
                  for f in board.GetFootprints() for p in f.Pads())


def fixed(board):
    return {f.GetReference(): (f.GetPosition().x, f.GetPosition().y,
            f.GetOrientationDegrees(), f.GetLayer()) for f in board.GetFootprints()
            if f.GetReference() in {'SW'+str(n) for n in range(1, 50)}}


def smt_faces(board):
    return dict(Counter(pcb.LayerName(f.GetLayer()) for f in board.GetFootprints()
                        if any(p.GetAttribute() == pcb.PAD_ATTRIB_SMD for p in f.Pads())))


def main():
    guards = json.loads(GUARD.read_text())
    assert all(sha(ROOT / p) == h for p, h in guards.items())
    original = pcb.LoadBoard(str(SOURCE / 'popcalc.kicad_pcb'))
    assert len(list(original.GetFootprints())) == 189
    assert len(fixed(original)) == 49
    assert not list(original.GetTracks()) and not list(original.Zones())
    target = OUT / 'popcalc.kicad_pcb'
    if '--create' in sys.argv:
        assert not OUT.exists(), 'Preserve existing review; verify instead'
        OUT.mkdir()
        for path in SOURCE.iterdir():
            if path.suffix in {'.kicad_sch', '.kicad_pro'}:
                shutil.copy2(path, OUT / path.name)
        released = []
        for f in sorted(original.GetFootprints(), key=lambda f: f.GetReference()):
            if f.GetReference() in fixed(original):
                assert f.GetLayer() == pcb.F_Cu
                continue
            if f.GetLayer() != pcb.F_Cu:
                f.Flip(f.GetPosition(), False)
            i = len(released)
            f.SetPosition(pcb.VECTOR2I(pcb.FromMM(250 + i % 10 * 30),
                                     pcb.FromMM(25 + i // 10 * 30)))
            f.SetLocked(False)
            released.append(f.GetReference())
        pcb.SaveBoard(str(target), original)
        (OUT / 'creation.json').write_text(json.dumps({
            'source_sha256': sha(SOURCE / 'popcalc.kicad_pcb'),
            'released_refs': released, 'target_sha256': sha(target),
            'requirement': 'All SMT on F.Cu; four copper layers retained',
            'not_yet_proven': ['Router face enforcement', 'Fusion packaging fit',
                               'Nine unresolved source footprints', 'Final connector datum']
        }, indent=2))
    source = pcb.LoadBoard(str(SOURCE / 'popcalc.kicad_pcb'))
    result = pcb.LoadBoard(str(target))
    assert members(source) == members(result)
    assert fixed(source) == fixed(result)
    assert all(f.GetLayer() == pcb.F_Cu for f in result.GetFootprints())
    assert result.GetCopperLayerCount() == 4
    assert not list(result.GetTracks()) and not list(result.Zones())
    a, b = source.GetBoardEdgesBoundingBox(), result.GetBoardEdgesBoundingBox()
    assert (a.GetX(), a.GetY(), a.GetWidth(), a.GetHeight()) == (b.GetX(), b.GetY(), b.GetWidth(), b.GetHeight())
    assert all(sha(ROOT / p) == h for p, h in guards.items())
    report = {'source_smt_faces': smt_faces(source), 'review_smt_faces': smt_faces(result),
              'fixed_switches_preserved': 49, 'released_placements': 140,
              'four_layers': True, 'tracks_vias_zones': 0,
              'pad_net_memberships_preserved': True, 'production_unchanged': True,
              'status': 'REVIEW INPUT VERIFIED; LAYOUT ACCEPTANCE AND MECHANICAL QUALIFICATION PENDING'}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
