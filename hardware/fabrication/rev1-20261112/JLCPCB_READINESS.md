# JLCPCB assembly readiness — pop!calc Rev1

12 November 2026 · board SHA-256
`7453bc5339f1c4e0e4d153686d2a51aa294cc7c745651ff7753e289e83d2cd7b`

This is the assembly decision record for the Rev1.0 compact-power release
candidate. It supersedes the rev1-20261111 package. The controlled BOM is
`hardware/rev1/bom.csv`; the generated order files are in this folder.

## Package status

| Item | Result |
|---|---|
| Placed SMD references | 232, all on F.Cu; 0 on B.Cu |
| JLCPCB BOM lines | 59 |
| References with an LCSC part number | 177 |
| References on consignment lines | 55 (4 lines) |
| Excluded copper features | JP1 + 13 test points, documented in the sourcing CSV |
| CPL rows | 232; designator set matches the BOM exactly |

The CPL was regenerated from the compact-power board. Fifteen references moved
relative to rev1-20261111: U4, L1, L2, U9, D51, C9, C11, C12, C13, C58, C59,
R30, R31, R94 and R95. The BOM and sourcing decisions are unchanged because no
reference was added or removed.

`popcalc-bom-jlcpcb.csv` is the upload BOM. Four lines carry **CONSIGN** in the
`JLCPCB Part #` column; set those four lines to *Consigned* in the JLCPCB BOM
tool and ship the parts listed below. All other lines have an LCSC C-number.
The LCSC stock figures were checked on 2026-11-12; JLCPCB confirms its own
catalog availability and stock when the BOM is uploaded, so treat the upload
result as the purchasing check, not this document.

`popcalc-jlcpcb-sourcing.csv` is the audit trail: every placed reference,
original MPN, selected MPN/manufacturer, LCSC number, stock snapshot, status and
the reason for any substitution. The 14 copper-only features are listed at the
bottom as `EXCLUDED`.

## Consignment lines

`popcalc-consignment-list.csv` is the short purchase list for these four lines.

| Designators | Qty | Part | Why |
|---|---:|---|---|
| SW1–SW52 | 52 | Panasonic EVP0AFB65 | LCSC C79183 has 0 stock. Exact 1.6 N, 0.65 mm, 3 × 2.6 mm key switch. |
| D50 | 1 | Kingbright APT1608SGC | LCSC C5875754 has 0 stock. Exact green 0603 LED. |
| U1 | 1 | Waveshare ESP32-P4 module V1.1 / SKU28101 | No LCSC/JLCPCB catalog match; the PCB footprint is project-specific. |
| J2 | 1 | JST BM03B-ADHSS-GAN-ETB(HF) | No LCSC exact match. |

The four lines total 55 references. They are the only lines without an in-stock
LCSC part number; JLCPCB catalog availability for the other 177 references is
confirmed when the BOM is uploaded.

### Optional in-stock switch alternate

If consigning 52 switches is not acceptable, LCSC C390639 (HYP
1TS016A-1600-0600-CT) is a 3 × 2.6 mm, 4-pad, 1.6 N, 0.6 mm tactile switch with
31,490 in stock. It is **not** a drop-in approval: check the land pattern,
terminal position, height and actuation force against the Panasonic footprint
before changing the line. The 0.05 mm height difference and the different
button force are product-level changes.

For D50, an in-stock Everlight 19-21/GHC-YR1S2/4T (C2986048) is available, but
its 3.3 V forward voltage and much higher brightness would change the indicator
current. Do not substitute it without recalculating the series resistor and
checking the light pipe.

## Substitutions used in the release BOM

These lines are in the BOM with C-numbers and do not require consignment.

