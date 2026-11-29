"""Apply 3D models to every physical footprint on the pop!calc Rev1 board.

The board currently has three classes of footprint:
  * standard KiCad footprints with valid model entries -- left unchanged;
  * standard KiCad footprints whose model file is absent from the KiCad 10
    library -- replaced with a valid equivalent;
  * project footprints (popcalc:*) -- assigned a vendor, library or generated
    model.

Test points and JP1 are copper-only features and are intentionally skipped.

Usage:
  python apply_3d_models.py <input.kicad_pcb> <output.kicad_pcb>
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pcbnew

KICAD = "${KICAD10_3DMODEL_DIR}"
PROJECT = "${KIPRJMOD}/3dmodels/popcalc"
VENDOR = f"{PROJECT}/vendor"
GEN = f"{PROJECT}/generated"

# footprint library item name -> list of model dictionaries
ASSIGN = {
    # 52 Panasonic EVP0AFB65 key switches
    "SW_Panasonic_EVP0AFB65_3x2.6mm": [
        dict(path=f"{GEN}/SW_Panasonic_EVP0AFB65.step"),
    ],
    # Amphenol SFW15R 15-pin 1.0 mm FPC -- generic TE 1.0 mm FPC envelope
    "Amphenol_SFW15R_1x15_P1.00mm_Horizontal": [
        dict(path=f"{KICAD}/Connector_FFC-FPC.3dshapes/TE_1-84952-5_1x15-1MP_P1.0mm_Horizontal.step",
             offset=(0, 1.8, 0)),
    ],
    # Coilcraft XFL4020 / LPS4018 -- generic Coilcraft 4x4 mm shielded body
    "L_Coilcraft_XFL4020_4x4mm": [
        dict(path=f"{KICAD}/Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step"),
    ],
    "L_Coilcraft_LPS4018": [
        dict(path=f"{KICAD}/Inductor_SMD.3dshapes/L_Coilcraft_XAL4020-XXX.step"),
    ],
    # Samtec TSM-103-01-L-SH -- generic 1x3 2.54 mm horizontal header
    "Samtec_TSM-103-01-L-SH_1x03_P2.54mm_Horizontal": [
        dict(path=f"{KICAD}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x03_P2.54mm_Horizontal.step",
             offset=(-2.54, 0, 0), rotation=(0, 0, -90)),
    ],
    # TI TPS63070 RNM0015A -- generated 2.5 x 3.0 mm VQFN-15 envelope
    "Texas_RNM0015A_TPS63070_2.5x3mm": [
        dict(path=f"{GEN}/U4_TPS63070_RNM0015A.step"),
    ],
    # Molex 52271-0679 6-pin 1.0 mm FPC -- generic TE 1.0 mm FPC envelope
    "Molex_52271-0679_1x06-1MP_P1.00mm_Horizontal": [
        dict(path=f"{KICAD}/Connector_FFC-FPC.3dshapes/TE_84952-6_1x06-1MP_P1.0mm_Horizontal.step",
             offset=(0, -1.25, 0)),
    ],
    # JST ADH 3-pin 1.2 mm -- generic JST GH 1.25 mm 3-pin envelope
    "JST_ADH_BM03B_ADHSS_GAN_ETB": [
        dict(path=f"{KICAD}/Connector_JST.3dshapes/JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal.step",
             offset=(1.85, 0, 0), rotation=(0, 0, -90)),
    ],
    # Waveshare ESP32-P4 module -- official Waveshare STEP, origin at corner
    "Waveshare_ESP32-P4_Module_88P_25x25": [
        dict(path=f"{VENDOR}/Waveshare_ESP32-P4_Module.step",
             offset=(-12.5, -12.5, 0)),
    ],
    # Kingbright APT1608SGC -- generic 0603 LED envelope
    "LED_Kingbright_APT1608SGC": [
        dict(path=f"{KICAD}/LED_SMD.3dshapes/LED_0603_1608Metric.step"),
    ],
    # Omron B3U-3000P -- exact KiCad model
    "SW_Omron_B3U-3000P_0.8x1.7": [
        dict(path=f"{KICAD}/Button_Switch_SMD.3dshapes/SW_SPST_B3U-3000P.step",
             rotation=(0, 0, 90)),
    ],
    # BQ24074 VQFN-16 3x3 -- exact 3x3 WQFN envelope
    "VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm": [
        dict(path=f"{KICAD}/Package_DFN_QFN.3dshapes/WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.step"),
    ],
    # DRV8837 WSON-8 2x2 -- exact 2x2 WSON envelope
    "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm": [
        dict(path=f"{KICAD}/Package_SON.3dshapes/WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm.step"),
    ],
    # W25Q512 WSON-8 8x6 -- generated exact 8x6 envelope
    "WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm": [
        dict(path=f"{GEN}/U401_W25Q512_WSON-8_8x6.step"),
    ],
    # C&K JS102011SAQN -- generated slide-switch envelope
    "SW_SPDT_CK_JS102011SAQN": [
        dict(path=f"{GEN}/SW53_CK_JS102011SAQN.step"),
    ],
    # Littelfuse NANO2 -- generated 6.1 x 2.5 x 2.5 mm envelope
    "Fuse_Littelfuse-NANO2-451_453": [
        dict(path=f"{GEN}/F1_Littelfuse_NANO2.step"),
    ],
    # JST ACH 2-pin 1.2 mm -- generic JST GH 1.25 mm envelope, rotated 180
    "JST_ACH_BM02B_2P_MechanicalPads": [
        dict(path=f"{KICAD}/Connector_JST.3dshapes/JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal.step",
             offset=(0, 0.025, 0), rotation=(0, 0, 180)),
    ],
    # JST ACH 3-pin 1.2 mm -- generic JST GH 1.25 mm envelope, rotated 180
    "JST_ACH_BM03B_3P_MechanicalPads": [
        dict(path=f"{KICAD}/Connector_JST.3dshapes/JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal.step",
             offset=(0, 0.025, 0), rotation=(0, 0, 180)),
    ],
}


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: apply_3d_models.py input.kicad_pcb output.kicad_pcb")
    src, dst = map(Path, sys.argv[1:3])
    board = pcbnew.LoadBoard(str(src))

    changed = Counter()
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        name = str(fp.GetFPID().GetLibItemName())
        if ref == "JP1" or ref.startswith("TP"):
            continue
        if name not in ASSIGN:
            continue
        fp.Models().clear()
        for spec in ASSIGN[name]:
            model = pcbnew.FP_3DMODEL()
            model.m_Filename = spec["path"]
            model.m_Offset = pcbnew.VECTOR3D(*spec.get("offset", (0, 0, 0)))
            model.m_Scale = pcbnew.VECTOR3D(*spec.get("scale", (1, 1, 1)))
            model.m_Rotation = pcbnew.VECTOR3D(*spec.get("rotation", (0, 0, 0)))
            model.m_Show = True
            model.m_Opacity = 1.0
            fp.Add3DModel(model)
        changed[name] += 1

    pcbnew.SaveBoard(str(dst), board)

    # Verify model references after a reload.
    check = pcbnew.LoadBoard(str(dst))
    physical = [
        f for f in check.GetFootprints()
        if f.GetReference() != "JP1" and not f.GetReference().startswith("TP")
    ]
    no_model = [f.GetReference() for f in physical if len(list(f.Models())) == 0]
    print("changed footprint instances:", sum(changed.values()))
    for name, count in changed.items():
        print(f"  {count:3}  {name}")
    print("physical footprints:", len(physical))
    print("without model:", len(no_model), no_model)


if __name__ == "__main__":
    main()
