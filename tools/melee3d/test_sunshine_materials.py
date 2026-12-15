"""Synthetic MAT3 raster states; no donor assets."""
import struct
import unittest
from sunshine_scene import Reader
from sunshine_compile import material_state


def fixture():
    data=bytearray(0x400);entry=0x100
    for offset,value in ((0x1c,0x300),(0x74,0x310),(0x70,0x320),(0x6c,0x330),(0x78,0x340)):
        struct.pack_into('>I',data,offset,value)
    struct.pack_into('>I',data,0x300,2)  # Original back-face culling.
    data[0x310:0x313]=bytes((1,1,0))    # LESS; translucent decal never writes Z.
    data[0x320:0x324]=bytes((1,4,5,15)) # Source-alpha blending.
    data[0x330:0x335]=bytes((4,127,0,7,0))
    return data,entry


class MaterialRasterTests(unittest.TestCase):
    def test_decal_keeps_depth_write_and_compare(self):
        data,entry=fixture();state=material_state(Reader(data),entry)
        self.assertEqual((state['depth_test'],state['depth_func'],state['depth_write']),(1,1,0))
        self.assertEqual((state['cull'],state['blend_mode'],state['blend_src'],state['blend_dst']),(2,1,4,5))
        self.assertEqual((state['alpha_comp0'],state['alpha_ref0'],state['alpha_op'],state['alpha_comp1']),(4,127,0,7))

    def test_opaque_and_early_z_are_not_overridden(self):
        data,entry=fixture();data[0x310:0x313]=bytes((1,3,1));data[0x320]=0;data[0x340]=1
        state=material_state(Reader(data),entry)
        self.assertEqual((state['depth_func'],state['depth_write'],state['blend_mode'],state['z_comp_loc']),(3,1,0,1))

    def test_bad_gpu_state_is_rejected(self):
        for offset,value in ((0x303,4),(0x311,8),(0x320,4),(0x332,4),(0x340,2)):
            data,entry=fixture();data[offset]=value
            with self.assertRaises(ValueError):material_state(Reader(data),entry)
