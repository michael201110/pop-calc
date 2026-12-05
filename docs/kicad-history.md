# KiCad source history

**Rev2 Direct is the active pop!calc main board.** The previous Rev1 bench design is archived with its original KiCad files and historical release. [Active Rev2 Direct](../hardware/rev2-direct/README.md) · [Main-board archive](../hardware/archive/README.md)

The separate Focus adapter, bench cable, speaker carrier and slim display flex have their own KiCad sources because they are different physical parts. [Hardware index](../hardware/README.md)

The local Git tag `pre-kicad-cleanup-20261129` points to `deec90e` and holds the retired project files and their libraries. To inspect them in a separate checkout, run this from the repository root.

```powershell
git worktree add --detach ../pop-calc-kicad-history pre-kicad-cleanup-20261129
```

## Thin main board

In the checkpoint, open `hardware/validation/thin-redesign/pcb/popcalc.kicad_pro` for the slim handheld layout. The V7 Fusion model and top-bar exam LED use that board as their fit reference. The archived manufacturing data can identify the parts and orientation for a restored thin build. [Thin fabrication archive](../hardware/fabrication/thin-main-first-article/README.md) · [V7 Fusion archive](../hardware/mechanical/fusion360/V7/README.md)

## Fit and display prototypes

The checkpoint contains the board used in the camera and screen viewer at `hardware/validation/camera-screen-fit/prototype/popcalc.kicad_pro`, and the centered Newhaven candidate at `hardware/validation/display-centered-20261113/candidate-not-for-fabrication/popcalc.kicad_pro`. Its earlier routing snapshots and test flex sit under the same dated display study.

## Review projects

See `hardware/rev1/proposals/` in the checkpoint for the original USB, panel power, camera, motor, storage and side-button review projects and schematic sheets. Dated reports still record the tests and design intent.

## Older board snapshots

The checkpoint includes the older editable copies under `hardware/backups/`. The requested touch-wiring reference also has its own ZIP. [Touch circuit backup](../hardware/backups/popcalc-before-touch-removal-20261124.zip)
