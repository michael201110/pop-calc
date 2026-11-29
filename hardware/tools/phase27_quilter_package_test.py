"""Boundary tests for accidental changes to an upload-only review package."""
from pathlib import Path
import shutil
import tempfile
import unittest
import sys

import phase27_quilter_package as package

CURRENT = '--power-annotations' in sys.argv
if CURRENT:
    sys.argv.remove('--power-annotations')


class PackageFaultTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='package-fault-', dir=package.BASE)
        self.folder = Path(self.temp.name) / 'input'
        shutil.copytree(package.BASE / ('upload-annotated' if CURRENT else 'upload-flat'), self.folder)

    def verify(self):
        checkpoint = Path('D:/popcalc-offload/phase27-power-annotations/source-after.json') if CURRENT else None
        return package.verify_package(self.folder, checkpoint)

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_package(self):
        self.verify()

    def test_missing_flash_sheet(self):
        (self.folder / 'storage.kicad_sch').unlink()
        with self.assertRaises((AssertionError, FileNotFoundError)):
            self.verify()

    def test_changed_flash_sheet(self):
        path = self.folder / 'storage.kicad_sch'
        text = path.read_text()
        self.assertIn('FLASH_MISO', text)
        path.write_text(text.replace('FLASH_MISO', 'WRONG_MISO'))
        with self.assertRaises(AssertionError):
            self.verify()

    def test_unrelated_root_annotation_change(self):
        path = self.folder / 'popcalc.kicad_sch'
        text = path.read_text()
        self.assertIn('pop!calc', text)
        path.write_text(text.replace('pop!calc', 'wrong-product', 1))
        with self.assertRaises(AssertionError):
            self.verify()

    def test_changed_board(self):
        path = self.folder / 'popcalc.kicad_pcb'
        path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaises(AssertionError):
            self.verify()

    def test_extra_unapproved_upload(self):
        (self.folder / 'unapproved.kicad_sch').write_text('wrong')
        with self.assertRaises(AssertionError):
            self.verify()


if __name__ == '__main__':
    unittest.main()
