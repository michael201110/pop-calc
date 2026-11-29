# Isolated motor-logic correction — not production

This editable KiCad circuit corrects errors in the earlier integration netplan. It does not alter the production schematic, assign GPIOs, power a motor or implement an independent motor safety latch. All three ICs are **unapproved candidates**. The single project plan remains `docs/phase27-prototype-completion.md`.

- **Direction:** TI SCES693I Table7-1 requires DIR1/2/3 HIGH for host-to-driver channels; DIR4 LOW returns the conditioned fault. OE HIGH disables all channels. The previous straps were reversed.
- **Slow inputs:** the existing18kΩ/10nF shared EN/FAULT study has180µs RC time constant. Ideal30–70% rise is152.51µs, averaging115,541ns/V at3.3V, versus the AVC's recommended5ns/V limit. This screening calculation excludes loading/tolerances and rejects direct attachment. U902 is a proposed SN74LVC1G17DBVR Schmitt conditioner; its output drives B4, never the shared raw EN/FAULT node. U903 similarly conditions the OE request's passive release. Loaded output-edge compliance still requires verification.
- **Bias:** host STEP/DIR/STBY requests default LOW; both raw and conditioned disable default HIGH; the host fault reads LOW while translation is disabled. The side button is normally open to GND with a pull-UP to the actual host domain. A pull-down to GND on that contact would produce no useful state change.
- **Footprints:** project-local TI example lands reproduce PW0016A and DBV0005A copper dimensions/numbering. Stock KiCad footprints are valid alternative geometries, not identical manufacturer examples. PW has16 lands and no exposed pad. Courtyards are provisional assembly reserves; no DFM release or physical fit is implied. Passives and switch MPNs/footprints remain intentionally unselected.

The AVC/PW proposal differs from the earlier AXC/RSV candidate: both family and package are different. Do not transfer AXC's explicit arbitrary-order supply sequencing claim to AVC, or RSV pin numbers to PW. The two proposed Schmitt buffers add parts and need owner approval; an alternative conditioned input/translator architecture may be preferable after pin and power decisions.

## Power and safety boundaries

| State | Intended behavior / remaining limit |
|---|---|
| Both rails valid, disable HIGH or host high-impedance | Translation disabled; downstream requests biased LOW. Independent hardware motor inhibit is still required. |
| Both rails valid, disable LOW | Three outbound requests and one fault return; STEP stays LOW until the final readiness/permit policy is satisfied. |
| A rail at GND, B valid | AVC specified isolation; B-powered fault conditioner must meet the translator's Ioff limits. Whole-system power/backfeed testing remains pending. |
| B rail at GND, A valid | AVC specified isolation; downstream request pulls remain LOW. No motor permit may be inferred from GPIO state. |
| Rail ramp, brownout, reset or sleep | No guaranteed logic prediction from the static table. Qualify actual VO4 voltage/capacitance/current budget and GPIO defaults, assert disable before loss, and retain an independent default-off latch/timeout. |

SN74LVC1G17 operation requires at least1.65V. The1.8V study rail must remain within its allowed range; a rail called3V3 is not evidence that the processor IO bank is3.3V. Nominal passive values are studies, not completed leakage/temperature/RC budgets. Neither pull-ups nor Schmitt buffers isolate an actively driven signal. EN/FAULT auto-retry, endpoint failures, obstruction current, bounded drive and power-off holding remain open in the existing stepper proposal.

## Actual checks and reproduction

```powershell
python hardware/tools/phase27_motor_logic_review.py
python hardware/tools/phase27_motor_logic_review_test.py
```

Executed checks: actual native schematic netlist/ERC/SVG export;16 translator pin/net assertions;128 static cases over two rail-at-GND states, disable and four data bits; numbered copper verification by KiCad's native footprint loader; and12 injected wiring faults rejected by the netlist contract. The static model is neither analog simulation nor physical testing. It does not model a brownout as a clean zero.

The generator checks all23 protected production files before and after. It never creates or saves a PCB. Boundary connectors X901–X903 are nonphysical review objects. R910/C905 represent the existing driver's shared RC and must not be duplicated when integrating. Proposed driver-side pulls overlap existing R608–R610 responsibilities; reconcile once, do not populate twice. The raw motor STBY signal remains a **request**, with the separate safety permit unresolved.

Primary evidence: [TI AVC datasheet](https://www.ti.com/lit/ds/symlink/sn74avc4t774.pdf), [TI Schmitt buffer datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), [TI AXC comparison](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf). Source hashes/page records, raw commands, exported nets and rendered schematic are in `evidence/`. Manufacturer PDF caches and page images stay on the SD card.
