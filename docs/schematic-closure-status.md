# Schematic closure checkpoint — 26 October 2026

**Production update, 14 November 2026.** The centered-display PCB, revised display schematic and production BOM are installed. Use the [centered-display fabrication package](../hardware/fabrication/popcalc-rev1-20261114-centered-display-fabrication.zip). The battery-flip reports below record the preceding connector layout. [Installed board checks](../hardware/validation/display-centered-20261114-production/README.md)

**Centered-screen candidate, 13 November 2026.** A separate KiCad project evaluates dual-sided J61/J62 sockets and a reversed TFT pad map for the screen-facing pose. The production Rev1 closure below applies to the released artwork. The centered-screen candidate passes DRC, connectivity, parity and ERC. Connector mating and physical MIPI performance still require verification. The future enclosure needs clearance for the display stack. [Layout, pin maps and verification](../hardware/validation/display-centered-20261113/README.md)

## Current PCB closure — 12 November 2026 (battery connector on B.Cu)

**Compact power/backlight stage adopted; battery connector flipped to the bottom side; DRC/ERC clean; assembly mapped with four consignment lines; product qualification remains open.** The board is fully routed, **double-sided SMT** and passes DRC with **0 violations, 0 unconnected items and 0 schematic-parity findings**; ERC is also **0**. Board SHA-256: `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`.

- **Battery connector J2:** moved from F.Cu (61.0, 83.0) to **B.Cu (63.5, 87.0) mm, rotation 0** — 2.5 mm right and 4 mm down. An in-place flip was not buildable because the original back-side location crosses the C6 UART, flash, motor-limit and P4-enable traces. `PACK_CONN_P`, `PACK_NTC` and `GND` were locally rerouted to the existing B.Cu nodes; old F.Cu stubs and the obsolete B.Cu horizontal were removed and the zones refilled. The side change mirrors the connector pin order, so the battery harness pinout, insertion direction, strain relief and enclosure clearance must be verified physically.
- **Exam-mode LED:** D50 (`/Exam mode/EXAM_LED_A`) remains on **F.Cu, the top side**, at (121.243, 120.559) mm, rotation 180°. It was not moved to the top edge; the confirmed requirement is that it stays on the top side. Light-pipe visibility still needs a physical check.
- **Power placement:** the compact U4/L1 and U9/L2 stages are now adopted. U4–L1 is 4.50 mm; REG_L1/REG_L2 are 4.009/4.009 mm; REG_FB is 3.405 mm; U9–L2 is 4.918 mm; BL_SW is 7.581 mm. U4 pin 14 (`/Power/REG_EN`) is connected, so the previous enable-pad blockage is resolved.
- **Camera limit sensors:** U13 (deployed) is at (99.6, 26.05) mm and U12 (retracted) at (99.6, 34.05) mm on **F.Cu** at 270°, with C66/C65 local bypasses. SW53 is at (92.30, 30.84) mm; its enclosure/service opening still needs a physical check.
- **Assembly side:** double-sided SMT — 231 SMD footprints on F.Cu and **1 on B.Cu (J2)**; 49 keys; three optical fiducials at (60,30), (60,183) and (138,184) mm; 232/232 physical footprints have 3D models. The CPL has 232 rows: 231 Top + 1 Bottom (J2 at 63.5, -87.0, rotation 0). JLCPCB must quote two assembly sides.
- **High speed:** DSI clock/data-0 skew is now **0.132/0.156 mm** (within the 0.254 mm guideline), though both still use short B.Cu crossings. USB FS U1-to-ESD pair is 0.155 mm matched; the 6.826 mm total-net difference includes Type-C fan-out (FS tolerant; verify enumeration). The RF trace is **0.15 mm** (~50 Ω on this stack).
- **Fabrication package:** Gerbers, separate PTH/NPTH drill files, IPC-D-356, CPL, BOM, front/back assembly PDFs, board STEP, board-plus-models STEP, statistics, DFM, DRC and ERC are in `hardware/fabrication/rev1-20261112-battflip/`. The assembly BOM maps 177/232 references to LCSC; 55 references are four consignment lines (SW1–SW52, D50, U1, J2). J2 is now a bottom-side consignment line.
- **Release audit:** `hardware/validation/release-audit-20261112-battflip/audit.md` records the current audit. Power-loop layout, DSI skew, RF width, fiducials, 3D models and the double-sided CPL pass. Remaining warnings are USB FS mismatch, DSI B.Cu crossings, SW53/enclosure height, J2 mechanics/pinout and the four consignment lines; these are first-article or sourcing gates, not bare-board fabrication defects.
- **13 November J61/J62 review.** The screen faces outward over U1 and the flexes exit toward the keys. A simple return would present contacts-up at both bottom-contact sockets. J61's projected pin order is reversed and the touch tongue is 50.65 mm right of J62 with the TFT tongue aligned. Verify the dry-fit path and unpowered continuity before panel power. The current release package corresponds to the reviewed board hash. [Drawing analysis and pad maps](../hardware/validation/j62-orientation-20261113/README.md)
- **Superseded package:** the earlier single-sided `hardware/fabrication/rev1-20261112/` package (board SHA `7453bc5339f1c4e0e4d153686d2a51aa294cc7c745651ff7753e289e83d2cd7b`) and its audit are retained as history; they do not match the current J2 side or copper.
- **Rev1.1 branch:** `hardware/rev1/proposals/rev1.1-compact-power/` is historical; the compact stage is now in the main board.
- **Quilter:** job `6af37f6adb018c21260eb6f5` predates this board and is stale. If an external routing review is wanted, submit the current board as a fresh job; do not reuse the old candidate.
- **Still prohibited:** physical power-up, camera/panel/motor power, charging and any claim of mechanical, thermal or signal-integrity qualification. J2 harness pinout/access, magnet trip/release margin, sensor height, camera-cap seating, enclosure interference, power efficiency/ripple/thermal, USB enumeration, DSI eye and RF VSWR remain open.

