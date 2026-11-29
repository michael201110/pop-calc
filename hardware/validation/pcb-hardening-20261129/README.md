# PCB reliability pass before the first order

These changes are in the current front-side main-board packages. They target two narrow copper joins shared by both boards and the thin board's 1.8 V display supply.

| Finding | Change |
|---|---|
| J1 USB-C D+ branch | Its copper touched the rest of the net through 0.040 mm of nominal overlap. The tracks now share an endpoint at X124.350 Y177.000. |
| U8 pin 5, camera I²C buffer enable | The 3.3 V trace reached the pad through 0.010 mm of nominal overlap. It opened in the narrowed-trace test. The new trace reaches the center of the pad. |
| Thin main C100 and C101 | The regulator input and output use the exact 4.7 µF, 10 V, 0603 Murata GRM188Z71A475KE15D already specified at C58. The assembler BOM groups all three under C913474. |

The board comparison matched every footprint, pad assignment, plated hole, outline and stackup. The updated capacitors use the same nominal 0.80 mm body height. The supplier's maximum increases by 0.05 mm, within the available clearance at these locations. The earlier V7 model and STEP remain the registration references. [Prior fit clearances](../single-sided-20261129/fit-parts.json)

## Electrical and fabrication evidence

- Nominal KiCad checks report zero DRC, connectivity, schematic parity and ERC findings on both boards. The assembly files retain 236 thin placements and 231 Rev1 placements, all on the front.
- The manufacturing sensitivity screen shrank every trace to 75% and widened every trace to 120% on scratch copies. Both boards had zero disconnected items or shorting items in those cases. Pads, vias and ground fills were held at their nominal geometry. The scaled copies produce findings against nominal routing rules. The two reduced-width end warnings are protruding trace tips on KEY_COL5 and LCD_TFT_VDD beyond tees that join on the trace centerlines. Fabrication uses the nominal files. [Thin copper check](../../fabrication/thin-main-first-article/check/manufacturability.json) · [Rev1 copper check](../../fabrication/rev1-20261129-single-sided/main/check/manufacturability.json) · [JLCPCB capabilities](https://jlcpcb.com/capabilities/Capabilities?type=1)
- KiCad 10.0 emitted out-of-range via solder-mask values. Both main board exports and the bench Focus adapter now use the mask settings from their native board files and standard 80-column test records. The main files retain all 1,515 thin and 1,472 Rev1 test records with identical coordinates and electrical assignments. [Export correction utility](../../tools/fix_ipc356_export.py) · [KiCad's current exporter](https://docs.kicad.org/doxygen/export__d356_8cpp_source.html)
- The exact output-bank data for the 3.3 V converter gives about 55 µF from C13–C16 at 3.6 V using the typical DC-bias curve. Applying separate tolerance, temperature, low-signal and aging factors gives about 24.5 µF in the screening calculation, compared with 18 µF for 1.8 µH. C17 is excluded from that comparison. The new 1.8 V display output capacitor gives about 1.7 µF in its sensitivity calculation, against the MCP1700's 1 µF design target. The data sheets give typical bias curves. Actual startup, ripple and load response need an assembled sample. [Power-screen assumptions](power-screen.json) · [Main capacitor curve](https://ds.murata.com/simserve/characteristics?ReqType=TechPDF&partnumber=GRM21BC81C226ME44&ModeType=&techpdfname=technical_pdf_Capacitor01&lang=en) · [Display capacitor curve](https://ds.murata.com/simserve/characteristics?ReqType=TechPDF&partnumber=GRM188Z71A475KE15&ModeType=&techpdfname=technical_pdf_Capacitor01&lang=en) · [TPS63070 data sheet](https://www.ti.com/lit/ds/symlink/tps63070.pdf) · [MCP1700 data sheet](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP1700-Data-Sheet-20001826F.pdf)

## First-unit PCB checks

1. Quote the specified 1.00 mm four-layer ENIG stack against 90 Ω USB and 100 Ω MIPI. Request the fabricator's offered construction and impedance result. Supply the matching IPC-D-356 for the bare-board electrical test. Review J1, U1 pin 1, U4 pin 1, J2 and J61 in the assembler's rotation preview. [Espressif layout targets](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html)
2. With the battery and peripherals disconnected and JP1 open, use the documented 3.3 V bench input and JP3 selection. Capture the initial current and rail ramp at TP13. Check USB in both orientations after checking the board's VBUS isolation. Separately characterize the onboard regulator using TP9 and TP10 and the documented dummy-load process. [Power qualification](../../docs/power-qualification.md)
3. On the thin board, measure the 1.8 V supply at C101 or J61 pin 1 and the conditioned reset at J61 pin 5 while the panel is disconnected. These readings separate a board-side rail or reset issue from the next interface test.

[Thin main order package](../../fabrication/thin-main-first-article/README.md) · [Rev1 main order package](../../fabrication/rev1-20261129-single-sided/RELEASE.md)
