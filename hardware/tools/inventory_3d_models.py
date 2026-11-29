"""Write the 3D-model coverage table for the pop!calc board."""

from __future__ import annotations

import csv
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware" / "popcalc.kicad_pcb"
OUT = ROOT / "hardware" / "validation" / "pcb-work-check-20261112" / "3d-model-coverage.csv"

GENERIC = {
    "Package_DFN_QFN.3dshapes/WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.step",
    "Package_SON.3dshapes/WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm.step",
    "Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step",
    "Connector_JST.3dshapes/JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal.step",
    "Connector_JST.3dshapes/JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal.step",
    "Connector_FFC-FPC.3dshapes/TE_84952-6_1x06-1MP_P1.0mm_Horizontal.step",
    "Connector_FFC-FPC.3dshapes/TE_1-84952-5_1x15-1MP_P1.0mm_Horizontal.step",
    "Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x03_P2.54mm_Horizontal.step",
    "LED_SMD.3dshapes/LED_0603_1608Metric.step",
}


def classify(path: str) -> tuple[str, str]:
    if path.startswith("${KIPRJMOD}/3dmodels/popcalc/vendor/"):
        return "Project vendor STEP", "Vendor STEP"
    if path.startswith("${KIPRJMOD}/3dmodels/popcalc/generated/"):
        return "Project generated STEP", "Generated envelope"
    rel = path.replace("${KICAD10_3DMODEL_DIR}/", "")
    if rel in GENERIC:
        return "KiCad library", "Generic envelope"
    return "KiCad library", "Exact library model"


def main() -> None:
    board = pcbnew.LoadBoard(str(BOARD))
    rows = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref == "JP1" or ref.startswith("TP"):
            continue
        models = list(fp.Models())
        if not models:
            raise SystemExit(f"no model on {ref}")
        path = str(models[0].m_Filename)
        source, kind = classify(path)
        rows.append([
            ref, fp.GetValue(), str(fp.GetFPID().GetLibItemName()), path, source, kind,
        ])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Reference", "Value", "Footprint", "3D Model", "Source", "Kind"])
        w.writerows(rows)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row[5]] = counts.get(row[5], 0) + 1
    print(f"wrote {OUT} with {len(rows)} rows")
    for kind, count in sorted(counts.items()):
        print(f"  {count:3}  {kind}")


if __name__ == "__main__":
    main()
