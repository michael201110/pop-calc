"""Exercise integrity/path failures without touching the actual package."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from phase27_package import validate_mechanical_reports, verify, within


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='popcalc-package-test-')
        self.root=Path(self.temp.name).resolve()
        assert self.root.is_relative_to(Path(tempfile.gettempdir()).resolve())
        self.payload=self.root/'part.txt'
        self.payload.write_bytes(b'actual source artifact\n')
        self.digest=hashlib.sha256(self.payload.read_bytes()).hexdigest()
        self.manifest={'classification':'DESIGN IN PROGRESS','fabrication_released':False,
                       'physical_tested':False,'artifacts':[{'file':'part.txt','source':'README.md',
                       'bytes':self.payload.stat().st_size,'sha256':self.digest}]}
        self.save()
        (self.root/'README.md').write_text('Unreleased development package')

    def save(self):
        (self.root/'manifest.json').write_text(json.dumps(self.manifest))

    def tearDown(self):
        self.temp.cleanup()

    def test_intact(self):
        self.assertEqual(verify(self.root,False),1)

    def test_corrupt_copy_rejected(self):
        self.payload.write_bytes(b'changed copied artifact')
        with self.assertRaises(AssertionError):verify(self.root,False)

    def test_missing_artifact_rejected(self):
        self.payload.unlink()
        with self.assertRaises(AssertionError):verify(self.root,False)

    def test_unmanifested_stale_file_rejected(self):
        (self.root/'stale.bin').write_bytes(b'not current')
        with self.assertRaises(AssertionError):verify(self.root,False)

    def test_duplicate_path_rejected(self):
        self.manifest['artifacts']*=2;self.save()
        with self.assertRaises(AssertionError):verify(self.root,False)

    def test_source_change_rejected(self):
        with self.assertRaises(AssertionError):verify(self.root,True)

    def test_release_claim_rejected(self):
        self.manifest['fabrication_released']=True;self.save()
        with self.assertRaises(AssertionError):verify(self.root,False)

    def test_path_escape_rejected(self):
        for value in ['../outside','/absolute','C:/absolute','folder\\file','folder/../../escape']:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):within(self.root,value)


class MechanicalBindingTests(unittest.TestCase):
    """Small synthetic report fixtures test gates, never fabricate CAD evidence."""
    def setUp(self):
        path='hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d'
        digest='a'*64
        # The calculator is deliberately not index0: coupon order is unrelated
        # to which native design the fastener study actually validates.
        self.native={'result':'PASS','native':[
            {'native':'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_fit_coupons.f3d',
             'parameters':14,'timeline':77,'sha256':'b'*64,'reopened_in_Fusion':True,'errors':[]},
            {'native':path,'parameters':195,'timeline':1526,'sha256':digest,
             'reopened_in_Fusion':True,'errors':[]}]}
        self.meshes={'result':'PASS','meshes':[{} for _ in range(31)]}
        self.repair={'parameters':191,'timeline':1517,'other_physical_parts_preserved':True,'errors':[]}
        self.motion={'parameters':195,'timeline':1526,
                     'positions':[{'lift_mm':i*.25,'positive_volume_interferences':[]} for i in range(49)],'errors':[]}
        self.fastener={'status':'CANDIDATE FIT GEOMETRY; NOT FASTENER/STRENGTH APPROVAL',
            'parameters':195,'timeline':1526,'other_89_physical_parts_preserved':True,
            'changed_physical_components':['Rear_Shell','Front_Shell'],
            'after_physical':[{'path':str(i)} for i in range(91)],'physical_interferences':[],
            'screw_head_and_shaft_interferences_excluding_intentional_front_pilot':[],
            'native':path,'native_sha256':digest}

    def validate(self):
        validate_mechanical_reports(self.native,self.meshes,self.repair,self.motion,self.fastener)

    def test_current_fit_bound_to_current_archive(self):
        self.validate()

    def test_windows_report_path_normalization(self):
        self.fastener['native']=self.fastener['native'].replace('/','\\')
        self.native['native'][1]['native']=self.native['native'][1]['native'].replace('/','\\')
        self.validate()

    def test_old_native_cannot_claim_current_fit(self):
        self.native['native'][1]['parameters']=191
        with self.assertRaises(AssertionError):self.validate()

    def test_historical_repair_must_remain_historical(self):
        self.repair['parameters']=195
        with self.assertRaises(AssertionError):self.validate()

    def test_same_counts_do_not_override_archive_hash(self):
        self.fastener['native_sha256']='c'*64
        with self.assertRaises(AssertionError):self.validate()

    def test_wrong_native_identity_rejected(self):
        self.fastener['native']='hardware/mechanical/fusion360/Phase27Prototype/native/another.f3d'
        with self.assertRaises(AssertionError):self.validate()

    def test_duplicate_archive_validation_rejected(self):
        self.native['native'].append(dict(self.native['native'][1]))
        with self.assertRaises(AssertionError):self.validate()

    def test_unreopened_archive_rejected(self):
        self.native['native'][1]['reopened_in_Fusion']=False
        with self.assertRaises(AssertionError):self.validate()

    def test_native_timeline_error_rejected(self):
        self.native['native'][1]['errors']=['synthetic failure']
        with self.assertRaises(AssertionError):self.validate()

    def test_preservation_failure_rejected(self):
        self.fastener['other_89_physical_parts_preserved']=False
        with self.assertRaises(AssertionError):self.validate()

    def test_additional_changed_part_rejected(self):
        self.fastener['changed_physical_components'].append('PCB')
        with self.assertRaises(AssertionError):self.validate()

    def test_duplicate_physical_path_rejected(self):
        self.fastener['after_physical'][-1]['path']='0'
        with self.assertRaises(AssertionError):self.validate()

    def test_missing_physical_part_rejected(self):
        self.fastener['after_physical'].pop()
        with self.assertRaises(AssertionError):self.validate()

    def test_new_interference_rejected(self):
        self.fastener['physical_interferences']=['synthetic contact']
        with self.assertRaises(AssertionError):self.validate()

    def test_head_or_shaft_interference_rejected(self):
        self.fastener['screw_head_and_shaft_interferences_excluding_intentional_front_pilot']=['synthetic contact']
        with self.assertRaises(AssertionError):self.validate()

    def test_old_motion_failure_still_rejected(self):
        self.motion['positions'][4]['positive_volume_interferences']=['synthetic contact']
        with self.assertRaises(AssertionError):self.validate()

    def test_historical_repair_failure_still_rejected(self):
        self.repair['errors']=['synthetic failure']
        with self.assertRaises(AssertionError):self.validate()

    def test_stale_motion_model_rejected(self):
        self.motion['timeline']=1517
        with self.assertRaises(AssertionError):self.validate()

    def test_duplicate_motion_position_rejected(self):
        self.motion['positions'][3]['lift_mm']=.5
        with self.assertRaises(AssertionError):self.validate()

    def test_review_cannot_claim_qualification(self):
        self.fastener['status']='FASTENER APPROVED'
        with self.assertRaises(AssertionError):self.validate()


if __name__=='__main__':unittest.main()
