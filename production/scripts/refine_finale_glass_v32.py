"""V3.2: persistent physical gaps, non-coplanar seating and grazing rim light.

The pre-assembly baseline is held through 14.65 s. No painted crack overlay.
"""
import math
import random


def curves(owner):
    ad=owner.animation_data
    if not ad or not ad.action:return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for slot in ad.action.slots if strip.channelbag(slot)
            for fc in strip.channelbag(slot).fcurves]


def smooth(owner):
    for fc in curves(owner):
        for p in fc.keyframe_points:
            if 'delta_' in fc.data_path or fc.data_path in ['scale','energy','value']:
                p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'


def socket_anim(socket, targets):
    for t,value in targets:
        socket.default_value=value;socket.keyframe_insert('default_value',frame=1+25*t)
    path=socket.path_from_id('default_value')
    for fc in curves(socket.id_data):
        if fc.data_path==path:
            for p in fc.keyframe_points:
                p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'


def apply(scene):
    import bpy
    from mathutils import Vector
    if scene.get('finale_glass_v32'):return {'already_applied':True}
    rng=random.Random(32026);stats=[]
    # Blender may reset old FREE handles while allocating new keyed channels
    # on the same action. Retain the original motion curves exactly.
    old_motion=[]
    for ob in scene.objects:
        if not ob.name.startswith(('FINALE_V3_SHARD_','CG_MICRO_')):continue
        for fc in curves(ob):
            if fc.data_path in ['location','rotation_euler']:
                old_motion.append((fc,[(p.handle_left_type,p.handle_right_type,tuple(p.handle_left),tuple(p.handle_right)) for p in fc.keyframe_points]))
    for o in scene.objects:
        if not o.name.startswith('FINALE_V3_SHARD_'):continue
        original=tuple(o.scale)
        final=rng.uniform(.984,.991)
        for t,s in [(0,original[0]),(15.15,original[0]),(15.62,final),(19.84,final)]:
            o.scale=(s,s,s);o.keyframe_insert('scale',frame=1+25*t)
        # Keep a small amount of non-coplanarity after seating. This makes
        # side faces and highlights read as solid glass, not lines on a photo.
        tilt=(math.radians(rng.uniform(-.70,.70)),math.radians(rng.uniform(-.055,.055)),math.radians(rng.uniform(-.70,.70)))
        depth=rng.uniform(-.010,.010)
        for t,w in [(0,0),(15.15,0),(15.62,1),(16.1,.82),(19.84,.82)]:
            o.delta_rotation_euler=tuple(a*w for a in tilt);o.keyframe_insert('delta_rotation_euler',frame=1+25*t)
            o.delta_location=(0,depth*w,0);o.keyframe_insert('delta_location',frame=1+25*t)
        smooth(o)
        assert o.data.shape_keys is None
        basis=o.shape_key_add(name='Basis • V3.1 before assembly')
        facet=o.shape_key_add(name='V3.2 • wider optical chamfer')
        n=len(o.data.vertices)//4
        for i in range(n):
            p=facet.data[i].co;r=math.hypot(p.x,p.z)
            factor=max(.94,1-.007/max(r,1e-6))
            p.x*=factor;p.z*=factor
        for t,value in [(0,0),(15.15,0),(15.62,1),(19.84,1)]:
            facet.value=value;facet.keyframe_insert('value',frame=1+25*t)
        for fc in curves(o.data.shape_keys):
            for p in fc.keyframe_points:
                p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
        stats.append({'name':o.name,'final_scale':final,'residual_tilt_degrees':[math.degrees(a)*.82 for a in tilt],'residual_depth_m':depth*.82})
    # Actual dielectric bevel bands receive the reflection. The picture face
    # retains a weaker coat to avoid large area-light silhouettes across art.
    front=bpy.data.materials['FINALE V3 • 图像夹层 / 介电清漆与动态反射'].node_tree.nodes.get('Principled BSDF')
    for name,end in [('Specular IOR Level',.22),('Coat Weight',.38)]:
        start=float(front.inputs[name].default_value)
        socket_anim(front.inputs[name],[(0,start),(15.15,start),(15.72,end),(19.84,end)])
    rim=bpy.data.materials['FINALE V3 • 切口斜面 / 光学棱边'].node_tree.nodes.get('Principled BSDF')
    for name,end in [('Transmission Weight',.24),('Roughness',.022),('Specular IOR Level',.65)]:
        start=float(rim.inputs[name].default_value)
        socket_anim(rim.inputs[name],[(0,start),(15.15,start),(15.62,end),(19.84,end)])
    root=bpy.data.objects['CTRL • 片尾玻璃在隧道中的连续轨迹']
    col=bpy.data.collections.new('07c • FINALE V3.2 / 侧向断面扫光');scene.collection.children.link(col)
    lamps=[]
    for label,loc,power,size,sy,color in [
        ('左上断面',(-5.7,-.85,4.5),700,5,1.1,(1,.94,.86)),
        ('右侧断面',(6.4,-1.0,1.4),600,4.5,.9,(.84,.93,1)),
        ('下缘断面',(-.6,-1.1,-5.5),450,5,.8,(.93,.97,1)),
    ]:
        d=bpy.data.lights.new('FINALE V3.2 • '+label,'AREA');d.shape='RECTANGLE';d.size=size;d.size_y=sy;d.color=color
        d.use_shadow=True;d.diffuse_factor=.05;d.specular_factor=1
        ob=bpy.data.objects.new(d.name,d);col.objects.link(ob);ob.parent=root;ob.location=loc
        ob.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        for t,w in [(0,0),(15.15,0),(15.50,.6),(15.75,1),(16.2,.7),(17.2,.45),(19.84,.45)]:
            d.energy=power*w;d.keyframe_insert('energy',frame=1+25*t)
        smooth(d);lamps.append(ob.name)
    # Small tunnel fragments crossing the lens after assembly used to grow
    # into black foreground shapes. Guide them around the image's near field,
    # retaining all geometry and original forward movement instead of hiding.
    clearance=[]
    for ob in scene.objects:
        if not ob.name.startswith('CG_MICRO_'):continue
        x,z=ob.location.x,ob.location.z;r=math.hypot(x,z)
        if r>=4.3:continue
        a=math.atan2(z,x) if r>.001 else .613
        offset=(math.cos(a)*(4.3-r),0,math.sin(a)*(4.3-r))
        for t,w in [(0,0),(15.15,0),(15.85,1),(19.84,1)]:
            ob.delta_location=tuple(v*w for v in offset);ob.keyframe_insert('delta_location',frame=1+25*t)
        smooth(ob);clearance.append(ob.name)
    for fc,points in old_motion:
        assert len(points)==len(fc.keyframe_points)
        for p,(left,right,lh,rh) in zip(fc.keyframe_points,points):
            p.handle_left_type=left;p.handle_right_type=right;p.handle_left=lh;p.handle_right=rh
    scene['finale_glass_v32']='Real gaps, small residual tilt/depth, wider animated bevels and grazing reflection. Same persistent fragments and actual hole.'
    return {'shards':len(stats),'final_scale_range':[min(x['final_scale'] for x in stats),max(x['final_scale'] for x in stats)],
            'added_lights':lamps,'earliest_change_seconds':15.15,'unchanged_before_seconds':14.65,
            'maximum_residual_tilt_deg':.574,'maximum_residual_depth_m':.0082,
            'chamfer_additional_radial_inset_m':.007,
            'late_micro_shard_clearance':{'objects':len(clearance),'radius_m':4.3,'interval_seconds':[15.15,15.85],
                'diagnosed_intruder':'CG_MICRO_1167','method':'Continuous transverse displacement; original translation and visibility preserved.'},'fragments':stats}


if __name__=='__main__':
    import bpy,json,sys,argparse
    from pathlib import Path
    P=Path(__file__).resolve().parents[1]
    scene=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'));bpy.context.window.scene=scene
    ap=argparse.ArgumentParser();ap.add_argument('--folder',default='v32-glass-r1');ap.add_argument('--frames',nargs='+',type=int,default=[476,483,490,550]);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    report=apply(scene);scene.frame_set(409)
    out=P/'qa'/args.folder;out.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'candidate.blend'))
    scene.render.resolution_percentage=50;scene.eevee.taa_render_samples=32;scene.render.use_sequencer=False
    for n in args.frames:
        scene.frame_set((5*n+3)//6+1);scene.render.filepath=str(out/f'{n:04d}.png');bpy.ops.render.render(write_still=True)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
