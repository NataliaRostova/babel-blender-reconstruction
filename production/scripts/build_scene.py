"""Build the editable BABEL reconstruction. Run with Blender --background --python.
Geometry and animation are native Blender data; no frame-change handlers required.
"""
import bpy, math, random, json, sys, argparse
from pathlib import Path
from mathutils import Vector, Matrix

P=Path(__file__).resolve().parents[1]
C=json.loads((P/'config/scene.json').read_text(encoding='utf-8'))
R=random.Random(C['seed']); FPS=C['fps']
def F(t): return 1+t*FPS
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser();ap.add_argument('--render',nargs='*',type=float,default=[]);ap.add_argument('--scale',type=int,default=100);ap.add_argument('--tunnel-only',action='store_true');args=ap.parse_args(argv)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.name='BABEL • 完整动画 19.84秒'
S.render.engine='BLENDER_EEVEE';S.render.resolution_x=1920;S.render.resolution_y=1080;S.render.resolution_percentage=args.scale
S.render.fps=FPS;S.frame_start=1;S.frame_end=496
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.use_file_extension=True
S.eevee.taa_render_samples=C['output']['samples']
S.render.use_motion_blur=True;S.render.motion_blur_shutter=0.38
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
    path=P/'assets/cg'/filename
    if not path.exists():path=P/'assets/finale'/filename
    if not path.exists():path=P/'assets/opening'/filename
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
for o in [ribs,highlights]:visible(o,8.4,15.85)
for x in [-hw-.15,hw+.15]:
    o=cube('ARCH • 内壁',(x,35,0),(.12,250,2*hh),wall,roll);visible(o,8.4,15.85)
for z in [-hh-.15,hh+.15]:
    o=cube('ARCH • 顶底',(0,35,z),(2*hw,250,.12),wall,roll);visible(o,8.4,15.85)
for y in range(-70,140,12):
    for side,col in [(-1,(.4,.6,.67)),(1,(.8,.34,.27))]:
        o=light('LIGHT • 侧壁柔光',(side*4.35,y,2.1),col,170,3.5,(0,y,0),roll);visible(o,8.4,15.85)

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
collection('02 • CG / 隧道图组与独立碎片')
for groupi,(filename,encounter) in enumerate(C['cg_encounters']):
    g=empty('CG_%02d • %s'%(groupi+1,filename),roll)
    # The passed cards are seen from their backs as the camera turns; UVs naturally mirror.
    y=10.5+C['tunnel']['speed']*(encounter-8.4)
    if encounter>12.8:y=C['tunnel']['speed']*(encounter-8.4)-11
    g.location=(R.uniform(-.55,.55),y,R.uniform(-.35,.35));g.rotation_euler=(0,0,R.uniform(-.09,.09))
    side=11.9<=encounter<=13.3
    if side:
        def interp(data,t):
            for (ta,va),(tb,vb) in zip(data,data[1:]):
                if ta<=t<=tb:return va+(vb-va)*(t-ta)/(tb-ta)
            return data[-1][1]
        ar=math.radians(interp(C['tunnel']['roll_degrees'],encounter));az=math.radians(interp(C['tunnel']['yaw_degrees'],encounter))
        g.location=(-3.4*math.cos(ar),C['tunnel']['speed']*(encounter-8.4),-3.4*math.sin(ar))
        g.rotation_euler=(Matrix.Rotation(-ar,4,'Y') @ Matrix.Rotation(az,4,'Z')).to_euler()
    mat=image_mat(filename)
    for j,poly in enumerate(cells(10,800+groupi)):
        o,cx,cz=shard('CG_%02d_SHARD_%02d'%(groupi+1,j),poly,1.9 if side else 5.3,mat,g)
        orig=o.location.copy();depth=R.uniform(-.6,.6);o.location=(orig.x*1.2,depth,orig.z*1.2)
        o.scale=(.91,.91,.91)
        if encounter<12.8 and not side:
            for t,m in [(encounter-.8,1.12),(encounter,1.2),(encounter+.55,2.5),(encounter+.9,6.8)]:
                key(o,'location',t,(orig.x*m,depth,orig.z*m))
        rr=R.uniform(-.24,.24);o.rotation_euler=(R.uniform(-.28,.28),rr,R.uniform(-.18,.18))
        key(o,'rotation_euler',8.4,o.rotation_euler.copy());key(o,'rotation_euler',15.6,(o.rotation_euler.x+.3,o.rotation_euler.y-.22,o.rotation_euler.z+.2))
        visible(o,max(8.4,encounter-(.45 if side else 2.6)),min(15.65,encounter+(.45 if side else .84)))
        native_anim(o)
    g['source']=filename;g['encounter_seconds']=encounter

