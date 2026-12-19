import unittest
import numpy as np
from layered_transport import coverage_shoulder, Layer, validate_layers, roots, front_segment, uv, opacity, over, sample_equirectangular, sun_lookup

class ProofTests(unittest.TestCase):
    def test_finite_slab_length_and_inner_miss(self):
        origin=np.array([2.,0,0])
        ray=np.array([-1.,0,0])
        p,d=front_segment(origin,ray,1.001,1.003)
        self.assertAlmostEqual(d,.002)
        self.assertAlmostEqual(p,.998)
        _,miss=front_segment(origin,np.array([0.,1,0]),1.001,1.003)
        self.assertEqual(miss,0)
        _,limb=front_segment(np.array([2.,1.002,0]),ray,1.001,1.003)
        self.assertGreater(limb,.002)
        self.assertLess(limb,.1)

    def test_optical_mass_preserved(self):
        layers=[Layer(1,4,.66),Layer(7,11,.34)]
        validate_layers(layers)
        field=np.array([0,.25,2.2])
        visible=np.ones_like(field)
        for layer in layers:visible*=1-opacity(field*layer.fraction)
        np.testing.assert_allclose(visible,np.exp(-field),atol=1e-12)
        with self.assertRaises(ValueError):validate_layers([Layer(1,8,.66),Layer(7,11,.34)])

    def test_wrapping_and_pole_clamp(self):
        source=np.array([[0,.3,.6,.9],[1,1,1,1]],dtype=np.float32)
        a=sample_equirectangular(source,np.array([.13,.75,0]),np.array([0,1,0]),0)
        b=sample_equirectangular(source,np.array([1.13,1.75,1]),np.array([0,1,0]),1)
        np.testing.assert_allclose(a,b,atol=1e-7)
        self.assertEqual(a[1],1)
        self.assertAlmostEqual(float(a[2]),.45,places=5)

    def test_cloud_shoulder_preserves_bright_source_order(self):
        source = np.array([0., .03, .20, .70, .85, .93, .97, 1.], dtype=np.float32)
        lifted = coverage_shoulder(source, .03, .70, 2.2)
        self.assertEqual(lifted[0], 0)
        self.assertEqual(lifted[1], 0)
        self.assertTrue((np.diff(lifted[1:]) > 0).all())
        self.assertAlmostEqual(float(lifted[-1]), 2.2, places=6)
        with self.assertRaises(ValueError):
            coverage_shoulder(source, .70, .03, 2.2)

    def test_zero_cloud_passes_image_and_shadow(self):
        base=np.full((3,3),.23)
        cloud=np.full_like(base,1)
        out=over(base,cloud,opacity(np.zeros(3)))
        np.testing.assert_array_equal(base,out)
        u,v,w=sun_lookup(np.array([[1.,0.,0.],[-1.,0.,0.]]),np.array([1.,0.,0.]),1.001)
        self.assertEqual(w[0],1.)
        self.assertEqual(w[1],0.)

if __name__=='__main__':
    unittest.main()
