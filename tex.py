"""手描き風テクスチャ(壁紙・布・絨毯・絵)を生成して .blend に同梱する"""
import math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = os.environ.get('TEXDIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'textures')); os.makedirs(OUT, exist_ok=True)

class Tile:
    """上下左右がつながる絵"""
    def __init__(s, n, bg, ss=3, seed=1, m=None):
        s.n = n; s.m = m or n; s.S = ss; s.im = Image.new('RGB', (n*ss, s.m*ss), bg); s.d = ImageDraw.Draw(s.im); s.r = random.Random(seed)
    def _off(s, pts, pad=0):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for ox in (-s.n, 0, s.n):
            for oy in (-s.m, 0, s.m):
                if max(xs)+ox > -pad and min(xs)+ox < s.n+pad and max(ys)+oy > -pad and min(ys)+oy < s.m+pad: yield ox, oy
    def poly(s, pts, col):
        for ox, oy in s._off(pts): s.d.polygon([((x+ox)*s.S, (y+oy)*s.S) for x, y in pts], fill=col)
    def line(s, pts, col, w):
        for ox, oy in s._off(pts, w): s.d.line([((x+ox)*s.S, (y+oy)*s.S) for x, y in pts], fill=col, width=max(1, int(w*s.S)), joint='curve')
    def leaf(s, x, y, L, W, a, col, bend=0.0):
        n = 8; L_, R_ = [], []
        for i in range(n+1):
            t = i/n; w = W*math.sin(math.pi*t**0.8)*0.5; aa = a+bend*t
            cx, cy = x+L*t*math.cos(aa), y+L*t*math.sin(aa); nx, ny = -math.sin(aa), math.cos(aa)
            L_.append((cx+nx*w, cy+ny*w)); R_.append((cx-nx*w, cy-ny*w))
        s.poly(L_+R_[::-1], col)
    def blob(s, x, y, r, col, sq=1.0, a=0.0):
        p = []
        for i in range(16):
            t = 2*math.pi*i/16; u, v = r*math.cos(t), r*sq*math.sin(t); p.append((x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a)))
        s.poly(p, col)
    def flower(s, x, y, r, n, col, cen, a0=0.0, w=0.62):
        for i in range(n): s.leaf(x, y, r, r*w, a0+2*math.pi*i/n, col)
        s.blob(x, y, r*0.22, cen)
    def done(s, blur=0.0):
        im = s.im
        if blur: im = im.filter(ImageFilter.GaussianBlur(blur*s.S))
        return im.resize((s.n, s.m), Image.LANCZOS)

def vary(c, r, k=14): return tuple(max(0, min(255, int(v+r.uniform(-k, k)))) for v in c)
def texture_noise(im, amt=5, seed=0):
    """紙・布の細かいむら"""
    a = np.asarray(im, np.float32); g = np.random.default_rng(seed); h, w = a.shape[:2]
    n = g.normal(0, 1, (h, w)); f = np.fft.fft2(n); ky = np.fft.fftfreq(h)[:, None]; kx = np.fft.fftfreq(w)[None]; k = np.sqrt(kx*kx+ky*ky)
    lo = np.real(np.fft.ifft2(f*np.exp(-(k*60)**2))); lo /= lo.std()+1e-9
    return Image.fromarray(np.clip(a+(n*0.5+lo*0.8)[..., None]*amt, 0, 255).astype(np.uint8))

