# Phase 27 native Fusion prototype work

This directory preserves Phase 27 fit-study evidence. The old local Fusion assembly and its standalone front and rear shell exports were removed from the project. The reports record the historical prototype. See [the mechanical handover](../../../../docs/phase27-mechanical.md) and [the prototype plan](../../../../docs/phase27-prototype-completion.md).

- `native/popcalc_phase27_fit_coupons.f3d` contains the 14-parameter process fixture.
- `exports/step/` and `exports/print-fit/` contain the remaining fit-study parts and coupons in millimetres. Native STEP reopen and STL topology and dimensions were checked.
- `views/`: actual Fusion views, including repaired screw ligaments, cable clamps, deployed camera and process specimens.
- `reports/`: native audit, initial rejected meshes, repair, 49-position sweep, exact export hashes, saved/reopened checks and raw execution logs.
- `scripts/`: executed native Fusion implementation. Do not rerun one-shot repair against the finished model; read script assertions first.

No PCB source or electrical selection was changed. Battery 6.5mm study, key seating datum/44 PCB centre differences, camera raw head/dynamic cable/motor support and side-control electrical integration remain gates. Prior Phase26/26B/26C artifacts are retained for history; their old export sets are not the current print-study package.
