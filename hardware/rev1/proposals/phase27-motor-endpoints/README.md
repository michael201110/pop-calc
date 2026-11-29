# Camera endpoint input study — isolated, unapproved

**25 October packaging follow-up:** actual part/force/native-Fusion findings (archive reference `../../../../docs/phase27-stepper-driver.md`) now constrain this proposal. The legacy exact D2LS variants are NO, not NC; D2F microload/force remains unqualified. Hall sensing requires a different harness/startup/power policy, not a contact substitution. Four envelope trials do not approve a sensor or mounting position. Derived native reopen passes; its STEP comparison is partial and blank capture is rejected. No changes to this isolated circuit or production architecture are implied.

This is a real editable KiCad study of the missing direction/endpoint input to the existing timer/fault latch. It does **not** adopt NC switches, connectors, GPIOs, a motor, power rail or new production architecture. All18 study footprints remain unassigned. Obstruction/force sensing and a power-good supervisor are **not implemented** by this block.

## Circuit and physical polarity

SW1201/SW1202 represent **normally closed** contacts: closed while clear of their corresponding stop, open when that stop is reached. A qualified3.3V feed passes through each contact and a1kΩ series study resistor to its raw return. Each return has a10kΩ pull-down and1nF shunt study capacitor; missing contact feed or an open return wire therefore tends toward LOW. These are study values, not selected/derated passive parts or qualified harness protection.

The proposed SN74LVC2G17DBVR conditions the two returns. The Nexperia **74LVC1G157GW** selects the appropriate conditioned clear signal: `DIR=HIGH` selects upper/extend, `DIR=LOW` selects lower/retract. The SN74LVC1G11DBVR combines that result with the already conditioned driver-fault status and a separately qualified `POWER_FORCE_OK_FAST_H` boundary to drive `SAFETY_OK_FAST`.

The Nexperia part is TSSOP6/SOT363-2; it is **not** a TI part or a DBV footprint. Final packing/order suffix, land pattern, height, stock and price are pending. Its pins are1=I1,2=GND,3=I0,4=Y,5=VCC,6=S. TI's dual buffer pins are1=1A,2=GND,3=2A,4=2Y,5=VCC,6=1Y. No footprint substitution is implied by common six-pin numbering.

| Upper contact clear | Lower contact clear | Extend request | Retract request |
| --- | --- | --- | --- |
| HIGH | HIGH | Allowed by endpoints | Allowed by endpoints |
| LOW | HIGH | Inhibited | Recovery away possible |
| HIGH | LOW | Recovery away possible | Inhibited |
| LOW | LOW | Inhibited | Inhibited |

Driver fault or missing power/force permit inhibits every row. An open wire is **not distinguished from a reached endpoint**. The intentional policy permits movement away from the affected end after an explicit disarm/new command; it does not diagnose the cable as healthy. A short across a contact or a return shorted to the feed can falsely indicate clear and defeat that endpoint. Stuck-HIGH buffers, mux/gate faults, shared rails, wrong motor polarity or swapped endpoint wiring are not generally tolerated.

## Review-only connection contract

These aliases describe intended review boundaries, **not wires added to production**:

| This study / timer boundary | Existing reviewed source or destination |
| --- | --- |
| `DRIVER_DIR_3V3`, U1202.6 | Motor-logic U901.13 `DRIVER_DIR`, also stepper U601.1 `DRIVER_DIR_3V3_BOUNDARY` |
| `DRIVER_FAULT_FAST_N`, U1203.3 | Motor-logic Schmitt U902.4 `FAULT_FAST_N`; **never** attach directly to raw shared driver EN/FAULT |
| `SAFETY_OK_FAST`, U1203.4 | Timer latch U1002.6 active-low clear and U1004.3 fault conditioning in the existing timer studies |
| Timer `ARM_3V3` | Motor-logic U901.12 `DRIVER_STBY_REQUEST` |
| Timer `MOTOR_PERMIT_H` | Stepper U601.14 `STBY_3V3_PERMIT_BOUNDARY`; remove/reconcile direct request bypass before any approved integration |
| `POWER_FORCE_OK_FAST_H` | **Missing independent hardware source**; do not tie HIGH as a production substitute |
| U1201.6/4 `UP_CLEAR_H` / `DOWN_CLEAR_H` | Optional observations only; these3.3V outputs cannot be assumed safe for the P4 VO4 bank without qualified translation |

