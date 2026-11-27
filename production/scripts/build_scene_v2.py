"""Build the editable BABEL reconstruction. Run with Blender --background --python.
Geometry and animation are native Blender data; no frame-change handlers required.
"""
import bpy, math, random, json, sys, argparse
from pathlib import Path
from mathutils import Vector, Matrix

P=Path(__file__).resolve().parents[1]
C=json.loads((P/'config/scene-v2.json').read_text(encoding='utf-8'))
R=random.Random(C['seed']); FPS=C['fps']
def F(t): return 1+t*FPS
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser();ap.add_argument('--render',nargs='*',type=float,default=[]);ap.add_argument('--scale',type=int,default=100);ap.add_argument('--tunnel-only',action='store_true');args=ap.parse_args(argv)
sys.path.insert(0,str(P/'scripts'))
from rework_tunnel import build_tunnel_fragments
from rework_opening import build_opening, build_hero
from rework_finale import build_finale
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.name='BABEL V2 • 完整动画 19.84秒'
S.render.engine='BLENDER_EEVEE';S.render.resolution_x=C['output']['width'];S.render.resolution_y=C['output']['height'];S.render.resolution_percentage=args.scale
S.render.fps=FPS;S.frame_start=1;S.frame_end=496
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.use_file_extension=True
S.eevee.taa_render_samples=C['output']['samples']
S.eevee.use_raytracing=True
S.eevee.ray_tracing_options.resolution_scale='2'
S.render.use_motion_blur=True;S.render.motion_blur_shutter=0.30
S.view_settings.view_transform='Standard';S.view_settings.look='None';S.view_settings.exposure=0;S.view_settings.gamma=1
W=bpy.data.worlds.new('WORLD • 深青黑');S.world=W;W.use_nodes=True
W.node_tree.nodes['Background'].inputs['Color'].default_value=(0.012,0.018,0.019,1)
W.node_tree.nodes['Background'].inputs['Strength'].default_value=.12
COL=None
def collection(name):
    global COL
    COL=bpy.data.collections.new(name);S.collection.children.link(COL);return COL
def move(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    COL.objects.link(o);return o
def empty(name,parent=None):
    o=bpy.data.objects.new(name,None);COL.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.7;o.parent=parent;return o
def key(o,path,t,val):
    setattr(o,path,val);o.keyframe_insert(data_path=path,frame=F(t))
def visible(o,start,end):
    for t,v in [(0,True),(max(0,start-.04),True),(start,False),(end,False),(end+.04,True)]:
        key(o,'hide_render',t,v);key(o,'hide_viewport',t,v)
def native_anim(o,linear=False):
    if not o.animation_data or not o.animation_data.action:return
    act=o.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for slot in act.slots:
                bag=strip.channelbag(slot)
                if bag:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation='LINEAR' if linear else 'BEZIER';kp.handle_left_type='AUTO_CLAMPED';kp.handle_right_type='AUTO_CLAMPED'
def material(name,color,metal=0,rough=.4,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*color,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    n.inputs['Emission Color'].default_value=(*color,1);n.inputs['Emission Strength'].default_value=emit
    return m
def emission(name,color,strength=1):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs[0].default_value=(*color,1);e.inputs[1].default_value=strength
    out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],out.inputs['Surface']);return m
def image_mat(filename):
    path=P/'assets/cg-2k'/(Path(filename).stem+'.png')
    if not path.exists():path=P/'assets/cg'/filename
    if not path.exists():path=P/'assets/finale'/filename
    if not path.exists():path=P/'assets/opening'/filename
    highres=path.with_name(path.stem+'-2x'+path.suffix)
    if highres.exists():path=highres
    m=bpy.data.materials.new('CG • '+filename);m.use_nodes=True;n=m.node_tree.nodes;n.clear()
    tx=n.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(path),check_existing=True);tx.name='REPLACE_IMAGE • 替换此处图片';tx.label=filename
    tx.interpolation='Linear';tx.extension='EXTEND'
    e=n.new('ShaderNodeEmission');e.inputs[1].default_value=1.02
    out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(tx.outputs['Color'],e.inputs[0]);m.node_tree.links.new(e.outputs[0],out.inputs['Surface'])
    return m