The 9 November section below is retained as the schematic-closure checkpoint; its PCB state is superseded by this section.

## Current closure — 9 November 2026

**Schematic closure increment.** The camera, touch, display rails/backlight and motor blocks are now drawn in the production hierarchy. This is still a schematic/ERC checkpoint, not a fabrication, power-up or mechanical release. Charging remains disabled with JP1 open. Do not power the camera, panel or motor.

| Block | Implemented state | Still unqualified |
|---|---|---|
| Camera | Waveshare RPi FPC Camera (B), SKU 20869, OV5647 5 MP, 15-pin FPC on the standard Raspberry Pi pinout. J60 is the existing 15-pin Amphenol FFC connector. R92 10 kΩ pulls camera enable to CAM_3V3; C55 1 µF gives ~10 ms delay. CAM_PWDN/CAM_RESET_N removed; U1 pads 53/54 are NC. CAM_POSITION_N removed; camera position is covered by the motor retracted/deployed Hall endpoints; U1 GPIO51 (pad 79) is NC. | FFC contact side, rail current/sequence, MIPI SI, capture test, physical fit. |
| Touch | J62.1 +3V3, J62.2 GND, J62.3/4 CTRL_SCL/SDA, J62.5 NC/polled, J62.6 LCD_RESET_N. C51 100 nF bypass. | FT5426 rail-off back-power, reset timing, bus capacitance, physical tail. See the current J61/J62 review above. |
| Display TFT rail | U7 MCP1700T-3002E/TT 3.0 V LDO from LCD_3V3; C56/C57 1 µF; LCD_TFT_VDD feeds J61.5 and J61.33, C52/C53 and R93. | 3.0 V load/thermal/dropout, rail sequencing, panel current. |
| Backlight | U9 TPS61169DCKR from SYS_RAW; L2 10 µH, D51 60 V Schottky, C58 4.7 µF input, C59 1 µF/100 V output, R94 5.1 Ω RSET, R95 100 kΩ CTRL pulldown. J61.1 LEDK → FB, J61.2 LEDA → boost output, LCD_BL_PWM → CTRL. | LED current/voltage at temperature, boost loop/EMI/thermal, PWM polarity/frequency and panel brightness. |
| Motor drive | New Motor drive sheet. U10 MCP1700 3.0 V LDO from SYS_RAW → MOTOR_3V0. U11 DRV8837DSGR, VM=MOTOR_3V0, VCC=+3V3, nSLEEP tied to MOTOR_3V0, IN1/IN2=GPIO26/27, OUT1/OUT2 → J63 2-pin motor connector. | Motor start/stall/back-EMF, LDO dropout at low pack, current limit, thermal, independent safe stop. |
| Motor endpoints | U12/U13 TMAG5231C1GQDBZR on +3V3; D52/D53 BAS16WS diode-OR either active-low output onto MOTOR_ENDSTOP_N; R96 100 kΩ pull-up to +3V3; GPIO48. | Magnet field/placement, trip/release distance, sampling latency, motor stray-field immunity, sensor-loss behavior. The host cannot distinguish which endpoint; this is not a safety stop. |

