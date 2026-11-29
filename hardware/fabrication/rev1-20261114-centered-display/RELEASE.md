# pop!calc Rev1 centered-display fabrication files

Board SHA-256 `b80d855fc52802ba7623e0973464714256ad12d6449cc6162679f159af9160a4`

This package corresponds to the production KiCad project with the Newhaven panel centered over the MCU. It contains Gerbers, PTH and NPTH drill files, the IPC-D-356 netlist, the board models, and the two-sided placement and sourcing files. The earlier battery-flip archive contains the previous display connector layout.

- J61 is Omron XF2M-4015-1A, LCSC C225713. In the screen-facing assembly with both flexes exiting toward the keys, TFT pin n mates with J61 pad 41 minus n.
- J62 is Kyocera AVX 086224006001800+, a top-contact slide-lock socket. The touch flex enters with its exposed contacts facing up and pin 1 at low X. J62 pin numbers match the touch flex.
- The glass center is KiCad X 97.80 mm. J61 is at (89.80, 74.50) mm and J62 is at (109.25, 68.45) mm. Relative to the nominal tongue centers, the socket offsets are 2.50 mm and 0.50 mm to the left. Confirm the lateral flex paths, seating, latch access, and unpowered continuity with the actual panel.
- The J62 STEP comes from Kyocera. The J61 STEP uses the existing Hirose body proxy for visualization. Use the Omron drawing for precise J61 fit.
- The board remains four layers on the specified 1.0 mm JLC04101H-3313 stack with 1 oz outer copper and 0.5 oz inner copper. The fabrication callout is ENIG with controlled impedance. The board has 232 placed components and J2 is the only bottom-side placement.

KiCad DRC, connectivity, schematic parity, and ERC all passed. The six active display signals span 17.021–17.099 mm in the planar route audit. Both legs of each pair have the same number of through-layer transitions. The checked MIPI, USB FS and RF centerlines have their reference planes outside the recorded via and USB launch regions. Physical signal performance requires a first article.

The assembly files map 176 placed references to LCSC part numbers and list 56 references on five consignment lines. The exact six-pin Kyocera part requires a sourcing or consignment quote. Confirm the placement centroid, rotation, and pin 1 of both new connectors in the assembly viewer using the supplied artwork. Recheck parts availability before paying. Check the battery harness pinout and verify flex continuity with the panel disconnected from power before bring-up. See the earlier power and first-article checks in the project documentation.
