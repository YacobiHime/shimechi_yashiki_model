"""複数アングルを1回の読み込みで描いて1枚に並べる: python multi.py blend out.png W H spp cols view1 view2 ... [@key=val]
view = 名前 か 'x,y,z,yaw,pitch,mm' か 'cam:カメラ名'"""
import sys, math, bpy, time, os
from mathutils import Vector, Matrix
t=time.time()
a=[x for x in sys.argv[1:] if not x.startswith('@')]; opt=dict(x[1:].split('=') for x in sys.argv[1:] if x.startswith('@'))
blend,out=a[:2]; W,H,S,cols=[int(x) for x in a[2:6]]; views=a[6:]
bpy.ops.wm.open_mainfile(filepath=blend)
import addon_utils; addon_utils.enable('cycles')
sc=bpy.context.scene
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rtest.py')).read(); CAMS=eval('{'+src.split('CAMS={')[1].split('\n}')[0].split('\n',1)[1]+'}')
if opt.get('light','1')=='1' and not any(o.type=='LIGHT' and o.data.type=='SUN' for o in sc.objects):
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.45,0.62,0.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=float(opt.get('sky','0.9'))
    l=bpy.data.lights.new('s','SUN'); l.energy=float(opt.get('sun','4.2')); l.angle=0.02; l.color=(1,.95,.86); so=bpy.data.objects.new('s',l); sc.collection.objects.link(so)
    el,az=math.radians(float(opt.get('el',48))),math.radians(float(opt.get('az',215)))
    d=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))); so.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
eng=opt.get('eng','CYCLES'); sc.render.engine=eng; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
if eng=='CYCLES':
    sc.cycles.samples=S; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.08; sc.cycles.use_denoising=True; sc.cycles.max_bounces=int(opt.get('b',4)); sc.cycles.transparent_max_bounces=int(opt.get('tb',10)); sc.cycles.device='CPU'
else: sc.eevee.taa_render_samples=S
sc.render.use_persistent_data=True
sc.render.threads_mode='FIXED'; sc.render.threads=int(opt.get('threads',4))
if 'frame' in opt: sc.frame_set(int(opt['frame']))
if 'view' in opt: sc.view_settings.view_transform=opt['view']
elif not sc.get('_final'): sc.view_settings.view_transform='Standard'
for k,v in opt.items():
    if k.startswith('hide'):
        for o in sc.objects:
            if o.name.startswith(v): o.hide_render=True
    if k.startswith('open'):                                   # open=名前:角度
        n,g=v.split(':')
        for o in sc.objects:
            if o.name.startswith(n): o.rotation_euler[2]=math.radians(float(g))
pn=bpy.data.objects.get('操作パネル')
for k,v in opt.items():
    if k.startswith('p.') and pn: pn[k[2:]]=float(v)
if pn: pn.update_tag(); sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
sc.render.image_settings.file_format='PNG'
c=bpy.data.cameras.new('t'); o=bpy.data.objects.new('t',c); sc.collection.objects.link(o); c.clip_end=3000; c.clip_start=0.05
fs=[]
for i,v in enumerate(views):
    if v.startswith('cam:'): sc.camera=bpy.data.objects[v[4:]]
    else:
        x,y,z,yaw,pit,mm=CAMS[v] if v in CAMS else [float(q) for q in v.split(',')]
        c.lens=mm; o.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90+pit),4,'X'); sc.camera=o
    f=out[:-4]+f'__{i}.png'; sc.render.filepath=f; bpy.ops.render.render(write_still=True); fs.append(f)
from PIL import Image, ImageDraw
rows=(len(fs)+cols-1)//cols; im=Image.new('RGB',(W*cols,H*rows)); d=ImageDraw.Draw(im)
for i,f in enumerate(fs):
    im.paste(Image.open(f).convert('RGB'),((i%cols)*W,(i//cols)*H)); opt.get('label','1')=='1' and d.text(((i%cols)*W+6,(i//cols)*H+4),str(i+1),fill=(255,0,0)); os.remove(f)
im.save(out); print('multi',len(fs),round(time.time()-t,1),'s')
