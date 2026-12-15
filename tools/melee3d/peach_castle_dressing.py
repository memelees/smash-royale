"""Shoreline dressing for the Castle garden island: boulders and tree groves.

Boulders are low faceted hulls with the castle's own rock textures, settled
into the bank and the shallows at headlands and beside the path landings.
They are ordinary rendered faces and the same triangles are solid collision.
Trees are extra instances of the garden's original vertical-billboard
joints (same DObj, material and texture), placed on dry, gentle ground; like
the original trees they are visual only and never become invisible walls.
"""
import collections, math
from peach_castle_source import normal
from peach_castle_shoreline import WATER, smoothstep

ROCK, MOSS = 'GrdCastleCastrk2_CMPR_image', 'GrdCastleCastrk1_CMPR_image'
SUN = (-.55, .74, .38)          # Matches the source lawn's baked light side.


def hashed(*values):
    """Stable [0,1) value independent of Python's hash seed."""
    h = 2166136261
    for v in values:
        for byte in repr(v).encode():
            h = ((h ^ byte)*16777619) & 0xffffffff
    h ^= h >> 15; h = (h*2246822519) & 0xffffffff; h ^= h >> 13
    return h/2**32


class Ground:
    """Height of the highest walkable rendered floor at (x, z)."""
    def __init__(self, triangles):
        self.cells = collections.defaultdict(list)
        for t in triangles:
            n = tuple(-v for v in t['normal'])
            if n[1] < .3: continue
            ps = t['points']
            for gx in range(math.floor(min(p[0] for p in ps)/32), math.floor(max(p[0] for p in ps)/32)+1):
                for gz in range(math.floor(min(p[2] for p in ps)/32), math.floor(max(p[2] for p in ps)/32)+1):
                    self.cells[gx, gz].append(ps)
    def __call__(self, x, z):
        best = None
        for a, b, c in self.cells.get((math.floor(x/32), math.floor(z/32)), ()):
            d = (b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
            if abs(d) < 1e-9: continue
            l1 = ((b[2]-c[2])*(x-c[0])+(c[0]-b[0])*(z-c[2]))/d; l2 = ((c[2]-a[2])*(x-c[0])+(a[0]-c[0])*(z-c[2]))/d; l3 = 1-l1-l2
            if min(l1, l2, l3) < -1e-6: continue
            y = l1*a[1]+l2*b[1]+l3*c[1]
            if best is None or y > best: best = y
        return best
    def slope(self, x, z, r=6.):
        hs = [self(x+dx, z+dz) for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r))]
        if any(h is None for h in hs): return None
        return math.hypot(hs[0]-hs[1], hs[2]-hs[3])/(2*r)


def hull(points):
    """Convex hull facets of a small point set in general position."""
    faces = []
    for i in range(len(points)):
        for j in range(i+1, len(points)):
            for k in range(j+1, len(points)):
                a, b, c = points[i], points[j], points[k]
                u = [b[m]-a[m] for m in range(3)]; v = [c[m]-a[m] for m in range(3)]
                n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                if math.sqrt(sum(x*x for x in n)) < 1e-6: continue
                side = [sum(n[m]*(p[m]-a[m]) for m in range(3)) for q, p in enumerate(points) if q not in (i, j, k)]
                if all(s <= 1e-7 for s in side): faces.append((i, j, k))
                elif all(s >= -1e-7 for s in side): faces.append((i, k, j))
    return faces


def boulder(seed, centre, radius, height, yaw, count=15):
    """Jittered, slightly flattened ellipsoid hull; outward-wound facets."""
    pts = []
    for i in range(count):
        y = 1-2*(i+.5)/count; ring = math.sqrt(max(0., 1-y*y)); a = i*2.399963+hashed(seed, i, 'a')*.6
        r = .78+.3*hashed(seed, i, 'r'); stretch = 1+.35*hashed(seed, 'x')
        x, z = math.cos(a)*ring*r*stretch, math.sin(a)*ring*r
        yy = y*r
        if yy < -.35: yy = -.35-.1*hashed(seed, i, 'b')
        if yy > .55: yy = .55+.2*(yy-.55)          # Weathered, flatter crown.
        c, s = math.cos(yaw), math.sin(yaw)
        pts.append((centre[0]+radius*(x*c-z*s), centre[1]+height*yy, centre[2]+radius*(x*s+z*c)))
    return pts, hull(pts)


