# Hardware bring-up

Use the current [Rev2 Direct prototype gates](../../docs/prototype.md) and [firmware build instructions](build.md). The board and enclosure are engineering review candidates. Do not follow earlier adapter-based assembly instructions for this main board.

Start with an unpowered inspection, verify the populated parts and connections against the active schematic, then verify supply behavior on current-limited bench power. After the headless firmware diagnostics, bring up keys and display, test the camera with its motor disconnected, then confirm capture during the controlled motion test. Verify the battery and charger separately before integrating them.