Verification at this checkpoint:

- Native netlist: **246 components / 201 nets**.
- Camera enable net renamed `CAM_ENABLE`; `CAM_ENABLE_PENDING` no longer appears.
- Production BOM: **252 rows** (246 main-board references plus 6 external/assembly placeholders); every main-board BOM reference matches the netlist and no netlist reference is missing from the BOM.
- Default ERC: **0 errors / 0 warnings**.
- PCB: **246 footprints** present after synchronization; the 49-key layout is restored and locked and D1–D49 are placed beside SW1–SW49. The board is locally unrouted; Quilter routing is in progress (see below). No Fusion geometry was edited.
- **J62 footprint assigned** from the Molex/Ultra Librarian CAD (`popcalc:Molex_52271-0679_1x06-1MP_P1.00mm_Horizontal`); the land pattern and panel-tail orientation still require drawing/sample audit before PCB layout.
- **Layout-input verifier passes:** 246/246 footprints, 246 native pad mappings, 709 pin memberships, 201 nets; default ERC **0 errors / 0 warnings**. Expanded ERC is **0 errors / 3 footprint-filter warnings** on the generic connector symbols; these are filter-list nits, not connectivity errors. Evidence: `hardware/validation/schematic-closure-20261109/results.json`.
- **Exam mode is software-only:** J58, R84, R85 and C47 were removed; D50 remains an MCU-driven indicator; U1 GPIO52/pad 80 is a no-connect.
- **PCB updated from the schematic:** 246 footprints are present, and the 49-key layout has been restored from `hardware/rev1/manual-layout/fixed-footprints.csv` and locked. Current DRC is 26 findings (9 silk-over-copper, 3 silk-overlap, 2 SW54 board-edge, 8 package clearance, 4 J1 hole-clearance); no diode-placement findings, with 499 unconnected items and 3 connector footprint-filter parity warnings; these are pre-layout conditions, not schematic failures. The board remains unrouted.

### Quilter routing launch — 9 November 2026

- Job: `6af37f6adb018c21260eb6f5` — https://app.quilter.ai/jobs/6af37f6adb018c21260eb6f5
- Inputs: 13 files parsed (root plus 10 child schematics, project and PCB); 246 components / 845 pins / 761 to route / 14 to place. Board extents after outline clean-up: 85 × 163.7 mm.
- Pre-layout edit: all connectors are placed; the owner finished the pop-up-camera cutout and closed the board outline. The outline lines are snapped to 0.1 mm. See `connector-placement-and-camera-cutout.md`.
- Floorplan: **single-sided layouts** selected; 0.6 mm minimum component clearance.
- Stackup: JLCPCB 4-layer 1.0 mm JLC3313; F.Cu/B.Cu Signal, In1.Cu Ground, In2.Cu Power; 0.035 / 0.099 / 0.0152 / 0.700 / 0.0152 / 0.099 / 0.035 mm copper and dielectric; 0.999 mm total.
- Rules and signals: 0.2 mm minimum trace width and clearance; 0.5/0.3 mm via/drill; 0.5 mm board margin; CSI/DSI 100 Ω, USB 90 Ω, `RF_ANT_50R` 50 Ω at 1 GHz; GND primary.
- Warnings accepted: schematic/board pin-count mismatch; Quilter 1.51's impedance calculator was unavailable, so the differential and single-ended profiles fell back to fab-minimum widths/gaps. Validate controlled-impedance geometry before fabrication.
- Status at launch +1m30s: 0/1 steps completed, no candidates yet. Candidate generation may take 1–10 hours. Do not start a duplicate job.
- Local board remains unrouted; physical power-up, camera/panel/motor power and charging (JP1 open) remain prohibited.

