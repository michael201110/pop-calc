# Rev2 Direct prototype

This is the sole active board. It is a review candidate and does not authorize fabrication.

- [Main PCB and schematic](../hardware/popcalc.kicad_pro): four copper layers, front-only component assembly. J60 is marked do not populate for the hand-soldered flex candidate. The two motor wire lands are MP1 and MP2. Their solder joints must not carry cable pull.
- [Editable shell baseline](../hardware/mechanical/popcalc-enclosure.f3d): one Fusion archive for fit work. It is the refined shell, not an as-built release or a certified model of the final harness.
- [Firmware and native tests](../firmware/README.md): use the profile for the measured ESP32-P4 silicon. Native tests prove software behavior on a computer, not the LCD, keypad or camera wiring.

## Before placing an order

1. Confirm the fabricator's actual four-layer stack, target USB and camera/display impedance and USB-C plated-slot process. Check all project and PCB dependencies from a fresh checkout.
2. Confirm assembly stock and quantities, protected battery and verified harness/polarity, fit and cost. Compare delivered costs including tax, shipping and minimum quantities against the £300 limit.
3. Verify the camera's cable orientation and pin map, dynamic bend construction, strain relief, and 8 mm travel in the closed case. Require electrical testing with the motor running. A Fusion clearance pass does not qualify the flex.
4. Bring up with a current-limited bench supply before adding a battery. Check all 49 keys, display, USB, camera, safe actuator stops and charging on the assembled first unit.

Publish only revision-matched, verified outputs together once there is a release. Do not check loose Gerbers, previews, machine settings, validation logs or old board files into the active tree.

