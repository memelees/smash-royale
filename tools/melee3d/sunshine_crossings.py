"""A fixed wooden footbridge connecting Plaza's western canal banks.

The donor pier atlas stays in the owner's private stage bank. Visible faces
and collision use the same deck profile; only visible wood gets a small
clearance above coincident stone. The normal navigation builder handles it.
"""
import copy
import math

VERSION=7
REFERENCE_SCALE=.08190640965783352
# Native units: about 1/128 of a fighter's height. Only rendered wood is
# offset; walking collision retains exact landing contact with the donor.
RENDER_CLEARANCE=.125
STREET_Y=24.5719229
LIP_Y=28.6672434
NORTH_PAVING_Y=24.8176422
# Source Z ranges of the two canal-bank lips, expressed in reference units.
# Only floor/wall collision under the uninterrupted 40-unit deck is replaced.
LIP_BANDS=((-3060*REFERENCE_SCALE,-3000*REFERENCE_SCALE),
           (-1000*REFERENCE_SCALE,-740*REFERENCE_SCALE))

CROSSINGS=(dict(name='west-canal',group=2,center=(-445,28.667,-168),size=(64,272)),)
# Native pad diagnostics, including a destination deep inside the district.
ROUTES=(
    ((128,25,-470),(-156,25,-470)),
    ((128,25,-322),(-224,25,-322)),
    ((-445,25,0),(-445,25,-336)),
    ((-445,25,0),(-640,25,-592)),
)


def pier_material(directory):
    from sunshine_scene import static_model
    from sunshine_compile import materials
    parsed=static_model((directory/'map/map/map.bmd').read_bytes())
    material=copy.deepcopy(next(m for m in materials(parsed['chunks']) if m['texture']['name']=='A_objA09'))
    material['name']='Plaza blue painted wooden footbridge';material['rgba']=(255,255,255,255)
    material['flags']=0
    return material


def deck_height(z):
    """Uninterrupted physical walking profile in reference native units."""
    if z>-64:
        return NORTH_PAVING_Y+(LIP_Y-NORTH_PAVING_Y)*max(0,min(1,(-32-z)/32))
    return STREET_Y+(LIP_Y-STREET_Y)*min(1,(z+304)/32)


def crossing_models(directory,scale=REFERENCE_SCALE,landing_surfaces=None):
    material=pier_material(directory);ratio=scale/REFERENCE_SCALE;result=[]
    for spec in CROSSINGS:
        triangles=[];colliders=[]
        def quad(points,color=(255,255,255,255),uv=((.28,.173),(.48,.173),(.48,.181),(.28,.181))):
            for ids in ((0,1,2),(0,2,3)):
                ps=[tuple(v*ratio for v in points[i]) for i in ids]
                # J3D's rendered front winding is opposite collision normals.
                # Otherwise the underside appears as the deck, with a false rail.
                visible=[(p[0],p[1]+RENDER_CLEARANCE*ratio,p[2]) for p in ps]
                triangles.append((0,tuple(reversed(tuple((p,color,uv[i]) for p,i in zip(visible,ids))))))
                a,b,c=ps;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);length=math.sqrt(sum(t*t for t in n))
                if length<1e-9:
                    triangles.pop();continue
                colliders.append((ps,tuple(t/length for t in n),0x7000+spec['group'],0))
        x=spec['center'][0];left,right=x-20,x+20
        base=STREET_Y;top=LIP_Y
        # At the wings, use the donor's real paving rather than assuming that
        # its thin upper layer starts at the same Z across the entire width.
        # The main deck remains a single uninterrupted authored ramp.
        local=[]
        if landing_surfaces is not None:
            for ps,n,surface,flags in landing_surfaces:
                if flags&3 or n[1]<.65:continue
                ps=[tuple(v/ratio for v in p) for p in ps]
                if max(p[0] for p in ps)<left-12 or min(p[0] for p in ps)>right+12 or max(p[2] for p in ps)<-304 or min(p[2] for p in ps)>-32:continue
                local.append((ps,n))
        def support_height(px,z,default):
            from sunshine_navigation import height
            values=[h for ps,n in local if (h:=height(ps,n,px,z)) is not None and base-.01<=h<=top+.01]
            return max(values) if values else default
        def clamp(v):return max(0,min(1,v))
        deck=deck_height
        def section(z):
            y=deck(z)
            if z<-240:
                wing=12*clamp((-240-z)/8);edge=base+(top-base)*clamp((z+256)/8)
            elif z>-80:
                wing=12*clamp((z+80)/16);edge=base+(top-base)*clamp((-64-z)/16)
                if z>=-40:edge=NORTH_PAVING_Y
            else:wing=0;edge=y
            # A nonzero wing meets actual terrain at its outer perimeter;
            # zero-width sections must collapse to the main deck exactly.
            le=support_height(left-wing,z,edge) if wing else y
            re=support_height(right+wing,z,edge) if wing else y
            return [(left-wing,le,z),(left,y,z),(right,y,z),(right+wing,re,z)]
        # Open edges; side approaches slope down to street level as well.
        # Blue boards are visual seams only, never raised collision strips.
        ends=sorted(set([-304,-272,-256,-248,-240,-80,-64,-48,-32]+list(range(-304,-31,6))))
        for i,(a,b) in enumerate(zip(ends,ends[1:])):
            p,q=section(a),section(b);join=section(min(a+.08,b))
            tint=255 if i%2 else 235
            for j in range(3):
                quad([p[j],join[j],join[j+1],p[j+1]],(100,120,155,255))
                quad([join[j],q[j],q[j+1],join[j+1]],(tint,tint,tint,255))
                low=lambda v:(v[0],v[1]-3,v[2])
                quad([low(p[j]),low(p[j+1]),low(q[j+1]),low(q[j])],(145,160,190,255))
            quad([(p[0][0],p[0][1]-3,a),(q[0][0],q[0][1]-3,b),q[0],p[0]],(190,200,220,255))
            quad([(p[3][0],p[3][1]-3,a),p[3],q[3],(q[3][0],q[3][1]-3,b)],(190,200,220,255))
        # Piles sit entirely beneath the deck, clear of the walking surface.
        for cx in (left+3,right-3):
            for cz in (-230,-98):
                a,b=cx-2,cx+2;c,d=cz-2,cz+2;y=deck(cz)-3;bottom=-8
                quad([(a,bottom,c),(a,bottom,d),(a,y,d),(a,y,c)],(185,195,210,255))
                quad([(b,bottom,c),(b,y,c),(b,y,d),(b,bottom,d)],(185,195,210,255))
                quad([(a,bottom,c),(a,y,c),(b,y,c),(b,bottom,c)],(185,195,210,255))
                quad([(a,bottom,d),(b,bottom,d),(b,y,d),(a,y,d)],(185,195,210,255))
        # Collision ends stay flush with the corresponding donor paving.
        # Render-only clearance keeps the overlapping wood above stone without
        # introducing a floating collision strip or changing recovery geometry.
        for z,reverse in ((-304,False),(-32,True)):
            points=section(z)
            for a,b in zip(points,points[1:]):
                ps=[(a[0],a[1]-3,z),a,b,(b[0],b[1]-3,z)]
                quad(list(reversed(ps)) if reverse else ps,(190,200,220,255))
        result.append(dict(spec=spec,materials=[material],triangles=triangles,colliders=colliders))
    return result


