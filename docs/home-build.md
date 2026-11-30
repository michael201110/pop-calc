# Build a pop!calc first article at home

[First-article release, current display interconnects, and exam-window sleeve](first-article-release.md)

Start with the desktop calculator and two inexpensive print checks. Use the **Rev1 PCB and rigid Focus adapter** for the current open-bench build. The V7 slim enclosure and its two custom flexes belong to the archived thin board layout. [KiCad source history](kicad-history.md)

![Slim enclosure CAD view](../hardware/mechanical/print-v7-exam/finished-assembly.png)

## 1. Try the calculator and print the keypad samples

1. Open the [firmware guide](../firmware/README.md) and run the desktop preview. Try ordinary arithmetic, an exact result and a graph before printing anything.
2. Open **01 Key fit**, **07 Stem fit** and **09 TPU fit** from the [Neptune 4 print kit](../hardware/mechanical/print-v7-exam/README.md). Start with the middle fits, using PETG for the buttons and a firm 95A TPU for the collars. Confirm that the collar stays recessed, the key returns, and the stem closes the actual unpowered switch before touching its stop.
3. Print the [bench fixtures](../hardware/mechanical/home-bench/README.md) for the current PCB and display. Keep the slim enclosure print for a fit check with its matching prototype or with dummy inserts.

## 2. Prepare the Rev1 electronics

Use the [Front-side Rev1 first-article release](../hardware/fabrication/rev1-20261129-single-sided/RELEASE.md). Request separate quotes for the main PCB and the rigid Focus adapter, exact factory stackups and assembly. The main board uses 1.00 mm four-layer FR-4 with ENIG and front-side assembly. The adapter is 0.80 mm four-layer FR-4 with ENIG. The optional Seltech speaker uses a separate 0.60 mm two-layer ENIG contact carrier.

| Item | Needed for |
|---|---|
| Professionally assembled Rev1 main PCB, with the exact Waveshare ESP32-P4 module revision identified | Calculator, physical keypad and first bench bring-up |
| Focus E30RA-I-MS550-N, active rigid Focus adapter and approved 40-way host interconnect | Display. The cable carries three 100 Ω differential DSI pairs. Match J61 pin n to adapter J1 pin n and check the contact faces and mating thickness. |
| Keycaps, printed TPU collars and actuator stems | The handheld keypad. Use a coupon to select stem length and TPU fit before printing all 49. |
| Speaker and matched contact carrier | Optional audio stage |
| Camera head, guide/motor, magnet, qualified moving flex and matched sensor endpoint fixtures | Optional camera stage |
| Protected, qualified LiPo pack with matched harness and thermal control | Portable power stage |

Compare the assembler preview with the native board, especially J2, J61, J64 and both adapter sockets. Confirm stock, feeder rotations and substitutions with the assembler. To use the supplied flash images, confirm that the selected U1 module lot has **ESP32-P4 v3.1–v3.99 silicon and 16 MB flash**. Keep the adapter and screen loose until their latch direction, flex lengths and contact faces are confirmed. [Focus adapter and pinout](../hardware/focus-display-adapter/README.md) · [Speaker carrier and wiring](../hardware/speaker-contact-carrier/README.md)

## 3. Inspect and bring up the first board

1. Start with USB, battery, display, camera and motor disconnected. Confirm front-side connector orientation, the four USB-C shield joints, source select and pin 1 marks against the release drawings. Inspect unpowered rail-to-ground resistance using the approved bench plan.
2. Keep **JP1 open and the battery disconnected**. With all supplies off, the bench mode selects JP3 pins 2–3 for the regulated 3.3 V J3 input. Verify J3 pin order and the +3V3 test point TP13 against the released netlist. Use a current-limited bench supply and the documented power qualification procedure. Qualify USB VBUS isolation before attaching a host while bench-powered. [Power qualification](../hardware/docs/power-qualification.md)
3. Read back the ESP32-P4 silicon revision and flash size over J1 before writing. On a new board that matches the image, start with the headless commissioning image. Enter `commission virgin normal` once and confirm `First-unit commissioning: OK`. Preserve the NVS partition when loading the normal application. Keep the peripherals disconnected. [First boot and commissioning](../firmware/docs/connectivity-exam.md#first-boot-on-a-new-board) · [Console and chip identification](../firmware/docs/home-bring-up.md#first-article-on-the-bench)
4. Load the [USB diagnostic profile](../firmware/docs/home-bring-up.md#build-a-usb-diagnostic-image) and confirm `calc 2+3*4` returns 14. Verify the [49 switch circuits](../hardware/validation/first-unit-pcb-review-20261129/README.md#electrical-paths-reviewed), then load the [staged Focus matrix image](../firmware/validation/target-images/popcalc-rev3-focus-matrix.zip) and check each key with `matrix` while the panel is still disconnected.
5. Power off to connect the rigid display adapter and its 40-way bench cable. Verify pin 1, all 40 contacts and adjacent-contact isolation unpowered. Measure the adapter's 3.0 V VCI, 1.8 V IOVCC, reset and LED polarity before connecting the panel. J3 powers the logic rail. With the battery out, verify SYS_RAW at TP9 from the qualified J1 USB input. Follow the staged display commands and start the backlight at 5% duty while watching TP9. Record colour, text and repeated power cycles on the assembled unit. [Staged Focus bring-up](../firmware/docs/display-driver-status.md#first-panel-bring-up)
6. Check D50 polarity on the first board. Use a dedicated test unit to verify the persistent exam lock and D50 pulse pattern. Add the speaker and camera after the calculator milestone. Capture a stationary frame, verify GPIO52/U12 for retract and GPIO51/U13 for deploy, and measure motor start and stall current before cycling the carriage. Check the limits with the speaker fitted. Qualify the exact protected pack, harness and temperature control before enabling charging. [Exam indicator acceptance](../hardware/docs/exam-mode-hardware.md)

## 4. Slim handheld fit reference

The [slim Neptune 4 enclosure](../hardware/mechanical/print-v7-exam/README.md) uses the [archived thin-redesign PCB](../hardware/validation/thin-redesign/README.md). Its **J61 pins 1 and 5** supply 1.8 V IOVCC and conditioned reset to the [passive display flex](../hardware/display-flex-thin/README.md). The **audited Rev1 PCB uses J61 pin 12** for host reset and supplies IOVCC from the active rigid adapter. Thin-redesign J60 uses flat solder lands for the [separate camera extension](../hardware/camera-flex-thin/README.md). Qualify the fit, continuity and signal integrity of each custom flex before closing the case.

For a camera-free trial of the slim shell, use the [blank cap](../hardware/mechanical/print-v7-exam/18-inset-blank-cap.stl) in place of part 02. The wraparound sleeve covers both inset caps. Start with the USB-end coupon to check the cap fit, countersink access and plug before printing the complete sleeve. The slim model reserves a 63.5 × 81 × 2.8 mm nominal pouch body and 1.0 mm additional depth. A finished protected pack needs the correct envelope, leads and NTC plus at least 3 A continuous discharge for the full handheld envelope. The catalogue pack used for the dimensional study has a 2 A continuous rating. [Slim battery requirements](../hardware/docs/slim-portable-power.md)

Record the exact board/cable/pack revisions, key-fit outcome, power and display logs, actual USB fit, camera travel and any rub marks before sealing the case. A camera-free, bench-powered calculator is the first hardware success criterion. Battery endurance, charge qualification and an installed camera are later milestones.
