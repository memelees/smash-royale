"""Castle side-KO boundary: the solid footprint grown by the native recovery margin.

The generic overlay rule KOs a fighter 180 units outside the collision
bounding box. At life size that box's corners reach well past the playable
outline, towards the distant mountains, which are scenery without collision.
This boundary keeps the same 180-unit recovery margin, measured from the
convex outline of every solid face instead of its box: it lies inside the old
box everywhere (no new out-of-bounds space anywhere), and the native blast
check uses it in place of the box. Every backdrop mountain and the waterfall
must lie at least CLEARANCE beyond it, so no fighter can reach and fall
through them.
"""
import math, struct

MARGIN = 180.        # the native overlay's recovery margin beyond solid geometry
SIDES = 24           # inscribed polygon approximating the round margin
CLEARANCE = 150.     # minimum gap from the boundary to any backdrop mountain face
CAP = 20000.         # the blast test ignores region caps; keep the file format valid
# Mountains and the falling water. The waterfall's foam rings lie flat on the
# lake itself, where the ordinary water KO already applies.
SCENERY = ('GrdCastleMt1_', 'GrdCastleMt2_', 'GrdCastleMt3_', 'GrdCastleWaterfall')


def hull(points):
    """Counter-clockwise convex hull of (x, z) points (monotone chain)."""
    ps = sorted(set(points))
    def cross(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo, hi = [], []
    for p in ps:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(ps):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1]+hi[:-1]


def grow(poly, margin, sides=SIDES):
    """Convex outline at most `margin` (and at least margin*cos(pi/sides)) outside poly."""
    ring = [(margin*math.cos(math.tau*k/sides), margin*math.sin(math.tau*k/sides)) for k in range(sides)]
    return hull([(round(p[0]+d[0], 3), round(p[1]+d[1], 3)) for p in poly for d in ring])


def inside(poly, p):
    return all((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) >= 0 for a, b in zip(poly, poly[1:]+poly[:1]))


def distance(poly, p):
    """Signed distance to a convex polygon's boundary: negative inside."""
    best = 1e30
    for a, b in zip(poly, poly[1:]+poly[:1]):
        dx, dz = b[0]-a[0], b[1]-a[1]; t = max(0., min(1., ((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz)))
        best = min(best, math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dz))
    return -best if inside(poly, p) else best


def boundary(colliders, rows):
    """Blast outline, its OPR1 bytes and a report; raises if scenery is reachable."""
    solid = [(round(p[0], 3), round(p[2], 3)) for ps, n, _, _ in colliders for p in ps]
    outline = hull(solid); poly = grow(outline, MARGIN)
    if not 3 <= len(poly) <= 64: raise ValueError('Castle blast outline needs 3..64 points')
    lo = [min(p[k] for p in solid) for k in (0, 1)]; hi = [max(p[k] for p in solid) for k in (0, 1)]
    if not all(lo[k]-MARGIN-.01 <= p[k] <= hi[k]+MARGIN+.01 for p in poly for k in (0, 1)):
        raise ValueError('Castle blast outline leaves the native bounds margin')
    # Inner distance to a convex boundary is concave: its minimum over the
    # solid outline is reached at one of the outline's vertices.
    reach = min(-distance(poly, p) for p in outline)
    if reach < MARGIN*math.cos(math.pi/SIDES)-.01: raise ValueError('Castle blast outline cuts into the recovery margin')
    box = [(lo[0]-MARGIN, lo[1]-MARGIN), (hi[0]+MARGIN, lo[1]-MARGIN), (hi[0]+MARGIN, hi[1]+MARGIN), (lo[0]-MARGIN, hi[1]+MARGIN)]
    scenery = {}
    for t in rows:
        if t['group'] != 4 or not t['symbols'] or not t['symbols'][0].startswith(SCENERY): continue
        name = t['symbols'][0].replace('_image', ''); d = min(distance(poly, (p[0], p[2])) for p in t['points'])
        scenery[name] = min(scenery.get(name, 1e30), d)
    if not scenery or min(scenery.values()) < CLEARANCE: raise ValueError('Castle backdrop scenery within reach of the blast outline')
    data = struct.pack('<4s2I', b'OPR1', 1, 1)+struct.pack('<If', len(poly), CAP)+b''.join(struct.pack('<2f', *p) for p in poly)
    return poly, data, dict(margin=MARGIN, points=len(poly), outline_points=len(outline), recovery=[round(reach, 2), MARGIN],
                            scenery_clearance={k: round(v, 1) for k, v in sorted(scenery.items())},
                            previous_box_corner_reach=[round(distance(outline, c), 1) for c in box],
                            rule='Side KO outside this convex outline (any height); replaces the bounding box +180 test; bottom and water KO unchanged')
