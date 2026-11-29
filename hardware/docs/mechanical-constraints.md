# Current mechanical constraints - Phase 5

Target: **180 H x 95 W x 14 D mm**, zero plan-view body corner radius. Flat front/back and straight sides; only small edge chamfers/deburring permitted. Preserve 49 round keys in approved fx-991CW physical placement plus extra top-row key. The coordinate CSV has not changed. Minimum 3.5-inch landscape IPS; HD preferred, 800 x 480 development fallback; touch optional. Continuous sleeve, bottom service cap and removable electronics cartridge; camera deploys upward from top with rear-facing lens.

Current primary assessment: Phase 5 feasibility (archive reference `phase5-mechanical-feasibility.md`). Full dimensions and layer allocations: internal stack-up (archive reference `internal-stackup.md`). Seating mechanisms (archive reference `seating-mechanisms.md`), display qualification (archive reference `display-qualification.md`), battery comparison (archive reference `battery-packaging.md`), editable CAD (archive reference `../mechanical/cad/README.md`), drawings (archive reference `../mechanical/phase5/README.md`).

The assembled solid model remains 95 x 180 x 14 mm and rigid-body samples clear insertion, seating and deployment. **Overall CONDITIONAL**, not a proven complete assembly. Main/keyboard/USB PCB shapes are placeholders, not KiCad outlines. All native KiCad files remain unchanged; no routing started.

Critical constraints:

- Sleeve front/side 1.0 mm, rear 0.8 mm are design assumptions. Internal depth 12.2 mm.49 individual apertures leave 0.6 mm nominal numeric webs; strength/DFM required.
- Display max 86.81 x 51.52 x 3.80 mm from exact 8N20 drawing. Free tail is additional. Lens, gasket, connector and approved fold remain unqualified.
- Display and keyboard carriers recess 1.2 mm together with their local boards/components before insertion. A seated sum is insufficient. Cam locators/followers/returns/stops remain incomplete.
- Main PCB z 6.6-8.2; module max allocation through 11.8; pan 12.4. Module 3.3 mm nominal height is documented, 0.2 mm tolerance allowance and 0.1 mm solder are assumptions.
- Finished battery ceiling 52 x 72 x 5.3 mm plus 0.7 mm swelling and 0.2 mm insulation each face. Open pan window is necessary; cell code alone does not verify a finished pack.
- Unselected camera ceiling 26 x 24 x 6 mm, 12 mm upward stroke. Moved behind recessed display and main-board notch; guide/display nominal clearance 0.2 mm is not a tolerance-qualified fit.
- Body 14 mm includes nominal cap/lens surfaces, which are recessed 0.1 mm. Proud keycaps would increase overall thickness.
- Bottom RF-transparent cap/window and selected antenna keepout are unresolved. Metal sleeve thermal paths, charging heat and cell temperature need measurements.

The approved key geometry is not changed to conceal conflicts. An unrefined alignment tolerance example has zero key clearance; refined common datums and real cap/plunger trials are necessary. No subsystem earns PASS from a simplified component box alone. Preserve the earlier Phase 4 assessment (archive reference `../mechanical/history/phase4-mechanical-constraints.md`) as history; its simplified switch/stack assumptions are superseded here.
