"""確認用レンダリング: python rtest.py blend out.png cam [w h spp engine] [key=val]"""
import sys, math, bpy, time, os
from mathutils import Vector, Matrix
t=time.time()
a=sys.argv[1:]; blend,out,cam=a[:3]; W,H,S=[int(x) for x in (a[3:6]+['960','540','24'][len(a[3:6]):])]; eng=a[6] if len(a)>6 else 'CYCLES'
opt=dict(x.split('=') for x in a[7:])
bpy.ops.wm.open_mainfile(filepath=blend)
import addon_utils; addon_utils.enable('cycles')
sc=bpy.context.scene
CAMS={ # name: x,y,z,yaw(+=W),pitch,mm
 'f3':(-2.99,-136.05,4.78,-2.18,-0.60,68.1),'f5':(103.74,-274.57,5.63,20.71,-0.54,137.6),
 'f4':(3.2,28.5,1.7,173,3.0,30),'nw':(-38,40,9,-140,-4,35),'ne':(42,40,14,140,-9,35),'top':(0,-2,75,0,-90,35),
 'gable':(16,-40,12,8,-2,60),'sun':(-16,-22,3.5,-25,3,35),'gate':(4,-34,-1.5,14,3,45),'south':(3,-30,5,0,3,30),'west':(-45,-8,8,-90,0,45),'north':(-2,45,7,180,-1,40),
}
if cam in CAMS or ',' in cam:
    x,y,z,yaw,pit,mm=CAMS[cam] if cam in CAMS else [float(v) for v in cam.split(',')]
    c=bpy.data.cameras.new('t'); o=bpy.data.objects.new('t',c); sc.collection.objects.link(o); c.lens=mm; c.clip_end=3000; c.clip_start=0.05
    o.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90+pit),4,'X'); sc.camera=o
else: sc.camera=bpy.data.objects[cam]
if opt.get('light','1')=='1' and not any(o.type=='LIGHT' for o in sc.objects):
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.45,0.62,0.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.9
    l=bpy.data.lights.new('s','SUN'); l.energy=4.2; l.angle=0.02; l.color=(1,.95,.86); so=bpy.data.objects.new('s',l); sc.collection.objects.link(so)
    el,az=math.radians(float(opt.get('el',48))),math.radians(float(opt.get('az',215)))   # az: 方位(北=0,東=90)
    d=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))); so.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
sc.render.engine=eng; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
if eng=='CYCLES':
    sc.cycles.samples=S; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.05; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5; sc.cycles.transparent_max_bounces=12; sc.cycles.device='CPU'
else: sc.eevee.taa_render_samples=S
sc.render.threads_mode='FIXED'; sc.render.threads=int(opt.get('threads',4))
if 'view' in opt: sc.view_settings.view_transform=opt['view']
elif not sc.get('_final'): sc.view_settings.view_transform='Standard'
for k in opt:
    if k.startswith('hide'):
        for o in sc.objects:
            if o.name.startswith(opt[k]): o.hide_render=True
sc.render.filepath=out; sc.render.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)
print('render',cam,round(time.time()-t,1),'s')
