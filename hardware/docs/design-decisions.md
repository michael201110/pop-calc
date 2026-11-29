> Current21 October2026: four-layer unified Rev1 approved and implemented (archive reference `four-layer-conversion.md`). **Four layers are FINAL unless the designer explicitly revisits them.** Nominal1.6mm; factory stack/impedance unqualified. No placement,routing,vias,zones,outline,schematic or DRC-rule changes. Designer owns placement/routing/Fusion. Older two-layer/split-board statements below are historical. DESIGN IN PROGRESS; charging disabled.

> Phase19B current authority: electrical audit (archive reference `phase19b-electrical-audit.md`), power (archive reference `phase19b-power-verification.md`), interfaces (archive reference `phase19b-interfaces.md`), [tracker](component-selection.md). Historical findings below are retained; current ERC0/150,189 assigned /11 unassigned footprints. J5/L1 now have reviewed lands; camera114992267 is a replacement sensor without its carrier. Physical qualification remains open.

> Phase19 authority: the user is the hardware designer; do not independently select/substitute/finalise components. Current selected candidates and proposals are in [hardware completion tracker](component-selection.md). The unified two-layer PCB is a working proposal requiring electrical/mechanical validation. This task changes documentation only; no schematic/BOM/placement/routing edits.

# Previous user decisions — 20 October 2026 (layer count superseded)

One schematic project and one PCB; two layers preferred, four maximum. Split-board architecture is retired. Leave all routing and fills to the user. Preserve49 exact key positions. Only mechanically fixed placements (keys and qualified mechanical interfaces) are essential; other positions remain provisional for the user to arrange while routing. Do not spend time optimising nonessential placement. Enclosure modelling only inside Fusion; unified PCB fit remains unqualified. See current handover (archive reference `../../docs/phases17-18-handover.md`).

## Historical decisions (superseded where conflicting)

# Design decisions and release gates

## Current Phases17–18 precedence

Latest user constraints: **two copper layers wherever practical, four at most**; **leave all working boards unrouted with no fills for manual routing**; prefer investigating a **single PCB** rather than treating the inherited board split as fixed. Main remains a four-layer draft; keyboard/USB/service default to two. Placement, nets and keepouts remain; routed versions are checkpointed. Placement/grouping takes precedence over routing. See layer/placement review (archive reference `phase17-layer-review.md`). Six-layer historical files are not current approved designs.

Preserve180×95×14 mm, zero-radius body corners, 49 approved key centres, minimum3.5-inch landscape display, bottom sliding cartridge and rear-facing pop-out camera. Current canonical architecture is the existing main/keyboard/USB/service hybrid; verified main support routing/planes and full internal keyboard routing now exist. Earlier statements below that forbid routing or defer all PCB outlines are historical and superseded by the user's Phases15–18 implementation instructions. See Phase17 architecture (archive reference `phase17-board-architecture.md`) and current handover (archive reference `../../docs/phases17-18-handover.md`).

Enclosure modelling must now occur **only inside Fusion**, per the latest user instruction. Old external source-CAD/enclosure outputs are preserved as historical reference, not regenerated. Electronics-only export and comparison against frozen geometry remain separate. Fusion was opened through computer use but requires authentication; no native .f3d is claimed. No power/manufacturing/physical-qualification gate is lifted by these software/CAD results.

## Historical Phase5 decisions

The latest display reset takes precedence over Phase 3 and early Phase 4. Minimum 3.5-inch landscape IPS display; HD preferred; touch optional. Width and height may grow. The old 77 mm width and 2.8-inch recommendation are retired. Historical compact studies remain under `hardware/mechanical/history/` and are not current requirements.

## Phase 5 current decisions

Retain 180 x 95 x 14 mm and approved 49-key geometry. Use separate main/floating keyboard/USB boards, an open battery cradle and independent cam-seated carriers as a conditional architecture. Editable CadQuery source and 10 valid STEP exports now exist. Preserve all native circuitry and defer board outline/routing. Current subsystem statuses are in Phase 5 feasibility (archive reference `phase5-mechanical-feasibility.md`); exact 8N20 reference timing and shop evidence are in display qualification (archive reference `display-qualification.md`).