def carve_covered_lips(colliders,scale=REFERENCE_SCALE):
    """Keep bank collision outside the bridge; remove its hidden false ledges.

    Coincident donor lip floors terminate at their canal walls even though the
    bridge continues. Retail floor chains can select that old ending and stop
    a grounded fighter. Replace only the covered floor/wall throat in the two
    original lip bands. The stone render and every exterior bank stay intact.
    """
    ratio=scale/REFERENCE_SCALE
    lo,hi=((-445-20)*ratio,(-445+20)*ratio)
    bands=[(a*ratio,b*ratio) for a,b in LIP_BANDS]
    result=[];changed=0;removed_area=0.
    def clip(points,boundary,less):
        out=[]
        for a,b in zip(points[-1:]+points[:-1],points):
            da=(boundary-a[0]) if less else (a[0]-boundary)
            db=(boundary-b[0]) if less else (b[0]-boundary)
            if (da>=0)!=(db>=0):
                t=da/(da-db);out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            if db>=0:out.append(tuple(b))
        return out
    def area(ps):
        a,b,c=ps;u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
        return math.sqrt(sum(t*t for t in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))/2
    for ps,n,surface,flags in colliders:
        covered=(not flags&3 and surface!=0x7002 and (n[1]>=.65 or abs(n[1])<.1)
                 and min(p[0]for p in ps)<hi and max(p[0]for p in ps)>lo
                 and any(min(p[2]for p in ps)>=a-1e-4*ratio and max(p[2]for p in ps)<=b+1e-4*ratio for a,b in bands)
                 and max(p[1]for p in ps)>=STREET_Y*ratio-.01*ratio
                 and all(p[1]<=deck_height(p[2]/ratio)*ratio+1e-4*ratio for p in ps))
        if not covered:
            result.append((ps,n,surface,flags));continue
        pieces=[]
        for poly in (clip(ps,lo,True),clip(ps,hi,False)):
            for i in range(1,len(poly)-1):
                tri=[poly[0],poly[i],poly[i+1]]
                if area(tri)>1e-8*ratio*ratio:pieces.append((tri,n,surface,flags))
        changed+=1;removed_area+=area(ps)-sum(area(t[0])for t in pieces)
        result.extend(pieces)
    return result,dict(covered_source_triangles=changed,removed_surface_area=removed_area,
                       throat_x=[lo,hi],lip_z=bands,scope='Only covered donor floor/wall collision; original stone render and exterior collision retained')
