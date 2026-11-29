# Centered Newhaven display on production Rev1

14 November 2026. Production board SHA-256 `b80d855fc52802ba7623e0973464714256ad12d6449cc6162679f159af9160a4`.

The KiCad board and display schematic use Omron XF2M-4015-1A at J61 and Kyocera AVX 086224006001800+ at J62. The panel center is X 97.80 mm over U1. The design assumes the screen faces the user with the two flexes exiting toward the keys.

| Ref | KiCad X, Y (mm) | Mapping |
|---|---|---|
| J61 | 89.80, 74.50 | Panel pin n mates with board pad 41 minus n |
| J62 | 109.25, 68.45 | Panel pin n mates with board pad n |
| R36 | 108.60, 79.60 | USB enable pulldown moved for the slider |
| C59 | 112.00, 81.15 | Backlight output capacitor moved for the slider |

KiCad 10.0.5 reported zero DRC violations, zero open connections, zero schematic parity issues and zero schematic ERC violations on the installed project. All 46 display and touch lands were checked against the panel pinout. Planar MIPI intra-pair skew is 0.036 mm for clock, 0.003 mm for data 0 and 0.044 mm for data 1. The board outline, mounting and keepout geometry, camera CSI, USB data, RF, and power-switching traces passed the scope checks.

The production package has the Kyocera manufacturer STEP. J61 uses a Hirose body proxy in the STEP view. Use the Omron drawing for exact J61 geometry. Confirm both flexes reach their sockets without strain, including the 2.50 mm TFT offset and 0.50 mm touch offset from the nominal tongue centers. Check seating, latch access and continuity without power. There is no current enclosure.

The new JLCPCB BOM includes C225713 for J61 and lists J62 for consignment. Exact J62 stock is unconfirmed. Confirm the two new connector centroids, rotations and pin 1 in the assembly viewer.

## Calculator top-edge fit

The calculator top follows the production PCB's main top edge at KiCad Y 23.30 mm. The earlier display study placed the 63.90 mm glass at Y 10.45–74.35 mm, leaving 12.85 mm above the calculator top. Moving the glass flush to Y 23.30–87.20 mm covers the centers of SW1, SW2, SW3, SW26 and SW6. A centered panel can be at most 51.05 mm tall with a 1 mm gap to the first-row key envelope at Y 75.35 mm, before any top inset.

The camera cap extends 9.20 mm above the main top edge at full deployment. At the flush glass placement J61 and J62 are 12.70 mm and 18.75 mm inside the glass bottom edge in plan, respectively. Recheck the return folds and latch access for the chosen panel and keypad layout before qualifying the assembled product.

[Interactive top-edge fit](../camera-screen-fit/popcalc-camera-screen-fit.html)

[Fabrication package](../../fabrication/popcalc-rev1-20261114-centered-display-fabrication.zip) · [Release notes](../../fabrication/rev1-20261114-centered-display/RELEASE.md) · [Passive flex test board](../display-centered-20261113/flex-fit-test/README.md)
