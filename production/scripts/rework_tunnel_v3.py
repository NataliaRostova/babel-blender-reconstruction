"""Continuous longitudinal glass streams; no per-CG timed disappearance.

Distances are artistic reconstruction parameters, not recovered original units.
Native keyed transforms are used so arbitrary-frame rendering is deterministic.
"""
import math
import random
import bpy
from mathutils import Euler, Matrix, Vector
from rework_tunnel import irregular_partition


def laminated_material(ctx, filename):
    m=ctx['image_mat'](filename);m.name='V3 GLASS IMAGE • '+filename
    nt=m.node_tree;tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.label='图像夹层 / 有环境反射的玻璃表面'
    nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
    nt.links.new(tx.outputs['Color'],bs.inputs['Emission Color'])
    for name,value in [('Emission Strength',.62),('Roughness',.12),('IOR',1.49),('Specular IOR Level',.7),('Coat Weight',1.),('Coat Roughness',.045),('Transmission Weight',.08)]:
        bs.inputs[name].default_value=value
    nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
    return m


def glass_edge(ctx):
    m=ctx['material']('V3 GLASS • 棱面反射',(.60,.70,.73),.12,.085)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Transmission Weight'].default_value=.58
    bs.inputs['IOR'].default_value=1.49;bs.inputs['Coat Weight'].default_value=1
    return m


def prism(ctx,name,poly,width,mat,edge,parent,thickness=.035):
    """Closed unequal edge facets, source-UV front and back, narrow bevel."""
    cx=sum(p[0] for p in poly)/len(poly);cz=sum(p[1] for p in poly)/len(poly)
    n=len(poly);height=width*9/16
    # Different front/back rim depths create irregular fracture facets rather
    # than a uniform paper-thin extrusion. The front retains shared source UVs.
    seed=sum(ord(c)*(i+1) for i,c in enumerate(name));rng=random.Random(seed)
    verts=[((u-cx)*width,-thickness*.5,(v-cz)*height) for u,v in poly]
    verts += [((u-cx)*width,thickness*rng.uniform(.30,.70),(v-cz)*height) for u,v in poly]
    faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    faces += [(j+n,(j+1)%n+n,(j+1)%n,j) for j in range(n)]
    o=ctx['mesh'](name,verts,faces,mat,parent,poly+poly);o.data.materials.append(edge)
    for face in o.data.polygons:
        if face.index>1:face.material_index=1
    bevel=o.modifiers.new('断面细倒角','BEVEL');bevel.width=min(.006,thickness*.15);bevel.segments=2;bevel.material=1
    o.location=((cx-.5)*width,0,(cz-.5)*height)
    o['thickness_m']=thickness;o['uv_center']=[cx,cz]
    return o,cx,cz


def interpolate(pairs,t):
    for (a,x),(b,y) in zip(pairs,pairs[1:]):
        if a<=t<=b:return x+(y-x)*(t-a)/(b-a)
    return pairs[0][1] if t<pairs[0][0] else pairs[-1][1]


