# Archived pop!calc main boards

For new main-board work, open [Rev2 Direct](../rev2-direct/README.md).

| Board | How to recover or use it |
|---|---|
| Rev1 front-side bench board | Open the [archived KiCad project](rev1-bench/popcalc.kicad_pro). The source files are unchanged, and the [dated first-article package](../fabrication/rev1-20261129-single-sided/RELEASE.md) remains the historical bench build reference. |
| V7 thin board and earlier main-board prototypes | See [the KiCad source history](../../docs/kicad-history.md) for the exact historical checkpoint and restore paths. Existing fabrication archives and backups were not rewritten. |

Archiving separates design generations; the Rev1/V7 display and enclosure fit references do not apply to Rev2 Direct. Accessory PCBs are separate physical parts, not additional calculator main boards. Legacy scripts that expect the old `hardware/popcalc.kicad_*` paths should run against a separate worktree at pre-archive commit `3929ef4825018b1255418bfa29878e3297fb975d`.
