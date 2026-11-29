# Rev1 four-layer stackup — JLCPCB 1.0 mm standard JLC3313

Four copper layers on **one unified PCB are approved and final for Rev1**, unless the designer explicitly revisits the decision. Nominal finished thickness is the **JLCPCB 1.0 mm class**, subject to factory verification and Fusion fit. The encoded stack is 0.9992 mm copper/dielectric and 1.0192 mm including mask. It is 0.6 mm thinner than the previous provisional 1.6 mm allocation, so mechanical fit, connector heights, cartridge clearance and Fusion geometry must be rechecked. The designer retains all placement and routing. No copper geometry was added.

| Layer | Native type | Intended use after manual layout |
|---|---|---|
| F.Cu | signal | Components and preferred high-speed routing |
| In1.Cu | power | Continuous GND reference; no signal traces or deliberate splits |
| In2.Cu | mixed | Power distribution and appropriate low-speed routing |
| B.Cu | signal | Keypad, signals and supplementary routing |

These roles do **not** create planes or assign nets. Both inner layers remain empty. All existing component sides and positions, including the rear-mounted module, are preserved.

## Native physical budget

The native stack now follows the JLCPCB 4-layer 1.0 mm JLC3313 allocation:

| Entry, top to bottom | mm |
|---|---:|
| F.Mask | 0.010 |
| F.Cu | 0.035 |
| Prepreg1 (3313) | 0.0994 |
| In1.Cu | 0.0152 |
| Core | 0.700 |
| In2.Cu | 0.0152 |
| Prepreg3 (3313) | 0.0994 |
| B.Cu | 0.035 |
| B.Mask | 0.010 |
| Total including mask | **1.0192** |
| Copper + dielectric only | **0.9992** |

Material values are from JLCPCB's impedance stackup page: 3313 prepreg Dk4.1, FR-4 core Dk4.6. Df0.02 is still a provisional placeholder, not a manufacturer value. Copper finish is unselected (`None` in the native file) and `dielectric_constraints no` remains. Confirm the current JLCPCB order code, pressed thickness/tolerance, copper weights, finish and DFM at order; do not release this as a manufacturing specification.

## Fabrication recommendations

