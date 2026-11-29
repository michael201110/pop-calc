# USB-C center and clearance check

Read-only check of the active native Fusion document `pop!calc v12` on 25 October 2026. No Fusion geometry or PCB data was changed.

## Current model evidence

The enclosure-width parameter is 95 mm. The Fusion `usb_x` parameter is 74.5 mm, so the USB-C reservation is 27.0 mm off the enclosure-width centre at 47.5 mm. The connector body reservation bounds are X=70.03..78.97 mm, Y=170.15..177.5 mm, Z=6.6..9.91 mm. The separate external plug envelope bounds are X=68.335..80.665 mm, Y=174..194 mm, Z=6.48..10.18 mm; most of that envelope extends beyond the enclosure and it is not the device body.

The modelled 605090 battery envelope bounds are X=17..67 mm, Y=80..170 mm, Z=7..13.5 mm. The side-retention feature bounds are X=15.8..68.2 mm, Y=79..171.2 mm, Z=7.2..13.2 mm. At the present USB position, the connector-body box clears the right-side retention wall by 1.83 mm in X; the external plug envelope is only 0.135 mm clear of that wall in X. These are nominal CAD envelope results, not manufacturing tolerances or fit qualification.

At a centred USB position of X=47.5 mm, the connector body translates by -27 mm to X=43.03..51.97 mm. The separate lower locator body is X=16.6..67.4, Y=170.4..171.2, Z=7.2..12.9 mm, so its axis-aligned bounds overlap the connector body bounds. This identifies the lower locator crossbar as the immediate modelled obstacle to centring. An exact B-rep interference volume was not computed. The battery-body Y bounds end at 170.0 mm while the connector body begins at 170.15 mm: only 0.15 mm nominal separation, which is not a qualified tolerance allowance.

The native Fusion change history confirms `usb_x` was changed from 47.5 mm to 74.5 mm to move the reservation clear of the lower locator. It did not establish that a centred port is impossible. A centred design would require a native Fusion study of a local relief in that locator and possibly connector movement toward the end wall, while preserving cell clearance, wall support, plug access, and the approved 180 x 95 x 14 mm exterior. The exact battery manufacturer drawing and finished connector/plug fit are still absent.

## Quilter implication

The currently running full-layout job stages J1 for placement rather than fixing it to a verified case datum. It can assist with one-face SMT, but its resulting USB-C position cannot be accepted without comparing it against the enclosure opening, mating-plug envelope, battery, and retention. The production PCB is unchanged.

## Next engineering step

In Fusion, study a centred J1 plus local retention relief and small end-wall adjustment as a packaging candidate; then compare it with the actual GCT USB4105-GF-A body and plug envelope and a manufacturer-qualified protected 605090 pack. Do not compress the battery or remove the retention feature without checking pack restraint and assembly loads. Do not move or route the production PCB until the datum and required clearances are settled.

Status: **CAD envelope review only**. No physical fit, tolerance, battery safety, or connector insertion test was performed.

## Updated native-solid packaging trial — 25 October 2026

A subsequent read-only Fusion test used temporary B-rep copies of 103 saved physical bodies, rather than relying on bounding-box overlap alone. Source: `hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_centered_usb.py`; run through `python hardware/tools/run_phase27_fusion.py ... --read-only`. The saved `pop!calc v12` model, all its parameters and the canonical PCB hash (`e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`) remained unchanged. This updates the earlier bounding-box-only statement above.

At the current off-centre location, the connector-body reservation has no positive-volume collision; its nearest measured gap is 0.045 mm to the PCB substrate. The separate rectangular external plug/cable reservation overlaps shell and substrate solids, so plug insertion is not demonstrated. Moving the connector body 27 mm to the 47.5 mm centre produces a 19.3819 mm³ collision with the battery side-retention feature. Moving it centred and 1.4 mm toward the end edge removes that retention collision and leaves 0.35 mm nominal separation to it, but the connector body then intersects front/rear shell material because the new opening and local relief have not been modelled. The external plug envelope still intersects shell/substrate geometry in these trials.

These plug/cable reservations are rectangular envelopes, not a manufacturer-exact mating plug/cable model. The centered/outward result is a plausible next Fusion packaging candidate, not a released position: an opening and local retention relief, precise port/edge datum, board copper/hole margin, exact plug access and qualified battery geometry all remain to be checked. Do not compress the pack or move the connector in the production PCB based on this study.