def wall_marnie():
    """図6: 青緑の地に青い花束"""
    t = Tile(1024, (140, 166, 138), 2, 5); r = t.r
    for gx in range(3):
        for gy in range(3):
            cx = (gx+0.5*(gy % 2))*1024/3+r.uniform(-30, 30); cy = gy*1024/3+r.uniform(-30, 30)
            for k in range(3):                                   # 蔓
                a = r.uniform(0, 6.28); p = [(cx, cy)]
                for i in range(12): a += r.uniform(-0.35, 0.35); p.append((p[-1][0]+15*math.cos(a), p[-1][1]+15*math.sin(a)))
                t.line(p, (104, 122, 92), 2.4)
                for i in range(2, 12, 2):
                    sg = 1 if i % 4 else -1; t.leaf(*p[i], r.uniform(20, 32), r.uniform(8, 12), a+sg*0.9, vary(r.choice([(96, 122, 92), (112, 116, 78), (84, 118, 108)]), r), 0.3*sg)
                t.flower(*p[-1], r.uniform(9, 13), 5, vary((150, 136, 96), r), (110, 100, 70), a)
            for k in range(3):                                   # 青い花
                x, y = cx+r.uniform(-34, 34), cy+r.uniform(-34, 34); s = r.uniform(26, 40)
                t.flower(x, y, s, r.choice([4, 5]), vary((70, 126, 160), r, 12), (54, 92, 130), r.uniform(0, 6), 0.7); t.flower(x, y, s*0.62, 5, vary((92, 150, 176), r, 10), (60, 96, 130), r.uniform(0, 6), 0.6)
            for k in range(5): x, y = cx+r.uniform(-150, 150), cy+r.uniform(-150, 150); t.leaf(x, y, r.uniform(16, 26), 8, r.uniform(0, 6), vary((82, 128, 146), r))
    return texture_noise(t.done(0.5), 3)
def quilt():
    """図6: ベッドカバー"""
    t = Tile(1024, (203, 193, 156), 2, 9); r = t.r
    for gx in range(6):
        for gy in range(6):
            cx = (gx+0.5*(gy % 2))*1024/6+r.uniform(-22, 22); cy = gy*1024/6+r.uniform(-22, 22); a = r.uniform(0, 6.28); g = vary((86, 116, 82), r)
            p = [(cx, cy)]; aa = a
            for i in range(9): aa += r.uniform(0.02, 0.26)*(1 if gx % 2 else -1); p.append((p[-1][0]+13*math.cos(aa), p[-1][1]+13*math.sin(aa)))
            t.line(p, g, 2.6)
            for i in range(1, 9): sg = 1 if i % 2 else -1; t.leaf(*p[i], r.uniform(22, 34), 9, aa+sg*0.8, vary(g, r, 10), 0.4*sg)
            fc = r.choice([(204, 104, 74), (214, 128, 92), (186, 84, 70)])
            for k in range(5): t.leaf(*p[-1], r.uniform(24, 34), 13, aa-0.9+0.45*k, vary(fc, r), 0.1)
            if r.random() < 0.6: t.flower(cx+r.uniform(-60, 60), cy+r.uniform(-60, 60), 13, 5, vary((210, 140, 104), r), (150, 90, 60), a)
    return texture_noise(t.done(0.5), 4)
def damask():
    """R=模様マスク (部屋ごとに着色)"""
    t = Tile(512, (0, 0, 0), 3, 3)
    def motif(cx, cy, s):
        for sg in (-1, 1):
            for i, (L, W, a) in enumerate([(120, 44, 0.25), (104, 40, 0.75), (84, 34, 1.25), (66, 26, 1.8), (50, 22, 2.4)]): t.leaf(cx, cy+18*s, L*s, W*s, -math.pi/2+sg*a, (255, 255, 255), sg*0.5)
            p = [(cx, cy+20*s)]; a = math.pi/2+sg*0.5
            for i in range(14): a -= sg*0.24; p.append((p[-1][0]+11*s*math.cos(a), p[-1][1]+11*s*math.sin(a)))
            t.line(p, (255, 255, 255), 6*s); t.blob(*p[-1], 9*s, (255, 255, 255))
        t.leaf(cx, cy+22*s, 132*s, 38*s, -math.pi/2, (255, 255, 255)); t.leaf(cx, cy+6*s, 82*s, 14*s, -math.pi/2, (0, 0, 0)); t.blob(cx, cy+34*s, 14*s, (255, 255, 255))
    motif(128, 150, 1.0); motif(384, 406, 1.0)
    for x, y in ((384, 120), (128, 376)): t.flower(x, y, 26, 6, (255, 255, 255), (0, 0, 0)); [t.leaf(x, y, 52, 12, math.pi/4+k*math.pi/2, (255, 255, 255)) for k in range(4)]
    return t.done(0.6)
