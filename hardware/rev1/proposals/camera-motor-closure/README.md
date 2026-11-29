# Camera and motor closure — isolated integration review

26 October 2026. **Production integration remains blocked. No motor, driver,
sensor, GPIO mapping, camera connector or supply is adopted by this directory.**
The canonical PCB, production camera sheet and Fusion archives were hash-checked
unchanged. Charging remains disabled. This is a review of the existing designs,
not another proposed motor architecture or a claim of physical testing.

## Concrete implementation completed

`motor-consolidated-review.kicad_sch` is an editable native KiCad circuit joining
the existing STSPIN220 driver, AVC/Schmitt interface, dual-timer latch and NC
endpoint studies. Its 68 candidate parts preserve 208 retained physical pin
memberships from the four independently exported source netlists. It introduces
no new IC choice. Ten duplicate or unrelated parts are reconciled in
`interface-contract.json`; the side-button study is excluded because it is a
separate subsystem. `combined-study-bom.csv` is review-only, not an ordering BOM.

The joins now have one actual meaning:

| Connection | Actual combined circuit |
|---|---|
| Direction | Translator U901.13 → driver U601.1 and endpoint mux U1202.6 |
| Step | Translator U901.14 → driver U601.2 |
| Arm request | U901.12 → both timer triggers and latch/output-gate ARM inputs |
| Final driver inhibit | Gate U1005.4 → U601.14; direct ARM-to-STBY bypass forbidden |
| Raw driver fault | U601.13 → Schmitt U902.2; only U902.4 feeds translator/endpoint logic |
| Endpoint result | U1203.4 → latch clear/conditioning; a trip latches off held ARM |
| Force and power-good | **No implemented source** for U1203.6. R1207 pulls it LOW: motion inhibited. |

Do not short the force/power boundary HIGH to obtain a usable motor. Review
boundaries X1301–X1303 are nonphysical and omitted from the PCB-format netlist.
The circuit must first be completed and approved, then tested with a logic load.

Removing duplicate biases changes the combined loading relative to independently
populating both source studies. In particular, ARM retains R907=100k rather than
parallel 47k/100k; direction retains R906=100k rather than parallel 10k/100k;
final permit retains R1006=4.7k rather than parallel 100k/4.7k. These are **review
choices requiring leakage, edge and load budgets**, not released passive values.
The shared 18k/10nF raw fault network appears only once. Existing separate IC
bypasses are retained. Timer and endpoint footprints/passive MPNs remain largely
unassigned; native ERC does not qualify them.

## Actual checks

- Native netlist export and cross-source comparison: 208 retained pin memberships.
- Actual combined ERC under the existing project rules: **0 errors / 0 warnings**,
  with no exclusions introduced. An expanded check enables the inherited disabled
  footprint-filter, single-label, junction and simulation checks: **0 errors /
  46 warnings**, all for unassigned review footprints. Any other expanded
  violation stops regeneration. Physical land selection remains open.
- Nine integration test methods: 32 steady direction/endpoint/fault/force cases,
  18 rejected wiring mutations, an invented force source and a duplicate pull.
- Ideal event regressions: endpoint bounce/reversal cannot restart held ARM;
  one frozen timer remains bounded by the other; cancel does not clear active
  timers. Both-open timers and short-to-feed endpoint failure remain unsafe
  counterexamples. Passing those regressions reproduces their limitations.
- Actual native SVG rendered and visually inspected as a full sheet and four
  enlarged blocks; no accepted clipping/overlap defect remains in that review.

These are connectivity and ideal-logic tests. There is no analog timing,
brownout, physical sensor, motor, force, dynamic cable, thermal or safety test.
The first consolidation exposed off-grid block offsets; those offsets were
corrected on the existing connection grid, rather than disabling the ERC rule.

Run from the existing repository:

```powershell
python hardware/tools/camera_motor_closure.py --output D:/popcalc-offload/camera-motor-closure-20261026
python hardware/tools/camera_motor_closure_test.py --netlist D:/popcalc-offload/camera-motor-closure-20261026/combined.net
```

