# JLCPCB assembly readiness — pop!calc Rev1 battery-flip board

12 November 2026 · board SHA-256
`83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

This is the assembly decision record for the Rev1.0 compact-power release
candidate with the battery connector flipped to B.Cu. It supersedes the
rev1-20261111 and single-sided rev1-20261112 packages. The controlled BOM is
`hardware/rev1/bom.csv`; the generated order files are in this folder.

## Package status

| Item | Result |
|---|---|
| Placed SMD references | 232; 231 on F.Cu + 1 on B.Cu (J2) |
| JLCPCB BOM lines | 59 |
| References with an LCSC part number | 177 |
| References on consignment lines | 55 (4 lines) |
| Excluded copper features | JP1 + 13 test points, documented in the sourcing CSV |
| CPL rows | 232; designator set matches the BOM exactly |
| CPL layer split | 231 Top + 1 Bottom (J2) |
| J2 placement | (63.5, −87.0) mm, rotation 0, Bottom |
| D50 placement | (121.243, −120.559) mm, rotation 180, Top |

The CPL was regenerated from the battery-flip board. J2 is the only bottom-side
placement. Relative to the single-sided package, J2 moved from (61.0, 83.0) on
F.Cu to (63.5, 87.0) on B.Cu; the other placements are unchanged. No reference
was added or removed, so the BOM and sourcing decisions are unchanged apart from
J2's side and rotation.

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

## Two-sided assembly

The board is now double-sided SMT. The bottom side has exactly one placement,
J2, the battery connector. That still requires:

- a bottom-side paste/stencil layer (`B.Paste` contains J2 only);
- a bottom-side placement pass and reflow;
- a two-sided assembly quote, not the single-sided price;
- correct J2 rotation and pinout verification in the JLC viewer.

`B.Silkscreen` contains only the J2 reference/value markings. If JLCPCB cannot
assemble a one-part bottom side economically, the approved fallback is to
hand-solder J2 on the first article under the assembly procedure and record the
deviation; do not silently omit it.

### J2 pinout/rotation check

The side change mirrors the connector pin order. On B.Cu, with rotation 0:

| Pad | Net | Position (mm) |
|---|---|---|
| 1 | `/Power/PACK_CONN_P` | (63.5, 88.3) |
| 2 | `GND` | (63.5, 87.0) |
| 3 | `/Power/PACK_NTC` | (63.5, 85.7) |

Confirm the JLC placement preview shows J2 at (63.5, −87.0), rotation 0, bottom
side, with pad 1 toward +Y. Verify the battery harness pinout before the first
pack is connected; reversed polarity or a swapped NTC will damage the pack or
the charger.

## Consignment lines

`popcalc-consignment-list.csv` is the short purchase list for these four lines.

| Designators | Qty | Part | Why |
|---|---:|---|---|
| SW1–SW52 | 52 | Panasonic EVP0AFB65 | LCSC C79183 has 0 stock. Exact 1.6 N, 0.65 mm, 3 × 2.6 mm key switch. |
| D50 | 1 | Kingbright APT1608SGC | LCSC C5875754 has 0 stock. Exact green 0603 LED. Remains on the top side. |
| U1 | 1 | Waveshare ESP32-P4 module V1.1 / SKU28101 | No LCSC/JLCPCB catalog match; the PCB footprint is project-specific. |
| J2 | 1 | JST BM03B-ADHSS-GAN-ETB(HF) | No LCSC exact match. Now bottom-side; ship with the consignment set. |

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
   designator set (232 refs), the **231 Top + 1 Bottom** split, and that J2 is
   the sole bottom-side row at (63.5, −87.0), rotation 0.
3. Set the four `CONSIGN` lines (SW1–SW52, D50, U1, J2) to *Consigned*. Ship the
   exact parts listed above. Do not let the BOM tool silently drop them.
4. Request a **two-sided assembly quotation**. Confirm the bottom-side tooling
   and single-part placement are accepted, and that the consigned J2 is
   installed on the bottom side.
5. Recheck every stock line and every substitution in the JLC assembly viewer.
   Pay special attention to the fifteen moved power-stage references and to J2.
   The stock snapshot in the sourcing CSV is dated 2026-11-12 and will drift.
6. Confirm the CPL Y convention. The file uses KiCad's Y-up Gerber convention;
   Mid Y is negative because the board lies below the file origin. If the
   preview is vertically mirrored, negate Mid Y only. Do not change X or
   rotation.
7. Verify both paste layers: `F.Paste` covers the 231 top placements and
   `B.Paste` covers J2 only. Confirm B.Silkscreen shows only J2.
8. JP1 remains an unpopulated copper jumper. Charging stays disabled. Do not
   power the board.

## Release boundary

The assembly BOM is mapped and orderable, with four explicit consignment lines
and a two-sided assembly requirement. This is not a product qualification: the
battery-connector mechanics/pinout, compact power stage, DSI layer crossings,
USB FS, RF, mechanical and magnet-margin items in `RELEASE-WAIVERS.md` still
require first-article verification. The board must not be powered until the
first-article checks and the owner sign-offs are complete.
