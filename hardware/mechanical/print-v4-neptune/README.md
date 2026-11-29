# pop!calc for the Neptune 4

[Editable Fusion assembly](popcalc-neptune-02.f3d) · [Assembly preview](finished-assembly.png) · [Front view](front-elevation.png) · [Wake button detail](wake-button-detail.png) · [OrcaSlicer plates](orca-plates) · [CAD checks](mechanical-checks.json) · [Slice checks](slicer-checks.json)

The enclosure is 90.60 × 166.50 × 15.42 mm, or 16.21 mm at the highest point of the tactile 5 key. The case uses a shared 4 mm corner radius, a 1 mm wraparound sleeve and separate service caps. The recessed teal wake button is one rounded pill with a hidden stem. Matte black trim closes the joint around the display. The pale legends identify all 49 keys. The tactile dot on 5 marks the centre of the number pad.

## Print the samples first

Use the **Elegoo Neptune 4 with a 0.20 mm nozzle**. The supplied OrcaSlicer 2.5.2 projects use a 225 × 225 × 265 mm build volume, 0.10 mm layers, a 0.12 mm first layer, Arachne walls and 0.22 mm nominal line width. They retain the intended part orientations, use a 9 mm sleeve brim and include a low-flow prime line for the small nozzle. Open the projects as projects, set the temperatures for your filament and re-slice locally. The estimates in the slice report are from OrcaSlicer. [Elegoo build volume](https://www.elegoo.com/products/elegoo-neptune-4-fdm-3d-printer)

1. Start with **01 Key fit**. This prints the two key sizes and the bore coupon in the sleeve's orientation. The lower row is for function keys and the upper row is for number keys. Along the printer's positive Y axis the three apertures increase by 0.20 mm in diameter per step. The middle apertures are Ø10.46 and Ø11.96 mm. Press the respective collar into the centre hole and check that the cap slides freely.
2. Print **07 Stem fit** and **09 TPU fit**. Check a regular key, the offset SW3 assembly and the wake switch on the actual unpowered board. Verify that each returns after a press and clicks before reaching its stop. Select the stem and wake-button nose length before printing a batch.
3. The rigid plates are plain PETG. The flexible plates model firm TPU, with a 0.45 mm³/s flow limit. Try dry 95A TPU on the sample plate first. If the small nozzle cannot feed it consistently, print the rigid parts at 0.20 mm and use a 0.40 mm nozzle with an appropriate TPU profile for files 06–08 and 14–16. The flexible geometry also works as a starting point for a short print-order test. The speaker seal can be cut from thin compressible gasket sheet using the supplied pattern. [Small-nozzle material guidance](https://help.prusa3d.com/article/prusa-nozzle-types-for-nextruder-printers_928993) · [Speaker gasket cut pattern](speaker-gasket-cut-pattern.svg)

| Orca plate | What it makes |
|---|---|
| 01 Key fit | Vertical coupon and three sample caps |
| 02 Sleeve | Full sleeve, spine down, with removable print ribs |
| 03 Graphite caps and keys | Both service caps and 27 graphite function keys |
| 04 Slate number keys | 18 ordinary number and operator caps and the tactile 5 cap |
| 05 Teal keys | SW27 and SW49, the two equals caps |
| 06 Clay AC key | SW7 |
| 07 Stem fit | Three contact lengths and the SW3 offset stem |
| 08 Actuator stems | 48 regular stems and the SW3 offset stem. Substitute supported alternatives where the fit test calls for them. |
| 09 TPU fit | Two collars, two wake-button lengths and one speaker seal |
| 10 TPU parts | 29 function collars, 18 number collars, 2 relieved corner collars, the wake button and the seal. Print the wake button separately if you want its own accent colour. |

The CAD uses 0.34 mm minimum guide walls in the TPU collars. Eleven rear braces and one front brace tie the PCB guides to the sleeve to eliminate the floating sections found in the first slice. Keep the permanent braces. Remove the four ribs spanning the display opening and the two narrow temporary ribs behind the side-button seat before installing electronics. Support is enabled for the horizontal actuator stems. The face-down service caps and domed key heads use the authored orientations.

## Assembly and finish

- Dry-fit the caps and four flush M1.6 × 4 screws. Verify the camera through its full stroke and check your USB-C plug fully seats. The modeled plug shoulder is 13 × 7 mm. [Port fit checks](port-fit-checks.json)
- Slide the PCB in before installing the front-loaded keys. Put the two relieved collars at SW45 and SW49, with their reliefs facing the bottom cap. At SW3, insert the offset stem through the bare opening before seating its collar. Use a small amount of compatible adhesive only at the cap-to-stem joint after dry-fitting.
- Fit the speaker seal and route the cables before attaching the screen. The 8.35 × 2.80 mm wake pill sits inside its pocket and projects 1.18 mm. The alternate nose is 0.10 mm shorter. Check the switch can release cleanly with the board seated.
- Seat the Focus display on its four pads with thin display adhesive. Aim for about a 0.2 mm recess and use the 0.08 mm matte black PET cut pattern to cover the edge gap. For the pictured finish, use graphite for the sleeve and caps, slate for the number keys, teal for both equals keys and clay for AC. Apply the pale legends as 1:1 white transfer or UV decals. [Display trim pattern](display-trim-1to1.svg) · [Legend outlines](key-legends-1to1.svg)

The fit evidence covers the registered CAD assembly, the 49-key mechanism, camera motion, the battery reserve and OrcaSlicer toolpaths. Print the samples before committing to the sleeve. Switch feel, TPU extrusion, camera fit and USB seating still need a physical first article. The real calculator also needs the two custom flexes and a qualified finished battery with the modeled lead exit. [Existing electronics and cable interfaces](../../validation/thin-redesign/README.md)