The 14 mm result relies on recessed/flush tops, 1.2 mm carrier recession, PCB notches/open pan windows, finished pack maximum 52 x 72 x 5.3 mm and a still-unselected 26 x 24 x 6 mm camera. Do not treat sampled collision-free solids as a complete working mechanism. Module tolerance, flex bends, cam details, RF/thermal performance and narrow front-web strength remain release blockers.

## Retained decisions

1. Continue the existing 10-sheet KiCad project. All 13 native project, schematic, board and symbol files are byte-for-byte unchanged from the Phase 4 baseline. No panel connector, final rails, footprints, board perimeter or routing added.
2. Prefer a documented two-lane DSI panel to preserve all 49 keys, SD and internal C6 links. The actual module exposes two lanes; four-lane marketing is insufficient evidence.
3. Recommend HOTHMI TFT-H035B22WVIST8N20 V3-0 as a **development fallback**, 3.5-inch, 800x 480 landscape, no touch. It is not HD and is not production-selected. Confirm sample quote/stock, supplied revision, marketing lane discrepancy and exact video timing first. Focus E35RD-MW420-C is the higher-cost, stocked and mechanically larger alternative.
4. Keep APTUS DBT035GEC20M043A as priority HD enquiry. No verified 3.5-4.3-inch HD panel currently has the complete two-lane electrical, mechanical and procurement evidence required to replace the fallback. Keep missing data explicit.
5. Use 95 W x 180 H x 14 D mm as the preferred documented fallback mock-up. The 4-inch Spelist lead is compared at 100x 184x 14; its interface and dimensions still need full documentation. Focus is studied at 101x 188x 14. Depth is an allocation, not a verified product fit.
6. Keep all 49 existing switch/diode contacts. Follow the user-confirmed fx-991CW physical topology, with the approved 49th key in its spare top-row slot. Keep the D-pad above the two science rows, then four numeric rows; round caps. Use a 101 mm bank. Body plan view has zero corner radius. Comfort needs physical trials; own keymap and electrical matrix are not redesigned.
7. Preserve unibody sleeve/bottom cartridge/rear pop-camera direction. Phase 5 adds a parameterised rear/top camera envelope and stroke; no unselected camera package or mechanism is promoted to validated hardware.
8. Retain BQ24074/TPS63070 and default-off precursor domains. Charger stays disabled until qualified battery/NTC/current policy. Neither existing display switch nor a successful ERC establishes a complete panel/backlight supply.
9. Support keyboard-only text via ALPHA and navigation-driven symbol palette. Touch is optional; external keyboard and exam policy require later firmware/hardware work.

## Required before finalising display schematic

- Exact sample ordering code, revision, lifecycle and availability; supplier-confirmed two-lane DSI mode, connector pin map/polarity/contact side, tail/stiffener dimensions and mating connector.
- Approved pixel clock, sync/porch totals, mode, refresh range, lane bit rate/PHY limits, RGB565/888 packing, panel-specific initialization and rotation path.
- All panel/IO/bias voltage/current limits, rail/reset sequence, leakage and power-down behavior; LED string topology, maximum voltage/current, dimming requirements and approved boost driver.
- Full toleranced assembly drawing including touch/lens if supplied, AA offset, rear components, free flex and bend limits; actual FPC connector peaks and latch access.
- P4 sample/revision and DSI PHY supply verification; measured display operation under simultaneous mathematics/graphing/C6 load. No underruns/tearing, responsive key feedback, acceptable memory headroom and measured power.

## Other existing release gates remain

Qualified protected pack/NTC/connector, charge permission and fuse coordination; TPS63070 low-Vin startup/load/loop/thermal tests; USB current/suspend and bench transitions; off-state leakage/backfeed; actual switch/cap stack, battery swelling, module lands/height tolerance; camera sensor/clock/rails/cable/retraction; RF antenna/window/keepout; full cartridge insertion/service sweep and structural tests. The module's published 3.30 mm nominal height is useful but not a tolerance-qualified package drawing.

Next: obtain the HD documentation and fallback sample quote, compare true-size front printouts, run a panel carrier bring-up, then select components and verify 3D stack/insertion. Only then finalise schematic endpoints, footprint libraries, outline and placement. Routing remains out of scope. Exam authority approval requires an independent threat model and verification; software restrictions do not establish approval.

See finalists (archive reference `display-finalists.md`), [interfaces](display-selection.md), performance (archive reference `display-optimisation.md`), [mechanics](mechanical-constraints.md), and Phase 4 validation (archive reference `display-reset-validation.md`).
