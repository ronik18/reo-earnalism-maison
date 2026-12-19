import unittest
import numpy as np
from perceptual_diagnostics import spatial_compare, temporals

class DiagnosticTest(unittest.TestCase):
    def test_reference_edges_and_tonal_spread(self):
        raw=np.random.default_rng(1).integers(30,200,size=(64,64,3),dtype=np.uint8)
        flat=np.full_like(raw,120)
        self.assertFalse(spatial_compare(raw,raw,(0,0,64,64))['warnings'])
        self.assertEqual(set(spatial_compare(flat,raw,(0,0,64,64))['warnings']),{'SOFT_DETAIL','LOW_LOCAL_CONTRAST'})
        self.assertNotEqual(spatial_compare(raw,raw,(0,0,64,64))['acceptance'],'PASS')

    def test_stationary_guard(self):
        raw=np.random.default_rng(1).integers(30,200,size=(64,64,3),dtype=np.uint8)
        shifted=[np.roll(raw,2*n,axis=1) for n in range(12)]
        good=temporals([raw.copy() for _ in range(12)],(5,5,52,52),(0,0,64,64))
        self.assertEqual(good['anchor_max_measured_px'],0)
        self.assertIn('STATIONARY_ANCHOR_SHIFT',temporals(shifted,(5,5,52,52),(0,0,64,64))['warnings'])
        with self.assertRaises(ValueError):
            temporals(shifted[:10],(5,5,52,52),(0,0,64,64))

if __name__=='__main__':unittest.main()
