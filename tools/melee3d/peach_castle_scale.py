"""Life-size Castle and a distant mountain backdrop, as rigid source transforms.

The castle joints (body, towers, facade, door and flag skeletons) take one
uniform scale about the measured door threshold, where the original entrance
bridge meets the facade. The bridge, gardens and lake keep their positions and
still reach the doorway. The rocky islets behind the castle, with their
trees, take the same scale about their own waterline. The mountains,
waterfall, foam rings, clouds and hill trees take a uniform outward scale
about the lake centre at water level.

Joint transforms are edited in place. DObjs that share a joint with unscaled
geometry are rebuilt from their decoded source triangles, keeping materials,
both texture channels, vertex colours and texture animation. Skinned flag
cloth stays skinned to its scaled skeleton.
"""
import collections, struct
from native_roster import Archive
from peach_castle_source import normal
from sunshine_scene import Reader, matrix, multiply

CASTLE_SCALE = 2.5
BACKDROP_SCALE = 3.4
WATER = 7.25
# Source linear fog (3500..4000) only ever touched the far water. The farther
# mountains now get a light aerial haze and the horizon still fades out
# before the 8,000-unit sky closure.
FOG = (2600., 9600.)
CASTLE_MATERIALS = ('Wall', 'Roof', 'Clm', 'Win', 'Wmk', 'Std', 'Grate', 'Castdr', 'Castkpt', 'Pole')
BACKDROP_MATERIALS = ('GrdCastleMt1_', 'GrdCastleMt2_', 'GrdCastleMt3_', 'GrdCastleSky3')


class _Bytes:
    """Archive() reads any object with read_bytes()."""
    def __init__(self, data): self.data = data
    def read_bytes(self): return self.data


def joint_tree(a):
    """World matrix, parent, flags and own DObj symbols of each scene joint."""
    r = Reader(a.payload); table = r.u32(a.public['map_head']+8); scale = r.get('f', a.public['grGroundParam'])[0]
    def symbols(d):
        out = []
        while d:
            m = r.u32(d+8); t = r.u32(m+8); image = r.u32(t+76) if t else 0; ptr = r.u32(image) if image else None
            out += [k for k, v in a.public.items() if v == ptr]; d = r.u32(d+4)
        return out
    tree = {}
    def walk(o, parent, owner, group):
        while o:
            mt = multiply(parent, matrix(r.get('3f', o+44), r.get('3f', o+20), r.get('3f', o+32)))
            tree[o] = dict(world=mt, parent=owner, parent_world=parent, group=group, flags=r.u32(o+4), symbols=symbols(r.u32(o+16)), children=[])
            if owner in tree: tree[owner]['children'].append(o)
            if r.u32(o+8): walk(r.u32(o+8), mt, o, group)
            o = r.u32(o+12)
    root = [[scale, 0, 0, 0], [0, scale, 0, 0], [0, 0, scale, 0], [0, 0, 0, 1]]
    for group in (3, 4): walk(r.u32(table+group*52), root, None, group)
    return tree


def scaled(p, pivot, factor): return tuple(pivot[k]+factor*(p[k]-pivot[k]) for k in range(3))


def subtree(tree, joint):
    out = [joint]
    for c in tree[joint]['children']: out += subtree(tree, c)
    return out


