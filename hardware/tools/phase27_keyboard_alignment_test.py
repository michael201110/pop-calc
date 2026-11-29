"""Fault-injection tests for the read-only alignment/release gate."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import phase27_keyboard_alignment as k


class KeyboardAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board_path = k.ROOT / "hardware/popcalc.kicad_pcb"
        cls.original_bytes = cls.board_path.read_bytes()
        cls.board = k.parse_sexpr(cls.original_bytes.decode())
        # Freeze the historical compressed placement as an in-memory fixture.
        # Later authorized manual moves must not make this regression test fail.
        old_map = json.loads((k.DEFAULT_OUT / "keyboard-keymap-before.json").read_text())
        fps = k.footprints(cls.board)
        for key in old_map:
            k.translate_switch(fps[key["switch"]],float(key["centre_x_mm"])+k.OFFSET[0],
                               float(key["centre_y_mm"])+k.OFFSET[1])
        cls.mechanical = k.coordinate_rows(k.ROOT / "hardware/mechanical/keypad-spacing-review/key-coordinates-proposed.csv")
        cls.mapping = k.coordinate_rows(k.ROOT / "hardware/docs/keyboard-mapping.csv")
        cls.keymap = json.loads((k.ROOT / "firmware/keymap.json").read_text())
        cls.native = json.loads((k.DEFAULT_OUT / "keyboard-native-current.json").read_text())

    def report(self, board=None, mapping=None, keymap=None, native=None):
        return k.make_report(board if board is not None else self.board, self.mechanical,
                             mapping if mapping is not None else self.mapping,
                             keymap if keymap is not None else self.keymap,
                             native if native is not None else self.native)

    def test_native_geometry_and_historical_compressed_placement_fixture(self):
        report = self.report()
        self.assertEqual(report["unresolved_position_count"], 44)
        self.assertEqual(report["aligned_position_count"], 5)
        for field in ("keys_compared", "openings_compared", "guides_compared"):
            self.assertEqual(report["native_centre_comparison"][field], 49)
        self.assertEqual(sum(r["group"] == "numerical" for r in report["keys"]), 20)
        self.assertTrue(all(r["delta_x_mm"] == 0 for r in report["keys"]))
        self.assertEqual(sorted(set(r["delta_y_mm"] for r in report["keys"])), [0, 1, 2, 3, 4, 5, 6, 7])

    def test_all_proposed_moves_align_without_changing_protected_content(self):
        # In-memory fixture only; never save a board or placement to disk.
        board = copy.deepcopy(self.board)
        fps = k.footprints(board)
        for row in self.report()["keys"]:
            k.translate_switch(fps[row["switch"]],row["target_pcb_x_mm"],row["target_pcb_y_mm"])
        self.assertEqual(self.report(board=board)["unresolved_position_count"], 0)
        self.assertEqual(k.protected_fingerprint(board), k.protected_fingerprint(self.board))

    def test_anchor_only_move_leaving_keepout_behind_is_rejected(self):
        board=copy.deepcopy(self.board)
        k.one(k.footprints(board)['SW4'],'at')[2]='91.85'
        self.assertNotEqual(k.protected_fingerprint(board),k.protected_fingerprint(self.board))

    def test_keepout_shape_change_is_protected(self):
        board=copy.deepcopy(self.board)
        fp=k.footprints(board)['SW4']
        point=k.children(k.one(k.one(fp,'zone'),'polygon')[1],'xy')[0]
        point[1]=str(float(point[1])+.1)
        self.assertNotEqual(k.protected_fingerprint(board),k.protected_fingerprint(self.board))

    def test_rotation_is_protected(self):
        board = copy.deepcopy(self.board)
        at = k.one(k.footprints(board)["SW4"], "at")
        if len(at) > 3:
            at[3] = "90"
        else:
            at.append("90")
        self.assertNotEqual(k.protected_fingerprint(board), k.protected_fingerprint(self.board))

    def test_non_key_placement_is_protected(self):
        board = copy.deepcopy(self.board)
        k.one(k.footprints(board)["D4"], "at")[1] = "1.234"
        self.assertNotEqual(k.protected_fingerprint(board), k.protected_fingerprint(self.board))

    def test_wrong_switch_column_rejected(self):
        board = copy.deepcopy(self.board)
        for pad in k.children(k.footprints(board)["SW4"], "pad"):
            if pad[1] == "2":
                k.one(pad, "net")[-1] = "/KEY_COL4"
        with self.assertRaisesRegex(ValueError, "net mismatch"):
            self.report(board=board)

    def test_wrong_diode_row_rejected(self):
        board = copy.deepcopy(self.board)
        for pad in k.children(k.footprints(board)["D4"], "pad"):
            if pad[1] == "1":
                k.one(pad, "net")[-1] = "/KEY_ROW6"
        with self.assertRaisesRegex(ValueError, "net mismatch"):
            self.report(board=board)

    def test_duplicate_physical_pad_net_mismatch_rejected(self):
        board = copy.deepcopy(self.board)
        pad = next(p for p in k.children(k.footprints(board)["SW4"], "pad") if p[1] == "1")
        k.one(pad, "net")[-1] = "GND"
        with self.assertRaisesRegex(ValueError, "duplicated-pad"):
            self.report(board=board)

    def test_native_guide_offset_rejected(self):
        native = copy.deepcopy(self.native)
        native["keyed_guide_bores"][4]["y_mm"] += .1
        with self.assertRaisesRegex(ValueError, "Native guides"):
            self.report(native=native)

    def test_native_opening_diameter_change_rejected(self):
        native = copy.deepcopy(self.native)
        native["front_openings"][4]["diameter_mm"] += .1
        with self.assertRaisesRegex(ValueError, "dimension"):
            self.report(native=native)

    def test_stale_host_preview_geometry_rejected(self):
        keymap = copy.deepcopy(self.keymap)
        keymap[3]["centre_y_mm"] = "81.52"
        with self.assertRaisesRegex(ValueError, "Host/runtime"):
            self.report(keymap=keymap)

    def test_keymap_update_preserved_every_non_geometry_field(self):
        before = json.loads((k.DEFAULT_OUT / "keyboard-keymap-before.json").read_text())
        geometry = {"x", "y", "centre_x_mm", "centre_y_mm"}
        self.assertEqual(len(before), 49)
        for old, current in zip(before, self.keymap):
            self.assertEqual({n: v for n, v in old.items() if n not in geometry},
                             {n: v for n, v in current.items() if n not in geometry})

    def test_component_registration_cannot_revert_geometry(self):
        # Minimal isolated generator fixture, not a second checkout or board.
        with tempfile.TemporaryDirectory(prefix="popcalc-keymap-generator-") as temp:
            firmware = Path(temp) / "firmware"
            tools = firmware / "tools"
            tools.mkdir(parents=True)
            for name in ("component_files.py", "keymap.py"):
                shutil.copyfile(k.ROOT / "firmware/tools" / name, tools / name)
            for name in ("board", "calculator", "input", "display", "power", "storage", "connectivity", "camera", "media", "ui"):
                (firmware / "components" / name / "include/pc").mkdir(parents=True)
            (firmware / "docs").mkdir()
            data = (k.ROOT / "firmware/keymap.json").read_bytes()
            (firmware / "keymap.json").write_bytes(data)
            subprocess.run([sys.executable, str(tools / "component_files.py")], check=True,
                           capture_output=True, text=True)
            self.assertEqual((firmware / "keymap.json").read_bytes(), data)
            subprocess.run([sys.executable, str(tools / "keymap.py"), "--check"], check=True,
                           capture_output=True, text=True)

    def test_outline_transform_change_rejected(self):
        board = copy.deepcopy(self.board)
        for node in board:
            if isinstance(node, list) and ["layer", "Edge.Cuts"] in node:
                for name in ("start", "end"):
                    field = k.one(node, name)
                    field[1] = str(float(field[1]) + .1)
        with self.assertRaisesRegex(ValueError, "outline no longer matches"):
            self.report(board=board)

    def test_parser_rejects_truncated_board(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            k.parse_sexpr(self.original_bytes.decode()[:-3])

    def test_z_datum_issue_remains_open(self):
        result = self.report()["keyboard_z_stack_sensitivity"]
        self.assertAlmostEqual(result["pcb_reference_min_z_minus_design_front_z_mm"], .045)
        self.assertAlmostEqual(result["nominal_rest_gap_derived_mm"], .05)
        self.assertAlmostEqual(result["conditional_rest_gap_if_reference_min_z_is_switch_land_face_mm"], .095)
        self.assertAlmostEqual(result["conditional_switch_depression_at_stop_if_reference_min_z_is_land_face_mm"], .105)
        self.assertIn("OPEN", result["qualification"])

    def test_recorded_browser_geometry_matches_all_native_centres(self):
        browser = json.loads((k.DEFAULT_OUT / "keyboard-preview-browser.json").read_text())
        result = k.validate_browser_geometry(browser, self.report()["keys"])
        self.assertTrue(result["all_caps_circular"])
        self.assertTrue(result["all_keys_inside_region"])
        self.assertEqual(result["keys"], 49)

    def test_compressed_browser_scale_rejected(self):
        browser = json.loads((k.DEFAULT_OUT / "keyboard-preview-browser.json").read_text())
        browser["map"]["content_height_px"] -= 10
        with self.assertRaisesRegex(ValueError, "uniform"):
            k.validate_browser_geometry(browser, self.report()["keys"])

    def test_missing_browser_key_rejected(self):
        browser = json.loads((k.DEFAULT_OUT / "keyboard-preview-browser.json").read_text())
        browser["keys"].pop()
        with self.assertRaisesRegex(ValueError, "49"):
            k.validate_browser_geometry(browser, self.report()["keys"])

    @classmethod
    def tearDownClass(cls):
        if hashlib.sha256(cls.board_path.read_bytes()).digest() != hashlib.sha256(cls.original_bytes).digest():
            raise AssertionError("Fault-injection tests modified the actual PCB")


if __name__ == "__main__":
    unittest.main(verbosity=2)
