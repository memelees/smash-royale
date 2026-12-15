"""Regression checks for Sirena water identity, safe starts and material policy."""
import tempfile, unittest
from pathlib import Path
from sunshine_sirena_prototype import Queries,filter_graph,select_spawns,sirena_water
from sunshine_survey_psn import DEFAULT,convert


def plane(x0,z0,x1,z1,y=20,flags=0,surface=0):
    a=(x0,y,z0);b=(x0,y,z1);c=(x1,y,z1);d=(x1,y,z0)
    return [([a,b,c],(0,1,0),surface,flags),([a,c,d],(0,1,0),surface,flags)]


class SirenaPolicyTests(unittest.TestCase):
    def test_same_water_surface_id_does_not_make_ocean_shallow(self):
        triangles=plane(-1229,700,1229,2272,y=0,flags=1,surface=0x100)
        for i in range(28):triangles+=plane(i*4,-300,i*4+3,-297,y=30,flags=1,surface=0x100)
        # Two waterfall/slope triangles share the pool type but need no bed.
        triangles += [([(0,30,-200),(0,40,-200),(0,40,-190)],(1,0,0),0x100,1)]*2
        source=[tuple(t[0]) for t in triangles]
        result,policy=sirena_water(triangles)
        self.assertEqual(policy['inland_shallow_triangles'],58)
        self.assertEqual(policy['bed_triangles'],56)
        self.assertTrue(all(t[3]&1 and not t[3]&8 for t in result[:2]))
        self.assertTrue(all(t[3]&8 for t in result[2:60]))
        self.assertTrue(all(p[1]==0 for t in result[:2] for p in t[0]))
        self.assertEqual(min(p[2] for t in result[:2] for p in t[0]),700)
        self.assertEqual(source,[tuple(t[0]) for t in triangles])

    def test_spawn_is_dry_exposed_and_not_on_a_narrow_edge(self):
        query=Queries(plane(-200,-200,200,200)+plane(-20,-20,20,20,y=24,flags=9,surface=0x100))
        self.assertFalse(query.body_clear((0,20,0)))
        self.assertFalse(query.body_clear((195,20,0)))
        self.assertTrue(query.body_clear((100,20,100)))
        roof=Queries(plane(-200,-200,200,200)+plane(-30,-30,30,30,y=35))
        self.assertFalse(roof.body_clear((0,20,0)))
        self.assertTrue(roof.body_clear((0,35,0)))

    def test_washed_shore_and_submerged_nodes_are_removed(self):
        q=Queries(plane(-100,-100,100,100))
        nodes=[(0,20,0),(10,-2,0),(0,5,700),(32,20,0)]
        edges=[[(1,0),(3,3)],[(0,0)],[],[(0,3)]]
        ns,es,groups,removed=filter_graph(nodes,edges,q)
        self.assertEqual(removed,2);self.assertEqual(ns,[nodes[0],nodes[3]])
        self.assertNotEqual(groups[0],groups[1], 'Ability-gated links must not merge ordinary traversal components')
        self.assertEqual(es,[[(1,3)],[(0,3)]])

    def test_32_unique_dry_body_clear_spawns_on_same_component(self):
        q=Queries(plane(-1000,-1000,1000,1000));nodes=[(x,20,z) for x in range(-256,257,32) for z in range(-256,257,32)]
        center,report=select_spawns(nodes,[[] for _ in nodes],[0]*len(nodes),q)
        self.assertEqual(report['count'],32);self.assertEqual(len({s['node'] for s in report['slots']}),32)
        self.assertGreaterEqual(report['minimum_separation'],32)
        self.assertTrue(all(q.body_clear(s['position']) for s in report['slots']))

    @unittest.skipUnless((DEFAULT/'archives/sirena1/map/map/map.bmd').exists(),'Local donor cache required')
    def test_real_donor_omits_only_unsupported_subtractive_pool_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            report=convert(DEFAULT,'sirena1',.08190640965783352,output=Path(directory)/'trial',sirena_quality=True)
            self.assertEqual(report['base_models'][0],'sky.bmd')
            self.assertEqual(report['omitted_material_passes'][0]['material'],'_water_Pool_1')
            self.assertEqual(report['omitted_material_passes'][0]['triangles'],70)
            self.assertEqual(report['render_triangles'],43007)
            sea=[m for model in report['material_audit'] if model['path']=='map/map/sea.bmd' for m in model['materials']]
            self.assertTrue(any(m['name']=='_water_Pool' and m['texture']=='B_wave' for m in sea))
            boards=[r for r in report['material_audit'] if 'arrowboard' in r['path']]
            self.assertEqual(len(boards),3)
            self.assertTrue(all(r['companion']=='mapobj/arrowboard.bmt' and r['materials'][0]['texture']=='K_yajirushiBoard' for r in boards))
            self.assertFalse(report['model_failures'])

if __name__=='__main__':unittest.main()