# Hero image: whole illustration, growing cracks, then individual geometry pieces.
collection('03 • HERO / 原图、裂纹、破碎')
hero=empty('CTRL • 主CG整体构图')
hero.location=(0,11,-.1)
for t,sc,rot,z in [(4.8,1,.069,-.1),(5.4,1.015,.069,-.12),(7.2,1.108,.029,-.27),(8.4,1.12,.025,-.27)]:
    key(hero,'scale',t,(sc,sc,sc));key(hero,'rotation_euler',t,(0,rot,0));key(hero,'location',t,(0,11,z))
native_anim(hero)
hero_mat=image_mat('2-1000048981.jpg');crackmat=emission('CRACK • 石墨暗线',(.012,.014,.015))
cracklight=emission('CRACK • 短边玻璃反光',(.82,.82,.76),.85)
hero_cam=camera('CAM • Hero',50)
def radial_cells():
    rng=random.Random(902);cx,cy=.58,.435;n=34
    angles=[math.tau*(j+rng.uniform(-.24,.24))/n for j in range(n)]
    rings=[]
    for radius in [.018,.042,.085,.19,2]:
        ring=[]
        for a in angles:
            dx,dy=math.cos(a),math.sin(a)*16/9
            boundary=min((1-cx)/dx if dx>0 else -cx/dx,(1-cy)/dy if dy>0 else -cy/dy)
            rr=min(radius*rng.uniform(.78,1.2),boundary)
            ring.append((cx+rr*dx,cy+rr*dy))
        rings.append(ring)
    polys=[]
    for j in range(n):polys.append([(cx,cy),rings[0][j],rings[0][(j+1)%n]])
    for inner,outer in zip(rings,rings[1:]):
        for j in range(n):
            nxt=(j+1)%n;poly=[inner[j],outer[j]]
            # Include square corners between the two boundary intersections.
            if outer is rings[-1]:
                a=angles[j] % math.tau;b=angles[nxt] % math.tau
                if b<a:b+=math.tau
                for corner in [(1,1),(0,1),(0,0),(1,0)]:
                    ca=math.atan2((corner[1]-cy)*9/16,corner[0]-cx)%math.tau
                    if ca<a:ca+=math.tau
                    if a<ca<b:poly.append(corner)
            poly.extend([outer[nxt],inner[nxt]]);polys.append(poly)
    return polys
for j,poly in enumerate(radial_cells()):
    o,cx,cz=shard('HERO_SHARD_%03d'%j,poly,8.7,hero_mat,hero)
    orig=o.location.copy();local_rng=random.Random(1700+j)
    core_distance=math.hypot(cx-.58,(cz-.435)*9/16)
    edge_distance=max(math.hypot(u-.58,(v-.435)*9/16) for u,v in poly)
    offset=Vector((0,0,0));tilt=(0,0,0)
    if edge_distance<.13:
        strength=.7*max(.1,1-core_distance/.15)
        offset=Vector((local_rng.uniform(-.045,.045)*strength,-local_rng.uniform(.008,.065)*strength,local_rng.uniform(-.04,.04)*strength))
        tilt=tuple(local_rng.uniform(-.045,.045)*strength for _ in range(3))
        key(o,'location',7.28,orig);key(o,'rotation_euler',7.28,(0,0,0))
        key(o,'location',7.42,orig+offset);key(o,'rotation_euler',7.42,tilt)
    key(o,'location',8.35,orig+offset);key(o,'rotation_euler',8.35,tilt)
    delay=R.uniform(0,.1);dx=cx-.58;dz=cz-.435
    key(o,'location',8.48+delay,(orig.x+dx*.6,-.25,orig.z+dz*.5))
    key(o,'rotation_euler',8.48+delay,(R.uniform(-.1,.1),0,R.uniform(-.1,.1)))
    key(o,'location',9.3+delay,(orig.x+dx*10,-R.uniform(10,18),orig.z+dz*9))
    key(o,'rotation_euler',9.3+delay,(R.uniform(-2,2),R.uniform(-1,1),R.uniform(-2,2)))
    visible(o,4.8,9.8);native_anim(o)
    pts=[((u-cx)*8.7,-.008,(v-cz)*8.7*9/16) for u,v in poly+poly[:1]]
    edge=line('HERO_CRACK_%03d'%j,pts,.0022,crackmat,o)
    dist=max(math.hypot(u-.58,(v-.435)*9/16) for u,v in poly)
    onset=7.34 if dist<.13 else (7.53 if dist<.30 else 8.04)
    visible(edge,onset+R.uniform(0,.07),8.65)
    if edge_distance<.18 and j%3!=0:
        a,b=min(zip(pts,pts[1:]),key=lambda ab:(ab[0][0]**2+ab[0][2]**2))
        a=Vector(a);b=Vector(b)
        highlight=line('HERO_GLINT_%03d'%j,[a.lerp(b,.2)+Vector((0,-.002,0)),a.lerp(b,.65)+Vector((0,-.002,0))],.0018,cracklight,o)
        visible(highlight,onset+.04,8.65)
