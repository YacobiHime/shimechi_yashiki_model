"""空の絵(正距円筒図)を昼/夕/夜で描く: python skypaint.py 昼 out.jpg"""
import numpy as np, sys, math
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
W, H = 4096, 2048
def tile(seed, beta, n=1024):
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n)*n; kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); k[0, 0] = 1; a = k**(-beta/2); a[k < 2.0] *= 0.35; a[0, 0] = 0; z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n)))*a).real; z = (z-z.mean())/z.std(); return z.astype(np.float32)
class Tex:
    def __init__(s, seed, beta): t = tile(seed, beta); s.L = [t]+[gaussian_filter(t, q, mode='wrap') for q in (1.5, 3, 6, 12)]
    def __call__(s, x, y, lod): 
        lod = np.clip(lod, 0, 3.999); i = lod.astype(int); f = lod-i; out = np.zeros_like(x); n = 1024
        for k in range(5):
            m = (i == k) | (i+1 == k)
            if not m.any(): continue
            v = map_coordinates(s.L[k], [(y[m]*n) % n, (x[m]*n) % n], order=1, mode='wrap'); w = np.where(i[m] == k, 1-f[m], f[m]); out[m] += v*w
        return out
ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
lin = lambda c: np.where(np.array(c)/255 <= .04045, np.array(c)/255/12.92, ((np.array(c)/255+.055)/1.055)**2.4).astype(np.float32)
mix = lambda a, b, t: a*(1-t[..., None])+b*t[..., None]
def grad(z, stops):
    zs = [q for q, _ in stops]; C = np.array([lin(c) for _, c in stops]); return np.stack([np.interp(z, zs, C[:, k]) for k in range(3)], -1).astype(np.float32)
