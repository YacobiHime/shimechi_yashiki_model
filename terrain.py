"""地形: 庭・石垣の段差・干潟・崖・湾・村の野原・遠い山. 点群→Delaunay で1枚のメッシュ"""
import numpy as np, math
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from scipy.spatial import Delaunay, cKDTree
from scipy.interpolate import LinearNDInterpolator
RNG = np.random.default_rng(11)

# ------------------------------------------------ 平面の線 (図1の配置図から)
WALL_W = [(-27.6, -11.3), (-26.4, -11.4), (-24, -11.6), (-22, -12.2), (-19.8, -13.5), (-18.2, -15), (-16.6, -16.3), (-14.4, -17.3), (-12.4, -17.7), (-10.4, -18), (-8.6, -18.4), (-7.2, -18.6)]
WALL_E = [(-1.2, -18.8), (-0.2, -17.9), (0.75, -16.4), (1.8, -15.0), (3.2, -14.2), (5.0, -13.8), (6.8, -13.65), (8.6, -13.8), (8.95, -15.1), (10.8, -15.2), (13.6, -15.0), (15.8, -14.0), (17.8, -12.4), (19.8, -11.0)]
GX, GYF = -4.2, -20.2                         # 水門の中心X, 前面Y
BAST = [(GX-3.0, -18.6), (GX-3.0, GYF), (GX+3.0, GYF), (GX+3.0, -18.6)]
WALL = WALL_W+BAST[1:3]+WALL_E
COURT = sbox(GX-1.75, -19.35, GX+1.75, -17.95); PASS = sbox(GX-1.0, -20.9, GX+1.0, -19.2); STAIR = sbox(GX-1.0, -18.0, GX+1.0, -14.95)          # 水門裏の中庭と階段
HILL_B = [(28.8, 28.7), (27, 20), (24, 14), (20, 10), (18.0, 8), (18.3, 4), (18.3, -0.5), (17.8, -2.5), (17.6, -5.3), (18.2, -7.7), (20.2, -9.6), (24, -12.5), (30, -13.5), (38, -17), (60, -29), (90, -45), (122, -80), (135, -125), (134, -160), (160, -200), (230, -235)]
GARDEN = Polygon(WALL[::1]+HILL_B[:11][::-1]+[(25.3, 29.4), (21.8, 30.4), (14.8, 32.2), (7.3, 32.8), (-0.1, 33.0), (-11.2, 33.2), (-22.0, 33.6), (-22.6, 27), (-23.6, 20), (-23.2, 14), (-24.6, 8), (-25.6, 0), (-27.2, -5)]).buffer(0)
S_SHORE = [(27, -16.5), (38, -23), (60, -37), (88, -54), (112, -88), (120, -128), (112, -155), (101, -172), (92, -196), (76, -219), (41, -248), (-26, -268), (-77, -275), (-206, -276), (-330, -254), (-452, -232), (-562, -208), (-758, -163), (-947, -97), (-1085, -26), (-1171, 49), (-1240, 95), (-1300, 60), (-1380, -80), (-1600, -420), (-2100, -900), (-3500, -1300), (-9000, -2500)]
N_SHORE = [(-27.6, -11.6), (-34, -13), (-45, -10), (-62, -2), (-88, 8), (-108, 30), (-150, 72), (-250, 142), (-450, 270), (-658, 430), (-820, 500), (-935, 480), (-1030, 398), (-1085, 425), (-1090, 510), (-1250, 590), (-1500, 680), (-1766, 750), (-1933, 719), (-2010, 770), (-2600, 1050), (-4000, 1900), (-9000, 5200)]
BAY = Polygon([(p[0], p[1]) for p in WALL]+[(22, -12.6)]+S_SHORE+N_SHORE[::-1]).buffer(0)
HILL = Polygon(HILL_B+[(330, -190), (900, -100), (1500, 400), (900, 900), (300, 400), (90, 120), (45, 60)]).buffer(0)
ROAD_S = [(118, -420), (104, -378), (83, -348), (70, -326), (67, -304), (62, -288), (50, -278), (29, -281), (0, -293), (-37, -307), (-78, -313), (-128, -313), (-230, -300), (-379, -268), (-574, -224), (-766, -182), (-960, -112), (-1100, -38), (-1180, 40)]          # 図8の海沿いの道
ROAD_S2 = [(-78, -315), (-70, -345), (-48, -376), (-62, -408), (-120, -430), (-215, -424), (-330, -392), (-470, -352), (-640, -300), (-800, -230)]
ROAD_N = [(-160, 62), (-60, 41), (-21, 38.5), (1.8, 37.4), (14, 37.2), (25, 39), (34, 47), (43, 64), (64, 104), (94, 150), (130, 240), (190, 420)]

