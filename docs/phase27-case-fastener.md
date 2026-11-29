# Phase 27 case-fastener candidate verification

24 October 2026. **Retain the existing Westfield WF79382 lead for review; do not approve it yet.** The native fit correction executed successfully at 195 parameters/1,517 timeline entries; later USB opening work brings the current model to 1,526 entries and is being revalidated separately. No PCB or production schematic changes are part of this fastener review. This is the same M1.6×10 candidate already used by the Phase26 construction script (archive reference `../hardware/mechanical/fusion360/Phase26Prototype/scripts/engineer_shell_fastening.py`), not a new fastening architecture.

## Exact candidate and current availability

[Westfield WF79382](https://www.westfieldfasteners.co.uk/Bolts-Screws-Metric/Machine-Screw-Pozi-Pan-M1.6x10-A2-Stainless.html): A2 stainless, M1.6×0.35 metric **machine thread**, 10 mm under-head length, **PZ0/Type Z** pan head. The [supplier dimensional specification](https://www.westfieldfasteners.co.uk/Standards/ScrewBolt-PoziPan-M.pdf) provides tolerances; the family page's ISO7045/DIN7985Z shorthand alone does not establish maximum dimensions.

The supplier's own public stock/pricing lookup, retrieved 24 October2026, reported **830 in stock**, sachet4 **£0.99 ex VAT / £1.19 inc VAT**; eight **£1.98 ex VAT / £2.38 inc VAT**, excluding delivery. The quantity6 lookup also returned in stock at £1.48 ex/£1.78 inc, but the advertised sachet4/eight route is the clearer procurement proposal for six fitted plus two spares. No order, basket addition, RFQ or supplier message was made. Prices/stock are snapshots, not a reservation. The old generic page's £0.00 placeholder remains invalid as a cost.

## Supplier bounds and original fit problem

The supplier PDF's M1.6 column was visually inspected. It gives head diameter **2.90–3.20 mm**, head height **1.18–1.42 mm**, pitch **0.35 mm**, under-head unthreaded allowance **a≤0.7 mm**, and head-to-shank bearing-transition allowance **da≤2.1 mm**. For nominal length10, the length table gives **±0.29 mm**. Its drawing distinguishes head height, bearing transition, neck fillet and under-head length.

| Existing model allocation | Supplier bound / consequence |
|---|---|
| Recess Ø3.4 mm | With maximum Ø3.2 head, only **0.10 mm radial clearance** before manufactured-hole error, finish and misalignment |
| Head seat Z12.5; exterior Z14 | Maximum head top **Z13.92**: only **0.08 mm** remaining, versus nominal model's0.20 mm |
| Under-head screw10 mm | Actual length9.71–10.29 mm → tip **Z2.79–2.21** at nominal seat |
| Script pilot floor Z2.2 | Longest tip has only **0.01 mm nominal bottoming margin**; seat/pilot/length manufacturing variation can consume it |
| Boss join Z7.1 | Gross overlap4.31–4.89 mm; incomplete threads/tip/runout reduce effective engagement |
| Through bore Ø1.8 mm | Check actual under-head transition/fillet against the seating edge; the straight Ø1.6 model does not represent the permitted neck envelope |

These calculations use the existing script's dimensions. They are not substitutes for measuring each current native solid and cut. In particular, `da≤2.1` is a bearing-transition limit, **not proof of a2.1 mm cylindrical shank or an established collision**. Do not automatically enlarge the bore or modify the model based on this bound.

## Native Fusion candidate correction

The native candidate correction retains all six fixing sites, the same screw, the Ø3.4 mm head recess and the Ø1.25 mm front pilot. It proposes:

| Parameter or feature | Original | Proposed candidate |
|---|---:|---:|
| Head bearing-seat Z | 12.50 mm | **12.35 mm** |
| Front pilot floor Z | 2.20 mm | **1.80 mm** |
| Front pilot depth, to unchanged Z7.10 join | 4.90 mm | **5.30 mm** |
| Rear clearance bore | Ø1.80 mm | **Ø2.30 mm** |
| Rear root-web top Z | 12.50 mm | **12.35 mm** |
| Rear root-web depth, from unchanged Z7.10 join | 5.40 mm | **5.25 mm** |
| Candidate head-height check | Nominal1.30 mm | **Maximum1.42 mm** |
| Candidate shaft-length check | Nominal10.00 mm | **Maximum10.29 mm** |

At these proposed dimensions, the supplier's maximum head reaches **Z13.77**, leaving **0.23 mm** below the Z14 exterior. The longest permitted screw reaches **Z2.06**, leaving **0.26 mm** above the proposed Z1.80 pilot floor. The shortest permitted length9.71 mm reaches Z2.64; gross engagement to Z7.10 is **4.46–5.04 mm**, before allowance for incomplete threads and the tip. These are nominal-seat calculations using supplier screw limits, not full manufacturing tolerance margins.

For the **minimum Ø2.90 mm head** over the proposed Ø2.30 mm bore, the ideal flat bearing annulus is `π/4 × (2.90² − 2.30²) = 2.45 mm²`. The nominal radial bearing width is only **0.30 mm**. This ideal area does not establish allowable clamp load: under-head geometry, the printed seat, eccentricity, surface quality and material deformation can reduce useful contact. The proposed Ø2.30 bore gives a nominal0.10 mm radial allowance to the supplier's `da≤2.1` transition bound; verify the actual profile rather than treating that bound as a solid cylinder.

The native correction passed the stated closed-state interference checks: all 91 included physical parts, plus all six maximum-head/maximum-length candidate screw paths against the assembly excluding intentional front-pilot thread engagement. Only the front and rear shells changed among those 91 physical parts; the other 89 preserved their bounds and volumes. The initial attempt exposed root-web material above the lowered seat; tying web height to the seat removed that interference. Failed intermediate runs are not passes. See `Phase27Prototype/reports/case-fastener-fit.json` and the preserved incoming archive on `D:\popcalc-offload\phase27-fastener-fit\`. The battery model, the 44 outstanding PCB switch coordinates, and all PCB geometry/electrical design remain unchanged by this correction. Current-model motion/export checks are recorded separately; these nominal checks do not qualify the fastener.

## Conditions before approval

1. Inspect all six current native screw paths, pilot floors, bearing seats and case-boss joins. Include the longest permitted tip, tallest head and an actual supplier/sample neck profile. Do not count intentional thread engagement as clearance.
2. Select the printed/machined substrate and process. A **Ø1.25 mm printed hole is not an M1.6 internal thread**. Establish a suitable tapping/finishing or separately approved fastening process; this machine screw is not a validated self-tapper. The existing3.6 mm boss and its root ribs need coupon torque, pullout, cracking, creep and repeated-service tests.
3. Test PZ0 driver access and actual tool nose/shaft at every recess. A driver designation does not guarantee that its holder fits the3.4 mm opening. No tightening torque is established.
4. Validate the proposed0.26 mm bottoming and0.23 mm head margins against actual native geometry and the selected manufacturing process. The proposed correction improves the original0.01/0.08 mm nominal margins but does not close the tolerance/strength gate. Keep the0.10 mm radial head-to-recess clearance under review. Do not silently shorten the screw, thin the case or add unqualified inserts. Account for rear-surface curvature/fillets near the actual sites.

A generic M1.6 DIN912 cap screw would not solve the1.5 mm head budget; ISO14580 cannot be assumed to supply an interchangeable M1.6×10 part. The bounded alternative check found Accu's SIP-M1.6-10-A2 machine screw with the same1.42 mm maximum head, and did not establish an availability/fit advantage. No substitution is proposed.

## Evidence

[Initial supplier/baseline evidence](../hardware/rev1/proposals/phase27-case-fastener/review.json), [public sale-quantity/stock response](../hardware/rev1/proposals/phase27-case-fastener/public-sale-quantities.txt), and [eight-piece price response](../hardware/rev1/proposals/phase27-case-fastener/public-price-8.txt). The initial machine-readable record retains the original dimensions; it is not evidence that the new native correction has passed. The supplier drawing/PDF are cached alongside with hashes; no CAD models were authored outside Fusion.

**Status: exact purchasable candidate and native nominal-fit correction verified; procurement, manufacturing tolerances and mechanical fastening approval remain pending.** No physical fitting, strength test or purchase occurred.
