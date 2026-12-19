import unittest
from bounded_cache import CacheError, MIN_FLOOR
from capacity_report import assess_volume, projected_output_bytes
from test_bounded_cache import Reader

class CapacityTests(unittest.TestCase):
    def test_conservative_projection_and_low_space_warning(self):
        self.assertEqual(projected_output_bytes(120, [(600,12),(450,6)], safety_percent=150),13500)
        r=Reader()
        src=[r.add([b'ab']),r.add([b'cde']),r.add([b'fg'])]
        report=assess_volume('.',src,output=100,temporary=7,existing_reserved=3,
                             alert_headroom=5,free_bytes=MIN_FLOOR+119)
        self.assertEqual(report['bounded_headroom_bytes'],4)
        self.assertEqual(report['status'],'EARLY_CAPACITY_WARNING')
        self.assertEqual(report['full_staging_required_bytes'],MIN_FLOOR+117)
        report=assess_volume('.',src,output=100,temporary=7,existing_reserved=3,free_bytes=MIN_FLOOR+114)
        self.assertEqual(report['status'],'HOLD')
    def test_missing_calibration_refused(self):
        with self.assertRaises(CacheError):
            projected_output_bytes(1000,[],safety_percent=150)

if __name__=='__main__':unittest.main()