# ------------------------------------------------ ノイズ
def _h(i, j, s):
    n = np.sin(i*127.1+j*311.7+s*74.7)*43758.5453; return n-np.floor(n)
def vn(x, y, s=0):
    i, j = np.floor(x), np.floor(y); f, g = x-i, y-j; f = f*f*f*(f*(f*6-15)+10); g = g*g*g*(g*(g*6-15)+10)
    return (_h(i, j, s)*(1-f)+_h(i+1, j, s)*f)*(1-g)+(_h(i, j+1, s)*(1-f)+_h(i+1, j+1, s)*f)*g
def fbm(x, y, sc, o=4, s=0, r=0.5):
    v = 0; a = 1; t = 0
    for k in range(o): v = v+a*vn(x/sc*2**k+17.3*k, y/sc*2**k-9.1*k, s+k); t += a; a *= r
    return v/t
ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def dist(line, x, y): return shapely.distance(shapely.points(x, y), line)
def inside(poly, x, y): return shapely.contains_xy(poly, x, y)
for g in (GARDEN, BAY, HILL): shapely.prepare(g)

ISL_X = np.array([[-15, 10], [-28, 12], [-45, 13], [-60, 9], [-83, 13], [-105, 28], [-120, 36], [-145, 40], [-165, 34], [-200, 12], [-235, -30], [-265, -90], [-400, -100]])       # 草地が始まるX (Yごと)
HILLS = [(-2700, -950, 900, 420, 210), (-2000, -1300, 900, 500, 200), (-3500, -700, 700, 300, 170), (-1250, -900, 520, 330, 62), (-650, -900, 500, 330, 48), (-200, -950, 420, 300, 70), (-4300, -900, 800, 330, 80), (300, -900, 500, 350, 85),
         (-620, 640, 300, 210, 15), (-1150, 760, 330, 210, 42), (-1900, 1150, 500, 260, 62), (-2700, 1500, 600, 300, 74), (-3300, 1000, 330, 110, 34), (-2450, 560, 170, 60, 20), (-4200, 1700, 700, 300, 80), (-5200, 600, 900, 160, 45), (350, 900, 700, 400, 12)]
def spit(x, y):
    """図7の足元の砂地 (楕円, 1=縁)"""
    u, v = (x-94.7), (y+164.7); a = math.radians(33); p, q = u*math.cos(a)+v*math.sin(a), -u*math.sin(a)+v*math.cos(a); return np.hypot(p/8.0, q/4.1)*(1+0.5*(fbm(x, y, 3.0, 3, 93)-0.5))
