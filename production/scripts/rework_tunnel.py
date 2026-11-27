"""V2 tunnel: volumetric textured glass fragments, deterministic secondary motion.

The scene uses keyed animation rather than a rigid body bake so frame seeking is
reproducible. The specular response is evaluated by Blender's physical BSDF.
"""
import math
import random
import bpy
from mathutils import Matrix, Vector


def irregular_partition(count, seed):
    """Recursive uneven cuts conserve source UVs, producing convex glass slivers."""
    rng = random.Random(seed)
    polys = [[(0., 0.), (1., 0.), (1., 1.), (0., 1.)]]

    def area(p):
        return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2

    while len(polys) < count:
        weights = [area(p)**1.05 for p in polys]
        index = rng.choices(range(len(polys)), weights=weights)[0]
        poly = polys[index]
        angle = rng.uniform(0, math.tau)
        nx, ny = math.cos(angle), math.sin(angle)*.5625
        dots = [x*nx+y*ny for x,y in poly]
        threshold = min(dots)+(max(dots)-min(dots))*rng.uniform(.23,.77)
        halves=[]
        for sign in [-1,1]:
            result=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                da=(a[0]*nx+a[1]*ny-threshold)*sign
                db=(b[0]*nx+b[1]*ny-threshold)*sign
                if da <= 0: result.append(a)
                if (da<0)!=(db<0):
                    f=da/(da-db)
                    result.append((a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f))
            halves.append(result)
        if min(map(area,halves)) < 0.000025: continue
        polys[index:index+1]=halves
    return polys