The sections below are retained as historical checkpoints and are superseded where they conflict with this section.


**DESIGN IN PROGRESS.** This is a source/validation checkpoint, not a manufacturing release. The active goal still includes complete display, camera, motor, side-button and power circuitry. These subsystems are not closed by assigning footprints or obtaining zero ERC errors.

### Current board parity — 27 October

The read-only KiCad check against the current schematic reports 24 missing board footprints: C47–C54; J58–J61; R84–R93; SW54; and U8. It also reports 19 footprint-field mismatches, one filter mismatch, one footprint mismatch (JP3), and two pad-net conflicts (U1 pads 2 and 63). These are **47 parity findings**, not 47 missing components. There are separately 470 unconnected items and six board-rule findings. The current board remains unrouted; synchronization and placement are reserved for the owner. Report: `D:/popcalc-offload/phase27-current-pcb-drc-20261027.json`. The 221-reference/45-parity checkpoint immediately below predates the later reset additions and is historical.

### Subsequent owner-authorized sourcing update

**Latest panel bypass increment:** C51–C53 add 100 nF 50 V X7R bypasses to the still-unpowered touch VDD, VCI and IOVCC nets, following the HOTHMI family reference. They do not provide a regulator, sequencing, touch operation or backlight. Production verification: 221 assigned and native-mapped footprints; default/expanded ERC 0 errors / 42 warnings. The unchanged PCB has 470 unconnected items, 45 parity findings and 6 manufacturing findings. Evidence: `D:/popcalc-offload/touch-bypass-production-verification-20261026/results.json`; backup: `D:/popcalc-offload/touch-bypass-production-20261026/before/`. Earlier 218/45 and 217/46 checkpoints are historical.

**Latest camera enable increment:** R92 (10 kΩ) now pulls J60 pin 11 low by default. It is not an enable driver and does not make the camera functional; filtered module-rail behaviour and safe control during power transitions remain unresolved. Native production checks: 218 footprint mappings; default and expanded ERC 0 errors / 45 warnings; unchanged PCB with 470 unconnected items, 42 parity findings and 6 manufacturing findings. Evidence: `D:/popcalc-offload/camera-enable-pulldown-production-verification-20261026/results.json`; backup: `D:/popcalc-offload/camera-enable-pulldown-production-20261026/before/`. Older 217/46 and 210/62 checkpoints below are historical.

**Latest camera I²C increment:** U8 `TCA9517ADGKR`, four 2.2 kΩ pullups and two 100 nF bypass capacitors now connect J60 pins 13/14 through a switched-camera-side buffer to the shared host I²C bus. The TI dual-supply device gates its drivers when either supply is absent; actual off-state, bus rise time, device low-level margins and touchscreen coexistence still need testing. J60 pin 11 ENABLE remains open, so the camera is not operational and must not be powered. The latest production check is **217 native-mapped footprints, default and expanded ERC 0 errors / 46 warnings**. The PCB remains unchanged: 470 unconnected, 41 parity and 6 manufacturing findings. Evidence: `D:/popcalc-offload/camera-i2c-production-verification-20261026/results.json`; pre-edit backup: `D:/popcalc-offload/camera-i2c-production-20261026/before/`. Earlier 210/62 and 209/94 checkpoints below are historical.

