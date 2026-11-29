# Rev1 bench fixtures

Print these two stands to work with the [Rev1 front-assembly main PCB](../../fabrication/rev1-20261129-single-sided/RELEASE.md), the **Focus E30RA-I-MS550-N**, and its separate rigid adapter. The stands let you move the display and adapter as needed to suit the actual interconnect. All powered work follows the [first-article build guide](../../../docs/home-build.md).

![Rev1 PCB and Focus panel fixtures](bench-fixtures.png)

| Part | Files | Print estimate |
|---|---|---|
| Main PCB cradle | [Orca](orca-plates/01-rev1-main-pcb-cradle.3mf) · [STL](01-rev1-main-pcb-cradle.stl) · [STEP](01-rev1-main-pcb-cradle.step) | 191 min |
| Focus panel rest | [Orca](orca-plates/02-focus-panel-bench-rest.3mf) · [STL](02-focus-panel-bench-rest.stl) · [STEP](02-focus-panel-bench-rest.step) | 44 min |

The projects are editable OrcaSlicer files for a **Neptune 4, 0.2 mm nozzle and PETG**. Both lay flat and print without supports at 0.10 mm layer height. [Mesh checks](mesh-checks.json) · [Slice checks](slicer-checks.json)

1. Remove sharp print remnants from the bearing faces. With power disconnected, lay the main PCB component-side up on the eight ledges. The USB-C end faces the short rail opposite the main board's camera cutout. Keep the cradle horizontal and lift the board out by its edges for rear inspection. The cradle is an open work support for the populated PCB.
2. Add small pieces of 0.2–0.4 mm clean, soft tape to the four raised flats on the panel rest. Place the LCD face up with its tail toward the open end. The rear metal frame should sit flat and the glass should carry no clamping load.
3. Set the active adapter on a flat insulating surface next to the rest. Move the display, adapter and board until both flex connections have slack, then inspect the connector latches and pin order against the actual parts. Keep the adapter supported during insertion. With the board unpowered, check the front J2 latch and leftward lead exit.

The 25 November main PCB STEP was tested in the cradle against 515 solids and model groups. The PCB sits 6.30 mm above the bench with 0.35 mm lateral clearance per side. A nominal 16 × 9 mm USB-C plug shoulder clears the cradle in CAD. The panel rest was sized from the manufacturer's outline and leaves its tail end open. Confirm the real fit at the bench. [Main cradle fit](main-cradle-fit.json) · [Panel drawing](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)

