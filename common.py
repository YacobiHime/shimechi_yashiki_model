"""共通ユーティリティ: メッシュ生成 / マテリアルノード / オブジェクト作成"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

# ------------------------------------------------------------------ colour
def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def C(r, g, b, a=1.0):
    """sRGB 0-255 -> scene linear RGBA"""
    return (lin(r), lin(g), lin(b), a)

# ------------------------------------------------------------------ frames
class Fr:
    """局所座標系. a=横(壁に沿う) b=上 c=外向き"""
    def __init__(s, o, ea, eb, ec):
        s.o = Vector(o); s.a = Vector(ea); s.b = Vector(eb); s.c = Vector(ec)
    def P(s, a, b, c=0.0):
        return s.o + s.a * a + s.b * b + s.c * c
    def mat(s):
        m = Matrix((s.a, s.b, s.c)).transposed().to_4x4(); m.translation = s.o
        return m
    def sub(s, a, b, c=0.0):
        return Fr(s.P(a, b, c), s.a, s.b, s.c)

def wall_frame(p0, p1, z=0.0):
    """外側から見て左(p0)→右(p1)。c は外向き法線。"""
    p0 = Vector((p0[0], p0[1], 0)); p1 = Vector((p1[0], p1[1], 0))
    d = (p1 - p0); L = d.length; d.normalize()
    n = d.cross(Vector((0, 0, 1)))   # right-hand: along x up = outward (viewer side)
    return Fr((p0.x, p0.y, z), d, (0, 0, 1), n), L

# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s, seed=0):
        s.v = []; s.f = []; s.m = []; s.r = []; s.uv = []; s.sm = []; s.mats = []
        s.rng = random.Random(seed)
        s.extra = {}          # face float attributes  name -> list
    def mi(s, name):
        if name not in s.mats: s.mats.append(name)
        return s.mats.index(name)
    def add(s, verts, faces, mat, rnd=None, uvs=None, smooth=False):
        """uvs: list per face of list of (u,v) or None"""
        b = len(s.v)
        s.v.extend([(float(p[0]), float(p[1]), float(p[2])) for p in verts])
        k = s.mi(mat)
        if rnd is None: rnd = s.rng.random()
        for i, f in enumerate(faces):
            s.f.append([b + j for j in f]); s.m.append(k); s.r.append(rnd); s.sm.append(smooth)
            s.uv.append(uvs[i] if uvs else None)
        return b
    # -- primitives
    def poly(s, pts, mat, rnd=None, uv=None, smooth=False):
        s.add(pts, [list(range(len(pts)))], mat, rnd, [uv] if uv else None, smooth)
    def tri_poly(s, loops, mat, rnd=None, fr=None, c=0.0, flip=False):
        """穴あき多角形(2D)を三角形分割して貼る"""
        vl = [[Vector((p[0], p[1], 0)) for p in l] for l in loops]
        flat = [p for l in loops for p in l]
        tris = tessellate_polygon(vl)
        pts = [fr.P(p[0], p[1], c) for p in flat] if fr else [(p[0], p[1], c) for p in flat]
        # orientation
        fs = []
        for t in tris:
            a, b_, c_ = [flat[i] for i in t]
            ar = (b_[0]-a[0])*(c_[1]-a[1]) - (b_[1]-a[1])*(c_[0]-a[0])
            t = list(t)
            if (ar < 0) != flip: t.reverse()
            fs.append(t)
        s.add(pts, fs, mat, rnd)
    def extrude(s, loops, mat, fr, c0, c1, rnd=None, mat_side=None, back=True):
        """2Dループ(外周+穴)を c0→c1 に押し出し (c1 が表)"""
        if rnd is None: rnd = s.rng.random()
        s.tri_poly(loops, mat, rnd, fr, c1)
        if back: s.tri_poly(loops, mat, rnd, fr, c0, flip=True)
        for li, l in enumerate(loops):
            ar = sum(l[i][0]*l[(i+1) % len(l)][1] - l[(i+1) % len(l)][0]*l[i][1] for i in range(len(l)))
            ccw = ar > 0
            if li > 0: ccw = not ccw
            n = len(l)
            pts = [fr.P(p[0], p[1], c0) for p in l] + [fr.P(p[0], p[1], c1) for p in l]
            fs = []
            for i in range(n):
                j = (i+1) % n
                q = [i, j, n+j, n+i]
                if not ccw: q.reverse()
                fs.append(q)
            s.add(pts, fs, mat_side or mat, rnd)
    def fbox(s, fr, a0, a1, b0, b1, c0, c1, mat, rnd=None, skip='', mats=None, uvs=None):
        """frame 内の直方体. skip に 'c-' 等で面を省略"""
        if a1 < a0: a0, a1 = a1, a0
        if b1 < b0: b0, b1 = b1, b0
        if c1 < c0: c0, c1 = c1, c0
        P = fr.P
        v = [P(a0,b0,c0),P(a1,b0,c0),P(a1,b1,c0),P(a0,b1,c0),P(a0,b0,c1),P(a1,b0,c1),P(a1,b1,c1),P(a0,b1,c1)]
        F = {'c-':[0,3,2,1],'c+':[4,5,6,7],'b-':[0,1,5,4],'b+':[3,7,6,2],'a-':[0,4,7,3],'a+':[1,2,6,5]}
        sk = skip.split()
        if rnd is None: rnd = s.rng.random()
        if mats is None:
            s.add(v, [F[k] for k in F if k not in sk], mat, rnd)
        else:
            for k in F:
                if k in sk: continue
                s.add([v[i] for i in F[k]], [[0,1,2,3]], mats.get(k, mat), rnd)
    def box(s, x0, x1, y0, y1, z0, z1, mat, rnd=None, skip='', mats=None):
        s.fbox(WORLD, x0, x1, y0, y1, z0, z1, mat, rnd, skip, mats)
    def chamfer_box(s, fr, a0, a1, b0, b1, c0, c1, ch, mat, rnd=None, back=False):
        """表面側(c1)の辺を面取りした石/板"""
        P = fr.P
        if rnd is None: rnd = s.rng.random()
        v = [P(a0,b0,c0),P(a1,b0,c0),P(a1,b1,c0),P(a0,b1,c0),
             P(a0,b0,c1-ch),P(a1,b0,c1-ch),P(a1,b1,c1-ch),P(a0,b1,c1-ch),
             P(a0+ch,b0+ch,c1),P(a1-ch,b0+ch,c1),P(a1-ch,b1-ch,c1),P(a0+ch,b1-ch,c1)]
        f = [[8,9,10,11],[4,5,9,8],[5,6,10,9],[6,7,11,10],[7,4,8,11],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        if back: f.append([0,3,2,1])
        s.add(v, f, mat, rnd)
    def quad_block(s, fr, pts, c0, c1, ch, mat, rnd=None):
        """任意四角形(a,b)の面取りブロック"""
        P = fr.P
        if rnd is None: rnd = s.rng.random()
        cx = sum(p[0] for p in pts)/4; cy = sum(p[1] for p in pts)/4
        ins = []
        for p in pts:
            dx, dy = cx-p[0], cy-p[1]
            ins.append((p[0]+math.copysign(min(ch, abs(dx)), dx), p[1]+math.copysign(min(ch, abs(dy)), dy)))
        v = [P(*p, c0) for p in pts] + [P(*p, c1-ch) for p in pts] + [P(*p, c1) for p in ins]
        f = [[8,9,10,11]]
        for i in range(4):
            j = (i+1) % 4
            f.append([4+i,4+j,8+j,8+i]); f.append([i,j,4+j,4+i])
        s.add(v, f, mat, rnd)
    def lathe(s, prof, seg, M, mat, rnd=None, smooth=True, cap=True):
        """prof: [(r,z)] を z 軸回転"""
        v = []; f = []; n = len(prof)
        for (r, z) in prof:
            for k in range(seg):
                t = 2*math.pi*k/seg
                v.append(M @ Vector((r*math.cos(t), r*math.sin(t), z)))
        for i in range(n-1):
            for k in range(seg):
                l = (k+1) % seg
                f.append([i*seg+k, i*seg+l, (i+1)*seg+l, (i+1)*seg+k])
        if rnd is None: rnd = s.rng.random()
        s.add(v, f, mat, rnd, smooth=smooth)
        if cap:
            if prof[0][0] > 1e-4: s.add(v[:seg], [list(range(seg))[::-1]], mat, rnd)
            if prof[-1][0] > 1e-4: s.add(v[-seg:], [list(range(seg))], mat, rnd)
    def cyl(s, p0, p1, r0, r1, seg, mat, rnd=None, smooth=True, cap=True):
        p0 = Vector(p0); p1 = Vector(p1); d = p1-p0; L = d.length
        if L < 1e-6: return
        q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); q.translation = p0
        s.lathe([(r0, 0), (r1, L)], seg, q, mat, rnd, smooth, cap)
    def tube(s, pts, radii, seg, mat, rnd=None, smooth=True, cap=True):
        """折れ線に沿った管"""
        pts = [Vector(p) for p in pts]; n = len(pts)
        if not isinstance(radii, (list, tuple)): radii = [radii]*n
        v = []; f = []
        up = Vector((0, 0, 1)); prev = None
        for i, p in enumerate(pts):
            d = (pts[min(i+1, n-1)] - pts[max(i-1, 0)]).normalized()
            if prev is None:
                x = d.cross(up) if abs(d.dot(up)) < 0.95 else d.cross(Vector((1, 0, 0)))
            else:
                x = prev - d*prev.dot(d)
            x.normalize(); y = d.cross(x); prev = x
            for k in range(seg):
                t = 2*math.pi*k/seg
                v.append(p + (x*math.cos(t) + y*math.sin(t))*radii[i])
        for i in range(n-1):
            for k in range(seg):
                l = (k+1) % seg
                f.append([i*seg+k, i*seg+l, (i+1)*seg+l, (i+1)*seg+k])
        if rnd is None: rnd = s.rng.random()
        s.add(v, f, mat, rnd, smooth=smooth)
        if cap:
            s.add(v[:seg], [list(range(seg))[::-1]], mat, rnd); s.add(v[-seg:], [list(range(seg))], mat, rnd)
    def beam(s, p0, p1, w, h, mat, up=(0, 0, 1), rnd=None, ext=0.0):
        """p0→p1 の角材 (w=横幅, h=up方向)"""
        p0 = Vector(p0); p1 = Vector(p1); d = (p1-p0); L = d.length; d.normalize()
        up = Vector(up); side = d.cross(up)
        if side.length < 1e-4: side = d.cross(Vector((1, 0, 0)))
        side.normalize(); u = side.cross(d).normalized()
        fr = Fr(p0 - d*ext, d, u, side)
        s.fbox(fr, 0, L+2*ext, -h/2, h/2, -w/2, w/2, mat, rnd)
    def sweep(s, prof, p0, p1, up, out, mat, rnd=None, caps=True, smooth=False, m0=0.0, m1=0.0):
        """断面 prof[(out,up)] を p0→p1 に押し出し. m0/m1: 端部の留め(out方向1に対する前後ずれ)"""
        p0 = Vector(p0); p1 = Vector(p1); up = Vector(up); out = Vector(out)
        d = (p1-p0).normalized(); n = len(prof)
        v = [p0 + out*o + up*h - d*(o*m0) for o, h in prof] + [p1 + out*o + up*h + d*(o*m1) for o, h in prof]
        f = [[i, (i+1) % n, n+(i+1) % n, n+i] for i in range(n)]
        # orient
        c = sum((Vector(x) for x in v), Vector())/len(v)
        q = f[0]; nn = (v[q[1]]-v[q[0]]).cross(v[q[2]]-v[q[0]])
        if nn.dot((v[q[0]]+v[q[2]])/2 - c) < 0: f = [x[::-1] for x in f]
        if rnd is None: rnd = s.rng.random()
        s.add(v, f, mat, rnd, smooth=smooth)
        if caps:
            s.add(v[:n], [list(range(n))], mat, rnd); s.add(v[n:], [list(range(n))[::-1]], mat, rnd)
    def ball(s, c, r, mat, seg=10, rings=6, sc=(1, 1, 1), rnd=None, smooth=True):
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((sc[0]*r, sc[1]*r, sc[2]*r, 1))
        prof = [(math.sin(math.pi*i/rings), -math.cos(math.pi*i/rings)) for i in range(rings+1)]
        prof[0] = (1e-5, -1); prof[-1] = (1e-5, 1)
        s.lathe(prof, seg, M, mat, rnd, smooth, cap=False)
    def merge(s, o, M=None):
        """別のMBを取り込む"""
        b = len(s.v)
        if M is None: s.v.extend(o.v)
        else: s.v.extend([tuple(M @ Vector(p)) for p in o.v])
        mp = [s.mi(n) for n in o.mats]
        flip = M is not None and M.to_3x3().determinant() < 0
        for f, m, r, u, sm in zip(o.f, o.m, o.r, o.uv, o.sm):
            g = [b+i for i in f]
            if flip: g.reverse(); u = u[::-1] if u else None
            s.f.append(g); s.m.append(mp[m]); s.r.append(r); s.uv.append(u); s.sm.append(sm)
    # -- output
    def mesh(s, name, origin=(0, 0, 0), uv=True, weld=0.0, sharp=None):
        me = bpy.data.meshes.new(name)
        o = np.array(origin, float)
        V = np.array(s.v, float).reshape(-1, 3) - o
        me.from_pydata(V.tolist(), [], s.f)
        for m in s.mats: me.materials.append(mat_get(m))
        n = len(s.f)
        me.polygons.foreach_set('material_index', np.array(s.m, np.int32))
        me.polygons.foreach_set('use_smooth', np.array(s.sm, bool))
        a = me.attributes.new('rnd', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.array(s.r, np.float32))
        for k, vals in s.extra.items():
            a = me.attributes.new(k, 'FLOAT', 'FACE'); a.data.foreach_set('value', np.array(vals, np.float32))
        if uv and n:
            Vw = np.array(s.v, float)
            lens = np.array([len(f) for f in s.f]); flat = np.concatenate([np.array(f) for f in s.f])
            st = np.zeros(n, int); st[1:] = np.cumsum(lens)[:-1]
            p0 = Vw[flat[st]]; p1 = Vw[flat[st+1]]; p2 = Vw[flat[st+2]]
            nr = np.cross(p1-p0, p2-p0)
            ax = np.argmax(np.abs(nr), axis=1); axl = np.repeat(ax, lens)
            P = Vw[flat]
            U = np.where(axl == 0, P[:, 1], P[:, 0]); W = np.where(axl == 2, P[:, 1], P[:, 2])
            uvs = np.stack([U, W], 1)
            for i, u in enumerate(s.uv):
                if u is not None: uvs[st[i]:st[i]+lens[i]] = u
            l = me.uv_layers.new(name='UVMap'); l.uv.foreach_set('vector', uvs.astype(np.float32).ravel())
        me.validate(clean_customdata=False)
        if sharp is not None: me.set_sharp_from_angle(angle=math.radians(sharp))
        me.update()
        return me
    def obj(s, name, coll, origin=(0, 0, 0), parent=None, **kw):
        me = s.mesh(name, origin, **kw)
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        coll_get(coll).objects.link(ob)
        if parent is not None: set_parent(ob, parent)
        return ob

WORLD = Fr((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))

def set_parent(ob, parent):
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_basis.inverted() if parent.parent is None else (parent.matrix_world.inverted())

def rotz(t): return Matrix.Rotation(t, 4, 'Z')
def TR(x, y, z=0): return Matrix.Translation((x, y, z))

# ------------------------------------------------------------------ collections
_colls = {}
def coll_get(path):
    """'親/子/孫' 形式でコレクションを取得または作成"""
    if path in _colls: return _colls[path]
    parts = path.split('/'); parent = bpy.context.scene.collection; cur = ''
    for p in parts:
        cur = f'{cur}/{p}' if cur else p
        if cur in _colls: parent = _colls[cur]; continue
        c = bpy.data.collections.new(p); parent.children.link(c); _colls[cur] = c; parent = c
    return parent

def empty(name, coll, loc=(0, 0, 0), size=0.5, typ='PLAIN_AXES', parent=None):
    e = bpy.data.objects.new(name, None); e.location = loc
    e.empty_display_type = typ; e.empty_display_size = size
    coll_get(coll).objects.link(e)
    if parent is not None: set_parent(e, parent)
    return e

# ------------------------------------------------------------------ materials
_mats = {}; _matdefs = {}
def mat_def(name):
    def deco(fn): _matdefs[name] = fn; return fn
    return deco
def mat_get(name):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    m.node_tree.nodes.clear()
    if name not in _matdefs: raise KeyError('material undefined: ' + name)
    _mats[name] = m
    _matdefs[name](NT(m.node_tree, m))
    return m

class NT:
    """ノードツリーを短く書くためのラッパ"""
    def __init__(s, tree, mat=None): s.t = tree; s.mat = mat; s._x = 0
    def node(s, typ, **props):
        n = s.t.nodes.new(typ)
        for k, v in props.items(): setattr(n, k, v)
        s._x += 1; n.location = ((s._x % 12)*200-1600, -(s._x//12)*260)
        return n
    def put(s, val, sock):
        if val is None: return
        if isinstance(val, bpy.types.NodeSocket): s.t.links.new(val, sock)
        elif isinstance(val, bpy.types.Node): s.t.links.new(val.outputs[0], sock)
        else:
            if sock.type == 'RGBA' and not hasattr(val, '__len__'): val = (val, val, val, 1)
            if sock.type == 'VECTOR' and not hasattr(val, '__len__'): val = (val, val, val)
            if sock.type == 'RGBA' and len(val) == 3: val = (*val, 1)
            sock.default_value = val
    def out(s, surf, disp=None, vol=None):
        o = s.node('ShaderNodeOutputMaterial'); s.put(surf, o.inputs['Surface'])
        if disp is not None: s.put(disp, o.inputs['Displacement'])
        if vol is not None: s.put(vol, o.inputs['Volume'])
        return o
    def coord(s, kind='Object'): return s.node('ShaderNodeTexCoord').outputs[kind]
    def pos(s): return s.node('ShaderNodeNewGeometry').outputs['Position']
    def geo(s, k): return s.node('ShaderNodeNewGeometry').outputs[k]
    def attr(s, name, out='Fac', typ='GEOMETRY'):
        n = s.node('ShaderNodeAttribute'); n.attribute_type = typ; n.attribute_name = name; return n.outputs[out]
    def rnd(s): return s.attr('rnd')
    def mapping(s, vec, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        n = s.node('ShaderNodeMapping'); s.put(vec, n.inputs['Vector'])
        s.put(scale, n.inputs['Scale']); n.inputs['Rotation'].default_value = rot; s.put(loc, n.inputs['Location'])
        return n.outputs[0]
    def noise(s, vec=None, scale=5, detail=2, rough=0.5, dist=0.0, out=0, dim='3D', w=None):
        n = s.node('ShaderNodeTexNoise', noise_dimensions=dim)
        if vec is not None: s.put(vec, n.inputs['Vector'])
        s.put(scale, n.inputs['Scale']); s.put(detail, n.inputs['Detail']); s.put(rough, n.inputs['Roughness'])
        s.put(dist, n.inputs['Distortion'])
        if w is not None: s.put(w, n.inputs['W'])
        return n.outputs[out]
    def voro(s, vec=None, scale=5, feature='F1', out='Distance', rand=1.0, dim='3D'):
        n = s.node('ShaderNodeTexVoronoi', feature=feature, voronoi_dimensions=dim)
        if vec is not None: s.put(vec, n.inputs['Vector'])
        s.put(scale, n.inputs['Scale']); s.put(rand, n.inputs['Randomness'])
        return n.outputs[out]
    def white(s, v, dim='1D', out='Value'):
        n = s.node('ShaderNodeTexWhiteNoise', noise_dimensions=dim)
        s.put(v, n.inputs['W'] if dim == '1D' else n.inputs['Vector']); return n.outputs[out]
    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.node('ShaderNodeMath', operation=op, use_clamp=clamp); s.put(a, n.inputs[0])
        if b is not None: s.put(b, n.inputs[1])
        if c is not None: s.put(c, n.inputs[2])
        return n.outputs[0]
    def vmath(s, op, a, b=None, scale=None, out=0):
        n = s.node('ShaderNodeVectorMath', operation=op); s.put(a, n.inputs[0])
        if b is not None: s.put(b, n.inputs[1])
        if scale is not None: s.put(scale, n.inputs['Scale'])
        return n.outputs['Value'] if out == 'Value' else n.outputs[0]
    def sep(s, v):
        n = s.node('ShaderNodeSeparateXYZ'); s.put(v, n.inputs[0]); return n.outputs
    def comb(s, x=0, y=0, z=0):
        n = s.node('ShaderNodeCombineXYZ'); s.put(x, n.inputs[0]); s.put(y, n.inputs[1]); s.put(z, n.inputs[2]); return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.node('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        inp = {i.identifier: i for i in n.inputs}
        s.put(f, inp['Factor_Float']); s.put(a, inp['A_Color']); s.put(b, inp['B_Color'])
        return [o for o in n.outputs if o.identifier == 'Result_Color'][0]
    def fmix(s, f, a, b):
        n = s.node('ShaderNodeMix', data_type='FLOAT')
        inp = {i.identifier: i for i in n.inputs}
        s.put(f, inp['Factor_Float']); s.put(a, inp['A_Float']); s.put(b, inp['B_Float'])
        return [o for o in n.outputs if o.identifier == 'Result_Float'][0]
    def ramp(s, f, stops, interp='LINEAR'):
        n = s.node('ShaderNodeValToRGB'); s.put(f, n.inputs[0]); cr = n.color_ramp; cr.interpolation = interp
        while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]; cr.elements[0].color = _c4(stops[0][1])
        for p, c in stops[1:]:
            e = cr.elements.new(p); e.color = _c4(c)
        return n.outputs[0]
    def rng(s, v, a, b, c=0.0, d=1.0, smooth=False, clamp=True):
        n = s.node('ShaderNodeMapRange', clamp=clamp)
        if smooth: n.interpolation_type = 'SMOOTHSTEP'
        for val, k in ((v, 0), (a, 1), (b, 2), (c, 3), (d, 4)): s.put(val, n.inputs[k])
        return n.outputs[0]
    def hsv(s, col, h=0.5, sa=1.0, v=1.0):
        n = s.node('ShaderNodeHueSaturation'); s.put(h, n.inputs['Hue']); s.put(sa, n.inputs['Saturation'])
        s.put(v, n.inputs['Value']); s.put(col, n.inputs['Color']); return n.outputs[0]
    def bump(s, h, strength=0.3, dist=0.02, normal=None):
        n = s.node('ShaderNodeBump'); s.put(strength, n.inputs['Strength']); s.put(dist, n.inputs['Distance'])
        s.put(h, n.inputs['Height'])
        if normal is not None: s.put(normal, n.inputs['Normal'])
        return n.outputs[0]
    def image(s, img, vec=None, interp='Linear', ext='REPEAT'):
        n = s.node('ShaderNodeTexImage', interpolation=interp, extension=ext); n.image = img
        if vec is not None: s.put(vec, n.inputs[0])
        return n
    def value(s, v, name=None):
        n = s.node('ShaderNodeValue'); n.outputs[0].default_value = v
        if name: n.name = n.label = name
        return n.outputs[0]
    def bsdf(s, col, rough=0.7, normal=None, metal=0.0, spec=None, emis=None, estr=None, alpha=None, trans=None, ior=None, coat=None):
        n = s.node('ShaderNodeBsdfPrincipled')
        s.put(col, n.inputs['Base Color']); s.put(rough, n.inputs['Roughness']); s.put(metal, n.inputs['Metallic'])
        if normal is not None: s.put(normal, n.inputs['Normal'])
        if spec is not None: s.put(spec, n.inputs['Specular IOR Level'])
        if emis is not None: s.put(emis, n.inputs['Emission Color']); s.put(1.0 if estr is None else estr, n.inputs['Emission Strength'])
        if alpha is not None: s.put(alpha, n.inputs['Alpha'])
        if trans is not None: s.put(trans, n.inputs['Transmission Weight'])
        if ior is not None: s.put(ior, n.inputs['IOR'])
        if coat is not None: s.put(coat, n.inputs['Coat Weight'])
        return n.outputs[0]
    def shmix(s, f, a, b):
        n = s.node('ShaderNodeMixShader'); s.put(f, n.inputs[0]); s.put(a, n.inputs[1]); s.put(b, n.inputs[2]); return n.outputs[0]
    def shadd(s, a, b):
        n = s.node('ShaderNodeAddShader'); s.put(a, n.inputs[0]); s.put(b, n.inputs[1]); return n.outputs[0]
    def emit(s, col, strength=1.0):
        n = s.node('ShaderNodeEmission'); s.put(col, n.inputs[0]); s.put(strength, n.inputs[1]); return n.outputs[0]
    def translucent(s, col, normal=None):
        n = s.node('ShaderNodeBsdfTranslucent'); s.put(col, n.inputs[0])
        if normal is not None: s.put(normal, n.inputs['Normal'])
        return n.outputs[0]
    def transp(s, col=(1, 1, 1, 1)):
        n = s.node('ShaderNodeBsdfTransparent'); s.put(col, n.inputs[0]); return n.outputs[0]
    def group(s, ng, **inp):
        n = s.node('ShaderNodeGroup'); n.node_tree = ng
        for k, v in inp.items(): s.put(v, n.inputs[k])
        return n

def _c4(c):
    if not hasattr(c, '__len__'): return (c, c, c, 1)
    return tuple(c) if len(c) == 4 else (*c, 1)

# ------------------------------------------------------------------ intervals
def subtract(iv, cuts):
    """区間 [a,b] から cuts を除く"""
    out = [iv]
    for c0, c1 in cuts:
        nx = []
        for a, b in out:
            if c1 <= a or c0 >= b: nx.append((a, b)); continue
            if c0 > a: nx.append((a, c0))
            if c1 < b: nx.append((c1, b))
        out = nx
    return [(a, b) for a, b in out if b-a > 1e-4]
