#!/usr/bin/env python3
"""Collision-derived Plaza routes; no authored map-specific waypoint shortcuts.

Nodes preserve separate stacked surfaces. Links require support and body
clearance, with conservative jump/drop arcs. These are geometric candidates;
actual native fighter traversal remains the acceptance test.
"""
from collections import Counter,defaultdict
import math,struct

VERSION=3


def height(points,n,x,z):
    if abs(n[1])<1e-6:return None
    sign=0
    for a,b in zip(points,points[1:]+points[:1]):
        q=(b[0]-a[0])*(z-a[2])-(b[2]-a[2])*(x-a[0])
        if abs(q)<1e-6:continue
        if sign*q<0:return None
        sign=q
    return points[0][1]-(n[0]*(x-points[0][0])+n[2]*(z-points[0][2]))/n[1]


def supporting_plane(points,n,x,z,y):
    """A walkable plane continuous with the feet, including adjacent triangles.

    Clearance rays one unit above a sloped floor can intersect that same
    floor uphill within the body's radius. Ignore only its supporting plane;
    elevated floors, ceiling undersides and vertical walls still obstruct.
    Boundary support is checked separately at the full body radius.
    """
    if n[1]<.65:return False
    plane_y=points[0][1]-(n[0]*(x-points[0][0])+n[2]*(z-points[0][2]))/n[1]
    return abs(plane_y-y)<.5


def leaves_takeoff_plane(points,n,a,previous,current,supports):
    """Ignore only initial body overlap exiting an actual supporting plane.

    Adjacent coplanar floor triangles share support, but destination roofs,
    ceilings and a later re-entry into this floor remain collision obstacles.
    """
    if not supporting_plane(points,n,*a[::2],a[1]):return False
    if not any(sum(n[k]*sn[k] for k in range(3))>.9999 and supporting_plane(sp,sn,*a[::2],a[1]) for sp,sn in supports):return False
    before=sum(n[k]*(previous[k]-points[0][k]) for k in range(3))
    after=sum(n[k]*(current[k]-points[0][k]) for k in range(3))
    return before<=.001 and after>before+.001


def segment_hit(a,b,points):
    def sub(a,b):return tuple(x-y for x,y in zip(a,b))
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    d=sub(b,a);u=sub(points[1],points[0]);v=sub(points[2],points[0]);p=cross(d,v);det=dot(u,p)
    if abs(det)<1e-7:return False
    s=sub(a,points[0]);x=dot(s,p)/det
    if x<0 or x>1:return False
    q=cross(s,u);y=dot(d,q)/det
    if y<0 or x+y>1:return False
    t=dot(v,q)/det
    return -1e-6<=t<=1+1e-6


def components(edges):
    """Strong components avoid placing bots on a one-way reachable roof."""
    reverse=[[] for _ in edges]
    for i,links in enumerate(edges):
        for j,_ in links:reverse[j].append(i)
    seen=set();order=[]
    for start in range(len(edges)):
        if start in seen:continue
        stack=[(start,False)]
        while stack:
            i,done=stack.pop()
            if done:order.append(i);continue
            if i in seen:continue
            seen.add(i);stack.append((i,True));stack.extend((j,False) for j,_ in edges[i] if j not in seen)
    result=[-1]*len(edges);component=0
    for start in reversed(order):
        if result[start]>=0:continue
        stack=[start];result[start]=component
        while stack:
            i=stack.pop()
            for j in reverse[i]:
                if result[j]<0:result[j]=component;stack.append(j)
        component+=1
    return result


