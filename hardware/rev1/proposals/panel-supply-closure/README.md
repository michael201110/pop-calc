# TPS63802 panel logic rail candidate — 26 October 2026

**Isolated review proposal; no production or shared-library edits.** One TPS63802DLA rail is a credible candidate for a dedicated nominal 3.15 V supply for the current touchscreen engineering target, HOTHMI `TFT-H035B22WVIST7C20 V3-1`, from the 2.85–4.4 V planning input. The production BOM records this as the touchscreen target; the supplied revision remains unconfirmed. The earlier 8N20 non-touch lead is superseded. The 300 mA figure is only a review envelope; it is not a panel maximum or a demonstrated device operating guarantee at every corner. Do not populate or promote before approval and panel current/sequence data.

## Touchscreen rail contract

HOTHMI's family drawing identifies the 7C20 V3-1 capacitive-touch variant (physical p. 6) and gives a 20-pin map and reference circuit (physical pp. 10–11). Its published voltage windows are VCI = 3.0–3.3 V (the conservative intersection of the 3.0 V drawing floor and the reference-circuit 3.0 ±0.3 V value), IOVCC = 1.7–3.3 V, and CTP_VDD = 3.0 ±0.3 V. The candidate's static 3.108–3.192 V divider/reference/bias screen fits those windows before unbounded load, line, and transient errors. This is a voltage-compatibility check only: HOTHMI does not publish normal-operation maximum steady-state or inrush currents for VCI/IOVCC, and the proposal does not establish whether those rails should be tied together, their sequence, or touch-controller back-power behavior. Confirm those points for the supplied 7C20 revision before assigning the candidate to panel pins 5–7. The drawing's panel VCI/IOVCC current table (physical p. 14) has no populated current values.

Source: [HOTHMI 3.5-inch ST7701S family drawing](https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf), physical pp. 6, 10–11, 14. The exact 7C20 V3-1 model also appears as the current engineering target in `hardware/rev1/bom.csv`; stock and delivered revision are not confirmed.

## Candidate circuit

### Component sourcing and effective-input-capacitance follow-up

The isolated review now assigns evidence-supported exact review MPNs and footprints: Coilcraft `XFL4015-471MEC` (0.47 µH; XFL4015 recommended land pattern); Murata `GRM188R61A106ME69D` twice (10 µF, 10 V, X5R, 0603) for input and `GRM188R60J226ME15J` (22 µF, 6.3 V, X5R, 0603) for output; Vishay `TNPW060353K0BEEA` and `TNPW060310K0BEEA` (53 kΩ/10 kΩ, 0.1%, 0603) for feedback; and `TNPW0603100KBEEA` (100 kΩ, 0.1%, 0603) for EN pull-down. Passives use the corresponding KiCad 0603 footprints; the inductor uses a proposal-local land pattern based on Coilcraft's recommended pattern. These are review selections only, not approved for production. Verify current availability and purchasing suffix at order time.

TI's 4 µF minimum input capacitance is effective capacitance. The two 10 µF input capacitors provide 20 µF nominal; an illustrative screen using −20% tolerance and 50% DC-bias reduction gives 8 µF aggregate before other losses. This exceeds 4 µF on that rough screen, but the actual effective capacitance at operating bias and temperature remains unverified. The 22 µF output capacitor's analogous 22 µF × 0.8 × 0.5 screen gives 8.8 µF against TI's 7 µF output minimum; it does not establish actual temperature, transient or layout performance. Panel current, sequencing, converter stability and actual fit remain unresolved. Sources: [TI TPS63802 datasheet](https://www.ti.com/lit/ds/symlink/tps63802.pdf), [Coilcraft XFL4015 datasheet](https://www.coilcraft.com/getmedia/84927b8b-f089-421b-a7f4-a0fa23afe908/xfl4015.pdf), [Murata 10 µF capacitor listing](https://www.digikey.co.uk/en/products/detail/murata-electronics/GRM188R61A106ME69D/5027560), and [Murata 22 µF reference sheet](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J226ME15-02A.pdf).