ink=emission('TEXT • 深灰',(.07,.065,.055))
hero_text=text_obj('TEXT • 我们仍可同行','我们仍可同行，',.10,(.45,10.75,-.38),ink)
hero_text2=text_obj('TEXT • 无尽花海','在无尽花海中聆听',.085,(.56,10.74,-.52),ink)
for o in [hero_text,hero_text2]:visible(o,5.1,8.38)

# Native 3D opening: crystal beds, flowering stems, depth of field and backlight.
collection('04 • OPENING / 晶体与白花')
opening_start=set(bpy.data.objects)
opening_cam=camera('CAM • Opening',42)
key(opening_cam,'location',0,(0,1.1,.5));key(opening_cam,'location',4.8,(0,-.5,.55));native_anim(opening_cam)
opening_cam.data.dof.use_dof=True;opening_cam.data.dof.focus_distance=10;opening_cam.data.dof.aperture_fstop=.32
crystal_mats=[material('CRYSTAL • %02d'%i,(.009+i*.003,.018+i*.004,.019+i*.005),.65,.2+i*.035) for i in range(5)]
for m in crystal_mats:
    nt=m.node_tree;noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=32;noise.inputs['Detail'].default_value=3
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.025;nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])
floor=cube('GROUND • 晶床',(0,10,-1.8),(40,40,.4),crystal_mats[1])
def crystal(name,loc,r,h,mat):
    sides=5;verts=[]
    for z,rr in [(0,r),(.72*h,r*.88)]:
        verts.extend([(math.cos(i*2*math.pi/sides)*rr,math.sin(i*2*math.pi/sides)*rr,z) for i in range(sides)])
    verts.append((r*.18,0,h));faces=[tuple(range(sides-1,-1,-1))]
    for i in range(sides):faces.extend([(i,(i+1)%sides,(i+1)%sides+sides,i+sides),(i+sides,(i+1)%sides+sides,10)])
    o=mesh(name,verts,faces,mat);o.location=loc;o.rotation_euler=(R.uniform(-.35,.35),R.uniform(-.35,.35),R.random()*6.28);return o
crystal_objects=[]
for i in range(4200):
    x=R.uniform(-10,10);y=R.uniform(2.7,24);h=R.uniform(.14,.9)
    bowl=.6*math.sin(x*1.25)+.24*math.sin(y*1.6)+.3*math.cos(x+y*.8)
    z=-.95+bowl
    if abs(x-1.2)<1.35 and abs(y-10)<2.2:z-=.75
    crystal_objects.append(crystal('CRYSTAL_%04d'%i,(x,y,z),R.uniform(.045,.17),h,R.choice(crystal_mats)))