**Latest display increment:** J61 is now in the production schematic and both BOMs, replacing the off-board connector entry. Its six DSI lanes and four grounds are connected; touch, supply, reset and backlight pins remain explicitly open. The exact touch-panel revision, connector contact orientation and physical fit remain unverified, and the panel must not be powered. Fresh production checks report 210 assigned and native-mapped footprints, default and expanded ERC 0 errors / 62 warnings; the unchanged PCB remains unrouted with 470 unconnected items, 34 parity findings and 6 manufacturing findings. Before-files: `D:/popcalc-offload/touch-connector-production-20261026/before/`; final validation: `D:/popcalc-offload/touch-connector-final-verification-20261026/`. The earlier 209-reference / 94-warning checkpoint below predates J61.

**Latest camera increment:** J60 (Amphenol SFW15R-1STE1LF) and its manufacturer-pattern footprint are now in the production schematic and both BOMs. The six CSI signals, grounds and existing switched camera rail have actual connector endpoints; every pre-existing physical pin assignment is unchanged. Native production default and expanded ERC are **0 errors / 94 warnings**, down from133, with all209 footprints loaded and mapped. J60 enable and I²C pins are labeled pending and remain unconnected; no camera operation, power-state safety or physical validation is claimed. The board was not synchronized: DRC reports6 manufacturing findings,470 unconnected items and33 parity findings. Recovery: `D:/popcalc-offload/sc0023-connector-production-20261026/`; production tests: `D:/popcalc-offload/sc0023-connector-production-verification-20261026/`.

The current 94 isolated-label warnings cover 16 distinct unfinished signals: 56 display, 16 camera control bus, 15 camera control and 7 camera-position records. Repeated hierarchy labels account for multiple warnings per signal. The corrected endpoint-by-endpoint report is `D:/popcalc-offload/sc0023-warning-audit-corrected-20261026/`. These warnings are retained until real circuits are connected; the records below describing 133 warnings and a standalone camera review are historical checkpoints.

**Latest production change:** SW54 Omron B3U-3000P, R86 2.2 kΩ, R87 330 Ω and C48 100 nF are now integrated on the processor sheet. GPIO36/module pad63 changes from NC to `SIDE_POWER_REQUEST_N`; all other existing native pin assignments are unchanged. The schematic has 208 components and 558 pin memberships. Full staged default/expanded ERC remains 0 errors / 133 warnings, with no new violations. Actual physical fit, software debounce and wake behavior are not established. Recoverable before-files and native proof: `D:/popcalc-offload/gpio36-b3u-production-integration-20261026/`. The older 204-reference checkpoints below describe the pre-integration baseline.

The earlier **production** audit after the side-button change passed all 208 native footprints and terminal mappings, with 173 nets and default/expanded ERC 0/133. That checkpoint predates J60. Evidence: `D:/popcalc-offload/side-button-production-verification-20261026/results.json`. The standalone SC0023 review was later superseded by the partial production connector integration described above.

The owner explicitly authorized replacing unsuitable parts with documented, readily obtainable alternatives. SC0023 Camera Module 2 now replaces the undocumented Seeed raw head in both assembly BOMs. Omron B3U-3000P replaces the ambiguous side-switch candidate and has passed the isolated review and guarded production integration above. Older requests below to approve these component substitutions are superseded by that authority; unresolved electrical and fit checks are not waived.

The camera deployment target is now approximately 1 second over 12 mm, provisionally up to 1.5 seconds loaded. Pololu #2357 with an M2 × 0.4 screw gives 0.72 seconds at catalog no-load speed, not a measured deployment time. The adapter, supports, 6-V supply, driver, stopping protection and actual enclosure fit remain engineering work. No complete actuator or battery is qualified. See [current component decisions](../hardware/docs/component-selection.md) and [motor/battery evidence](home-build-motor-battery-selection.md).

