# Rev1.1 compact-power branch — work in progress

12 November 2026 · KiCad 10.0.5

## Status

**Not a release candidate.** The only verified fabrication candidate remains
`hardware/popcalc.kicad_pcb` (Rev1.0, SHA-256
`4ff44ad0…bcd511`, 0 DRC / 0 unconnected / 0 parity). This folder is the
starting point for the Rev1.1 re-layout, not an adopted board.

## Base

`popcalc-rev1.1-wip.kicad_pcb` is a copy of the compact-power/Hall draft. It
already contains the compact U4/L1 and U9/L2 placements and their local power
routing, but it is a draft with:

- a broken `/Power/REG_EN` shortcut at SW53 (R33/U4 disconnected),
- no +3V3 bus for the camera Halls,
- stripped USB DP/DM routes,
- the U4 EN pad blocked by SYS_RAW and REG_3V3,
- B.Cu Hall sensors and the old silkscreen/dangling-stub findings.

## Required sequence

1. **U4 EN access.** Re-place C9 and the SYS_RAW/REG_3V3 feeds, or move/rotate
   U4, so pin 14 has a legal via or surface route. The experiments in
   `hardware/validation/release-audit-20261111/pass-log.md` show that moving
   only REG_3V3 or only SYS_RAW is insufficient.
2. **REG_EN topology.** Remove the compact shortcut, restore the production
   R33/SW53 tree, then route R33 → U4.
3. **Single-sided Hall conversion.** Move SW53 left, flip U12/U13/C65/C66 to
   F.Cu at 270°, add the F.Cu +3V3 bus and via, and re-route D52→U12 /
   D53→U13.
4. **USB.** Route DP/DM from J1 to U1 with a deliberate detour around the
   compact power stage; keep the pair adjacent and length-documented.
5. **DSI.** Re-route the clock and data-0 pairs as a bundle with matched
   lengths and a consistent F.Cu reference. The local meander attempt failed
   because the J61 escape is too dense.
6. **Audit.** Re-run DRC/ERC/parity, the high-speed length audit, DFM, and the
   fabrication package. Only then consider replacing Rev1.0.

## Why this is a branch

The compact draft cannot be merged into Rev1.0 by moving footprints or copying
local tracks. The attempted backlight transplant produced 125 violations and
the compact EN patches shorted to SYS_RAW/REG_3V3. A successful Rev1.1 needs a
fresh placement/routing cycle on the right side of the board.

Do not fabricate or power this branch.