def bankz(x, y, dwall):
    """石垣の両端に寄せた土手 (茂みが石垣の足元を隠す)"""
    w = np.maximum(1-ss(x, -24.5, -18.5), ss(x, 11.5, 17.5)); return -1.0-0.60*dwall-6*(1-w)+0.5*(fbm(x, y, 3.5, 3, 91)-0.5)
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); n1 = fbm(x, y, 26, 4, 3); n2 = fbm(x, y, 7, 3, 8)
    bay, gar, hil = inside(BAY, x, y), inside(GARDEN, x, y), inside(HILL, x, y)
    dsh = dist(BAY.exterior, x, y); dg = dist(GARDEN, x, y); dwall = dist(LineString(WALL), x, y)
    # ---- 陸の目標高
    P = 1.2+2.2*fbm(x, y, 120, 3, 5)
    P = P+ss(y, 60, 400)*4*fbm(x, y, 220, 3, 12)
    for hx, hy, rx, ry, h in HILLS:
        q = ((x-hx)/rx)**2+((y-hy)/ry)**2; P = P+h*np.exp(-q*1.4)*(0.62+0.76*fbm(x, y, max(rx, ry)*0.35, 5, int(abs(hx)) % 97, 0.55))
    P = P+50*np.exp(-(((x-302)/98)**2+((y+338)/112)**2)**1.3)                                    # 図8の展望の丘
    west = ss(-x, 26, 60)*(1-ss(-x, 150, 260))*ss(-y, -120, 10); P = P*(1-west*0.6)-0.9*west      # 屋敷の西の林
    h = P
    w = 14+22*ss(-y, 120, 260)+10*n1; bank = ss(dsh, 0, w); shore = -4.05+0.8*n1
    h = shore+(h-shore)*bank
    # ---- 東の丘と崖 (図5右, 図7右)
    dh = dist(HILL.exterior, x, y); far = ss(np.hypot(x-60, y+20), 180, 420); cl = ss(x, 24, 40)*(1-ss(y, 0, 20))              # cl=崖になる区間
    top = (27+11*fbm(x, y, 60, 4, 21))*(1-far)+(10+20*fbm(x, y, 300, 3, 23))*far; top = np.maximum(top, P)
    wr = far*260; rise = (1-cl)*(0.72*ss(dh, 0, 16+6*n1+wr)+0.28*ss(dh, 10, 46+wr*1.6))+cl*(0.10*ss(dh, 0, 5)+0.62*ss(dh, 3.5+4*n2, 11+5*n2)+0.28*ss(dh, 9, 40)); base = np.where(dsh < 40, np.minimum(0.0, -3.4+0.33*dsh), 0.0)
    hh = base+(top-base)*rise+cl*np.where((dh > 2) & (dh < 16), (n2-0.5)*7.0+(fbm(x, y, 3.2, 3, 19)-0.5)*3.0+5.5*(0.35-2*np.abs(fbm(x, y, 7.5, 3, 77)-0.5)), 0); h = np.where(hil, hh, h)
    # ---- 干潟: 沖ほど深く, 草の島は浅い台地
    xb = np.interp(-y, -ISL_X[:, 0], ISL_X[:, 1]); e = ss(x-xb, -4, 36)*(1-ss(dsh, 150, 190)); sh = np.exp(-dsh/7.0)*ss(dwall, 3, 14)
    wx, wy = x+9*(fbm(x, y, 22, 3, 31)-0.5)*2, y+9*(fbm(x, y, 22, 3, 37)-0.5)*2
    isl = 0.62*fbm(wx*0.62+y*0.18, wy*1.12, 8.5, 4, 41, 0.50)+0.38*fbm(wx*0.7+y*0.2, wy*1.2, 21, 3, 47, 0.5); near = np.exp(-dsh/13.0)
    thr = 0.665-0.150*e+0.055*np.exp(-((x-74)**2+(y+142)**2)/42.0**2)+0.045*np.exp(-((x-84)**2+(y+148)**2)/16.0**2)-0.16*near*ss(dwall, 5, 20)
    for ix, iy, rx, ry in ((15.5, -59.5, 6.0, 2.3), (7.2, -74.5, 4.0, 2.3), (12.5, -67, 2.2, 1.0), (21, -66, 4, 1.6), (2.5, -84, 1.6, .8), (-31, -40, 4, 1.4)): isl = np.maximum(isl, thr+0.16*(1.25-((x-ix)/rx)**2-((y-iy)/ry)**2)+0.25*(n2-0.5))          # 図3の小島
    f7 = (1-ss(np.hypot(x-86, y+156), 17, 29))*ss(x, 66, 74); i7 = thr+0.95*(0.60*fbm(x+3*n2, y*1.35, 5.2, 3, 71)+0.40*fbm(x, y*1.2, 2.3, 2, 73)-0.525-0.060*ss(-((x-95)*.839+(y+165)*.545), -1, 9)*(1-0.5*ss(np.hypot(x-95, y+165), 14, 26))); isl = isl*(1-f7)+i7*f7          # 図7: 水路で割れた小さな草の島
    m = ss(isl, thr, thr+0.035)
    pl = -3.98+0.40*ss(isl, thr, thr+0.13)+0.40*near*ss(dwall, 6, 30)+0.16*(n2-0.5); floor = -5.42-1.4*(1-e)*ss(dsh, 6, 60)-6*ss(dsh, 150, 500)+0.5*(n1-0.5)+0.55*sh+0.3*ss(isl, thr-0.12, thr)
    floor = np.where(dwall < 6, np.maximum(floor, -5.05), floor)
    b = floor+(pl-floor)*m; b = np.maximum(b, np.where(dwall > 8, -4.05+0.8*n1-0.42*dsh, -99)); b = np.maximum(b, bankz(x, y, dwall)); rs = spit(x, y); b = np.where(rs < 1.6, np.maximum(np.where(rs < 1.1, np.minimum(b, -3.6), b), -2.95-0.62*rs**2-0.45*np.maximum(0, rs-1)), b); m = m*ss(rs, 1.0, 1.25)          # 図7の人物が立つ砂地
    h = np.where(bay, b, h)
    # ---- 庭: ほぼ平ら / 縁はなじませる
    g0 = 0.05*(fbm(x, y, 9, 3, 51)-0.5)*2; h = np.where(gar, g0, h)
    edge = (~gar) & (~bay) & (~hil); k = ss(dg, 0, 16); h = np.where(edge, g0*(1-k)+np.minimum(h, 2.5+0.30*dg)*k, h)
    SHORES = shapely.union_all([LineString(S_SHORE), LineString(N_SHORE), LineString([WALL[0], N_SHORE[0]]), LineString([WALL[-1], (22, -12.6), S_SHORE[0]])]); lim = -3.95+0.55*dist(SHORES, x, y)*(1+0.35*(n2-0.5))
    h = np.where((~bay) & (~hil), np.minimum(h, np.maximum(lim, -3.95)), h); h = np.where(hil & (dh < 14), np.minimum(h, lim+0.7*dh), h)
    # ---- 道
    for rd, wd in ((ROAD_N, 3.2), (ROAD_S, 3.0), (ROAD_S2, 2.5)):
        d = dist(LineString(rd), x, y); z = {id(ROAD_N): 0.0, id(ROAD_S): 1.6, id(ROAD_S2): 3.2}[id(rd)]; k = ss(d, wd+1.0, wd+9.0); h = np.where(bay, h, z*(1-k)+h*k)
    return h, m*bay*(h < -3.0)

