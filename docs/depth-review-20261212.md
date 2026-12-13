# Fusion V7 version 29 · 13.92 mm sleeve

Print Sleeve, Camera-cap and USB-cap together as a matched set in millimetres. All three meshes passed paired-edge checks. The screw axes moved to Z 4.45 mm. Do not mix parts with earlier versions. The camera end uses X ±40.50 mm and the USB end uses X −33.60 and +36.20 mm.

Use four M1.6 × 6 mm T5 machine screws with 90° countersunk heads measuring 3 mm across. They replace the M2 screws. Check the printed 1.25 mm pilots and test tapping M1.6 × 0.35 on a sample before assembly. Check for cracking, head fit and thread strength. Fusion measured 1.55 mm of flat rim at all four recesses. Version 28 had 0.42–0.53 mm. Check PCB insertion with the new supports before fastening. The only modelled screw overlap with the checked parts was 4.10 mm of thread engagement in each anchor.

The camera opening follows the carriage with 0.32 mm nominal clearance and a 0.10 mm bevel. In Fusion, 869 solid tests across 17 positions over 8 mm found no interference against the sleeve, camera cap, upper screws or SW53. Verify travel with the actual flex installed and check the end seams on a test print. Use a dummy pack for fit testing. Printed tolerances and strength remain unverified.

The PCB startup revision adds U17, a SOT-23-3 supervisor envelope (formerly SC-70; footprint respun 2026-12-12, recheck clearance at the former C63 site), in the former C63 area. C3, C50 and C63 also moved. Fusion v29 still shows the original C3/C50/C63 layout and carries the old C63 proxy where U17 now sits. Refresh those component envelopes and repeat the populated insertion sweep before printing the final sleeve. Do not force the board past the support.

Fit-print files are in D:\popcalc-offload\popcalc-v29-camera-fit-20261212.

## Historical version 28 · 13.92 mm sleeve

Print Sleeve, Camera-cap and USB-cap together as a matched set in millimetres. All three meshes passed paired-edge checks. The depth and screw axes are unchanged from version 27.

Use four M1.6 × 6 mm T5 machine screws with 90° countersunk heads measuring 3 mm across. They replace the M2 screws. Check the printed 1.25 mm pilots and test tapping M1.6 × 0.35 on a sample before assembly. Check for cracking, head fit and thread strength. The camera corner has 0.48 mm of flat rim around the head, up from 0.08 mm. The smallest rim is 0.42 mm at the USB end. The only modelled screw overlap with the checked parts was 4.10 mm of thread engagement in each anchor.

The camera opening follows the carriage with 0.32 mm nominal clearance and a 0.10 mm bevel. In Fusion, 869 solid tests across 17 positions over 8 mm found no interference against the sleeve, camera cap, upper screws or SW53. Verify travel with the actual flex installed and check the end seams on a test print. Use a dummy pack for fit testing. Printed tolerances and strength remain unverified.

Fit-print files are in D:\popcalc-offload\popcalc-v28-camera-fit-20261212.

## Historical version 27 · superseded M2 hardware

The cloud document is saved at version 27. Body depth is 13.92 mm excluding keys, with 1 mm nominal walls. The PCB, keypad and front face stayed fixed. Rear Z is −5.05 mm and the inner rear face is −4.05 mm. The pack now spans −3.60 to −0.50 mm. Both cap registers follow the new section. The upper screw axes moved forward 0.60 mm to Z −1.65 mm. Both M2 reinforcements and pilots are aligned. Keep the modelled 3.8 mm maximum countersunk head envelope. Check the narrow rim around each recess on a test print.

The moving camera carriage was sampled at 17 positions over 8 mm. 869 solid checks against the sleeve, camera cap, upper screws and SW53 found no intersections. The static rear fit screen found only the expected screw threads in pilot material. This checks rigid envelopes. The flexible cable, fastener torque, printed tolerances and pack expansion need physical tests. Start with a 63.5 × 81 × 3.1 mm dummy pack. Never clamp a pouch to achieve the target depth.

Fit-print meshes are in D:\popcalc-offload\popcalc-13p92-fit-20261212. All three binary STLs passed paired-edge checks in mm. Use them as a matching set.

## Historical version 26 comparison

The earlier enclosure measured 14.52 mm deep excluding exposed keys. Rear plane is −5.65 mm, inner rear face −4.65 mm, front face +8.87 mm. The 3.10 mm battery reference runs from −3.85 to −0.75 mm. The PCB underside is at zero.

Transient solid intersections in Fusion kept the electronics and front face fixed. Moving only the rear wall by 1 mm intersects the pack by 0.20 mm (1,028.7 mm³). Moving the pack closer to the PCB removes the overlap in the rigid-body model.

| Sleeve depth | Shift pack toward PCB | Nominal pack to PCB | Nominal pack to rear wall |
|---|---:|---:|---:|
| 14.52 mm | 0 | 0.75 mm | 0.80 mm |
| 13.92 mm | 0.25 mm | 0.50 mm | 0.45 mm |
| 13.52 mm | 0.475 mm | 0.275 mm | 0.275 mm |

Both shifted pack trials cleared the PCB substrate and rear sleeve in the solid checks. The 1 mm trial leaves about 0.279 mm between the flat inner rear plane and the camera chassis minimum Z. Both end caps intersect the shifted sleeve unless their rear profiles are also revised. The current upper screw head envelopes reach −4.15 mm and require new seating locations at either reduced depth. The existing threaded shanks intersect the pilot material as expected from envelope geometry.

Try 13.92 mm first with a dummy pack. Preserve 1 mm walls and the front datum. Update the cap sections, screw seats and pilots, battery retention and lead exits, then repeat camera travel, insertion, plug and fastener checks. These static clearances do not include print error, insulation, board deflection, pack expansion or adhesive. Confirm the battery manufacturer's required allowances before selecting the final depth. Version 27 implements the 13.92 mm option.
