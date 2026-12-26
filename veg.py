"""植生: 葉のかたまり(丸い法線)で塗り絵のような木を作り, インスタンスで配置する"""
from site_build import *
from terrain import fbm, ss
from mats import simple, paint, grime
PC = '90_素材'; VC = '50_植生'
UP = np.array([0, 0, 1.0])
def nz(v): return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-9)

# ================================================================ 材質
def leafmat(name, dark, mid, light, tr=0.30, hue=0.022, val_=0.16, ee=0.50, na=1.0, nd=1.0):
    """ee=EEVEE での明るさ, na=夜の青い環境光の量, nd=夜の葉色の明るさ"""
    @mat_def(name)
    def f(g):
        t = g.attr('tint'); r = g.rnd(); o = g.node('ShaderNodeObjectInfo').outputs['Random']
        c = g.ramp(g.math('ADD', t, g.math('MULTIPLY', g.math('SUBTRACT', r, 0.5), 0.26)), [(0.08, dark), (0.45, mid), (0.88, light)])
        c = g.hsv(c, g.rng(o, 0, 1, 0.5-hue, 0.5+hue), g.rng(g.white(o), 0, 1, 0.98, 1.20), g.rng(g.white(g.math('ADD', o, 3.7)), 0, 1, 1-val_, 1+val_))
        b = g.geo('Backfacing'); fac = g.math('ADD', tr, g.math('MULTIPLY', b, 1-2*tr))
        if nd != 1.0: c = g.hsv(c, 0.5, 1.0, g.math('SUBTRACT', 1.0, g.math('MULTIPLY', g.group(ctrl.group()).outputs['夜'], 1.0-nd)))
        # EEVEE は葉どうしの細かな影が出にくく明るくなるため, 出力を分けて明るさをそろえる
        for tgt, col in (('CYCLES', c), ('EEVEE', g.hsv(c, 0.5, 1.03, g.rng(t, 0.08, 0.85, ee*0.70, ee*1.35)))):
            amb = ambient(g, na if tgt == 'CYCLES' else na*.9/ee); d = g.node('ShaderNodeBsdfDiffuse'); g.put(col, d.inputs[0]); tl = g.node('ShaderNodeBsdfTranslucent'); g.put(g.hsv(col, 0.49, 1.05, 1.12), tl.inputs[0])
            sh = g.shadd(g.shmix(fac, d.outputs[0], tl.outputs[0]), g.emit(g.vmath('MULTIPLY', col, amb), 1.0)); ot = g.out(haze_(g, sh)); ot.target = tgt; ot.label = tgt+' 用'
            if 'Thickness' in ot.inputs: g.put(g.value(0.0), ot.inputs['Thickness'])
    return f
haze_ = site_mats.haze
def ambient(g, na=1.0):
    """葉どうしの影が沈みすぎないよう足す環境光 (昼/夕/夜)"""
    v = g.group(ctrl.group()); c = None
    for k, col in (('昼', (.26, .28, .32)), ('夕', (.31, .26, .13)), ('夜', (.07*na, .09*na, .50*na))): e = g.vmath('SCALE', col, scale=v.outputs[k]); c = e if c is None else g.vmath('ADD', c, e)
    return c
leafmat('葉_広葉', C(52, 112, 56), C(100, 180, 84), C(166, 224, 118)); leafmat('葉_明', C(72, 136, 56), C(134, 202, 86), C(196, 228, 126), nd=.72); leafmat('葉_白樺', C(94, 150, 58), C(158, 212, 86), C(212, 236, 128), 0.42, nd=.72)
leafmat('葉_モミ', C(17, 52, 40), C(36, 88, 64), C(80, 136, 98), 0.22, 0.014, 0.12, na=.8); leafmat('葉_針葉', C(42, 92, 68), C(80, 138, 102), C(130, 178, 132), 0.15, na=.5); leafmat('葉_低木', C(62, 120, 54), C(120, 186, 84), C(184, 218, 120), na=.75); leafmat('葉_つた', C(64, 122, 50), C(120, 188, 78), C(184, 220, 116), 0.3, ee=0.29, na=.38)
leafmat('葉_遠景', C(60, 118, 70), C(104, 170, 96), C(156, 206, 124), 0.2, 0.03, 0.2)
leafmat('草_湿地', C(52, 104, 42), C(108, 168, 60), C(176, 212, 100), 0.35, 0.016, 0.10, ee=0.82, na=.55, nd=.5); leafmat('草_葦', C(70, 124, 54), C(116, 172, 74), C(176, 206, 116), 0.35, 0.02, 0.12, ee=0.82, na=.55, nd=.5); leafmat('草_芝', C(66, 104, 40), C(114, 150, 60), C(164, 184, 92), 0.35, 0.015, 0.08, ee=0.9, na=.6, nd=.7); leafmat('草_枯', C(150, 132, 84), C(186, 168, 112), C(216, 202, 150), 0.35, 0.015, 0.1, ee=0.9, na=.5, nd=.6)
for n_, c_, v_ in [('花_紫', C(134, 96, 168), C(170, 130, 196)), ('花_橙', C(222, 126, 76), C(236, 164, 110)), ('花_白', C(240, 238, 226), C(226, 222, 236)), ('花_黄', C(238, 206, 74), C(226, 186, 54)), ('花_薄紅', C(228, 160, 172), C(240, 190, 196))]: leafmat(n_, tuple(q*.62 for q in c_[:3])+(1,), c_, v_, .35, .012, .06, ee=.8)
@mat_def('樹皮')
def _(g):
    v = g.coord(); st = g.noise(g.mapping(v, (5, 5, 1.1)), 2.0, 5, 0.62); c = g.ramp(st, [(0.3, C(62, 50, 40)), (0.5, C(104, 88, 68)), (0.72, C(142, 126, 100))]); c = g.mix(g.rng(g.noise(v, 0.8, 4), 0.5, 0.68, 0, 0.6), c, C(84, 98, 54)); g.out(haze_(g, g.bsdf(c, 0.9, g.bump(st, 0.5, 0.03), spec=0.15)))
@mat_def('樹皮_白')
def _(g):
    v = g.coord(); st = g.noise(g.mapping(v, (2, 2, 9)), 2.0, 4, 0.6); c = g.mix(g.rng(st, 0.55, 0.68, 0, 0.8), C(212, 204, 180), C(92, 80, 66)); g.out(haze_(g, g.bsdf(c, 0.85, spec=0.15)))

