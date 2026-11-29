# pop!calc engineering handoff

29 November 2026

The current slim build combines the front-side thin main PCB, passive Focus flex and the native V7 enclosure. The Rev1 bench build uses its own front-side main PCB and the rigid Focus adapter. Board selections, model archives and assembly files are linked from the [hardware index](../hardware/README.md).

| Build | Placement | Source and package |
|---|---|---|
| Thin handheld | 236 Top, 0 Bottom | [KiCad](../hardware/validation/thin-redesign/pcb/popcalc.kicad_pro) · [Package](../hardware/fabrication/thin-main-first-article/README.md) · [Board hash and counts](../hardware/fabrication/thin-main-first-article/check/release-counts.json) |
| Rev1 bench | 231 Top, 0 Bottom | [KiCad](../hardware/popcalc.kicad_pro) · [Package](../hardware/fabrication/rev1-20261129-single-sided/RELEASE.md) · [Board hash and counts](../hardware/fabrication/rev1-20261129-single-sided/main/check/release-counts.json) |

The four-layer stack and existing pin maps are retained. J2 sits at KiCad X 61.880 mm, Y 86.100 mm on the front of both boards. The pin-1 mark points toward the display. The connector-to-fuse route is 0.60 mm wide. The thin board puts U15, U16, C100–C102 and R100 on the front and leaves J60 for hand termination. D50 stays registered to the V7 exam window. [Placement, DRC and mechanical evidence](../hardware/validation/single-sided-20261129/README.md)

The PCB reliability pass routes J1 D+ and U8.5 with full copper connections. Thin C100 and C101 now share the 4.7 µF part already specified at C58. The release checker verifies the physical compatibility of these boards with the earlier V7 fit reference. [Current PCB reliability evidence](../hardware/validation/pcb-hardening-20261129/README.md)

Fusion's **pop!calc V7 - Complete Parametric Calculator** in Admin Project holds the current complete assembly. The [native V7 archive and STEP](../hardware/mechanical/fusion360/V7/README.md) identify the cloud version and the thin PCB revision used for CAD registration. The 25 named enclosure parameters include the master profile, wall, depth, cap fit, pill and optical guide. The physical key centers and the LCD datum follow the frozen KiCad layout and registration. [Key map](../firmware/keymap.json) · [Fusion clearance check](../hardware/mechanical/fusion360/validate_assembly.py)

Run these checks from the project directory before quoting a release.

```powershell
python tools/check_workspace.py
python tools/check_first_article.py --json
```

Use the [first-article guide](first-article-release.md) for the build sequence. The host tests and six target-image packages are digital evidence. Initial electrical bring-up, the actual flexes and harness, exam LED visibility, camera travel, pack protection and print fit remain physical checks. Keep JP1 open during initial bench inspection and rail tests. [Power test procedure](../hardware/docs/power-qualification.md)

Git tag **audit-baseline-20261128** records the prior sources and phase logs. The latest placement checks and board hashes belong to the files linked above. The [dated audit](../hardware/validation/repo-audit-20261128/README.md) records the previous checkout.
