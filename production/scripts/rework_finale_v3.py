"""V3 finale: the last existing tunnel cluster approaches and assembles in place.

Same tunnel camera, continuous world-space motion, persistent glass objects and
shared image/overlay partitions. Artist-keyed motion, not a rigid-body simulation.
The V2 traced fracture paths and repaired artwork are preserved as source data.
"""
import math
import random

from rework_finale import FRACTURE_PATHS, fracture_cells, geometry_report, _area


def jagged_cells():
    """Add small matching fracture kinks without opening mismatched UV borders.

    First split every edge at existing T junctions. A canonical edge then gets
    exactly the same micro-kink in either winding, so neighbouring shards still
    reconstruct the image. Outer rectangle and narrative hole remain unchanged.
    """
    data = fracture_cells()
    points = list({(round(x, 6), round(y, 6))
                   for item in data for x, y in item['polygon']})
    hole_edges = {tuple(sorted((tuple(a[0]), tuple(b[0]))))
                  for a, b in zip(FRACTURE_PATHS, FRACTURE_PATHS[1:]+FRACTURE_PATHS[:1])}
    cache = {}
    for item in data:
        result = []
        poly = item['polygon']
        for a, b in zip(poly, poly[1:]+poly[:1]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length2 = dx*dx+dy*dy
            stops = [(0., a), (1., b)]
            if length2 > 1e-8:
                for p in points:
                    t = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length2
                    if 1e-6 < t < 1-1e-6 and abs((p[0]-a[0])*dy-(p[1]-a[1])*dx) < 1e-3:
                        stops.append((t, p))
            stops.sort(key=lambda v: v[0])
            for (_, aa), (_, bb) in zip(stops, stops[1:]):
                aa = (round(aa[0], 6), round(aa[1], 6))
                bb = (round(bb[0], 6), round(bb[1], 6))
                if math.dist(aa, bb) < .0001:
                    continue
                identity = tuple(sorted((aa, bb)))
                if identity not in cache:
                    lo, hi = identity
                    length = math.dist(lo, hi)
                    outer = ((lo[0] == hi[0] and lo[0] in (0, 1920)) or
                             (lo[1] == hi[1] and lo[1] in (0, 1080)))
                    if length < 22 or outer or identity in hole_edges:
                        cache[identity] = [lo, hi]
                    else:
                        # Integer seed is stable across Python/Blender launches.
                        seed = int(sum(v*(k+7)*100 for k, v in enumerate(lo+hi)))
                        rng = random.Random(seed)
                        t = rng.uniform(.35, .65)
                        amplitude = rng.uniform(.35, 1.05)*min(1, length/60)
                        sign = rng.choice((-1, 1))
                        mid = (lo[0]+(hi[0]-lo[0])*t-(hi[1]-lo[1])*amplitude*sign/length,
                               lo[1]+(hi[1]-lo[1])*t+(hi[0]-lo[0])*amplitude*sign/length)
                        cache[identity] = [lo, mid, hi]
                chain = cache[identity]
                if aa != identity[0]:
                    chain = list(reversed(chain))
                result.extend(chain[:-1])
        item['polygon'] = result
    return data


def _clip_convex(subject, clip):
    """Intersection in UV space, used to bind the preserved overlays to shards."""
    sign = 1 if _area(clip) > 0 else -1
    result = subject
    for c, d in zip(clip, clip[1:]+clip[:1]):
        incoming, result = result, []
        if not incoming:
            break
        def side(p):
            return sign*((d[0]-c[0])*(p[1]-c[1])-(d[1]-c[1])*(p[0]-c[0]))
        for a, b in zip(incoming, incoming[1:]+incoming[:1]):
            da, db = side(a), side(b)
            if da >= -1e-10:
                result.append(a)
            if (da > 0) != (db > 0) and abs(da-db) > 1e-15:
                t = da/(da-db)
                result.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return result


def build_finale(ctx):
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    P, S, F = ctx['P'], ctx['S'], ctx['F']
    collection, mesh, empty = ctx['collection'], ctx['mesh'], ctx['empty']
    key, native_anim = ctx['key'], ctx['native_anim']
    emission, light = ctx['emission'], ctx['light']
    image_mat, cube = ctx['image_mat'], ctx['cube']
    boxes_mesh, text_obj = ctx['boxes_mesh'], ctx['text_obj']
    rng = random.Random(205103)
    collection('07 • FINALE V3 / 隧道末端同源玻璃连续拼合')
    final_cam = ctx['cam']
    final_root = empty('CTRL • 片尾玻璃在隧道中的连续轨迹')
    final_root.rotation_euler = (0, 0, math.pi)
    final_root.scale=(.70,)*3
    # Fixed-position camera now looks -Y. The same last cluster moves +Y toward
    # it, decelerates, and fills the frame at 32 mm / 7.68 m, with no camera cut.
    for t, y in [(0, -160), (8.4, -160), (12.8, -63), (13.6, -44),
                 (14.2, -32), (14.8, -17), (15.07, -11.7), (15.20, -9.9),
                 (15.40, -8.0), (15.55, -7.68), (16.0, -7.68), (19.84, -7.74)]:
        key(final_root, 'location', t, (0, y*.70, 0))
    native_anim(final_root)
    final_root['fracture_design'] = 'All persistent partitions, including source overlays, already exist in the last tunnel cluster; no spawn or camera switch.'
    final_root['hole_story_constraint'] = 'User: the missing opening on the large white-haired female marks her death. Actual missing geometry retained.'
    final_root['source_coordinate_system'] = '1920x1080 top-left pixels; UV uses bottom-left origin.'
    final_root['motion_method'] = 'Artist-keyed continuous world transforms; not recovered original camera data or rigid-body dynamics.'

    candidates = [P/'assets/finale/background-repaired-v2-2x.png',
                  P/'assets/finale/background-repaired-v2.png',
                  P/'assets/finale/background-inpaint-v1.png']
    artwork = next(p for p in candidates if p.exists())
    image = bpy.data.images.load(str(artwork), check_existing=True)
    front = bpy.data.materials.new('FINALE V3 • 图像夹层 / 介电清漆与动态反射')
    front.use_nodes = True
    nt = front.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = image
    tex.name = 'REPLACE_IMAGE • 修复白发原图坐标'; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Metallic'].default_value = 0
    bsdf.inputs['Roughness'].default_value = .075
    bsdf.inputs['IOR'].default_value = 1.5
    bsdf.inputs['Specular IOR Level'].default_value = .5
    bsdf.inputs['Coat Weight'].default_value = 1
    bsdf.inputs['Coat Roughness'].default_value = .035
    bsdf.inputs['Coat IOR'].default_value = 1.5
    bsdf.inputs['Transmission Weight'].default_value = .035
    for t, strength in [(0, .40), (15.05, .40), (15.43, .49), (15.76, .76), (16.10, .92), (19.84, .92)]:
        bsdf.inputs['Emission Strength'].default_value = strength
        bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=F(t))
    front['construction'] = 'Image-bearing laminate beneath dielectric clear coat. Actual faceted closed side walls; no painted rim glints.'

    edge_mat = bpy.data.materials.new('FINALE V3 • 透明玻璃断面 / IOR 1.50')
    edge_mat.use_nodes = True
    eb = edge_mat.node_tree.nodes.get('Principled BSDF')
    eb.inputs['Base Color'].default_value = (.82, .90, .94, 1)
    eb.inputs['Roughness'].default_value = .055
    eb.inputs['IOR'].default_value = 1.50
    eb.inputs['Transmission Weight'].default_value = .80
    eb.inputs['Coat Weight'].default_value = 1
    eb.inputs['Coat Roughness'].default_value = .028
    rim_mat = edge_mat.copy(); rim_mat.name = 'FINALE V3 • 切口斜面 / 光学棱边'
    rb = rim_mat.node_tree.nodes.get('Principled BSDF')
    rb.inputs['Transmission Weight'].default_value = .45
    rb.inputs['Roughness'].default_value = .035

    def alpha_reveal(mat, keys):
        """Only atmosphere/typography fades; physical assembling shards persist."""
        nt = mat.node_tree
        output = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        source = output.inputs['Surface'].links[0].from_socket
        transparent = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(transparent.outputs[0], mix.inputs[1]); nt.links.new(source, mix.inputs[2])
        nt.links.new(mix.outputs[0], output.inputs['Surface'])
        for t, value in keys:
            mix.inputs[0].default_value = value
            mix.inputs[0].keyframe_insert('default_value', frame=F(t))
        mat.surface_render_method = 'DITHERED'

    # The tunnel remains in gaps during the approach. A distant atmosphere
    # softly brightens only after plates cover most of the frame, never at a cut.
    back = emission('FINALE V3 • 拼合后方柔亮空气', (.91, .93, .95), 1.05)
    alpha_reveal(back, [(0, 0), (15.40, 0), (15.53, .35), (15.72, 1), (19.84, 1)])
    bg = mesh('FINALE V3 • 远处空气背景 / 保留早期隧道间隙',
              [(-20, 5, -12), (20, 5, -12), (20, 5, 12), (-20, 5, 12)],
              [(0, 1, 2, 3)], back, final_root)
    bg['purpose'] = 'Late atmospheric brightness only; actual central opening remains missing glass.'

    width, height = 8.64, 4.86
    data = jagged_cells()
    shards = []
    for j, info in enumerate(data):
        poly = info['polygon']
        uv = [(x/1920, 1-y/1080) for x, y in poly]
        cx = sum(u for u, v in uv)/len(uv)
        cz = sum(v for u, v in uv)/len(uv)
        n = len(uv)
        thickness = rng.uniform(.040, .066)
        chamfer = min(.007, thickness*.16)
        # Four rings explicitly model a sloping front bevel, cut side face, and
        # back bevel. Normal changes are actual geometry, visible under lights.
        rings = [(.9992, -thickness/2), (1, -thickness/2+chamfer),
                 (1, thickness/2-chamfer), (.9992, thickness/2)]
        verts = []
        alluv = []
        for shrink, y in rings:
            for u, v in uv:
                verts.append(((u-cx)*width*shrink, y, (v-cz)*height*shrink))
                alluv.append((cx+(u-cx)*shrink, cz+(v-cz)*shrink))
        faces = [tuple(reversed(range(n))), tuple(range(3*n, 4*n))]
        for band in range(3):
            for i in range(n):
                k = (i+1) % n
                faces.append((band*n+i, band*n+k, (band+1)*n+k, (band+1)*n+i))
        o = mesh('FINALE_V3_SHARD_%03d • 持续存在的玻璃' % j, verts, faces, front, final_root, alluv)
        o.data.materials.append(edge_mat); o.data.materials.append(rim_mat)
        for face in o.data.polygons[2:]:
            band = (face.index-2)//n
            face.material_index = 1 if band == 1 else 2
        bevel = o.modifiers.new('断口微倒角 / 真实表面法线', 'BEVEL')
        bevel.width = .0015; bevel.segments = 2; bevel.affect = 'EDGES'; bevel.material = 2
        origin = Vector(((cx-.5)*width, 0, (cz-.5)*height))
        # Same partitions spread over a 14 m depth volume before capture. Their
        # axes tumble independently; no impact-centred radial explosion.
        phase = rng.uniform(-.045, .055)
        if math.hypot(cx-.361,(cz-.348)*.5625)<.20:
            phase += rng.uniform(.10,.18)
        expansion = rng.uniform(1.85, 2.70)
        drift = Vector((rng.uniform(-.45, .45), rng.uniform(-5.4, 8.6), rng.uniform(-.40, .40)))
        scattered = Vector((origin.x*expansion, 0, origin.z*expansion))+drift
        rot = Vector((rng.uniform(-1.05, 1.05), rng.uniform(-.35, .35), rng.uniform(-.95, .95)))
        tumble = Vector((rng.uniform(-.25, .25), rng.uniform(-.10, .10), rng.uniform(-.22, .22)))
        # The local coordinates are already scattered while far down the tunnel.
        for t, p, r in [(8.4, scattered-tumble*.8, rot-tumble),
                        (14.65, scattered, rot),
                        (15.07+phase, scattered, rot+tumble*.35),
                        (15.28+phase, origin+(scattered-origin)*.53, rot*.53),
                        (15.45+phase*.55, origin+(scattered-origin)*.065, rot*.085),
                        (15.57+phase*.65, origin, Vector((0, 0, 0)))]:
            key(o, 'location', t, p); key(o, 'rotation_euler', t, r)
        o.scale = (.99955,)*3
        native_anim(o)
        o['source_polygon_pixels'] = [coordinate for p in poly for coordinate in p]
        o['source_uv_centroid'] = [cx, cz]
        o['fracture_path_index'] = info['ray']; o['transverse_branch_index'] = info['branch']
        o['glass_thickness_m'] = thickness
        o['same_geometry_after_assembly'] = True
        o['visibility_policy'] = 'Always present. Enters view by continuous world-space movement; never hidden during tunnel or assembly.'
        shards.append((o, uv, cx, cz, thickness))

    # Actual strip lights yield moving Fresnel highlights while the facets turn.
    # Their power declines as the picture becomes readable; no solid-white flash.
    for index, (loc, colour, energy, sx, sy) in enumerate([
        ((-4.0, -4.0, 3.8), (1.0, .92, .87), 1550, 5.0, .65),
        ((4.3, -3.2, -.8), (.82, .91, 1.0), 1850, 3.8, .42),
        ((.4, -3.5, 4.2), (1.0, .99, .97), 1350, 4.8, 1.0),
    ]):
        o = light('FINALE V3 • 随入射角变化的条形反射 %d' % index,
                  loc, colour, energy, sx, (0, 0, 0), final_root)
        o.data.shape = 'RECTANGLE'; o.data.size_y = sy
        for t, factor in [(0, .18), (14.70, .18), (15.05, .30), (15.25, .90),
                          (15.43, 1.0), (15.58, .52), (15.82, .09), (16.10, .012), (19.84, .012)]:
            o.data.energy = energy*factor*.49
            o.data.keyframe_insert(data_path='energy', frame=F(t))

    # Source-derived foreground/title/reflection are clipped against the actual
    # shard polygons. They travel on the same glass, rather than popping on as a
    # complete overlay after the background has assembled.
    source_mat = image_mat('reference-static-plate.png')
    source_mat.name = 'FINALE V3 • 原参考前景图层 / 与玻璃同源分片'
    logo_mat = source_mat.copy(); logo_mat.name = 'FINALE V3 • Logo 原生亮度遮罩'
    ln, ll = logo_mat.node_tree.nodes, logo_mat.node_tree.links
    ltex = next(n for n in ln if n.type == 'TEX_IMAGE')
    lem = next(n for n in ln if n.type == 'EMISSION')
    lout = next(n for n in ln if n.type == 'OUTPUT_MATERIAL')
    bw = ln.new('ShaderNodeRGBToBW'); ll.new(ltex.outputs['Color'], bw.inputs[0])
    dark = ln.new('ShaderNodeMath'); dark.operation = 'LESS_THAN'; dark.inputs[1].default_value = .55; ll.new(bw.outputs[0], dark.inputs[0])
    coord = ln.new('ShaderNodeTexCoord'); sep = ln.new('ShaderNodeSeparateXYZ'); ll.new(coord.outputs['UV'], sep.inputs[0])
    upper = ln.new('ShaderNodeMath'); upper.operation = 'GREATER_THAN'; upper.inputs[1].default_value = 1-314/1080; ll.new(sep.outputs['Y'], upper.inputs[0])
    maximum = ln.new('ShaderNodeMath'); maximum.operation = 'MAXIMUM'; ll.new(dark.outputs[0], maximum.inputs[0]); ll.new(upper.outputs[0], maximum.inputs[1])
    trans = ln.new('ShaderNodeBsdfTransparent'); mix = ln.new('ShaderNodeMixShader')
    ll.new(maximum.outputs[0], mix.inputs[0]); ll.new(trans.outputs[0], mix.inputs[1]); ll.new(lem.outputs[0], mix.inputs[2]); ll.new(mix.outputs[0], lout.inputs['Surface'])
    logo_mat.surface_render_method = 'DITHERED'

    overlays = [
        ('前景角色', [(942,552),(968,543),(982,565),(978,595),(995,622),(1007,685),(1002,719),(985,806),(999,818),(981,823),(962,812),(957,760),(948,801),(934,810),(922,803),(927,765),(909,729),(883,745),(850,753),(850,733),(857,695),(880,667),(902,648),(918,625),(926,604),(935,588)], source_mat),
        ('BABEL标题', [(808,314),(935,106),(992,105),(1004,139),(1050,145),(1101,167),(1169,183),(1195,217),(1155,239),(1112,247),(1115,314),(1047,314),(1047,380),(887,380),(887,315)], logo_mat),
        ('人物倒影', [(853,839),(1012,839),(1026,901),(1001,947),(978,1000),(952,1004),(933,964),(914,938),(892,893)], source_mat),
    ]
    def triangles(poly):
        points = [Vector((u, v, 0)) for u, v in poly]
        result = []
        for tri in tessellate_polygon([points]):
            # Blender 5.2 returns vertex indices; older releases returned
            # vectors. Resolve either without depending on an API version.
            values = [points[v] if isinstance(v, int) else v for v in tri]
            result.append([(v.x, v.y) for v in values])
        return result
    overlay_objects = []
    for name, px, mat in overlays:
        tris = triangles([(x/1920, 1-y/1080) for x, y in px])
        for j, (parent, uv, cx, cz, thickness) in enumerate(shards):
            verts, faces, coords = [], [], []
            for shard_tri in triangles(uv):
                for overlay_tri in tris:
                    clipped = _clip_convex(overlay_tri, shard_tri)
                    if len(clipped) < 3 or abs(_area(clipped)) < 1e-10:
                        continue
                    base = len(verts)
                    verts.extend(((u-cx)*width, -thickness/2-.0015, (v-cz)*height) for u, v in clipped)
                    coords.extend(clipped)
                    faces.append(tuple(range(base, base+len(clipped))))
            if faces:
                o = mesh('FINALE_V3_OVERLAY_%s_%03d' % (name, j), verts, faces, mat, parent, coords)
                o['source'] = 'Reference-static-plate source-derived illustration layer; clipped to same persistent glass geometry.'
                overlay_objects.append(o)

    # Editable typography is a separate graphic reveal, unlike the glass.
    ruler_mat = emission('FINALE V3 • 年代尺底色', (.78, .75, .76))
    rn, rl = ruler_mat.node_tree.nodes, ruler_mat.node_tree.links
    tc = rn.new('ShaderNodeTexCoord'); sep = rn.new('ShaderNodeSeparateXYZ'); ramp = rn.new('ShaderNodeValToRGB')
    rl.new(tc.outputs['Generated'], sep.inputs[0]); rl.new(sep.outputs['X'], ramp.inputs[0])
    stops = [(0,(.11,.025,.035,1)),(.125,(.30,.045,.055,1)),(.135,(.82,.79,.81,1)),(.755,(.82,.79,.81,1)),(.77,(.40,.018,.025,1)),(1,(.12,.04,.045,1))]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1]); ramp.color_ramp.elements[0].position = 0; ramp.color_ramp.elements[0].color = stops[0][1]
    for pos, col in stops[1:]:
        ramp.color_ramp.elements.new(pos).color = col
    rl.new(ramp.outputs['Color'], next(n for n in rn if n.type == 'EMISSION').inputs[0])
    alpha_reveal(ruler_mat, [(0,0), (15.45,0), (15.64,1), (19.84,1)])
    ruler = cube('FINALE V3 • 年代尺底板', (0, -.07, -1.18), (width, .001, .22), ruler_mat, final_root)
    tickmat = emission('FINALE V3 • 年代尺刻度', (.18, .17, .18))
    alpha_reveal(tickmat, [(0,0), (15.45,0), (15.64,1), (19.84,1)])
    tick_boxes = []
    for i in range(321):
        x = -width/2+width*i/320; h = .057 if i % 5 == 0 else .025
        tick_boxes.extend([((x,-.076,-1.07-h/2),(.002,.001,h)),((x,-.076,-1.29+h/2),(.002,.001,h))])
    boxes_mesh('FINALE V3 • 642条年代尺几何', tick_boxes, tickmat, final_root)
    for label, px in [('898',244),('1031',617),('1085',1194),('1090',1297),('1094',1498)]:
        text_obj('YEAR V3 • '+label, label, .067, ((px/1920-.5)*width,-.08,-1.235), tickmat, final_root)

    # Small embers are part of the same approaching spatial group, too. They
    # remain keyed objects rather than starting from an emission/spawn frame.
    embermat = emission('FINALE V3 • 空气中的赤红微屑', (1, .045, .025), 2.5)
    for j in range(70):
        size = rng.uniform(.0018, .0045)
        o = mesh('FINALE_V3_EMBER_%03d' % j,
                 [(-size,0,0),(0,0,-size*3),(size,0,0),(0,0,size*3)],
                 [(0,1,2,3)], embermat, final_root)
        x, y, z = rng.uniform(-4.5,4.5), rng.uniform(-2.5,1.5), rng.uniform(-2.5,2.5)
        key(o, 'location', 8.4, (x-.25,y+.3,z-.25))
        key(o, 'location', 15.4, (x,y,z))
        key(o, 'location', 19.84, (x+.22,y-.5,z+.32))
        native_anim(o, True)

    final_root['artwork_limit'] = 'V2 repaired white-haired background retained; source foreground, title and reflection are source-derived raster layers attached to persistent shard polygons.'
    from refine_finale_v3 import refine
    timing_refinement = refine()
    report = geometry_report()
    covered = sum(abs(_area(item['polygon'])) for item in data)
    report.update({'artwork': str(artwork.relative_to(P)), 'revision': 'V3 continuous tunnel finale',
                   'shard_count': len(shards), 'overlay_shard_count': len(overlay_objects),
                   'glass_thickness_range_m': [.040, .066],
                   'coverage_area_error_pixels': covered+report['hole_area_pixels']-1920*1080,
                   'reflection_method': 'Coated dielectric image laminate, explicit front/back bevel bands, refractive side faces and animated area lights',
                   'shared_tunnel_camera': final_cam.name, 'camera_cut': False,
                   'shard_visibility_keyframes': False,
                   'continuous_approach_from_seconds': 8.4,
                   'assembly_start_seconds': 14.99, 'assembly_end_seconds_max': 15.70,
                   'timing_refinement': timing_refinement,
                   'validation_status': 'Build topology only; parent must inspect rendered frames and temporal continuity'})
    return {'final_cam': final_cam, 'final_root': final_root, 'fracture_manifest': report,
            'finale_overlay_objects': overlay_objects}


if __name__ == '__main__':
    import json
    data = jagged_cells()
    print(json.dumps({'shards': len(data), 'covered_area_pixels': sum(abs(_area(i['polygon'])) for i in data)}, indent=2))