def mesh(name,verts,faces,mat=None,parent=None,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);COL.objects.link(o);o.parent=parent
    if mat:me.materials.append(mat)
    if uv:
        layer=me.uv_layers.new(name='SOURCE_UV • 原图坐标')
        for poly in me.polygons:
            for li in poly.loop_indices:layer.data[li].uv=uv[me.loops[li].vertex_index]
    return o
def cube(name,loc,scale,mat,parent=None,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=move(bpy.context.object);o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat);o.parent=parent
    if bevel:
        mod=o.modifiers.new('Edge highlights','BEVEL');mod.width=bevel;mod.segments=2
    return o
def line(name,points,radius,mat,parent=None):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=1
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    o=bpy.data.objects.new(name,cu);COL.objects.link(o);o.parent=parent;cu.materials.append(mat);return o
def light(name,loc,color,power,size=3,target=None,parent=None):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=color;d.shape='DISK';d.size=size;d.use_shadow=False
    o=bpy.data.objects.new(name,d);COL.objects.link(o);o.location=loc;o.parent=parent
    if target:o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
def camera(name,lens,parent=None):
    d=bpy.data.cameras.new(name);d.lens=lens;d.sensor_width=36;d.clip_start=.03;d.clip_end=300
    o=bpy.data.objects.new(name,d);COL.objects.link(o);o.parent=parent;o.rotation_euler=(math.pi/2,0,0);return o
def marker(name,t,cam=None):
    m=S.timeline_markers.new(name,frame=round(F(t)))
    if cam:m.camera=cam
FONT=bpy.data.fonts.load(str(P/'assets/fonts/simsun.ttc'))
def text_obj(name,body,size,loc,mat,parent=None):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.font=FONT;d.size=size;d.align_x='LEFT';d.space_character=1.1
    o=bpy.data.objects.new(name,d);COL.objects.link(o);o.location=loc;o.rotation_euler=(math.pi/2,0,0);o.parent=parent;d.materials.append(mat);return o
white=emission('TEXT • 暖白',(0.88,.87,.83));black=emission('MASK • 黑',(0,0,0));red=emission('ATMOSPHERE • 赤红',(1,.055,.035),3)
steel=material('TUNNEL • 青灰金属',(.065,.066,.068),.65,.38,.1)
trim=material('TUNNEL • 光亮倒角',(.16,.15,.15),.7,.35,.12)
wall=material('TUNNEL • 暗色内壁',(.025,.023,.024),.35,.6,.22)
for mat in [steel,trim,wall]:
    nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=72;noise.inputs['Detail'].default_value=3.5
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.018
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])

# Three independently editable global controls.
collection('01 • TUNNEL / 三轴控制与建筑')
travel=empty('CTRL_01 • 隧道轴向位移 −Y');roll=empty('CTRL_02 • 隧道逆时针滚转 Y',travel);yaw=empty('CTRL_03 • 相机水平转向 Z')
travel['description']='Translate tunnel toward the stationary camera. Units: metres.'
roll['description']='Negative Y rotation = initially screen counterclockwise.'
yaw['description']='Positive Z rotation = overhead CCW. Forward → right-edge vanishing point → side → backward.'
for t in [0,8.4,15.7,19.84]:key(travel,'location',(t),(0,-C['tunnel']['speed']*max(0,t-8.4),0))
native_anim(travel,True)
for t,v in C['tunnel']['roll_degrees']:key(roll,'rotation_euler',t,(0,math.radians(v),0))
for t,v in C['tunnel']['yaw_degrees']:key(yaw,'rotation_euler',t,(0,0,math.radians(v)))
native_anim(roll);native_anim(yaw)
cam=camera('CAM • Tunnel / 固定中轴',32,yaw);S.camera=cam
cam.data.dof.use_dof=False
hw=C['tunnel']['half_width'];hh=C['tunnel']['half_height']
# Mesh all ribs in one editable mesh for render efficiency.
def boxes_mesh(name,boxes,mat,parent):
    verts=[];faces=[]
    inds=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    for loc,size in boxes:
        start=len(verts)
        verts.extend([(loc[0]+dx*size[0]/2,loc[1]+dy*size[1]/2,loc[2]+dz*size[2]/2) for dx in [-1,1] for dy in [-1,1] for dz in [-1,1]])
        faces.extend([tuple(start+i for i in f) for f in inds])
    return mesh(name,verts,faces,mat,parent)
