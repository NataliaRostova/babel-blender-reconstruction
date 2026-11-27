"""V3 hero: continuous image tessellation, solid glass and airborne white motes.

Opening photography and curled petals intentionally reuse the reviewed V2 code.
Only the hero is rebuilt.  This is reference-guided keyed motion, not recovered
production data or an assertion of rigid-body fracture simulation.
"""
import math
import random

from rework_opening import build_opening, _animate_socket


def _area(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2


def hero_partition(seed=243026, count=248):
    """Unequal branching cuts, with shared jagged edges and no radial fan.

    Recursive cuts create T junctions rather than spokes meeting at one point.
    Refinement is concentrated toward the lower-right impact. Every shared
    boundary is split at the same T junctions and mapped by the same bounded
    deformation, so the pre-fracture image remains a complete tessellation.
    """
    rng=random.Random(seed)
    polys=[[(0.,0.),(1.,0.),(1.,1.),(0.,1.)]]
    attempts=0
    while len(polys)<count and attempts<count*100:
        attempts+=1
        weights=[]
        for p in polys:
            x=sum(a[0] for a in p)/len(p);y=sum(a[1] for a in p)/len(p)
            density=.035+4.0*math.exp(-(((x-.59)/.23)**2+((y-.43)/.27)**2))
            weights.append(abs(_area(p))**1.1*density)
        idx=rng.choices(range(len(polys)),weights)[0];p=polys[idx]
        angle=rng.uniform(0,math.tau)
        nx,ny=math.cos(angle),math.sin(angle)*.5625
        dots=[u*nx+v*ny for u,v in p]
        cut=min(dots)+(max(dots)-min(dots))*rng.uniform(.22,.78)
        halves=[]
        for sign in [-1,1]:
            part=[]
            for a,b in zip(p,p[1:]+p[:1]):
                da=(a[0]*nx+a[1]*ny-cut)*sign;db=(b[0]*nx+b[1]*ny-cut)*sign
                if da<=0:part.append(a)
                if (da<0)!=(db<0):
                    t=da/(da-db);part.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
            halves.append(part)
        if min(abs(_area(p)) for p in halves)<.000065:continue
        polys[idx:idx+1]=halves
    vertices=sorted(set((round(u,10),round(v,10)) for p in polys for u,v in p))
    edge_cache={}
    def warp(p):
        u,v=p;envelope=math.sin(math.pi*u)*math.sin(math.pi*v)
        # Continuous bounded displacement; no independent edge jitter or gaps.
        du=.0038*envelope*(math.sin(u*39+v*23)+.34*math.sin(v*83-u*19))
        dv=.0055*envelope*(math.sin(v*37-u*27)+.29*math.sin(u*71+v*21))
        return (round(u+du,12),round(v+dv,12))
    def shared(a,b):
        reverse=a>b;first,last=(b,a) if reverse else (a,b);key=(first,last)
        if key not in edge_cache:
            steps=max(1,math.ceil(math.dist(first,last)/.028))
            edge_cache[key]=[warp((first[0]+(last[0]-first[0])*i/steps,
                                   first[1]+(last[1]-first[1])*i/steps)) for i in range(steps+1)]
        return list(reversed(edge_cache[key])) if reverse else edge_cache[key]
    result=[]
    for p in polys:
        contour=[];p=[(round(u,10),round(v,10)) for u,v in p]
        for a,b in zip(p,p[1:]+p[:1]):
            dx,dy=b[0]-a[0],b[1]-a[1];l2=dx*dx+dy*dy
            if l2<1e-16:continue
            nodes=[(0.,a),(1.,b)]
            for q in vertices:
                t=((q[0]-a[0])*dx+(q[1]-a[1])*dy)/l2
                cross=abs(dx*(q[1]-a[1])-dy*(q[0]-a[0]))
                if 1e-8<t<1-1e-8 and cross<1e-8*math.sqrt(l2):nodes.append((t,q))
            nodes.sort()
            for (_,first),(_,last) in zip(nodes,nodes[1:]):contour.extend(shared(first,last)[:-1])
        clean=[]
        for q in contour:
            if not clean or math.dist(q,clean[-1])>1e-10:clean.append(q)
        if _area(clean)<0:clean.reverse()
        result.append(clean)
    return result


def _hero_text_source(ctx):
    import bpy
    scene=bpy.data.scenes.new('TITLE_3 • 主CG文字源 / 与玻璃共用UV')
    scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=16
    scene.render.resolution_x=2560;scene.render.resolution_y=1440
    scene.render.resolution_percentage=100;scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.view_settings.view_transform='Standard';scene.world=ctx['W']
    cd=bpy.data.cameras.new('HERO_TITLE_CAMERA');co=bpy.data.objects.new(cd.name,cd)
    scene.collection.objects.link(co);co.location=(0,0,10);cd.type='ORTHO';cd.ortho_scale=16;scene.camera=co
    ink=ctx['emission']('TEXT V3 • 主CG深灰',(.07,.065,.055));sources=[]
    for i,(body,u,v,size) in enumerate([('我们仍可同行，',.548,.475,.154),('在无尽花海中聆听',.560,.448,.136)]):
        cu=bpy.data.curves.new('HERO_TITLE_TEXT_%d • 编辑后重烘焙'%i,'FONT')
        cu.body=body;cu.font=ctx['FONT'];cu.size=size;cu.space_character=1.1
        ob=bpy.data.objects.new('HERO_TITLE_TEXT_%d'%i,cu);scene.collection.objects.link(ob)
        ob.location=((u-.5)*16,(v-.5)*9,0);cu.materials.append(ink);sources.append(ob)
    target=ctx['P']/'assets/titles-v3/hero-lines-v3.png';target.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(target);bpy.ops.render.render(write_still=True,scene=scene.name)
    im=bpy.data.images.load(str(target),check_existing=True);im['source_scene']=scene.name
    im['rebuild_note']='Render TITLE_3 and reload. Text and artwork share the exact moving shard UVs.'
    bpy.context.window.scene=ctx['S'];return im,sources


def _solid_shard(ctx,name,poly,width,front,edge,parent,thickness):
    """Closed mesh: image face, reverse image face and individual glass facets."""
    cx=sum(u for u,v in poly)/len(poly);cz=sum(v for u,v in poly)/len(poly);n=len(poly)
    # All front faces lie at Y=0 while intact, regardless of thickness variation.
    verts=[((u-cx)*width,y,(v-cz)*width*9/16) for y in [0,thickness] for u,v in poly]
    faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    faces.extend((i+n,(i+1)%n+n,(i+1)%n,i) for i in range(n))
    ob=ctx['mesh'](name,verts,faces,front,parent,poly+poly);ob.data.materials.append(edge)
    for face in ob.data.polygons:
        if face.index>1:face.material_index=1
    bevel=ob.modifiers.new('V3 • 微倒角反射面','BEVEL');bevel.width=0;bevel.segments=2
    bevel.affect='EDGES';bevel.material=1;bevel.use_clamp_overlap=True
    ob.location=((cx-.5)*width,0,(cz-.5)*width*9/16)
    ob['thickness_m']=thickness;ob['source_uv_centroid']=[cx,cz]
    ob['construction']='Closed front/back/rim mesh. Shared image UV. No independent crack-line overlay.'
    return ob,cx,cz,bevel


def _white_motes(ctx):
    import bpy
    from mathutils import Vector
    rng=random.Random(180026);ctx['collection']('03b • HERO V3 / 独立白色浮游微粒')
    root=ctx['empty']('CTRL • 主CG白色粒子层');root['source']='Procedural geometry and radial-opacity shader, not painted into the CG'
    mat=bpy.data.materials.new('HERO V3 • 柔边白色粒子');mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear();uv=nt.nodes.new('ShaderNodeTexCoord')
    distance=nt.nodes.new('ShaderNodeVectorMath');distance.operation='DISTANCE';distance.inputs[1].default_value=(.5,.5,0)
    nt.links.new(uv.outputs['UV'],distance.inputs[0]);ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.07;ramp.color_ramp.elements[0].color=(1,1,1,1)
    ramp.color_ramp.elements[1].position=.49;ramp.color_ramp.elements[1].color=(0,0,0,1)
    ramp.color_ramp.interpolation='EASE';nt.links.new(distance.outputs['Value'],ramp.inputs[0])
    emit=nt.nodes.new('ShaderNodeEmission');emit.inputs[0].default_value=(.85,.89,1,1);emit.inputs[1].default_value=1.5
    transparent=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(ramp.outputs['Color'],mix.inputs[0]);nt.links.new(transparent.outputs[0],mix.inputs[1]);nt.links.new(emit.outputs[0],mix.inputs[2])
    out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(mix.outputs[0],out.inputs['Surface']);mat.surface_render_method='DITHERED'
    for i in range(216):
        depth=rng.uniform(2.8,10.4);x=rng.uniform(-.54,.54)*depth*.72;z=rng.uniform(-.31,.31)*depth*.72
        # A few soft foreground motes; the majority stay sub-petal sized.
        radius=rng.uniform(.003,.010)*(1.4 if i%17==0 else 1)
        ratio=rng.uniform(.48,1.0)
        ob=ctx['mesh']('HERO_V3_MOTE_%03d'%i,[(-radius,0,-radius*ratio),(radius,0,-radius*ratio),(radius,0,radius*ratio),(-radius,0,radius*ratio)],[(0,1,2,3)],mat,root,[(0,0),(1,0),(1,1),(0,1)])
        drift=Vector((rng.uniform(-.10,.15),rng.uniform(-.35,-.08),rng.uniform(.04,.15)));base=Vector((x,depth,z))
        phase=rng.random()*math.tau
        for t in [5.15,5.5,6.1,6.8,7.5,8.1,8.65,9.0]:
            dt=t-5.15;p=base+drift*dt;p.x+=.035*math.sin(dt*1.8+phase)
            ctx['key'](ob,'location',t,p);ctx['key'](ob,'rotation_euler',t,(0,phase+dt*.35,0))
            envelope=min(1,max(0,(t-5.15)/.35))*min(1,max(0,(8.85-t)/.65))
            s=envelope*(.8+.2*math.sin(phase+dt*1.4));ctx['key'](ob,'scale',t,(s,s,s))
        ctx['visible'](ob,5.14,19.84);ctx['native_anim'](ob,True)
    return root


def build_hero(ctx):
    import bpy
    from mathutils import Vector
    rng=random.Random(24326303);key,frame,native=ctx['key'],ctx['F'],ctx['native_anim']
    ctx['collection']('03 • HERO V3 / 不规则实体玻璃与连续破碎')
    hero=ctx['empty']('CTRL • 主CG整体构图')
    for t,scale,tilt,z in [(4.8,1,.069,-.1),(5.4,1.015,.069,-.12),(7.2,1.108,.029,-.27),(8.4,1.12,.025,-.27)]:
        key(hero,'scale',t,(scale,)*3);key(hero,'rotation_euler',t,(0,tilt,0));key(hero,'location',t,(0,11,z))
    native(hero)
    hero['topology']='248 uneven branched cells, dense at lower-right impact and larger outside; shared kinked edges'
    hero['motion']='Depth travel and independent tumbling. Lower-right impact controls crack arrival only, never a radial velocity field.'
    cam=ctx['camera']('CAM • Hero',50);cam.data.dof.use_dof=True;cam.data.dof.focus_distance=11;cam.data.dof.aperture_fstop=3.2
    text_image,text_sources=_hero_text_source(ctx)
    mat=ctx['image_mat']('2-1000048981.jpg');mat.name='HERO V3 • 图像玻璃夹层'
    nt=mat.node_tree;picture=next(n for n in nt.nodes if n.type=='TEX_IMAGE');out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    title=nt.nodes.new('ShaderNodeTexImage');title.name='EDITABLE_TITLE_SOURCE • TITLE_3';title.image=text_image
    factor=nt.nodes.new('ShaderNodeMath');factor.operation='MULTIPLY';nt.links.new(title.outputs['Alpha'],factor.inputs[0])
    _animate_socket(factor.inputs[1],[(0,0),(5.35,0),(5.65,1),(19.84,1)],frame)
    mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(factor.outputs[0],mix.inputs[0]);nt.links.new(picture.outputs['Color'],mix.inputs[1]);nt.links.new(title.outputs['Color'],mix.inputs[2])
    bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.name='GLASS • 图像底层与角度相关反射'
    nt.links.new(mix.outputs[0],bs.inputs['Base Color']);nt.links.new(mix.outputs[0],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=.62;bs.inputs['Roughness'].default_value=.115;bs.inputs['IOR'].default_value=1.49
    bs.inputs['Specular IOR Level'].default_value=.68;bs.inputs['Coat Weight'].default_value=1;bs.inputs['Coat Roughness'].default_value=.045
    _animate_socket(bs.inputs['Emission Strength'],[(0,.95),(7.30,.95),(8.35,.62),(19.84,.62)],frame)
    _animate_socket(bs.inputs['Specular IOR Level'],[(0,0),(7.28,0),(7.9,.5),(8.4,.68)],frame)
    _animate_socket(bs.inputs['Coat Weight'],[(0,0),(7.28,0),(8.0,.65),(8.4,1)],frame)
    nt.links.new(bs.outputs[0],out.inputs['Surface'])
    glass=ctx['material']('HERO V3 • 可见玻璃断面',(.60,.70,.72),0,.065)
    edge=glass.node_tree.nodes.get('Principled BSDF');edge.inputs['Transmission Weight'].default_value=.82;edge.inputs['IOR'].default_value=1.49
    edge.inputs['Coat Weight'].default_value=1;edge.inputs['Coat Roughness'].default_value=.035
    crackmat=glass;cracklight=glass # Compatibility names; no drawn fracture curves.
    cells=hero_partition();manifest=[]
    for i,poly in enumerate(cells):
        thick=rng.uniform(.034,.067)
        ob,cx,cz,bevel=_solid_shard(ctx,'HERO_V3_SHARD_%03d'%i,poly,8.7,mat,glass,hero,thick)
        origin=ob.location.copy();radius=math.hypot(cx-.58,(cz-.435)*.5625)
        onset=7.32+radius*.82+rng.uniform(-.035,.065);onset=min(onset,8.02)
        for t,width in [(0,0),(onset-.04,0),(onset+.07,rng.uniform(.003,.0055))]:
            bevel.width=width;bevel.keyframe_insert('width',frame=frame(t))
        # Uneven lift and shallow tilt expose real rims before the pieces fly.
        offset=Vector((rng.uniform(-.004,.004),rng.uniform(-.12,.04),rng.uniform(-.004,.004)))
        tilt=Vector((rng.uniform(-.027,.027),rng.uniform(-.018,.018),rng.uniform(-.027,.027)))
        key(ob,'location',onset-.04,origin);key(ob,'rotation_euler',onset-.04,(0,0,0))
        key(ob,'location',onset+.12,origin+offset);key(ob,'rotation_euler',onset+.12,tilt)
        key(ob,'location',8.28,origin+offset);key(ob,'rotation_euler',8.28,tilt)
        # Distribute depth without tying lateral velocities to the impact point.
        release=8.32+rng.uniform(-.015,.09)
        approach=rng.uniform(4.8,8.0);drift=Vector((rng.uniform(-.95,.95),-approach,rng.uniform(-.65,.65)))
        tumble=Vector((rng.uniform(-.90,.90),rng.uniform(-.75,.75),rng.uniform(-.90,.90)))
        key(ob,'location',release,origin+offset);key(ob,'rotation_euler',release,tilt)
        key(ob,'location',8.78,origin+offset+drift);key(ob,'rotation_euler',8.78,tilt+tumble)
        # Continue past the camera, then clear its future rearward view naturally.
        key(ob,'location',9.42,origin+offset+Vector((drift.x*1.7,-16.5-rng.uniform(0,4),drift.z*1.7)))
        key(ob,'rotation_euler',9.42,tilt+tumble*2.0)
        clear_x=(1 if rng.random()>.5 else -1)*rng.uniform(8,14)
        clear_z=(1 if rng.random()>.5 else -1)*rng.uniform(6,10)
        key(ob,'location',10.45,(origin.x+clear_x,-33,origin.z+clear_z));key(ob,'rotation_euler',10.45,tilt+tumble*3.1)
        key(ob,'location',19.84,(origin.x+clear_x*3,-180,origin.z+clear_z*3));key(ob,'rotation_euler',19.84,tilt+tumble*8)
        ctx['visible'](ob,4.8,19.84);native(ob)
        ob['crack_start_seconds']=onset;ob['lateral_motion_independent_of_impact']=True
        manifest.append({'name':ob.name,'uv_centroid':[cx,cz],'thickness':thick,'onset':onset})
    ctx['collection']('03a • HERO V3 / 实际玻璃反射灯')
    for name,loc,power,size,target in [
        ('宽柔主光',(-2,1,5),580,7,(0,10,0)),
        ('细长左反射',(-4,5,3),850,4,(0,8,0)),
        ('右侧反射',(4,5,1),650,3,(0,8,0)),
        ('近景玻璃扫光',(0,-1,4),440,5,(0,5,0))]:
        lamp=ctx['light']('HERO V3 • '+name,loc,(.92,.95,1),power,size,target)
        if '反射' in name:lamp.data.shape='RECTANGLE';lamp.data.size=.28;lamp.data.size_y=size
        # Continuous energy envelope avoids an abrupt tunnel lighting cut.
        for t,energy in [(0,0),(5.1,power*.015),(7.3,power*.015),(7.9,power*.015),(8.28,power*.020),(8.4,power*.15),(9.1,power*.12),(10.3,0),(19.84,0)]:
            lamp.data.energy=energy;lamp.data.keyframe_insert('energy',frame=frame(t))
        ctx['visible'](lamp,4.8,19.84)
    mote_root=_white_motes(ctx)
    ctx['S']['hero_v3_revision']='Solid closed shards, shared irregular topology, continuous non-radial release, independent white airborne motes'
    return {'hero_cam':cam,'hero':hero,'hero_mat':mat,'crackmat':crackmat,'cracklight':cracklight,
            'hero_text':text_sources[0],'hero_text2':text_sources[1],
            'hero_partition_count':len(cells),'hero_v3_mote_count':216,'hero_v3_mote_root':mote_root,
            'hero_v3_manifest':manifest}
