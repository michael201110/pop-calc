# pop!calc first-article release guide

Build the first calculator on an open bench with the front-side Rev1 PCB, rigid Focus adapter and straight host cable. The V7 case and top-bar exam LED use the archived thin board and its passive display flex. [KiCad source history](kicad-history.md)

| Workstream | Files to build and verify |
|---|---|
| Electrical checkout | [Rev1 front-side Gerbers, BOM and adapter](../hardware/fabrication/rev1-20261129-single-sided/RELEASE.md) · [50 mm straight display cable](../hardware/focus-bench-cable/README.md) · [Bench fixtures](../hardware/mechanical/home-bench/README.md) |
| Slim fit archive | [Thin main board archive](../hardware/fabrication/thin-main-first-article/README.md) · [Routed slim display flex for supplier review](../hardware/display-flex-thin/README.md) · [V7 print kit](../hardware/mechanical/popcalc-v7-exam-neptune4.zip) |
| Firmware and keypad | [Focus target bring-up](../firmware/docs/display-driver-status.md) · [USB diagnostic](../firmware/docs/home-bring-up.md) · [First-unit commissioning](../firmware/docs/connectivity-exam.md#first-boot-on-a-new-board) |
| Exam indication | [User workflow and restrictions](../firmware/docs/connectivity-exam.md#exam-lock-and-d50) · [Top-bar D50 hardware test](../hardware/docs/exam-mode-hardware.md) |
| Portable power | [Slim pack requirements and charge release gates](../hardware/docs/slim-portable-power.md) |
| Camera and speaker | [Waveshare stock-tail fit](../hardware/validation/stock-camera/README.md) · [Camera extension supplier request](../hardware/camera-flex-thin/README.md) · [Camera ID and Hall probe](../firmware/diagnostics/camera-probe/README.md) · [Stationary CSI capture](../firmware/diagnostics/camera-csi/README.md) · [Speaker test](../firmware/diagnostics/speaker-probe/README.md) |

Before ordering, get the fabricator’s stack, CAM and coupon-plan confirmation and approve exact parts, feeder orientation and the J1 shield solder process for one front-side first article. Record the delivered lot’s coupon and electrical-test results with the physical bring-up results. [Rev1 order gates](../hardware/fabrication/rev1-20261129-single-sided/RELEASE.md) · [Stackup for CAM](../hardware/docs/pcb-stackup.md)

## Verified on the workstation

- Rev1 has 231 front-side SMT placements. KiCad passes DRC, connectivity, schematic parity and ERC. The V7 top-bar D50 fit evidence applies to the archived thin board. [Rev1 PCB check](../hardware/fabrication/rev1-20261129-single-sided/main/check/release-counts.json) · [Slim LED optical fit](../hardware/mechanical/print-v7-exam/exam-optics-checks.json)
- The routed slim display flex passes KiCad and has length-matched DSI pairs with no vias in the fold. It is ready for supplier stackup review and sample qualification. [Flex routing proof](../hardware/display-flex-thin/routing/routing-proof.json)
- The 19 print meshes are watertight. All 12 Neptune 4 projects pass OrcaSlicer. The front window clears both cap insertion paths and all 17 sampled camera positions. [Print kit](../hardware/mechanical/print-v7-exam/README.md) · [Complete Fusion archive](../hardware/mechanical/fusion360/V7/README.md)
- The calculator passed 1,574 native assertions. The Rev3-class Focus matrix image passes the ESP32-P4 build and keeps the panel staged behind explicit bench commands. [Native test log](../firmware/validation/host-tests.log) · [Staged Focus image with manifest](../firmware/validation/target-images/popcalc-rev3-focus-matrix.zip)
- The separate commissioning image passes the ESP32-P4 build and initializes normal mode on a new board with pristine NVS. [Rev3 commissioning image](../firmware/validation/target-images/popcalc-rev3-commissioning.zip)
- The console-free build with the Focus driver, physical matrix, side-button display control and top-bar exam indication also passes. Its example startup settings are clockwise scan at 10% duty. Compare both settings with bench measurements before using the image. [Console-free test image](../firmware/validation/target-images/popcalc-rev3-focus-qualified-clockwise-10-witness.zip)
- Three separate Rev3-class bench images build for the camera ID and Hall check, a stationary CSI frame, and a one-shot speaker tone. Match the installed chip before loading any image. [Camera ID image](../firmware/validation/target-images/popcalc-rev3-camera-probe.zip) · [Stationary capture image](../firmware/validation/target-images/popcalc-rev3-camera-csi.zip) · [Speaker image](../firmware/validation/target-images/popcalc-rev3-speaker-probe.zip)

Run the archive and revision check before quoting or printing a new set of files. It verifies the digital deliverables and records that physical testing is pending.

```powershell
python tools/check_first_article.py --json
```

## First-article sign-off

1. Use the Rev1 main PCB and its rigid Focus adapter. Order the released artwork after fabricator design review, then keep the final PCB, assembled panel and cable part numbers together. Compare loose flex fit and connector faces, measure continuity and rail sequencing, and run target diagnostics first. On a new Rev3 unit, commission its initial normal state while NVS is pristine. Preserve that partition when loading the target application.
2. Verify color order, landscape mapping, margins, text, graphs, stability across repeated updates, and the full 49-key matrix on the bench. For a restored V7 slim build, finish the controls with the printed key, stem and retention samples. Measure the side switch and verify screen blanking and wake with the fitted pill. Test the SW45 corner retainer and display trim where the Fusion check found small contacts. Verify J61 with the actual backlock connector and slim flex. The blank top cap allows the assembled calculator to be used before the camera is ready. [Fit results](../hardware/validation/single-sided-20261129/README.md#fusion-interference-check)
3. On a restored V7 slim build, verify D50 through the optical window. Confirm transitions before and after a persisted exam lock, reset, watchdog restart and attempted access to restricted functions. The LED must indicate confirmed lock and remain dark on an unverified or failed boot. Verify the screen's EXAM LOCK status agrees. Follow the hardware acceptance record for viewing angle and daylight.
4. Verify capture while stationary before registering the physical Hall sensors and motor direction. Test the full 8 mm stroke, cable and connector retention, flex strain, hard stops and fault cutoff. Repeat with the speaker installed and active. Run audio polarity, preload and rail-drop checks.
5. Measure peak loads and closed-case thermal behavior with the qualified pack. Verify the charge-inhibit supervisor against the actual pack limits before allowing in-device charging. Retain the measurement record for the assembled unit.

Use [the detailed home-build sequence](home-build.md) for bench setup. Physical pass results belong to the exact hardware and firmware revisions used for the test.
