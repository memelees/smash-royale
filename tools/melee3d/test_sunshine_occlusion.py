import unittest
from sunshine_occlusion import groups

def tri(*points):return [(p,(255,255,255,255),(0,0)) for p in points]
class OcclusionGroups(unittest.TestCase):
    def test_prop_keeps_disconnected_details_and_material_seams(self):
        ts=[tri((0,0,0),(1,0,0),(0,1,0)),tri((50,1,0),(51,1,0),(50,2,0))]
        self.assertEqual(groups(ts,whole=True),[0,0])
        self.assertEqual(groups(ts),[0,1])
    def test_welded_edges_join_but_a_shared_point_does_not(self):
        a=tri((0,0,0),(1,0,0),(0,1,0));b=tri((1,0,0),(1,1,0),(0,1,0));c=tri((1,1,0),(2,1,0),(1,2,0))
        self.assertEqual(groups([a,b,c]),[0,0,1])
    def test_connected_street_cannot_make_one_unbounded_group(self):
        ts=[]
        for i in range(8):
            x=i*64;ts += [tri((x,0,0),(x+64,0,0),(x,0,64)),tri((x+64,0,0),(x+64,0,64),(x,0,64))]
        ids=groups(ts);self.assertGreater(len(set(ids)),1)
        for g in set(ids):
            xs=[v[0][0] for t,k in zip(ts,ids) if k==g for v in t];self.assertLessEqual(max(xs)-min(xs),192)
    def test_ids_are_contiguous_and_cover_every_triangle(self):
        self.assertEqual(groups([]),[])
        ts=[tri((i*300,0,0),(i*300+1,0,0),(i*300,1,0)) for i in range(5)]
        self.assertEqual(groups(ts),list(range(5)))
