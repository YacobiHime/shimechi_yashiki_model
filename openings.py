"""窓・扉. 可動部は独立オブジェクト(原点=蝶番, 回転Z=0で閉)"""
from common import *
import math

LEAVES = []       # 生成した可動建具
_cache = {}
def leaf(name, coll, fr, w, h, key, build, right=False, slide=False, open_sign=1):
    """fr: 左下(外から見て)原点の壁フレーム, 建具中心面が c=0. right=True なら右側が蝶番"""
    k = (key, round(w, 3), round(h, 3))
    if k not in _cache:
        m = MB(seed=hash(key) % 9999); build(m, Fr((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), w, h)
        _cache[k] = m.mesh(f'建具_{key}_{int(w*100)}x{int(h*100)}')
    o = bpy.data.objects.new(name, _cache[k])
    a = fr.a if not right else -fr.a
    pos = fr.P(w if right else 0, 0, 0)
    o.delta_location = pos; o.delta_rotation_euler = (0, 0, math.atan2(a.y, a.x))
    o['開く向き'] = ('上へ移動Z+' if slide else ('回転Z+' if (open_sign > 0) != right else '回転Z-'))
    coll_get(coll).objects.link(o); LEAVES.append(o)
    return o

# ---- 障子(框+桟+硝子)
def sash(m, fr, w, h, st=0.05, rt=0.05, rb=0.07, th=0.04, pat='prairie', mat='建具_青', gl='硝子', mw=0.02, glass=True):
    t = th/2; r = m.rng.random()
    m.fbox(fr, 0, st, 0, h, -t, t, mat, r); m.fbox(fr, w-st, w, 0, h, -t, t, mat, r)
    m.fbox(fr, st, w-st, 0, rb, -t, t, mat, r); m.fbox(fr, st, w-st, h-rt, h, -t, t, mat, r)
    iw, ih = w-2*st, h-rt-rb; k = th*0.32
    vs, hs = [], []
    if pat == 'prairie':
        d = min(0.24*iw, 0.16); vs = [d, iw-d]; e = min(0.17*ih, 0.24); hs = [e, ih-e]
    elif pat == 'up': vs = [iw*0.27, iw*0.73]; hs = [ih*0.76]
    elif pat == 'low': vs = [iw*0.27, iw*0.73]; hs = [ih*0.24]
    elif isinstance(pat, tuple):
        vs = [iw*(i+1)/pat[0] for i in range(pat[0]-1)]; hs = [ih*(i+1)/pat[1] for i in range(pat[1]-1)]
    for x in vs: m.fbox(fr, st+x-mw/2, st+x+mw/2, rb, h-rt, -k, k, mat, r, 'b- b+')
    for y in hs: m.fbox(fr, st, w-st, rb+y-mw/2, rb+y+mw/2, -k*0.9, k*0.9, mat, r, 'a- a+')
    if glass: m.poly([fr.P(st, rb), fr.P(w-st, rb), fr.P(w-st, h-rt), fr.P(st, h-rt)], gl, 0.5)

def casing(m, fr, w, h, cw=0.17, mat='窓枠_水色', head=0.17, sill=True, brackets=True, proud=0.055):
    """外部額縁+笠木+水切り (隣り合う窓で面が重ならないよう 1枠ごとに数mmずらす)"""
    r = m.rng.random(); casing.k += 1; e = (casing.k % 2)*0.005; proud += e; fr = fr.sub(0, 0); fr.o = fr.o; head += e
    m.fbox(fr, -cw, 0, -0.01, h, 0, proud, mat, r); m.fbox(fr, w, w+cw, -0.01, h, 0, proud, mat, r)
    m.fbox(fr, -cw-0.02, w+cw+0.02, h, h+head, 0, proud+0.012, mat, r)
    m.fbox(fr, -cw-0.075, w+cw+0.075, h+head, h+head+0.05, 0, proud+0.075, mat, r)
    m.fbox(fr, -cw-0.045, w+cw+0.045, h+head-0.035, h+head, proud, proud+0.042, mat, r)
    if sill:
        m.fbox(fr, -cw-0.07, w+cw+0.07, -0.075-e, -0.01-e, -0.05, proud+0.10, mat, r)
        m.fbox(fr, -cw-0.02, w+cw+0.02, -0.12, -0.075, 0, proud+0.03, mat, r)
        if brackets:
            for x in (-cw+0.0, w+cw-0.1):
                m.fbox(fr, x, x+0.1, -0.24, -0.12, 0, proud+0.055, mat, r)
                m.fbox(fr, x+0.015, x+0.085, -0.29, -0.24, 0, proud+0.02, mat, r)
casing.k = 0
def lining(m, fr, w, h, T, mat, t=0.025, bottom=True):
    """見込み枠"""
    r = m.rng.random()
    m.fbox(fr, 0, t, 0, h, -T, 0.0, mat, r); m.fbox(fr, w-t, w, 0, h, -T, 0.0, mat, r)
    m.fbox(fr, t, w-t, h-t, h, -T, 0.0, mat, r)
    if bottom: m.fbox(fr, t, w-t, 0, t, -T, 0.0, mat, r)

def panel_field(m, fr, a0, a1, b0, b1, t, mat, r, rec=0.012):
    for s in (1, -1):
        f = Fr(fr.o, fr.a, fr.b, fr.c*s) if s > 0 else Fr(fr.P(0, 0, 0), fr.a, fr.b, -fr.c)
        P = f.P; i = 0.035
        v = [P(a0,b0,t-rec),P(a1,b0,t-rec),P(a1,b1,t-rec),P(a0,b1,t-rec),
             P(a0+i,b0+i,t-0.003),P(a1-i,b0+i,t-0.003),P(a1-i,b1-i,t-0.003),P(a0+i,b1-i,t-0.003)]
        q = [[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
        if s < 0: q = [x[::-1] for x in q]
        m.add(v, q, mat, r)
def knob(m, fr, x, z, t, mat='金物_真鍮'):
    for s in (1, -1):
        c = fr.P(x, z, s*(t+0.05)); m.cyl(fr.P(x, z, s*t), c, 0.011, 0.011, 8, mat)
        m.ball(c, 0.03, mat, 10, 6)
    m.fbox(fr, x-0.022, x+0.022, z-0.11, z+0.07, -t-0.004, t+0.004, mat)
def door_panel(mat='室内扉', layout='5', kn=True):
    """図6の5枚鏡板扉"""
    def b(m, fr, w, h):
        t = 0.022; r = 0.5; st = min(0.115, w*0.16)
        m.fbox(fr, 0, st, 0, h, -t, t, mat, r); m.fbox(fr, w-st, w, 0, h, -t, t, mat, r)
        rb, rm, rt = 0.21, 0.13, 0.115
        ztop = h-rt-0.30; zm = h*0.42
        rails = [(0, rb), (zm-rm/2, zm+rm/2), (ztop-0.10, ztop), (h-rt, h)]
        for a, b_ in rails: m.fbox(fr, st, w-st, a, b_, -t, t, mat, r, 'a- a+')
        cm = 0.09
        panel_field(m, fr, st, w-st, ztop, h-rt, t, mat, r)
        if w > 0.6:
            for a, b_ in ((rb, zm-rm/2), (zm+rm/2, ztop-0.10)):
                m.fbox(fr, w/2-cm/2, w/2+cm/2, a, b_, -t, t, mat, r, 'b- b+')
                panel_field(m, fr, st, w/2-cm/2, a, b_, t, mat, r); panel_field(m, fr, w/2+cm/2, w-st, a, b_, t, mat, r)
        else:
            for a, b_ in ((rb, zm-rm/2), (zm+rm/2, ztop-0.10)): panel_field(m, fr, st, w-st, a, b_, t, mat, r)
        if kn: knob(m, fr, w-st*0.5, 1.0, t)
        for z in (0.22, h/2, h-0.22): m.cyl(fr.P(0, z-0.05, t+0.004), fr.P(0, z+0.05, t+0.004), 0.011, 0.011, 6, '金物_真鍮')
    return b
def door_glass(mat, gz=0.95, pat=(2, 4), kick=True, kn=True, st=0.095):
    """上部硝子・下部鏡板の扉"""
    def b(m, fr, w, h):
        t = 0.024; r = 0.5
        m.fbox(fr, 0, st, 0, h, -t, t, mat, r); m.fbox(fr, w-st, w, 0, h, -t, t, mat, r)
        m.fbox(fr, st, w-st, 0, 0.16, -t, t, mat, r, 'a- a+'); m.fbox(fr, st, w-st, h-0.1, h, -t, t, mat, r, 'a- a+')
        m.fbox(fr, st, w-st, gz-0.1, gz, -t, t, mat, r, 'a- a+')
        panel_field(m, fr, st, w-st, 0.16, gz-0.1, t, mat, r)
        iw, ih = w-2*st, h-0.1-gz
        if pat == 'prairie': vs = [0.1, iw-0.1]; hs = [0.13, ih-0.13]
        else: vs = [iw*(i+1)/pat[0] for i in range(pat[0]-1)]; hs = [ih*(i+1)/pat[1] for i in range(pat[1]-1)]
        for x in vs: m.fbox(fr, st+x-0.011, st+x+0.011, gz, h-0.1, -0.013, 0.013, mat, r, 'b- b+')
        for y in hs: m.fbox(fr, st, w-st, gz+y-0.011, gz+y+0.011, -0.012, 0.012, mat, r, 'a- a+')
        m.poly([fr.P(st, gz), fr.P(w-st, gz), fr.P(w-st, h-0.1), fr.P(st, h-0.1)], '硝子', 0.5)
        if kn: knob(m, fr, w-st*0.5, 1.0, t)
    return b
def sash_b(**kw):
    def b(m, fr, w, h): sash(m, fr, w, h, **kw)
    return b

ARISE = 0.44
def arch_pts(w, h, rise=ARISE, n=14):
    """下辺左→右、上部アーチの輪郭 (反時計回り)"""
    R = (w*w/4 + rise*rise)/(2*rise); cy = h - R; t0 = math.asin((w/2)/R)
    p = [(0, 0), (w, 0)]
    for i in range(n+1):
        t = t0 - 2*t0*i/n; p.append((w/2 + R*math.sin(t), cy + R*math.cos(t)))
    return p
def fanlight(m, fr, w, h, rise, mat, th=0.05):
    """アーチ欄間 (w幅, h=下端から頂部まで)"""
    sh = h-rise
    outer = arch_pts(w, h, rise); k = 0.05
    inner = arch_pts(w-2*k, h-2*k, max(rise-0.02, 0.05)); inner = [(x+k, y+k) for x, y in inner]
    m.extrude([outer, inner[::-1]], mat, fr, -th/2, th/2, 0.5)
    m.tri_poly([inner], '硝子', 0.5, fr, 0)
    c = (w/2, k)
    for i in range(1, 8):
        t = math.pi*i/8; dx, dy = math.cos(t), math.sin(t)
        # 輪郭との交点
        best = None
        for j in range(len(inner)):
            (x1, y1), (x2, y2) = inner[j], inner[(j+1) % len(inner)]
            den = dx*(y2-y1) - dy*(x2-x1)
            if abs(den) < 1e-9: continue
            u = ((x1-c[0])*(y2-y1) - (y1-c[1])*(x2-x1))/den; v = ((x1-c[0])*dy - (y1-c[1])*dx)/den
            if u > 1e-3 and -1e-6 <= v <= 1+1e-6 and (best is None or u < best): best = u
        if best:
            m.beam(fr.P(c[0]+dx*0.16, c[1]+dy*0.16), fr.P(c[0]+dx*best, c[1]+dy*best), 0.02, 0.02, mat, fr.c, 0.5)
    pts = [fr.P(c[0]+0.16*math.cos(math.pi*i/10), c[1]+0.16*math.sin(math.pi*i/10)) for i in range(11)]
    for i in range(10): m.beam(pts[i], pts[i+1], 0.02, 0.022, mat, fr.c, 0.5, ext=0.004)

# ---------------------------------------------------------------- 外部建具
def build_opening(m, fr, op, coll):
    """m: 静的枠を入れるMB / fr: 壁フレーム(開口左下・外壁面)"""
    w, h, T, n, ty = op.w, op.h, abs(op.out-op.inn), op.name, op.typ
    c0 = -0.09
    if ty in ('dh', 'dh2'):
        casing(m, fr, w, h); lining(m, fr, w, h, T, '窓枠_水色')
        units = [(0.025, w-0.025)] if ty == 'dh' else [(0.025, w/2-0.05), (w/2+0.05, w-0.025)]
        if ty == 'dh2': m.fbox(fr, w/2-0.05, w/2+0.05, 0, h, -T*0.6, 0.02, '窓枠_水色')
        for i, (a, b) in enumerate(units):
            hh = (h-0.05)/2 + 0.025
            sash(m, fr.sub(a, h-0.025-hh, c0), b-a, hh, pat='up', rb=0.05)
            leaf(f'{n}_下{"" if ty=="dh" else i+1}', coll, fr.sub(a, 0.025, c0-0.045), b-a, hh, '上下窓下', sash_b(pat='low', rt=0.05), slide=True)
    elif ty in ('cas2', 'cas3', 'cas2T'):
        fm = '窓枠_茶' if ty == 'cas2T' else '窓枠_水色'
        casing(m, fr, w, h, mat=fm); lining(m, fr, w, h, T, fm)
        hl = h-0.05; sm = '建具_青'
        if ty == 'cas2T':
            tr = 0.42; m.fbox(fr, 0.025, w-0.025, h-tr-0.06, h-tr, -T*0.6, 0.01, fm); hl = h-tr-0.085
            m.fbox(fr, w/2-0.035, w/2+0.035, 0, h, -T*0.6, 0.01, fm)
            for a in (0.025, w/2+0.035): sash(m, fr.sub(a, h-tr, c0), w/2-0.06, tr-0.025, st=0.04, rb=0.04, rt=0.04, pat=(3, 1), mat=sm)
        if ty == 'cas3':
            u = w/3
            for x in (u, 2*u): m.fbox(fr, x-0.035, x+0.035, 0, h, -T*0.6, 0.01, fm)
            sash(m, fr.sub(u+0.035, 0.025, c0), u-0.07, h-0.05, pat='prairie', mat=sm)
            leaf(f'{n}_左', coll, fr.sub(0.025, 0.025, c0), u-0.06, h-0.05, '開き窓', sash_b(pat='prairie', mat=sm))
            leaf(f'{n}_右', coll, fr.sub(2*u+0.035, 0.025, c0), u-0.06, h-0.05, '開き窓', sash_b(pat='prairie', mat=sm), right=True)
        else:
            gap = 0.035 if ty == 'cas2T' else 0.002
            pw = w/2-0.025-gap
            leaf(f'{n}_左', coll, fr.sub(0.025, 0.025, c0), pw, hl, '開き窓', sash_b(pat='prairie', mat=sm))
            leaf(f'{n}_右', coll, fr.sub(w/2+gap, 0.025, c0), pw, hl, '開き窓', sash_b(pat='prairie', mat=sm), right=True)
    elif ty in ('archW', 'archD'):
        fm = '木部_白茶'; sm = '建具_青'; tz = h-ARISE-0.30      # 無目の高さ
        lining(m, fr, w, h-ARISE, T, '窓枠_水色', 0.03, bottom=(ty == 'archW'))
        ap = arch_pts(w, h)
        for i in range(2, len(ap)-1):      # アーチ見込み
            (x1, y1), (x2, y2) = ap[i], ap[i+1]
            m.poly([fr.P(x1, y1, 0), fr.P(x2, y2, 0), fr.P(x2, y2, -T), fr.P(x1, y1, -T)], '窓枠_水色', 0.5)
        m.fbox(fr, 0, w, tz, tz+0.07, -0.16, 0.03, fm)
        f2 = fr.sub(0.03, tz+0.07, c0); fanlight(m, f2, w-0.06, h-tz-0.09, ARISE-0.01, sm)
        if ty == 'archW':
            m.fbox(fr, -0.06, w+0.06, -0.07, 0.0, -0.1, 0.088, '石段')
            for right in (False, True):
                leaf(f'{n}_{"右" if right else "左"}', coll, fr.sub(w/2+0.002 if right else 0.03, 0.03, c0), w/2-0.032, tz-0.035,
                     'サン窓', sash_b(pat=(3, 5), mat=sm, st=0.055, rb=0.08), right=right)
        else:
            for right in (False, True):
                leaf(f'{n}扉_{"右" if right else "左"}', coll, fr.sub(w/2+0.002 if right else 0.03, 0.02, c0), w/2-0.032, tz-0.025,
                     'サン扉', door_glass('建具_青濃', 0.62, (3, 5), st=0.06), right=right, open_sign=-1)
    elif ty == 'entryS':
        fm = '建具_茶'; tr = 0.48
        m.fbox(fr, -0.02, 0.07, 0, h, -T, 0.02, fm); m.fbox(fr, w-0.07, w+0.02, 0, h, -T, 0.02, fm); m.fbox(fr, 0.07, w-0.07, h-0.07, h, -T, 0.02, fm)
        dw = 1.92; x0 = (w-dw)/2; x1 = x0+dw
        for x in (x0-0.09, x1): m.fbox(fr, x, x+0.09, 0, h-0.07, -T, 0.01, fm)
        m.fbox(fr, 0.07, w-0.07, h-0.07-tr-0.08, h-0.07-tr, -T, 0.01, fm)
        zt = h-0.07-tr
        for a, b, p in ((0.07, x0-0.09, (2, 2)), (x0, x1, (6, 2)), (x1+0.09, w-0.07, (2, 2))): sash(m, fr.sub(a, zt, c0), b-a, tr, st=0.04, rb=0.04, rt=0.04, pat=p, mat=fm)
        for a, b in ((0.07, x0-0.09), (x1+0.09, w-0.07)):
            m.fbox(fr, a, b, 0, 0.5, -0.12, -0.05, fm); sash(m, fr.sub(a, 0.5, c0), b-a, zt-0.08-0.5, st=0.045, pat=(2, 6), mat=fm)
        for right in (False, True):
            leaf(f'{n}扉_{"右" if right else "左"}', coll, fr.sub(w/2+0.002 if right else x0, 0.015, c0), dw/2-0.004, zt-0.1, '南玄関扉', door_glass(fm, 0.85, 'prairie'), right=right)
    elif ty == 'entryN':
        fm = '木部_白茶'; dm = '建具_茶'; tr = 0.5
        for a, b in ((-0.14, 0.05), (w-0.05, w+0.14)): m.fbox(fr, a, b, 0, h, -T, 0.05, fm)
        m.fbox(fr, -0.14, w+0.14, h-0.05, h+0.14, -T, 0.055, fm); m.fbox(fr, -0.2, w+0.2, h+0.14, h+0.19, 0, 0.12, fm)
        m.fbox(fr, 0.05, w-0.05, h-0.05-tr-0.07, h-0.05-tr, -T, 0.02, fm)
        for a in (0.05, w/2+0.02): sash(m, fr.sub(a, h-0.05-tr, c0), w/2-0.07, tr, st=0.04, rb=0.04, rt=0.04, pat=(3, 2), mat=dm)
        m.fbox(fr, w/2-0.02, w/2+0.02, h-0.05-tr, h-0.05, -0.12, 0.0, fm)
        for right in (False, True):
            leaf(f'{n}扉_{"右" if right else "左"}', coll, fr.sub(w/2+0.002 if right else 0.05, 0.015, c0), w/2-0.054, h-0.05-tr-0.09, '玄関扉', door_glass(dm, 0.9, (2, 4)), right=right, open_sign=-1)
    elif ty == 'panel':
        casing(m, fr, w, h, 0.12, sill=False); lining(m, fr, w, h, T, '窓枠_水色', bottom=False)
        r = op.kw.get('swing', 1) < 0
        leaf(n+'扉', coll, fr.sub(0.027, 0.01, c0), w-0.054, h-0.04, '外部扉', door_panel('建具_青濃'), right=r, open_sign=-1)

# ---------------------------------------------------------------- 出窓 (図5・図6)
def build_bay(m, op, coll, lampname=None):
    """2F子供室の出窓. 外壁面 y=out から南へ張り出す"""
    y0 = op.out; xc = op.mid(); W = op.w; D = 0.78; fw = 1.86       # 張出し, 正面幅
    z0, z1 = op.z0, op.z1; sill = 5.78; mz = 7.80; tz1 = 8.36
    xl, xr = xc-W/2+0.06, xc+W/2-0.06; fl, frr = xc-fw/2, xc+fw/2
    pts = [(xl, y0), (fl, y0-D), (frr, y0-D), (xr, y0)]
    sides = [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[3])]
    fm, sm = '窓枠_水色', '建具_青'
    for i, (a, b) in enumerate(sides):
        fr, L = wall_frame(a, b, 0.0)
        # 腰壁 + X飾り
        m.fbox(fr, 0, L, z0, sill, -0.08, 0, fm)
        m.fbox(fr, -0.03, L+0.03, z0-0.0, z0+0.07, 0, 0.045, fm); m.fbox(fr, -0.02, L+0.02, sill-0.12, sill-0.05, 0, 0.03, fm)
        n = 2 if i == 1 else 1; pw = (L-0.10*(n+1))/n
        for k in range(n+1): x = k*(pw+0.10); m.fbox(fr, x, x+0.10, z0+0.07, sill-0.12, 0, 0.03, fm)
        for k in range(n):
            x = 0.10+k*(pw+0.10); q0, q1 = z0+0.085, sill-0.135; 
            m.beam(fr.P(x, q0, 0.012), fr.P(x+pw, q1, 0.012), 0.03, 0.03, fm, fr.c, 0.8); m.beam(fr.P(x, q1, 0.016), fr.P(x+pw, q0, 0.016), 0.03, 0.03, fm, fr.c, 0.8)
        # 窓台・無目・冠
        m.fbox(fr, -0.05, L+0.05, sill-0.05, sill, -0.12, 0.09, fm)
        m.fbox(fr, -0.02, L+0.02, mz, mz+0.12, -0.08, 0.03, fm); m.fbox(fr, -0.05, L+0.05, mz+0.12, mz+0.17, -0.08, 0.075, fm)
        m.fbox(fr, -0.02, L+0.02, tz1, z1, -0.08, 0.03, fm); m.fbox(fr, -0.09, L+0.09, z1, z1+0.09, -0.1, 0.13, fm); m.fbox(fr, -0.14, L+0.14, z1+0.09, z1+0.15, -0.1, 0.19, fm)
        # 欄間
        sash(m, fr.sub(0.08, mz+0.17, -0.04), L-0.16, tz1-mz-0.17, st=0.04, rb=0.04, rt=0.04, pat='prairie' if i == 1 else (3, 2), mat=sm)
        # 建具
        zh = mz-sill
        if i == 1:
            m.fbox(fr, 0.08, 0.30, sill, mz, -0.07, 0.01, fm); m.fbox(fr, L-0.30, L-0.08, sill, mz, -0.07, 0.01, fm)
            cw = (L-0.60)/2
            for right in (False, True):
                leaf(f'出窓_正面{"右" if right else "左"}', coll, fr.sub(L/2+0.002 if right else 0.30, sill+0.005, -0.035), cw-0.002, zh-0.01, '出窓', sash_b(pat='prairie', mat=sm), right=right)
        else:
            m.fbox(fr, 0.08, 0.16, sill, mz, -0.07, 0.01, fm); m.fbox(fr, L-0.16, L-0.08, sill, mz, -0.07, 0.01, fm)
            leaf(f'出窓_{"左脇" if i == 0 else "右脇"}', coll, fr.sub(0.16, sill+0.005, -0.035), L-0.32, zh-0.01, '出窓脇', sash_b(pat='prairie', mat=sm), right=(i == 2))
    # 隅柱
    for k, (x, y) in enumerate(pts):
        yy = y if k in (1, 2) else y-0.04
        m.box(x-0.078, x+0.078, yy-0.054, yy+0.09, z0-0.056, z1-0.004, fm)
    # 床・天井・持送り
    zf = [(p[0], p[1]) for p in pts]
    m.extrude([zf[::-1] if False else zf], fm, Fr((0, 0, z0-0.05), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.05)
    m.extrude([zf], '出窓座', Fr((0, 0, sill-0.06), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.05)
    m.extrude([zf], '木部_クリーム', Fr((0, 0, z1-0.02), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.05)
    for x in (fl+0.02, frr-0.02, xl+0.05, xr-0.05):
        yy = y0-D+0.02 if abs(x-xc) < fw/2+0.01 else y0-0.10
        m.lathe([(0.0001, -0.22), (0.05, -0.17), (0.035, -0.12), (0.075, -0.07), (0.075, 0)], 10, TR(x, yy, z0-0.05), fm)
    return pts, z1+0.15