bpy.ops.object.select_all(action='DESELECT')
for o in crystal_objects:o.select_set(True)
bpy.context.view_layer.objects.active=crystal_objects[0];bpy.ops.object.join();bpy.context.object.name='CRYSTALS • 4200独立晶体网格'
mod=bpy.context.object.modifiers.new('晶体微倒角','BEVEL');mod.width=.007;mod.segments=1
stemmat=material('FLOWER • 茎叶',(.055,.105,.045),.1,.6)
petalmat=material('FLOWER • 花瓣',(.82,.84,.72),.0,.58,.12)
heartmat=material('FLOWER • 花心',(.55,.35,.08),0,.5)
for branch in range(6):
    bx=1.35+R.uniform(-.5,.5);by=10+R.uniform(-.7,.7);top=R.uniform(.65,1.85)
    line('FLOWER • 花茎',[(1.3,10,-1.2),(bx-.13,by,top*.4),(bx,by,top)],.012,stemmat)
    for level in range(4):
        zz=top-level*R.uniform(.16,.23);xx=bx+(-1 if level%2 else 1)*R.uniform(.12,.28);yy=by+R.uniform(-.16,.16)
        line('FLOWER • 分枝',[(bx,by,zz-.14),(xx,yy,zz)],.008,stemmat)
        tilt=R.uniform(.35,1.2);size=R.uniform(.1,.18)
        for petal in range(5):
            a=petal*math.tau/5+R.uniform(-.12,.12);verts=[(xx,yy,zz)]
            for k in range(13):
                theta=math.tau*k/12;u=size*(.6+.6*math.cos(theta));v=size*.5*math.sin(theta)
                dx=u*math.cos(a)-v*math.sin(a);dy=u*math.sin(a)+v*math.cos(a)
                verts.append((xx+dx,yy+dy*math.cos(tilt),zz+dy*math.sin(tilt)+.04*(u/size)**2))
            o=mesh('FLOWER • 白色五瓣',verts,[(0,k,k+1) for k in range(1,13)],petalmat)
            mod=o.modifiers.new('柔软花瓣','SOLIDIFY');mod.thickness=.008
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.035,location=(xx,yy,zz+.04));move(bpy.context.object).data.materials.append(heartmat)
light('LIGHT • 花朵暖背光',(2,12,5),(1,.83,.7),550,3.5,(1.4,9,0))
light('LIGHT • 花朵正面柔光',(0,7,4),(.8,.85,.72),90,3,(1.4,10,1))
light('LIGHT • 冷侧光',(-7,4,4),(.36,.6,.6),600,7,(0,10,0))
light('LIGHT • 暗红晶体底光',(2,8,-.5),(.8,.17,.05),70,2,(2,9,1))
# A broad atmospheric backdrop supplies the soft teal / warm tonal field.
bg=bpy.data.materials.new('OPENING • 大气背景渐变');bg.use_nodes=True;nt=bg.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sep.inputs[0])
ramp=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(sep.outputs['X'],ramp.inputs[0]);ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
for position,color in [(0,(.025,.06,.055,1)),(.3,(.04,.075,.07,1)),(.58,(.32,.27,.22,1)),(.72,(.09,.12,.105,1)),(1,(.015,.035,.03,1))]:
    e=ramp.color_ramp.elements[0] if position==0 else ramp.color_ramp.elements.new(position);e.color=color
em=nt.nodes.new('ShaderNodeEmission');nt.links.new(ramp.outputs[0],em.inputs[0]);out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],out.inputs['Surface'])
cube('OPENING • 大气背景',(0,28,4),(35,.1,18),bg)
fog=bpy.data.materials.new('OPENING • 稀薄体积雾');fog.use_nodes=True;fog.node_tree.nodes.clear();vol=fog.node_tree.nodes.new('ShaderNodeVolumePrincipled');vol.inputs['Density'].default_value=.016;vol.inputs['Color'].default_value=(.27,.32,.3,1);vol.inputs['Anisotropy'].default_value=.35
out=fog.node_tree.nodes.new('ShaderNodeOutputMaterial');fog.node_tree.links.new(vol.outputs['Volume'],out.inputs['Volume']);cube('OPENING • 体积雾容器',(0,14,3),(32,26,16),fog)
def screen_text(name,body,px,py,cam,size=.005):
    o=text_obj(name,body,size,(0,0,0),white,cam);w=.5*36/cam.data.lens;o.location=((px-.5)*w,(.5-py)*w*9/16,-.5);o.rotation_euler=(0,0,0);return o
opening_text=screen_text('TEXT • 去看生命','去看生命自绝望中苏醒',.257,.505,opening_cam)
opening_text2=screen_text('TEXT • 我想让你坚信','……我想让你坚信',.336,.537,opening_cam)
for o in set(bpy.data.objects)-opening_start:
    if o.type!='CAMERA':visible(o,0,4.8)
visible(opening_text,1.4,4.78);visible(opening_text2,2.4,4.78)

# Hybrid opening uses independently editable photographic planes. Keep the
# procedural 3D version in the file as an explicitly disabled alternate.
native_collection=COL;native_collection.name='04a • OPENING / 原生3D备用（关闭）'
for ob in native_collection.objects:
    if ob.type!='CAMERA':ob.animation_data_clear();ob.hide_render=True;ob.hide_viewport=True
