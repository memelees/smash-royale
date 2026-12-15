"""Natural lakeshore for the Castle garden island, built from its own materials.

The exposed garden perimeter becomes an irregular, rounded coast: points where
the source lawn is high, coves where it dips toward the lake and broad rounded
headlands at the front corners. Every rib starts at a measured source boundary
vertex (exact position, UVs and vertex colour), rolls over a convex grass
shoulder and meets the water with the stage's own grass-over-rock moat-bank
texture, so the new edge reads like the original moat bank. The three paths
continue as ramps into the lake with their own extrapolated texture mapping.
Rendered bank faces and physical bank faces are the same triangles; the
compiler clips dry floors above the water. No water, sky, waterfall, sea or
cloud geometry is added here; see peach_castle_dressing for rocks and trees.
"""
import collections, math
from peach_castle_source import normal

WATER = 7.25            # Highest original wave vertex.
GRASS = 'GrdCastleGdngrs_CMPR_image'
BANK = 'GrdCastleGdngrs4_CMPR_image'
PATH = 'GrdCastleGdngrs2_CMPR_image'
MUD = 'GrdCastleMt3_CMPR_image'
LIGHT = (-.86, .46)     # Horizontal direction of the source lawn's baked light.
BANK_TILE = 26.         # Source moat bank: one texture tile per ~26 units along.