def build_tunnel_fragments(ctx):
    rng=random.Random(2026102408);C=ctx['C'];key=ctx['key'];native=ctx['native_anim']
    speed=C['tunnel']['speed'];ctx['collection']('02 • CG V3 / 连续纵深玻璃流')
    edge=glass_edge(ctx);mats=[];groups=[];count=0
    for gi,(filename,encounter) in enumerate(C['cg_encounters']):
        # World-space streams are not visibility-switched at an encounter time.
        group=ctx['empty']('CG_%02d • %s / 纵深连续流'%(gi+1,filename))
        mat=laminated_material(ctx,filename);mats.append(mat)
        polys=irregular_partition(188,3100+gi)
        areas=[abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2 for p in polys]
        ranked=sorted(range(len(polys)),key=lambda i:areas[i],reverse=True)
        primary=set(ranked[:24]);secondary=set(ranked[24:66])
        side=11.8<=encounter<=13.3;back=encounter>13.3
        halfspan=12 if back else (7.0 if side else 15.0)
        width=2.6 if side else 6.25
        # Stratification prevents accidental piles in a single depth slice.
        order=list(range(len(polys)));rng.shuffle(order)
        ar=math.radians(interpolate(C['tunnel']['roll_degrees'],encounter))
        az=math.radians(interpolate(C['tunnel']['yaw_degrees'],encounter))
        facing=Matrix.Rotation(az,3,'Z')
        for j,poly in enumerate(polys):
            area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))/2
            o,cx,cz=prism(ctx,'CG_%02d_SHARD_%03d'%(gi+1,j),poly,width,mat,edge,group,rng.uniform(.025,.055))
            origin=o.location.copy();depth=-halfspan+2*halfspan*(order[j]+rng.random())/len(polys)
            if back and j in primary:depth=-abs(depth)
            origin.x+=rng.uniform(-.22,.22);origin.z+=rng.uniform(-.22,.22)
            fine=area<.0015
            if fine:origin.x+=rng.uniform(-.6,.6);origin.z+=rng.uniform(-.5,.5)
            tilt=Vector((rng.uniform(-.35,.35),rng.uniform(-.45,.45),rng.uniform(-.28,.28)))
            spin=Vector((rng.uniform(-.30,.30),rng.uniform(-.35,.35),rng.uniform(-.25,.25)))
            # All pieces are already present before the camera enters the tunnel.
            # Only the initial intact hero plate occludes them. There is no
            # ending hide flag or time-triggered opacity fade.
            crossing=encounter+(depth-8)/speed if back else encounter+depth/speed
            times=sorted(set([0,7.6,8.25,8.4,19.84]+[t for t,v in C['tunnel']['roll_degrees']]+[crossing+d for d in [-.50,-.25,0,.25,.50] if 8.25<crossing+d<19.84]))
            previous_euler=None
            for t in times:
                dt=t-encounter
                roll=Matrix.Rotation(math.radians(interpolate(C['tunnel']['roll_degrees'],t)),3,'Y')
                transverse=roll @ Vector((origin.x,0,origin.z))
                if back:
                    # Looking backwards: the last story CG recedes down the
                    # same translating tunnel. The finale approaches separately.
                    p=Vector((transverse.x,-8-speed*dt+depth,transverse.z))
                    rotation=Matrix.Rotation(math.pi,3,'Z') @ roll
                elif side:
                    # Same longitudinal tunnel axis, sideward viewing plane.
                    base=facing @ Vector((origin.x,0,origin.z))
                    p=Vector((-3.0+base.x,depth-speed*dt,base.z))
                    rotation=facing
                else:
                    p=Vector((transverse.x,depth-speed*dt,transverse.z))
                    rotation=roll
                # Keep later streams beyond the intact hero photograph until
                # opening fracture exposes them, using actual position keys.
                early_offset=0 if back else 110
                if t<=7.6:p.y+=early_offset
                elif t<8.25:p.y+=early_offset*(8.25-t)/.65
                # A continuously curving stream clears a narrow lens corridor.
                # Large plates skim frame edges rather than crossing the lens
                # centre and covering the whole shot for a single frame.
                if not side and abs(p.y)<5:
                    radius=math.hypot(p.x,p.z);clearance=.6+2.1*(1-abs(p.y)/5)**2
                    if radius<clearance:
                        angle=math.atan2(p.z,p.x) if radius>.01 else j*2.399
                        p.x=math.cos(angle)*clearance;p.z=math.sin(angle)*clearance
                p.x+=rng.uniform(-.025,.025) if t==8.4 else 0
                key(o,'location',t,p)
                matrix=rotation @ Euler(tuple(tilt+spin*dt),'XYZ').to_matrix()
                euler=matrix.to_euler('XYZ',previous_euler) if previous_euler is not None else matrix.to_euler('XYZ')
                key(o,'rotation_euler',t,euler);previous_euler=euler
            size=.98 if j in primary else (.40 if j in secondary else rng.uniform(.12,.25))
            o.scale=(size,)*3
            native(o,True);o['continuous_visibility']=True;o['depth_offset_m']=depth
            count+=1
        group['source']=filename;group['encounter_seconds']=encounter
        group['fragment_count']=len(polys);group['depth_span_m']=halfspan*2
        group['visibility_policy']='Always present; leaves through camera frustum by native motion.';groups.append(group)

    ctx['collection']('06a • CG V3 / 漂浮细玻璃屑')
    for j in range(1200):
        u=rng.uniform(.03,.94);v=rng.uniform(.03,.94);du=rng.uniform(.0015,.009);dv=rng.uniform(.002,.014)
        poly=[(u,v),(u+du,v+dv*.13),(u+du*.61,v+dv),(u-du*.28,v+dv*.62)]
        o,cx,cz=prism(ctx,'CG_MICRO_%04d'%j,poly,6.0,mats[j%len(mats)],edge,ctx['roll'],rng.uniform(.009,.022))
        pos=Vector((rng.uniform(-3.25,3.25),rng.uniform(-90,180),rng.uniform(-3.25,3.25)))
        rotation=Vector((rng.random()*6,rng.random()*6,rng.random()*6));spin=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1)))
        for t in [0,8.25,12,16,19.84]:
            key(o,'location',t,pos);key(o,'rotation_euler',t,rotation+spin*(t-8.4))
        ctx['visible'](o,8.15,19.84);native(o,True)

    ctx['collection']('01b • CAMERA V3 / 独立惯性振动')
    shake=ctx['empty']('CTRL_04 • 独立镜头抖动',ctx['yaw']);ctx['cam'].parent=shake
    for frame in range(200,420):
        t=(frame-1)/ctx['FPS'];dt=t-8.4
        env=min(1,max(0,dt/.25))*min(1,max(0,(15.65-t)/.65))
        amp=env*(1+sum(math.exp(-((t-c)/.1)**2)*a for c,a in [(8.7,.8),(10.3,.6),(11.6,.65),(14.3,.8)]))
        key(shake,'location',t,(amp*(.028*math.sin(dt*5.3)+.009*math.sin(dt*36)),amp*.012*math.sin(dt*8.1),amp*(.022*math.cos(dt*4.7)+.007*math.cos(dt*32))))
        key(shake,'rotation_euler',t,(amp*.003*math.sin(dt*26),amp*.003*math.sin(dt*5.2),amp*.003*math.cos(dt*29)))
    native(shake,True)
    ctx['collection']('01c • LIGHT V3 / 环境反射条带')
    for y in range(-140,211,14):
        for side,color in [(-1,(1,.75,.68)),(1,(.73,.86,1))]:
            o=ctx['light']('LIGHT • 玻璃窄条反射',(side*3.2,y,1.7),color,65,2.2,(0,y,0),ctx['roll'])
            o.data.shape='RECTANGLE';o.data.size=.22;o.data.size_y=4.3
            ctx['visible'](o,8.1,19.84)
    build_atmosphere(ctx)
    return {'tunnel_shard_count':count,'micro_shard_count':1200,'shake':shake,'glass_materials':mats,'tunnel_groups':groups}


