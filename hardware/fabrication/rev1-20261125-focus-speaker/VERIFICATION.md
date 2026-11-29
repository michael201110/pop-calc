# Fabrication output verification

KiCad 10.0.5 generated the data directly from the referenced native projects.
All three ERC and DRC reports have zero reported violations, unconnected items and parity differences.
The report JSON files record the project check settings.

The main-to-adapter-to-panel display pin order, LED and split reset paths were cross-checked against the exported schematic netlists. The carrier matches main J64 pin 1 to OUT+ and pin 2 to OUT−, with isolated leads. R94 is 11.3 Ω.

Gerber and drill format, copper layer count, outline extents and hole totals were checked. Every board upload ZIP was reopened, CRC-checked and compared with its native export. The main and adapter assembly BOMs were reconciled to native SMT placement by reference, footprint, side and quantity. Main positions present in the previous assembly list match by centre and rotation modulo 360°. Catalog and consignment assignments are listed per reference.

The fit model was checked through the camera's nine sampled positions from fully retracted to 8 mm deployed. The carrier clears the modeled JST plug. The widest and tallest specified speaker envelope has 0.232 mm modeled vertical clearance to the thickest panel at the proposed stand-off. Physical fit, DSI performance, spring pressure, live current and vendor feeder orientation are first-article checks.
