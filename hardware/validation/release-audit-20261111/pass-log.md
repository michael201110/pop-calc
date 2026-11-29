# Rev1.1 improvement pass log — 12 November 2026

The pass started from the verified single-sided board
(SHA-256 `4ff44ad0…bcd511`, 0 DRC / 0 unconnected / 0 parity).

## Fusion mechanical check

Completed with the Fusion MCP. See `fusion-check.md`. SW53 is about 10 mm left
of the moving camera cap at concept level; the enclosure and PCB references are
explicitly marked concept/no-height-approval, so component-height and service-
opening clearance remain a mechanical gate.

## Attempt 1 — DSI clock/data-0 length meanders

Target: close the 2.739 mm clock and 1.851 mm data-0 mismatches with local
F.Cu meanders above J61.

Result: **rejected.** The area is only wide enough for the existing four-pair
bundle. The meanders hit J61 pads 14–18, the neighboring DSI lanes and a GND
trace, producing 23 DRC findings including shorts. Reverted; the board was not
changed.

## Attempt 2 — compact backlight-stage transplant

Target: move U9/L2/D51/C58/C59/R94/R95 to the proven compact positions and
copy the compact stage's four stage nets.

Result: **rejected.** The compact stage is routed against a different
surrounding copper set. Transplanting it into the current board produced
125 violations, including SIDE_POWER_REQUEST_N/LCD_BL_PWM, CAM_3V3/GND,
USB_EN2/LCD_LED_A and SYS_RAW/MON_GATE shorts. Reverted; the board was not
changed.

## Attempt 3 — compact U4 EN access

Target: free the compact draft's U4 pin 14 by dropping the B.Cu REG_3V3
segment below the pad and adding an EN via at (123.8, 97.725) mm.

Result: **rejected.** The EN via/bridge still shorted to the F.Cu SYS_RAW feed
at y = 97.375 mm, and the moved REG_3V3 detour also came too close to the EN
via. The compact stage needs both the SYS_RAW feed and the REG_3V3 distribution
re-routed locally, not just a via. The draft remains archived; the verified
board was not changed.

## Attempt 4 — compact U4 EN access, v2

Target: remove the redundant F.Cu SYS_RAW feed across pin 14, keep the upper
SYS_RAW feed to pins 12/13, drop REG_3V3 below the pad and add the EN via.

Result: **rejected.** The REG_3V3 detour diagonal still came within 0.06 mm of
the EN via, and removing the SYS_RAW cross-feed left C9/pin 12/13 split into
two SYS_RAW groups. The C9/L1/U4 pocket is too tight for a via without
re-placing C9 and both power feeds. Reverted.

## Attempt 5 — restore SW53 to its original X

Target: avoid the enclosure-opening change by keeping SW53 at X 94.93 with the
F.Cu Halls at 270°.

Result: **rejected.** The SW53 NPTH at (98.33, 30.839) collides with C66 pad 1
and the F.Cu +3V3 bus, and the left NPTH at (91.53, 30.839) collides with the
B.Cu motor-sense route. The 2.63 mm shift is required by hole clearance, not
just courtyard clearance. Reverted.

## Assembly sourcing pass — 12 November 2026

The JLCPCB assembly package was generated from the authoritative production BOM:

- 59 JLCPCB BOM lines / 232 placed references.
- 177 references mapped to LCSC C-numbers (42 READY, 15 SUBSTITUTE groups).
- 55 references on four consignment lines: SW1–SW52 (Panasonic EVP0AFB65),
  D50 (Kingbright APT1608SGC), U1 (Waveshare ESP32-P4 module) and J2
  (JST BM03B-ADHSS-GAN-ETB(HF)).
- 14 copper-only features (JP1 + 13 test points) documented as `EXCLUDED`.
- CPL designator set equals the BOM designator set; all 232 placements are Top.
- LCSC stock snapshot dated 2026-11-12; JLCPCB catalog/stock still has to be
  confirmed by the BOM upload.

The generator is `hardware/rev1/tools/generate_jlcpcb_outputs.py`; the outputs
are `popcalc-bom-jlcpcb.csv` and `popcalc-jlcpcb-sourcing.csv`. The decision
record is `hardware/fabrication/rev1-20261111/JLCPCB_READINESS.md`.

## Fusion magnet save — 12 November 2026

The camera assembly was saved as a separate cloud document,
`pop!calc camera module v3 + magnet` (version 5). The 5.4 × 2.8 × 1.0 mm tab is
merged into the Cap body, and a 2.5 mm × 1.0 mm magnet is a child component of
`Cap:1` fixed to the cap at centre Fusion (-19.65, -6.60, -5.36) mm. The saved
document reopened with no unsaved changes; the original
`pop!calc camera module v3` remains unchanged. See `fusion-check.md`.

## Conclusion

The remaining audit failures are not patch-level changes. Closing them requires
a deliberate Rev1.1 placement/routing cycle with the compact power stages as the
starting placement, followed by a full USB/REG_EN/DSI re-route. The verified
Rev1.0 board remains the fabrication release candidate; no unverified copper was
shipped.

The branch is created at `hardware/rev1/proposals/rev1.1-compact-power/`
(`popcalc-rev1.1-wip.kicad_pcb` + `README.md`). It is explicitly WIP and not a
release candidate.
