"""Grand side stairs from the gardens to the life-size Castle roof.

One stone stair rises beside each wing-end wall of the scaled castle. A
causeway leaves the garden lawn over the moat, a straight ramp climbs along
the wall and a top landing laps onto the roof's own hip slope at its exact
height, so a fighter walks garden -> stair -> roof without a ledge. Every face
is ordinary rendered geometry with the castle's existing paving stone and
brick materials, their measured texel density and orientation, and the
castle's own baked shade for each facing. The same triangles are solid
collision; the walking surfaces therefore feed the navigation graph directly.
The original garden fence is clipped back only where a causeway crosses it.
"""
import collections, math
from peach_castle_source import normal
from sunshine_navigation import height

# The walk tucks half a unit into the wing-end wall: fighters' feet are
# points, so even a one-unit slot beside the wall would be a hole.
WALL_X, X_IN, X_OUT = 240., 239.5, 284.     # wing-end wall, stair mass (walk + parapet)
PARAPET, PARAPET_H = 3., 10.               # waist-high balustrade over the moat
Z_TOP0, Z_TOP1, Z_BOT = -128.5, -96., 98.  # north face (clear of the tower eave), ramp top, ramp foot
ROOF_X = 236.                              # top landing laps onto the hip roof here
FOOT_Y, BASE_Y = 20., -12.
LIFT = 0.                                  # shared render/collision boundary: no artificial step
STONE = 'GrdCastleClm2_CMPR_image'
BRICK = 'GrdCastleWall1_CMPR_image'
BAND = 'GrdCastleWall2b_CMPR_image'         # the facade's carved base course
FENCE = 'GrdCastleGdnrail1_CMPR_image'
PAVING_SCALE = 1.                          # flagstones at the castle's own (scaled) floor tile
SKIP = ('Sky', 'Water', 'Mtwtr', 'Gdntr', 'Gdnfrw', 'Gdnrail', 'Pole', 'Wmk', 'stain')


def physical(t): return tuple(-v for v in t['normal'])
def unit(v): s = math.sqrt(sum(x*x for x in v)); return tuple(x/s for x in v)
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def dot(a, b): return sum(x*y for x, y in zip(a, b))


def top_height(tris, x, z):
    best = None
    for t in tris:
        h = height([tuple(p) for p in reversed(t['points'])], physical(t), x, z)
        if h is not None and (best is None or h > best): best = h
    return best


def garden_floors(rows, land, castle, water=7.25):
    """Dry solid lawn/bank floors near either stair (same filters as collision)."""
    return [t for t in [*rows, *land] if t['group'] == 3 and t['joint'] not in castle and physical(t)[1] >= .64
            and not any(k in ' '.join(t['symbols']) for k in SKIP) and max(p[1] for p in t['points']) > water+.06
            and any(X_IN-12 <= abs(p[0]) <= X_OUT+12 for p in t['points']) and max(p[2] for p in t['points']) > Z_BOT-10]


def crossings(tris, axis, value, low, high):
    """Exact source triangle-edge breaks along a lawn boundary line."""
    other = 2 if axis == 0 else 0; result = {low, high}
    for t in tris:
        ps = t['points']
        for a, b in zip(ps, ps[1:]+ps[:1]):
            da, db = a[axis]-value, b[axis]-value
            if abs(da) < 1e-7 and low < a[other] < high: result.add(a[other])
            if da*db < 0:
                q = a[other]+(b[other]-a[other])*da/(da-db)
                if low < q < high: result.add(q)
    ordered = sorted(result); out = []
    for q in ordered:
        if not out or q-out[-1] > 1e-5: out.append(q)
    return out


def area(t):
    p, q, s = t['points']; return math.sqrt(sum(c*c for c in cross([q[k]-p[k] for k in range(3)], [s[k]-p[k] for k in range(3)])))/2


def floor(t): return abs(physical(t)[1]) > .9
def upright(t): return abs(physical(t)[1]) < .1


def donor(rows, symbol, castle, select):
    """The castle's single-texture DObj/material of this texture covering most such faces."""
    areas = collections.Counter()
    for t in rows:
        if t['joint'] in castle and t['symbols'] == [symbol] and len(t['vertices'][0]) < 11 and select(t): areas[t['dobj'], t['material']] += area(t)
    if not areas: raise ValueError('Missing Castle stair material '+symbol)
    (dobj, material), _ = areas.most_common(1)[0]
    return next(t for t in rows if t['dobj'] == dobj and t['material'] == material)


