# pop!calc Print V3

[Editable assembly](popcalc-print-v3.f3d) · [Isometric view](finished-assembly.png) · [Front elevation](front-elevation.png) · [Side button detail](wake-button-detail.png) · [Full-size legend outlines](key-legends-1to1.svg) · [Display trim cut pattern](display-trim-1to1.svg) · [CAD and mesh checks](finish-fit-checks.json)

The enclosure is 90.6 × 166.5 × 15.42 mm, or 16.16 mm over the round keys. The seamless 1 mm sleeve uses the shared R4 profile and separates at the two flat service caps. The rear pack and harness clearance and the glass recess set the thickness. The appearance uses cool graphite, slate numbers, muted petrol accents, clay AC and warm white legends. Apply the outlined artwork at scale 1:1 as thin transfer or decal after printing and before installing the keys. All 49 legends follow the firmware mapping. The four screw-head models identify the flush fasteners in the CAD. An optional 0.08 mm matte black PET trim covers the display-edge gap while leaving the active area visible. Cut it at 1:1 and attach it to the clean sleeve after fitting the display.

## Controls and ports

- The side wake control stands 1.18 mm proud. The smooth 8.35 × 2.80 mm pill is 1.22 mm thick and has a continuous 0.34 mm edge roundover. Its base sits inside a matching pocket and hides the flexure and narrow stem. The reinforced pocket needs the matching sleeve in file 01. File 14 gives 0.1325 mm of modeled rest gap and 0.4475 mm nominal clearance after contact, up to where the external pad meets the fixed rim. File 16 has a 0.10 mm shorter nose. Fit the PCB and compare both variants. Select the one that clicks, releases freely and avoids hard loading on the switch at full press. The travel figures describe rigid CAD geometry. TPU flex, switch tolerances and printed fit require a sample. [Omron B3U drawing and operating characteristics](https://components.omron.com/system/files/2023-01/datasheet_pdf/A162-E1.pdf)
- The printable TPU speaker seal in file 15 joins the module gasket to the inside of the grille. Its opening is 11.68 × 3.51 mm. Dry-fit it to the gasket and confirm that the passage stays clear and the seal stays seated when installing the display.
- The 11.58 × 7.68 mm camera throat follows the head sweep, with 0.39 mm nominal clearance at the flat sides. The recessed USB-C pocket accommodates a 13 × 7 mm modeled plug overmold at full insertion. Check the physical camera, cap alignment and intended USB cable before final assembly. [Camera and port checks](port-fit-checks.json)

## Printing

Start with a 0.4 mm FDM nozzle. Use PETG for the shell, caps, keys and stems, and 95A TPU for the flexible pieces. Check that the slicer produces continuous walls at the grille and the seal.

| Files | Qty | Setup |
|---|---:|---|
| 11 | 1 | Print the fit coupon first. The three openings are Ø9.90, Ø11.40 and Ø11.70 mm. |
| 01 | 1 | Print the sleeve on its long straight spine, with a brim and two continuous wall paths. Clip out the four LCD-window ribs and the two temporary support ribs behind the wake-button pocket. Clear the diaphragm opening before fitting the button. |
| 02, 03 | 1 each | Print the caps on the exterior faces. Clean cap seats and screw pilots with the parts off the electronics. |
| 04, 05 | 29, 20 | Print key heads on their undersides at 0.12–0.16 mm layers. For the CAD palette, use clay at SW7 and petrol teal at SW27 and SW49. |
| 06, 07, 08 | 29, 18, 2 | Print the key retainers in TPU. The split retainers go at SW45 and SW49 with the relief toward the bottom cap. |
| 09, 10 | 48, 1 | Use the modeled side orientation, with removable supports as needed. File 10 is only for SW3. |
| 12, 13 | 1 each for fit | Alternate straight stems vary contact height by ±0.16 mm. Use the one that works on the seated PCB. |
| 14, 16 | 1 each for fit | Print the two TPU wake buttons face down at 0.12 mm layers. Fit one to the finished unit. |
| 15 | 1 | Print the acoustic seal flat at 0.12 mm layers. Inspect the four continuous walls before fitting it. |

## Assembly and first article

1. Dry-fit the two caps and four M1.6 × 4 flush screws. Slide the PCB into the sleeve, then fit the camera and speaker, including the acoustic seal. Route the flexes and battery leads against their modeled paths.
2. Fit the TPU key retainers, rigid stems and heads. At SW3, pass the offset stem through the aperture before pressing in the retainer. Measure contact and release with the actual switches, then use a small amount of compatible adhesive on each stem-to-head joint. Keep adhesive away from the running surfaces.
3. Fit the chosen wake button, then check switch release, actuation and side play. Verify the camera through full travel and mate the intended USB-C plug.
4. Connect and seat the display on its four shelves with thin display adhesive. Aim for about 0.2 mm glass recess. Apply the key transfers and wordmark after the finish cures.

The CAD verifies assembly clearance and the print files verify as closed meshes. The hardware still needs the two custom flexes, a qualified finished battery with the modeled lead exit, and a printed first article to check tolerance, switch force, sound and durability. [Keypad fit checks](keypad-fit-checks.json) · [Thin assembly and electrical interfaces](../../validation/thin-redesign/README.md)