The generator overwrites only this derived review and its chosen evidence
directory. It does not run the old proposal generators or their stale baseline
guards. Native exports, command logs, test results and review images remain on
`D:/popcalc-offload/camera-motor-closure-20261026/` to conserve laptop space.

## Historical camera decision — superseded

**Current status:** The production engineering selection is Raspberry Pi SC0023 Camera Module 2, not the Seeed head described below. Consult `hardware/docs/component-selection.md` and the current production netlist for the selected part and the partially integrated J60/U8 connections. The camera enable, supply sequencing, dynamic flex and physical fit remain unresolved. The following section describes the earlier review only and must not be used as the current BOM or connector instruction.

Keep selected [Seeed 114992267](https://www.seeedstudio.com/IMX219-77-Camera-77-FOV-Applicable-for-Raspberry-Pi-V2-Camera-p-4605.html)
unless the owner approves a substitution. It is a replacement head, not a
documented complete Pi host-interface board. Its numbered mating connector,
contact orientation, rail/sequence/current requirements, clock and full head/flex
drawing are not established. The [official Pi V2.1 schematic](https://datasheets.raspberrypi.com/camera/camera-v2-schematics.pdf)
and `hardware/rev1/camera-reference-pinout.csv` are reference evidence only; they
do not establish the selected head's pinout. In particular, a 15-contact Pi host
connector must not be attached directly to the raw head by inference.

The next necessary evidence is supplier confirmation of the exact head revision,
numbered sensor-connector drawing and permitted support circuit/cable. Then
prepare its actual rails, oscillator, I²C/reset and CSI circuit. If Seeed cannot
provide that contract, the owner must choose a documented complete carrier/head
alternative; neither a new connector nor a different camera is silently selected.
One bounded primary-manufacturer review found no public 114992267 pinout or
electrical contract. The official Seeed documents establish product identity and
an example integration using a Pi V2 driver board, but do not bind that board's
sensor pinout to this SKU. The official Pi Camera Module V2.1 schematic remains
a complete documented comparison path only; it is not adopted. See
`camera-head-evidence.json` for the precise evidence boundary and supplier
questions.

## Motor decision — historical review and current direction

The three-second example below predates the current approximately one-second target (maximum 1.5 seconds under validated load). A faster Pololu #2357 and an offset-drive option have since been screened in `docs/phase27-camera-actuator-fit.md`. Neither is a selected or qualified assembly: the latest Fusion study found that a simple 1:1 gear arrangement intersects existing geometry. The review below remains evidence about the isolated stepper proposal; it is not approval to implement that proposal.

No actual actuator is selected. The saved Fusion generic 6×12×6mm reservation and
6×15.15×6mm DM0620 reservation are placeholders. [FAULHABER DM06202R013028](https://eshop.faulhaber.com/en/DM06202R013028/DM06202R013028)
is a bare 6mm×9.5mm motor, not the complete screw/gearhead. Its published 130mA
nominal phase current and 0.25mNm holding torque do not establish running thrust
at the current study's 480rpm. The existing assumed 0.5mm lead/three-second travel
and friction budget demand about 0.400mNm before a contact sensor's actuation
load; a positive motor margin has not been demonstrated.

Obtain one exact motor-plus-actuator order code, usable 12mm travel, screw lead,
mounting/CAD, loaded speed/force/current/duty and de-energized holding behavior.
Approve the endpoint technology and independent obstruction/force and reset
policy with it. NC contacts have no qualified selected part; the current Hall
candidate cannot replace them without changing startup/open-wire behavior.

The [STSPIN220](https://www.st.com/resource/en/datasheet/stspin220.pdf) driver
remains a candidate. The 68-part consolidated study is **not recommended for
automatic production adoption**: the independent force/power source is absent,
common faults remain, the timers cannot be cleared for immediate fresh re-arm,
motor-rail energy absorption is unqualified, and power-domain/loaded-edge tests
remain. Select the actual actuator and protection policy before approving a
complete circuit or allocating numbered GPIOs. This review provides an exact
connectivity starting point for that decision, rather than hiding open boundaries
behind four individually clean ERC sheets.
