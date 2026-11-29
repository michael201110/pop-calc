# pop!calc Print V2

[Editable Fusion assembly](popcalc-print-v2.f3d) · [Finish preview](finish-preview.png) · [Vector preview](front-finish.svg) · [1:1 legend artwork](key-legends-1to1.svg) · [CAD and mesh checks](port-fit-checks.json) · [Camera detail](camera-detail.png) · [USB-C detail](usb-detail.png) · [Wake button detail](button-detail.png)

Print V2 uses the 4 mm shared corner profile, a seamless wraparound sleeve with 1 mm walls, and separate end caps. The 15.42 mm body is 16.16 mm over the domed keys. The proposed finish is graphite PETG and charcoal TPU with slate number keys, teal equals keys and a clay-coloured AC key. The legend sheet uses the firmware's primary key assignments.


## Refined end details

- The camera throat is **11.58 × 7.68 mm** with a small bevel. The former 33.95 mm-wide opening included hidden carriage space. The 10.80 × 6.90 mm head travels through the new cap with 0.39 mm nominal clearance at the flat sides. The full swept CAD bounds fit with a simultaneous ±0.10 mm transverse offset. The parked head sits 0.35 mm below the cap face.
- USB-C has a **9.75 × 4.10 mm throat** and a recessed, radiused cable pocket. The rear cut clears the PCB edge and the front seating envelope preserves room for a **13 × 7 mm** plug overmold at the modeled mating depth. Try the intended cable on the printed cap before assembly. [GCT USB4105 drawing](https://gct.co/files/drawings/usb4105.pdf) · [USB-IF mating guidance](https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf)
- The TPU wake button has an **8.35 × 2.80 mm** pill-shaped cap and projects **1.18 mm** from the side. A bevel and three shallow cross grooves make it easier to identify by touch. The centre moves on a flexible membrane with a nominal 0.25 mm gap between the pad and its fixed rim. The contact is 0.16 mm from the switch envelope at rest. Check the printed button for reliable actuation and return with the PCB seated.

## Print order and setup

Use a 0.4 mm FDM nozzle as the starting setup. Use PETG for the rigid parts and 95A TPU for the retainers. The STLs are in millimetres and oriented with the intended build surface at Z zero. Slicer line width, seam placement and dimensional compensation depend on the printer and material. Check the walls and small grille slots in layer preview. [Prusa modelling guide](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) · [Prusa flexible-material guide](https://help.prusa3d.com/article/flexible-materials_2057)

| Files | Qty | Setup |
|---|---:|---|
| 11, 04, 05, 06, 07, 09, 12, 13 | One each for fit | Print these first. Coupon apertures from left to right are Ø9.90, Ø11.40 and Ø11.70 mm. Compare retention and smooth motion. The two alternate stems change the contact height by 0.16 mm in either direction. |
| 01 | 1 | Side down on its long straight spine. Start with 0.16–0.20 mm layers, two continuous wall paths and an 8–10 mm brim. Four integral breakaway ribs divide the large display opening into short bridges. Clip them from the display window and clean the edges before fitting the glass. |
| 02 and 03 | 1 each | Exterior faces down. Check for an elephant foot around the cap seats, locator tabs and screw openings. |
| 04 and 05 | 29 and 20 | Undersides down. Use 0.12–0.16 mm layers to smooth the domes. Print SW7 in clay and SW27 and SW49 in teal for the preview finish. |
| 06, 07 and 08 | 29, 18 and 2 | Print the retainers in TPU. The split-back pair in file 08 goes at SW45 and SW49. Point each relief toward the bottom cap. |
| 09 and 10 | 48 and 1 | Print the actuator stems on their sides with removable supports where needed. File 10 belongs at SW3. Remove support texture from the retainer and head mating areas. |
| 14 | 1 | TPU side wake button. Print with its outside face down. Seat it in the side slot after the PCB is installed and check return travel. Use thin layers to retain the three grip grooves. |

## Assembly and qualification

1. Dry-fit the caps with the four M1.6 × 4 flush screws. Clean up print flash at the tab edges and pilots before assembly. The shared-profile revision already relieves the top collars where they meet the sleeve.
2. Slide the PCB in before fitting the keys. Register the camera and speaker, route the cables, and check the connector seating. Leave room for the confirmed finished battery and its lead exit.
3. Press the TPU retainers into the face. Fit the rigid stems and dry-fit the heads. At SW3, pass the offset stem through the bare aperture first, then fit the retainer over the stud. Use a small amount of compatible adhesive at the head-to-stud joint after checking movement, keeping it away from the TPU running surfaces.
4. Select the contact length on the actual board with the fit pieces. Set a small positive rest gap and use a thin compliant contact pad on the stem tip. Verify release, actuation and overtravel on one function key and SW3 before repeating the stack. The sampled 0.40 mm CAD movement is a clearance check, and the TPU stop and switch still require a force and travel check.
5. Connect the screen flex through the window. Seat the glass on the four ledges using thin display adhesive, shimmed to the measured glass thickness. Aim for roughly 0.2 mm recess below the sleeve. Apply the optional 1:1 legends as white transfer or decal artwork after the finish cures.

The revised end caps clear the sleeve, fixed hardware and the camera through all 17 sampled positions. The V2 package includes 14 watertight meshes. [V1 keypad and LCD mount checks](keypad-fit-checks.json) The V5 electrical prototype still needs the two custom flexes and a qualified finished battery pack. Actual print fit, switch feel, durability and integrated first-article operation require a hardware sample. See the [thin assembly design and pin mapping](../../validation/thin-redesign/README.md).