def paint(kind):
    v = np.arange(H//2+40); lat = np.pi/2-(v+.5)/H*np.pi; a = (.5-(np.arange(W)+.5)/W)*2*np.pi; A, LA = np.meshgrid(a, lat); z = np.sin(LA).astype(np.float32); cz = np.cos(LA); x, y = (cz*np.cos(A)).astype(np.float32), (cz*np.sin(A)).astype(np.float32)
    az = (np.pi/2-A) % (2*np.pi); zz = np.maximum(z, 0); q = 1/(zz+.085); px, py = x*q, y*q; lod = np.clip(np.log2(q*.55), 0, 4)
    T1, T2, T3 = Tex({'昼': 5, '夕': 14, '夜': 23}[kind], 3.0), Tex(31, 3.4), Tex(47, 2.5)
    def cloud(s, ox, oy, warp=.05, st=1.0): u, w = px*s*st+ox, py*s+oy; wx = T2(u*.5+.3, w*.5, lod)*warp; wy = T2(u*.5, w*.5+.7, lod)*warp; return u+wx, w+wy
    def sundir(azd, el): t = math.radians(azd); return np.array([math.sin(t)*math.cos(math.radians(el)), math.cos(t)*math.cos(math.radians(el)), math.sin(math.radians(el))])
    def glow(d, p): c = np.clip(x*d[0]+y*d[1]+z*d[2], 0, 1); return c**p
    def layer(col, s, ox, oy, th, w, lit, sh, L, amp=1.0, k=.55, warp=.02, thick=.9, fine=.24, off=.012, st=1.0):
        u, v_ = cloud(s, ox, oy, warp, st); puff = lambda a, b, q: fine*1.5*(.80-np.abs(T3(a*1.7, b*1.7, lod+q)))+fine*.9*(.80-np.abs(T3(a*4.3+.37, b*4.3+.11, lod+1.0+q))); n = T1(u, v_, lod)+puff(u, v_, .3); n2 = T1(u+L[0]*off*3, v_+L[1]*off*3, lod+.6)+puff(u+L[0]*off, v_+L[1]*off, .8); d = ss(n, th-w, th+w)*amp; li = np.clip(.62+(n-n2)*k-ss(n, th+.25, th+1.7)*thick*.62, 0, 1); return mix(col, mix(np.broadcast_to(lin(sh), col.shape), np.broadcast_to(lin(lit), col.shape), li), d), d
    if kind == '昼':
        S = sundir(212, 47); col = grad(zz, [(0, (216, 220, 204)), (.06, (206, 217, 206)), (.22, (170, 202, 206)), (.55, (128, 176, 198)), (1, (104, 156, 188))]); L = (S[0], S[1])
        col, d0 = layer(col, .045, .12, .35, .55, .9, (222, 224, 214), (186, 200, 206), L, .70, .3, .03, .5)
        col, d1 = layer(col, .085, .40, .10, -.05, .50, (240, 233, 212), (176, 180, 186), L, .97, .55, .018, 1.0)
        col, d2 = layer(col, .16, .71, .52, .95, .40, (246, 240, 222), (190, 190, 194), L, .85, .5, .018, .8)
        g = glow(S, 60)*.35+glow(S, 700)*.6; col = col+g[..., None]*lin((255, 244, 214)); hz = np.exp(-zz/.035); col = mix(col, np.broadcast_to(lin((220, 221, 204)), col.shape), hz*.75); low = (196, 208, 200)
    elif kind == '夕':
        S = sundir(232, 21); L = (S[0], S[1]); wst = np.clip(np.cos(az-math.radians(255)), -1, 1)*.5+.5
        col = mix(grad(zz, [(0, (168, 176, 168)), (.10, (150, 166, 164)), (.3, (128, 146, 154)), (1, (98, 120, 140))]), grad(zz, [(0, (232, 214, 176)), (.10, (214, 206, 180)), (.3, (168, 178, 172)), (1, (104, 126, 144))]), wst**4)
        col, d0 = layer(col, .05, .52, .22, .05, .85, (170, 184, 172), (118, 132, 144), L, .85, .35, .03, .8)
        col, d1 = layer(col, .080, .33, .61, .35, .75, (196, 194, 176), (100, 115, 128), L, .90, .45, .02, 1.35)
        col, d2 = layer(col, .15, .15, .84, 1.15, .65, (222, 210, 184), (124, 134, 142), L, .62, .45, .02, .9)
        warm = np.clip(wst**7*np.exp(-zz/.22), 0, 1); col = mix(col, np.broadcast_to(lin((238, 212, 164)), col.shape), warm*.55); g = glow(S, 14)*.22+glow(S, 180)*.5+glow(S, 1800)*1.5; col = col+g[..., None]*lin((255, 214, 150)); hz = np.exp(-zz/.03); col = mix(col, mix(np.broadcast_to(lin((170, 176, 168)), col.shape), np.broadcast_to(lin((236, 214, 172)), col.shape), wst**4), hz*.7); low = (120, 124, 112)
    else:
        S = sundir(200, 40); L = (S[0], S[1]); col = grad(zz, [(0, (42, 104, 152)), (.08, (36, 98, 148)), (.25, (24, 80, 124)), (.55, (15, 58, 98)), (1, (9, 38, 72))])
        r = np.random.default_rng(3); star = np.zeros(z.shape, np.float32)
        for _ in range(0):
            t, zs = r.random()*W, r.uniform(.03, 1); j = (np.pi/2-math.asin(zs))/np.pi*H; b = r.random()**4*1.6+.10; sg = .75+b*.75; R = 5; j0, i0 = int(j), int(t); jj, ii = np.mgrid[max(0, j0-R):j0+R+1, i0-R:i0+R+1]; jj_ = np.clip(jj, 0, z.shape[0]-1); star[jj_, ii % W] += b*np.exp(-((jj-j)**2+((ii-t)*math.sqrt(1-zs*zs+1e-4))**2)/(2*sg*sg))
        base = col.copy(); col, d0 = layer(col, .055, .18, .47, .45, .75, (64, 118, 162), (30, 76, 116), L, .70, .4, .03, .6); col, d1 = layer(col, .085, .62, .30, .42, .45, (112, 132, 164), (46, 78, 112), L, .92, .5, .02, 1.1); col, d2 = layer(col, .15, .37, .07, 1.15, .42, (128, 146, 170), (60, 92, 126), L, .75, .45, .02, .9)
        col = col+(star*0*np.clip(1-d0*.6-d1-d2, 0, 1))[..., None]*np.array([.85, .95, 1.0]); c = x*S[0]+y*S[1]+z*S[2]; disc = ss(np.degrees(np.arccos(np.clip(c, -1, 1))), 1.5, 1.25); col = col+(glow(S, 40)*.10+glow(S, 500)*.25)[..., None]*lin((190, 214, 255)); col = mix(col, np.broadcast_to(np.array([1.6, 1.55, 1.35], np.float32), col.shape), disc*(1-.25*np.clip(d1, 0, 1))); hz = np.exp(-zz/.04); col = mix(col, np.broadcast_to(lin((46, 104, 146)), col.shape), hz*.6); low = (18, 34, 46)
    out = np.zeros((H, W, 3), np.float32); n = H//2; out[:n] = col[:n]; hor = col[n-1:n].mean(0) if False else col[n-1]; t = np.linspace(0, 1, H-n); f = ss(t, 0, .10); hb = gaussian_filter(hor, (40, 0), mode='wrap'); out[n:] = hb[None]*(1-f[:, None, None])+lin(low)[None, None]*f[:, None, None]
    c = np.clip(out, 0, 1); s = np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055); s = s+np.random.default_rng(1).normal(0, .004, s.shape[:2])[..., None]; return Image.fromarray((np.clip(s, 0, 1)*255+.5).astype(np.uint8))
if __name__ == '__main__': paint(sys.argv[1]).save(sys.argv[2], quality=93)
