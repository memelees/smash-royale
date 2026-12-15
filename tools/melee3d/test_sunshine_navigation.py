import math
import unittest
from sunshine_navigation import build,components,segment_hit


def floor(x0,z0,x1,z1,y=0):
    a,b,c,d=(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)
    return [([a,b,c],(0,1,0),0,0),([a,c,d],(0,1,0),0,0)]


class NavigationTests(unittest.TestCase):
    def test_open_floor_routes_bidirectionally(self):
        nodes,edges,groups,report=build(floor(-40,-40,40,40))
        self.assertEqual(report['largest_component_nodes'],len(nodes))
        self.assertGreater(len(nodes),10)
        self.assertTrue(all(edges))
    def test_wall_separates_and_no_corner_cut(self):
        mesh=floor(-40,-40,40,40)
        a,b,c,d=(0,0,-50),(0,80,-50),(0,80,50),(0,0,50)
        mesh += [([a,b,c],(1,0,0),0,0),([a,c,d],(1,0,0),0,0)]
        nodes,edges,groups,_=build(mesh)
        for i,links in enumerate(edges):
            for j,_ in links:self.assertGreaterEqual(nodes[i][0]*nodes[j][0],0)
    def test_low_obstacle_crossing_requires_a_high_jump_edge(self):
        mesh=floor(-40,-40,40,40)
        a,b,c,d=(0,0,-50),(0,30,-50),(0,30,50),(0,0,50)
        mesh += [([a,b,c],(1,0,0),0,0),([a,c,d],(1,0,0),0,0)]
        nodes,edges,_,_=build(mesh)
        crossings=[kind for i,row in enumerate(edges) for j,kind in row if nodes[i][0]*nodes[j][0]<0]
        self.assertTrue(crossings)
        self.assertEqual(set(crossings),{4})
    def test_stacked_floors_do_not_merge(self):
        nodes,edges,groups,_=build(floor(-24,-24,24,24)+floor(-24,-24,24,24,40))
        self.assertEqual(len(set(groups)),2)
        self.assertEqual({p[1] for p in nodes},{0.,40.})
    def test_water_gap_cannot_be_walked(self):
        nodes,edges,groups,_=build(floor(-80,-40,-24,40)+floor(24,-40,80,40))
        self.assertEqual(len(set(groups)),2)
    def test_one_way_drop_is_not_strongly_connected(self):
        self.assertNotEqual(*components([[(1,1)],[]]))
    def test_high_ledge_has_a_directed_exit(self):
        nodes,edges,groups,_=build(floor(-40,-24,-4,24,80)+floor(4,-24,40,24))
        drops=[(i,j) for i,e in enumerate(edges) for j,k in e if k==2]
        self.assertTrue(drops)
        self.assertTrue(all(nodes[i][1]>nodes[j][1] for i,j in drops))
        self.assertTrue(all(groups[i]!=groups[j] for i,j in drops))
    def test_water_rejects_seabed_but_preserves_covered_tunnel(self):
        water=[(ps,n,s,1) for ps,n,s,f in floor(-24,-24,24,24,0)]
        self.assertEqual(build(floor(-24,-24,24,24,-40)+water)[0],[])
        self.assertEqual(build(floor(-24,-24,24,24,-.5)+water)[0],[])
        roof=[(ps,(0,-1,0),s,0) for ps,n,s,f in floor(-24,-24,24,24,-20)]
        nodes,_,_,_=build(floor(-24,-24,24,24,-40)+roof+water)
        self.assertTrue(nodes)
        self.assertEqual({p[1] for p in nodes},{-40.})
    def test_body_ray_hits_wall(self):
        tri=[(0,0,-20),(0,20,0),(0,0,20)]
        self.assertTrue(segment_hit((-10,5,0),(10,5,0),tri))
        self.assertFalse(segment_hit((-10,25,0),(10,25,0),tri))

    def test_extended_jumps_keep_base_layers_separate(self):
        nodes,edges,groups,_=build(floor(-40,-24,-4,24)+floor(4,-24,40,24,48))
        self.assertEqual(len(set(groups)),2)
        self.assertTrue([(i,j) for i,e in enumerate(edges) for j,k in e if k==3 and nodes[j][1]>nodes[i][1]])
    def test_extended_jump_respects_overhead_collision(self):
        mesh=floor(-40,-24,-4,24)+floor(4,-24,40,24,48)
        mesh += [(ps,(0,-1,0),s,f) for ps,n,s,f in floor(-80,-40,0,40,30)]
        nodes,edges,_,_=build(mesh)
        self.assertFalse([(i,j) for i,e in enumerate(edges) for j,k in e if k==3 and nodes[i][1]==0 and nodes[j][1]==48])
    def test_low_barrier_requires_a_jump(self):
        mesh=floor(-40,-40,40,40)
        a,b,c,d=(0,0,-50),(0,2,-50),(0,2,50),(0,0,50)
        mesh += [([a,b,c],(1,0,0),0,0),([a,c,d],(1,0,0),0,0)]
        nodes,edges,_,_=build(mesh)
        crossing=[kind for i,links in enumerate(edges) for j,kind in links if nodes[i][0]*nodes[j][0]<0]
        self.assertTrue(crossing)
        self.assertNotIn(0,crossing)

    def test_diagonal_low_deck_side_does_not_get_a_false_walk_link(self):
        from sunshine_compile import cross
        import math
        mesh=floor(-480,-304,-400,-248,24.5719229)
        a,b,c,d=(-465,24.5719229,-272),(-465,28.6672434,-240),(-425,28.6672434,-240),(-425,24.5719229,-272)
        for ps in ([a,b,c],[a,c,d],[d,c,(-425,25.6672434,-240)],[d,(-425,25.6672434,-240),(-425,21.5719229,-272)]):
            n=cross(*ps);length=math.sqrt(sum(v*v for v in n));mesh.append((ps,tuple(v/length for v in n),0,0))
        nodes,edges,_,_=build(mesh)
        start=nodes.index((-416.,24.5719229,-272.))
        end=next(i for i,p in enumerate(nodes) if p[0]==-432 and p[2]==-256 and p[1]>26)
        links=[k for j,k in edges[start] if j==end]
        self.assertTrue(links);self.assertNotIn(0,links)

    def test_off_axis_offshore_jump_candidates(self):
        nodes,edges,groups,_=build(floor(-16,-16,16,16)+floor(112,48,144,80,16))
        links=[(nodes[i],nodes[j]) for i,e in enumerate(edges) for j,k in e if k==3 and groups[i]!=groups[j]]
        self.assertTrue(links)
        self.assertTrue(any(abs(a[0]-b[0])!=abs(a[2]-b[2]) and a[0]!=b[0] and a[2]!=b[2] for a,b in links))
        nodes,edges,groups,_=build(floor(-16,-16,16,16)+floor(304,48,336,80,16))
        self.assertFalse([1 for i,e in enumerate(edges) for j,k in e if k==3 and groups[i]!=groups[j]])