# ================================================================ 葉のメッシュ
class Fol:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.V = []; s.N = []; s.T = []; s.R = []; s.M = []; s.mb = MB(seed)
    fine = False; cres = (7, 5)
    def leaves(s, P, N, size, tint, mat, asp=0.62, tilt=0.75, rnd=None, up=None):
        """P,N:(n,3). 菱形の葉をNのまわりに散らす. 陰影の法線はN"""
        n = len(P); r = s.r
        if n == 0: return
        fn = nz(N+r.normal(0, tilt, (n, 3))*0.62); a = r.normal(0, 1, (n, 3)); 
        if up is not None: a = a*0.6+up
        t = nz(a-fn*(a*fn).sum(1)[:, None]); b = np.cross(fn, t); L = (size*r.uniform(0.7, 1.3, n))[:, None] if np.isscalar(size) else (size*r.uniform(0.8, 1.2, n))[:, None]; k = L*asp*0.5
        T_ = np.broadcast_to(tint, (n,)).astype(float); R_ = r.random(n) if rnd is None else np.broadcast_to(rnd, (n,)).astype(float)
        if s.fine:
            f_ = fn*L*.10; a0, a1 = P-t*L*.5-f_*.3, P+t*L*.5-f_*.8; nn = nz(N)
            for q in (1, -1): s.V.append(np.stack([a0, P+b*k*q*.92-t*L*.20+f_, P+b*k*q*.74+t*L*.16+f_*.8, a1][::q], 1)); s.N.append(nz(nn-b*q*.22)); s.T.append(T_+(.05 if q > 0 else -.03)); s.R.append(R_); s.M += [mat]*n
            return
        s.V.append(np.stack([P-t*L*0.5, P+b*k-t*L*0.04, P+t*L*0.5, P-b*k-t*L*0.04], 1)); s.N.append(nz(N)); s.T.append(T_); s.R.append(R_); s.M += [mat]*n
    def blob(s, c, R, n, size, mat, crown=None, others=(), tb=0.0, core=True, lo=-0.55, asp=0.62):
        r = s.r; c = np.array(c, float); R = np.array(R, float); d = nz(r.normal(0, 1, (int(n*1.5), 3))); d = d[d[:, 2] > lo-r.random(len(d))*0.35][:n]; P = c+d*R*r.uniform(0.80, 1.06, (len(d), 1)); keep = np.ones(len(P), bool)
        for c2, R2 in others: keep &= (((P-c2)/(np.array(R2)*0.80))**2).sum(1) > 1
        P, d = P[keep], d[keep]; N = nz(d/R*R.mean())
        if crown is not None: cc, cr = crown; q = nz((P-cc)/cr); N = nz(N*0.62+q*0.38); out = np.clip((((P-cc)/cr)**2).sum(1)**0.5, 0, 1.2)
        else: out = 1.0
        t = 0.10+0.42*(d[:, 2]*0.5+0.5)+0.30*np.clip(out, 0, 1)**2*(d[:, 2]*0.35+0.65)+tb; s.leaves(P, N, size, t, mat, asp)
        if core:                                                  # 隙間から空が見えないよう暗い芯を入れる
            m = MB(1); m.ball((0, 0, 0), 1, mat, *s.cres); V = np.array(m.v); F = m.f
            for f in F:
                q = V[f]; q = q if len(q) == 4 else np.concatenate([q, q[-1:]]); s.V.append((c+q*R*0.74)[None]); s.N.append(nz(q.mean(0)*np.array([1, 1, 1.0]))[None]); s.T.append(np.array([0.10])); s.R.append(np.array([0.5])); s.M.append(mat)
    def out(s, name, coll):
        mb = s.mb; nb = len(mb.v); V = np.concatenate(s.V) if s.V else np.zeros((0, 4, 3)); nl = len(V); verts = np.concatenate([np.array(mb.v).reshape(-1, 3), V.reshape(-1, 3)]); F = mb.f+(np.arange(nl*4).reshape(-1, 4)+nb).tolist()
        me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], F); mats = list(mb.mats); 
        for m in dict.fromkeys(s.M): 
            if m not in mats: mats.append(m)
        for m in mats: me.materials.append(mat_get(m))
        ix = {m: i for i, m in enumerate(mats)}; me.polygons.foreach_set('material_index', np.array(mb.m+[ix[m] for m in s.M], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        nb_f = len(mb.f); a = me.attributes.new('rnd', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.concatenate([np.array(mb.r, float)]+s.R).astype(np.float32)); a = me.attributes.new('tint', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.concatenate([np.full(nb_f, 0.5)]+s.T).astype(np.float32)); me.update()
        nv = np.zeros(len(verts)*3, np.float32); me.vertices.foreach_get('normal', nv); nv = nv.reshape(-1, 3)
        if nl: nv[nb:] = np.repeat(np.concatenate(s.N), 4, 0)
        me.normals_split_custom_set_from_vertices(nv.tolist()); o = bpy.data.objects.new(name, me); coll_get(coll).objects.link(o); return o

def limb(f, p0, p1, r0, r1, mat, bend=0.12, n=5):
    p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1-p0); k = f.r.normal(0, bend*L*0.5, 3); k[2] = abs(k[2])*0.5; f.mb.tube([p0+(p1-p0)*t+k*4*t*(1-t) for t in np.linspace(0, 1, n)], [r0+(r1-r0)*t for t in np.linspace(0, 1, n)], 7, mat, cap=False)

def broadleaf(seed, H=14, Rx=5.2, base=0.28, nb=26, leaf=0.42, nl=430, mat='葉_広葉', bark='樹皮', tr=0.26, blobR=0.40, flat=0.74, stems=1, tb=0.0, core=True, asp=0.62, lod=0):
    f = Fol(seed); r = f.r; f.cres = (6, 4) if lod else (7, 5); cz = H*(base+(1-base)*0.5); cr = np.array([Rx, Rx*0.94, H*(1-base)*0.5]); cc = np.array([0, 0, cz]); B = []
    for i in range(nb):                                           # 樹冠=ひしゃげた球の集まり
        u = (i+0.5)/nb; z = 1-1.72*u; a = i*2.39996+r.normal(0, 0.25); q = math.sqrt(max(0, 1-z*z)); rad = r.uniform(0.56, 0.80); d = np.array([q*math.cos(a), q*math.sin(a), z]); R = Rx*blobR*r.uniform(0.74, 1.22)*(1-0.22*max(0, z)); B.append((cc+d*cr*rad, np.array([R, R, R*flat])))
    B.append((cc+np.array([0, 0, -0.1*H*(1-base)]), cr*0.52))
    for i, (c, R) in enumerate(B): f.blob(c, R, int(nl*(R[0]/(Rx*blobR))**2) if i < nb else 60, leaf, mat, (cc, cr), [b for j, b in enumerate(B) if j != i and j < nb], tb, core, asp=asp)
    fk = H*base*r.uniform(0.75, 1.0)
    if lod: f.mb.tube([(0, 0, -.5), (0, 0, fk*.5), (0, 0, H*.45)], [tr*1.5, tr, tr*.5], 5, bark, cap=False); return f
    for s_ in range(stems):
        a = 2*math.pi*s_/stems+r.random(); o = np.array([math.cos(a), math.sin(a), 0])*(0.35 if stems > 1 else 0); t = tr*(0.72 if stems > 1 else 1); top = np.array([o[0]*3.2+r.normal(0, .15), o[1]*3.2+r.normal(0, .15), fk]); f.mb.tube([o*1.0+np.array([0, 0, -0.5]), o+np.array([0, 0, 0.12]), o*1.5+np.array([0, 0, fk*0.45]), top], [t*1.7, t*1.25, t, t*0.82], 9, bark, cap=False)
        for k in range(5 if stems == 1 else 3):
            b = B[int(r.integers(int(nb*0.25), nb))][0]; m1 = top+(b-top)*0.55; limb(f, top, b, t*0.60, t*0.16, bark); [limb(f, m1, B[int(r.integers(0, nb))][0]*0.5+m1*0.5, t*0.28, t*0.08, bark, 0.1, 4) for _ in range(1)]
    return f
def birch(seed, H=18):
    f = Fol(seed); r = f.r; n = 30; mat = '葉_白樺'; B = []
    f.mb.tube([(0, 0, -.5), (0, 0, .2), (.1, .05, H*.35), (-.12, .1, H*.7), (0, 0, H*.93)], [.26, .19, .15, .09, .02], 8, '樹皮_白', cap=False)
    for i in range(n):
        z = 0.30+0.68*(i+.5)/n; a = i*2.39996+r.normal(0, .3); w = 2.9*math.sin(min(1, (1.03-z)/0.62)*math.pi/2)**0.9*r.uniform(.55, 1.0); c = np.array([math.cos(a)*w, math.sin(a)*w, H*z+r.normal(0, .3)]); R = r.uniform(.85, 1.35)*(1.12-z*.42); B.append((c, np.array([R, R, R*1.02]))); z0 = max(H*.2, c[2]-1.8-w*.5); limb(f, (0, 0, z0), c, .055, .014, '樹皮_白', .1, 4)
    cc = np.array([0, 0, H*.62]); cr = np.array([3.4, 3.4, H*.42])
    for i, (c, R) in enumerate(B): f.blob(c, R, 250, .27, mat, (cc, cr), [b for j, b in enumerate(B) if j != i], .06, False, -.8, .7)
    return f
def conifer(seed, H=20, R=3.6, base=0.10, wh=26, br=8, mat='葉_針葉', cards=9, tr=.24, droop=.28, gap=0.0, size=1.0):
    f = Fol(seed); r = f.r; f.mb.tube([(0, 0, -.5), (0, 0, .3), (0, 0, H*.5), (0, 0, H*.985)], [tr*1.5, tr, tr*.6, .02], 8, '樹皮', cap=False)
    nt = int(wh*br*.80); g0 = r.random()*6.283
    for i in range(nt):
        t = ((i+.5)/nt)**1.18; z = H*(base+(1-base)*t**.94)+r.normal(0, .05); 
        for k in (0,):
            if r.random() < gap: continue
            L = R*(1-t)**.86*r.uniform(.80, 1.10)+.16; a = g0+i*2.39996+r.normal(0, .22); l = L; d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); n = max(3, int(cards*(l/R)**.6)); u = (np.arange(n)+.6)/n; P = np.outer(u*l, d); P[:, 2] = z+l*(.10*u-droop*u**2)+.10*l*np.maximum(0, u-.75); w = (l*.30*(1-u*.62)+.14)*size
            f.mb.cyl((0, 0, z-.05), tuple(P[-1]*[1, 1, 1]), .035*(1-t)+.012, .008, 4, '樹皮', smooth=True, cap=False) if i % 6 == 0 else None
            hg = np.repeat(P, 2, 0)+r.normal(0, .06, (len(P)*2, 3))*[1, 1, .4]+np.outer(r.uniform(-1, 1, len(P)*2)*.30*l*np.repeat(1-u*.7, 2), sd); m = len(hg); dn = nz(np.tile(d*.42, (m, 1))+np.outer(r.normal(0, .35, m), sd)+[0, 0, -1.0]); hl = np.repeat(.30+.30*l*(1-u*.55)*.62, 2)*size; wv = nz(np.outer(r.normal(0, 1, m), d)+np.outer(r.choice([-1, 1], m), sd)); hw = (hl*.30)[:, None]; f.V.append(np.stack([hg, hg+dn*(hl*.45)[:, None]+wv*hw, hg+dn*hl[:, None], hg+dn*(hl*.45)[:, None]-wv*hw], 1)); f.N.append(nz(d*.85+UP*.35+r.normal(0, .12, (m, 3)))); f.T.append(np.repeat(.10+.36*u, 2)+.22*t+r.normal(0, .06, m)); f.R.append(r.random(m)); f.M += [mat]*m
            for s_ in (-1, 1, 0):
                m = len(P); tdir = nz(d*.75+sd*s_*.85+np.array([0, 0, -.16-.1*abs(s_)])); tip = P+tdir*(w*1.25)[:, None]; b = nz(np.cross(tdir, UP)); hw = (w*.34)[:, None]; mid = P+tdir*(w*.62)[:, None]+np.array([0, 0, .05]); q = np.stack([P, mid+b*hw, tip, mid-b*hw], 1); f.V.append(q); N = nz(d*.55+UP*.75+r.normal(0, .10, (m, 3))); f.N.append(N); f.T.append(.18+.42*u+.25*t+r.normal(0, .06, m)); f.R.append(r.random(m)); f.M += [mat]*m
    return f
