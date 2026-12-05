# pop!calc engineering handoff

> **Board scope:** The notes below cover the Rev1/V7 bench and slim work. New main-board work belongs in [Rev2 Direct](../hardware/rev2-direct/README.md). The [Rev1 project is archived](../hardware/archive/README.md).


29 November 2026

Rev1 is the current pop!calc main project. Use the front-side 231-placement release with the rigid Focus adapter and the straight host cable on an open bench. [KiCad](../hardware/archive/rev1-bench/popcalc.kicad_pro) · [Fabrication](../hardware/fabrication/rev1-20261129-single-sided/RELEASE.md) · [Board hash and counts](../hardware/fabrication/rev1-20261129-single-sided/main/check/release-counts.json)

The four-layer board incorporates the parallel 3.3 V supply paths, C14–C17 beside U4, and the revised display trace widths and ground returns. Front-mounted J2 sits at KiCad X 61.880 mm, Y 86.100 mm. Pin 1 points toward the display. The connector-to-fuse route is 0.60 mm wide. [Current PCB verification](../hardware/validation/pcb-power-display-20261129/README.md) · [Battery connector and polarity](../hardware/docs/battery-selection.md)

Fusion's **pop!calc V7 - Complete Parametric Calculator** in Admin Project uses the archived thin main board and passive Focus flex. Its 25 named enclosure parameters cover the master profile, wall, depth, cap fit, pill and optical guide. Use the recorded thin PCB revision when checking V7 fit, the J60 hand-terminated flex and the top-bar D50. [Native V7 archive and STEP](../hardware/mechanical/fusion360/V7/README.md) · [Thin fabrication archive](../hardware/fabrication/thin-main-first-article/README.md) · [KiCad source history](kicad-history.md)

Run these checks from the project directory before quoting the Rev1 release.

```powershell
python tools/check_workspace.py
python tools/check_first_article.py --json
```

The first article still needs electrical bring-up, an assembled display test and separate pack qualification. Keep JP1 open during initial bench inspection and rail tests. [First-article guide](first-article-release.md) · [Power test procedure](../hardware/docs/power-qualification.md)

Git tag **audit-baseline-20261128** records the original repository audit. Git tag **pre-kicad-cleanup-20261129** preserves the retired local projects and the complete earlier layout and verification files. [Dated audit](../hardware/validation/repo-audit-20261128/README.md)
