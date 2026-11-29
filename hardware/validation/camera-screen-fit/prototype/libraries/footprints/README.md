> Phase 6 update: official DXF/STEP retrieved and reviewed. `popcalc.pretty/Waveshare_ESP32-P4_Module_88P_25x25.kicad_mod` now contains88 source-derived lands; all three U1 units are assigned. [Qualification](../../../../../docs/module-qualification.md), [per-reference audit](../../../../../rev1/footprint-pad-audit.csv). This is geometry qualification, not a production release. The earlier retrieval limitation below is historical. Phase7 has conditional placed subsets.

# Footprint status

No custom module footprint is released. Waveshare specifies a 25 x 25 mm module with 1 mm castellated pitch, but those facts alone do not establish pad lengths, corner offsets, solder-mask/paste openings, module height, underside clearances or a recommended carrier land pattern.

The official module wiki lists a PCB packaging drawing and 3D model. The English wiki/resource links could not be retrieved directly during this session (HTTP 403). Obtain those exact resources from Waveshare, verify revision and pad numbering against `docs/module-pin-map.csv`, then create and review a project-local `.pretty` library. Do not derive production pad locations by scaling a product photograph or an undimensioned placement PDF.

The module is soldered by castellated pads, not a socketed development board. No mounting holes or independent C6 power pins are assumed. The carrier cartridge needs its own retention arrangement.

## Phase 2 power components

TPS63070RNMR uses an unusual 15-terminal RNM package, including PGND terminal10, not an ordinary 16-pin QFN with an extra EP. Its footprint is deliberately not approximated from a generic QFN. Verify the manufacturer recommended lands, mask/paste and thermal/current paths before assigning it. Coilcraft XFL4020 inductor and Littelfuse F1 recommended land patterns also await review. Standard KiCad footprints are assigned only to parts with checked package/pin mappings, including TPS22919 SC70-6 and the G1/S2/D3 SOT23 monitor MOSFETs. No footprints are placed on the PCB.
