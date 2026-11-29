# 3D-model coverage — pop!calc Rev1

Board: `hardware/popcalc.kicad_pcb` (SHA-256 `7453bc53…d2cd7b`)

**232 / 232 physical footprints have exactly one 3D model.**
The 13 test points and JP1 are bare-copper features and intentionally have no
body model.

| Kind | Count | Notes |
|---|---:|---|
| Exact KiCad library model | 164 | Capacitors, resistors, diodes, SOT/SON/QFN packages, USB-C, U.FL, FH12, SH, etc. |
| Generic KiCad library envelope | 11 | Close library substitutes where the exact part is not in KiCad 10 |
| Generated envelope | 56 | 52 key switches + U4 + U401 + SW53 + F1 |
| Vendor STEP | 1 | Official Waveshare ESP32-P4 module STEP |

## Generated envelopes

| File | Used by | Envelope |
|---|---|---|
| `3dmodels/popcalc/generated/SW_Panasonic_EVP0AFB65.step` | SW1–SW52 | 3.0 × 2.6 × 0.65 mm body + 1.0 mm button |
| `3dmodels/popcalc/generated/U4_TPS63070_RNM0015A.step` | U4 | 2.5 × 3.0 × 0.9 mm VQFN-15 body |
| `3dmodels/popcalc/generated/U401_W25Q512_WSON-8_8x6.step` | U401 | 8.0 × 6.0 × 0.8 mm WSON-8 body |
| `3dmodels/popcalc/generated/SW53_CK_JS102011SAQN.step` | SW53 | 6.7 × 2.6 × 1.4 mm slide-switch body + actuator |
| `3dmodels/popcalc/generated/F1_Littelfuse_NANO2.step` | F1 | 6.1 × 2.5 × 2.5 mm NANO2 fuse body |

These are accurate mechanical envelopes, not manufacturer-detailed STEP models.
They are suitable for board-level clearance and assembly preview; use the
vendor drawing for detailed tolerance or airflow studies.

## Vendor STEP

| File | Used by | Source |
|---|---|---|
| `3dmodels/popcalc/vendor/Waveshare_ESP32-P4_Module.step` | U1 | Waveshare ESP32-P4-Module 3D diagram ZIP, `ESP32-P4-Module-3D.zip` |

The Waveshare STEP origin is at the module corner. Its board offset is
(-12.5, -12.5, 0) mm, which places the 25 × 25 mm module on the footprint
centre.

## Generic library envelopes

| Part | Model | Why generic |
|---|---|---|
| U2 BQ24074 | WQFN-16 3×3 mm | Exact TI package body absent from KiCad 10; 3×3 WQFN matches |
| U11 DRV8837 | WSON-8 2×2 mm | Exact generic 2×2 WSON model |
| L1 XFL4020 | Coilcraft XAL4020 4×4 mm | Same 4×4 shielded-inductor envelope |
| L2 LPS4018 | Coilcraft XAL4020 4×4 mm | 3.9 × 3.9 mm part on a 4 × 4 mm envelope |
| J2 JST ADH 3-pin | JST GH 1.25 mm 3-pin | ADH 1.2 mm exact model unavailable |
| J3/J4 JST ACH 2/3-pin | JST GH 1.25 mm 2/3-pin | ACH 1.2 mm exact model unavailable |
| J60 Amphenol SFW15R | TE 1.0 mm 15-pin FPC | 15-pin 1.0 mm FPC envelope |
| J62 Molex 52271 | TE 1.0 mm 6-pin FPC | 6-pin 1.0 mm FPC envelope |
| JP3 Samtec TSM-103 | 1×3 2.54 mm horizontal header | Generic through-hole header envelope |
| D50 Kingbright APT1608SGC | 0603 LED | Generic 0603 LED envelope |

## Ultra Librarian

The Amphenol SFW15R-1STE1LF Ultra Librarian page reports **No 3D Model
Available**. The Molex 52271-0679 and TI TPS63070RNMR pages exist but downloads
require a free Ultra Librarian login. No account was created. If you want those
exact STEPs, sign in, download the STEP files, and they can replace the generic
envelopes without any copper change.

## Full reference table

`3d-model-coverage.csv` lists all 232 references with value, footprint, model
path, source and model kind.