def plan(a, rows):
    """Measured joint/DObj transforms; raises if the source layout differs."""
    tree = joint_tree(a); by_joint = collections.defaultdict(list)
    for t in rows: by_joint[t['joint']].append(t)
    def has(j, names): return any(any(n in s for n in names) for t in by_joint.get(j, ()) for s in t['symbols'])
    body = max(by_joint, key=lambda j: sum('GrdCastleWall1' in s for t in by_joint[j] for s in t['symbols']))
    parent = tree[body]['parent']; siblings = tree[parent]['children']
    bridges = [j for j in siblings if has(j, ('GrdCastleEnt1',)) and max(p[2] for t in by_joint[j] for p in t['points']) > 100]
    if len(bridges) != 1: raise ValueError('Unexpected Castle entrance bridge layout')
    bridge = bridges[0]; deck = [v for t in by_joint[bridge] if 'GrdCastleEnt1_CMPR_image' in t['symbols'] for v in t['points']]
    front = min(p[2] for p in deck); threshold = max(p[1] for p in deck if abs(p[2]-front) < 1e-3)
    pivot = (sum(p[0] for p in deck)/len(deck), threshold, front)
    castle = [j for j in siblings if j != bridge and any(has(k, CASTLE_MATERIALS) for k in subtree(tree, j))]
    if body not in castle or not any(has(j, ('Castdr',)) for j in castle): raise ValueError('Unexpected Castle body/door joints')
    flags = [j for j, n in tree.items() if n['group'] == 3 and any('Flag' in s for s in n['symbols'])]
    if len(flags) != 4: raise ValueError('Unexpected Castle flag skeletons')
    rock = [t for t in rows if any('GrdCastleCastrk' in s for s in t['symbols'])]
    lo = [min(p[k] for t in rock for p in t['points'])-25 for k in (0, 2)]; hi = [max(p[k] for t in rock for p in t['points'])+25 for k in (0, 2)]
    billboards = [j for j, n in tree.items() if n['group'] == 3 and n['flags'] & 0x600 == 0x400 and any('Gdntr' in s for s in n['symbols'])]
    def origin(j): w = tree[j]['world']; return (w[0][3], w[1][3], w[2][3])
    islet_trees = [j for j in billboards if lo[0] <= origin(j)[0] <= hi[0] and lo[1] <= origin(j)[2] <= hi[1]]
    hill_trees = [j for j in billboards if any(s.startswith(('GrdPeachGdntr5', 'GrdPeachGdntr6')) for s in tree[j]['symbols'])]
    backdrop_joints = [j for j, n in tree.items() if n['group'] == 4 and n['parent'] is not None and any(k in s for s in n['symbols'] for k in ('Waterfall', 'Mtwtr'))]
    # The original lake's centre, as used by the native horizon closure.
    ps = [p for t in rows if 'GrdCastleWater1na_RGB565_image' in t['symbols'] for p in t['points']]
    centre = ((min(p[0] for p in ps)+max(p[0] for p in ps))/2, WATER, (min(p[2] for p in ps)+max(p[2] for p in ps))/2)
    islet_pivot = (pivot[0], WATER, pivot[2])
    joints = {j: (pivot, CASTLE_SCALE) for j in castle+flags}
    joints.update({j: (islet_pivot, CASTLE_SCALE) for j in islet_trees})
    joints.update({j: (centre, BACKDROP_SCALE) for j in hill_trees+backdrop_joints})
    dobjs = {t['dobj']: (islet_pivot, CASTLE_SCALE) for t in rock}
    dobjs.update({t['dobj']: (centre, BACKDROP_SCALE) for t in rows if t['group'] == 4 and t['joint'] not in backdrop_joints
                  and any(s.startswith(BACKDROP_MATERIALS) for s in t['symbols'])})
    castle_all = set().union(*(subtree(tree, j) for j in castle))
    return dict(tree=tree, joints=joints, dobjs=dobjs, pivot=pivot, islet_pivot=islet_pivot, centre=centre, bridge=bridge,
                castle=castle, castle_all=castle_all, flags=flags, islet_trees=islet_trees, hill_trees=hill_trees, backdrop_joints=backdrop_joints)


def apply(a, p):
    """Archive whose castle/backdrop joints carry the planned uniform scales."""
    r = Reader(a.payload); payload = bytearray(a.payload)
    for joint, (pivot, factor) in p['joints'].items():
        parent = p['tree'][joint]['parent_world']; s = parent[0][0]
        if any(abs(parent[i][j]-(s if i == j else 0)) > 1e-6 for i in range(3) for j in range(3)):
            raise ValueError('Castle joint parent is not a uniform scale')
        local = tuple((pivot[k]-parent[k][3])/s for k in range(3))
        translate, size = r.get('3f', joint+44), r.get('3f', joint+32)
        struct.pack_into('>3f', payload, joint+44, *(local[k]+factor*(translate[k]-local[k]) for k in range(3)))
        struct.pack_into('>3f', payload, joint+32, *(v*factor for v in size))
    for fog in fogs(a):
        if r.u32(fog) != 2: raise ValueError('Unexpected Castle fog type')
        struct.pack_into('>2f', payload, fog+8, *FOG)
    return Archive(_Bytes(a.data[:32]+bytes(payload)+a.data[32+a.size:]))


def fogs(a):
    """Every map group's HSD_FogDesc (map_head group entries, +0x1C)."""
    r = Reader(a.payload); head = a.public['map_head']; groups, count = r.u32(head+8), r.u32(head+12)
    return sorted({r.u32(groups+i*0x34+0x1c) for i in range(count)}-{0})


def transform_rows(rows, p):
    """Rebuild rows of DObjs that cannot move by joint; return (rows, replacements)."""
    out, replacements = [], collections.defaultdict(list)
    for t in rows:
        if t['dobj'] not in p['dobjs']: out.append(t); continue
        pivot, factor = p['dobjs'][t['dobj']]
        vs = [[*scaled(v[:3], pivot, factor), *v[3:]] for v in t['vertices']]; n = normal([v[:3] for v in vs])
        if n is None: continue
        backdrop = t['group'] == 4
        u = dict(t, vertices=vs, points=[v[:3] for v in vs], normal=n, feature='distant-backdrop' if backdrop else 'life-size-islet', extension_solid=not backdrop)
        out.append(u); replacements[t['dobj']].append(u)
    return out, replacements


def report(p, rows):
    castle = [q for t in rows if t['joint'] in p['castle_all'] for q in t['points']]
    return dict(castle_scale=CASTLE_SCALE, castle_pivot=[round(v, 3) for v in p['pivot']], islet_pivot=[round(v, 3) for v in p['islet_pivot']],
                castle_joints=[hex(j) for j in p['castle']], flag_skeletons=len(p['flags']), islet_trees=len(p['islet_trees']),
                castle_bounds=[[round(min(q[k] for q in castle), 2) for k in range(3)], [round(max(q[k] for q in castle), 2) for k in range(3)]],
                backdrop_scale=BACKDROP_SCALE, backdrop_centre=[round(v, 3) for v in p['centre']], hill_trees=len(p['hill_trees']),
                rebuilt_dobjs=len(p['dobjs']), bridge='Original entrance bridge kept at its measured size; the scaled facade keeps its door threshold')
