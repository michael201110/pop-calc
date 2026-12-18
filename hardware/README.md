# Main board

Open [popcalc.kicad_pro](popcalc.kicad_pro) in KiCad 10. This is the Rev2 Direct main board, the one active PCB. Keep the board, schematic sheets, project settings, rules, local libraries and model paths together. Standard 3D models come from the KiCad library install.

The 18 December revision uses four copper layers, front-only component assembly, a machine-fitted [camera FPC socket](../docs/camera-j60.md) at J60, and two hand-soldered motor lands. The startup revision adds U17, a 2.93 V reset supervisor, and moves C3 next to the charger. Native DRC, parity and ERC pass with no ignored checks. The actual fab stack/CAM, exact part allocation, placement preview and physical qualification remain separate gates; see [the prototype status](../docs/prototype.md) and [the startup revision](../docs/startup-revision-20261212.md).


See the [board audit and measured lengths](../docs/pcb-audit-20261212.md).

[Current assembly revision](../docs/jlc-assembly-20261212.md) uses 236 front machine placements. U1 is hand fitted with no stencil paste.
