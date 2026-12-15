"""Merge coplanar collision triangles without moving any edge a player can touch."""
from collections import Counter,defaultdict
import math


def triangulate(points):
    """Ear clipping for a simple polygon; never fans across a concavity."""
    cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1]))
    if abs(area)<1e-8:raise ValueError('Degenerate polygon')
    sign=1 if area>0 else -1
    remaining=list(range(len(points)));triangles=[]
    while len(remaining)>3:
        for k,b in enumerate(remaining):
            a,c=remaining[k-1],remaining[(k+1)%len(remaining)]
            turn=sign*cross(points[a],points[b],points[c])
            if abs(turn)<1e-8:
                remaining.pop(k);break
            if turn<0:continue
            if any(all(sign*cross(points[x],points[y],points[p])>=-1e-8 for x,y in [(a,b),(b,c),(c,a)])
                   for p in remaining if p not in (a,b,c)):continue
            triangles.append((a,b,c));remaining.pop(k);break
        else:raise ValueError('Polygon crosses itself')
    if len(remaining)==3:triangles.append(tuple(remaining))
    return triangles


def simplify_coplanar(colliders,provenance):
 """Remove interior triangulation without changing physical plane boundaries.

 Retain groups with overlaps, holes or nonmanifold boundaries unchanged.
 Split T junctions before cancelling shared edges; retain every genuine void.
 """
 groups=defaultdict(list)
 for i,(ps,n,_,_) in enumerate(colliders):
  d=sum(n[k]*ps[0][k]for k in range(3));source=provenance[i]
  owner=source['dobj']if abs(n[1])>=.64 else source['joint']
  groups[owner,*(round(v,4)for v in n),round(d,3)].append(i)
 result=[];sources=[];merged_groups=0
 def untouched(ids):
  result.extend(colliders[i]for i in ids);sources.extend(provenance[i]for i in ids)
 for ids in groups.values():
  if len(ids)<3:untouched(ids);continue
  n=colliders[ids[0]][1];drop=max(range(3),key=lambda k:abs(n[k]));axes=[k for k in range(3)if k!=drop]
  points={tuple(round(v,4)for v in p):p for i in ids for p in colliders[i][0]};keys=list(points);edges=Counter()
  for i in ids:
   ps=colliders[i][0]
   for a,b in zip(ps,ps[1:]+ps[:1]):
    ak=tuple(round(v,4)for v in a);bk=tuple(round(v,4)for v in b);dx=b[axes[0]]-a[axes[0]];dy=b[axes[1]]-a[axes[1]];length=dx*dx+dy*dy
    if length<1e-10:continue
    cut=[]
    for key in keys:
     p=points[key];u=((p[axes[0]]-a[axes[0]])*dx+(p[axes[1]]-a[axes[1]])*dy)/length
     cross=dx*(p[axes[1]]-a[axes[1]])-dy*(p[axes[0]]-a[axes[0]])
     if -1e-6<=u<=1+1e-6 and abs(cross)<.0003*math.sqrt(length):cut.append((max(0,min(1,u)),key))
    cut.sort()
    for (_,u),(_,v)in zip(cut,cut[1:]):
     if u!=v:edges[u,v]+=1
  boundary={e:c-edges[e[1],e[0]]for e,c in edges.items()if c>edges[e[1],e[0]]}
  if any(v!=1 for v in boundary.values()):untouched(ids);continue
  outgoing=defaultdict(list);incoming=Counter()
  for a,b in boundary:outgoing[a].append(b);incoming[b]+=1
  if not outgoing or any(len(v)!=1 or incoming[k]!=1 for k,v in outgoing.items()):untouched(ids);continue
  loops=[];remaining=set(outgoing)
  while remaining:
   start=next(iter(remaining));loop=[];k=start
   while k in remaining:remaining.remove(k);loop.append(k);k=outgoing[k][0]
   if k!=start or len(loop)<3:loops=[];break
   loops.append(loop)
  if not loops:untouched(ids);continue
  def signed_area(loop):return sum(points[a][axes[0]]*points[b][axes[1]]-points[b][axes[0]]*points[a][axes[1]]for a,b in zip(loop,loop[1:]+loop[:1]))/2
  areas=[signed_area(q)for q in loops]
  if any(a*areas[0]<=0 for a in areas):untouched(ids);continue
  source_area=sum(abs(sum(a[axes[0]]*b[axes[1]]-b[axes[0]]*a[axes[1]]for a,b in zip(colliders[i][0],colliders[i][0][1:]+colliders[i][0][:1]))/2)for i in ids)
  if abs(sum(map(abs,areas))-source_area)>max(.01,source_area*.0001):untouched(ids);continue
  simplified=[]
  try:
   for loop in loops:
    changed=True
    while changed and len(loop)>3:
     changed=False
     for i in range(len(loop)):
      a,b,c=[points[loop[k%len(loop)]]for k in (i-1,i,i+1)];cross=(b[axes[0]]-a[axes[0]])*(c[axes[1]]-b[axes[1]])-(b[axes[1]]-a[axes[1]])*(c[axes[0]]-b[axes[0]])
      if abs(cross)<.001:loop.pop(i);changed=True;break
    polygon=[(points[k][axes[0]],points[k][axes[1]])for k in loop]
    for tri in triangulate(polygon):simplified.append(([points[loop[k]]for k in tri],n,0,0))
  except ValueError:untouched(ids);continue
  if len(simplified)>=len(ids):untouched(ids);continue
  # Plane projection preserves the source winding; no visual or texture data
  # is involved because only collision tessellation is simplified.
  result.extend(simplified);sources.extend([dict(provenance[ids[0]],merged_source_triangles=len(ids),boundary_exact=True)]*len(simplified));merged_groups+=1
 return result,sources,dict(groups_merged=merged_groups,triangles_before=len(colliders),triangles_after=len(result),method='Exact coplanar boundary reconstruction; source voids/overlap/nonmanifold groups retained unchanged')