Fresh checks after camera BOM selection: `D:/popcalc-offload/sourcing-selection-verification-20261026/results.json`. All 204 native footprints and their mapped terminals pass; default/expanded ERC remain 0/133. Schematic and PCB hashes are unchanged by that metadata update.

## Production changes and actual verification

- Removed obsolete CTRL_SDA/CTRL_SCL ports, their dedicated label/wire stubs and matching root sheet pins from the storage hierarchy. SPI NOR uses neither port; the camera's shared control bus is retained.
- Corrected stale storage and service-input annotations. No component, GPIO allocation, passive value, footprint or physical connection changed in this cleanup.
- Native before/after netlists match exactly: 204 components, 550 physical pin memberships, 172 nets. All 204 assigned footprints load and cover the mapped symbol terminals.
- Default and expanded production ERC: **0 errors / 133 warnings**. Every original139 warning record is accounted for: six retired-storage-port warnings resolved; 133 remain across19 unfinished signals. No exclusion, rule suppression or fictitious endpoint was added.
- Canonical PCB remains unchanged:199 footprints,6 manufacturing violations,470 unconnected items and24 schematic-parity findings. No schematic synchronisation, placement, routing, outline, layer or Fusion edit occurred. Charging remains disabled with JP1 open.

Evidence and recoverable before-files:

| Evidence | Location |
|---|---|
| Native production checks | `D:/popcalc-offload/schematic-closure-after-storage-cleanup-20261026/results.json` |
| Cleanup and exact connectivity comparison | `D:/popcalc-offload/obsolete-storage-port-closure-20261026-verified/result.json` |
| All139 warning dispositions, source UUIDs and physical endpoints | `D:/popcalc-offload/schematic-warning-disposition-20261026/report.json` and `warnings.csv` |

PCB SHA256: `ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e`.

## Isolated implementations — not production

| Workstream | Concrete output | Actual validation / remaining gate |
|---|---|---|
| Display | `hardware/rev1/proposals/display-closure/display-reset-review.kicad_sch`; existing supply/backlight studies retained | Reset review defaultERC0/0, native terminal/land checks. Complete display blocked by exact tail/mate compatibility, maximum currents and sequencing, supply budget, LED limits and approval of new parts. |
| Camera/motor | `hardware/rev1/proposals/camera-motor-closure/motor-consolidated-review.kicad_sch` joins four existing reviews | 68 candidate parts,208 retained pin memberships; defaultERC0/0; expandedERC0/46 for unassigned review lands. Nine integration tests pass, including miswiring rejection. Actual camera head contract, actuator, endpoint/force/power-good implementation and approvals remain absent. |
| Power | `hardware/docs/power-closure-20261026.md` and current-source acceptance checker | Eight analytical tests pass. They identify limitations, not qualified operation: pack/NTC, low-VGS sensing devices, effective capacitance/inductance, leakage, thermal and transitions remain open. JP1 stays open. |
| Side button | `hardware/rev1/proposals/phase27-side-button/gpio36-side-button-review.kicad_sch` and netplan | Native default/expandedERC0/0 with strict categories enabled; passive MPN/land/net contracts checked. GPIO36 is the owner-approved target, not yet integrated. The EVPAT footprint is deliberately blank: contact/ground land mapping needs confirmation despite a dimensioned nominal pattern. Download-boot/ROM-print policy and actual notch/fit remain open. |
| Backlight | `hardware/rev1/proposals/phase27-backlight-closure/README.md` | Fresh native export checks22 pin/net relationships and parsed study values. TPS61165 minimumVIN3.0V exceeds the2.85V planning floor; panel LED maximum and actual passive/transient ratings remain unknown. No production promotion. |
| Improved panel-supply candidate | `hardware/rev1/proposals/panel-supply-closure/panel-supply-review.kicad_sch` | TPS63802 forced-PWM candidate with an isolated manufacturer-derived DLA0010A land. Fresh native export21 pin/net contracts; default/expandedERC0/0. Native copper/paste/pad8 checks pass. Static divider/reference/bias screen3.108–3.192V. Actual panel current, load/line/transient, sequencing and component approval remain open. |
| Low-drive sensing devices | `hardware/rev1/proposals/power-sense-pmv16xn-review/README.md` | Active PMV16XNR prototype candidate, replacing the EOL PMV16UN comparison. Isolated full-hierarchy netlist exactly preserves production connectivity; default/strict-expandedERC0/133. Better room-temperature low-drive conduction data, but substantially larger gate charge: clamp timing and hot/off-state behaviour are unqualified. No production device substitution. |