def build_atmosphere(ctx):
    """Editable low-density procedural volume, not a screen-space fog overlay."""
    ctx['collection']('06b • ATMOSPHERE V3 / 隧道薄烟尘')
    m=bpy.data.materials.new('V3 • 局部烟尘体积');m.use_nodes=True
    nt=m.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial')
    vol=nt.nodes.new('ShaderNodeVolumePrincipled');vol.inputs['Color'].default_value=(.55,.59,.64,1);vol.inputs['Anisotropy'].default_value=.35
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.noise_dimensions='4D';tex.inputs['Scale'].default_value=2.7;tex.inputs['Detail'].default_value=3.0;tex.inputs['Roughness'].default_value=.7
    coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.44;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=.7;ramp.color_ramp.elements[1].color=(.016,.016,.016,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],vol.inputs['Density']);nt.links.new(vol.outputs['Volume'],out.inputs['Volume'])
    for t,w in [(0,0),(19.84,1.3)]:tex.inputs['W'].default_value=w;tex.inputs['W'].keyframe_insert('default_value',frame=ctx['F'](t))
    o=ctx['cube']('ATMOSPHERE • 三维薄烟空间',(0,0,0),(6.7,340,6.7),m,ctx['roll'])
    ctx['visible'](o,8.15,19.84);o['method']='Noise-modulated Principled Volume; world-space scattering and depth occlusion.'