# ------------------------------------------------ 点群
def hexgrid(x0, x1, y0, y1, s, jit=0.28):
    dy = s*0.866; ys = np.arange(y0, y1, dy); out = []
    for i, yy in enumerate(ys): xs = np.arange(x0+(s/2 if i % 2 else 0), x1, s); out.append(np.stack([xs, np.full_like(xs, yy)], 1))
    p = np.concatenate(out); return p+RNG.uniform(-jit*s, jit*s, p.shape)
def along(line, s):
    L = LineString(line); n = max(2, int(L.length/s)); return np.array([L.interpolate(i/n, normalized=True).coords[0] for i in range(n+1)])
def build_points():
    lv = [(1.25, sbox(-31, -30, 34, 38)), (0.75, Point(87, -158).buffer(30)), (1.3, LineString(HILL_B[9:20]).buffer(19).intersection(HILL)), (1.7, sbox(-34, -120, 74, 42)), (2.3, sbox(-60, -290, 140, 60)), (6.5, sbox(-190, -420, 330, 190)), (16, sbox(-700, -620, 620, 480)), (45, sbox(-1900, -1500, 1300, 1400)), (130, sbox(-5200, -3000, 2600, 3200)), (420, sbox(-11000, -7000, 6000, 8000))]
    pts = []; done = None
    for s, reg in lv:
        x0, y0, x1, y1 = reg.bounds; p = hexgrid(x0, x1, y0, y1, s); k = shapely.contains_xy(reg, p[:, 0], p[:, 1])
        if done is not None: k &= ~shapely.contains_xy(done, p[:, 0], p[:, 1])
        pts.append(p[k]); done = reg if done is None else unary_union([done, reg])
    P = np.concatenate(pts)
    # 段差線: 上端(庭側)と下端(干潟側)を 0.3m 離して密に打つ
    wl = LineString(WALL); hi, lo = wl.offset_curve(0.62), wl.offset_curve(0.30); A, B = along(hi, 0.35), along(lo, 0.35)
    co = unary_union([COURT, STAIR, PASS]); C1, C2 = along(co.buffer(0.35, join_style=2).exterior.coords, 0.3), along(co.buffer(0.08, join_style=2).exterior.coords, 0.3)
    keep = (shapely.distance(shapely.points(P), wl) > 1.15) & (shapely.distance(shapely.points(P), co) > 0.7)
    P = P[keep]; A = A[shapely.distance(shapely.points(A), co) > 0.36]
    sh = np.concatenate([along([p for p in S_SHORE if p[0] > -700], 2.5), along([p for p in N_SHORE if p[0] > -160], 2.0)]); t = cKDTree(P); d, _ = t.query(sh); sh = sh[d > 0.7]
    allp = np.concatenate([P, sh, A, B, C1[:-1], C2[:-1]]); tag = np.concatenate([np.zeros(len(P)+len(sh), int), np.full(len(A), 1), np.full(len(B), 2), np.full(len(C1)-1, 1), np.full(len(C2)-1, 3)])
    _, u = np.unique(np.round(allp, 3), axis=0, return_index=True); return allp[u], tag[u]