boxes=[];strips=[]
for i in range(-55,100):
    y=i*C['tunnel']['rib_spacing']
    for x in [-hw,hw]:
        boxes.append(((x,y,0),(.22,.22,2*hh+.4)))
        strips.append(((x-math.copysign(.13,x),y-.115,0),(.035,.025,2*hh)))
    for z in [-hh,hh]:
        boxes.append(((0,y,z),(2*hw,.22,.22)))
        strips.append(((0,y-.115,z-math.copysign(.13,z)),(2*hw,.025,.035)))
ribs=boxes_mesh('ARCH • 重复矩形框架 155组',boxes,steel,roll)
highlights=boxes_mesh('ARCH • 双侧亮边',strips,trim,roll)
for o in [ribs,highlights]:visible(o,8.4,15.16)
for x in [-hw-.15,hw+.15]:
    o=cube('ARCH • 内壁',(x,35,0),(.12,250,2*hh),wall,roll);visible(o,8.4,15.16)
for z in [-hh-.15,hh+.15]:
    o=cube('ARCH • 顶底',(0,35,z),(2*hw,250,.12),wall,roll);visible(o,8.4,15.16)
for y in range(-70,140,12):
    for side,col in [(-1,(.4,.6,.67)),(1,(.8,.34,.27))]:
        o=light('LIGHT • 侧壁柔光',(side*3.15,y,2.1),col,170,3.5,(0,y,0),roll);visible(o,8.4,15.16)

# Convex Voronoi cells keep shared source UVs at assembly.
def cells(count,seed,dense=False):
    rng=random.Random(seed);points=[(rng.random(),rng.random()) for _ in range(count)]
    if dense:points +=[(.59+rng.gauss(0,.038),.36+rng.gauss(0,.055)) for _ in range(28)]
    result=[]
    for px,py in points:
        poly=[(0,0),(1,0),(1,1),(0,1)]
        for qx,qy in points:
            if (px,py)==(qx,qy):continue
            nx,ny=qx-px,qy-py;d=(qx*qx+qy*qy-px*px-py*py)/2;out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                da=a[0]*nx+a[1]*ny-d;db=b[0]*nx+b[1]*ny-d
                if da<=0:out.append(a)
                if (da<0)!=(db<0):
                    f=da/(da-db);out.append((a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])))
            poly=out
            if not poly:break
        if len(poly)>2:result.append(poly)
    return result
def shard(name,poly,width,mat,parent):
    cx=sum(x for x,y in poly)/len(poly);cz=sum(y for x,y in poly)/len(poly);height=width*9/16
    vs=[((x-cx)*width,0,(z-cz)*height) for x,z in poly]
    o=mesh(name,vs,[tuple(range(len(vs)))],mat,parent,poly);o.location=((cx-.5)*width,0,(cz-.5)*height)
    return o,cx,cz
globals().update(build_tunnel_fragments(globals()))

# Hero V2: shared image/text fracture topology.
globals().update(build_hero(globals()))

# Opening V2: forward dolly and clustered curved petals.
globals().update(build_opening(globals()))

# Atmosphere: small independent pieces, fixed random seed, genuine motion blur.
collection('06 • ATMOSPHERE / 尘埃与碎屑')
for i in range(70):
    sz=R.uniform(.001,.006);o=mesh('OPEN_DUST_%03d'%i,[(-sz,0,-sz),(sz,0,-sz),(0,0,sz)],[(0,1,2)],white)
    x,y,z=R.uniform(-4,4),R.uniform(5,14),R.uniform(-.4,3)
    key(o,'location',0,(x,y,z));key(o,'location',4.8,(x+.22,y-.1,z+.28));visible(o,0,4.8)

# Finale V2: one partition drives assembly, seams and the missing region.
globals().update(build_finale(globals()))
(P/'qa/finale-v2-topology.json').write_text(json.dumps(fracture_manifest,ensure_ascii=False,indent=2),encoding='utf-8')

collection('08 • CAMERA MASKS / 可动画黑边')
def bars(cam,start,end):
    depth=.13;w=depth*36/cam.data.lens;h=w*9/16
    for sign in [-1,1]:
        o=mesh('LETTERBOX • '+cam.name,[(-w,0,0),(w,0,0),(w,h*.2,0),(-w,h*.2,0)],[(0,1,2,3)],black,cam)
        o.location=(0,sign*h*.5,-depth)
        if sign>0:o.rotation_euler=(0,0,math.pi)
        for t,f in [(0,1),(8.8,1),(15.5,0),(19.84,0)]:key(o,'scale',t,(1,f*.602,1))
        native_anim(o,True)
        visible(o,start,end)