| Original | Selected | Change | Disposition |
|---|---|---|---|
| 10 µF 10 V / 25 V 0805 | C15850, 10 µF 25 V X5R 0805 | Higher voltage; same value/case/dielectric | Routine; SMT Basic |
| 100 nF 25 V 0402 | C307331, 100 nF 50 V X7R 0402 | Higher voltage | Routine; SMT Basic |
| 100 nF 16 V 0603 | C14663, 100 nF 50 V X7R 0603 | Higher voltage | Routine; SMT Basic |
| 4.7 µF 10 V 0805 | C354262, 4.7 µF 25 V X7R 0805 | Higher voltage | Routine |
| 4.7 µF 10 V 0603 | C69335, 4.7 µF 25 V X5R 0603 | Higher voltage; X5R replaces X7R | Accept for prototype; confirm capacitance at bias |
| 1 µF 100 V 1206 | C13832, 1 µF 100 V X7R 1206 | Same ratings, different brand | Routine |
| 1.78 k 1% 0603 | C22849, UNI-ROYAL 1.78 k 1% | Same value/tolerance | Routine; exact-value alternate |
| 68.1 k 1% 0603 | C25976, UNI-ROYAL 68.1 k 1% | Same value/tolerance | Routine; exact-value alternate |
| 100 R 1% 0603 | C22775, UNI-ROYAL 100 R 1% | Same value/tolerance | Routine |
| 2.2 k 1% 0603 | C4190, UNI-ROYAL 2.2 k 1% | Same value/tolerance | Routine |
| W25Q512JVEIM | C7389628, W25Q512JVEIQ | Same 512 Mbit SPI 133 MHz WSON-8 6×8, 2.7–3.6 V; IQ suffix | Verify package/pinout in JLC viewer |
| XFL4020-152ME | C3033018, XFL4020-152MEC | Same 1.5 µH 4×4 mm shielded; automotive C suffix | Verify footprint/pad orientation |
| BAS16WS | C5334441, BAS16WS-E3-18 | 75 V, 250 mA instead of 300 mA | Accept for signal OR; verify leakage |
| JS102011SABN | C221660, JS102011SAQN | PCB footprint is already `SW_SPDT_CK_JS102011SAQN`; SABN has no LCSC listing | Correct part for the footprint |
| JST ACH / SH headers | C5118738, C5118705, C160402 | `(LF)(SN)` suffix of the same series | Accept |
| 1N4148W / 2N7002 | C81598 / C8545 | Same MPN, different manufacturer; SMT Basic | Accept |

Every substitution is also recorded per reference in
`popcalc-jlcpcb-sourcing.csv`. Recheck the JLC assembly viewer for pin 1,
rotation and package orientation on U1, U401, L1, L2 and all connectors.

## Order procedure

1. Upload the Gerbers and drill files from this folder. Select **4 layers,
   1.0 mm, JLC04101H-3313, 1 oz outer / 0.5 oz inner, impedance control, ENIG**.
   Confirm the 0.1191 mm / 0.2032 mm 100 Ω geometry and request an impedance
   coupon.
2. Upload `popcalc-bom-jlcpcb.csv` and `popcalc-cpl-jlcpcb.csv`. Confirm the
   designator sets (232 refs) and that all placements are on the Top side.
3. Set the four `CONSIGN` lines (SW1–SW52, D50, U1, J2) to *Consigned*. Ship the
   exact parts listed above. Do not let the BOM tool silently drop them.
4. Recheck every stock line and every substitution in the JLC assembly viewer.
   Pay special attention to the fifteen moved power-stage references. The stock
   snapshot in the sourcing CSV is dated 2026-11-12 and will drift.
5. Confirm the CPL Y convention. The file uses KiCad's Y-up Gerber convention;
   Mid Y is negative because the board lies below the file origin. If the
   preview is vertically mirrored, negate Mid Y only. Do not change X or
   rotation.
6. JP1 remains an unpopulated copper jumper. Charging stays disabled. Do not
   power the board.

## Release boundary

The assembly BOM is mapped and orderable, with four explicit consignment lines.
This is not a product qualification: the compact power stage, DSI layer
crossings, USB FS, RF, mechanical and magnet-margin items in
`RELEASE-WAIVERS.md` still require first-article verification. The board must
not be powered until the first-article checks and the owner sign-offs are
complete.