Use the exact physical driver-side direction net for both driver and mux. Motor handedness/coil mapping and upper/lower association require physical verification; no new numbered GPIO is assigned. Change direction only while disarmed, observing the actual driver's setup/hold requirements. The latch test shows that changing direction after an endpoint trip cannot restore output while ARM remains HIGH; it does **not** validate changing DIR during active stepping or protect a broken split direction wire.

An endpoint LOW must clear the existing fault latch, rather than only gate STBY combinationally. Contact bounce or restoring healthy does not restart held ARM in the ideal composed model. Explicit disarm then a direction change can permit recovery away. The proposed timers cannot clear their running windows: an early re-arm receives only the remaining overlap, not a new full budget. This usability/reset limitation remains open.

## Electrical and mechanical qualification still required

The nominal contact-open RC constant is10µs, before component tolerances, cable/input capacitance, leakage and thresholds. It is neither a guaranteed trip delay nor mechanical stopping distance. No numeric response-time/force release is made. The TI Schmitt buffers are intended to condition the slow return edges. Although Nexperia describes Schmitt action, its table still gives a maximum recommended input transition rate; loaded buffer edges and DIR transitions must be verified against it. Do not remove conditioning on the strength of the feature-list description alone.

Exact NC contacts or an explicitly reviewed equivalent sensor are still needed, with wetting/current rating, actuation/release travel, force, hysteresis, lifetime, mounting and dimensions. The existing keypad Panasonic and the old KMT0-like **NO** endpoint proposal are not evidence of a suitable NC sensor. Their footprints cannot be reused speculatively. Real trip positions must leave enough travel for electrical latency, driver/coast response, compliance and tolerances before the12mm mechanical limits. No endpoint part was added to Fusion or KiCad production.

Still open: harness connector/polarity, ESD/protection, rail range/loading, threshold/leakage/tolerance budget, brownout/reset/partial-power behaviour, asynchronous latch recovery, propagation/glitches, independent force and power-good source, safe time/force, motor holding/back-drive, stopping distance and physical repeatability. This candidate adds3 ICs and18 physical parts including two generic contacts. Combined with the prior studies it is a sizeable logic design; compare integration/simplification before approving parts. A collection of individually clean ERC sheets does not establish a complete motor safety system.

Primary sources: [TI SN74LVC2G17 RevN](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), [Nexperia74LVC1G157 Rev12](https://assets.nexperia.com/documents/data-sheet/74LVC1G157.pdf), [TI SN74LVC1G11 RevI](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf). Symbol/polarity review is not a manufacturer-land or physical check.

## Executed verification and reproduction

```powershell
python hardware/tools/phase27_endpoint_review.py
python hardware/tools/phase27_endpoint_test.py
python hardware/tools/phase27_verify_j1.py
```

Actual isolated ERC0errors/0warnings,18 IC-terminal checks,32 static direction/endpoint/fault/power cases and11 unittest methods passed. Tests consume the **actual exported netlist**, include10 rejected wiring mutations, and exercise endpoint trips/bounce/reversal against the existing ideal dual-timer latch model. A short-to-feed masking a reached endpoint is explicitly retained as an unsafe counterexample. Model time/logic are ideal; no SPICE, loaded-edge, physical sensor, motor or force test occurred. Actual schematic render was visually checked and saved to `D:/popcalc-offload/phase27-endpoints/review-render.png`. Production schematic, PCB and Fusion archives are hash-protected unchanged.

Before any physical review, use a logic load with the motor/driver disconnected. Verify both endpoint polarities, every open harness conductor, fault-latch retention, disarmed recovery, missing force/power permit, rail ramps and measured transitions. Resolve the remaining hardware architecture and source qualification before motor connection. Do not energise the calculator or charger automatically.