def fir(seed, H=21, R=3.7, base=.05, nb=235, mat='葉_モミ', dark=-.04):
    """近くで見ても崩れない針葉樹: 枝→小枝→葉束"""
    f = Fol(seed); r = f.r; f.mb.tube([(0, 0, -.5), (0, 0, .3), (0, 0, H*.5), (0, 0, H*.985)], [.40, .27, .16, .02], 9, '樹皮', cap=False); g0 = r.random()*6.283
    Pn, Dn, Nn, Tn, Qn = [], [], [], [], []
    for i in range(nb):
        t = ((i+.5)/nb)**1.15; z = H*(base+(1-base)*t**.94)+r.normal(0, .06); l = R*(1-t)**.84*r.uniform(.74, 1.12)+.18; a = g0+i*2.39996+r.normal(0, .24); d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); ax = lambda u: np.array([0, 0, z])+d*u*l+UP*l*(.12*u-.40*u*u+.13*max(0, u-.7))
        f.mb.tube([ax(u) for u in (0, .35, .7, .97)], [.012+.040*(1-t), .010+.026*(1-t), .008+.012*(1-t), .005], 4, '樹皮', cap=False)
        for u in np.linspace(.22, 1.0, max(4, int(l/.21))):
            for s_ in (-1, 1):
                tw = (.40*l*(1-.68*u)+.13)*r.uniform(.75, 1.15); td = nz(d*.62+sd*s_*.92+UP*(-.20-.28*r.random())); m = max(2, int(tw/.105)); q = (np.arange(m)+.6)/m; Qn.append(q); pp = ax(u)+np.outer(q*tw, td)-np.outer(q*q*tw*.22, UP); Pn.append(pp+r.normal(0, .02, (m, 3))); Dn.append(nz(np.tile(td, (m, 1))+r.normal(0, .42, (m, 3))-UP*.18)); Nn.append(nz(np.tile(d*.55+UP*.80, (m, 1))+r.normal(0, .16, (m, 3)))); Tn.append(dark+.16+.34*u+.22*q+.16*t+r.normal(0, .05, m))
    P, D, N, T = map(np.concatenate, (Pn, Dn, Nn, Tn)); m = len(P); b = nz(np.cross(D, N)); i_ = np.arange(m); qn = np.concatenate(Qn)
    for sg, step in ((-1, 1), (1, 1), (0, 3)):                                                 # 小枝の左右に細い葉束を互い違いに + 芯
        j = i_ % step == 0; n = j.sum(); L = (r.uniform(.17, .30, n)*(1.12-.45*qn[j]) if sg else r.uniform(.30, .42, n))[:, None]; w_ = .024 if sg else .030; k = r.uniform(.65, 1.35, n)[:, None]*sg
        Q = P[j]+D[j]*(sg*.026+r.normal(0, .012, n)[:, None]); e = nz(D[j]+b[j]*k+N[j]*r.normal(.05, .16, n)[:, None]); c = nz(np.cross(e, N[j])); f.V.append(np.stack([Q-e*L*.06, Q+c*w_+e*L*.30, Q+e*L, Q-c*w_+e*L*.30], 1)); f.N.append(nz(N[j]+b[j]*sg*.25)); f.T.append(T[j]+(.10 if sg else -.06)); f.R.append(r.random(n)); f.M += [mat]*n
    return f
def bush(seed, R=1.0, H=1.1, nb=9, nl=150, leaf=.17, mat='葉_低木', flower=None, nf=26, fs=.13):
    f = Fol(seed); r = f.r; f.fine = True; leaf *= .80; nl = int(nl*1.35); cc = np.array([0, 0, H*.38]); cr = np.array([R, R, H*.66]); B = [(cc, cr*.62)]
    for i in range(nb): u = (i+.5)/nb; z = 1-1.25*u; a = i*2.39996+r.normal(0, .3); q = math.sqrt(max(0, 1-z*z)); d = np.array([q*math.cos(a), q*math.sin(a), z]); rr = R*r.uniform(.34, .50); B.append((cc+d*cr*.64, np.array([rr, rr, rr*.82])))
    for i, (c, q) in enumerate(B): f.blob(c, q, nl, leaf, mat, (cc, cr), [b for j, b in enumerate(B) if j != i], .04, True, -.6)
    if flower:
        for k in range(nf):
            d = nz(r.normal(0, 1, 3)+np.array([0, 0, .5])); p = cc+d*cr*r.uniform(.94, 1.08); n = 11; o = nz(r.normal(0, 1, (n, 3))+d*.8); f.leaves(p+o*fs*.42, o, fs*.62, .55+.4*r.random(n), flower, .85)
    return f
def thicket(seed, Rx=1.5, Ry=1.15, H=1.3, nb=13, nl=120, leaf=.19, mat='葉_低木', shoots=16, lod=0):
    """大小の房がつながった不揃いな茂み + 飛び出す若枝"""
    f = Fol(seed); r = f.r; f.cres = (6, 4)
    if lod: nb, nl, leaf, shoots = 6, 34, leaf*2.3, 3
    cc = np.array([0, 0, H*.30]); cr = np.array([Rx, Ry, H*.85]); B = []
    for i in range(nb): a = i*2.39996+r.normal(0, .4); q = math.sqrt((i+.35)/nb)*r.uniform(.72, 1.05); x, y = Rx*q*math.cos(a)*.80, Ry*q*math.sin(a)*.80; R = r.uniform(.30, .62)*(1.12-.45*q)*(1.35 if lod else 1); h = H*(1-.62*q*q)*r.uniform(.62, 1.08); B.append((np.array([x, y, max(.12, h-R*.8)]), np.array([R*1.08, R, R*r.uniform(.72, 1.0)])))
    for i, (c, q) in enumerate(B): f.blob(c, q, int(nl*(q[0]/.45)**1.7), leaf, mat, (cc, cr), [b for j, b in enumerate(B) if j != i], .05+r.normal(0, .05), True, -.7)
    for _ in range(shoots):
        c, q = B[int(r.integers(0, nb))]; d = nz(r.normal(0, .55, 3)+np.array([0, 0, 1.0])+np.array([c[0], c[1], 0])*.35); L = r.uniform(.28, .62); n = 11; t = np.linspace(.0, 1, n); p = c+d*q*.85+np.outer(t*L, d)+np.outer(t**2*L*.25, nz(np.array([d[0], d[1], -.4]))); f.leaves(p+r.normal(0, .03, (n, 3)), nz(np.tile(d*.4+UP*.7, (n, 1))+r.normal(0, .35, (n, 3))), leaf*.85, .42+.40*t, mat, .5, .8)
    return f
def weeds(seed, R=.8, H=1.2, n=34, mat='草_葦', flower=None, spike=None, leaf='葉_低木'):
    """背の高い草むら/花"""
    f = Fol(seed); r = f.r; f.fine = True
    for k in range(n):
        a = r.random()*6.283; q = R*math.sqrt(r.random()); x, y = q*math.cos(a), q*math.sin(a); h = H*r.uniform(.6, 1.1)*(1-.35*(q/R)**2); ln = r.normal(0, .16, 2)+np.array([x, y])*.18; tt = np.linspace(.08, .86, 9); P = np.array([[x+ln[0]*t*t*h, y+ln[1]*t*t*h, h*t] for t in tt])+r.normal(0, .035, (9, 3)); N = np.tile(nz(np.array([ln[0]+x*.5, ln[1]+y*.5, .9])), (9, 1)); f.leaves(P, N, .19*H, .12+.70*tt, leaf, .36, .8, up=np.array([0, 0, 1.0])); f.mb.cyl((x, y, 0), (x+ln[0]*h, y+ln[1]*h, h), .006, .003, 3, leaf, smooth=True, cap=False)
        if spike and k % 3 == 0:
            m = 40; t = np.linspace(.70, 1.24, m); b = r.random(m)*6.283; w = .052*(1.27-t)/.5+.008; f.leaves(np.stack([x+ln[0]*h+w*np.cos(b), y+ln[1]*h+w*np.sin(b), h*t], 1), nz(np.stack([np.cos(b), np.sin(b), np.full(m, .5)], 1)), .058, .35+.6*r.random(m), spike, .85)
        if flower and k % 3 == 1:
            for j in range(2): m = 8; b = np.arange(m)*.785+r.random(); c = np.array([x+ln[0]*h+r.normal(0, .05), y+ln[1]*h+r.normal(0, .05), h*(1.03-.10*j)]); f.leaves(c+np.stack([np.cos(b), np.sin(b), b*0+.25], 1)*.036, nz(np.stack([np.cos(b)*.4, np.sin(b)*.4, b*0+1], 1)), .062, .6+.3*r.random(m), flower, .7, .25, up=np.stack([np.cos(b), np.sin(b), b*0], 1)*3)
    return f
def blades(seed, R=.42, H=.55, n=46, w=.026, mat='草_湿地', lean=.34, plume=None, dome=.5):
    """草の株: 1枚=四角+三角"""
    f = Fol(seed); r = f.r; m = f.mb; tn = []; 
    a = r.random(n)*6.283; q = R*np.sqrt(r.random(n)); X = np.stack([q*np.cos(a), q*np.sin(a)], 1); h = H*r.uniform(.55, 1.08, n)*(1-dome*(q/R)**2); ln = X/R*lean*.8+r.normal(0, lean*.45, (n, 2)); th = r.random(n)*6.283; V = []; N = []; F = []; T = []; Rn = []; M = []; TV = []
    for i in range(n):
        x, y = X[i]; l = ln[i]*h[i]; c, s_ = math.cos(th[i])*w*.5, math.sin(th[i])*w*.5; b = len(V); V += [(x-c, y-s_, -.04), (x+c, y+s_, -.04), (x+l[0]*.36+c*.85, y+l[1]*.36+s_*.85, h[i]*.58), (x+l[0]*.36-c*.85, y+l[1]*.36-s_*.85, h[i]*.58), (x+l[0], y+l[1], h[i])]; TV += [.02, .02, .46, .46, .92]; nn = nz(np.array([ln[i][0]*.8, ln[i][1]*.8, .85])); N += [nn]*5; F += [[b, b+1, b+2, b+3], [b+3, b+2, b+4]]; T += [.12, .72]; rd = r.random(); Rn += [rd, rd]; M += [mat, mat]
        if plume and i % 4 == 0:
            for k in range(5): z = h[i]*(.92+.10*k); a2 = r.random()*6.283; b = len(V); p = np.array([x+l[0]*(z/h[i])**1.6, y+l[1]*(z/h[i])**1.6, z]); e = np.array([math.cos(a2)*.05, math.sin(a2)*.05, .06]); V += [tuple(p), tuple(p+e*.6+[.02, 0, 0]), tuple(p+e*1.6), tuple(p+e*.6-[.02, 0, 0])]; N += [nn]*4; TV += [.8]*4; F += [[b, b+1, b+2, b+3]]; T += [.8]; Rn += [rd]; M += [plume]
    f.raw = (np.array(V), F, np.array(N), T, Rn, M, TV); return f
