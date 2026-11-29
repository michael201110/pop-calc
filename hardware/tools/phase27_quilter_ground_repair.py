"""Native KiCad: repair only U2's verified open ground on a candidate copy.

Run with KiCad's bundled Python. Never writes the production PCB or input.
The two-segment route must pass subsequent native DRC; not a board release.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[2]
BASE = Path('D:/popcalc-offload/phase27-quilter-results/candidate-1-1')
INPUT = BASE / 'extracted/popcalc.kicad_pcb'
OUT = BASE / 'ground-repair'
TARGET = OUT / 'candidate.kicad_pcb'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def footprint_state(board):
    result = {}
    for f in board.GetFootprints():
        pos = f.GetPosition()
        result[f.GetReference()] = [f.GetFPIDAsString(), pos.x, pos.y,
            f.GetOrientationDegrees(), f.GetLayer(), f.GetPath().AsString(),
            sorted((p.GetNumber(), p.GetNetname(), p.GetPosition().x,
                    p.GetPosition().y, p.GetSize().x, p.GetSize().y,
                    p.GetDrillSize().x, p.GetDrillSize().y) for p in f.Pads())]
    return result


def track_state(board):
    return {t.m_Uuid.AsString(): [t.GetClass(), t.GetNetname(),
        t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y,
        t.GetDrillValue() if isinstance(t, pcb.PCB_VIA) else 0,
        t.GetWidth(pcb.F_Cu) if isinstance(t, pcb.PCB_VIA) else t.GetWidth(),
        t.GetLayer()] for t in board.GetTracks()}


def main(create=False):
    protected = json.loads(Path('D:/popcalc-offload/phase27-power-annotations/source-after.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    archive = Path(json.loads((BASE / 'archive.json').read_text())['archive'])
    with zipfile.ZipFile(archive) as z:
        assert hashlib.sha256(z.read('popcalc.kicad_pcb')).hexdigest() == sha(INPUT)
    original = pcb.LoadBoard(str(INPUT))
    input_sha = sha(INPUT)
    old_footprints, old_tracks = footprint_state(original), track_state(original)
    assert len(old_footprints) == 189
    added = []
    if create:
        assert not OUT.exists(), 'One-shot: preserve repair and verify instead'
        OUT.mkdir()
        for ext in ['.kicad_pro', '.kicad_dru']:
            shutil.copy2(ROOT / ('hardware/popcalc' + ext), TARGET.with_suffix(ext))
        table = (ROOT / 'hardware/fp-lib-table').read_text().replace('${KIPRJMOD}', (ROOT / 'hardware').as_posix())
        (OUT / 'fp-lib-table').write_text(table)
        u2 = next(f for f in original.GetFootprints() if f.GetReference() == 'U2')
        pads = {p.GetNumber(): p for p in u2.Pads() if p.GetNumber()}
        assert pads['8'].GetNetname() == pads['17'].GetNetname() == 'GND'
        start, end = pads['8'].GetPosition(), pads['17'].GetPosition()
        assert (start.x, start.y) == (pcb.FromMM(94.481573), pcb.FromMM(64.093331))
        assert (end.x, end.y) == (pcb.FromMM(95.231573), pcb.FromMM(65.530831))
        corner = pcb.VECTOR2I(pcb.FromMM(94.55), pcb.FromMM(64.58))
        for a, b in [(start, corner), (corner, end)]:
            track = pcb.PCB_TRACK(original)
            track.SetStart(a)
            track.SetEnd(b)
            track.SetWidth(pcb.FromMM(0.2))
            track.SetLayer(pcb.F_Cu)
            track.SetNet(pads['8'].GetNet())
            original.Add(track)
            added.append(track.m_Uuid.AsString())
        filler = pcb.ZONE_FILLER(original)
        filler.Fill(original.Zones())
        pcb.SaveBoard(str(TARGET), original)
        (OUT / 'creation.json').write_text(json.dumps({'input_sha256': input_sha,
            'output_sha256': sha(TARGET), 'added_track_uuids': added}, indent=2))
    receipt = json.loads((OUT / 'creation.json').read_text())
    assert receipt['input_sha256'] == input_sha
    assert receipt['output_sha256'] == sha(TARGET)
    repaired = pcb.LoadBoard(str(TARGET))
    assert footprint_state(repaired) == old_footprints, 'Footprint or pad changed'
    current = track_state(repaired)
    # The downloaded tracks lack persistent KiCad10 UUIDs; LoadBoard assigns
    # fresh ones each time. Compare a multiset of full routing geometries/nets,
    # including via drill/diameter, instead of treating transient IDs as identity.
    added = set(receipt['added_track_uuids'])
    assert len(added) == 2 and added <= set(current)
    assert Counter(tuple(v) for v in current.values()) == (
        Counter(tuple(v) for v in old_tracks.values())
        + Counter(tuple(current[uid]) for uid in added)), 'Existing routing changed'
    assert all(current[uid][1] == 'GND' and current[uid][-2] == pcb.FromMM(.2) for uid in added)
    assert repaired.GetCopperLayerCount() == 4
    assert sha(INPUT) == input_sha
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    report = {'status': 'LOCAL GROUND REPAIR; DRC AND FULL BOARD QUALIFICATION REQUIRED',
        'input_sha256': input_sha, 'output_sha256': sha(TARGET), 'KiCad': pcb.GetBuildVersion(),
        'added_FCu_ground_segments': 2, 'width_mm': .2,
        'all189_footprints_and_existing_tracks_preserved': True,
        'zones_refilled': True, 'production_unchanged': True,
        'input_unchanged': True, 'no_manufacturing_release': True}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create', action='store_true')
    main(parser.parse_args().create)
