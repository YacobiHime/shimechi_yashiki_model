"""空・太陽・月・カメラ・合成・レンダー設定・鳥・説明テキスト"""
from site_build import *
import os, tex
CP = '00_操作パネル'
def look(name, x, y, z, yaw, pitch, mm, note, coll=f'{CP}/カメラ', parent=None):
    c = bpy.data.cameras.new(name); c.lens = mm; c.clip_start = 0.05; c.clip_end = 12000; c.display_size = 1.2; o = bpy.data.objects.new(name, c); o.location = (x, y, z); o.rotation_euler = (math.radians(90+pitch), 0, math.radians(yaw)); coll_get(coll).objects.link(o); o['メモ'] = note
    if parent: o.parent = parent
    return o
CAMS = [('カメラ1_正面_昼(図3)', -2.99, -136.05, 4.78, -2.18, -0.60, 68.1, '時間帯0 / 潮位1'), ('カメラ2_斜め_夕(図5)', 103.74, -274.57, 5.63, 20.71, -0.54, 137.6, '時間帯1 / 潮位0.5 / 灯りはマーニーの部屋だけ'), ('カメラ3_夜景(図9)', 80.68, -185.63, 4.52, 24.02, 0.41, 103.0, '時間帯2 / 潮位1 / 灯_マーニーの部屋=0 / 灯_主人室=0'),
        ('カメラ4_湿地ごし(図7)', 95.0, -165.0, -0.45, 33.0, -10.0, 24.0, '時間帯0〜0.6 / 潮位0.7'), ('カメラ5_北の玄関(図4)', 1.55, 31.4, 1.95, 176.5, 2.2, 24.0, '時間帯0'), ('カメラ6_マーニーの部屋(図6)', 14.0, -2.4, 5.72, 135.5, -2.0, 28.6, '時間帯2'), ('カメラ7_入り江の眺め(図8)', 260.0, -330.0, 64.0, 78.7, -8.6, 30.0, '時間帯0'), ('カメラ8_水門(図2)', 4.4, -38.0, -1.9, 15.0, 6.5, 26.0, '時間帯0 / 潮位0.4'),
        ('カメラ9_大広間', -7.2, -2.4, 2.2, 35.0, -4.0, 18.0, '時間帯1〜2'), ('カメラ10_階段ホール', 0.3, 4.6, 2.25, -122.0, 6.0, 18.0, '時間帯1〜2')]