_T = {}
def tin():
    if _T: return _T
    p, tag = build_points(); z, isl = height(p[:, 0], p[:, 1]); cx = shapely.contains_xy(unary_union([COURT, STAIR, PASS]).buffer(0.05), p[:, 0], p[:, 1])
    dW = dist(LineString(WALL), p[:, 0], p[:, 1]); up_ = (tag == 1) & inside(GARDEN, p[:, 0], p[:, 1]) & (dW > 0.45); z[tag == 1] = -4.95; z[up_] = 0.0; lo = tag == 2; z[lo] = np.minimum(z[lo], np.maximum(-4.9, bankz(p[lo, 0], p[lo, 1], 0.3))); z[(tag == 3) | cx] = -3.6; isl[tag > 0] = 0
    d = Delaunay(p); f = d.simplices; a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; cr = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); f = np.where(cr[:, None] < 0, f[:, ::-1], f)
    L = np.linalg.norm(np.stack([a-b, b-c, c-a]), axis=2).max(0); _T.update(p=p, z=z, isl=isl, f=f, tag=tag, tri=d, f_z=LinearNDInterpolator(d, z), f_i=LinearNDInterpolator(d, isl)); return _T
def ground(x, y): return tin()['f_z'](np.asarray(x, float), np.asarray(y, float))
def masks():
    """頂点ごとの塗り分け (0-1)"""
    T = tin(); x, y, z = T['p'][:, 0], T['p'][:, 1], T['z']; f = T['f']; v = np.column_stack([x, y, z]); n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); vn_ = np.zeros_like(v)
    for k in range(3): np.add.at(vn_, f[:, k], n)
    vn_ /= np.linalg.norm(vn_, axis=1)[:, None]+1e-9; sl = 1-vn_[:, 2]
    bay, gar, hil = inside(BAY, x, y), inside(GARDEN, x, y), inside(HILL, x, y); dsh = dist(BAY.exterior, x, y); n1 = fbm(x, y, 11, 4, 61)
    dwall = dist(LineString(WALL), x, y); south = (y < -140)
    M = {}
    M['岩'] = np.where(hil, ss(sl+0.35*(n1-0.5), 0.34, 0.52), 0)*(1-ss(np.hypot(x, y), 700, 1500))
    M['泥'] = np.where(bay, 1-T['isl'], 0)
    M['砂'] = np.where(south, np.where(bay, ss(-dsh, -9, -3), ss(-dsh, -5+4*n1, 0)), 0)*(1-T['isl']*0.8)*np.where(x < 125, 1, 0)
    M['砂'] = np.maximum(M['砂'], (1-ss(spit(x, y), 1.35, 1.75))*bay); M['泥'] = M['泥']*(1-(1-ss(spit(x, y), 1.35, 1.75))*bay)
    wood = np.where(hil, 1, 0)*(1-M['岩']); wood = np.where((~bay) & (~hil) & (~gar) & (y > -30), ss(-x, 26, 32)*(1-ss(-x, 200, 330)), wood); M['林床'] = np.clip(wood, 0, 1)
    d = np.minimum.reduce([dist(LineString(r), x, y) for r in (ROAD_N, ROAD_S, ROAD_S2)]); M['道'] = np.where(bay, 0, 1-ss(d, 2.0, 3.4))
    M['庭'] = gar.astype(float); M['干潟草'] = T['isl']*bay
    fr = ss(fbm(x, y, 420, 4, 71), 0.46, 0.56)*(~bay)*(~gar)*ss(np.hypot(x-20, y+100), 240, 420); hill = ss(z, 9, 26); M['森'] = np.clip(np.maximum(fr, hill*(np.hypot(x, y) > 260)), 0, 1)*(1-M['道'])
    return M
if __name__ == '__main__':
    import time; t = time.time(); T = tin(); M = masks(); print('pts', len(T['p']), 'tris', len(T['f']), round(time.time()-t, 1), 's  z range', T['z'].min(), T['z'].max())
    from PIL import Image
    W, H_ = 900, 900
    def sheet(x0, x1, y0, y1):
        X, Y = np.meshgrid(np.linspace(x0, x1, W), np.linspace(y1, y0, H_)); Z = ground(X, Y); I = T['f_i'](X, Y); gx = np.gradient(Z, axis=1)/((x1-x0)/W); gy = -np.gradient(Z, axis=0)/((y1-y0)/H_); sh = np.clip(0.62-0.35*(gx*0.7-gy*0.7)/np.sqrt(1+gx*gx+gy*gy)*1.6, 0.1, 1.2)
        c = np.zeros((H_, W, 3)); land = np.array([150, 170, 100.]); c[:] = land; c[Z > 15] = (90, 130, 80); c[Z > 60] = (120, 130, 110); c[Z < -3.45] = (150, 160, 110); c[Z < -4.3] = (150, 130, 100); c[Z < -5.0] = (110, 140, 170); c[I > 0.5] = (110, 170, 70); return np.clip(c*sh[..., None], 0, 255).astype(np.uint8)
    im = np.concatenate([sheet(-60, 150, -290, 60)[:, :, :], sheet(-1700, 700, -1400, 1000)], 1); Image.fromarray(im).save('terrain.png')
