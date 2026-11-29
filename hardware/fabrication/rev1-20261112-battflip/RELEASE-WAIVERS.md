# Rev1.0 compact-power release waivers and sign-off — battery-flip build

12 November 2026 · board SHA-256
`83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

This file records the audit items that are **not** bare-board fabrication
defects and therefore require an explicit owner decision. The board itself
passes 0 DRC / 0 unconnected / 0 parity and 0 ERC. It is double-sided SMT:
231 SMD footprints on F.Cu and the battery connector J2 on B.Cu. D50, the
exam-mode LED, remains on F.Cu (top side).

This package supersedes `hardware/fabrication/rev1-20261111/` and the
single-sided `hardware/fabrication/rev1-20261112/` package.

## Fabrication release

| Item | Status | Condition |
|---|---|---|
| DRC / ERC / parity | PASS | 0 / 0 / 0 |
| Double-sided SMT | PASS | 231 SMD on F.Cu + 1 on B.Cu (J2) |
| Assembly fiducials | PASS | 3 optical fiducials |
| 3D models | PASS | 232 / 232 physical footprints |
| Gerbers / drill / IPC-D-356 | PASS | Package regenerated for the flipped connector |
| 0.1191 mm impedance traces | CONDITIONAL | Fabricator must confirm the JLCPCB stack and 100 Ω coupon |
| Board thickness / finish | PASS | 1.0 mm class, ENIG |
| Mechanical outline / cutout | PASS | Closed outline, camera cutout and three guide holes retained |
| Battery connector J2 | CONDITIONAL | B.Cu at (63.5, 87.0), rotation 0; harness pinout, access and enclosure clearance must be physically confirmed |
| Exam-mode LED D50 | PASS | F.Cu (top side) at (121.243, 120.559); confirm light-pipe visibility |

**Bare-board release:** can proceed after the fabricator's DFM/impedance
confirmation. The package is ready to upload.

**Assembly release:** requires the two-sided quotation, the four consignment
lines, and a J2 pinout/rotation check in the JLC assembly viewer. The bottom
side has only J2, but it still needs bottom-side tooling.

## Performance waivers — first-article verification required

| Item | Measured / finding | Disposition |
|---|---|---|
| U4/L1 buck-boost loop | U4–L1 4.50 mm; REG_L1/REG_L2 4.009/4.009 mm; FB 3.405 mm | Layout is now compact; measure efficiency, ripple, thermal rise and load steps. U4 pad 14 is connected to `/Power/REG_EN`. |
| U9/L2 backlight loop | U9–L2 4.918 mm; U9–D51 3.757 mm; BL_SW 7.581 mm | Layout is now compact; measure boost efficiency, LED current, EMI and thermal. |
| DSI clock | 0.132 mm mismatch; short B.Cu crossings | Within the 0.254 mm guideline; verify eye/skew and reference-plane continuity on first article. |
| DSI data 0 | 0.156 mm mismatch; short B.Cu crossings | Within the 0.254 mm guideline; verify eye/skew on first article. |
| CSI pairs | ≤0.235 mm mismatch | Within the 0.254 mm guideline |
| USB FS pair | U1-to-ESD 0.155 mm matched; total net difference 6.826 mm including Type-C fan-out | Accepted; USB FS 12 Mbps does not require the high-speed pair budget. Verify enumeration and eye. |
| High-speed ground reference | 19 net/side records; 0.000 mm unsupported away from vias or USB connector | Keep the In1/In2 reference and return-via stitching in future revisions. |
| RF trace | 0.15 mm, ~50 Ω on this stack | Accepted; verify VSWR/range on first article. |
| SW53 / enclosure | SW53 2.63 mm left; Fusion concept check shows it is left of the moving camera cap | Physical service-opening and component-height check still required. |
| Magnet margin | TMAG5231 track at X ≈ 99.75 mm; deployed/retracted Y = 26.05/34.05 mm | Verify trip/release margin, sensor height and stray-field immunity on first article. |
| Battery connector J2 | Moved to B.Cu at (63.5, 87.0), rotation 0, 2.5 mm right / 4 mm down; pin order mirrored by the side change | Verify harness pinout, insertion direction, strain relief, connector access and enclosure clearance before connecting a pack. |
| Exam-mode LED D50 | F.Cu at (121.243, 120.559), rotation 180°; unchanged side | Confirm the light pipe and enclosure visibility on the physical build. |

## Assembly sourcing

The assembly BOM is mapped: 177 of 232 placed references have LCSC part
numbers, and 55 references are four explicit consignment lines.

| Consignment line | Qty | Exact part | Condition |
|---|---:|---|---|
| SW1–SW52 | 52 | Panasonic EVP0AFB65 | Consign exact, or approve C390639 after footprint/height/force check |
| D50 | 1 | Kingbright APT1608SGC | Consign exact, or re-qualify an in-stock green 0603 LED and series resistor |
| U1 | 1 | Waveshare ESP32-P4 module V1.1 / SKU28101 | Consign; no LCSC/JLCPCB catalog match |
| J2 | 1 | JST BM03B-ADHSS-GAN-ETB(HF) | Consign; no LCSC exact match; now placed on the bottom side |

The remaining 177 references use the C-numbers in
`popcalc-bom-jlcpcb.csv`; the substitutions and stock snapshot are recorded in
`popcalc-jlcpcb-sourcing.csv` and `JLCPCB_READINESS.md`. Recheck every line in
the JLC assembly viewer immediately before payment. The 2026-11-12 stock figures
are not a reservation.

## Sign-off

- [ ] Design owner accepts the performance waivers above.
- [ ] Mechanical owner confirms the J2 access/insertion direction, the SW53
      service opening, component heights, camera-cap seating and magnet
      retention.
- [ ] Battery/harness owner confirms the B.Cu pinout and pack wiring before the
      first connection.
- [ ] Fabricator confirms the 0.1191 mm impedance geometry and DFM.
- [ ] Sourcing owner approves the LCSC/assembly BOM and the four consignment
      lines, including the two-sided assembly quote.
- [ ] Consignment parts received and matched to the BOM quantities.
- [ ] Bare-board fabrication released.
- [ ] Assembly released only after the sourcing sign-off and consignment
      receipt.

Until these are signed, the board is a **fabrication release candidate**, not a
fully qualified product.
