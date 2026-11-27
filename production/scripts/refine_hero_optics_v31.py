"""V3.1 physical rim lighting; preserves V3 topology and non-radial movement.

Apply to the saved V3 baseline, then save under a new file name. No reference
frames are added to materials and no independent line overlays are created.
"""
import math


def _curves(owner):
    ad=owner.animation_data
    if not ad or not ad.action:return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for slot in ad.action.slots if strip.channelbag(slot)
            for fc in strip.channelbag(slot).fcurves]


def socket_keys(socket,keys):
    tree=socket.id_data;path=socket.path_from_id('default_value')
    for fc in _curves(tree):
        if fc.data_path==path:fc.keyframe_points.clear()
    for t,value in keys:
        socket.default_value=value;socket.keyframe_insert('default_value',frame=1+t*25)
    for fc in _curves(tree):
        if fc.data_path==path:
            for kp in fc.keyframe_points:
                kp.interpolation='BEZIER';kp.handle_left_type=kp.handle_right_type='AUTO_CLAMPED'


def apply(scene):
    import bpy
    from mathutils import Vector
    if scene.get('hero_optics_v31'):return {'already_applied':True}
    front=bpy.data.materials['HERO V3 • 图像玻璃夹层']
    bs=front.node_tree.nodes['GLASS • 图像底层与角度相关反射']
    # V3 lost illustration luminance before release, hiding reflected fracture
    # facets. Keep it readable, then hand brightness over to the physical lights.
    socket_keys(bs.inputs['Emission Strength'],[(0,.95),(7.30,.95),(8.30,.90),(8.68,.62),(19.84,.62)])
    socket_keys(bs.inputs['Specular IOR Level'],[(0,0),(7.28,0),(7.9,.12),(8.32,.15),(8.40,.18),(8.56,.68)])
    socket_keys(bs.inputs['Coat Weight'],[(0,0),(7.28,0),(8.0,.12),(8.32,.15),(8.40,.20),(8.56,1)])
    edge=bpy.data.materials['HERO V3 • 可见玻璃断面'].node_tree.nodes.get('Principled BSDF')
    edge.inputs['Base Color'].default_value=(.70,.81,.87,1)
    edge.inputs['Roughness'].default_value=.035
    edge.inputs['Transmission Weight'].default_value=.48
    edge.inputs['IOR'].default_value=1.52
    edge.inputs['Coat Roughness'].default_value=.022
    changed=0
    remapped_vertices=0
    def displacement(u,v):
        e=math.sin(math.pi*u)*math.sin(math.pi*v)
        return (.0038*e*(math.sin(u*39+v*23)+.34*math.sin(v*83-u*19)),
                .0055*e*(math.sin(v*37-u*27)+.29*math.sin(u*71+v*21)))
    def sharper_uv(u,v):
        # Invert the deterministic shared warp, then reduce its amplitude. Each
        # common endpoint receives the same mapping, so paired seams still fit.
        a,b=u,v
        for _ in range(18):
            du,dv=displacement(a,b);a,b=u-du,v-dv
        return (a+(u-a)/3,b+(v-b)/3)
    for ob in scene.objects:
        if not ob.name.startswith('HERO_V3_SHARD_'):continue
        uv=ob.data.uv_layers.active
        target={}
        for loop in ob.data.loops:
            source=uv.data[loop.index].uv
            target[loop.vertex_index]=sharper_uv(float(source.x),float(source.y))
        cx,cz=ob['source_uv_centroid']
        for idx,(u,v) in target.items():
            ob.data.vertices[idx].co.x=(u-cx)*8.7
            ob.data.vertices[idx].co.z=(v-cz)*8.7*9/16
            remapped_vertices+=1
        for loop in ob.data.loops:uv.data[loop.index].uv=target[loop.vertex_index]
        ob.data.update()
        for fc in _curves(ob):
            if fc.data_path.startswith('modifiers[') and fc.data_path.endswith('.width'):
                for p in fc.keyframe_points:
                    p.co.y*=2.0;p.handle_left.y*=2.0;p.handle_right.y*=2.0
                changed+=1
    col=bpy.data.collections.new('03c • HERO V3.1 / 断面掠射反光')
    scene.collection.children.link(col)
    lamps=[]
    for name,loc,target,colour,power,size,size_y in [
        ('暖色左断面',(-6.1,9.5,2.4),(0,11,0),(1,.79,.62),280,.22,6.2),
        ('冷色右断面',(6.0,10.0,1.2),(0,11,0),(.66,.84,1),210,.18,5.5),
        ('上缘薄反射',(.6,10.0,5.0),(0,11,0),(1,.91,.81),180,6.5,.18),
    ]:
        d=bpy.data.lights.new('HERO V3.1 • '+name,'AREA');d.shape='RECTANGLE';d.size=size;d.size_y=size_y;d.color=colour
        ob=bpy.data.objects.new(d.name,d);col.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        for t,factor in [(0,0),(7.28,0),(7.60,.55),(7.92,1),(8.27,1),(8.52,.3),(8.76,0),(19.84,0)]:
            d.energy=power*factor;d.keyframe_insert('energy',frame=1+25*t)
        for fc in _curves(d):
            for p in fc.keyframe_points:p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
        lamps.append(ob.name)
    scene['hero_optics_v31']='Grazing area-light reflection on real bevels; preserved fracture topology and motion'
    return {'bevel_width_curves':changed,'new_area_lights':lamps,'connectivity_changed':False,'motion_changed':False,
            'shared_contour_warp_amplitude':'one third of V3, less rounded fracture edges','remapped_vertices':remapped_vertices,
            'light_active_seconds':[7.28,8.76],'front_luminance_changed_seconds':[7.30,8.68]}


if __name__=='__main__':
    import bpy,json,sys
    from pathlib import Path
    P=Path(__file__).resolve().parents[1]
    s=next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'))
    report=apply(s);s.frame_set(203)
    bpy.ops.wm.save_as_mainfile(filepath=str(P/'qa/v31-hero-candidate.blend'))
    (P/'qa/v31-hero-refinement.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