def rock_faces(seed, centre, radius, height, yaw, moss, cut):
    """Rendered/physical facets above the buried or deep-water base."""
    pts, faces = boulder(seed, centre, radius, height, yaw)
    sun = [v/math.sqrt(sum(s*s for s in SUN)) for v in SUN]; result = []
    for f, ids in enumerate(faces):
        ps = [pts[i] for i in ids]
        if max(p[1] for p in ps) < cut: continue
        u = [ps[1][m]-ps[0][m] for m in range(3)]; v = [ps[2][m]-ps[0][m] for m in range(3)]
        n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); length = math.sqrt(sum(x*x for x in n)); n = tuple(x/length for x in n)
        axis = max(range(3), key=lambda m: abs(n[m]))
        uv = [((p[2] if axis == 0 else p[0])/22., (p[2] if axis == 1 else p[1])/22.) for p in ps]
        light = .56+.44*max(0., sum(n[m]*sun[m] for m in range(3)))
        tone = (.9+.18*hashed(seed, f))*light
        cy = sum(p[1] for p in ps)/3; wet = .62+.38*smoothstep(WATER-1, WATER+2.5, cy)
        base = (176, 196, 150) if moss else (214, 204, 188)
        colour = tuple(max(0., min(255., c*tone*wet)) for c in base)+(255,)
        result.append(dict(points=ps, uv=uv, colour=colour, normal=n))
    return result


def coast_point(coast, s):
    """Interpolated coast rib (lip point, outward direction) at arc length s."""
    for a, b in zip(coast, coast[1:]):
        if a['s'] <= s <= b['s']:
            f = (s-a['s'])/max(1e-9, b['s']-a['s'])
            lip = [a['rings'][6][0][k]+(b['rings'][6][0][k]-a['rings'][6][0][k])*f for k in range(3)]
            d = [a['d'][k]+(b['d'][k]-a['d'][k])*f for k in range(2)]; length = math.hypot(*d)
            return lip, (d[0]/length, d[1]/length), a['w']+(b['w']-a['w'])*f, a['lip']+(b['lip']-a['lip'])*f
    raise ValueError('Coast parameter outside the Castle shoreline')


# (anchor, coast offset, outward offset in radii, lateral offset, radius, height ratio, mossy)
ROCKS = (
    ('sw', 18, .25, 0, 16, .72, False), ('sw', -6, .95, 6, 8, .8, False), ('sw', 44, .75, -4, 9, .7, False), ('sw', 30, -1.6, 0, 7, .85, True),
    ('sw', 66, .3, 0, 12, .8, False), ('sw', 86, .85, 0, 7, .75, False), ('sw', 212, .45, 0, 10, .7, False),
    ('path', -58, .25, 0, 7, .8, False), ('path', -47, 1., 0, 4.5, .8, False), ('path', 62, .3, 0, 8, .75, False), ('path', 76, -1.1, 0, 5, .9, True),
    ('path', 150, .35, 0, 13, .75, False), ('path', 168, 1.05, 0, 6, .8, False), ('se', -110, .4, 0, 9, .75, False),
    ('se', -14, .3, 0, 15, .72, False), ('se', 12, .95, 0, 8, .8, False), ('se', -34, .85, 0, 6, .75, False), ('se', -2, -1.6, 0, 7, .85, True),
    ('se', 60, .45, 0, 10, .75, False), ('nw', 74, .5, 0, 6, .8, False), ('ne', -74, .5, 0, 6, .8, False))
# World (x, z), original tree species image, scale.
TREES = (
    (-455, 300, 'Gdntr1', 1.1), (-478, 332, 'Gdntr4', 1.), (-455, 395, 'Gdntr1', 1.15), (-482, 378, 'Gdntr3', 1.), (-428, 418, 'Gdntr2', 1.05),
    (-300, 300, 'Gdntr2', 1.1), (-368, 346, 'Gdntr1', .95), (-252, 405, 'Gdntr1', 1.), (-186, 396, 'Gdntr4', .95), (-92, 360, 'Gdntr2', 1.),
    (96, 366, 'Gdntr4', 1.05), (150, 396, 'Gdntr1', 1.1), (200, 394, 'Gdntr3', .95), (236, 340, 'Gdntr2', 1.1), (330, 402, 'Gdntr1', 1.),
    (366, 386, 'Gdntr2', 1.05), (456, 396, 'Gdntr1', 1.15), (472, 370, 'Gdntr4', 1.), (462, 320, 'Gdntr2', 1.05), (452, 290, 'Gdntr3', .9),
    (-200, 300, 'Gdntr1', 1.), (110, 312, 'Gdntr2', 1.), (300, 300, 'Gdntr1', .95), (-150, 320, 'Gdntr3', .9))


