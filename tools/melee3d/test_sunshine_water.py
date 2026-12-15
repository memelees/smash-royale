import unittest
from sunshine_water import shallow_collision

class WaterCollision(unittest.TestCase):
    def test_only_inland_horizontal_water_gets_a_shallow_bed(self):
        points=[(0,10,0),(12,10,0),(0,10,12)]
        triangles=[(points,(0,1,0),s,f) for s,f in [(0x100,1),(0x102,1),(0x104,1),(0,0)]]
        triangles.append((points,(0,0,1),0x100,1))
        result=shallow_collision(triangles)
        self.assertEqual(len(result),7)
        self.assertEqual([r[3] for r in result[:5]],[9,1,9,0,9])
        self.assertEqual(result[1],triangles[1])
        for bed in result[5:]:
            self.assertEqual(bed,([(0,6,0),(12,6,0),(0,6,12)],(0,1,0),0,0))
        self.assertEqual(triangles[0][0][0],(0,10,0))