def laminated_material(ctx, filename):
    """Printed-image laminate with a Fresnel/specular dielectric surface."""
    m=ctx['image_mat'](filename)
    m.name='GLASS_IMAGE • '+filename
    nt=m.node_tree
    tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.label='图像夹层 + 真实介电反光'
    nt.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
    nt.links.new(tx.outputs['Color'],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=.57
    bs.inputs['Metallic'].default_value=0
    bs.inputs['Roughness'].default_value=.19
    bs.inputs['IOR'].default_value=1.47
    bs.inputs['Specular IOR Level'].default_value=.58
    bs.inputs['Coat Weight'].default_value=.62
    bs.inputs['Coat Roughness'].default_value=.075
    bs.inputs['Transmission Weight'].default_value=.06
    nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
    m['construction']='Image-bearing glass laminate, geometric thickness; Fresnel coat IOR 1.47'
    return m


def glass_edge(ctx):
    mat=ctx['material']('GLASS • 清透断面',(.48,.49,.49),0,.08)
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Transmission Weight'].default_value=.95
    bs.inputs['IOR'].default_value=1.47
    bs.inputs['Coat Weight'].default_value=.45
    return mat


def prism(ctx,name,poly,width,mat,edge,parent,thickness=.024):
    cx=sum(u for u,v in poly)/len(poly);cz=sum(v for u,v in poly)/len(poly)
    n=len(poly);h=width*9/16
    verts=[((u-cx)*width,y,(v-cz)*h) for y in [-thickness/2,thickness/2] for u,v in poly]
    # Camera initially looks along +Y. Opposite winding makes each skin outward.
    faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    faces += [(j+n,(j+1)%n+n,(j+1)%n,j) for j in range(n)]
    o=ctx['mesh'](name,verts,faces,mat,parent,poly+poly)
    o.data.materials.append(edge)
    for face in o.data.polygons:
        if face.index>1:face.material_index=1
    bevel=o.modifiers.new('玻璃切口微倒角','BEVEL');bevel.width=min(.004,thickness*.15);bevel.segments=2
    bevel.affect='EDGES'
    o.location=((cx-.5)*width,0,(cz-.5)*h)
    o['thickness_m']=thickness;o['uv_center']=[cx,cz]
    return o,cx,cz


def build_tunnel_fragments(ctx):
    R=random.Random(2026102204)
    C=ctx['C'];key=ctx['key'];visible=ctx['visible'];native=ctx['native_anim']
    ctx['collection']('02 • CG V2 / 三维玻璃图像碎片')
    edge=glass_edge(ctx);mats=[];groups=[];count=0
    for gi,(filename,encounter) in enumerate(C['cg_encounters']):
        g=ctx['empty']('CG_%02d • %s / 空间碎片簇'%(gi+1,filename),ctx['roll'])
        side=11.9<=encounter<=13.3
        y=10.5+C['tunnel']['speed']*(encounter-8.4)
        if encounter>12.8:y=C['tunnel']['speed']*(encounter-8.4)-11
        g.location=(R.uniform(-.35,.35),y,R.uniform(-.25,.25))
        if side:
            def interp(data,t):
                for (ta,va),(tb,vb) in zip(data,data[1:]):
                    if ta<=t<=tb:return va+(vb-va)*(t-ta)/(tb-ta)
                return data[-1][1]
            ar=math.radians(interp(C['tunnel']['roll_degrees'],encounter))
            az=math.radians(interp(C['tunnel']['yaw_degrees'],encounter))
            g.location=(-3.05*math.cos(ar),C['tunnel']['speed']*(encounter-8.4),-3.05*math.sin(ar))
            g.rotation_euler=(Matrix.Rotation(-ar,4,'Y')@Matrix.Rotation(az,4,'Z')).to_euler()
        mat=laminated_material(ctx,filename);mats.append(mat)
        polys=irregular_partition(144,2000+gi)
        width=1.80 if side else 4.85
        depths=[]
        for j,poly in enumerate(polys):
            area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))/2
            thick=R.uniform(.010,.022) if area>.002 else R.uniform(.006,.014)
            o,cx,cz=prism(ctx,'CG_%02d_SHARD_%03d'%(gi+1,j),poly,width,mat,edge,g,thick)
            origin=o.location.copy();depth=R.uniform(-.78,.84) if side else R.uniform(-2.8,2.8)
            # Large fragments stay readable; small pieces are much less ordered.
            spread=1.10 if area>.008 else 1.30
            if area<.002: spread=R.uniform(1.3,1.85)
            pos=Vector((origin.x*spread+R.uniform(-.11,.11),depth,origin.z*spread+R.uniform(-.10,.10)))
            # Disperse a third of the original partition as fine outlying chips.
            # They keep their source-image UV crop, not a generic white material.
            fine=j%3==0
            if fine:
                pos.x+=R.uniform(-1.4,1.4);pos.z+=R.uniform(-1.0,1.0)
                pos.y+=R.uniform(-3,3)
            angle=.23 if area>.012 else .55
            rot=Vector((R.uniform(-angle,angle),R.uniform(-angle,angle),R.uniform(-angle,angle)))
            speed=Vector((R.uniform(-.12,.12),R.uniform(-.35,.35),R.uniform(-.12,.12)))
            spin=Vector((R.uniform(-.35,.35),R.uniform(-.4,.4),R.uniform(-.3,.3)))
            start=max(8.4,encounter-(.55 if side else 2.6));end=min(15.16,encounter+(.55 if side else .70))
            for t in [start,encounter,end]:
                delta=t-encounter
                p=pos+speed*delta
                if not side and delta>.25:
                    # Later passage clears the centre; individual fragments do not
                    # remain a scaled flat card advancing through the camera.
                    p.x+=origin.x*(delta-.25)*.8;p.z+=origin.z*(delta-.25)*.8
                key(o,'location',t,p);key(o,'rotation_euler',t,rot+spin*delta)
            scale=.38 if fine else .91
            o.scale=(scale,scale,scale);visible(o,start,end);native(o,True)
            depths.append(depth);count+=1
        g['source']=filename;g['encounter_seconds']=encounter;g['fragment_count']=len(polys)
        g['depth_span_m']=max(depths)-min(depths);groups.append(g)

    ctx['collection']('06a • CG V2 / 微型图像碎屑')
    # Spatially distributed, image-bearing micro debris; no plain white triangles.
    for j in range(980):
        mat=mats[j%len(mats)];u=R.uniform(.05,.94);v=R.uniform(.05,.94)
        du=R.uniform(.003,.018);dv=R.uniform(.005,.024)
        poly=[(u,v),(u+du,v+dv*.15),(u+du*.68,v+dv),(u-du*.32,v+dv*.62)]
        o,cx,cz=prism(ctx,'CG_MICRO_%04d'%j,poly,5.65,mat,edge,ctx['roll'],R.uniform(.006,.016))
        pos=Vector((R.uniform(-3.35,3.35),R.uniform(-66,98),R.uniform(-3.35,3.35)))
        vel=Vector((R.uniform(-.08,.08),R.uniform(-.38,.30),R.uniform(-.10,.10)))
        spin=Vector((R.uniform(-1.5,1.5),R.uniform(-1.5,1.5),R.uniform(-1.5,1.5)))
        initial=Vector((R.random()*math.tau,R.random()*math.tau,R.random()*math.tau))
        for t in [8.4,11.9,15.7]:
            key(o,'location',t,pos+vel*(t-8.4));key(o,'rotation_euler',t,initial+spin*(t-8.4))
        visible(o,8.4,15.16);native(o,True)

    ctx['collection']('01b • CAMERA V2 / 独立惯性与振动')
    shake=ctx['empty']('CTRL_04 • 独立镜头抖动',ctx['yaw']);ctx['cam'].parent=shake
    shake['amplitude']='Low-frequency drift + short impulses; keyed, separate from yaw/roll'
    # Analytic, band limited shake is sampled to ordinary editable keys. Small
    # translations create actual parallax while preserving the central path.
    for frame in range(210,395):
        t=(frame-1)/ctx['FPS'];dt=t-8.4
        env=min(1,max(0,dt/.3))*min(1,max(0,(15.72-t)/.4))
        impulse=sum(math.exp(-((t-c)/.11)**2)*a for c,a in [(8.68,1.0),(10.25,.5),(11.60,.55),(14.18,.7)])
        amplitude=env*(1+impulse)
        loc=(amplitude*(.018*math.sin(dt*5.3)+.005*math.sin(dt*37.2)),amplitude*.007*math.sin(dt*8.1),amplitude*(.015*math.cos(dt*4.7)+.004*math.cos(dt*33.1)))
        rot=(amplitude*(.0018*math.sin(dt*7.1)+.0012*math.sin(dt*34)),amplitude*.002*math.sin(dt*5.2),amplitude*(.0024*math.sin(dt*4.1)+.001*math.cos(dt*29.3)))
        key(shake,'location',t,loc);key(shake,'rotation_euler',t,rot)
    native(shake,True)
    # Long strip lights provide finite reflections that travel across shard faces.
    ctx['collection']('01c • LIGHT V2 / 玻璃反射条形灯')
    for y in range(-64,111,10):
        for side in [-1,1]:
            o=ctx['light']('LIGHT • 玻璃窄条反射',(side*3.20,y,1.7),(1,.77,.69) if side<0 else (.69,.85,1),110,2.2,(0,y,0),ctx['roll'])
            o.data.shape='RECTANGLE';o.data.size=.30;o.data.size_y=3.2;visible(o,8.4,15.16)
    return {'tunnel_shard_count':count,'micro_shard_count':980,'shake':shake,'glass_materials':mats,'tunnel_groups':groups}