collection('04b • OPENING / 分层摄影合成')
opening_cam.animation_data_clear();opening_cam.data.dof.use_dof=False
for t,y in [(0,1.5),(1.4,.7),(3.2,0),(4.8,-.25)]:key(opening_cam,'location',t,(0,y,.55))
native_anim(opening_cam)
bgroot=empty('CTRL • 开头背景纵深');bgroot.location=(0,12,.55)
bgmat=image_mat('crystal-background-v1.png')
o,_,_=shard('OPENING • 晶体背景摄影层',[(0,0),(1,0),(1,1),(0,1)],12*36/42*1.035,bgmat,bgroot);visible(o,0,4.8)
for n in bgmat.node_tree.nodes:
    if n.type=='EMISSION':
        for t,v in [(0,.45),(1.4,.75),(3.2,1.0),(4.8,1.0)]:n.inputs[1].default_value=v;n.inputs[1].keyframe_insert('default_value',frame=F(t))
plantmat=image_mat('white-flower-cutout-v1.png');nt=plantmat.node_tree;tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE');em=next(n for n in nt.nodes if n.type=='EMISSION');outmat=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
transparent=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(transparent.outputs[0],mix.inputs[1]);nt.links.new(em.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],outmat.inputs['Surface'])
mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';nt.links.new(tx.outputs['Alpha'],mul.inputs[0]);nt.links.new(mul.outputs[0],mix.inputs[0])
for t,v in [(0,0),(1.1,.1),(2.2,1),(4.8,1)]:mul.inputs[1].default_value=v;mul.inputs[1].keyframe_insert('default_value',frame=F(t))
plantmat.surface_render_method='DITHERED'
plantroot=empty('CTRL • 白花独立图层');plantroot.location=(.17,11.8,.93)
o,_,_=shard('OPENING • 透明白花',[(0,0),(1,0),(1,1),(0,1)],11.8*36/42*.72,plantmat,plantroot);visible(o,0,4.8)
for t,rz in [(0,-.006),(2,.003),(4.8,-.004)]:key(plantroot,'rotation_euler',t,(0,rz,0))
plantroot['source']='Reference-derived transparent cutout made with built-in imagegen; not a recovered original model.'

# All opening source geometry is retained in the alternate collection above.

# White petal wipe is a foreground geometry transition, not a dissolve.
collection('05 • WIPE / 花瓣前景遮挡')
wipe_mat=emission('WIPE • 柔白花瓣',(.94,.93,.86),1)
for i in range(17):
    o=mesh('WIPE_PETAL_%02d'%i,[(-1,0,0),(-.35,0,-.5),(.7,0,-.3),(1,0,.2),(.2,0,.6)],[(0,1,2,3,4)],wipe_mat)
    z=R.uniform(-1.3,1.3);size=R.uniform(.4,1.3);o.scale=(size,size,size)
    t=4.44+R.uniform(0,.035);key(o,'location',t,(-4,2,z));key(o,'location',t+.33,(.1,1.8,z+.2));key(o,'location',t+.64,(4.5,2.2,z+.4))
    key(o,'rotation_euler',t,(0,R.random()*6.28,0));key(o,'rotation_euler',t+.64,(.6,R.random()*6.28,.2))
    visible(o,4.55,5.32);native_anim(o)

# Atmosphere: small independent pieces, fixed random seed, genuine motion blur.
collection('06 • ATMOSPHERE / 尘埃与碎屑')
for i in range(240):
    mat=white if i%6 else red
    pos=(R.uniform(-4.5,4.5),R.uniform(-65,120),R.uniform(-3.3,3.3));sz=R.uniform(.008,.04)
    o=mesh('DUST_%03d'%i,[(-sz,0,-sz),(sz,0,-sz),(0,0,sz*1.5)],[(0,1,2)],mat,roll);o.location=pos
    visible(o,8.4,15.8)
for i in range(70):
    sz=R.uniform(.001,.006);o=mesh('OPEN_DUST_%03d'%i,[(-sz,0,-sz),(sz,0,-sz),(0,0,sz)],[(0,1,2)],white)
    x,y,z=R.uniform(-4,4),R.uniform(5,14),R.uniform(-.4,3)
    key(o,'location',0,(x,y,z));key(o,'location',4.8,(x+.22,y-.1,z+.28));visible(o,0,4.8)