def out_raw(f, name, coll):
    V, F, N, T, R, M = f.raw[:6]; TV = f.raw[6] if len(f.raw) > 6 else None; me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F); ms = list(dict.fromkeys(M)); [me.materials.append(mat_get(x)) for x in ms]; me.polygons.foreach_set('material_index', np.array([ms.index(x) for x in M], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for k, v, dm in (('rnd', R, 'FACE'), ('tint', T if TV is None else TV, 'FACE' if TV is None else 'POINT')): a = me.attributes.new(k, 'FLOAT', dm); a.data.foreach_set('value', np.array(v, np.float32))
    me.update(); me.normals_split_custom_set_from_vertices(N.tolist()); o = bpy.data.objects.new(name, me); coll_get(coll).objects.link(o); return o

# ================================================================ ジオメトリノード
def gn_new(name, ins, outs=(('ジオメトリ', 'NodeSocketGeometry'),)):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree'); ng.is_modifier = True
    for n, t, *d in ins:
        s = ng.interface.new_socket(n, in_out='INPUT', socket_type=t)
        if d: s.default_value = d[0]
    for n, t in outs: ng.interface.new_socket(n, in_out='OUTPUT', socket_type=t)
    N = lambda typ, **k: (lambda x: ([setattr(x, a, b) for a, b in k.items()], x)[1])(ng.nodes.new(typ)); return ng, N, N('NodeGroupInput'), N('NodeGroupOutput'), ng.links.new
_gn = {}
def panel_value(ng, name, expr):
    v = ng.nodes.new('ShaderNodeValue'); v.name = v.label = name; ctrl.drv(v.outputs[0], 'default_value', expr); return v.outputs[0]
def gn_wind():
    """木の素材に付ける: 高い所ほど大きく揺れる"""
    if 'w' in _gn: return _gn['w']
    ng, N, i, o, L = gn_new('風揺れ', [('ジオメトリ', 'NodeSocketGeometry'), ('揺れ幅', 'NodeSocketFloat', 0.05), ('高さ', 'NodeSocketFloat', 12.0), ('葉のざわめき', 'NodeSocketFloat', 0.03)]); _gn['w'] = ng
    def M(op, a, b=None, c=None):
        n = N('ShaderNodeMath', operation=op)
        for k, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    p = N('GeometryNodeInputPosition').outputs[0]; s = N('ShaderNodeSeparateXYZ'); L(p, s.inputs[0]); x, y, z = s.outputs; ivp = N('GeometryNodeIsViewport'); sv = N('GeometryNodeSwitch', input_type='FLOAT'); L(ivp.outputs[0], sv.inputs[0]); sv.inputs[1].default_value = 1.0; L(panel_value(ng, 'ビューで木が揺れる', 'vw'), sv.inputs[2]); wind = M('MULTIPLY', panel_value(ng, '風', 'wind'), sv.outputs[0]); t = panel_value(ng, '時計', 'frame/24'); h = M('POWER', M('MAXIMUM', M('DIVIDE', z, i.outputs['高さ']), 0.0), 1.6)
    amp = M('MULTIPLY', M('MULTIPLY', i.outputs['揺れ幅'], h), wind); sx = M('ADD', M('SINE', M('ADD', M('MULTIPLY', t, 1.25), M('MULTIPLY', z, 0.18))), M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', t, 2.9), M('MULTIPLY', x, 0.5))), 0.35)); sy = M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', t, 0.93), M('MULTIPLY', y, 0.3))), 0.6)
    c = N('ShaderNodeCombineXYZ'); L(M('MULTIPLY', M('ADD', sx, 0.5), amp), c.inputs[0]); L(M('MULTIPLY', sy, amp), c.inputs[1])
    no = N('ShaderNodeTexNoise', noise_dimensions='4D'); L(p, no.inputs['Vector']); L(M('MULTIPLY', t, 1.1), no.inputs['W']); no.inputs['Scale'].default_value = 0.9; no.inputs['Detail'].default_value = 0.0; v = N('ShaderNodeVectorMath', operation='SUBTRACT'); L(no.outputs['Color'], v.inputs[0]); v.inputs[1].default_value = (0.5, 0.5, 0.5); v2 = N('ShaderNodeVectorMath', operation='SCALE'); L(v.outputs[0], v2.inputs[0]); L(M('MULTIPLY', M('MULTIPLY', i.outputs['葉のざわめき'], 6.0), M('MULTIPLY', wind, M('MINIMUM', M('MULTIPLY', h, 3.0), 1.0))), v2.inputs['Scale'])
    ad = N('ShaderNodeVectorMath', operation='ADD'); L(c.outputs[0], ad.inputs[0]); L(v2.outputs[0], ad.inputs[1]); sp = N('GeometryNodeSetPosition'); L(i.outputs[0], sp.inputs['Geometry']); L(ad.outputs[0], sp.inputs['Offset'])
    cmp_ = N('FunctionNodeCompare', data_type='FLOAT', operation='GREATER_THAN'); L(wind, cmp_.inputs[0]); cmp_.inputs[1].default_value = 0.001; sw = N('GeometryNodeSwitch', input_type='GEOMETRY'); L(cmp_.outputs[0], sw.inputs[0]); L(i.outputs[0], sw.inputs[1]); L(sp.outputs[0], sw.inputs[2]); L(sw.outputs[0], o.inputs[0]); layout(ng); return ng
