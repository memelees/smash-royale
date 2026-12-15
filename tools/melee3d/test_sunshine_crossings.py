"""Bridge geometry must join the streets without a rail or a mandatory jump."""
import unittest
from pathlib import Path
from unittest.mock import patch
from sunshine_crossings import crossing_models,carve_covered_lips,LIP_BANDS,RENDER_CLEARANCE,NORTH_PAVING_Y,STREET_Y,LIP_Y,REFERENCE_SCALE
from sunshine_navigation import height,build
from test_sunshine_navigation import floor


class CrossingTests(unittest.TestCase):
    def bridge(self):
        with patch('sunshine_crossings.pier_material',return_value={}):return crossing_models(Path('.'))[0]

    def test_visible_top_and_collision_match_with_opposite_front_winding(self):
        model=self.bridge()
        rendered=[[v[0] for v in reversed(tri)] for _,tri in model['triangles']]
        for visible,(physical,*_) in zip(rendered,model['colliders']):
            for p,q in zip(visible,physical):
                self.assertEqual((p[0],p[2]),(q[0],q[2]))
                self.assertAlmostEqual(p[1]-q[1],RENDER_CLEARANCE)
        for z in range(-304,-31):
            y=max(h for ps,n,_,_ in model['colliders'] if n[1]>.65 and (h:=height(ps,n,-445,z)) is not None)
            self.assertGreater(y,24);self.assertLess(y,29)
        self.assertTrue(all(max(p[1] for p in ps)<=28.668 for ps,*_ in model['colliders']))

    def test_streets_and_side_approaches_connect_without_jumping(self):
        mesh=self.bridge()['colliders']+floor(-520,-360,-380,-248,STREET_Y)+floor(-520,-64,-380,48,NORTH_PAVING_Y)
        nodes,edges,_,_=build(mesh)
        def nearest(x,z):return min(range(len(nodes)),key=lambda i:(nodes[i][0]-x)**2+(nodes[i][2]-z)**2)
        for a,b in ((nearest(-448,0),nearest(-448,-336)),(nearest(-448,-336),nearest(-448,0)),(nearest(-400,-272),nearest(-448,-224))):
            seen={a};queue=[a]
            while queue:
                i=queue.pop()
                for j,k in edges[i]:
                    if k==0 and j not in seen:seen.add(j);queue.append(j)
            self.assertIn(b,seen)
        self.assertTrue(all(x%16==z%16==0 for x,y,z in nodes))

    def test_ramp_toes_and_wings_meet_donor_paving_without_lifted_collision(self):
        ground=floor(-520,-380,-360,-248,STREET_Y)+floor(-520,-80,-360,48,STREET_Y)
        # Thin upper paving begins diagonally across the real north landing.
        ground+=floor(-448,-48,-360,48,NORTH_PAVING_Y)+floor(-520,-40,-448,48,NORTH_PAVING_Y)
        with patch('sunshine_crossings.pier_material',return_value={}):
            model=crossing_models(Path('.'),landing_surfaces=ground)[0]
        upward=[t for t in model['colliders'] if t[1][1]>.65]
        for x,z,want in ((-445,-304,STREET_Y),(-445,-32,NORTH_PAVING_Y),(-477,-48,STREET_Y),(-413,-48,NORTH_PAVING_Y),(-477,-36,NORTH_PAVING_Y)):
            hits=[h for ps,n,*_ in upward if(h:=height(ps,n,x,z))is not None]
            self.assertTrue(hits,(x,z));self.assertAlmostEqual(max(hits),want,places=5)
        # Full main-deck traversal has no height discontinuity at any board seam.
        for z in range(-303,-32):
            a=max(h for ps,n,*_ in upward if(h:=height(ps,n,-445,z-.001))is not None)
            b=max(h for ps,n,*_ in upward if(h:=height(ps,n,-445,z+.001))is not None)
            self.assertLess(abs(a-b),.001)

    def test_donor_clearance_scales_with_world_units(self):
        with patch('sunshine_crossings.pier_material',return_value={}):
            model=crossing_models(Path('.'),REFERENCE_SCALE*2)[0]
        for (_,tri),(ps,*_) in zip(model['triangles'],model['colliders']):
            for vertex,p in zip(reversed(tri),ps):
                self.assertAlmostEqual(vertex[0][1]-p[1],RENDER_CLEARANCE*2)

    def test_covered_lip_floor_and_end_wall_are_replaced_only_inside_deck(self):
        donor=[]
        for low,high in LIP_BANDS:
            level=LIP_Y if high<-100 else STREET_Y
            donor+=floor(-490,low,-330,high,level)
            a,b,c,d=(-490,0,high),(-490,level,high),(-330,level,high),(-330,0,high)
            donor += [([a,b,c],(0,0,1),0,0),([a,c,d],(0,0,1),0,0)]
        untouched=floor(-490,-320,-330,-300,STREET_Y)
        for low,high in LIP_BANDS:
            untouched+=floor(-490,low,-330,high,7) # submerged bank remains intact
            untouched+=floor(-490,low,-330,high,LIP_Y+10) # uncovered overhead surface
        repaired,report=carve_covered_lips(donor+untouched)
        self.assertEqual(report['covered_source_triangles'],8)
        self.assertGreater(report['removed_surface_area'],0)
        for t in untouched:self.assertIn(t,repaired)
        for low,high in LIP_BANDS:
            z=(low+high)/2
            # Old bank remains usable outside both edges of the deck.
            for x in(-480,-410):
                self.assertTrue(any(n[1]>.65 and height(ps,n,x,z)is not None for ps,n,*_ in repaired))
            # A donor floor ending and a wall must not survive under the deck.
            self.assertFalse(any(n[1]>.65 and (h:=height(ps,n,-445,z))is not None and abs(h-(LIP_Y if high<-100 else STREET_Y))<1e-5 for ps,n,*_ in repaired))
            self.assertFalse(any(min(p[0]for p in ps)<-445<max(p[0]for p in ps) and abs(n[1])<.1 for ps,n,*_ in repaired))
            bridge=self.bridge()['colliders']
            bridge_height=max(h for ps,n,*_ in bridge if n[1]>.65 and(h:=height(ps,n,-445,z))is not None)
            self.assertGreaterEqual(bridge_height,(LIP_Y if high<-100 else STREET_Y)-1e-5)
        # Every newly introduced boundary stays on the deck's exact side edges.
        for ps,n,*_ in repaired:
            self.assertTrue(max(p[0]for p in ps)<=-465+1e-8 or min(p[0]for p in ps)>=-425-1e-8 or (ps,n,0,0)in untouched)


if __name__=='__main__':unittest.main()
