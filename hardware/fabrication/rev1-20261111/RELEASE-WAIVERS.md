# Rev1.0 release waivers and sign-off

12 November 2026 · board SHA-256
`0ffdc09763348108d9c1152441431a0548f363ce2629e9b9fbb9db13757d0dde`

This file records the audit items that are **not** bare-board fabrication
defects and therefore require an explicit owner decision. The board itself
passes 0 DRC / 0 unconnected / 0 parity and is single-sided SMT.

## Fabrication release

| Item | Status | Condition |
|---|---|---|
| DRC / ERC / parity | PASS | 0 / 0 / 0 |
| Single-sided SMT | PASS | 232 SMD on F.Cu, 0 on B.Cu |
| Assembly fiducials | PASS | 3 optical fiducials |
| Gerbers / drill / IPC-D-356 | PASS | Package regenerated |
| 0.1191 mm impedance traces | CONDITIONAL | Fabricator must confirm the JLCPCB stack and 100 Ω coupon |
| Board thickness / finish | PASS | 1.0 mm class, ENIG |
| Mechanical outline / cutout | PASS | Closed outline, unchanged |

**Bare-board release:** can proceed after the fabricator's DFM/impedance
confirmation. The package is ready to upload.

## Performance waivers — first-article verification required

| Item | Measured / finding | Disposition |
|---|---|---|
| U4/L1 buck-boost loop | U4–L1 28.09 mm; REG_L1/REG_L2 30.31/41.14 mm; FB 74.78 mm | Accepted for prototype; measure efficiency, ripple, thermal rise and load steps. Do not claim TI layout compliance. |
| U9/L2 backlight loop | U9–L2 80.0 mm; BL_SW 86.18 mm | Accepted for prototype; measure boost efficiency, LED current, EMI and thermal. |
| DSI clock | 2.739 mm mismatch, short B.Cu crossing | Accepted for the 640×480 panel; verify eye/skew on first article. |
| DSI data 0 | 1.851 mm mismatch, short B.Cu crossing | Accepted for the 640×480 panel; verify eye/skew on first article. |
| CSI pairs | ≤0.235 mm mismatch | Within the 0.254 mm guideline |
| USB FS pair | 6.443 mm mismatch | Accepted; USB FS 12 Mbps does not require the high-speed pair budget. Verify enumeration. |
| RF trace | 0.2 mm, ~40 Ω on this stack | Accepted; verify VSWR/range. A future rev can use ~0.15 mm. |
| SW53 / enclosure | SW53 2.63 mm left; Fusion concept check shows it is left of the moving camera cap | Physical service-opening and component-height check still required. |

## Assembly sourcing

The assembly BOM is mapped: 177 of 232 placed references have LCSC part
numbers, and 55 references are four explicit consignment lines.

| Consignment line | Qty | Exact part | Condition |
|---|---:|---|---|
| SW1–SW52 | 52 | Panasonic EVP0AFB65 | Consign exact, or approve C390639 after footprint/height/force check |
| D50 | 1 | Kingbright APT1608SGC | Consign exact, or re-qualify an in-stock green 0603 LED and series resistor |
| U1 | 1 | Waveshare ESP32-P4 module V1.1 / SKU28101 | Consign; no LCSC/JLCPCB catalog match |
| J2 | 1 | JST BM03B-ADHSS-GAN-ETB(HF) | Consign; no LCSC exact match |

The remaining 177 references use the C-numbers in
`popcalc-bom-jlcpcb.csv`; the substitutions and stock snapshot are recorded in
`popcalc-jlcpcb-sourcing.csv` and `JLCPCB_READINESS.md`. Recheck every line in
the JLC assembly viewer immediately before payment. The 2026-11-12 stock figures
are not a reservation.

## Sign-off

- [ ] Design owner accepts the performance waivers above.
- [ ] Mechanical owner confirms the SW53 service opening and component heights.
- [ ] Fabricator confirms the 0.1191 mm impedance geometry and DFM.
- [ ] Sourcing owner approves the LCSC/assembly BOM and the four consignment
      lines.
- [ ] Consignment parts received and matched to the BOM quantities.
- [ ] Bare-board fabrication released.
- [ ] Assembly released only after the sourcing sign-off and consignment
      receipt.

Until these are signed, the board is a **fabrication release candidate**, not a
fully qualified product.