def build_world():
    w = bpy.data.worlds.new('空'); bpy.context.scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    t = w.node_tree; t.nodes.clear(); g = NT(t); v = g.group(ctrl.group()); d = g.coord('Generated'); c = None
    for k, s in (('昼', 1.0), ('夕', 0.92), ('夜', 1.0)):
        p = os.path.join(tex.OUT, f'空_{k}.jpg'); os.path.exists(p) or __import__('skypaint').paint(k).save(p, quality=93); im = bpy.data.images.load(p); im.name = f'空_{k}'; im.pack(); im.filepath_raw = f'//textures/空_{k}.jpg'; n = g.node('ShaderNodeTexEnvironment'); n.image = im; g.put(d, n.inputs[0]); n.label = f'空_{k}'
        e = g.vmath('SCALE', n.outputs[0], scale=g.math('MULTIPLY', v.outputs[k], s)); c = e if c is None else g.vmath('ADD', c, e)
    # 星: 望遠でもにじまないよう計算で出す. 雲のある所では隠れる
    sv = g.voro(d, 46.0, 'F1', 'Distance'); sr = g.voro(d, 46.0, 'F1', 'Color'); br = g.rng(g.sep(sr)[0], 0, 1, .25, 1.0); nl = g.sep(c)[2]; st = g.math('MULTIPLY', g.math('MULTIPLY', g.rng(sv, .012, .036, 1.0, 0.0), br), g.math('MULTIPLY', v.outputs['夜'], g.rng(nl, .22, .34, 1.0, 0.0))); lp = g.node('ShaderNodeLightPath'); st = g.math('MULTIPLY', st, lp.outputs['Is Camera Ray']); c = g.vmath('ADD', c, g.vmath('SCALE', (.95, 1.0, 1.0), scale=st))
    cv = g.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']); c = g.vmath('MULTIPLY', c, g.mix(g.math('MULTIPLY', cv, v.outputs['夕']), (1, 1, 1, 1), (.70, .81, .92, 1)))          # 夕: 見える空だけ雨雲のように暗く (照明はそのまま)
    b = g.node('ShaderNodeBackground'); g.put(c, b.inputs[0]); o = g.node('ShaderNodeOutputWorld'); t.links.new(b.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512
    def sun(name, rot, energy, cols, ang):
        l = bpy.data.lights.new(name, 'SUN'); l.angle = math.radians(ang); o = bpy.data.objects.new(name, l); o.location = (-30, -40, 45); coll_get(CP).objects.link(o); ctrl.drv(o, 'rotation_euler', rot[0], 0); ctrl.drv(o, 'rotation_euler', rot[1], 2); ctrl.drv(l, 'energy', energy)
        for i in range(3): ctrl.drv(l, 'color', cols[i], i) if isinstance(cols[i], str) else setattr(l, 'color', [q if not isinstance(q, str) else 1 for q in cols])
        try: l.shadow_maximum_resolution = 0.004
        except Exception: pass
        return o
    r = math.radians; T = 'min(t,1.5)'
    sun('太陽', (f'{r(43):.4f}+{r(26):.4f}*{T}', f'{r(-32):.4f}-{r(20):.4f}*{T}'), '(2.8+1.9*min(t,1))*min(1,max(0,(1.5-t)*2))', ('1.0', '0.95-0.05*min(t,1.5)', '0.84-0.22*min(t,1.5)'), 1.6)
    sun('月', (f'{r(50):.4f}', f'{r(-20):.4f}'), '1.75*max(0,min(1,(t-1.25)/0.75))', (0.34, 0.63, 1.0), 1.2)
def build_probe():
    """EEVEE 用: 水面に岸や木がきちんと映る反射平面"""
    d = bpy.data.lightprobes.new('水面の映り込み', 'PLANE'); d.influence_distance = 1.0; d.clip_start = .001; o = bpy.data.objects.new('水面の映り込み', d); coll_get('40_地形と水').objects.link(o); o.location = (10, -85, -3.47); o.scale = (125, 95, 1); ctrl.drv(o, 'location', '-4.97+1.5*tide', 2); o['メモ'] = 'EEVEE の水面反射用. 重いときは隠す. Cycles では使われません'
    l = bpy.data.lights.new('月明かり_マーニーの窓', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 2.3, 1.9; l.color = (.22, .50, 1.0); o = bpy.data.objects.new('月明かり_マーニーの窓', l); o.location = (11.47, -9.02, 6.85); o.rotation_euler = (math.radians(78), 0, 0); coll_get(f'{CP}/照明_室内').objects.link(o); ctrl.drv(l, 'energy', '70*max(0,t-1)')
def build_cameras():
    sc = bpy.context.scene; cs = [look(*c) for c in CAMS]; sc.camera = cs[0]
    b = bpy.data.objects['ボート_移動']; look('カメラ11_ボートの上', -1.25, 0, -2.35, -90, -3, 24, 'ボートと一緒に動く. 高さは潮位1のとき', parent=b)
    import terrain as TE; e = empty('立ち位置(図7の人物)', f'{CP}/カメラ', (93.0, -162.0, float(TE.ground(93.0, -162.0))), .5, 'SINGLE_ARROW'); e['メモ'] = 'カメラ4の手前に人物を置くときの目安'
    # 道に沿って動くカメラ
    cu = bpy.data.curves.new('カメラの道', 'CURVE'); cu.dimensions = '3D'; P = [(1.9, 36.0, 1.6), (1.3, 28.5, 1.7), (0.1, 21.5, 2.3), (-4.0, 17.6, 6.4), (-13.0, 19.0, 14.0), (-25.5, 13.0, 19.5), (-34.0, -3.0, 20.0), (-31.0, -21.0, 13.0), (-19.0, -33.0, 4.6), (-4.0, -38.0, 0.4), (14.0, -38.0, 0.5)]; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(P)-1)
    for q, p in zip(sp.bezier_points, P): q.co = p; q.handle_left_type = q.handle_right_type = 'AUTO'
    cu.use_path = True; cu.path_duration = 300; co = bpy.data.objects.new('カメラの道', cu); coll_get(f'{CP}/カメラ').objects.link(co); co['使い方'] = '曲線を編集するとカメラの通り道が変わります'
    tg = empty('カメラの視点', f'{CP}/カメラ', (0, 0, 4.5), 1.0, 'SPHERE'); c = look('カメラ12_道に沿って動く', 0, 0, 0, 0, 0, 24, 'コンストレイント「パスに追従」のオフセット(0→1)にキーを打つと、北の門から屋敷を越えて湿地の正面へ降ります'); c.rotation_euler = (0, 0, 0)
    k = c.constraints.new('FOLLOW_PATH'); k.target = co; k.use_fixed_location = True; k.offset_factor = 0.0; k = c.constraints.new('TRACK_TO'); k.target = tg; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
def build_birds():
    """図7のカモメ: 羽ばたき=シェイプキー, 旋回=ドライバー"""
    m = MB(5); V = [(0, .20, 0), (0, -.24, .01), (.17, .10, .035), (.16, -.06, .035), (.46, .02, .03), (.44, -.10, .03), (.74, -.10, .0)]; F = [[0, 2, 3, 1], [2, 4, 5, 3], [4, 6, 5]]; W_ = V+[(-x, y, z) for x, y, z in V[2:]]; mir = {0: 0, 1: 1, 2: 7, 3: 8, 4: 9, 5: 10, 6: 11}
    m.add(W_, [f[::-1] for f in F]+[[mir[i] for i in f] for f in F], '鳥_白', .5); m.lathe([(0.004, -.30), (.040, -.16), (.055, .02), (.045, .16), (.004, .27)], 7, Matrix.Rotation(math.radians(-90), 4, 'X'), '鳥_白', .5); base = m.mesh('カモメ', sharp=60); r = random.Random(7)
    for i in range(10):
        nr = i < 6; e = empty(f'カモメ_旋回_{i+1}', '40_地形と水/カモメ', (r.uniform(54, 66), r.uniform(-128, -116), r.uniform(7.5, 11.5)) if nr else (r.uniform(-30, 20), r.uniform(-62, -36), r.uniform(20, 27)), .8); R = r.uniform(5, 13) if nr else r.uniform(16, 30); sp = r.uniform(.010, .016) if nr else r.uniform(.0035, .0055); ph = r.random()*6.28; ctrl.drv(e, 'rotation_euler', f'{ph:.3f}+frame*{sp:.5f}', 2); me = base.copy(); o = bpy.data.objects.new(f'カモメ_{i+1}', me); coll_get('40_地形と水/カモメ').objects.link(o); o.parent = e; o.location = (R, 0, r.uniform(-2, 2)); o.scale = (1.3,)*3; o.rotation_euler = (0, math.radians(-14), 0); ctrl.drv(o, 'hide_render', 't>0.85'); ctrl.drv(o, 'hide_viewport', 't>0.85')
        o.shape_key_add(name='基本'); k = o.shape_key_add(name='羽を上げる'); 
        for j, p in enumerate(W_): x = abs(p[0]); k.data[j].co = (p[0]*(1-.10*x), p[1], p[2]+.62*x*x+.10*x)
        k2 = k; k2.slider_min = -1; ctrl.drv(k2, 'value', f'0.35+0.6*sin(frame*{r.uniform(.42, .56):.3f}+{ph:.2f})*max(0,min(1,0.3+1.6*sin(frame*0.021+{ph:.2f})))')
@mat_def('鳥_白')
def _(g): g.out(g.bsdf(C(214, 214, 206), .8, spec=.1))
def build_render():
    sc = bpy.context.scene; import addon_utils; addon_utils.enable('cycles'); sc.render.engine = 'BLENDER_EEVEE'; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, 100, 24; sc.frame_start, sc.frame_end = 1, 240; sc.frame_set(1); sc['_final'] = 1
    vs = sc.view_settings; vs.view_transform = 'Standard'; vs.look = 'None'; vs.exposure = 0.0; vs.gamma = 1.0
    e = sc.eevee; e.taa_render_samples = 64; e.taa_samples = 16; e.use_raytracing = True; e.ray_tracing_options.resolution_scale = '2'; e.ray_tracing_options.trace_max_roughness = 0.4; e.shadow_pool_size = '1024'; e.shadow_resolution_scale = 1.0; e.use_shadow_jitter_viewport = False; e.gi_irradiance_pool_size = '64'; e.light_threshold = 0.02; e.shadow_ray_count = 1; e.shadow_step_count = 4
    try: e.use_fast_gi = True; e.fast_gi_method = 'GLOBAL_ILLUMINATION'; e.fast_gi_distance = 0.0
    except Exception as x: print(x)
    c = sc.cycles; c.device = 'GPU'; c.samples = 192; c.preview_samples = 32; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4.0; c.use_light_tree = True
    r.use_persistent_data = True; r.use_motion_blur = False; r.film_transparent = False
    ng = bpy.data.node_groups.new('仕上げ(灯りのにじみ)', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); a, b, o = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('CompositorNodeGlare'), ng.nodes.new('NodeGroupOutput'); b.location = (320, 0); o.location = (620, 0); b.inputs['Type'].default_value = 'Bloom'; b.inputs['Quality'].default_value = 'High'; b.inputs['Threshold'].default_value = 1.0; b.inputs['Smoothness'].default_value = 0.5; b.inputs['Strength'].default_value = 0.22; b.inputs['Size'].default_value = 0.55; ng.links.new(a.outputs[0], b.inputs[0]); ng.links.new(b.outputs[0], o.inputs[0]); sc.compositing_node_group = ng
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'METERS'; bpy.context.preferences.filepaths.save_version = 0
ROOM_OF = {'窓1F西': '大広間', '窓1F中_北1': '広間', '玄関': '広間', '窓1F中': '配膳室', '食堂': '配膳室', '窓1F東_北': '食堂', '窓1F東_東1': '食堂', '窓1F東': '応接室', '窓1F洗面': '洗面室', '南玄関': '南玄関', 'サン': 'サンルーム', '窓2F南1': '寝室', '窓2F南2': '寝室', '窓2F南': '2階廊下', '窓2F北': '2階廊下', '窓2F西': '主人室', '窓2F東_北': '客間', '窓2F東_東1': '客間', '窓2F東_東2': '子傭室', '窓2F東_東3': 'マーニーの部屋', '出窓': 'マーニーの部屋'}
@mat_def('窓明かり')
def _(g):
    """夜, 外から見たときだけ窓が暖かく光る幕 (室内側からは透明)"""
    k = g.math('MULTIPLY', ctrl.val(g, '灯'), g.attr('点灯', typ='OBJECT')); x, y, z = g.sep(g.coord('Generated')); up = g.rng(z, 0, 1, .70, 1.12); no = g.rng(g.noise(g.pos(), 1.7, 3), .3, .7, .82, 1.14); lp = g.node('ShaderNodeLightPath').outputs['Is Glossy Ray']; e = g.emit(g.mix(z, C(240, 164, 58), C(255, 212, 112)), g.math('MULTIPLY', g.math('MULTIPLY', g.math('MULTIPLY', up, no), g.attr('明るさ', typ='OBJECT')), g.math('ADD', 1.18, g.math('MULTIPLY', lp, 1.1))))          # 水面への映り込みは少し強め
    n = ctrl.val(g, '夜'); bf = g.geo('Backfacing')
    ins = g.shadd(g.transp(g.mix(n, (1, 1, 1, 1), (.34, .62, .88, 1))), g.emit((.03, .38, 1.0, 1), g.math('MULTIPLY', n, .135)))          # 室内から: 夜の窓が月明かりで青く見える
    for tgt, q in (('CYCLES', .78), ('EEVEE', 1.0)): o = g.out(g.shmix(bf, g.shmix(g.math('MULTIPLY', k, q, clamp=True), g.transp((1, 1, 1, 1)), e), ins)); o.target = tgt; o.label = tgt+' 用'
def build_glow():
    from plan import EXT
    for op in EXT:
        rm = next((r for k, r in ROOM_OF.items() if op.name.startswith(k)), None)
        if not rm or op.typ == 'panel': continue
        q = op.out+(op.inn-op.out)*(.62 if op.typ != 'bay' else .35); a0, a1, z0, z1 = op.a0+.02, op.a1-.02, op.z0+.02, op.z1-.02; m = MB(3)
        if op.typ in ('archW', 'archD'): z1 -= .06
        P = [(a0, q, z0), (a1, q, z0), (a1, q, z1), (a0, q, z1)] if op.axis == 'x' else [(q, a0, z0), (q, a1, z0), (q, a1, z1), (q, a0, z1)]
        if op.face in 'NW': P = P[::-1]
        m.poly(P, '窓明かり', .5); o = m.obj('窓明かり_'+op.name, f'{CP}/照明_窓明かり'); o['点灯'] = 1.0; o['明るさ'] = 1.55 if op.typ == 'bay' else 1.0; ctrl.drv(o, '["点灯"]', 'r', r='灯_'+rm); o.visible_shadow = False; o.visible_diffuse = False; o.hide_select = True
def build_setup(): build_glow(); build_world(); build_probe(); build_cameras(); build_birds(); build_render()