# Final poster is an explicitly labelled flattened plate if source layers are unavailable.
collection('07 • FINALE / 拼合、画面与粒子')
final_cam=camera('CAM • Finale',50);final_root=empty('CTRL • 片尾整体缩放')
final_root.location=(0,12,0)
for t,sc in [(15.2,1.06),(16.2,1.02),(19.84,1.005)]:key(final_root,'scale',t,(sc,sc,sc))
final_path=P/'assets/finale/reference-static-plate.png'
if final_path.exists():
    fm=image_mat('background-inpaint-v1.png')
    # Background is a disclosed inpainted derivative. Foreground, logo, ruler,
    # crack and particles are separate independently editable layers below.
    for j,poly in enumerate(cells(46,401,False)):
        o,cx,cz=shard('FINALE_SHARD_%03d'%j,poly,8.64,fm,final_root)
        origin=o.location.copy();delay=R.uniform(0,.12)
        key(o,'location',15.17+delay,(origin.x*1.7,-R.uniform(1,4),origin.z*1.6));key(o,'rotation_euler',15.17+delay,(R.uniform(-.6,.6),R.uniform(-.35,.35),R.uniform(-.6,.6)))
        key(o,'location',15.84+delay,origin);key(o,'rotation_euler',15.84+delay,(0,0,0));visible(o,15.17,19.84);native_anim(o)
    final_root['artwork_limit']='Background character montage is a flattened inpainted derivative. Foreground character, logo, timeline, cracks, assembly and particles are separate objects. Not original source illustration layers.'
    source_mat=image_mat(final_path.name)
    def plate_piece(name,coords,depth=-.04):
        uv=[(x/1920,1-y/1080) for x,y in coords]
        o=mesh(name,[((u-.5)*8.64,depth,(v-.5)*4.86) for u,v in uv],[tuple(range(len(uv)))],source_mat,final_root,uv)
        visible(o,15.65,19.84);return o
    woman=plate_piece('FINALE • 前景角色 独立剪影',[(942,552),(968,543),(982,565),(978,595),(995,622),(1007,685),(1002,719),(985,806),(999,818),(981,823),(962,812),(957,760),(948,801),(934,810),(922,803),(927,765),(909,729),(883,745),(850,753),(850,733),(857,695),(880,667),(902,648),(918,625),(926,604),(935,588)],-.085)
    logo=plate_piece('FINALE • BABEL标题 独立贴片',[(808,314),(935,106),(992,105),(1004,139),(1050,145),(1101,167),(1169,183),(1195,217),(1155,239),(1112,247),(1115,314),(1047,314),(1047,380),(887,380),(887,315)],-.06)
    # Reflection is a separate source-projected object, with independent opacity/material.
    refl=plate_piece('FINALE • 前景人物倒影 独立层',[(853,839),(1012,839),(1026,901),(1001,947),(978,1000),(952,1004),(933,964),(914,938),(892,893)],-.025)
    ruler_mat=emission('FINALE • 年代尺底色',(.78,.75,.76))
    rn=ruler_mat.node_tree.nodes;rl=ruler_mat.node_tree.links
    tc=rn.new('ShaderNodeTexCoord');sep=rn.new('ShaderNodeSeparateXYZ');ramp=rn.new('ShaderNodeValToRGB');rl.new(tc.outputs['Generated'],sep.inputs[0]);rl.new(sep.outputs['X'],ramp.inputs[0])
    stops=[(0,(.11,.025,.035,1)),(.125,(.30,.045,.055,1)),(.135,(.82,.79,.81,1)),(.755,(.82,.79,.81,1)),(.77,(.40,.018,.025,1)),(1,(.12,.04,.045,1))]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1]);ramp.color_ramp.elements[0].position=0;ramp.color_ramp.elements[0].color=stops[0][1]
    for pos,col in stops[1:]:ramp.color_ramp.elements.new(pos).color=col
    rl.new(ramp.outputs['Color'],next(n for n in rn if n.type=='EMISSION').inputs[0])
    ruler=cube('FINALE • 年代尺底板',(0,-.07,-1.18),(8.64,.001,.22),ruler_mat,final_root);visible(ruler,15.7,19.84)
    tickmat=emission('FINALE • 年代尺刻度',(.18,.17,.18));tick_boxes=[]
    for i in range(321):
        x=-4.32+8.64*i/320;h=.057 if i%5==0 else .025
        tick_boxes.extend([((x,-.076,-1.07-h/2),(.002,.001,h)),((x,-.076,-1.29+h/2),(.002,.001,h))])
    ticks=boxes_mesh('FINALE • 642条独立刻度几何',tick_boxes,tickmat,final_root);visible(ticks,15.7,19.84)
    for label,px in [('898',244),('1031',617),('1085',1194),('1090',1297),('1094',1498)]:
        o=text_obj('YEAR • '+label,label,.067,((px/1920-.5)*8.64,-.08,-1.235),tickmat,final_root);visible(o,15.7,19.84)
    # Procedural glass damage, kept completely independent from the illustration.
    center=(-1.19,-.14,-.74);rng=random.Random(98)
    hole=[]
    for k in range(18):
        a=k*math.tau/18;r=rng.uniform(.085,.14);hole.append((center[0]+math.cos(a)*r,center[1],center[2]+math.sin(a)*r))
    o=mesh('FINALE • 玻璃撞击孔',hole,[tuple(range(len(hole)))],white,final_root);visible(o,15.8,19.84)
    # Irregular small rings and short forks make the impact read as damaged glass.
    for rad in [.15,.23,.36]:
        pts=[]
        for k in range(25):
            a=k*math.tau/24;rr=rad*rng.uniform(.82,1.19)
            pts.append((center[0]+math.cos(a)*rr,center[1]-.004,center[2]+math.sin(a)*rr*.78))
        for mat,thick,depth in [(crackmat,.0045,0),(white,.002,-.003)]:
            o=line('FINALE • 撞击区不规则环裂',[(x,y+depth,z) for x,y,z in pts],thick,mat,final_root);visible(o,15.8,19.84)
    for k in range(32):
        a=k*math.tau/32+rng.uniform(-.04,.04);length=rng.uniform(.6,5.5);pts=[]
        for rr in [.11,.2,.35,.6,1]:
            radius=rr*length;aa=a+rng.uniform(-.045,.045)
            pts.append((center[0]+math.cos(aa)*radius,center[1]-.002,center[2]+math.sin(aa)*radius*.75))
        for mat,thick,offset in [(crackmat,.0028,0),(white,.0012,-.002)]:
            o=line('FINALE • 放射状裂纹',[(x,y+offset,z) for x,y,z in pts],thick,mat,final_root);visible(o,15.8,19.84)
