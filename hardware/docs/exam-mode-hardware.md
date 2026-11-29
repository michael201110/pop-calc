# Exam-lock indicator

D50 is the green Kingbright APT1608SGC. On the thin main board it sits at KiCad X 96.60 mm, Y 26.50 mm under the top-bar window, between the speaker and camera. The audited Rev1 bench board has D50 at X 121.243 mm, Y 120.559 mm. On both boards P4 GPIO50 at U1 pad 78 sources the D50 anode on pad 2 through R11 (1 kΩ). The cathode on pad 1 returns to ground. [Kingbright drawing](https://www.kingbrightusa.com/images/catalog/spec/apt1608sgc.pdf) · [KiCad netlist audit](../../firmware/validation/exam-indicator-netlist.json)

The Waveshare module internally maps P4 GPIO54 to C6 CHIP_PU. This is the existing module reset circuit. The opt-in firmware uses open drain and reads back the low level before driving the indicator. Verify the exact physical module and voltage domain before enabling the build setting. [Module qualification](module-qualification.md) · [Waveshare module](https://docs.waveshare.net/ESP32-P4-Module/) · [Espressif GPIO modes](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/gpio.html)

## Check the first article

1. Check D50 polarity and R11 before power-up, then verify GPIO50 and the fitted module's C6 reset line on the bench.
2. Fit the 1.75 mm clear rod straight through the top-bar window. The 6.52 mm rod has a 0.2358 mm nominal air gap to D50. Check the assembled fit without pressing on the LED. Check that the indicator can be seen from a standing viewing angle and remains distinct from the screen and grille in both a well-lit room and a dim room. [V7 print and light-guide instructions](../mechanical/print-v7-exam/README.md)
3. Verify the LED is dark before the lock. Enter the lock from SET using two separate presses of = and confirm the LCD says **EXAM LOCK**. Observe two flashes every two seconds. The pulse cycle distinguishes the live indication from a steady faulty output.
4. On a new lab unit, commission the first normal record, then install the qualified image with NVS preserved. Verify normal operation and dark D50 before entering the lock. Verify the persisted lock and pulse cycle after restarting. On a separate test unit or storage fixture, verify an unavailable or invalid record, a failed write and a failed reset readback leave D50 dark. [Commissioning steps](../../firmware/docs/connectivity-exam.md#first-boot-on-a-new-board)
5. Check the software restrictions through the physical keyboard and any enabled application interfaces. Confirm the C6 reset voltage and radio behavior, camera and motor inhibit, cleared accessible user data, and normal arithmetic.

Treat the flashes as an application-level verification. Formal examination use requires a reviewed service and firmware provisioning policy, measured hardware behavior, and acceptance by the applicable examination authority. [Firmware behavior](../../firmware/docs/connectivity-exam.md) · [Exam threat model](../../docs/phase27-exam-threat-model.md)
