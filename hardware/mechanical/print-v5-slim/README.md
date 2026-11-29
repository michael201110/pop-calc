# pop!calc slim enclosure

This enclosure fits the [thin-redesign PCB](../../validation/thin-redesign/README.md) with the passive display flex and soldered camera flex lands. For the audited Rev1 PCB and the separate active Focus adapter, start with the [home bench fixtures](../home-bench/README.md).

[Editable Fusion assembly](popcalc-v5-slim-neptune-02.f3d) · [Assembly preview](finished-assembly.png) · [Front view](front-elevation.png) · [Key close-up](keys-closeup.png) · [Side profile](side-profile.png) · [OrcaSlicer plates](orca-plates) · [CAD checks](mechanical-checks.json) · [Slice checks](slicer-checks.json)

The enclosure is 90.60 × 166.50 × 14.52 mm, or about 15.51 mm over the tallest key. The body is 0.90 mm thinner than the V4 Neptune print. The shared 4 mm corner radius and 1 mm wraparound walls meet two removable end caps. Each TPU key collar snaps into a stepped bore, with the top of its flange 0.10 mm below the face. The tallest domed cap stands 0.99 mm above the front face. The tops of the collars sit below it, inside the clearance gap. The 5 key has a tactile dot.

## Print fit samples first

The OrcaSlicer projects are configured for the **Elegoo Neptune 4 with a 0.20 mm nozzle**. They use a 225 × 225 × 265 mm bed, 0.10 mm layers, a 0.12 mm first layer, Arachne walls and 0.22 mm nominal line width. The sleeve prints on its long spine with a 9 mm brim. Open the editable project and check the temperatures and first layer for your filament before slicing. [Elegoo Neptune 4](https://www.elegoo.com/products/elegoo-neptune-4-fdm-3d-printer)

1. Print **01 Key fit** and **09 TPU fit**. The vertical coupon reproduces the two stepped bores in the sleeve's print orientation. Use the middle holes first. The function-key throat and seat are Ø10.28 and Ø10.66 mm. The number-key throat and seat are Ø11.78 and Ø12.16 mm. Adjacent holes vary by ±0.20 mm in diameter. Press the taper of the collar through the case face until its flange seats below the surface. The cap should move freely and the collar should stay seated.
2. Print **07 Stem fit**. Check switch closure and return on the unpowered PCB with a straight stem, the SW3 offset stem and the wake button. Select the stem and wake-button nose lengths that close the switch before the key reaches its stop.
3. Use plain PETG for the rigid plates and dry firm 95A TPU for the collars, wake button and speaker seal. The flexible profile is limited to 0.45 mm³/s. Inspect the sample version of the 0.25 mm minimum collar guide wall under magnification to confirm a continuous perimeter before running the batch.

| Orca plate | What it makes |
|---|---|
| 01 Key fit | Vertical stepped-bore coupon and three sample caps |
| 02 Sleeve | Complete sleeve with a brim and sacrificial print ribs |
| 03 Graphite caps and keys | Both end caps and 27 graphite function keys |
| 04 Slate number keys | 18 ordinary number and operator caps and the tactile 5 cap |
| 05 Teal keys | SW27 and SW49, the two equals caps |
| 06 Clay AC key | SW7 |
| 07 Stem fit | Three contact lengths and the SW3 offset stem |
| 08 Actuator stems | 48 regular stems and the SW3 offset stem. Substitute tested lengths where needed. |
| 09 TPU fit | Two collar sizes, two wake-button lengths and the speaker seal |
| 10 TPU parts | 29 function collars, 18 number collars, 2 relieved corner collars, the wake button and the speaker seal |

Keep the permanent PCB guide braces. Remove the four ribs spanning the display aperture and the two temporary ribs behind the wake-button pocket. Supports are enabled for the horizontal actuator stems. The caps print face down. The key heads print on their underside.

## Assemble and dry-fit

- Fit the service caps and four flush M1.6 × 4 screws. Check the camera through its full stroke and seat the actual USB-C plug. The CAD test uses a 13 × 7 mm plug shoulder.
- Slide in the PCB before loading the keys. Insert each collar from the front, with the narrower tapered snap bead first. Face the reliefs on SW45 and SW49 toward the bottom cap. At SW3, feed the offset stem through the bare opening before seating the collar. Use adhesive at the cap-to-stem joint only after fit and return have been checked.
- Seat the switch pill and speaker seal. The second wake-button nose is 0.10 mm shorter. Route the cables before bonding the display on its four pads. Fit the matte black PET trim and use the 1:1 artwork for white transfers or UV decals. [Display trim template](display-trim-1to1.svg) · [Key legends](key-legends-1to1.svg)
- The battery fit uses a **63.5 × 81 × 2.8 mm nominal body envelope**, with 1.00 mm of additional depth allowance and 0.10 mm between the resulting keepout and the rear wall. The three leads turn in the plane of the PCB. Qualify a protected pack with a 10 kΩ NTC and at least 3 A continuous discharge. Check the supplier's worst-case finished dimensions including the protection board, wrap and lead exit against the CAD envelope. The stock LP286380 is rated at 2 A continuous and was used as a dimensional reference. [LP286380 supplier drawing](https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP286380_3.7V_2000mAh.pdf) · [Battery and harness requirements](../../docs/battery-selection.md)

All ten OrcaSlicer plates sliced with zero warnings. The CAD checks cover the 49 keys at three travel positions, the re-formed display tail, clearances at both ends of the camera flex, and 17 camera positions across the 8 mm stroke. The display tail uses a nominal 0.86 mm neutral-axis bend radius and needs a dry fit with the actual panel. Physical fit, switch feel, TPU extrusion, camera travel and port access require a first article. The calculator also needs the two custom flexes before electrical bring-up. [Existing electronics and cable interfaces](../../validation/thin-redesign/README.md)

## Optional camera-free cap

Swap part 02 for the [blank top cap](18-blank-top-cap-no-camera.stl) when the camera is deferred. It closes the opening while keeping the original two screw seats and sleeve mating geometry. Use the [camera-free Orca plate](optional-plates/18-blank-top-cap.3mf) in PETG or edit the [STEP](18-blank-top-cap-no-camera.step). This plate sliced in 26 minutes with zero warnings or support material.