def tangent(n):
    """In-plane (u, v) axes: horizontal along a wall and down it, or across/along a floor."""
    if abs(n[1]) > .7: eu = unit(tuple((1. if k == 0 else 0.)-n[0]*n[k] for k in range(3)))
    else: eu = unit((-n[2], 0., n[0]))
    return eu, cross(n, eu)


def repeat(r, material):
    tex = r.u32(material+8); return max(1, r.data[tex+0x3C]), max(1, r.data[tex+0x3D])


def tile(r, rows, castle, select):
    """World size (u, v) of one texture tile on the largest selected castle face."""
    best = None
    for t in rows:
        if t['joint'] not in castle or not select(t): continue
        eu, ev = tangent(unit(physical(t))); p, q, s = t['vertices']
        a = [(dot(v[:3], eu), dot(v[:3], ev)) for v in (p, q, s)]
        d1, d2 = (a[1][0]-a[0][0], a[1][1]-a[0][1]), (a[2][0]-a[0][0], a[2][1]-a[0][1]); det = d1[0]*d2[1]-d2[0]*d1[1]
        if abs(det) < 1.: continue
        m = [[((q[k]-p[k])*d2[1]-(s[k]-p[k])*d1[1])/det, ((s[k]-p[k])*d1[0]-(q[k]-p[k])*d2[0])/det] for k in (3, 4)]
        if best is None or abs(det) > best[0]: best = (abs(det), m, t['material'])
    if best is None: return None
    _, m, material = best; ru, rv = repeat(r, material)
    return 1/(math.hypot(*m[0])*ru), 1/(math.hypot(*m[1])*rv)


def facing(n): k = max(range(3), key=lambda i: abs(n[i])); return 2*k+(n[k] < 0)


def affine(t):
    """Exact in-plane (u, v) = M a + c of a source face, or None if degenerate."""
    eu, ev = tangent(unit(physical(t))); p, q, s = t['vertices']
    a = [(dot(v[:3], eu), dot(v[:3], ev)) for v in (p, q, s)]
    d1, d2 = (a[1][0]-a[0][0], a[1][1]-a[0][1]), (a[2][0]-a[0][0], a[2][1]-a[0][1]); det = d1[0]*d2[1]-d2[0]*d1[1]
    if abs(det) < 1.: return None
    m = [[((q[k]-p[k])*d2[1]-(s[k]-p[k])*d1[1])/det, ((s[k]-p[k])*d1[0]-(q[k]-p[k])*d2[0])/det] for k in (3, 4)]
    return m, [p[3+k]-m[k][0]*a[0][0]-m[k][1]*a[0][1] for k in range(2)], abs(det)


def texel(r, template, size):
    """UV per in-plane world unit for this material at the given tile size."""
    ru, rv = repeat(r, template['material']); return 1/(size[0]*ru), 1/(size[1]*rv)


def shades(rows, template, castle, own=True):
    """Mean baked vertex colour per facing of the castle's faces of this
    material (own) or of every material with this texture."""
    def table(keep):
        axes = {k: [] for k in range(6)}
        for t in rows:
            if t['joint'] not in castle or not keep(t): continue
            n = unit(physical(t)); k = max(range(3), key=lambda i: abs(n[i]))
            if abs(n[k]) > .9: axes[2*k+(n[k] < 0)].extend(v[5:8] for v in t['vertices'])
        return axes
    mine, wide = table(lambda t: t['material'] == template['material']), table(lambda t: t['symbols'] == template['symbols'])
    allc = [c for cs in wide.values() for c in cs]
    mean = lambda cs: tuple(sum(c[i] for c in cs)/len(cs) for i in range(3))
    return {k: mean(mine[k]) if own and len(mine[k]) >= 6 else mean(wide[k]) if wide[k] else mean(allc) for k in range(6)}