def layout(ng):
    for k, n in enumerate(ng.nodes): n.location = ((k % 9)*190, -(k//9)*240)
def gn_scatter():
    """点 → 素材コレクションから選んでインスタンス. 風の波が株を傾ける"""
    if 's' in _gn: return _gn['s']
    ng, N, i, o, L = gn_new('草木を散らす', [('ジオメトリ', 'NodeSocketGeometry'), ('素材', 'NodeSocketCollection'), ('ビューポート密度', 'NodeSocketFloat', 0.35), ('レンダー密度', 'NodeSocketFloat', 1.0), ('大きさ', 'NodeSocketFloat', 1.0), ('風のなびき', 'NodeSocketFloat', 0.10)]); _gn['s'] = ng
    at = lambda n, t='FLOAT': (lambda a: (setattr(a.inputs[0], 'default_value', n), a.outputs[0])[1])(N('GeometryNodeInputNamedAttribute', data_type=t))
    def M(op, a, b=None):
        n = N('ShaderNodeMath', operation=op)
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L(v, n.inputs[k])
        return n.outputs[0]
    vp = N('GeometryNodeIsViewport'); sw = N('GeometryNodeSwitch', input_type='FLOAT'); L(vp.outputs[0], sw.inputs[0]); L(i.outputs['レンダー密度'], sw.inputs[1]); L(M('MULTIPLY', i.outputs['ビューポート密度'], panel_value(ng, 'ビューの草木', 'veg')), sw.inputs[2]); cp = N('FunctionNodeCompare', data_type='FLOAT', operation='LESS_THAN'); L(at('rv'), cp.inputs[0]); L(sw.outputs[0], cp.inputs[1])
    ci = N('GeometryNodeCollectionInfo'); L(i.outputs['素材'], ci.inputs[0]); ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ro = N('ShaderNodeCombineXYZ'); L(at('rz'), ro.inputs[2]); iop = N('GeometryNodeInstanceOnPoints'); mp = N('GeometryNodeMeshToPoints'); L(i.outputs[0], mp.inputs[0]); L(mp.outputs[0], iop.inputs['Points']); L(cp.outputs[0], iop.inputs['Selection']); L(ci.outputs[0], iop.inputs['Instance']); iop.inputs['Pick Instance'].default_value = True; L(at('pi', 'INT'), iop.inputs['Instance Index'])
    e2r = N('FunctionNodeEulerToRotation'); L(ro.outputs[0], e2r.inputs[0]); L(e2r.outputs[0], iop.inputs['Rotation']); sc = M('MULTIPLY', at('sc'), i.outputs['大きさ']); L(sc, iop.inputs['Scale'])
    p = N('GeometryNodeInputPosition').outputs[0]; s = N('ShaderNodeSeparateXYZ'); L(p, s.inputs[0]); x, y, _ = s.outputs; w = panel_value(ng, '風', 'wind'); t = panel_value(ng, '時計', 'frame/24'); amp = M('MULTIPLY', i.outputs['風のなびき'], w)
    ph = M('ADD', M('MULTIPLY', t, 1.7), M('ADD', M('MULTIPLY', x, -0.16), M('MULTIPLY', y, -0.07))); a = M('ADD', M('MULTIPLY', M('SINE', ph), 0.6), M('ADD', 0.35, M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', t, 4.1), M('MULTIPLY', M('ADD', x, M('MULTIPLY', y, 1.7)), 1.9))), 0.28)))
    r2 = N('ShaderNodeCombineXYZ'); L(M('MULTIPLY', M('MULTIPLY', a, amp), 0.35), r2.inputs[0]); L(M('MULTIPLY', a, amp), r2.inputs[1]); e3 = N('FunctionNodeEulerToRotation'); L(r2.outputs[0], e3.inputs[0]); ri = N('GeometryNodeRotateInstances'); L(iop.outputs[0], ri.inputs[0]); L(e3.outputs[0], ri.inputs['Rotation']); L(N('GeometryNodeInputPosition').outputs[0], ri.inputs['Pivot Point']); ri.inputs['Local Space'].default_value = False; L(ri.outputs[0], o.inputs[0]); layout(ng); return ng
def mod_set(md, ng, **kw):
    ids = {s.name: s.identifier for s in ng.interface.items_tree if getattr(s, 'in_out', '') == 'INPUT'}
    for k, v in kw.items(): getattr(md.properties.inputs, ids[k]).value = v          # 5.2 の書き方
def scatter(name, P, protos, sc, rng, pi=None, vp=0.35, wind=0.10, coll=None, rz=None):
    """P:(n,3)"""
    n = len(P); me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], []); c = bpy.data.collections[protos]; k = len(c.objects)
    for nm, tp, v in (('rz', 'FLOAT', rng.random(n)*6.283 if rz is None else rz), ('sc', 'FLOAT', sc), ('rv', 'FLOAT', rng.random(n)), ('pi', 'INT', rng.integers(0, k, n) if pi is None else pi)): a = me.attributes.new(nm, tp, 'POINT'); a.data.foreach_set('value', np.asarray(v, np.int32 if tp == 'INT' else np.float32))
    o = bpy.data.objects.new(name, me); coll_get(coll or VC).objects.link(o); md = o.modifiers.new('草木を散らす', 'NODES'); md.node_group = gn_scatter(); mod_set(md, gn_scatter(), 素材=c, ビューポート密度=vp, 風のなびき=wind); print('  scatter', name, n); return o

# ================================================================ 素材づくり
def protos():
    G = {}
    def reg(key, name, f, H, sway=.10, fl=.02, raw=False):
        c = f'{PC}/{key}'; o = (out_raw if raw else Fol.out)(f, name, c)
        if sway: md = o.modifiers.new('風揺れ', 'NODES'); md.node_group = gn_wind(); mod_set(md, gn_wind(), 揺れ幅=sway, 高さ=float(H), 葉のざわめき=fl)
        G.setdefault(key, []).append(o); return o
    for i, (key, name, f, H, sw, fl) in enumerate([
        ('木_広葉A', '広葉樹A', broadleaf(21, 15, 5.8, .13, 34, .33, 620), 15, .16, .03), ('木_広葉B', '広葉樹B', broadleaf(22, 12, 4.7, .10, 28, .31, 560, stems=3, tr=.20), 12, .14, .03), ('木_広葉C', '広葉樹C', broadleaf(23, 13, 4.3, .10, 27, .30, 560, '葉_明'), 13, .14, .03),
        ('木_白樺', '白樺', birch(24, 18), 18, .30, .04), ('木_針葉A', '針葉樹A', conifer(25, 22, 3.9, .06, 30, 9, cards=8, size=1.35, droop=.36), 22, .20, .015), ('木_針葉B', '針葉樹B', conifer(26, 17, 2.8, .10, 24, 8, gap=.10, droop=.30, size=1.35, cards=7), 17, .20, .015),
        ('木_モミ', 'モミ', fir(27), 21, .16, .012), ('低木A', '低木A', bush(31), 1.1, .03, .012), ('低木B', '低木B', bush(32, 1.3, 1.6, 11, 170, .19, '葉_広葉'), 1.6, .04, .012), ('低木C', '低木C', bush(33, .9, .9, 8, 150, .15, '葉_明'), .9, .03, .012), ('低木_花橙', '花の低木_橙', bush(34, 1.0, 1.1, 9, 150, .15, '葉_低木', '花_橙', 30, .17), 1.1, .03, .012), ('低木_花白', '花の低木_白', bush(35, 1.0, 1.15, 9, 150, .15, '葉_低木', '花_白', 34, .15), 1.1, .03, .012), ('低木_花紅', '花の低木_薄紅', bush(36, .9, 1.0, 8, 140, .15, '葉_明', '花_薄紅', 28, .15), 1.0, .03, .012)]): reg(key, name, f, H, sw, fl)
    for i, (nm, a) in enumerate([('A', dict()), ('B', dict(Rx=1.9, Ry=1.3, H=1.05, nb=15, mat='葉_明')), ('C', dict(Rx=1.2, Ry=1.1, H=1.75, nb=12, mat='葉_広葉', leaf=.21)), ('D', dict(Rx=1.6, Ry=1.5, H=1.5, nb=14, mat='葉_低木', leaf=.17)), ('E', dict(Rx=1.0, Ry=.9, H=.9, nb=9, mat='葉_明', leaf=.15, shoots=10))]): (reg('茂み', f'茂み{nm}', thicket(110+i, **a), 1.4, .03, .012), reg('茂み_遠', f'茂み_遠{nm}', thicket(110+i, lod=1, **a), 1.4, 0))
    for i in range(3): reg('湿地の草', f'湿地の草{i+1}', blades(40+i, (.42, .50, .36)[i], (.42, .34, .55)[i], 54, .030), .5, 0, raw=True)
    for i in range(3): reg('湿地の草_細', f'湿地の草_細{i+1}', blades(48+i, (.40, .46, .36)[i], (.44, .36, .54)[i], 112, .0155, lean=.44, dome=.3), .5, 0, raw=True)
    for i in range(3): reg('湿地の草_大', f'湿地の草_大{i+1}', blades(45+i, (.95, 1.1, .85)[i], (.50, .42, .60)[i], 130, .042, dome=.28), .5, 0, raw=True)
    for i in range(3): reg('葦', f'葦{i+1}', blades(50+i, .40, (1.0, 1.2, .85)[i], 42, .030, '草_葦', .30, dome=.3), 1, 0, raw=True)
    for i in range(3): reg('野草', f'野草{i+1}', blades(60+i, .42, (.55, .75, .65)[i], 40, .028, '草_葦' if i else '草_湿地', .38, '草_枯' if i else None, .35), .7, 0, raw=True)
    for i in range(2): reg('芝', f'芝{i+1}', blades(70+i, .20, .13, 26, .014, '草_芝', .45, dome=.4), .2, 0, raw=True)
    reg('花草', '花草1_紫', weeds(80, .65, 1.0, 30, spike='花_紫'), 1, 0); reg('花草', '花草2_紫', weeds(81, .55, .85, 26, spike='花_紫'), 1, 0); reg('花草', '花草3_黄', weeds(82, .6, .9, 30, flower='花_黄'), 1, 0); reg('花草', '花草4_白', weeds(83, .6, .8, 30, flower='花_白'), 1, 0); reg('花草', '花草5_緑', weeds(84, .7, 1.1, 34), 1, 0)
    for i in range(4): H_, R_ = (11, 13, 9.5, 12)[i], (3.7, 3.9, 3.8, 3.2)[i]; reg('遠景の木', f'遠景の木{i+1}', broadleaf(90+i, H_, R_, .10, 7, 1.60, 38, '葉_遠景', tr=.24, blobR=.62, asp=.8, lod=1), 12, 0); reg('中景の木', f'中景の木{i+1}', broadleaf(90+i, H_, R_, .10, 14, .60, 125, '葉_遠景', tr=.22, blobR=.48, asp=.72, lod=1), 12, 0)
    for i in range(2): reg('遠景の木', f'遠景の木{5+i}_針葉', conifer(95+i, (15, 12)[i], (2.6, 2.2)[i], .05, 7, 6, cards=2, size=2.9, droop=.34), 14, 0); reg('中景の木', f'中景の木{5+i}_針葉', conifer(95+i, (15, 12)[i], (2.6, 2.2)[i], .05, 15, 7, cards=5, size=1.55, droop=.34), 14, 0)
    for k in G: G[k] = coll_get(f'{PC}/{k}')
    return G
def inst(name, key, x, y, z=None, s=1.0, rot=0, sz=None, coll=None):
    """素材コレクションのインスタンス(個別に動かせる木)"""
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll_get(f'{PC}/{key}'); e.location = (x, y, (Z(x, y) if z is None else z)); e.scale = (s, s, sz or s); e.rotation_euler = (0, 0, math.radians(rot)); e.empty_display_size = .6; coll_get(coll or f'{VC}/庭の木').objects.link(e); return e

# ================================================================ 配置
def hexpts(x0, x1, y0, y1, s, rng, jit=.42):
    ys = np.arange(y0, y1, s*.866); P = np.concatenate([np.stack([np.arange(x0+(s/2 if i % 2 else 0), x1, s), np.full(len(np.arange(x0+(s/2 if i % 2 else 0), x1, s)), y)], 1) for i, y in enumerate(ys)]); return P+rng.uniform(-jit*s, jit*s, P.shape)
HOUSE = unary_union([sbox(-14.3, -.6, -5.6, 12.4), sbox(-8.4, -7.2, 8.4, 8.2), sbox(7.8, -9.9, 15.1, 10.6), sbox(-14.6, -13.2, -3.8, 0), sbox(-5, -9.4, 1.4, -6), sbox(-3.4, 7, 3.4, 12.8), sbox(5.8, 7, 8.8, 10.4)]); KURA = unary_union([sbox(-22.4, .5, -15.9, 11.7), sbox(-20.7, 20.2, -12.3, 27.5)])
PATHS = unary_union([LineString(PATH).buffer(1.95), LineString(STEPS_NW).buffer(.42), LineString(STEPS_E).buffer(.42), LineString(STEPS_S).buffer(.42), COURT.buffer(.45), STAIR.buffer(.45), PASS.buffer(.3)])
def cone(x, y, yaw, half, L, r): a = [math.radians(yaw+s) for s in (-half, half)]; return unary_union([shapely.Point(x, y).buffer(r), Polygon([(x, y)]+[(x-math.sin(t)*L, y+math.cos(t)*L) for t in a])])
VIEWS = unary_union([cone(103.7, -274.6, 20.7, 8.0, 190, 9), cone(80.7, -185.6, 24, 10.5, 120, 8), cone(95, -165, 33, 33, 60, 9), cone(-3, -136, 2.2, 15, 60, 8)]).buffer(6)
def hidden(P, *polys_):
    k = np.zeros(len(P), bool)
    for g in polys_: k |= shapely.contains_xy(g, P[:, 0], P[:, 1])
    return k
def on(P, dz=0.0): z = TE.ground(P[:, 0], P[:, 1]); k = ~np.isnan(z); return np.column_stack([P[k], z[k]+dz]), k

def ivy(m_seed=5):
    """石垣の上から垂れるツタ + 壁を登るツタ"""
    f = Fol(m_seed); r = f.r; Lw, iA = Line(WALL_W), WALL_E.index((8.6, -13.8)); La, Lb, Lc = Line(WALL_E[:iA+1]), Line(WALL_E[iA:iA+2], False), Line(WALL_E[iA+1:])
    def strand(P0, down, side, nrm, L, w=.16, sz=.13, step=.07):
        n = int(L/step); s = np.cumsum(r.normal(0, .035, n)); d = np.arange(n)*step; k = 2; P = np.repeat(P0+np.outer(d, down)+np.outer(s, side), k, 0)+np.outer(r.normal(0, w*.5, n*k), side)+np.outer(r.uniform(.02, .10, n*k), nrm); N = nz(nrm*.8+UP*.55+r.normal(0, .18, (n*k, 3))); f.leaves(P, N, sz, .35+.4*r.random(n*k)+.12*(1-np.repeat(d, k)/max(L, .1)), '葉_つた', .78, .6, up=-UP*.8)
    for ln, d0, d1, dens in ((Lw, .5, Lw.L, 1.0), (La, .6, La.L, 1.25), (Lb, .1, Lb.L, 1.5), (Lc, .1, Lc.L-.5, 1.4)):
        n = int((d1-d0)*9*dens)
        for q in np.sort(r.uniform(d0, d1, n)):
            p, nn = ln.xy(q), ln.n(q); c = fbm(np.array([p[0]*1.0]), np.array([p[1]*1.0]), 4.5, 3, 9)[0]
            if c < .38: continue
            L = r.uniform(.3, 1.1)+max(0, c-.44)*12*r.random(); nv = np.array([nn[0], nn[1], .12]); strand(np.array([p[0]+nn[0]*.12, p[1]+nn[1]*.12, .10+r.uniform(-.05, .12)]), np.array([nn[0]*.13, nn[1]*.13, -1.0]), np.array([-nn[1], nn[0], 0]), nz(nv), min(L, 3.4))
    for x in np.concatenate([r.uniform(GX-3.0, GX-1.3, 16), r.uniform(GX-.6, GX+.9, 5), r.uniform(GX+1.8, GX+3.0, 10)]): strand(np.array([x, GYF-.14, .10]), np.array([0, -.12, -1.0]), np.array([1.0, 0, 0]), nz(np.array([0, -1, .2])), r.uniform(.3, 1.1))
    # 壁を登る: 東棟の南東角・サンルーム東の角 (図3)
    def climb(x, y, side, nrm, H, n, w, z0=.1):
        for _ in range(n):
            h = H*r.uniform(.35, 1.0); m = int(h/.05); t = np.linspace(0, 1, m); s = r.normal(0, w)*(1-.4*t)+np.cumsum(r.normal(0, .02, m)); P = np.array([x, y, z0])+np.outer(t*h, UP)+np.outer(s, side)+np.outer(r.uniform(.02, .11, m), nrm); f.leaves(P, nz(nrm+UP*.45+r.normal(0, .2, (m, 3))), .14, .35+.45*r.random(m), '葉_つた', .8, .6)
    S_, E_ = np.array([0, -1.0, 0]), np.array([1.0, 0, 0]); climb(14.35, -9.78, E_, S_, 5.6, 26, .30); climb(14.92, -9.0, np.array([0, 1.0, 0]), E_, 5.2, 24, .5); climb(-3.55, -8.25, E_, S_, 3.3, 12, .12, .5); climb(-14.55, -.32, E_, S_, 2.4, 10, .22)
    # サンルーム屋根の東端に這うツタ
    for _ in range(26): t = r.random(); x = -4.6+.9*r.random(); y = -8.1+1.1*t; m = 9; P = np.stack([x+r.normal(0, .16, m), y+r.normal(0, .16, m), 3.42+.62*(y+8.1)+r.uniform(.04, .16, m)], 1); f.leaves(P, nz(np.tile([0.1, -.45, .9], (m, 1))+r.normal(0, .15, (m, 3))), .15, .4+.4*r.random(m), '葉_つた', .8, .6)
    o = f.out('つた', f'{VC}/つた'); md = o.modifiers.new('風揺れ', 'NODES'); md.node_group = gn_wind(); mod_set(md, gn_wind(), 揺れ幅=0.0, 高さ=1.0, 葉のざわめき=.006); return o

def steep(bx, per, rng, nmax=.62):
    """急な崖の表面に, 面積あたり均等に点を打つ (真上から打つと崖にほとんど乗らないため)"""
    T = TE.tin(); v = np.column_stack([T['p'], T['z']]); f = T['f']; A, B, C_ = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; c = (A+B+C_)/3; n = np.cross(B-A, C_-A); ar = np.linalg.norm(n, axis=1)/2
    k = (c[:, 0] > bx[0]) & (c[:, 0] < bx[2]) & (c[:, 1] > bx[1]) & (c[:, 1] < bx[3]) & (np.abs(n[:, 2])/(2*ar+1e-9) < nmax) & shapely.contains_xy(TE.HILL, c[:, 0], c[:, 1])
    i = np.flatnonzero(k); q = ar[i]/ar[i].sum(); i = rng.choice(i, int(ar[i].sum()/per), p=q); u, w = rng.random(len(i)), rng.random(len(i)); fl = u+w > 1; u[fl], w[fl] = 1-u[fl], 1-w[fl]
    return A[i]+(B[i]-A[i])*u[:, None]+(C_[i]-A[i])*w[:, None]

def build_veg():
    t0 = __import__('time').time(); G = protos(); rng = np.random.default_rng(77); print('  protos', round(__import__('time').time()-t0, 1), {k: sum(len(o.data.polygons) for o in c.objects) for k, c in G.items()})
    # ---- 名前つきの木 (図1・図3・図5)
    T = [('木_広葉A', -26.2, -5.8, 1.02, 0), ('木_広葉C', -23.2, -1.2, .62, 40), ('木_広葉B', -23.4, 14.6, .88, 90), ('木_広葉A', -19.4, 31.0, 1.02, 200), ('木_白樺', -13.6, 30.0, 1.03, 0), ('木_広葉B', -5.9, 30.3, .84, 130), ('木_広葉C', 7.4, 26.9, .82, 60), ('木_広葉A', 14.8, 28.6, .92, 320), ('木_広葉B', 20.8, 25.4, .98, 15), ('木_広葉C', 25.6, 26.6, .55, 0), ('木_広葉C', 21.8, 18.3, .80, 210),
         ('木_広葉A', 23.4, -5.6, 1.10, 75), ('木_広葉B', 33.4, -3.0, .84, 25), ('木_広葉C', 36.2, -4.0, .90, 110), ('木_広葉A', 39.4, -4.9, .84, 210), ('木_広葉B', 20.6, 1.2, .98, 160), ('木_広葉A', 30.0, -8.6, 1.06, 260), ('木_広葉C', 27.0, 6.0, .95, 30), ('木_広葉A', 34.0, 1.0, 1.05, 140), ('木_広葉B', 21.6, 9.0, 1.05, 300), ('木_広葉A', 41, -11, 1.0, 10), ('木_広葉B', 37, 12, 1.0, 100), ('木_広葉A', 35.5, -13.5, .92, 200), ('木_広葉C', 30.5, -14.5, .70, 45), ('木_広葉A', 47, -18, 1.02, 130), ('木_広葉B', 52, -24.5, .95, 20), ('木_広葉C', 24.8, -11.0, .60, 330),
         ('木_モミ', -26.6, 36.5, 1.15, 0), ('木_針葉A', -31.4, 41.0, .92, 70), ('木_針葉B', -37.6, 40.0, 1.24, 20), ('木_針葉B', -23.4, 42.0, 1.0, 140), ('木_針葉A', -42, 34, .84, 200), ('木_広葉A', -32.0, 9.0, 1.0, 45), ('木_広葉B', -30.6, 20.5, 1.08, 220), ('木_広葉C', -30.8, -4.0, .80, 120), ('木_広葉A', -28.4, 28.0, 1.05, 100), ('木_広葉A', -38.5, 1.5, .95, 10), ('木_広葉B', -36, 14, 1.1, 75)]
    for i, (k, x, y, s, r) in enumerate(T): inst(f'{k}_{i+1:02d}', k, x, y, None, s, r, s*rng.uniform(.96, 1.06))
    # ---- 低木 (図1の丸印) と花
    px = [(643, 70), (763, 75), (632, 148), (759, 145), (616, 182), (745, 184), (594, 212), (716, 254), (709, 285), (707, 307), (592, 317), (596, 392), (709, 382), (603, 436), (723, 455), (712, 487), (593, 512), (298, 350), (157, 415), (371, 478), (337, 508), (408, 474), (920, 502), (991, 512), (1032, 541), (272, 636), (527, 632), (795, 642), (333, 675), (331, 717), (307, 850), (306, 887), (317, 940), (320, 977), (597, 1092), (675, 1092), (994, 1129), (1028, 1128), (40, 1128), (236, 1238), (275, 1255), (329, 1278)]
    ks = ['低木A', '低木_花橙', '低木C', '低木_花白', '低木B', '低木_花紅']
    for i, (u, v) in enumerate(px):
        x, y = (u-660)*.04, (867.2-v)*.04; k = ks[(i*5+i//3) % 6] if y > 11 else ('低木A', '低木C', '低木B')[i % 3]; d = LineString(PATH).distance(shapely.Point(x, y)); 
        if y > 11 and d < 2.75: q = LineString(PATH); p = q.interpolate(q.project(shapely.Point(x, y))); a = max(d, .1); x, y = p.x+(x-p.x)*2.8/a, p.y+(y-p.y)*2.8/a
        inst(f'低木_{i+1:02d}', k, x, y, Z(x, y)-.05, (.92 if y > 11 else .85)*rng.uniform(.88, 1.2), rng.uniform(0, 360), None, f'{VC}/庭の低木')
    # ---- 茂み: 石垣の上・西の縁・東の斜面・林のきわ
    wl = LineString(TE.WALL); P = hexpts(-46, 84, -48, 46, 1.35, rng); zz = np.nan_to_num(TE.ground(P[:, 0], P[:, 1]), nan=-9); g = shapely.contains_xy(TE.GARDEN, P[:, 0], P[:, 1]); bay = shapely.contains_xy(TE.BAY, P[:, 0], P[:, 1]); hil = shapely.contains_xy(TE.HILL, P[:, 0], P[:, 1]); dw = shapely.distance(shapely.points(P), wl); dg = shapely.distance(shapely.points(P), TE.GARDEN.exterior); dsh = shapely.distance(shapely.points(P), TE.BAY.exterior); no = fbm(P[:, 0], P[:, 1], 6, 3, 33); x, y = P.T
    pr = np.zeros(len(P)); wt = g & (dw > .75) & (dw < 2.3); pr = np.where(wt, np.where((x > GX-3.2) & (x < GX+3.2), .0, np.where(x > 2, 1.0, np.where(x < -13, 1.1, .75))), pr); west = (~bay) & (~hil) & (x < -20) & (y < 32) & (y > -30); pr = np.where(west & (~g), .85, pr); pr = np.where(west & g & (dg < 2.6), .75, pr); pr = np.where(hil & (dsh > 1.5), np.where(np.hypot(x-20, y) < 30, 1.0, .75), pr); sl_ = np.hypot(TE.ground(P[:, 0]+1, P[:, 1])-TE.ground(P[:, 0]-1, P[:, 1]), TE.ground(P[:, 0], P[:, 1]+1)-TE.ground(P[:, 0], P[:, 1]-1))/2; pr = np.where(hil & (sl_ > 1.1) & (x > 46), .22+1.1*(no > .55), pr); east = g & (x > 15.6) & (dg < 3.2); pr = np.where(east, .8, pr); pr = np.where((~g) & (~bay) & (~hil) & (x > 17) & (y < 0), .85, pr); pr = np.where((~g) & (y > 34) & (y < 46), .25*(no > .5), pr); pr = np.where((np.abs(x+25) < 5) & (y < -8) & (~bay), 1, pr); pr = np.where(bay & (dw > .9) & (dw < 7) & (zz > -3.9), 1.05, pr)
    k = (rng.random(len(P)) < pr*(.55+.9*(no-.25))) & ~hidden(P, HOUSE.buffer(1.0), KURA.buffer(.7), PATHS, LineString(TE.ROAD_N).buffer(3.2)); Q, _ = on(P[k], -.12)
    dwk = shapely.distance(shapely.points(Q[:, :2]), wl); sc = rng.uniform(.75, 1.45, len(Q))*np.where(dwk < 2.4, .72, 1.0)*np.where(np.hypot(Q[:, 0], Q[:, 1]) > 30, 1.35, 1.0); pk = rng.choice(5, len(Q), p=[.26, .20, .22, .20, .12]); dh_ = shapely.distance(shapely.points(Q[:, :2]), HOUSE); nr = (dh_ < 17) | ((dh_ < 32) & (Q[:, 1] < 4))          # 望遠で写る南の両岸は細かい茂みにする
    for nm, key, q_, v_ in (('茂み', '茂み', nr, .75), ('茂み_周囲', '茂み_遠', ~nr, .65)): scatter(nm, Q[q_], key, sc[q_]*(1.0 if key == '茂み' else 1.12), rng, pk[q_], v_, .02, f'{VC}/茂み')
    P = hexpts(58, 175, -215, -34, 2.7, rng); no = fbm(P[:, 0], P[:, 1], 9, 3, 35); b = shapely.contains_xy(TE.BAY, P[:, 0], P[:, 1]); dsh = shapely.distance(shapely.points(P), TE.BAY.exterior); hil = shapely.contains_xy(TE.HILL, P[:, 0], P[:, 1]); sl_ = np.hypot(TE.ground(P[:, 0]+1, P[:, 1])-TE.ground(P[:, 0]-1, P[:, 1]), TE.ground(P[:, 0], P[:, 1]+1)-TE.ground(P[:, 0], P[:, 1]-1))/2
    pr = np.where(hil, np.where(sl_ > .75, .04+.7*(no > .62), .55), np.where(dsh > 2.5, .16+.75*(no > .54), 0))*(~b); k = (rng.random(len(P)) < pr) & ~hidden(P, VIEWS, LineString([(68, -304), (92, -296), (118, -268), (134, -232), (128, -196), (112, -176)]).buffer(2.4)); Q, _ = on(P[k], -.12); scatter('茂み_崖', Q, '茂み_遠', rng.uniform(1.2, 2.3, len(Q)), rng, None, .55, .02, f'{VC}/茂み')
    def bushes(nm, Q, sz, vp, tilt):
        """図3・5・9に大きく写る南側の低い所は細かい茂み, 残りは軽い茂み"""
        c = (Q[:, 1] < 5) & (Q[:, 0] < 64) & (Q[:, 2] < 15)
        if c.any(): scatter(nm+'_手前', Q[c], '茂み', sz[c], rng, None, vp, tilt, f'{VC}/茂み')
        scatter(nm, Q[~c], '茂み_遠', sz[~c], rng, None, vp, tilt, f'{VC}/茂み')
    P = hexpts(30, 150, -34, 130, 3.0, rng); hil = shapely.contains_xy(TE.HILL, P[:, 0], P[:, 1]); sl_ = np.hypot(TE.ground(P[:, 0]+1, P[:, 1])-TE.ground(P[:, 0]-1, P[:, 1]), TE.ground(P[:, 0], P[:, 1]+1)-TE.ground(P[:, 0], P[:, 1]-1))/2
    k = hil & (sl_ > .75) & (rng.random(len(P)) < .86) & ~hidden(P, VIEWS); Q, _ = on(P[k], -.25); bushes('茂み_裏の崖', Q, rng.uniform(1.9, 3.4, len(Q)), .55, .02)
    Q = steep((26, -24, 75, 60), 3.6, rng)-[0, 0, .35]; bushes('茂み_崖の面', Q, rng.uniform(1.4, 2.5, len(Q)), .55, .05)
    Q = steep((75, -230, 175, -24), 48, rng)-[0, 0, .3]; scatter('茂み_崖の面2', Q, '茂み_遠', rng.uniform(1.0, 2.1, len(Q)), rng, None, .5, .05, f'{VC}/茂み')
    # ---- 花の咲く草 (図4: 北の小道ぞい・石垣の上)
    L = Line(PATH); F_ = []
    for _ in range(150):
        d = rng.uniform(1.0, L.L-2.2); s = rng.choice([-1, 1]); p = L.xy(d)+L.n(d)*s*rng.uniform(2.15, 3.7); F_.append(p)
    F_ = np.array(F_); F_ = F_[~hidden(F_, HOUSE.buffer(.4), LineString(STEPS_NW).buffer(.6), LineString(STEPS_E).buffer(.6))]; Q, _ = on(F_); scatter('花の草_北の小道', Q, '花草', rng.uniform(.75, 1.15, len(Q)), rng, rng.choice(5, len(Q), p=[.33, .27, .08, .16, .16]), 1.0, .05, f'{VC}/花')
    P = hexpts(-30, 22, -21, -8, .75, rng); dw = shapely.distance(shapely.points(P), wl); g = shapely.contains_xy(TE.GARDEN, P[:, 0], P[:, 1]); k = g & (dw > .7) & (dw < 2.6) & (rng.random(len(P)) < .42) & ~hidden(P, HOUSE.buffer(.2), PATHS); Q, _ = on(P[k]); scatter('花の草_石垣の上', Q, '花草', rng.uniform(.5, .85, len(Q)), rng, rng.choice(5, len(Q), p=[.04, .04, .26, .2, .46]), 1.0, .05, f'{VC}/花')
    # ---- 干潟の草 (島の上) : 遠いほど間引いて大きく
    for nm, bx, st, s0 in (('湿地の草_手前', (-40, 72, -92, -11), 1.0, 1.0), ('湿地の草_沖', (-10, 126, -200, -92), .98, 1.0), ('湿地の草_南岸', (-140, 60, -292, -200), 1.35, 1.25)):
        P = hexpts(*bx, st, rng); i_ = TE.tin()['f_i'](P[:, 0], P[:, 1]); b = shapely.contains_xy(TE.BAY, P[:, 0], P[:, 1]); z = TE.ground(P[:, 0], P[:, 1]); no = fbm(P[:, 0], P[:, 1], 9, 3, 44); k = b & (np.nan_to_num(i_) > .55) & (z > -4.35) & (rng.random(len(P)) < .72+.7*(no-.2)) & (shapely.distance(shapely.points(P), wl) > 1.6) & ~hidden(P, sbox(-7.5, -24.5, 3.5, -18)); P = P[k]; no = no[k]; Q, _ = on(P, -.02); scatter(nm, Q, '湿地の草_大', s0*rng.uniform(.75, 1.25, len(Q))*(.85+.5*(no-.4)), rng, None, .30, .12, f'{VC}/湿地')
    P = hexpts(52, 104, -168, -112, .50, rng); i_ = np.nan_to_num(TE.tin()['f_i'](P[:, 0], P[:, 1])); z = TE.ground(P[:, 0], P[:, 1]); k = (i_ > .5) & (z > -4.3) & (np.hypot(P[:, 0]-95, P[:, 1]+165) < 48) & (rng.random(len(P)) < .85) & (np.hypot(P[:, 0]-95, P[:, 1]+165) > 3.2); Q, _ = on(P[k], -.02); nt_ = fbm(Q[:, 0], Q[:, 1], 2.4, 3, 97); ed = np.nan_to_num(TE.tin()['f_i'](Q[:, 0], Q[:, 1])); scatter('湿地の草_カメラ4の前', Q, '湿地の草_細', (.62+1.55*np.clip((nt_-.34)/.34, 0, 1))*rng.uniform(.8, 1.2, len(Q))*(.7+.3*ed), rng, None, .30, .12, f'{VC}/湿地')
    # ---- 葦: 岸ぎわ・図7のカメラ手前
    P = np.concatenate([hexpts(14, 128, -178, -8, 1.05, rng), hexpts(-60, -24, -24, 4, 1.0, rng), hexpts(76, 124, -186, -132, .7, rng)]); b = shapely.contains_xy(TE.BAY, P[:, 0], P[:, 1]); dsh = shapely.distance(shapely.points(P), TE.BAY.exterior); z = TE.ground(P[:, 0], P[:, 1]); no = fbm(P[:, 0], P[:, 1], 8, 3, 55); i_ = np.nan_to_num(TE.tin()['f_i'](P[:, 0], P[:, 1])); road = LineString([(68, -304), (92, -296), (118, -268), (134, -232), (128, -196), (112, -176)])
    k = (((~b) & (dsh < 5.0) & (z > -4.4)) | (b & (dsh < 7) & (z > -4.3)) | (b & (i_ > .7) & (no > .56) & (P[:, 1] < -92))) & (no > .40) & (rng.random(len(P)) < .8) & (shapely.distance(shapely.points(P), wl) > 1.5) & ~hidden(P, shapely.Point(95.6, -165).buffer(3.4), sbox(88, -164, 96, -150), sbox(-7.5, -24.5, 3.5, -18), road.buffer(1.6)); Q, _ = on(P[k], -.04); scatter('葦', Q, '葦', rng.uniform(.7, 1.15, len(Q)), rng, None, .30, .13, f'{VC}/湿地')
    # ---- 野草: 斜面・庭の縁・道ばた
    P = np.concatenate([hexpts(-46, 74, -46, 60, 1.0, rng)]); g = shapely.contains_xy(TE.GARDEN, P[:, 0], P[:, 1]); b = shapely.contains_xy(TE.BAY, P[:, 0], P[:, 1]); hil = shapely.contains_xy(TE.HILL, P[:, 0], P[:, 1]); dg = shapely.distance(shapely.points(P), TE.GARDEN.exterior); dsh = shapely.distance(shapely.points(P), TE.BAY.exterior); no = fbm(P[:, 0], P[:, 1], 7, 3, 66); pr = np.where((~b) & (~g), .62, 0.0); pr = np.where(g & (dg < 2.4), .55, pr); pr = np.where((~b) & (~g) & (dsh < 16) & (P[:, 0] > 14), .95, pr); k = (rng.random(len(P)) < pr*(.5+1.1*(no-.25))) & ~hidden(P, HOUSE.buffer(.5), KURA.buffer(.3), PATHS, LineString(TE.ROAD_N).buffer(2.3), sbox(-.5, 31, 4.2, 40)); Q, _ = on(P[k], -.03); scatter('野草', Q, '野草', rng.uniform(.65, 1.25, len(Q)), rng, None, .35, .10, f'{VC}/野草')
    # ---- 芝の株: 建物の根元・石畳のふち・庭にまばら
    P = hexpts(-24, 20, -18, 33, .34, rng); g = shapely.contains_xy(TE.GARDEN, P[:, 0], P[:, 1]); dh = shapely.distance(shapely.points(P), unary_union([HOUSE, KURA])); dp = shapely.distance(shapely.points(P), PATHS); no = fbm(P[:, 0], P[:, 1], 2.6, 3, 71); pr = np.maximum.reduce([.60*np.exp(-dh/.35), .75*np.exp(-dp/.30), .55*ss(no, .56, .68)]); k = g & (rng.random(len(P)) < pr) & ~hidden(P, HOUSE, KURA, PATHS.buffer(-.06)); Q, _ = on(P[k], -.01); scatter('芝の株', Q, '芝', rng.uniform(.6, 1.35, len(Q)), rng, None, .25, .10, f'{VC}/野草')
    # ---- 森 (遠景の木)
    def forest(nm, poly, st, cond=None, s=(.8, 1.3), con=.22, vp=.55, mx=None):
        x0, y0, x1, y1 = poly.bounds; P = hexpts(x0, x1, y0, y1, st, rng); k = shapely.contains_xy(poly, P[:, 0], P[:, 1]) & ~shapely.contains_xy(TE.BAY.buffer(3), P[:, 0], P[:, 1]) & ~hidden(P, TE.GARDEN.buffer(2.5), *[LineString(r).buffer(6) for r in (TE.ROAD_N, TE.ROAD_S, TE.ROAD_S2)]); P = P[k]; P = P[~hidden(P, VIEWS)]; Q, _ = on(P, -.4)
        if cond is not None: Q = Q[cond(Q)]
        n = len(Q); pi = np.where(rng.random(n) < con, rng.integers(4, 6, n), rng.integers(0, 4, n)); sz = rng.uniform(*s, n); nr = shapely.distance(shapely.points(Q[:, :2]), HOUSE) < 78; nr |= (Q[:, 1] > 15) & (Q[:, 1] < 122) & (Q[:, 0] > -112) & (Q[:, 0] < 62); nr |= (Q[:, 1] > 400) & (Q[:, 0] > -580) & (Q[:, 0] < -150)          # 屋根ごしに見える裏の森も細かい木に
        fr_ = nr & (Q[:, 1] < 6) & (np.abs(Q[:, 0]) < 62) & (pi > 3); pi[fr_] = rng.integers(0, 4, fr_.sum())          # 屋敷の南側の岸に粗い針葉樹を置かない
        if nr.sum() > 5: scatter(nm+'_手前', Q[nr], '中景の木', sz[nr], rng, pi[nr], min(1, vp*1.15), .012, f'{VC}/森')
        return scatter(nm, Q[~nr], '遠景の木', sz[~nr], rng, pi[~nr], vp*.8, .012, f'{VC}/森') if (~nr).sum() else None
    slope = lambda Q: np.hypot(TE.ground(Q[:, 0]+1.5, Q[:, 1])-TE.ground(Q[:, 0]-1.5, Q[:, 1]), TE.ground(Q[:, 0], Q[:, 1]+1.5)-TE.ground(Q[:, 0], Q[:, 1]-1.5))/3
    near = sbox(-140, -34, 150, 150); forest('森_北', Polygon([(-150, 46), (-60, 44), (-20, 43.5), (12, 43), (24, 47), (36, 66), (56, 108), (82, 150), (-150, 150)]), 5.0, None, (.78, 1.08), .10, .6); forest('森_西', Polygon([(-150, 60), (-26, 34), (-25.5, 14), (-28, 0), (-31, -10), (-60, 2), (-105, 34), (-150, 78)]), 5.4, lambda Q: Q[:, 2] > -1.6, (.8, 1.25), .2, .6)
    forest('森_東の丘', TE.HILL.intersection(sbox(18, -230, 260, 130)), 5.6, lambda Q: (slope(Q) < np.where(Q[:, 0] < 62, 2.2, 1.0)) & (rng.random(len(Q)) < .92), (.72, 1.12), .12, .5)
    vil = shapely.unary_union([shapely.Point(p).buffer(22) for p in ((58, -352), (34, -386), (20, -362), (30, -310), (-92, -352), (-128, -345), (-160, -334), (-230, -360), (-100, -466), (-138, -458), (-168, -450), (-36, -452), (-300, -520), (-330, -302), (-392, -300), (128, -390), (150, -330), (165, -300))]+[LineString([(260, -330), (-1100, -60)]).buffer(1), sbox(-45, -352, -20, -333)]); nf = lambda Q, th, sc=70, sd=81: (fbm(Q[:, 0], Q[:, 1], sc, 3, sd) > th) & ~hidden(Q, vil)
    forest('森_村のまわり', sbox(-560, -640, 330, -200), 10.5, lambda Q: nf(Q, .505) & (np.hypot(Q[:, 0]-262, Q[:, 1]+330) > 26), (.7, 1.25), .3, .5); forest('森_展望の丘', shapely.Point(300, -335).buffer(120), 7.5, lambda Q: (np.hypot(Q[:, 0]-262, Q[:, 1]+330) > 24) & nf(Q, .40, 40) & ~((np.abs(np.degrees(np.arctan2(262-Q[:, 0], Q[:, 1]+330))-79) < 23) & (Q[:, 2] > 26) & (Q[:, 0] < 262)), (.8, 1.2), .5, .5)
    forest('森_遠い岸', unary_union([sbox(-1500, -900, -560, -140), sbox(-1300, 420, -160, 900), sbox(90, 150, 420, 620)]), 26, lambda Q: nf(Q, .50, 160, 83), (1.6, 2.6), .2, .4); forest('森_北の奥', sbox(-160, 150, 90, 420), 9.5, lambda Q: nf(Q, .44, 60, 85), (.8, 1.1), .12, .4)
    # ---- 村の生け垣・やぶ
    P = hexpts(-420, 250, -470, -190, 5.2, rng); no = fbm(P[:, 0], P[:, 1], 34, 3, 87); rd = np.min([shapely.distance(shapely.points(P), LineString(r_)) for r_ in (TE.ROAD_S, TE.ROAD_S2)], 0); k = ~shapely.contains_xy(TE.BAY.buffer(2), P[:, 0], P[:, 1]) & (rd > 4.2) & (rng.random(len(P)) < np.where(rd < 9, .34, 0)+.75*(no > .57)) & ~hidden(P, VIEWS) & (np.hypot(P[:, 0]-262, P[:, 1]+330) > 20) & ~hidden(P, shapely.unary_union([shapely.Point(p).buffer(8) for p in ((58, -352), (34, -386), (20, -362), (30, -310), (-92, -352), (-128, -345), (-160, -334), (-230, -360))])); Q, _ = on(P[k], -.1); scatter('茂み_村', Q, '茂み_遠', rng.uniform(1.2, 2.9, len(Q)), rng, None, .4, .02, f'{VC}/茂み')
    ivy()
    # ---- 図8の手前のモミ, 図7の杭
    for i, (x, y, s, r) in enumerate([(241.5, -334.2, 1.62, 0), (235.5, -338.5, 1.50, 80), (246.0, -336.8, 1.42, 160), (229.5, -334.5, 1.28, 40), (240.5, -316.6, .98, 210), (243.0, -313.6, 1.22, 100), (233.0, -311.0, 1.05, 300), (236.5, -306.0, 1.15, 30)]): inst(f'モミ_展望_{i+1}', '木_モミ', x, y, None, s, r, None, f'{VC}/展望の木')
    m = MB(90)
    for x, y, h, a in ((94.0, -160.6, .78, .06), (94.72, -160.75, .60, -.05), (98.6, -158.6, 1.05, .10), (103.4, -152.5, 1.1, .05), (108.0, -149.5, 1.0, -.1), (92.2, -149, .8, .12)): z = Z(x, y); m.tube([(x, y, z-.5), (x+a*.4, y, z+h*.5), (x+a, y+a*.4, z+h)], [.085, .078, .062], 8, '杭_木')
    m.obj('古い杭', f'{SC}/庭', sharp=50); hide_protos(); print('  veg total', round(__import__('time').time()-t0, 1), 's')
def hide_protos():
    vl = bpy.context.view_layer
    def find(lc, n):
        if lc.name == n: return lc
        for c in lc.children:
            r = find(c, n)
            if r: return r
    lc = find(vl.layer_collection, PC); lc.exclude = True; bpy.data.collections[PC].hide_render = False
