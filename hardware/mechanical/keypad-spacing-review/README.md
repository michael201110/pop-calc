# Keypad vertical-spacing review

Requested22 October2026. Top row stays at the existing position; upper row pitch10.5->11.5mm and numerical pitch12->13mm. Small-key clear vertical gaps1.5->2.5mm; numerical gaps1->2mm. Bottom row shifts7mm down. X positions, diameters,49 identities, matrix mapping, display and95x180x14mm exterior remain unchanged.

`keypad-spaced-preview.svg` / `.png`: updated2D front-layout preview. `key-coordinates-proposed.csv`: importable revised key coordinates (top-left cap rectangles, not PCB footprint centres). `checks.json`: bounds/identity/no-overlap results. Sources preserved in `before/`.

Phase25 update: following the user's correction, this CSV now drives the native Fusion calculator's key centres, front openings, legends and guide bores. The PCB and firmware keymap remain unchanged:44 switch positions require manual reconciliation before assembly. `Phase25Calculator/reports/vertical-spacing-validation.json` records actual native key/cut-face measurements after reopening. Bottom cap edge174.52mm leaves5.48mm to body end; this2D gap is not a qualified internal mechanical clearance. The guide sheet and lower locating pillars were extended/moved in Fusion to accommodate the last row. No enclosure solid is modelled outside Fusion.

Reproduce the2D review: `python hardware/tools/keypad_spacing_review.py`. Native Fusion correction and validation commands are documented in `../fusion360/Phase25Calculator/README.md`. PCB synchronisation and physical retention/USB qualification remain designer-controlled.

Rendering correction: all49 keys now use native SVG circle elements, preserving their existing centres/radii. This avoids the rasteriser approximation of rounded rectangles.
