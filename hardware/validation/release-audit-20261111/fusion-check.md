# Fusion mechanical check — 12 November 2026

Fusion 360 MCP · active camera assembly plus imported full concept model

## Documents

- Active assembly: **pop!calc camera module v3** (camera module, cap, chassis, rods, camera, cover, adapter).
- Imported reference: `hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d` as a temporary "Untitled" document (30 occurrences).

## Coordinate check

The full concept model maps to KiCad with:

- KiCad X = Fusion X + 50.3
- KiCad Y = Fusion Y + 9.33

The PCB reference occurrence is named
`Unified_PCB_REFERENCE_SUBSTRATE_ONLY_NO_HEIGHT_APPROVAL` and spans
Fusion X 4.99–90.01, Y 13.99–177.51, Z 5.03–9.99 mm.

## SW53 / camera-cap clearance

- SW53 is at KiCad (92.30, 30.84) → Fusion (42.00, 21.51).
- The moving camera cap `Pop_Up_Camera_Phase24B_EDITABLE_EMBEDDED` spans
  Fusion X 51.98–93.01 (KiCad X 102.28–143.31).
- SW53 is therefore about **10 mm left of the moving cap** and is not covered
  by it. The 2.63 mm left shift does not move it under the cap.
- SW53 remains an internal service switch; no external actuator opening is
  required by the current concept.

## Magnet body save — 12 November 2026

The camera assembly was saved as a separate cloud document:
**pop!calc camera module v3 + magnet**, currently version 5
(`urn:adsk.wipprod:dm.lineage:dE0Zh7oXSUG7bAF3lIDb-w`). The original
**pop!calc camera module v3** remains unchanged.

The deployed magnet is attached to the moving cap, not left as loose root
geometry:

- The 5.4 × 2.8 × 1.0 mm tab is merged into the `Cap` body. The Cap body now
  spans Fusion X -21.45 to 11.50 mm; the extra 5.4 mm on the left is the tab.
- The magnet is a child component of `Cap:1` named
  `Endpoint magnet Ø2.5 × 1 mm:1`, fixed to the cap. Its occurrence transform
  is (-19.65, -6.60, -5.86) mm, and its 2.5 mm diameter × 1.0 mm body spans
  Z -5.86 to -4.86 mm. The magnet centre is therefore
  (-19.65, -6.60, -5.36) mm, as specified in the placement image.
- The document reports `isSaved = True` with no unsaved changes. The Cap body
  and magnet occurrence persisted after closing and reopening the saved
  document.

The original document remains the clean assembly without the magnet.

## What this does not qualify

- The enclosure occurrence is named
  `Enclosure_180x95x14_SPLIT_SHELL_CONCEPT` and the PCB reference is named
  `..._NO_HEIGHT_APPROVAL`. These are concept bodies, not manufacturing
  drawings.
- The full concept model contains no PCB component 3D bodies, no SW53 3D body
  and no Hall bodies. The separate `pop!calc camera module v3 + magnet`
  document now carries the magnet/tab reference bodies. Component-height
  clearance, switch-button access and the enclosure opening cannot be signed
  off from this model.
- The camera module v3 assembly is the authoritative cap/magnet model used for
  the Hall track. The full model's embedded Phase24B camera placeholder is not
  used to move the Hall centres.

## Conclusion

The SW53 move is mechanically plausible at concept level and does not conflict
with the moving camera cap. The enclosure/service-opening and component-height
checks remain a mechanical qualification gate; they are not closed by this
model.