def build(colliders,step=16.,radius=5.):
    """Nodes, links, components and a summary for one map's collision triangles.

    Setup runs this on the player's computer, so the inner tests work on plain
    numbers and reject far-away triangles by their bounds. Where a fast test
    lands close to a limit it repeats the sum with the exact functions above:
    the result must stay identical, byte for byte, to the reviewed maps.
    """
    ceil,floor,hypot=math.ceil,math.floor,math.hypot
    grid=defaultdict(list);walk_grid=defaultdict(list);water_grid=defaultdict(list)
    planes=[];outlines=[];bounds=[];corners=[]
    for i,(ps,n,s,f) in enumerate(colliders):
        xs=[p[0] for p in ps];ys=[p[1] for p in ps];zs=[p[2] for p in ps];a,b,c=ps[:3]
        planes.append((a[0],a[1],a[2],n[0],n[1],n[2]))
        outlines.append(tuple((p[0],p[2],q[0]-p[0],q[2]-p[2]) for p,q in zip(ps,ps[1:]+ps[:1])))
        bounds.append((min(xs),max(xs),min(zs),max(zs),min(ys),max(ys)))
        corners.append((a[0],a[1],a[2],b[0]-a[0],b[1]-a[1],b[2]-a[2],c[0]-a[0],c[1]-a[1],c[2]-a[2]))
        if f&2 or (f&1 and f&8):continue
        for x in range(floor(min(xs)/64),floor(max(xs)/64)+1):
            for z in range(floor(min(zs)/64),floor(max(zs)/64)+1):
                if f&1 and not f&8:water_grid[x,z].append(i);continue
                grid[x,z].append(i)
                if n[1]>=.65:walk_grid[x,z].append(i)
    def gather(source):
        """Triangles in a block of grid squares; neighbouring tests share most blocks."""
        cache={}
        def cells(x0,x1,z0,z1):
            key=(x0,x1,z0,z1);found=cache.get(key)
            if found is None:
                if x0==x1 and z0==z1:found=source.get((x0,z0),())
                else:
                    found=set()
                    for x in range(x0,x1+1):
                        for z in range(z0,z1+1):found.update(source.get((x,z),()))
                found=cache[key]=tuple(found)
            return found
        return cells
    solid_cells,walk_cells=gather(grid),gather(walk_grid)
    def surface(i,x,z):
        """height() for collider i."""
        x0,x1,z0,z1,_,_=bounds[i]
        if x<x0-.01 or x>x1+.01 or z<z0-.01 or z>z1+.01:return None
        px,py,pz,nx,ny,nz=planes[i]
        if abs(ny)<1e-6:return None
        sign=0
        for ax,az,ex,ez in outlines[i]:
            q=ex*(z-az)-ez*(x-ax)
            if abs(q)<1e-6:continue
            if sign*q<0:return None
            sign=q
        return py-(nx*(x-px)+nz*(z-pz))/ny
    def hit(ax,ay,az,bx,by,bz,i):
        """segment_hit() for collider i."""
        ox,oy,oz,ux,uy,uz,vx,vy,vz=corners[i]
        dx=bx-ax;dy=by-ay;dz=bz-az
        px=dy*vz-dz*vy;py=dz*vx-dx*vz;pz=dx*vy-dy*vx
        det=ux*px+uy*py+uz*pz
        if det<-1e-2 or det>1e-2:
            sx=ax-ox;sy=ay-oy;sz=az-oz
            x=(sx*px+sy*py+sz*pz)/det
            if x<-1e-4 or x>1.0001:return False
            qx=sy*uz-sz*uy;qy=sz*ux-sx*uz;qz=sx*uy-sy*ux
            y=(dx*qx+dy*qy+dz*qz)/det
            if y<-1e-4 or x+y>1.0001:return False
            t=(vx*qx+vy*qy+vz*qz)/det
            if t<-1e-4 or t>1.0001:return False
            if x>1e-4 and y>1e-4 and x+y<.9999 and 1e-4<t<.9999:return True
        return segment_hit((ax,ay,az),(bx,by,bz),colliders[i][0])
    level_cache={};walk_cache={}
    def levels(x,z):
        key=(x,z);found=level_cache.get(key)
        if found is None:
            found=[]
            for i in grid.get((floor(x/64),floor(z/64)),()):
                y=surface(i,x,z)
                if y is not None:found.append(y)
            level_cache[key]=found
        return found
    def walk_levels(x,z):
        return [y for i in walk_grid.get((floor(x/64),floor(z/64)),()) if (y:=surface(i,x,z)) is not None]
    profile_cache={}
    def floor_profile(a,b,match_end=True):
        """Exact projected interval coverage across connected walkable facets.

        A convex crease may change slope within the body radius. It does not
        require one extrapolated centre plane or a linear start/end grade.
        Every interval still needs an actual floor, with <=0.5u seam drift;
        no sampling step can skip a genuine gap or a vertical ledge.
        """
        key=(a,b,match_end)
        if key in profile_cache:return profile_cache[key]
        ax,ay,az=a;bx,by,bz=b
        dx,dz=bx-ax,bz-az;length=hypot(dx,dz)
        left,right=(ax,bx) if ax<bx else (bx,ax);near,far=(az,bz) if az<bz else (bz,az)
        intervals=[];events={0.,1.}
        for i in walk_cells(floor(left/64),floor(right/64),floor(near/64),floor(far/64)):
            x0,x1,z0,z1,_,_=bounds[i]
            if right<x0-.01 or left>x1+.01 or far<z0-.01 or near>z1+.01:continue
            lo,hi=0.,1.
            # Upward winding is clockwise in XZ: retain cross(edge,p)<=0.
            for px,pz,ex,ez in outlines[i]:
                v=ex*(az-pz)-ez*(ax-px);dv=ex*dz-ez*dx
                if abs(dv)<1e-10:
                    if v>1e-6:hi=-1;break
                elif dv>0:hi=min(hi,-v/dv)
                else:lo=max(lo,-v/dv)
            if hi-lo>1e-9 and hi>=0 and lo<=1:
                lo,hi=max(0.,lo),min(1.,hi);intervals.append((lo,hi,i));events.add(lo);events.add(hi)
        last_y=ay;points=[a];supports=set();ordered=sorted(events);valid=True
        for lo,hi in zip(ordered,ordered[1:]):
            if hi-lo<1e-9:continue
            best=None;x,z=ax+dx*lo,az+dz*lo
            for start,end,i in intervals:
                if start>lo+1e-8 or end<hi-1e-8:continue
                px,py,pz,nx,ny,nz=planes[i]
                drift=abs(py-(nx*(x-px)+nz*(z-pz))/ny-last_y)
                if drift<=.5 and (best is None or (drift,i)<best):best=(drift,i)
            if best is None:valid=False;break
            i=best[1];px,py,pz,nx,ny,nz=planes[i];supports.add(i);count=max(1,ceil(length*(hi-lo)/4))
            for k in range(1,count+1):
                t=lo+(hi-lo)*k/count;x,z=ax+dx*t,az+dz*t;y=py-(nx*(x-px)+nz*(z-pz))/ny
                # Headroom is measured above each actual offset floor, not
                # only the node centre. Thin/sloped overhangs remain real.
                for h in levels(x,z):
                    if y+.5<h<y+19:valid=False;break
                if not valid:break
                points.append((x,y,z))
            if not valid:break
            last_y=points[-1][1]
        if match_end and abs(last_y-by)>.5:valid=False
        answer=(points,supports) if valid and len(points)>1 else None;profile_cache[key]=answer
        return answer
    def body_clear(paths,supports,offset=(0,0)):
        shift_x,shift_z=offset
        for points in paths:
            for a,b in zip(points,points[1:]):
                ax,ay,az=a;bx,by,bz=b
                ax+=shift_x;bx+=shift_x;az+=shift_z;bz+=shift_z
                left,right=(ax,bx) if ax<bx else (bx,ax);near,far=(az,bz) if az<bz else (bz,az);low,high=(ay,by) if ay<by else (by,ay)
                for i in solid_cells(floor(left/64),floor(right/64),floor(near/64),floor(far/64)):
                    x0,x1,z0,z1,y0,y1=bounds[i]
                    if y0>high+16 or y1<low+1 or right<x0-.01 or left>x1+.01 or far<z0-.01 or near>z1+.01 or i in supports:continue
                    for h in (1,8,16):
                        if y0<=high+h and y1>=low+h and hit(ax,ay+h,az,bx,by+h,bz,i):return False
        return True
    cells=set()
    for ps,n,s,f in colliders:
        if f&3 or n[1]<.65:continue
        for x in range(ceil(min(p[0] for p in ps)/step),floor(max(p[0] for p in ps)/step)+1):
            for z in range(ceil(min(p[2] for p in ps)/step),floor(max(p[2] for p in ps)/step)+1):cells.add((x,z))
    nodes=[];lookup=defaultdict(list)
    for x,z in sorted(cells):
        wx,wz=x*step,z*step;seen=[];all_y=levels(wx,wz)
        water=[h for i in water_grid.get((floor(wx/64),floor(wz/64)),()) if (h:=surface(i,wx,wz)) is not None]
        for y in sorted(walk_levels(wx,wz)):
            if any(abs(y-v)<.5 for v in seen):continue
            seen.append(y)
            if any(y+.5<h<y+19 for h in all_y):continue
            # Water is an out-of-bounds volume, not a traversable seabed.
            # Preserve covered tunnels only when a solid roof separates them.
            if water and y<max(water)+1.5 and not any(y+16<=h<max(water)+.1 for h in all_y):continue
            profiles=[]
            for dx,dz in ((radius,0),(-radius,0),(0,radius),(0,-radius)):
                profile=floor_profile((wx,y,wz),(wx+dx,y,wz+dz),False)
                if profile is None:break
                profiles.append(profile)
            if len(profiles)<4:continue
            supports=set().union(*(p[1] for p in profiles))
            if not body_clear([p[0] for p in profiles],supports):continue
            lookup[x,z].append(len(nodes));nodes.append((wx,y,wz))
    def clear(a,b,jump):
        dx,dz=b[0]-a[0],b[2]-a[2];length=hypot(dx,dz);rx,rz=-dz/length*radius,dx/length*radius
        if not jump:
            middle=floor_profile(a,b)
            if middle is None:return False
            profiles=[middle];supports=set(middle[1])
            for side in (-1,1):
                start=floor_profile(a,(a[0]+rx*side,a[1],a[2]+rz*side),False)
                if start is None:return False
                end=floor_profile(b,(b[0]+rx*side,b[1],b[2]+rz*side),False)
                if end is None:return False
                edge=floor_profile(start[0][-1],end[0][-1])
                if edge is None:return False
                profiles.extend((start,end,edge));supports.update(start[1]|end[1]|edge[1])
            if not body_clear([p[0] for p in profiles],supports):return False
            return all(body_clear([middle[0]],supports,(rx*side,rz*side)) for side in (-1,0,1))
        left,right=min(a[0],b[0])-radius,max(a[0],b[0])+radius
        near,far=min(a[2],b[2])-radius,max(a[2],b[2])+radius
        # Highest point of the head on this arc; the feet never drop below an end.
        low,high=min(a[1],b[1])+1,max(a[1],b[1])+16+{1:24,2:0,3:12,4:32}[jump]
        candidates=[]
        for i in solid_cells(floor(left/64),floor(right/64),floor(near/64),floor(far/64)):
            x0,x1,z0,z1,y0,y1=bounds[i]
            if y0>high or y1<low or right<x0-.01 or left>x1+.01 or far<z0-.01 or near>z1+.01:continue
            candidates.append((x0-.01,x1+.01,z0-.01,z1+.01,y0,y1,i))
        if not candidates:return True
        takeoff=None
        for side in (-1,0,1):
            for h in (1,8,16):
                px,py,pz=a[0]+rx*side,a[1]+h,a[2]+rz*side
                for t in (.25,.5,.75,1):
                    along=min(1,t*2) if jump==2 else max(0,(t-.25)/.75) if jump in (3,4) else t
                    y=(max(a[1],b[1])+(32 if jump==4 else 12) if t<1 else b[1]) if jump in (3,4) else a[1] if jump==2 and t<=.5 else a[1]+(b[1]-a[1])*((t-.5)*2 if jump==2 else t)
                    qx,qy,qz=a[0]+dx*along+rx*side,y+h+(24*4*t*(1-t) if jump==1 else 0),a[2]+dz*along+rz*side
                    left,right=(px,qx) if px<qx else (qx,px);near,far=(pz,qz) if pz<qz else (qz,pz);low,high=(py,qy) if py<qy else (qy,py)
                    for x0,x1,z0,z1,y0,y1,i in candidates:
                        if y0>high or y1<low or right<x0 or left>x1 or far<z0 or near>z1:continue
                        if not hit(px,py,pz,qx,qy,qz,i):continue
                        if t==.25:
                            if takeoff is None:
                                takeoff=[colliders[j][:2] for j in walk_grid.get((floor(a[0]/64),floor(a[2]/64)),())
                                         if (v:=surface(j,a[0],a[2])) is not None and abs(v-a[1])<.5]
                            if leaves_takeoff_plane(colliders[i][0],colliders[i][1],a,(px,py,pz),(qx,qy,qz),takeoff):continue
                        return False
                    px,py,pz=qx,qy,qz
        return True
    edges=[[] for _ in nodes]
    directions=[(x,z) for x in range(-2,3) for z in range(-2,3) if 0<x*x+z*z<=4]
    for (x,z),ids in lookup.items():
        for i in ids:
            a=nodes[i]
            for dx,dz in directions:
                for j in lookup.get((x+dx,z+dz),[]):
                    b=nodes[j];rise=b[1]-a[1]
                    if clear(a,b,False):edges[i].append((j,0))
                    elif rise>32 or rise< -256:continue
                    elif rise>=-20 and clear(a,b,1):edges[i].append((j,1))
                    elif rise< -20 and clear(a,b,2):edges[i].append((j,2))
    # Keep base components separate: native fighters have different original
    # jump budgets. Longer/higher links get a distinct, ability-gated kind.
    groups=components(edges)
    # Preserve every previously available short connection; the extra links
    # below supplement these alternatives, including for larger ECB bodies.
    short_extra=[(x,z) for x in range(-4,5) for z in range(-4,5) if 0<x*x+z*z<=16 and (not x or not z or abs(x)==abs(z))]
    for (x,z),ids in lookup.items():
        for i in ids:
            a=nodes[i];linked={j for j,_ in edges[i]}
            for dx,dz in short_extra:
                for j in lookup.get((x+dx,z+dz),[]):
                    b=nodes[j];rise=b[1]-a[1]
                    if j in linked or (groups[i]==groups[j] and rise<20) or rise< -20 or rise>80:continue
                    if clear(a,b,3):edges[i].append((j,3))
                    elif math.hypot(dx,dz)*step<=64 and clear(a,b,4):edges[i].append((j,4))
    # Offshore islands can be farther apart than a single grid jump. Keep
    # these as candidates: native attributes and actual pad traversal decide
    # which fighter can cross. Bound candidates per directed component pair
    # instead of flooding the city graph with long shortcuts.
    extra=[(x,z) for x in range(-12,13) for z in range(-12,13)
           if 0<x*x+z*z<=144]
    candidates=defaultdict(list)
    for (x,z),ids in lookup.items():
        for i in ids:
            a=nodes[i];linked={j for j,_ in edges[i]}
            for dx,dz in extra:
                for j in lookup.get((x+dx,z+dz),[]):
                    b=nodes[j];rise=b[1]-a[1]
                    if j in linked or groups[i]==groups[j] or rise< -80 or rise>80:continue
                    pair=(groups[i],groups[j]);cost=math.hypot(dx,dz)*step+max(0,rise)*.5
                    bucket=candidates[pair];bucket.append((cost,i,j))
                    if len(bucket)>64:bucket.sort();del bucket[32:]
    for pair,bucket in sorted(candidates.items()):
        added=0;used=set()
        for _,i,j in sorted(bucket):
            if i in used:continue
            if clear(nodes[i],nodes[j],3):
                edges[i].append((j,3));used.add(i);added+=1
                if added>=4:break
    counts=Counter(groups);largest=max(counts,key=counts.get) if counts else -1
    return nodes,edges,groups,dict(step=step,radius=radius,nodes=len(nodes),edges=sum(map(len,edges)),components=len(counts),
        largest_component=largest,largest_component_nodes=counts.get(largest,0),link_kinds=dict(Counter(k for e in edges for _,k in e)),
        scope='Layered walk/jump/drop candidates plus ability-gated extended jumps; native traversal validation required')


def encode(nodes,edges,groups,step):
    raw=bytearray(struct.pack('<4s3If',b'DLN1',3,len(nodes),sum(map(len,edges)),step));first=0
    for p,links,component in zip(nodes,edges,groups):raw+=struct.pack('<3f3I',*p,component,first,len(links));first+=len(links)
    for links in edges:
        for target,kind in links:raw+=struct.pack('<2I',target,kind)
    return bytes(raw)