Fresh parent motor verification and tests: `D:/popcalc-offload/camera-motor-closure-20261026-parent-verified/`. This includes the expanded warnings explicitly; do not call the isolated motor circuit strict-ERC clean. The logic models also retain unsafe counterexamples and do not establish mechanical safety.

## Required next work

**Owner-confirmed side-button function and mapping:** sleep/wake request on
GPIO36/module pad63; retain the separate internal service-OFF switch. The owner
chose the recommended GPIO36 option in the explicit mapping question. This does
not approve a switch footprint, an outline change or other new parts. The
production pin remains NC until the switch interface is ready for integration.
A hard-off latch is not required. Exact scope is recorded in
`hardware/rev1/proposals/phase27-side-button/decision.json`.

1. Confirm the side-button manufacturer's contact/ground land mapping and complete the reset timing budget before production integration. GPIO36 mapping is now approved; the switch land/fit is not. The nominal land geometry is dimensioned in the catalog and exact-part reference specification; lack of a CAD file alone is not the blocker. GPIO36 must not be LOW during requested download boot. Preserve the PCB outline and mechanical conflict until the owner approves any required correction.
2. Obtain the selected HOTHMI revision's missing supply-current/sequence and tail mating acceptance evidence. Complete the rail and LED operating-corner budgets before promoting the connector, supply, reset or boost candidates.
3. Obtain a numbered connector/rail/clock/support-circuit contract for the selected Seeed raw head. The Pi host15-pin map is not a substitute. Select an actual motor/actuator and protection policy before finalising driver and sensor circuitry.
4. Resolve a real protected battery/NTC/harness and documented power-state/device limits; keep physical power, battery, thermal and leakage tests separate from schematic checks.
5. Promote only supported and approved circuits, then repeat exact connectivity, native symbol/land and default/expanded ERC checks. Leave PCB synchronisation and all manual placement/routing to the owner.

The Phase27 brief requires approval of major component choices before production integration. Missing supplier specifications and unresolved physical qualification must remain explicit blockers; do not fill them with inferred pinouts or nominal calculations.

The remaining primary supplier information is specific: HOTHMI maximum logic/LED
currents, sequence and exact mating-tail acceptance; Seeed114992267 numbered
head/connector/rail/clock contract; and Panasonic's contact-versus-ground land
assignment. The selected camera's missing contract has persisted through the
original goal restart and subsequent continuations. Repeating the same searches
or ERC runs cannot supply it. Motor/actuator and protected pack/NTC selections
also remain real owner decisions. No replacement camera, motor, battery or
major regulator is approved by the GPIO36 decision.

## Reproduce current read-only checks

Use fresh output directories on the offload drive:

```powershell
python hardware/tools/verify_schematic_layout_inputs.py --output D:/popcalc-offload/NEW-production-check
python hardware/tools/audit_unfinished_signal_warnings.py --evidence D:/popcalc-offload/NEW-production-check --output D:/popcalc-offload/NEW-warning-check --previous-erc D:/popcalc-offload/obsolete-storage-port-closure-20261026-verified/before-erc.json --removal-receipt D:/popcalc-offload/obsolete-storage-port-closure-20261026-verified/result.json
python hardware/tools/camera_motor_closure.py --output D:/popcalc-offload/NEW-motor-review
python hardware/tools/power_closure_acceptance_test.py
```

Do not rerun the obsolete-storage-port cleanup's one-shot `--apply` operation on the modified source. The production checker currently expects204 components; extend its explicit endpoint contracts when approved new circuitry is added rather than treating its current census as a final design requirement.