def dress(rows, result):
    coast = result['coast']; additions = result['additions']; land = result['land']; report = result['report']
    templates = {name: next(t for t in rows if t['group'] == 3 and name in t['symbols']) for name in (ROCK, MOSS)}
    path = [i for i, r in enumerate(coast) if 'GrdCastleGdngrs2_CMPR_image' in result['chain'][r['edge']][2]['symbols'] and r['base'][2] > 370]
    anchors = dict(sw=report['corners'][0], se=report['corners'][1], nw=report['moat_junctions'][0], ne=report['moat_junctions'][1],
                   path=coast[path[len(path)//2]]['s'])
    floors = [t for t in rows if t['group'] == 3 and not any(k in s for s in t['symbols'] for k in ('Gdntr', 'Sky', 'Water'))]
    ground = Ground([*floors, *land]); counts = collections.Counter(); placed = []
    for index, (anchor, ds, out, lateral, radius, ratio, moss) in enumerate(ROCKS):
        lip, d, w, lip_height = coast_point(coast, anchors[anchor]+ds); tangent = (-d[1], d[0])
        x = lip[0]+d[0]*out*radius+tangent[0]*lateral; z = lip[2]+d[1]*out*radius+tangent[1]*lateral
        height = radius*ratio; g = ground(x, z)
        if out < -.3 and g is not None: y, cut = g+.08*height, g-.3*height
        else: y, cut = max(WATER, g or WATER)+.1*height, WATER-.5*height
        material = MOSS if moss else ROCK; src = templates[material]; placed.append((x, y, z, radius))
        for f in rock_faces(index, (x, y, z), radius, height, hashed(index, 'yaw')*math.tau, moss, cut):
            vs = [[*p, *uv, *f['colour']] for p, uv in zip(f['points'], f['uv'])]
            n = normal([v[:3] for v in vs])
            if n is None: continue
            if sum(n[k]*f['normal'][k] for k in range(3)) > 0: vs.reverse(); n = tuple(-v for v in n)
            t = dict(vertices=vs, points=[v[:3] for v in vs], normal=n, group=src['group'], joint=src['joint'], dobj=src['dobj'],
                     material=src['material'], symbols=src['symbols'], feature='coast-boulder', extension_solid=True)
            additions.setdefault(t['dobj'], []).append(t); land.append(t); counts['coast-boulder'] += 1
    # Tree groves: original garden billboards re-instanced on dry gentle ground,
    # clear of paths, boulders and each other.
    trees = collections.defaultdict(list)
    for t in rows:
        for name in ('Gdntr1', 'Gdntr2', 'Gdntr3', 'Gdntr4'):
            if any(name in s for s in t['symbols']): trees[name].append(t)
    species = {}
    for name, ts in trees.items():
        joints = collections.defaultdict(list)
        for t in ts: joints[t['joint']].append(t)
        joint, quad = min(joints.items(), key=lambda item: item[0])
        width = max(p[0] for t in quad for p in t['points'])-min(p[0] for t in quad for p in t['points'])
        species[name] = dict(joint=joint, width=width, base=min(p[1] for t in quad for p in t['points']))
    paths = [[sum(p[k] for p in t['points'])/3 for k in (0, 2)] for t in [*rows, *land]
             if t['group'] == 3 and 'GrdCastleGdngrs2_CMPR_image' in t['symbols']]
    billboards, rejected = [], []
    for x, z, name, scale in TREES:
        g = ground(x, z); slope = ground.slope(x, z); spec = species[name]; half = spec['width']*scale/2
        reasons = [r for r, bad in (('water', g is None or g < WATER+2.5), ('steep', slope is None or slope > .4),
                   ('path', any(math.hypot(x-px, z-pz) < 20 for px, pz in paths)),
                   ('rock', any(math.hypot(x-rx, z-rz) < rr+6 for rx, ry, rz, rr in placed)),
                   ('crowded', any(math.hypot(x-b['world'][0], z-b['world'][2]) < 16 for b in billboards))) if bad]
        if reasons: rejected.append(dict(at=[x, z], species=name, reasons=reasons)); continue
        low = min(h for h in (ground(x+dx*half*.6, z+dz*half*.6) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))) if h is not None)
        billboards.append(dict(template=spec['joint'], world=[x, min(g, low)-.8, z], scale=scale, species=name))
    if len(billboards) < len(TREES)//2: raise ValueError('Castle shoreline tree placement failed')
    report['dressing'] = dict(rocks=len(ROCKS), rock_faces=counts['coast-boulder'], trees=len(billboards), rejected_trees=rejected,
                              rock_materials=[ROCK, MOSS], tree_policy='Original vertical-billboard garden trees, shared DObjs; non-solid like the source trees')
    report['counts'].update(counts)
    result['billboards'] = billboards
    return result