def leafy():
    """R=葉 G=花 の小紋マスク"""
    t = Tile(512, (0, 0, 0), 3, 21); r = t.r
    for k in range(26):
        x, y, a = r.uniform(0, 512), r.uniform(0, 512), r.uniform(0, 6.28); p = [(x, y)]
        for i in range(9): a += r.uniform(-0.3, 0.3); p.append((p[-1][0]+9*math.cos(a), p[-1][1]+9*math.sin(a)))
        t.line(p, (200, 0, 0), 2)
        for i in range(1, 9): sg = 1 if i % 2 else -1; t.leaf(*p[i], r.uniform(14, 22), 7, a+sg*0.9, (int(r.uniform(150, 255)), 0, 0), 0.3*sg)
        t.flower(*p[-1], r.uniform(10, 15), 5, (0, 255, 0), (120, 120, 0), a)
    return t.done(0.4)
def rug(pal, seed, W=768, H=1024):
    """ペルシャ風の絨毯 (1/4を鏡映)"""
    bg, c1, c2, c3, c4 = pal; w, h = W//2, H//2; ss = 2; im = Image.new('RGB', (w*ss, h*ss), bg); d = ImageDraw.Draw(im); r = random.Random(seed)
    def rc(m, col): d.rectangle([m*ss, m*ss, w*ss+5, h*ss+5], fill=col)
    def fl(x, y, s, n, col, cen, a0=0):
        for i in range(n):
            a = a0+2*math.pi*i/n; p = []
            for j in range(9): t = j/8; ww = s*0.3*math.sin(math.pi*t); p.append((x+s*t*math.cos(a)-ww*math.sin(a), y+s*t*math.sin(a)+ww*math.cos(a)))
            for j in range(8, -1, -1): t = j/8; ww = -s*0.3*math.sin(math.pi*t); p.append((x+s*t*math.cos(a)-ww*math.sin(a), y+s*t*math.sin(a)+ww*math.cos(a)))
            d.polygon([(u*ss, v*ss) for u, v in p], fill=col)
        d.ellipse([(x-s*0.25)*ss, (y-s*0.25)*ss, (x+s*0.25)*ss, (y+s*0.25)*ss], fill=cen)
    rc(0, c4); rc(8, c1); rc(14, c4); rc(20, c2); rc(74, c1); rc(80, c4); rc(86, bg)
    for i in range(12):
        x = 47+i*44
        if x < w+20: fl(x, 47, 21, 8 if i % 2 else 5, c3 if i % 2 else c1, c4, 0.3)
        if 47+i*44 < h+20 and i: fl(47, x, 21, 8 if i % 2 else 5, c3 if i % 2 else c1, c4, 0.3)
    for i in range(1, 9):
        for j in range(1, 12):
            x, y = 86+i*42-21*(j % 2), 86+j*40
            if x < w and y < h: fl(x, y, 13, 6, r.choice([c1, c2, c3]), c4, r.random())
    cx, cy = w, h
    for R, col in ((250, c4), (242, c2), (196, c1), (188, bg), (120, c3), (112, c2), (60, c4), (54, c1)):
        p = []
        for i in range(73): a = 2*math.pi*i/72; rr = R*(0.80+0.12*abs(math.cos(4*a))+0.05*math.cos(8*a)); p.append(((cx+rr*0.86*math.cos(a))*ss, (cy+rr*math.sin(a)*1.12)*ss))
        d.polygon(p, fill=col)
    for i in range(12): a = 2*math.pi*i/12; fl(cx+0.86*215*0.86*math.cos(a), cy+215*0.95*math.sin(a), 20, 6, c3, c4, a)
    for i in range(8): a = 2*math.pi*i/8+0.2; fl(cx+140*0.86*math.cos(a), cy+146*math.sin(a), 24, 5, c1, c4, a)
    im = im.resize((w, h), Image.LANCZOS); full = Image.new('RGB', (W, H)); full.paste(im, (0, 0)); full.paste(im.transpose(Image.FLIP_LEFT_RIGHT), (w, 0)); full.paste(im.transpose(Image.FLIP_TOP_BOTTOM), (0, h)); full.paste(im.transpose(Image.ROTATE_180), (w, h))
    a = np.asarray(texture_noise(full, 5, seed), np.float32); a[::2] *= 0.95; return Image.fromarray(a.astype(np.uint8))
