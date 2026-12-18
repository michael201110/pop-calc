"""Use KiCad 10 Python after native DRC, parity and ERC on the host and integrated flex."""
from collections import Counter
import json
from pathlib import Path
import pcbnew as k


def check():
    root = Path(__file__).resolve().parent
    paths = [root.parent / "popcalc.kicad_pcb", root / "camera-flex/camera-flex.kicad_pcb"]
    boards = [k.LoadBoard(str(path)) for path in paths]
    host, flex = boards
    socket = flex.FindFootprintByReference("J2")
    assert socket.GetValue() == "HC-FPC-1.0-15P-FHH20" and not socket.IsFlipped()
    lands = list(socket.Pads())
    assert len(lands) == 17 and all(p.GetLayerSet().Contains(k.F_Paste) for p in lands)
    assert all(not p.GetLayerSet().Contains(k.F_Paste) for p in flex.FindFootprintByReference("J1").Pads())
    assert flex.GetCopperLayerCount() == 2 and len(list(flex.GetFootprints())) == 2
    def contacts(board, ref):
        pads = [p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber()]
        assert len(pads) == 15
        pads.sort(key=lambda p: p.GetPosition().x)
        return [(int(p.GetNumber()), p.GetNetname().split("/")[-1]) for p in pads]

    # The flat layout faces the socket. After folding, its X direction at J1
    # is reversed relative to the face of the motherboard.
    columns = [contacts(host, "J60"), contacts(flex, "J1")[::-1], contacts(flex, "J2")[::-1]]
    expected = "CAM_3V3 CAM_SDA CAM_SCL CAM_AUX_NOT_CONNECTED_AT_J60 CAM_ENABLE GND CSI_CLK_P CSI_CLK_N GND CSI_DATA1_P CSI_DATA1_N GND CSI_DATA0_P CSI_DATA0_N GND".split()
    aliases = {"CAM_SDA": "CAM_I2C_SDA", "CAM_SCL": "CAM_I2C_SCL",
               "CAM_AUX_NOT_CONNECTED_AT_J60": "unconnected-(J60-Pin_4-Pad4)"}
    for lane in ("DATA0", "DATA1", "CLK"):
        for sign in "PN":
            aliases[f"CSI_{lane}_{sign}"] = f"CSI_{lane.rstrip('01')}{sign}{lane[4:]}"
    for i, net in enumerate(expected, 1):
        signal = "CAM_3V3" if i == 4 else net
        assert [col[i-1] for col in columns] == [
            (i, aliases.get(net, net)), (i, signal), (16-i, signal)], i
    totals = []
    for board in boards:
        lengths = Counter()
        for t in board.GetTracks():
            if isinstance(t, k.PCB_VIA):
                if board is flex:
                    assert t.GetPosition().y > 82807342
                continue
            lengths[t.GetNetname().split("/")[-1]] += t.GetLength() / 1e6
        totals.append(lengths)
    pairs = {}
    for lane in ("DATA0", "DATA1", "CLK"):
        rows = []
        for sign in "PN":
            net = f"CSI_{lane}_{sign}"
            components = [lengths[aliases[net] if i == 0 else net] for i, lengths in enumerate(totals)]
            assert min(components) > 0
            rows.append(components + [sum(components)])
        pairs[lane] = rows
        assert all(abs(a-b) <= .254 for a,b in zip(*rows))
    for i in (0,1,2):
        values = [r[i] for rows in pairs.values() for r in rows]
        assert max(values) - min(values) <= .762
    print(json.dumps({"columns_checked":15, "rows":["P","N"],
                      "track_mm":["host","flex","sum"],
                      "scope":"Drawn segment lengths only. No barrel, contact, OEM tail or propagation model.",
                      "pairs":pairs}, indent=2))


if __name__ == "__main__":
    check()