else:
    fm=image_mat('babel-official-banner.jpg')
    o,_,_=shard('FINALE • Official alternate layout',[(0,0),(1,0),(1,1),(0,1)],8.64,fm,final_root);visible(o,15.3,19.84)
for i in range(50):
    sz=R.uniform(.0015,.004);o=mesh('FINALE_EMBER_%03d'%i,[(-sz,0,0),(0,0,-sz*3),(sz,0,0),(0,0,sz*3)],[(0,1,2,3)],red)
    x,y,z=R.uniform(-4,4),R.uniform(5,10),R.uniform(-2,2)
    key(o,'location',15.2,(x,y,z));key(o,'location',19.84,(x+.25,y-1,z+.5));visible(o,15.2,19.84)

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
for cc,st,en in [(opening_cam,0,4.76),(hero_cam,4.8,8.4),(cam,8.44,15.16),(final_cam,15.2,19.84)]:bars(cc,st,en)
marker('01 白花与晶体',0,opening_cam);marker('02 花瓣遮挡 / 主CG',4.8,hero_cam)
marker('03 裂纹',7.34);marker('04 破碎进入隧道',8.44,cam);marker('05 右偏',11.6);marker('06 侧视',12.8);marker('07 回望',14.4)
marker('08 片尾组装',15.2,final_cam);marker('09 片尾稳定',16.2)

# Mild bloom via Blender 5 compositing node group.
try:
    tree=bpy.data.node_groups.new('COMPOSITE • 微量辉光','CompositorNodeTree')
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=tree.nodes.new('CompositorNodeRLayers');gl=tree.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value='Fog Glow';gl.inputs['Strength'].default_value=.13;gl.inputs['Size'].default_value=.35
    if 'Threshold' in gl.inputs:gl.inputs['Threshold'].default_value=1.2
    out=tree.nodes.new('NodeGroupOutput');tree.links.new(rl.outputs['Image'],gl.inputs['Image']);tree.links.new(gl.outputs['Image'],out.inputs['Image']);S.compositing_node_group=tree
except Exception as e:print('Compositor:',e)

# Titles render in dedicated native scenes, then alpha-over after depth of field.
# This avoids foreground text blurring with the opening camera's optical DOF.
for old in [opening_text,opening_text2]:
    old.animation_data_clear();old.hide_render=True;old.hide_viewport=True
