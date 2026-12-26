"""操作パネル(エンプティ)のカスタムプロパティで 時間帯・潮位・風・灯り をまとめて動かす.
ドライバーはすべて単純式なので「Pythonスクリプトの自動実行」を許可しなくても動く"""
from common import *
NAME = '操作パネル'
ROOMS = ['マーニーの部屋', '主人室', '寝室', '客間', '子傭室', '2階廊下', '大広間', 'サンルーム', '広間', '食堂', '応接室', '配膳室', '洗面室', '南玄関', '外灯']
PROPS = [('時間帯', 0.0, 0.0, 2.0, '0 = 昼 / 1 = 夕方 / 2 = 夜 (間の値でなめらかに変化)'),
         ('潮位', 1.0, 0.0, 1.0, '0 = 干潮 / 1 = 満潮'),
         ('風の強さ', 1.0, 0.0, 3.0, '草木・水面・カーテンの揺れ'),
         ('室内灯', 1.0, 0.0, 2.0, '家じゅうの灯りの明るさ (昼は自動で消える)'),
         ('ビューで木が揺れる', 0.0, 0.0, 1.0, '1 = ビューポートでも木を揺らす (再生が重くなる). 0 でもレンダリングでは揺れる'),
         ('ビューの草木', 0.7, 0.0, 2.0, 'ビューポートに表示する草木の量. 重いときは 0〜0.5 に下げる (レンダリングには影響しない)')]
_p = []
def panel():
    if _p: return _p[0]
    e = bpy.data.objects.new(NAME, None); coll_get('00_操作パネル').objects.link(e); _p.append(e)
    e.empty_display_type = 'CUBE'; e.empty_display_size = 1.2; e.location = (-3, -9, 21); e.show_name = True; e.show_in_front = True; e.color = (1, .75, .2, 1)
    for n, v, a, b, d in PROPS:
        e[n] = v; e.id_properties_ui(n).update(min=a, max=b, soft_min=a, soft_max=b, default=v, description=d)
    for r in ROOMS:
        k = '灯_'+r; e[k] = 1.0; e.id_properties_ui(k).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0, description=f'{r}の灯り 1=点灯 0=消灯')
    return e
VAR = {'t': '時間帯', 'tide': '潮位', 'wind': '風の強さ', 'm': '室内灯', 'veg': 'ビューの草木', 'vw': 'ビューで木が揺れる'}
def drv(owner, path, expr, idx=None, **extra):
    """extra: 変数名=プロパティ名"""
    fc = owner.driver_add(path) if idx is None else owner.driver_add(path, idx)
    d = fc.driver; d.type = 'SCRIPTED'
    import re
    names = set(re.findall(r'[A-Za-z_]\w*', expr)); vs = {k: v for k, v in VAR.items() if k in names}; vs.update(extra)
    for k, prop in vs.items():
        v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'; tg = v.targets[0]; tg.id_type = 'OBJECT'; tg.id = panel(); tg.data_path = f'["{prop}"]'
    d.expression = expr
    return fc
DAY, DUSK, NIGHT = 'max(0,1-t)', 'max(0,1-abs(t-1))', 'max(0,t-1)'
def tri(a, b, c): return f'({a})*max(0,1-t)+({b})*max(0,1-abs(t-1))+({c})*max(0,t-1)'

_g = {}
def group():
    """マテリアル用: 操作パネルの値を出力するノードグループ"""
    if _g: return _g['g']
    ng = bpy.data.node_groups.new('操作値', 'ShaderNodeTree'); _g['g'] = ng
    for n in ('昼', '夕', '夜', '灯', '風', '時計', '潮位'): ng.interface.new_socket(n, in_out='OUTPUT', socket_type='NodeSocketFloat')
    o = ng.nodes.new('NodeGroupOutput'); o.location = (400, 0)
    for i, (n, ex) in enumerate([('昼', DAY), ('夕', DUSK), ('夜', NIGHT), ('灯', 'm*min(1,t)'), ('風', 'wind'), ('時計', 'frame/24'), ('潮位', 'tide')]):
        v = ng.nodes.new('ShaderNodeValue'); v.label = v.name = n; v.location = (0, -i*110); ng.links.new(v.outputs[0], o.inputs[n]); drv(v.outputs[0], 'default_value', ex)
    return ng
def val(g, name):
    """NTラッパ g から操作値を取り出す"""
    n = g.group(group()); return n.outputs[name]

LIGHTS = []
def lamp(name, room, loc, power, col=(1.0, 0.62, 0.30), kind='POINT', size=0.12, coll=None, floor=None, spot=None, rot=None):
    """室内灯. 明るさ = power*室内灯*灯_部屋*min(1,時間帯)"""
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = power
    if kind == 'POINT': l.shadow_soft_size = size
    if kind == 'AREA': l.shape = 'DISK'; l.size = size
    if spot: l.spot_size = spot; l.spot_blend = 0.6; l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); o.location = loc
    if rot: o.rotation_euler = rot
    coll_get(coll or '00_操作パネル/照明_室内').objects.link(o); drv(l, 'energy', f'{power}*m*r*min(1,t)', r='灯_'+room); LIGHTS.append(o)
    l.use_custom_distance = False
    return o