Murata also lists a 22 µF, 10 V X5R 0603 alternative, [GRM188R61A226ME15D](https://www.digikey.com/en/products/detail/murata-electronics/GRM188R61A226ME15D/5026394). Its higher voltage rating alone does not establish its effective capacitance at 3.15 V. Obtain part-specific bias/temperature data before comparing or changing the review selection; neither capacitor is qualified against the 7 µF minimum yet.

The native schematic is [panel-supply-review.kicad_sch](../../../../docs/kicad-history.md#review-projects). U601 uses a locally embedded review symbol derived from KiCad's generic 10-pin pin layout; names and numbering follow TI's datasheet. It is assigned a candidate-only land in `TPS63802_Review.pretty`; the symbol and footprint libraries are local to this isolated proposal.

```text
PANEL_PRE (2.85–4.4 V, switched by existing TPS22919 precursor) ─┬── U601 pin 10 VIN
                                                               ├── U601 pin 1 EN
                                                               ├── U601 pin 2 MODE (forced PWM)
                                                               ├── C601 + C603, 2×10 µF X5R to GND (effective ≥4 µF total)
                                                               └── R603 100 kΩ EN pull-down to GND
U601 pin 9 L1 ── L601 0.47 µH ── U601 pin 7 L2
U601 pin 6 VOUT ──┬── PANEL_LOGIC_3V15_REVIEW
                  ├── C602 22 µF X5R to GND (effective ≥7 µF)
                  └── R601 53.0 kΩ, 0.1% ──┬── U601 pin 4 FB
                                          └── R602 10.0 kΩ, 0.1% to GND
U601 pin 3 AGND ── GND; pin 8 GND ── GND; pin 5 PG ── NC
```

EN follows the switched PANEL_PRE precursor directly; R603 provides a defined low when that precursor is off. It therefore enables when the existing TPS22919 precursor is enabled. This candidate adds no sequencing logic; panel power/reset order remains open. TI specifies EN thresholds and requires EN not to float. `MODE=VIN` forces PWM. TPS63802 includes soft-start and true shutdown load disconnect; it supports reverse current operation while enabled, so this does not replace panel isolation if other rails can backfeed it.

## Output corner screen

The review checker parses R601/R602 values from the freshly exported native netlist, then enumerates independent ±0.1% divider tolerances, TI's ±1% PWM feedback-voltage accuracy, and maximum 100 nA FB input bias as a conservative additive output error. It produces a static screen of approximately 3.108–3.192 V, inside the panel's documented 3.0–3.3 V VCI intersection. This includes no guaranteed load/line shift: the datasheet's 0.1% load regulation and 0.3% line regulation are typical values, not min/max limits. Transient behavior is graph-only. Thus this is a credible candidate but does not close the full output envelope under an unknown panel load or load step.

At 300 mA review load, TI's typical output-capability plot shows ample capability across this VIN window; the 2 A feature headline alone does not guarantee 300 mA at every corner. Require a worst-case load/current and thermal review after panel supplier maximums are known. The current Coilcraft XFL4015-471ME datasheet specifies 3.5 A at 10% inductance drop, 5.4 A at 20% drop and 7.6 mΩ typical DCR, all at 25 °C; these are not guaranteed temperature-corner ratings. TI also lists Toko DFE201612E as a candidate. Both use the nominal 0.47 µH value, but inductance tolerance, current-dependent inductance, thermal performance and layout remain to be checked. C601/C603/C602 require effective capacitance after tolerance/DC bias, not just nameplate value.

## Package contract

U601 is orderable **TPS63802DLAR / TPS63802DLA**, TI 10-pin VSON-HR DLA0010A, 3.0×2.0 mm nominal body, 0.5 mm pitch. Pin map from TI datasheet Figure 7-1/Table 7-1: 1 EN, 2 MODE, 3 AGND, 4 FB, 5 PG, 6 VOUT, 7 L2, 8 GND, 9 L1, 10 VIN. The isolated `TPS63802_DLA0010A_REVIEW` footprint follows TI's p36 example board pattern: pins 1–5 left row at x=−0.9 mm with 0.9×0.25 mm lands; pins 6–10 right row at x=+0.75 mm with 0.6×0.25 mm lands; all at 0.5 mm pitch. The central exposed land is 1.3×0.25 mm at x=+0.55 mm. Both the side pin 8 land and central exposed land are numbered 8 for GND; no pin 11 is invented. TI's p37 stencil pattern is represented by two 0.55×0.25 mm paste apertures with a 0.2 mm gap. The script checks the actual footprint with pcbnew for 11 copper pads, dimensions, pitch, duplicate pad number 8, and the two paste apertures. Physical assembly and layout qualification remain open.

## Native review and evidence

`python hardware/tools/panel_supply_closure_review.py` builds the isolated circuit and footprint, exports a fresh native netlist, checks critical pin/net connections, runs the corner checker on exported divider values, runs pcbnew footprint geometry validation, and writes default and expanded ERC reports outside the repository to `D:/popcalc-offload/panel-supply-closure-20261026/`. Latest validation: 23 pin/net assertions and eight component/footprint assignments passed; 11 converter copper pads including duplicate 8 and two paste apertures passed. Default ERC reports 0 errors/0 warnings. Expanded ERC, with ordinarily disabled categories explicitly enabled, reports 0 errors/2 footprint-filter warnings: the intentionally nonphysical X601 boundary has no footprint, and U601's generic connector-derived symbol filter does not match its review converter land. The inductor's two numbered pads also loaded in native KiCad (`D:/popcalc-offload/panel-inductor-native.json`); this checks pad identity, not solderability or physical fit. ERC is a document/connectivity check only. Pin 5 PG is explicitly NC. X601 is a nonphysical power boundary, excluded from BOM/board.

**TPS63802 native pin map:** U601 pins 1 EN, 2 MODE, 3 AGND, 4 FB, 5 PG, 6 VOUT, 7 L2, 8 GND, 9 L1, 10 VIN. The exported connectivity checks MODE=VIN=EN=PANEL_PRE, EN pull-down, FB divider, L/C paths, grounds and NC PG.

Only primary TI source used: [TPS63802 datasheet Rev. D](https://www.ti.com/lit/ds/symlink/tps63802.pdf), pp. 1, 4–7, 17–20, 28, 35–37. It specifies 1.3–5.5 V operating input, startup above 1.8 V, adjustable 1.8–5.2 V output, forced PWM, integrated soft-start, feedback accuracy ±1% in PWM, 500 mV nominal FB, FB current up to 100 nA, low-side divider resistor ≤100 kΩ, 4 µF effective input and 7 µF effective output minimum at this setpoint, 0.37–0.57 µH inductance, and shutdown load disconnect. 2.85 V startup/input clears the stated floors; 4.4 V is below 5.5 V. The package pages were rendered and visually inspected to verify the land and stencil geometry before creating the isolated footprint.

**Disposition:** keep TPS63802 as a viable isolated candidate for panel logic supply review. The static precision screen supports further evaluation. It is not approval-ready for production because guaranteed line/load/transient bounds at actual panel load and supplier maximum VCI current are unavailable, and downstream sequencing/backfeed policy is unspecified. No panel maximum current is claimed.
