"""Reject incomplete, duplicated or silently promoted production BOM entries."""
import copy
import json
import unittest
from phase27_bom_reconcile import ROOT,BASELINE,BOMS,parse,additions,validate,MISSING


class BomRegression(unittest.TestCase):
    def setUp(self):
        self.connection=json.loads((BASELINE/'connectivity.json').read_text())
        self.columns,self.rows=parse((ROOT/BOMS[0]).read_bytes())
        self.new=additions(self.connection,self.columns)
        self.rows.update({r['reference']:copy.deepcopy(r) for r in self.new})

    def test_complete(self):
        validate(self.rows,self.connection,self.new)

    def test_missing_and_unknown(self):
        for ref in MISSING:
            rows=copy.deepcopy(self.rows)
            del rows[ref]
            with self.assertRaises(AssertionError):validate(rows,self.connection,self.new)
        self.rows['C999']=dict(self.rows['C401'],reference='C999')
        with self.assertRaises(AssertionError):validate(self.rows,self.connection,self.new)

    def test_unapproved_candidate_not_adopted(self):
        self.rows['C401']['manufacturer_part_number']='GRM188R71C104KA01D'
        with self.assertRaises(AssertionError):validate(self.rows,self.connection,self.new)

    def test_wrong_value_footprint_quantity(self):
        for key,value in [('description','10uF'),('footprint','arbitrary'),('quantity','2')]:
            rows=copy.deepcopy(self.rows)
            rows['R401'][key]=value
            with self.assertRaises(AssertionError):validate(rows,self.connection,self.new)

    def test_duplicate_rejected(self):
        with self.assertRaises(AssertionError):parse(b'reference,quantity\nC1,1\nC1,1\n')

    def test_bad_csv_rejected(self):
        with self.assertRaises(AssertionError):parse(b'reference,quantity\nC1,1,extra\n')
        with self.assertRaises(AssertionError):parse(b'reference,quantity,quantity\nC1,1,1\n')


if __name__=='__main__':
    unittest.main(verbosity=2)