last=gl.outputs['Image']
for idx,(body,xpx,ypx,start) in enumerate([('去看生命自绝望中苏醒',493,545,1.4),('……我想让你坚信',646,579,2.4)]):
    ts=bpy.data.scenes.new('TITLE_%d • 可编辑文字源'%(idx+1));ts.render.engine='BLENDER_EEVEE';ts.eevee.taa_render_samples=8
    ts.render.resolution_x=1920;ts.render.resolution_y=1080;ts.render.resolution_percentage=100;ts.render.film_transparent=True;ts.render.image_settings.file_format='PNG';ts.render.image_settings.color_mode='RGBA'
    ts.view_settings.view_transform='Standard';ts.world=W
    cd=bpy.data.cameras.new('TITLE_CAMERA');co=bpy.data.objects.new('TITLE_CAMERA',cd);ts.collection.objects.link(co);co.location=(0,0,10);cd.type='ORTHO';cd.ortho_scale=19.2;ts.camera=co
    td=bpy.data.curves.new('TITLE_TEXT • 编辑后重烘焙','FONT');td.body=body;td.font=FONT;td.size=.22;td.space_character=1.1
    to=bpy.data.objects.new('TITLE_TEXT',td);ts.collection.objects.link(to);to.location=(xpx/100-9.6,5.4-ypx/100,0);td.materials.append(white)
    ts.render.filepath=str(P/'assets/titles'/('opening-line-%d.png'%(idx+1)))
    bpy.ops.render.render(write_still=True,scene=ts.name)
    im=bpy.data.images.load(ts.render.filepath,check_existing=True);node=tree.nodes.new('CompositorNodeImage');node.image=im;node.label=body
    sc=tree.nodes.new('CompositorNodeScale');tree.links.new(node.outputs['Image'],sc.inputs['Image'])
    for axis in ['X','Y']:
        fc=sc.inputs[axis].driver_add('default_value');var=fc.driver.variables.new();var.name='pct';var.targets[0].id_type='SCENE';var.targets[0].id=S;var.targets[0].data_path='render.resolution_percentage';fc.driver.expression='pct/100'
    over=tree.nodes.new('CompositorNodeAlphaOver');tree.links.new(last,over.inputs['Background']);tree.links.new(sc.outputs['Image'],over.inputs['Foreground'])
    for t,v in [(0,0),(start-.2,0),(start,1),(4.6,1),(4.8,0),(19.84,0)]:over.inputs['Factor'].default_value=v;over.inputs['Factor'].keyframe_insert('default_value',frame=F(t))
    last=over.outputs[0]
tree.links.new(last,out.inputs['Image'])
bpy.context.window.scene=S
S.render.use_sequencer=False
try:
    editor=S.sequence_editor_create();strip=editor.strips.new_sound('REFERENCE MIX • 原视频混合音轨',str(P/'assets/audio/reference_mix.m4a'),channel=1,frame_start=1);strip.sound.pack()
except Exception as e:print('Audio strip:',e)

# Store usage guide inside the project itself.
guide=bpy.data.texts.new('START HERE • 编辑说明')
guide.write('BABEL editable reconstruction\n\nTimeline: 25 fps / 496 authoring frames. Final delivery maps to 595 frames / 30 fps.\n\nCTRL_01 = tunnel translation; CTRL_02 = tunnel roll; CTRL_03 = fixed-position camera yaw.\nCG objects retain shared source UVs. Replace images in material nodes named REPLACE_IMAGE.\nOpening: reference-derived crystal background and transparent flower planes, native camera, animated opacity and foreground petals. Disabled native crystal/flower geometry is retained as an alternate. Opening titles have separate TITLE scenes; render and reload their images after editing text.\nFinale: disclosed AI-inpainted background derivative; separate foreground character, title plate, ruler geometry, year text, crack curves, reflected character, shards and particles. Background character painting remains flattened.\n\nConfiguration: config/scene.json\nRebuild: scripts/build_scene.py (overwrites the generated project; save manual edits under another name first)\nDocumentation: README.md\nVerified checks and visual differences: qa/acceptance.md\n')
S['reference']='EXAMPLE.mp4';S['random_seed']=C['seed'];S['reconstruction_status']='Editable reconstruction; see qa/acceptance.md for verified checks and limits'
S.render.filepath='//renders/manual/frame_'
S.render.resolution_percentage=100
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
bpy.ops.wm.save_as_mainfile(filepath=str(P/'BABEL_Reconstruction.blend'))
report={'objects':len(bpy.data.objects),'meshes':len(bpy.data.meshes),'materials':len(bpy.data.materials),'images':[{'name':i.name,'packed':bool(i.packed_file)} for i in bpy.data.images if i.source=='FILE'],'frames':S.frame_end,'fps':FPS,'config':C}
(P/'qa/build-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
for t in args.render:
    S.render.resolution_percentage=args.scale;S.frame_set(round(F(t)));S.render.filepath=str(P/'renders/keyframes'/('%05.2f.png'%t));bpy.ops.render.render(write_still=True)
print('BUILD_COMPLETE',len(bpy.data.objects))
