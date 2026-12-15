"""Measured Castle lawn/ramp seams and serialized native geometry contracts.

These source checks complement the no-jump native input trial. They do not
claim that navigation graph connectivity proves fighter traversal.
"""
import collections,math,tempfile,unittest
from pathlib import Path
from build_peach_castle import compose,patch_archive,collision
from native_roster import Archive
from peach_castle_source import triangles
from peach_castle_stairs import physical,top_height,garden_floors,X_IN,X_OUT,PARAPET
from player_paths import installed_game


def overlap_area(a,b,axis):
    """Strict projected triangle intersection area (shared edges have zero)."""
    axes=[k for k in range(3)if k!=axis]
    p=[[v[k]for k in axes]for v in a];q=[[v[k]for k in axes]for v in b]
    cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    sign=1 if cross(*q)>0 else -1
    for u,v in zip(q,q[1:]+q[:1]):
        out=[]
        for a,b in zip(p[-1:]+p[:-1],p):
            da,db=cross(u,v,a)*sign,cross(u,v,b)*sign
            if (da>=0)!=(db>=0):
                t=da/(da-db);out.append([a[k]+t*(b[k]-a[k])for k in range(2)])
            if db>=0:out.append(b)
        p=out
        if len(p)<3:return 0.
    return abs(sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(p,p[1:]+p[:1])))*.5


def coplanar_overlaps(authored,scene,tolerance=.001):
    """Positive-area coincident rendered faces, excluding merely shared seams."""
    buckets=collections.defaultdict(list)
    def plane(t):
        n=t['normal'];axis=max(range(3),key=lambda k:abs(n[k]));n=tuple(c*(1 if n[axis]>=0 else -1)for c in n)
        return n,axis,sum(n[k]*t['points'][0][k]for k in range(3))
    for j,t in enumerate(scene):
        n,axis,d=plane(t);buckets[tuple(round(v,3)for v in n)].append((j,t,n,axis,d))
    result=[]
    for i,t in enumerate(authored):
        n,axis,d=plane(t)
        for j,u,m,_,e in buckets.get(tuple(round(v,3)for v in n),()):
            if t is u or abs(d-e)>tolerance:continue
            if max(abs(sum(n[k]*(p[k]-t['points'][0][k])for k in range(3)))for p in u['points'])>tolerance:continue
            if any(max(p[k]for p in t['points'])<min(p[k]for p in u['points'])-tolerance or max(p[k]for p in u['points'])<min(p[k]for p in t['points'])-tolerance for k in range(3)):continue
            area=overlap_area(t['points'],u['points'],axis)
            if area>.001:result.append(dict(authored=i,other=j,area=area,feature=t.get('feature','authored'),other_feature=u.get('feature','source'),points=t['points'],other_points=u['points']))
    return result


class CastleWalkability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=installed_game()/'akaneia/files/GrCs.dat'
        if not source.is_file():raise unittest.SkipTest('Owned Castle archive required')
        cls.a,cls.rows,cls.faces,cls.repair,cls.scene=compose(Archive(source))
        cls.castle=cls.scene['scale_plan']['castle_all']
        cls.steps=[t for t in cls.faces if t.get('feature','').startswith('castle-stair')]
        cls.garden=garden_floors(cls.rows,cls.scene['land'],cls.castle)

    def test_exact_lawn_and_dry_side_seams_are_walkable(self):
        for side,name in((1,'east'),(-1,'west')):
            info=self.scene['report']['stairs'][name];end=info['causeway']['z'][1]
            floors=[t for t in self.steps if t['points'][0][0]*side>0 and t['feature']in('castle-stair-ramp','castle-stair-landing','castle-stair-causeway')]
            self.assertTrue(all(physical(t)[1]>=.65 for t in floors))
            causeway=[t for t in floors if t['feature']=='castle-stair-causeway']
            for i in range(84):
                x=(X_IN+(X_OUT-PARAPET-X_IN)*i/83)*side
                self.assertAlmostEqual(top_height(causeway,x,end),top_height(self.garden,x,end),places=5)
            for z in range(100,int(end)+1):
                lawn=top_height(self.garden,X_IN*side,z)
                if lawn is not None and lawn>16.5:
                    self.assertAlmostEqual(top_height(causeway,X_IN*side,z),lawn,places=5)
        self.assertEqual(self.scene['report']['stairs']['boundary_lift'],0)

    def test_dry_inner_entrances_have_no_buried_retaining_wall(self):
        # West z176 was a real grounded native-pad stall in version7: the
        # lawn and stair floors matched, but a wall below their seam caught
        # the fighter's leading ECB. Test actual authored vertical faces.
        for side,z in ((-1,176.),(1,140.)):
            y=top_height(self.garden,X_IN*side,z)
            blocked=[]
            for t in self.steps:
                if abs(physical(t)[0])<.99:continue
                if not all(abs(p[0]-X_IN*side)<1e-5 for p in t['points']):continue
                if min(p[2]for p in t['points'])<z<max(p[2]for p in t['points']) and max(p[1]for p in t['points'])>=y-1e-4:
                    blocked.append(t)
            self.assertFalse(blocked,(side,z))

    def test_no_coplanar_authored_duplicates_or_covered_roof_faces(self):
        # Check custom faces against both their neighbours and original scene.
        self.assertFalse(coplanar_overlaps(self.steps,self.rows+self.scene['land']+self.steps))
        for lo,hi,z0,z1 in self.scene['report']['stairs']['roof_footprints']:
            for t in self.rows:
                if t['joint']not in self.castle or not any('Roof'in s for s in t['symbols']):continue
                x,z=[sum(p[k]for p in t['points'])/3 for k in(0,2)]
                self.assertFalse(lo+1e-4<x<hi-1e-4 and z0+1e-4<z<z1-1e-4)

    def test_serialized_scaled_roof_and_authored_faces_share_world_positions(self):
        raw,joint=patch_archive(self.a,self.faces,self.scene)
        with tempfile.TemporaryDirectory()as folder:
            p=Path(folder)/'GrCs.dat';p.write_bytes(raw);decoded=triangles(Archive(p),(3,))
        def key(t):return tuple(sorted(tuple(round(v,3)for v in p)for p in t['points']))
        actual=collections.defaultdict(set)
        for t in decoded:actual[t['dobj']].add(key(t))
        for d in self.scene['replace_dobjs']:
            expected=self.scene['additions'][d]
            if not expected or expected[0]['group']!=3:continue
            self.assertEqual(len(expected),sum(t['dobj']==d for t in decoded),hex(d))
            candidates=[t for t in decoded if t['dobj']==d]
            for t in expected:
                self.assertTrue(any(all(math.dist(p,q)<1e-4 for p,q in zip(t['points'],u['points']))for u in candidates),hex(d))
        authored={key(t)for t in decoded if t['joint']==joint}
        self.assertEqual({key(t)for t in self.faces},authored)
        colliders,_,_=collision(self.rows,self.faces+self.scene['land'])
        self.assertLess(51+sum(1 if abs(n[1])>=.64 else 2 for p,n,_,_ in colliders),16380)

if __name__=='__main__':unittest.main()