# The final compositor supplies sharp letterboxing after optical DOF.
marker('01 白花与晶体',0,opening_cam);marker('02 花瓣遮挡 / 主CG',4.8,hero_cam)
marker('03 裂纹',7.34);marker('04 破碎进入隧道',8.44,cam);marker('05 右偏',11.6);marker('06 侧视',12.8);marker('07 回望',14.4)
marker('08 片尾组装',15.2,final_cam);marker('09 片尾稳定',16.2)

# Mild bloom via Blender 5 compositing node group.
try:
    tree=bpy.data.node_groups.new('COMPOSITE • 微量辉光','CompositorNodeTree')
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=tree.nodes.new('CompositorNodeRLayers');gl=tree.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value='Fog Glow';gl.inputs['Strength'].default_value=.18;gl.inputs['Size'].default_value=.35
    if 'Threshold' in gl.inputs:gl.inputs['Threshold'].default_value=1.1
    out=tree.nodes.new('NodeGroupOutput');tree.links.new(rl.outputs['Image'],gl.inputs['Image']);tree.links.new(gl.outputs['Image'],out.inputs['Image']);S.compositing_node_group=tree
except Exception as e:print('Compositor:',e)

# Titles render in dedicated native scenes, then alpha-over after depth of field.
# This avoids foreground text blurring with the opening camera's optical DOF.
for old in [opening_text,opening_text2]:
    old.animation_data_clear();old.hide_render=True;old.hide_viewport=True
last=gl.outputs['Image']
for idx,(body,xpx,ypx,start) in enumerate([('去看生命自绝望中苏醒',493,545,1.4),('……我想让你坚信',646,579,2.4)]):
    ts=bpy.data.scenes.new('TITLE_%d • 可编辑文字源'%(idx+1));ts.render.engine='BLENDER_EEVEE';ts.eevee.taa_render_samples=8
    ts.render.resolution_x=2560;ts.render.resolution_y=1440;ts.render.resolution_percentage=100;ts.render.film_transparent=True;ts.render.image_settings.file_format='PNG';ts.render.image_settings.color_mode='RGBA'
    ts.view_settings.view_transform='Standard';ts.world=W
    cd=bpy.data.cameras.new('TITLE_CAMERA');co=bpy.data.objects.new('TITLE_CAMERA',cd);ts.collection.objects.link(co);co.location=(0,0,10);cd.type='ORTHO';cd.ortho_scale=19.2;ts.camera=co
    td=bpy.data.curves.new('TITLE_TEXT • 编辑后重烘焙','FONT');td.body=body;td.font=FONT;td.size=.22;td.space_character=1.1
    to=bpy.data.objects.new('TITLE_TEXT',td);ts.collection.objects.link(to);to.location=(xpx/100-9.6,5.4-ypx/100,0);td.materials.append(white)
    ts.render.filepath=str(P/'assets/titles-v2'/('opening-line-%d.png'%(idx+1)))
    bpy.ops.render.render(write_still=True,scene=ts.name)
    im=bpy.data.images.load(ts.render.filepath,check_existing=True);node=tree.nodes.new('CompositorNodeImage');node.image=im;node.label=body
    sc=tree.nodes.new('CompositorNodeScale');tree.links.new(node.outputs['Image'],sc.inputs['Image'])
    for axis in ['X','Y']:
        fc=sc.inputs[axis].driver_add('default_value');var=fc.driver.variables.new();var.name='pct';var.targets[0].id_type='SCENE';var.targets[0].id=S;var.targets[0].data_path='render.resolution_percentage';fc.driver.expression='pct/100'
    over=tree.nodes.new('CompositorNodeAlphaOver');tree.links.new(last,over.inputs['Background']);tree.links.new(sc.outputs['Image'],over.inputs['Foreground'])
    for t,v in [(0,0),(start-.2,0),(start,1),(4.6,1),(4.8,0),(19.84,0)]:over.inputs['Factor'].default_value=v;over.inputs['Factor'].keyframe_insert('default_value',frame=F(t))
    last=over.outputs[0]