def solve(m, b):
    n = len(b); a = [list(row)+[b[i]] for i, row in enumerate(m)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-9: raise ValueError('Singular Castle texture fit')
        a[c], a[p] = a[p], a[c]
        for r in range(n):
            if r != c:
                f = a[r][c]/a[c][c]; a[r] = [x-f*y for x, y in zip(a[r], a[c])]
    return [a[i][n]/a[i][i] for i in range(n)]


def planar(samples):
    """Least-squares texture map (u,v) = A(x,z)+c over (point, uv) samples."""
    rows = [(p[0], p[2], 1.) for p, _ in samples]
    ata = [[sum(r[i]*r[j] for r in rows) for j in range(3)] for i in range(3)]
    fit = [solve(ata, [sum(r[i]*uv[k] for r, (_, uv) in zip(rows, samples)) for i in range(3)]) for k in range(2)]
    error = max(abs(c[0]*p[0]+c[1]*p[2]+c[2]-uv[k]) for p, uv in samples for k, c in enumerate(fit))
    return (lambda p: tuple(c[0]*p[0]+c[1]*p[2]+c[2] for c in fit)), error


def smoothstep(a, b, x):
    if a == b: return 1. if x >= b else 0.
    f = max(0., min(1., (x-a)/(b-a))); return f*f*(3-2*f)


def wave(s, terms): return sum(a*math.sin(math.tau*s/l+p) for a, l, p in terms)


def smoothed(raw, lo, hi, sigma):
    """Gaussian smoothing of raw(s), tabulated per unit, linearly interpolated."""
    reach = math.ceil(3*sigma); grid = range(math.floor(lo)-reach, math.ceil(hi)+reach+1)
    values = [raw(s) for s in grid]; kernel = [math.exp(-.5*(k/sigma)**2) for k in range(-reach, reach+1)]
    total = sum(kernel); start = grid[0]; table = {}
    for i in range(reach, len(values)-reach):
        table[start+i] = sum(k*values[i+j-reach] for j, k in enumerate(kernel))/total
    def f(s):
        s = max(math.floor(lo), min(math.ceil(hi), s)); i = math.floor(s); g = s-i
        return table[i]*(1-g)+table.get(i+1, table[i])*g
    return f


def key(v): return tuple(round(x, 4) for x in v[:3])


def perimeter(rows):
    """Exposed garden boundary, ordered from the north-west moat bank toe."""
    garden = [t for t in rows if t['group'] == 3 and t['normal'][1] < -.2 and any('Gdngrs' in s for s in t['symbols'])]
    edges = collections.defaultdict(list)
    for t in garden:
        vs = t['vertices']
        for a, b in zip(vs, vs[1:]+vs[:1]): edges[tuple(sorted((key(a), key(b))))].append((a, b, t))
    chosen = {}
    for k, items in edges.items():
        if len(items) != 1: continue
        a, b, t = items[0]
        if all(abs(v[0]) > 424.99 for v in (a, b)) or all(v[2] > 370.49 for v in (a, b)): chosen[k] = (a, b, t)
    links = collections.defaultdict(list)
    for k in chosen:
        for v in k: links[v].append(k)
    ends = sorted(v for v, ks in links.items() if len(ks) == 1)
    if len(ends) != 2 or any(len(ks) > 2 for ks in links.values()): raise ValueError('Unexpected Castle garden perimeter topology')
    chain, at, used = [], ends[0], set()
    while True:
        step = [k for k in links[at] if k not in used]
        if not step: break
        used.add(step[0]); a, b, t = chosen[step[0]]
        if key(a) != at: a, b = b, a
        chain.append((a, b, t)); at = key(b)
    if len(chain) != len(chosen) or len(chain) < 30: raise ValueError('Insufficient measured Castle shoreline edges')
    if not (chain[0][0][0] < -424 and chain[-1][1][0] > 424): raise ValueError('Unexpected Castle perimeter ends')
    return chain


def physical_normal(t): return tuple(-v for v in t['normal'])


def outward_slope(t, d):
    """Height change per unit outward along d on the source triangle plane."""
    n = physical_normal(t)
    return -(n[0]*d[0]+n[2]*d[1])/n[1] if abs(n[1]) > .2 else 0.


def profile(h0, yc, w, m0, lip):
    """Monotone convex roll-over from the source edge to the lip (Hermite)."""
    drop = h0-yc
    if drop <= .05: return lambda t: h0+(yc-h0)*t, lambda t: (yc-h0)
    # Fritsch-Carlson bounds (alpha<=2, beta<=1.7) keep the bank monotone.
    alpha = min(2., max(0., -m0*w/drop)); beta = 1+.7*min(1., lip/1.5)
    m0, m1 = -alpha*drop, -beta*drop
    def y(t):
        t2, t3 = t*t, t*t*t
        return (2*t3-3*t2+1)*h0+(t3-2*t2+t)*m0+(-2*t3+3*t2)*yc+(t3-t2)*m1
    def dy(t):
        t2 = t*t
        return (6*t2-6*t)*h0+(3*t2-4*t+1)*m0+(-6*t2+6*t)*yc+(3*t2-2*t)*m1
    return y, dy


def solve_t(y, target, h0, yc):
    """Parameter where the monotone profile reaches target height."""
    if target >= h0: return 0.
    if target <= yc: return 1.
    lo, hi = 0., 1.
    for _ in range(40):
        mid = (lo+hi)/2
        if y(mid) > target: lo = mid
        else: hi = mid
    return (lo+hi)/2


# Deterministic low-frequency variation (amplitude, wavelength, phase).
LIP_TERMS = ((.6, 171, .4), (.4, 89, 2.3))
SLOPE_TERMS = ((.6, 233, 1.1), (.4, 127, 4.))
WIDTH_TERMS = ((.55, 197, 2.9), (.3, 113, .2), (.15, 61, 5.1))
BAND_TERMS = ((.7, 143, 1.7), (.3, 53, .9))


def plan(chain):
    """Arc-length planning: headland/cove width, lip height and directions."""
    s = [0.]
    for a, b, t in chain: s.append(s[-1]+math.hypot(b[0]-a[0], b[2]-a[2]))
    total = s[-1]; angles = []
    for a, b, t in chain:
        th = math.atan2(b[0]-a[0], -(b[2]-a[2]))    # outward = (-dz, dx)
        if angles:
            while th-angles[-1] > math.pi: th -= math.tau
            while th-angles[-1] < -math.pi: th += math.tau
        angles.append(th)
    def locate(x):
        lo, hi = 0, len(chain)-1
        while lo < hi:
            mid = (lo+hi+1)//2
            if s[mid] <= x: lo = mid
            else: hi = mid-1
        return lo, (x-s[lo])/max(1e-9, s[lo+1]-s[lo])
    def h_raw(x):
        if x <= 0: return chain[0][0][1]
        if x >= total: return chain[-1][1][1]
        e, f = locate(x); a, b, _ = chain[e]; return a[1]+(b[1]-a[1])*f
    def theta_raw(x):
        # Past either moat toe the coast turns toward the north moat bank.
        return angles[0]+.95 if x < 0 else angles[-1]-.95 if x > total else angles[locate(x)[0]]
    path = lambda x: 1. if 0 <= x <= total and PATH in chain[locate(x)[0]][2]['symbols'] else 0.
    corners = [s[i] for i in range(1, len(chain)) if abs(angles[i]-angles[i-1]) > .5]
    crossings = [s[i]+(WATER-chain[i][0][1])/(chain[i][1][1]-chain[i][0][1])*(s[i+1]-s[i]) for i in range(len(chain))
                 if (chain[i][0][1]-WATER)*(chain[i][1][1]-WATER) < 0]
    if len(corners) != 2 or len(crossings) < 2: raise ValueError('Unexpected Castle garden corners or moat junctions')
    w0, w1 = crossings[0], crossings[-1]
    H = smoothed(h_raw, 0, total, 28); TH = smoothed(theta_raw, 0, total, 42); P = smoothed(path, 0, total, 9)
    def lip(x): return max(0., min(4.8, .17*(H(x)-10.5)+.7*wave(x, LIP_TERMS)))*(1-min(1., 1.6*P(x)))
    def w_raw(x):
        slope = .26+.05*wave(x, SLOPE_TERMS)
        w = min(92., max(12., (H(x)-6.6-lip(x))/slope))
        w += sum(26*math.exp(-((x-c)/60)**2) for c in corners)+9*wave(x, WIDTH_TERMS)
        return w*(.3+.7*smoothstep(w0, w0+55, x)*smoothstep(w1, w1-55, x))
    W = smoothed(w_raw, 0, total, 14)
    def bankiness(x): return 1-smoothstep(w0+4, w0+42, x)*smoothstep(w1-4, w1-42, x)
    # At each moat junction the new bank faces exactly like the adjoining
    # original moat-bank triangle, then fans smoothly round to the open side.
    def facing(t, near):
        n = physical_normal(t); th = math.atan2(n[2], n[0])
        while th-near > math.pi: th -= math.tau
        while th-near < -math.pi: th += math.tau
        return th
    j0, j1 = facing(chain[0][2], TH(0))-TH(0), facing(chain[-1][2], TH(total))-TH(total)
    def theta(x): return TH(x)+j0*math.exp(-(x/28)**2)+j1*math.exp(-((total-x)/28)**2)
    def grade(t, near): n = physical_normal(t); return math.hypot(n[0], n[2])/n[1], facing(t, near)
    return dict(s=s, total=total, corners=corners, junctions=(w0, w1), theta=theta, width=W, lip=lip, bankiness=bankiness, path=P, height=H,
                moat_grade=(grade(chain[0][2], TH(0)), grade(chain[-1][2], TH(total))))


def ribs(chain, p):
    """One outward cross-section per source vertex plus finer interior samples."""
    result, first = [], []
    for e, (a, b, t) in enumerate(chain):
        length = p['s'][e+1]-p['s'][e]; near = min(abs(p['s'][e]+length/2-c) for c in p['corners'])
        k = max(1, round(length/12.5))
        if near < 80: k = max(k, round(length/6.5))
        first.append(len(result))
        result.extend(rib(chain, p, e, j/k) for j in range(k))
    first.append(len(result)); result.append(rib(chain, p, len(chain)-1, 1.))
    return result, first


def rib(chain, p, e, f):
    a, b, t = chain[e]; x = p['s'][e]+(p['s'][e+1]-p['s'][e])*f
    base = tuple(a[i]+(b[i]-a[i])*f for i in range(3)); th = p['theta'](x); d = (math.cos(th), math.sin(th))
    h0 = base[1]; lip = p['lip'](x); yc = WATER-.65+lip
    if h0 < yc+.3: lip = 0.; yc = min(WATER-.65, h0-.3) if h0 > WATER+.1 else h0-.4
    kb = p['bankiness'](x)
    # Near the moat junctions the bank steepens to the source moat bank's grade.
    w = max(p['width'](x), (h0-yc)/(.62+.8*kb), 4.)
    if WATER-.5 < h0 < WATER+3.5 and kb < .5:
        # A source valley mouth near lake level: a low beach berm carries the
        # coast out smoothly instead of notching the silhouette to the edge.
        # Its waterline sits at ~80% of the rib, so widen it to stay in line.
        crest = WATER+1.4; w = max(w/.8, 28.)
        def y(t): return h0+(crest-h0)*smoothstep(0, .4, t) if t < .4 else crest+(yc-crest)*smoothstep(.4, 1, t)
        def dy(t, e=1e-3): return (y(min(1., t+e))-y(max(0., t-e)))/(min(1., t+e)-max(0., t-e))
        tb = .72
    else:
        y, dy = profile(h0, yc, w, outward_slope(t, d), lip)
        yb = yc+3.2+wave(x, BAND_TERMS); yb += (h0+1-yb)*kb
        tb = min(.92, max(.1, solve_t(y, yb, h0, yc)))
    def at(r, height): return (base[0]+d[0]*r, height, base[2]+d[1]*r)
    rings = [(base, 0., dy(0.)/w)]
    for k in range(1, 6):
        tk = tb*k/5; rings.append((at(w*tk, y(tk)), tk, dy(tk)/w))
    rings.append((at(w, yc), 1., dy(1.)/w))
    off = 1.4+4.6*(1-smoothstep(.3, 1.4, lip)); yf = min(3., yc-1.); r = w+off
    rings.append((at(r, yf), 1., (yf-yc)/off)); rings.append((at(r+9, min(-12., yf-6)), 1., -1.))
    if kb > 0:
        # Moat junction: continue the adjoining source moat-bank plane itself
        # (same facing and grade), blending into the open-shore profile.
        end = 0 if x < p['total']/2 else 1
        # Directional grade of that plane along this rib's heading.
        g = p['moat_grade'][end][0]*max(.3, math.cos(th-p['moat_grade'][end][1]))
        wm = max(4., (h0-(WATER-.65))/g) if h0 > WATER else 5.
        moat = [(base, 0., -g)]+[(at(wm*.02*k, h0-g*wm*.02*k), .02*k, -g) for k in range(1, 6)]
        # The submerged skirt keeps the original -12 floor (blast-zone depth).
        moat += [(at(r, max(-12., h0-g*r)), 1., -g) for r in (wm, wm+2, wm+11)]
        rings = [(tuple(a+(b-a)*kb for a, b in zip(q, m)), t+(u-t)*kb, s+(v-s)*kb) for (q, t, s), (m, u, v) in zip(rings, moat)]
        w += (wm-w)*kb; yc = rings[6][0][1]
    return dict(s=x, edge=e, frac=f, base=base, d=d, w=w, h0=h0, yc=yc, lip=lip*(1-kb), bankiness=kb, tb=tb, rings=rings)


def shade(n):
    """Baked source-lawn light term for a physical normal (y up)."""
    return LIGHT[0]*n[0]+LIGHT[1]*n[2]


def slope_normal(g, d):
    n = (-g*d[0], 1., -g*d[1]); length = math.sqrt(sum(v*v for v in n)); return tuple(v/length for v in n)


def grass_color(point, n, source, t):
    lum = shade(n); x, _, z = point
    # Painted light/dark lawn patches at the source's ~50-100 unit scale.
    var = 1+.11*math.sin(x/29.+.7)*math.sin(z/23.+1.9)+.07*math.sin((x+z)/19.+.4)+.05*math.sin((x-2*z)/37.+2.6)
    model = ((94+78*lum)*var, (187+95*lum)*var, (107+80*lum)*var)
    m = smoothstep(0, .45, t)
    return tuple(min(255., source[k]*(1-m)+model[k]*m) for k in range(3))+(255,)


BANK_STOPS = ((-4., (70, 74, 66)), (0., (146, 146, 128)), (1.5, (146, 164, 136)), (4.5, (138, 190, 140)))


def bank_color(y, n):
    h = y-WATER; lum = 1+.2*shade(n)
    for (h0, c0), (h1, c1) in zip(BANK_STOPS, BANK_STOPS[1:]):
        if h <= h1 or h1 == BANK_STOPS[-1][0]:
            f = max(0., min(1., (h-h0)/(h1-h0)))
            return tuple(min(255., (c0[k]+(c1[k]-c0[k])*f)*lum) for k in range(3))+(255,)


def template(rows, symbol, group=3):
    return next(t for t in rows if t['group'] == group and symbol in t['symbols'])


def texture_fits(rows, chain):
    lawn = [v for t in rows if t['group'] == 3 and GRASS in t['symbols'] for v in t['vertices']]
    grass, error = planar([(v, v[3:5]) for v in lawn])
    # The flower decal (TEX1) has its own rotated planar source mapping.
    flowers, error1 = planar([(v, v[9:11]) for v in lawn]) if all(len(v) >= 11 for v in lawn) else (None, 0.)
    if error > .05 or error1 > .05 or flowers is None: raise ValueError('Castle lawn texture mapping is not planar')
    grass = (grass, flowers)
    bank = [(v[1], v[4]) for t in rows if t['group'] == 3 and BANK in t['symbols'] for v in t['vertices']]
    my = sum(y for y, _ in bank)/len(bank); mv = sum(v for _, v in bank)/len(bank)
    slope = sum((y-my)*(v-mv) for y, v in bank)/sum((y-my)**2 for y, _ in bank)
    paths = {}; groups = []
    for e, (a, b, t) in enumerate(chain):
        if PATH not in t['symbols']: continue
        if groups and groups[-1][-1] == e-1: groups[-1].append(e)
        else: groups.append([e])
    for group in groups:
        cx, cz = [sum(chain[e][i][k] for e in group for i in (0, 1))/(2*len(group)) for k in (0, 2)]
        local = [(v, v[3:5]) for t in rows if t['group'] == 3 and PATH in t['symbols']
                 and all(math.hypot(q[0]-cx, q[2]-cz) < 48 for q in t['points']) for v in t['vertices']]
        fit, error = planar(local)
        if error > .12: raise ValueError('Castle path end mapping is not locally affine')
        for e in group: paths[e] = fit
    return grass, (lambda y: mv+slope*(y-my)), paths


def scenery(rows):
    chain = perimeter(rows); p = plan(chain); samples, first = ribs(chain, p)
    grass_uv, bank_v, path_uv = texture_fits(rows, chain)
    templates = {GRASS: template(rows, GRASS), BANK: template(rows, BANK), PATH: template(rows, PATH), MUD: template(rows, MUD)}
    # Moat-bank texture runs along the coast from both original moat toes; the
    # two parameterisations meet under the front path ramp, which has no bank.
    coast = [r['rings'][6][0] for r in samples]; arc = [0.]
    for q, r in zip(coast, coast[1:]): arc.append(arc[-1]+math.hypot(r[0]-q[0], r[2]-q[2]))
    front = [i for i, r in enumerate(samples) if PATH in chain[r['edge']][2]['symbols'] and r['base'][2] > 370]
    split = front[len(front)//2] if front else len(samples)//2
    u0, u1 = chain[0][0][3], chain[-1][1][3]
    for i, r in enumerate(samples): r['u'] = u0-arc[i]/BANK_TILE if i <= split else u1+(arc[-1]-arc[i])/BANK_TILE
    additions = collections.defaultdict(list); land = []; counts = collections.Counter()
    def emit(material, verts, feature, outward):
        vs = [[*q, *uv, *c, *(x for channel in extra for x in channel)] for q, uv, c, *extra in verts]; n = normal([v[:3] for v in vs])
        if material == GRASS and any(len(v) < 11 for v in vs): raise ValueError('Castle lawn vertex lacks its flower-decal mapping')
        if n is None: return
        if sum(n[k]*outward[k] for k in range(3)) > 0: vs.reverse(); n = tuple(-v for v in n)
        src = templates[material]
        t = dict(vertices=vs, points=[v[:3] for v in vs], normal=n, group=src['group'], joint=src['joint'], dobj=src['dobj'],
                 material=src['material'], symbols=src['symbols'], feature=feature, extension_solid=True)
        additions[t['dobj']].append(t); land.append(t); counts[feature] += 1
    def source_color(e, f):
        a, b, _ = chain[e]; return tuple(a[5+k]+(b[5+k]-a[5+k])*f for k in range(4))
    def source(material, v, t): return (tuple(v[:3]), tuple(v[3:5]), tuple(v[5:9]))+((tuple(v[9:11]),) if material == GRASS else ())
    def vertex(material, r, ring, e, f):
        q, t, g = r['rings'][ring]; n = slope_normal(g, r['d'])
        if material == GRASS: return q, grass_uv[0](q), grass_color(q, n, source_color(e, f), t), grass_uv[1](q)
        # Away from the moat junctions the lip shows a little more of the
        # texture's rock strata above the waterline.
        if material == BANK:
            c = bank_color(q[1], n); m = smoothstep(0, .45, t); src = source_color(e, f)
            return q, (r['u'], bank_v(q[1])+.1*(1-r['bankiness'])), tuple(src[k]*(1-m)+c[k]*m for k in range(3))+(255,)
        if material == PATH:
            c = source_color(e, f); dim = .78+.22*smoothstep(WATER-2, WATER+6, q[1])
            c = tuple(c[k]*dim for k in range(3))
            # On the ramp's outer ribs, match the neighbouring new lawn colour so
            # the path's grassy fringe meets the shoulder without a seam line.
            side = e-1 if f == 0 else e+1 if f == 1 else None
            if side is not None and 0 <= side < len(chain) and PATH not in chain[side][2]['symbols']:
                lawn = grass_color(q, n, source_color(side, 1. if side < e else 0.), t); m = smoothstep(0, .3, t)
                c = tuple(c[k]*(1-m)+lawn[k]*m for k in range(3))
            return q, path_uv[e](q), c+(255,)
        return q, (q[0]/55, q[2]/50), (44, 58, 60, 255)
    for e, (a, b, t) in enumerate(chain):
        ks = list(range(first[e], first[e+1]+1)); count = len(ks)-1
        kind = PATH if PATH in t['symbols'] else BANK if BANK in t['symbols'] else GRASS
        shoulder = BANK if kind == GRASS and sum(samples[k]['bankiness'] for k in ks)/len(ks) > .5 else kind
        # Where the bank has no real lip (berms, coves) the lawn itself runs
        # into the water; elsewhere the moat-bank texture forms the lip.
        low = sum(samples[k]['lip'] for k in ks)/len(ks) < .35
        band = PATH if kind == PATH else GRASS if shoulder == GRASS and low else BANK
        lip_material = PATH if kind == PATH else BANK
        labels = {GRASS: 'coast-grass-shoulder', BANK: 'coast-moat-bank', PATH: 'coast-path-ramp'}
        def at(k, ring, material): return vertex(material, samples[k], ring, e, (k-ks[0])/count)
        def up(k): d = samples[k]['d']; return (d[0], 1., d[1])
        # Fan from the two exact source vertices to the finer first ring.
        ends = [source(shoulder, v, t) if shoulder in t['symbols'] else at(k, 0, shoulder) for v, k in ((a, ks[0]), (b, ks[-1]))]
        middle = count//2
        for j in range(count):
            pivot = ends[0] if j < middle else ends[1]
            emit(shoulder, [pivot, at(ks[j], 1, shoulder), at(ks[j+1], 1, shoulder)], labels[shoulder], up(ks[j]))
        emit(shoulder, [ends[0], at(ks[middle], 1, shoulder), ends[1]], labels[shoulder], up(ks[middle]))
        for j in range(count):
            k0, k1 = ks[j], ks[j+1]
            for ring in range(1, 8):
                material = shoulder if ring < 5 else band if ring == 5 else lip_material if ring == 6 else MUD
                label = (labels[shoulder] if ring < 5 or material == GRASS else 'coast-path-ramp' if kind == PATH and ring < 7
                         else ('coast-bank-lip', 'coast-bank-face', 'coast-submerged-skirt')[ring-5])
                q00, q10, q11, q01 = at(k0, ring, material), at(k1, ring, material), at(k1, ring+1, material), at(k0, ring+1, material)
                if math.dist(q00[0], q11[0]) <= math.dist(q10[0], q01[0]): quads = ((q00, q10, q11), (q00, q11, q01))
                else: quads = ((q00, q10, q01), (q10, q11, q01))
                for tri in quads: emit(material, list(tri), label, up(k0))
    check_coast(coast)
    widths = [r['w'] for r in samples if r['h0'] > WATER+.5]; lips = [r['lip'] for r in samples]
    report = dict(version=2, scope='Garden island perimeter only; original water, castle, gardens and paths retained',
                  boundary_edges=len(chain), ribs=len(samples), counts=dict(counts),
                  source_joins=[[list(a[:3]), list(b[:3])] for a, b, _ in chain],
                  bank_width=[round(min(widths), 2), round(max(widths), 2)], lip_height=[round(min(lips), 2), round(max(lips), 2)],
                  coast_length=round(arc[-1], 2), corners=[round(c, 2) for c in p['corners']], moat_junctions=[round(c, 2) for c in p['junctions']],
                  materials=[GRASS, BANK, PATH, MUD],
                  uv_method=dict(lawn='Least-squares fit of the source lawn planar mapping (TEX0/TEX1)', bank='Source moat-bank v(height); u along the coast at the source density',
                                 path='Local affine fit of each path end, extrapolated straight down the ramp'),
                  skirt_y=-12, original_water_preserved=True, added_water_faces=0, added_scenic_sea=False, added_waterfall=False, added_clouds=False,
                  central_path='The front path and both moat-side paths continue as ramps into the lake; no notch or water floor',
                  inspection_camera=dict(eye=[440, 150, 660], target=[80, 12, 390]))
    result = dict(additions=dict(additions), land=land, report=report, coast=samples, chain=chain)
    from peach_castle_dressing import dress
    return dress(rows, result)


def check_coast(points):
    """The coastline must be a simple curve: no rib may fold over another."""
    segments = list(zip(points, points[1:]))
    def cross(o, a, b): return (a[0]-o[0])*(b[2]-o[2])-(a[2]-o[2])*(b[0]-o[0])
    for i, (a, b) in enumerate(segments):
        for c, d in segments[i+2:]:
            if cross(a, b, c)*cross(a, b, d) < 0 and cross(c, d, a)*cross(c, d, b) < 0:
                raise ValueError('Castle coastline folds over itself')
