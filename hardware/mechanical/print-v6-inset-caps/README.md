# pop!calc with inset end caps

[Offline 3D viewer](inset-enclosure.html) · [Editable STEP case](cad/popcalc-inset-case.step) · [Exploded view](exploded-ends.png) · [OrcaSlicer plates](orca-plates)

![Assembled pop!calc with the sleeve wrapping around both ends](finished-assembly.png)

The continuous sleeve covers the edges of both end caps. The caps sit **0.60 mm** inside the sleeve so the seam is visible from the ends. The nominal case measures **90.60 × 167.70 × 14.52 mm** with 1 mm walls and 4 mm corner radii. The tallest domed key brings the depth to 15.51 mm. The visible lip adds 1.20 mm to the overall length compared with the previous slim case. [Xiaomi screwdriver case design reference](https://www.mi.com/global/product/xiaomi-electric-precision-screwdriver/)

The 0.22 mm clearance per wall and 0.15 mm cap edge breaks help the caps slide in without scraping the sleeve. Both exposed sleeve edges have a 0.22 mm bevel. Four accessible countersunk M1.6 × 4 mm screws seat inside the rim. The raised bearing webs are formed with ramps in the sleeve's print direction.

## Print in this order

1. Print **11 Inset end fit**. It includes the USB cap and the real lower 7.85 mm of the sleeve. Deburr the parts and test the fit, screwdriver access and countersink seating. Try the USB-C plug you plan to use. The modeled plug shoulder is 13 × 7 mm. Orca estimates 2 h 46 min for this plate.
2. Print **01 Key fit**, **07 Stem fit** and **09 TPU fit** to choose collar clearance, stem travel and wake-button nose length. The stepped inserts sit 0.10 mm below the face. The function-key bore and seat are Ø10.28 and Ø10.66 mm. The number-key bore and seat are Ø11.78 and Ø12.16 mm. The coupon includes ±0.20 mm diameter alternatives.
3. Print **02 Sleeve** on its long spine with the included brim. The external case is PETG. Use firm 95A TPU for the key collars, wake pill and speaker seal. The editable projects use an Elegoo Neptune 4, 0.2 mm nozzle, 0.10 mm layers and 0.22 mm nominal line width. Orca estimates 14 h 37 min for the full sleeve. Check temperatures on your filament.
4. Print both service caps face down and the keys on their undersides. For the camera-free version, substitute **12 Inset blank top** for part 02 on the caps plate. The [blank cap is also editable as STEP](cad/inset-blank-top-cap.step).

## Fit and service

- Parts 01 through 03 form the revised enclosure. Fit the sleeve and both caps from this revision together. Use the camera-free top cap in place of part 02 when the camera is omitted.
- Remove the four display-window ribs and two temporary wake-button ribs. Keep the guide braces and the cap screw ramps. Slide the unpowered PCB into its guide rails from the USB-C end before installing the keys. Connect the flexes after seating the PCB.
- Install the key collars from the front and feed the SW3 offset stem through its bare opening before seating that collar. Face the SW45 and SW49 reliefs toward the USB end. Test switch closure and return before securing the stems. Apply the legends at actual scale. [Key legends](key-legends-1to1.svg) · [Display trim](display-trim-1to1.svg)
- Seat the caps squarely and snug the screws by hand after the fit coupon passes. For removal, undo the two screws on that end and lift the cap with a strip of low-tack tape. Keep the pull axial and away from the USB receptacle or camera.
- The camera version was checked across the 8 mm stroke. Verify the real camera returns fully, the cable stays clear, and the USB plug seats with the finished cap fitted.

## Electronics and verification

The case fits the [thin-redesign PCB](../../validation/thin-redesign/README.md) with its passive display flex and soldered camera-flex termination. The first-article PCB release uses a separate active display adapter and has its own [bench print fixtures](../home-bench/README.md). See the [home-build guide](../../../docs/home-build.md) for the transition from bench to handheld. The two custom flexes and protected battery still need qualified hardware.

CAD checks cover the 17 camera positions, both ends of the rolling flex, cap extraction, nine USB plug alignments and clearance from the new rim and anchors at 86 PCB insertion positions with the cables disconnected. All 19 printable meshes are watertight and the 12 OrcaSlicer projects sliced without warnings. The electrical enclosure fit and print tolerances still need a physical sample. [End and service checks](end-checks.json) · [Registered fit checks](mechanical-checks.json) · [Slicer results](slicer-checks.json)