def slope(x0,z0,x1,z1,gradient=.3,offset=0,ceiling=False):
    a,b,c,d=(x0,gradient*x0+offset,z0),(x0,gradient*x0+offset,z1),(x1,gradient*x1+offset,z1),(x1,gradient*x1+offset,z0)
    length=math.hypot(gradient,1);n=(-gradient/length,1/length,0)
    if ceiling:n=tuple(-v for v in n)
    return [([a,b,c],n,0,0),([a,c,d],n,0,0)]


class SlopedBodySupportTests(unittest.TestCase):
    def test_actual_convex_source_crease_keeps_midpoint_and_walks_48_units(self):
        # Native combo trace: old one-plane radius support lost x=24, while
        # every physical floor sample across this changing grade is real.
        samples=[(-48,67.76),(0,80.924),(24,87.505),(28,87.84),(48,88.24),(96,89.2)]
        mesh=[]
        for (x0,y0),(x1,y1) in zip(samples,samples[1:]):
            gradient=(y1-y0)/(x1-x0);length=math.hypot(gradient,1);n=(-gradient/length,1/length,0)
            a,b,c,d=(x0,y0,0),(x0,y0,144),(x1,y1,144),(x1,y1,0)
            mesh += [([a,b,c],n,0,0),([a,c,d],n,0,0)]
        nodes,edges,_,_=build(mesh,step=24,radius=14)
        source=next(i for i,p in enumerate(nodes) if p[0]==0 and p[2]==72)
        target=next(i for i,p in enumerate(nodes) if p[0]==48 and p[2]==72)
        self.assertTrue(any(p[0]==24 and p[2]==72 for p in nodes))
        self.assertIn((target,0),edges[source])

    def test_continuous_profile_cannot_skip_a_one_unit_floor_gap(self):
        mesh=floor(-72,-48,3,48)+floor(4,-48,72,48)
        nodes,edges,_,_=build(mesh,step=24,radius=14)
        self.assertFalse(any(kind==0 and nodes[i][0]<3 and nodes[j][0]>4 for i,row in enumerate(edges) for j,kind in row))

    def test_twelve_unit_lip_cannot_become_offset_support(self):
        mesh=floor(-72,-48,0,48)+floor(0,-48,72,48,12)
        nodes,edges,_,_=build(mesh,step=16,radius=14)
        self.assertFalse(any(kind==0 and nodes[i][0]<0<nodes[j][0] for i,row in enumerate(edges) for j,kind in row))

    def test_offset_headroom_rejects_a_lip_absent_over_node_centre(self):
        mesh=floor(-64,-48,64,48)+[(ps,(0,-1,0),s,f) for ps,n,s,f in floor(-14,-48,64,48,12)]
        nodes,_,_,_=build(mesh,step=16,radius=16)
        self.assertFalse(any(x==-16 and y==0 and z==0 for x,y,z in nodes))

    def test_large_body_follows_actual_sloped_floor_plane(self):
        nodes,edges,groups,report=build(slope(-80,-80,80,80),radius=16)
        self.assertGreater(len(nodes),20)
        self.assertTrue(all(abs(y-.3*x)<1e-6 for x,y,z in nodes))
        self.assertEqual(report['largest_component_nodes'],len(nodes))
        self.assertTrue(any(kind==0 for row in edges for _,kind in row))

    def test_plane_extrapolation_does_not_supply_missing_cliff_support(self):
        self.assertEqual(build(slope(-10,-80,10,80),radius=16)[0],[])

    def test_body_under_low_parallel_ceiling_remains_rejected(self):
        mesh=slope(-80,-80,80,80)+slope(-80,-80,80,80,offset=17,ceiling=True)
        self.assertEqual(build(mesh,radius=16)[0],[])

    def test_large_body_on_slope_does_not_cross_a_real_wall(self):
        mesh=slope(-80,-48,80,48)
        a,b,c,d=(0,-25,-60),(0,60,-60),(0,60,60),(0,-25,60)
        mesh += [([a,b,c],(1,0,0),0,0),([a,c,d],(1,0,0),0,0)]
        nodes,edges,_,_=build(mesh,radius=16)
        self.assertTrue(nodes)
        self.assertFalse(any(nodes[i][0]*nodes[j][0]<0 for i,row in enumerate(edges) for j,_ in row))