def paintings():
    """額絵 4点を2x2に"""
    n = 256; g = np.random.default_rng(7); out = Image.new('RGB', (2*n, 2*n)); yy, xx = np.mgrid[0:n, 0:n]/n
    def nz(s, k): 
        a = g.normal(0, 1, (n, n)); f = np.fft.fft2(a); q = np.sqrt(np.fft.fftfreq(n)[:, None]**2+np.fft.fftfreq(n)[None]**2); b = np.real(np.fft.ifft2(f*np.exp(-(q*s)**2))); return b/b.std()*k
    for i, (s0, s1, sea, land, hz) in enumerate([((150, 176, 196), (236, 222, 190), (96, 130, 140), (84, 104, 66), 0.52), ((96, 104, 136), (226, 160, 110), (90, 96, 112), (58, 60, 52), 0.60), ((176, 196, 200), (230, 232, 214), (120, 146, 120), (110, 124, 70), 0.42), ((130, 150, 160), (210, 206, 180), (150, 140, 100), (70, 88, 60), 0.5)]):
        s0, s1, sea, land = map(lambda c: np.array(c, float), (s0, s1, sea, land)); t = np.clip(yy/hz, 0, 1)[..., None]; im = s0*(1-t)+s1*t; im += nz(28, 9)[..., None]*(1-t*0.5)
        m = yy > hz; w = sea+(nz(10, 8))[..., None]; im = np.where(m[..., None], w, im)
        for k in range(3):
            hh = hz-0.10+0.05*k+0.05*np.sin(xx*(4+3*k)+i*2+k)+nz(16, 0.006)[0][None]*1; mm = (yy > hh) & (yy < hz+0.10*k*(0.6+0.4*np.sin(xx*3+i))); im = np.where(mm[..., None], land*(0.75+0.25*k)+nz(8, 10)[..., None], im)
        out.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).filter(ImageFilter.ModeFilter(5)), ((i % 2)*n, (i//2)*n))
    return out

_img = {}
def img(name, fn=None, *a, fmt='png', q=90, cs='sRGB'):
    """生成→保存→読み込み→同梱"""
    import bpy
    if name in _img: return _img[name]
    p = f'{OUT}/{name}.{fmt}'
    if not os.path.exists(p) or os.environ.get('RETEX'):
        im = fn(*a); im.save(p, quality=q) if fmt == 'jpg' else im.save(p)
    b = bpy.data.images.load(p); b.name = name; b.colorspace_settings.name = cs; b.pack(); b.filepath = f'//textures/{name}.{fmt}'; b.filepath_raw = b.filepath
    _img[name] = b; return b
if __name__ == '__main__':
    P1 = ((122, 44, 40), (196, 160, 104), (44, 62, 84), (206, 178, 140), (60, 34, 30))
    P2 = ((66, 92, 86), (176, 160, 110), (92, 58, 48), (196, 186, 150), (36, 50, 50))
    ims = [wall_marnie(), quilt(), damask().resize((1024, 1024)), leafy().resize((1024, 1024)), rug(P1, 1), rug(P2, 2), paintings().resize((1024, 1024))]
    sheet = Image.new('RGB', (4*512, 2*512))
    for i, im in enumerate(ims): im = im.convert('RGB'); im.thumbnail((512, 512)); sheet.paste(im, ((i % 4)*512, (i//4)*512))
    sheet.save(OUT+'/_sheet.png')
