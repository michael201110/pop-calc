# Motor maximum-on and fault-latch review candidate

**UNAPPROVED ISOLATED CIRCUIT — NOT A COMPLETE MOTOR SAFETY SYSTEM.**

This native editable KiCad sheet adds a real timer/latch/gate candidate to the existing driver/interface studies. It changes no production schematic, GPIO, PCB or Fusion geometry. No power, flashing or physical motion is performed. All16 physical study parts have unassigned footprints pending exact land/height/sourcing review; they do not change the production ten-gap count. The master completion plan remains authoritative.

## Circuit behavior

U1001 is specifically the rising-edge **non-retriggerable LTC6993-1**, not the retriggerable-2. A resistor-programmed positive window is nominal4.194304s. U1002's Q is preset while ARM is LOW and the safety input is healthy. While armed, a safety LOW asynchronously clears Q; restoring healthy cannot set it again. Falling timer output, inverted by U1004, clocks D=0 and latches timeout. U1005 permits only `ARM AND Q AND WINDOW`.

The input to this block is the existing translator's qualified3.3V STBY **request**. Only this block's permit output could feed the driver's STBY input after approval; do not leave the direct request wired in parallel. Driver EN/FAULT remains open-drain and is not driven HIGH by this block. R1006's proposed output pull-down replaces/reconciles the existing driver study pull-down; do not blindly populate duplicates. No numbered GPIO allocation is made.

The independent timer can expire while the MCU/UI is frozen. Repeated ARM edges within an active pulse cannot extend that pulse. An explicit LOW→HIGH ARM sequence after the old window ends is required for a full new window. Firmware must not re-arm automatically after faults; arbitrary malicious re-arm commands are not prevented by this circuit.

**Usability tradeoff:** this timer has no cancel/reset pin. Disarming stops the motor through the AND gate but does not reset its remaining window. An immediate reverse/restart therefore has only the old remaining budget. The model regression explicitly reproduces this. Before adoption, choose either a verified window-idle handshake/guard interval in the future backend, or a different documented non-retriggerable timer with an explicit clear input. No extra GPIO, waiting policy or replacement part is silently adopted. The existing `CameraMotion` interface is not yet adapted to this candidate. This prevents treating a clean ERC as proof of application compatibility.

## Interfaces still missing

`SAFETY_OK_FAST` is a **qualified-input boundary**, not an implemented sensor circuit. It must be actively healthy only when the selected direction's endpoint allows motion, the endpoint combination is valid, supply/supervisor is healthy, and the chosen driver/obstruction policy permits motion. Its pull-down makes an open boundary inhibit. Do not connect a raw bouncing switch, RC fault node or a1.8V GPIO directly: input level, edge, filtering, source impedance and fail-safe wiring need actual design. An open-drain aggregation pulled HIGH would not by itself preserve this open-wire policy.

Direction must stay fixed throughout an armed stroke. Two sensors, their mechanical overtravel, appropriate directional gating, independent obstruction/force sensing or mechanical force limiting, driver auto-retry inhibition, motor power absorption and actual maximum safe energization are **not resolved**. Stepper stall can occur at regulated current without an overcurrent fault. A4.36s cutoff does not establish pinch safety.

## Timing and power limitations

- `RSET=100kΩ`, `DIV top=1MΩ`, `DIV bottom=887kΩ`, all1% study values, follow the manufacturer's positive DIVCODE7. Divider initial tolerance corners fit the specified ratio band and≤500kΩ driving impedance.
- Nominal window4.194304s; a screening budget using timer full-temperature±3% and initial RSET±1% gives about4.02779–4.36334s. **Do not use the tighter25°C±2.3% headline as a full-temperature bound.** Resistor TCR/aging, start/propagation delays, actual load and supply transients are outside that calculation.
- Timer supply requires2.25–5.5V. This is a3.3V-domain candidate, not suitable for direct1.8V powering. Five local100nF bypass provisions are included; exact capacitor/resistor MPNs and derating remain pending.
- ARM must remain LOW until supply/DIV/timer readiness and clean safety inputs are established. The timer's startup figure depends on RSET and supply/DIV settling; a headline500µs is not a universal guaranteed ready time. Missing startup triggers must produce no motion, not an automatic retry.
- At stable logic states `PRE_N=ARM OR NOT SAFETY_OK`, `CLR_N=SAFETY_OK`. Simultaneous asynchronous assertion is excluded at stable points. Propagation races can still briefly violate that condition while disarmed; ARM gates the motor off then. Recovery/removal, input transitions coincident with timeout/arming, output-edge loading and startup/brownout behavior require delay analysis and scope tests. The zero-delay model does not prove them safe.
- Unpowered logic relies on the Ioff/output-pull policy, not an inferred HIGH/LOW logic state. Qualify leakage, rail collapse/reset ordering and the actual STBY thresholds. A clean3.3V supervisor/reset source is still required at the boundary.

**Specific single-fault rejection:** ADI's SET description says an active output pulse can continue indefinitely when ISET drops below approximately500nA. An open RSET can therefore defeat the independent time bound while ARM stays HIGH. The model includes that counterexample and shows the permit remaining HIGH until an independent safety-input trip. This is not hidden behind the passing test count: the candidate is **not recommended as the sole fault-tolerant maximum-on protection**. Resolve this fault mode, the lack of clear input and the complete endpoint/force policy before selecting it.

Other single-point timer, latch, gate or driver short/stuck-HIGH faults are not tolerated either. This is not a redundant or certified functional-safety circuit. A final architecture review may replace it with a smaller suitable integrated solution; these parts are not production commitments.

## Verification and next decision

```powershell
python hardware/tools/phase27_motor_permit_review.py
```

This generates/checks the actual schematic netlist/ERC/SVG,30 connected IC terminals and timing corners, then runs13 ideal logic-model tests including frozen-MCU expiry, rapid retriggers, fault-clear behavior, deliberate re-arm, the open-RSET counterexample and eight injected wiring errors. Test logs clearly identify the model as discrete-event logic, not analog simulation, gate-delay proof or physical testing. The exported schematic must also be visually reviewed. No native-land verification is claimed: footprints remain unassigned.

Approval scope when complete: choose the timer/latch architecture and exact parts **after** endpoint/obstruction policy, supply/reset/partial-power behavior, safe time/force, package/height, sourcing/cost and physical fixture results are reviewed. The next physical fixture should use a logic load in place of a motor first. Hold ARM HIGH and stop MCU execution; measure cutoff at the timer's worst-case budget. Pulse the safety input and restore it while ARM stays HIGH; the output must remain LOW. Test deliberate disarm/re-arm, rail ramps, open wires and coincident edges before attaching any motor. Do not energize the calculator automatically.

Primary sources: [Analog Devices LTC6993 RevF](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6993-6993-1-6993-2-6993-3-6993-4.pdf), [TI LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), [TI LVC1G32](https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf), [TI LVC2G04](https://www.ti.com/lit/ds/symlink/sn74lvc2g04.pdf), [TI LVC1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf). Source records/cache outcomes accompany the review. No purchasing, production adoption or hardware qualification occurred.