def shade(table, outward):
    n = unit(outward); w = [max(0., n[k//2]*(1 if k % 2 == 0 else -1))**2 for k in range(6)]; s = sum(w)
    return tuple(round(sum(w[k]*table[k][i] for k in range(6))/s, 1) for i in range(3))+(255,)


def clip(vs, k, c, below):
    """Sutherland-Hodgman: keep the part of a polygon with v[k] <= c (or >= c)."""
    out = []
    for p, q in zip(vs[-1:]+vs[:-1], vs):
        dp, dq = (c-p[k], c-q[k]) if below else (p[k]-c, q[k]-c)
        if (dp >= 0) != (dq >= 0): t = dp/(dp-dq); out.append([a+(b-a)*t for a, b in zip(p, q)])
        if dq >= 0: out.append(list(q))
    return out


def outside(vs, box):
    """A polygon minus an XZ box, as up to four convex pieces (x<=lo, x>=hi, and the band in z)."""
    lo, hi, z0, z1 = box; band = clip(clip(vs, 0, lo, False), 0, hi, True)
    return [clip(vs, 0, lo, True), clip(vs, 0, hi, False), clip(band, 2, z0, True), clip(band, 2, z1, False)]


def carve(rows, additions, castle, boxes, replaced=(), roof_boxes=()):
    """Every garden DObj crossing a stair footprint, rebuilt without the part
    under it: lawn, banks, flower decals and the fence end at the stair walls,
    so no second floor (or a decal) hides beneath the walk. Returns the full
    rebuilt row list per DObj (source rows and shoreline additions; a DObj
    already rebuilt elsewhere is carried entirely by its additions)."""
    def masks(t):
        if t['group'] != 3 or any(k in s for s in t['symbols'] for k in ('Water', 'Sky')): return ()
        if t['joint'] in castle:
            return roof_boxes if physical(t)[1] >= .64 and any('Roof' in s for s in t['symbols']) else ()
        return boxes
    def under(t): return any(max(p[0] for p in t['points']) > b[0] and min(p[0] for p in t['points']) < b[1]
                             and max(p[2] for p in t['points']) > b[2] and min(p[2] for p in t['points']) < b[3] for b in masks(t))
    dobjs = {t['dobj'] for t in rows if under(t)} | {d for d, ts in additions.items() if any(under(t) for t in ts)}
    out, counts = {}, collections.Counter()
    for d in sorted(dobjs):
        source = ([] if d in replaced else [dict(t, shore=False) for t in rows if t['dobj'] == d])+[dict(t, shore=d not in replaced or t.get('feature', '').startswith('coast')) for t in additions.get(d, [])]
        kept = []
        for t in source:
            if not under(t): kept.append(t); continue
            pieces = [t['vertices']]
            for b in masks(t): pieces = [q for p in pieces for q in outside(p, b) if len(q) >= 3]
            counts[t['symbols'][0] if t['symbols'] else '?'] += 1
            for poly in pieces:
                for ids in [(0, i, i+1) for i in range(1, len(poly)-1)]:
                    vs = [poly[i] for i in ids]; n = normal([v[:3] for v in vs])
                    if n is not None: kept.append(dict(t, vertices=vs, points=[v[:3] for v in vs], normal=n))
        out[d] = kept
    return out, dict(counts)


def stairs(a, rows, land, castle, additions, replaced=()):
    """Faces for the new render joint, rebuilt garden DObjs (dobj -> rows) and a report."""
    from sunshine_scene import Reader
    r = Reader(a.payload)
    stone, brick = donor(rows, STONE, castle, floor), donor(rows, BRICK, castle, upright)
    # Brick courses match the adjacent wing-end wall; the paving uses the
    # stone material's own (life-size) floor tile.
    wing = tile(r, rows, castle, lambda t: t['symbols'] == [BRICK] and abs(physical(t)[0]) > .95 and all(WALL_X-5 < abs(p[0]) < WALL_X+5 for p in t['points']))
    pave = tile(r, rows, castle, lambda t: t['material'] == stone['material'] and floor(t))
    if wing is None or pave is None: raise ValueError('Missing Castle stair texel donors')
    side = tile(r, rows, castle, lambda t: t['material'] == stone['material'] and upright(t)) or pave
    sizes = dict(brick=wing, paving=tuple(v*PAVING_SCALE for v in pave), stone=tuple(v*PAVING_SCALE for v in side))
    maps = {k: texel(r, brick if k == 'brick' else stone, v) for k, v in sizes.items()}
    # The facade's carved base course continues across the stair walls at
    # its own height, with its exact source mapping for each facing.
    band = donor(rows, BAND, castle, upright)
    course = [p[1] for t in rows if t['joint'] in castle and t['symbols'] == [BAND] and all(WALL_X-5 < abs(p[0]) < WALL_X+5 for p in t['points']) for p in t['points']]
    if not course: raise ValueError('Missing Castle wing-wall base course')
    band_lo, band_hi = min(course), max(course); courses = {}
    for t in rows:
        if t['joint'] in castle and t['material'] == band['material'] and upright(t) and (fit := affine(t)):
            k = facing(unit(physical(t)))
            if k not in courses or fit[2] > courses[k][2]: courses[k] = fit
    # Brick walls take the facade's shade per facing (they stand beside it).
    tone = {STONE: shades(rows, stone, castle), BRICK: shades(rows, brick, castle, own=False), BAND: shades(rows, band, castle)}
    roof = [t for t in rows if t['joint'] in castle and physical(t)[1] >= .65 and any(abs(abs(p[0])-ROOF_X) < 30 for p in t['points'])]
    garden = garden_floors(rows, land, castle)
    faces, cuts, roof_cuts, report = [], [], [], dict(materials=dict(paving=hex(stone['material']), brick=hex(brick['material']), course=hex(band['material'])),
                                       tile_sizes={k: [round(c, 2) for c in v] for k, v in sizes.items()}, course=[round(band_lo, 2), round(band_hi, 2)])
    def face(template, kind, ps, hint, feature):
        n = normal(ps[:3]) or unit(hint)
        n = n if dot(n, hint) > 0 else tuple(-v for v in n)
        eu, ev = tangent(n); colour = shade(tone[template['symbols'][0]], n)
        if kind == 'band':
            m, c, _ = courses[facing(n)]
            def vertex(p): a = (dot(p, eu), dot(p, ev)); return [*p, m[0][0]*a[0]+m[0][1]*a[1]+c[0], m[1][0]*a[0]+m[1][1]*a[1]+c[1], *colour]
        else:
            g = maps[kind]
            def vertex(p): return [*p, dot(p, eu)*g[0], dot(p, ev)*g[1], *colour]
        for ids in [(0, i, i+1) for i in range(1, len(ps)-1)]:
            vs = [vertex(ps[i]) for i in ids]; s = normal([v[:3] for v in vs])
            if s is None: continue
            # Source GX winding: the stored normal faces away from the viewer.
            if dot(s, n) > 0: vs.reverse(); s = tuple(-v for v in s)
            faces.append(dict(vertices=vs, points=[v[:3] for v in vs], normal=s, group=3, joint=-1, dobj=template['dobj'],
                              material=template['material'], symbols=template['symbols'], feature=feature, extension_solid=True))
    def wall(ps, hint):
        """Brick wall polygon, with the base course wherever it crosses the band's height."""
        n = unit(hint); course = facing(n) in courses
        parts = [(clip(ps, 1, band_lo, True), brick, 'brick'), (clip(clip(ps, 1, band_lo, False), 1, band_hi, True), band, 'band'), (clip(ps, 1, band_hi, False), brick, 'brick')] if course else [(ps, brick, 'brick')]
        for poly, template, kind in parts:
            if len(poly) >= 3: face(template, kind, [tuple(p) for p in poly], hint, 'castle-stair-course' if kind == 'band' else 'castle-stair-wall')
    xi, xp, xo, zt = X_IN, X_OUT-PARAPET, X_OUT, Z_TOP0+PARAPET
    for side in (1, -1):
        P = lambda x, y, z: (x*side, y, z)
        lawn = lambda x, z: top_height(garden, x*side, z)
        tops = [top_height(roof, ROOF_X*side, z) for z in (zt, (zt+Z_TOP1)/2, Z_TOP1)]
        if None in tops or max(tops)-min(tops) > .05: raise ValueError('Castle stair top landing is not on a level roof line')
        y_top = tops[1]
        z_g = next((z for z in range(int(Z_BOT)+12, 300, 2) if all((lawn(x, z) or -99) > 16.5 for x in (xi, (xi+xo)/2, xo))), None)
        if z_g is None: raise ValueError('No Castle garden lawn beside the stair causeway')
        z_g += 6.; boundary = crossings(garden, 2, z_g, min(xi*side, xp*side), max(xi*side, xp*side))
        xs = sorted({xi, xp, *(q*side for q in boundary)}); hs = [lawn(x, z_g) for x in xs+[xo]]
        if None in hs: raise ValueError('Castle stair causeway does not meet the lawn')
        hs = [h+LIFT for h in hs]
        up, toward, away = (0., 1., 0.), (-side, 0., 0.), (side, 0., 0.)
        # Walking surfaces: top landing lapping the roof, ramp, causeway onto the lawn.
        face(stone, 'paving', [P(ROOF_X, y_top, zt), P(xp, y_top, zt), P(xp, y_top, Z_TOP1), P(ROOF_X, y_top, Z_TOP1)], up, 'castle-stair-landing')
        face(stone, 'paving', [P(xi, y_top, Z_TOP1), P(xp, y_top, Z_TOP1), P(xp, FOOT_Y, Z_BOT), P(xi, FOOT_Y, Z_BOT)], up, 'castle-stair-ramp')
        # The replaced footprint has one graded surface. Its front seam uses
        # every source lawn break (not six interpolated heights), and its
        # inner side blends onto the actual bank, without a vertical kerb.
        # Over the moat the low inner lip stays at water level; a24-unit
        # transition from the ramp foot keeps that crossfall walkable.
        n = max(1, math.ceil((z_g-Z_BOT)/8))
        edge = crossings(garden, 0, xi*side, Z_BOT, z_g)
        zs = sorted({*edge, *(Z_BOT+(z_g-Z_BOT)*j/n for j in range(n+1)), min(z_g,Z_BOT+24)})
        n = len(zs)-1; last = len(xs)-1
        bank_profile = [(z,lawn(xi,z)) for z in zs]
        bank_profile = [(z,h) for z,h in bank_profile if h is not None and h>7.31]
        def walk(k, z):
            grade = FOOT_Y+(hs[k]-FOOT_Y)*(z-Z_BOT)/(z_g-Z_BOT)
            inner_grade = FOOT_Y+(hs[0]-FOOT_Y)*(z-Z_BOT)/(z_g-Z_BOT)
            ground = lawn(xi,z); target = max(7.31, ground if ground is not None else 7.31)
            if ground is None or ground<7.31:
                # Start rising before the bank emerges from the moat. Taking
                # its first dry sample as a sudden step made a short steep
                # patch despite otherwise matching the lawn boundary.
                target = max(target,*(h-.5*abs(q-z) for q,h in bank_profile))
            u = min(1.,max(0.,(z-Z_BOT)/24)); blend = u*u*(3-2*u)
            return grade+(target-inner_grade)*blend*(xp-xs[k])/(xp-xi)
        H = [[walk(k, z) for z in zs] for k in range(len(xs))]
        for k in range(last):
            for j in range(n):
                face(stone, 'paving', [P(xs[k], H[k][j], zs[j]), P(xs[k+1], H[k+1][j], zs[j]), P(xs[k+1], H[k+1][j+1], zs[j+1]), P(xs[k], H[k][j+1], zs[j+1])], up, 'castle-stair-causeway')
        # Side parapet: inner face from the landing's inner corner, cap and
        # outer brick wall over the full run, down into the moat bed.
        run = [(Z_TOP0, y_top), (zt, y_top), (Z_TOP1, y_top), (Z_BOT, FOOT_Y)]+[(zs[j], H[last][j]) for j in range(1, n+1)]
        for (z0, y0), (z1, y1) in zip(run, run[1:]):
            if z0 >= zt: face(stone, 'stone', [P(xp, y0, z0), P(xp, y0+PARAPET_H, z0), P(xp, y1+PARAPET_H, z1), P(xp, y1, z1)], toward, 'castle-stair-parapet')
            face(stone, 'paving', [P(xp, y0+PARAPET_H, z0), P(xo, y0+PARAPET_H, z0), P(xo, y1+PARAPET_H, z1), P(xp, y1+PARAPET_H, z1)], up, 'castle-stair-parapet')
            wall([P(xo, y0+PARAPET_H, z0), P(xo, BASE_Y, z0), P(xo, BASE_Y, z1), P(xo, y1+PARAPET_H, z1)], away)
        face(stone, 'stone', [P(xp, H[last][n], z_g), P(xo, H[last][n], z_g), P(xo, H[last][n]+PARAPET_H, z_g), P(xp, H[last][n]+PARAPET_H, z_g)], (0., 0., 1.), 'castle-stair-parapet')
        # Inner brick face of the ramp and causeway (the wing wall shields the rest).
        inner = [(Z_TOP1, y_top), (Z_BOT, FOOT_Y)]+[(zs[j], H[0][j]) for j in range(1, n+1)]
        for (z0, y0), (z1, y1) in zip(inner, inner[1:]):
            # No retaining face lies between two matching dry floors. Even
            # below their shared seam, its top catches a native ECB while
            # walking downhill from the lawn onto the causeway.
            g0, g1 = lawn(xi,z0), lawn(xi,z1)
            buried = all(g is not None and abs(y-g)<1e-5 for g,y in ((g0,y0),(g1,y1)))
            if not buried:
                wall([P(xi, y0, z0), P(xi, y1, z1), P(xi, BASE_Y, z1), P(xi, BASE_Y, z0)], toward)
        # North parapet across the top landing and the stair's end wall.
        face(stone, 'stone', [P(ROOF_X, y_top, zt), P(xp, y_top, zt), P(xp, y_top+PARAPET_H, zt), P(ROOF_X, y_top+PARAPET_H, zt)], (0., 0., 1.), 'castle-stair-parapet')
        face(stone, 'paving', [P(ROOF_X, y_top+PARAPET_H, Z_TOP0), P(xp, y_top+PARAPET_H, Z_TOP0), P(xp, y_top+PARAPET_H, zt), P(ROOF_X, y_top+PARAPET_H, zt)], up, 'castle-stair-parapet')
        face(stone, 'stone', [P(ROOF_X, y_top-4, Z_TOP0), P(ROOF_X, y_top+PARAPET_H, Z_TOP0), P(ROOF_X, y_top+PARAPET_H, zt), P(ROOF_X, y_top-4, zt)], toward, 'castle-stair-parapet')
        wall([P(xi, y_top+PARAPET_H, Z_TOP0), P(xo, y_top+PARAPET_H, Z_TOP0), P(xo, BASE_Y, Z_TOP0), P(xi, BASE_Y, Z_TOP0)], (0., 0., -1.))
        face(stone, 'stone', [P(ROOF_X, y_top+PARAPET_H, Z_TOP0), P(xi, y_top+PARAPET_H, Z_TOP0), P(xi, y_top-4, Z_TOP0), P(ROOF_X, y_top-4, Z_TOP0)], (0., 0., -1.), 'castle-stair-parapet')
        # Fascia closing the thin wedge between the landing's south edge and the eave.
        face(stone, 'stone', [P(ROOF_X, y_top, Z_TOP1), P(xi, y_top, Z_TOP1), P(xi, y_top-4, Z_TOP1), P(ROOF_X, y_top-4, Z_TOP1)], (0., 0., 1.), 'castle-stair-parapet')
        lo, hi = sorted((xi*side, xo*side)); cuts.append((lo, hi, Z_TOP0, z_g))
        roof_cuts.append((*sorted((ROOF_X*side,xo*side)),Z_TOP0,Z_TOP1))
        grade = (y_top-FOOT_Y)/(Z_BOT-Z_TOP1)
        report['east' if side > 0 else 'west'] = dict(
            roof_landing=[round(ROOF_X*side, 2), round(y_top, 3), [zt, Z_TOP1]], ramp=dict(top=[round((xi+xp)/2*side, 1), round(y_top, 3), Z_TOP1], foot=[round((xi+xp)/2*side, 1), FOOT_Y, Z_BOT],
            grade=round(grade, 4), degrees=round(math.degrees(math.atan(grade)), 2), walk_width=xp-xi), causeway=dict(z=[Z_BOT, z_g], x_samples=[round(x*side,6) for x in xs+[xo]], lawn_heights=[round(h, 6) for h in hs], inner_side_blend=24.))
    replace, carved = carve(rows, additions, castle, cuts, replaced, roof_cuts)
    report.update(roof_footprints=roof_cuts, boundary_lift=LIFT, footprints=[[round(v, 2) for v in c] for c in cuts], carved=carved, rebuilt_dobjs=len(replace), faces=len(faces), features=dict(collections.Counter(t['feature'] for t in faces)))
    return faces, replace, report