mask=tree.nodes.new('CompositorNodeBoxMask');mask.label='后置黑边 / 不参与景深'
mask.inputs['Position'].default_value=(.5,.5)
for t,factor in [(0,1),(8.8,1),(15.5,0),(19.84,0)]:
    mask.inputs['Size'].default_value=(1.01,(1-2*(130/1080)*factor)*9/16)
    mask.inputs['Size'].keyframe_insert('default_value',frame=F(t))
masked=tree.nodes.new('ShaderNodeMix');masked.data_type='RGBA';masked.blend_type='MULTIPLY';masked.inputs[0].default_value=1
tree.links.new(last,masked.inputs[6]);tree.links.new(mask.outputs[0],masked.inputs[7]);tree.links.new(masked.outputs[2],out.inputs['Image'])
bpy.context.window.scene=S
S.render.use_sequencer=False
try:
    editor=S.sequence_editor_create();strip=editor.strips.new_sound('REFERENCE MIX • 原视频混合音轨',str(P/'assets/audio/reference_mix.m4a'),channel=1,frame_start=1);strip.sound.pack()
except Exception as e:print('Audio strip:',e)

# Store usage guide inside the project itself.
guide=bpy.data.texts.new('START HERE • 编辑说明')
guide.write('BABEL V2 editable reconstruction\n\nTimeline: 25 fps / 496 authoring frames. Final delivery maps to 595 frames / 30 fps.\n\nCTRL_01 = tunnel translation; CTRL_02 = tunnel roll; CTRL_03 = fixed-position camera yaw.\nCG objects retain shared source UVs. Replace images in material nodes named REPLACE_IMAGE.\nOpening: reference-derived crystal background and transparent flower planes, native camera, animated opacity and foreground petals. Opening titles have separate TITLE scenes; render and reload their images after editing text.\nFinale: disclosed AI-inpainted background derivative; separate foreground character, title plate, ruler geometry, year text, crack curves, reflected character, shards and particles. Background character painting remains flattened.\n\nConfiguration: config/scene-v2.json\nRebuild: scripts/build_scene_v2.py (overwrites the generated project; save manual edits under another name first)\nDocumentation: README-V2.md\nVerified checks and visual differences: qa/acceptance-v2.md\n')
S['reference']='EXAMPLE.mp4';S['random_seed']=C['seed'];S['reconstruction_status']='Editable reconstruction; see qa/acceptance-v2.md for verified checks and limits'
S.render.filepath='//renders/manual/frame_'
S.render.resolution_percentage=100
S['revision']='V2 revised reconstruction; technical verification and visual differences in qa/acceptance-v2.md'
from refine_v2_petals import refine as refine_petals
refine_petals(S)
from refine_v2_hero_separation import refine as refine_hero
refine_hero(S)
S.frame_set(260)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL';area.spaces.active.overlay.show_overlays=False
for img in bpy.data.images:
    if img.source=='FILE':img.pack()
for font in bpy.data.fonts:
    if font.filepath and font.filepath!='<builtin>':
        try:font.pack()
        except Exception:pass
for block in list(bpy.data.images)+list(bpy.data.fonts)+list(bpy.data.sounds):
    if getattr(block,'filepath','') and not block.filepath.startswith('//') and block.filepath!='<builtin>':
        block.filepath=bpy.path.relpath(block.filepath,start=str(P))
# TITLE scenes must also render beside the relocated project when edited.
for scene in bpy.data.scenes:
    if scene.render.filepath and not scene.render.filepath.startswith('//'):
        scene.render.filepath=bpy.path.relpath(scene.render.filepath,start=str(P))
bpy.ops.wm.save_as_mainfile(filepath=str(P/'BABEL_Reconstruction_v2_delivery.blend'))
report={'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),'materials':len(bpy.data.materials),'images':[{'name':i.name,'packed':bool(i.packed_file)} for i in bpy.data.images if i.source=='FILE'],'frames':S.frame_end,'fps':FPS,'config':C}
(P/'qa/build-manifest-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
for t in args.render:
    S.render.resolution_percentage=args.scale;S.frame_set(round(F(t)));S.render.filepath=str(P/'renders/v2-keyframes'/('%05.2f.png'%t));bpy.ops.render.render(write_still=True)
print('BUILD_COMPLETE',len(bpy.data.objects))
