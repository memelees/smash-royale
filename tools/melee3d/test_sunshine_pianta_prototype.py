"""Pianta physical regression checks; donor integration stays opt-in/private."""
import json,math,os,struct,unittest
from collections import Counter
from pathlib import Path
from sunshine_pianta_prototype import BRIDGE,DEFAULT,Queries,gameplay_collision
from sunshine_sirena_prototype import read_collision
from sunshine_navigation import components


def tri(points,surface=0,flags=0):
    from sunshine_compile import cross
    n=cross(*points);d=math.sqrt(sum(v*v for v in n))
    return points,tuple(v/d for v in n),surface,flags


class PhysicalPolicy(unittest.TestCase):
    def fixture(self):
        return [tri([(2000,-2600,2000),(-2000,-2600,-2000),(-2000,-2600,2000)]),
            tri([(2000,-2600,2000),(2000,-2600,-2000),(-2000,-2600,-2000)]),
            tri([(0,0,0),(0,0,64),(64,0,0)]),
            tri([(0,-100,0),(0,-100,32),(32,-100,0)]),
            tri([(0,20,0),(0,20,32),(32,20,0)],0x100,1)]
    def test_fallback_cannot_become_floor_or_goal(self):
        result,policy=gameplay_collision(self.fixture())
        self.assertEqual(policy['fallback_triangles_removed'],2)
        self.assertFalse(any(min(p[1]for p in t[0])<-100 for t in result))
        deep=next(t for t in result if t[0][0][1]==-100)
        self.assertTrue(deep[3]&2)
        self.assertFalse(Queries(result).dry((0,-100,0)))
    def test_shallow_water_is_not_solid_water_surface(self):
        result,_=gameplay_collision(self.fixture());water=next(t for t in result if t[3]&1)
        self.assertEqual(water[3]&9,9)
        q=Queries(result)
        self.assertIn(16,q.levels(8,8))
        self.assertNotIn(20,q.levels(8,8))
        self.assertFalse(q.dry((8,16,8)))
    def test_unknown_fallback_topology_fails_closed(self):
        with self.assertRaises(ValueError):gameplay_collision(self.fixture()[1:])
    def test_stacked_support_allows_street_below_canopy(self):
        f=[]
        for y in (0,60):
            f.extend([tri([(-64,y,-64),(-64,y,64),(64,y,-64)]),tri([(64,y,64),(64,y,-64),(-64,y,64)])])
        self.assertTrue(Queries(f).body_clear((0,0,0)))
        self.assertTrue(Queries(f).body_clear((0,60,0)))
        f.extend([tri([(-64,30,-64),(-64,30,64),(64,30,-64)]),tri([(64,30,64),(64,30,-64),(-64,30,64)])])
        self.assertFalse(Queries(f).body_clear((0,0,0)))
    def test_bridge_rest_pose_is_bounded_and_not_a_shortcut(self):
        self.assertEqual(len(BRIDGE),19)
        self.assertEqual(BRIDGE[0],(0,-130,11965,30))
        self.assertEqual(BRIDGE[-1],(0,-800,17175,-10))
        self.assertTrue(all(250<b[2]-a[2]<310 for a,b in zip(BRIDGE,BRIDGE[1:])))


BANK=Path(os.environ.get('MELEE3D_PIANTA_TEST_BANK',str(DEFAULT/'prototype-pianta-v2')))
@unittest.skipUnless((BANK/'prototype-report.json').is_file(),'Private donor prototype not present')
class PrivateBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.loads((BANK/'prototype-report.json').read_text());cls.triangles=read_collision(BANK/'delfino.dlc')
    def test_all_32_spawns_are_dry_supported_clear_and_connected(self):
        data=(BANK/'delfino.dln').read_bytes();magic,version,count,links,step=struct.unpack_from('<4s3If',data)
        self.assertEqual((magic,version),(b'DLN1',3));self.assertEqual(len(data),20+count*24+links*8)
        nodes=[struct.unpack_from('<3f3I',data,20+i*24)for i in range(count)]
        edges=[]
        for x,y,z,g,first,n in nodes:
            edges.append([struct.unpack_from('<2I',data,20+count*24+(first+j)*8)for j in range(n)])
        groups=components([[(j,k)for j,k in e if k<=2]for e in edges]);q=Queries(self.triangles)
        slots=self.report['spawn_candidates']['slots'];self.assertEqual(len(slots),32)
        self.assertEqual(len({groups[s['node']]for s in slots}),1)
        for slot in slots:
            self.assertTrue(q.body_clear(slot['position']),slot)
            self.assertTrue(all(abs(a-b)<.001 for a,b in zip(slot['position'],nodes[slot['node']][:3])))
        self.assertGreater(self.report['spawn_candidates']['minimum_separation'],100)
    def test_lowest_quad_and_underground_cannot_generate_navigation(self):
        self.assertFalse(any(max(p[1]for p in ps)<-85 and not f&2 for ps,n,s,f in self.triangles))
        data=(BANK/'delfino.dln').read_bytes();count=struct.unpack_from('<I',data,8)[0]
        self.assertTrue(all(struct.unpack_from('<f',data,24+i*24)[0]>=-85 for i in range(count)))
    def test_real_bridge_and_tree_actors_are_included(self):
        self.assertEqual(self.report['bridge_boards'],19)
        actors=Counter(o['klass']for o in self.report['actors'])
        self.assertEqual(actors,Counter(PalmSago=4,MapObjTreeScale=1,FruitTree=1,SwingBoard=9,JumpMushroom=1))
        self.assertEqual(sum(m['model']=='mapobj/mon_bri.bmd'for m in self.report['models']),19)
    def test_original_tree_leaf_collision_uses_joint_world_transform(self):
        from sunshine_scene import collision,joints,matrix,multiply,static_model,transform
        from sunshine_pianta_prototype import SCALE
        directory=DEFAULT/'archives/monte7'
        raw=directory/'mapobj/palmsago.bmd'
        leaf_vertices,leaf_faces=collision((directory/'mapobj/palmsagoleaf01.col').read_bytes())
        # First PalmSago authored at (-7990,0,890), no rotation. Original leaf
        # 01 binds to joint12, not joint0 and not its local mesh coordinates.
        mt=multiply(matrix((-7990,0,890),(0,0,0),(1,1,1)),joints(static_model(raw.read_bytes())['chunks'])[0][12])
        expected={tuple(round(v*SCALE,2)for v in transform(mt,p))for p in leaf_vertices}
        actual={tuple(round(v,2)for v in p)for ps,n,s,f in self.triangles for p in ps}
        self.assertTrue(expected<=actual)
    def test_bank_extents_hashes_and_occlusion_groups(self):
        import hashlib
        for name,entry in self.report['files'].items():
            data=(BANK/name).read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),entry['sha256'])
        data=(BANK/'delfino.dlg').read_bytes();magic,version,faces,groups=struct.unpack_from('<4s3I',data)
        self.assertEqual((magic,version),(b'DLG1',1));self.assertEqual(faces,self.report['render_triangles'])
        self.assertEqual(len(data),16+faces*4)
        self.assertLess(max(struct.unpack_from('<'+str(faces)+'I',data,16)),groups)

if __name__=='__main__':unittest.main()