[JLCPCB's impedance page](https://jlcpcb.com/impedance) lists the 4-layer 1.0 mm JLC3313 stack as 0.035 mm outer copper, 0.0994 mm 3313 prepreg, 0.0152 mm inner copper and a 0.70 mm core. The native file now encodes those values. The 1.0 mm class is offered with 1 oz outer / 0.5 oz inner copper. Confirm the current order code, pressed thickness, copper/plating convention, mask, finish and finished tolerance before ordering; the page values do not by themselves prove an exact finished 1.0 mm thickness.

[PCBWay's official capability table](https://www.pcbway.com/capabilities.html) offers four-layer FR4 at 1.0 mm and lists a standard thickness tolerance of about +/-10% for boards at or above 1 mm. It is an alternative for a stack/DFM request, not a source of interchangeable JLCPCB geometry. The 1.0 mm tolerance example spans about 0.90-1.10 mm; use the actual agreed maximum for Fusion/cartridge and connector fit. General capabilities are not approval of this particular footprint or assembly process.

No fabricator is selected by this change. Obtain the exact laminate/Dk/Df at relevant frequency, pressed dielectrics, finished copper, mask, thickness tolerance, etch/registration limits, drill/annulus limits, impedance coupon tolerance and stencil/assembly agreement. Do not select trace width/gap by copying another stack.

## Manual routing constraints

[Espressif's P4 layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) supports top-signal / ground / power / bottom-signal and specifies MIPI100Ω±10%, intrapair mismatch≤10 mil and interpair mismatch≤30 mil, with continuous reference and return treatment at transitions. These are targets, **not verified widths or a qualified module-to-flex path**. Reconcile endpoint and module/cable requirements before applying an end-to-end budget.

- Prefer F.Cu MIPI/USB above uninterrupted In1 GND; separate them from switching fields. Derive impedance geometry using the JLCPCB 1.0 mm 3313 stack (0.0994 mm prepreg, Dk 4.1) and actual interface requirements. No geometry has been calculated or installed here.
- B.Cu is nearest In2. Split power domains or low-speed traces on In2 are **not an automatic high-speed reference**. Plan a valid reference corridor or a deliberate transition to F.Cu. Rear-module escape and return vias need manual design; no vias were added.
- Size power paths and via arrays for qualified loads, copper and allowable temperature/voltage drop. Keep TPS63070/BQ24074 critical loops local and feedback away from switching noise. A signal minimum is not a power-current rating.
- Preserve current rules. If future impedance geometry conflicts with the existing0.2 mm track/clearance rules, approve a properly scoped resolution before routing; do not lower global rules by assumption.
- All49 existing per-key footprint rule areas are unchanged, including their original layer applicability. They were **not extended onto the new inner layers**. Review that scope before manually routing beneath keys.
- MicroSD remains removed; approving four layers does not revive its retired five-IC proposal. Additional NOR is still a separate unapproved schematic proposal.

## TPS63070 clearance gate remains open

Keep `popcalc:Texas_RNM0015A_TPS63070_2.5x3mm` unchanged. The [TI RNM0015A drawing](https://www.ti.com/lit/ds/symlink/tps63070.pdf) produces the existing0.15 mm local gap, below the project's0.20 mm custom clearance rule. Four layers do not change it. U4 is not currently placed, so clean live geometric DRC does not close this gate.

Require factory confirmation of copper/mask tolerances and assembly process, then designer approval of a **local U4 pad-to-pad rule** limited to the demonstrated pad pairs/footprint. Keep general track/pad clearances and re-run positive/negative-control fixtures plus final-board DRC. **No exception, waiver or footprint shrink is applied now.**

See conversion report (archive reference `four-layer-conversion.md`) and [current machine-readable stack](../rev1/stackup.json). Rev1 remains **DESIGN IN PROGRESS**.

## Historical preliminary stack study — superseded

The previous study below is retained for reference. Its six-layer/split-board choices and thickness allocations are not the current Rev1 decision.

**Assumed engineering stack, no fabricator quote or controlled-impedance approval.** All candidates retain 1.6mm total thickness from the mechanical model. Changing thickness requires a new full seating/insertion check.

Four layers provide outer signals and two nearby reference/power layers at lower fabrication cost. Six layers provide two ground references and another routing/power layer for the compact module escape, DSI/CSI, storage and power domains; more layers do not solve unqualified connector pinouts. Main selects six provisionally, daughters four. Keyboard/USB/service may later use two layers if complete routing, EMI and return-current review supports it; no such reduction is assumed now.

| Main order, front to rear | Function | Assumed thickness mm |
| --- | --- | --- |
| F.Cu | Signal / limited local power | 0.035 |
| Dielectric | Prepreg | 0.120 |
| In1.Cu | Continuous GND reference | 0.035 |
| Dielectric | Core/prepreg, fabricator to define | 0.220 |
| In2.Cu | Power / low-speed signal | 0.035 |
| Dielectric | Core | 0.710 |
| In3.Cu | Low-speed signal / power | 0.035 |
| Dielectric | Core/prepreg, fabricator to define | 0.220 |
| In4.Cu | Continuous GND reference | 0.035 |
| Dielectric | Prepreg | 0.120 |
| B.Cu | Module escape / signal / power | 0.035 |

Six 35µm copper layers + 1.390mm dielectric = 1.600mm nominal. Four-layer assumption: F.Cu 0.035 / dielectric0.180 / In1.Cu0.035 / dielectric1.100 / In2.Cu0.035 / dielectric0.180 / B.Cu0.035 =1.600mm. For daughters initially reserve In1 for GND, In2 for power/GND as routing requires; use solid reference for a routed USB pair. These numbers are illustrative material allocations, not guaranteed finished copper, resin content, Dk/Df, mask thickness or laminate availability. The native files encode layer count/thickness, not a qualified impedance stack.

Obtain a fabricator stack with finished tolerances, copper weight/plating, Dk versus frequency, mask, minimum drill/aspect ratio and impedance coupon process. Espressif specifies MIPI differential100Ω±10% and USB90Ω±10% in its [P4 layout guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html). These are interface targets, not trace widths. No pair width/gap or length/skew guarantee is assigned until that stack and the complete module→connector→cable path are modeled. Module-internal lengths also need consideration; carrier trace equality alone is not end-to-end equality.

Do not split a reference plane under high-speed traces, cross power-plane gaps, or treat an empty declared ground layer as connected copper. Native previews have **zero zones and zero tracks**. Ground continuity, current capacity, impedance, EMI and dielectric rigidity are therefore unverified. Relative cost: six-layer main is expected to cost more than four-layer at a given supplier; actual panelisation/minimum order dominates this one-off and needs RFQ.
