"""Finale reconstruction: one image-space fracture mesh from flight to settled seams.

This module does not mutate an existing project on import.  Call build_finale(ctx)
from build_scene_v2.py, where ctx contains the original scene-building helpers.
The fracture paths below are manually interpreted from reference frame 510.
They are reconstruction controls, not recovered original production geometry.
"""
import math
import random


# Pixel coordinates, origin top left, 1920 x 1080 reference frame 510.
# These are deliberately unequal, kinked paths, with different branching lengths.
# The first point of each path bounds the actual missing impact opening.
FRACTURE_PATHS = [
    [(650, 679), (638, 650), (622, 577), (566, 492), (497, 397), (388, 115), (330, 0)],
    [(668, 671), (657, 636), (647, 574), (650, 476), (647, 300), (628, 0)],
    [(681, 675), (680, 646), (671, 612), (676, 545), (691, 408), (690, 0)],
    [(690, 668), (700, 625), (714, 566), (738, 460), (771, 231), (820, 0)],
    [(699, 674), (714, 646), (750, 590), (803, 517), (905, 316), (1040, 0)],
    [(717, 674), (738, 648), (770, 593), (840, 510), (970, 406), (1140, 225), (1468, 0)],
    [(729, 686), (776, 665), (870, 620), (1054, 528), (1355, 377), (1920, 190)],
    [(733, 698), (791, 680), (918, 655), (1120, 570), (1430, 423), (1920, 385)],
    [(750, 709), (826, 711), (1042, 722), (1260, 655), (1621, 620), (1920, 570)],
    [(740, 716), (811, 732), (883, 735), (1110, 755), (1500, 776), (1920, 800)],
    [(729, 718), (765, 748), (810, 790), (1023, 862), (1400, 964), (1920, 1080)],
    [(724, 737), (743, 768), (780, 820), (823, 882), (910, 987), (982, 1080)],
    [(712, 731), (726, 774), (740, 830), (738, 940), (750, 1080)],
    [(699, 751), (705, 782), (700, 830), (676, 925), (600, 1080)],
    [(691, 732), (680, 772), (662, 810), (594, 898), (483, 1080)],
    [(681, 722), (656, 748), (620, 780), (506, 858), (366, 970), (227, 1080)],
    [(669, 719), (615, 729), (558, 743), (422, 797), (227, 876), (0, 931)],
    [(665, 704), (613, 708), (531, 719), (376, 725), (210, 750), (0, 750)],
    [(649, 697), (600, 687), (531, 674), (376, 646), (210, 627), (0, 641)],
    [(643, 691), (601, 670), (541, 632), (440, 583), (276, 537), (0, 480)],
    [(648, 686), (603, 653), (576, 637), (475, 588), (330, 520), (0, 307)],
    [(645, 680), (610, 643), (563, 591), (480, 492), (291, 265), (0, 0)],
]


def _area(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1])) / 2


def _lengths(path):
    distances = [0.0]
    for a, b in zip(path, path[1:]):
        distances.append(distances[-1]+math.dist(a, b))
    return distances


def _point(path, distances, distance):
    if distance <= 0:
        return path[0]
    if distance >= distances[-1]:
        return path[-1]
    for i, (da, db) in enumerate(zip(distances, distances[1:])):
        if da <= distance <= db:
            t = (distance-da)/(db-da)
            a, b = path[i], path[i+1]
            return (a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]))
    return path[-1]


def _subpath(path, d, a, b):
    pts = [_point(path, d, a)]
    pts.extend(p for p, dist in zip(path[1:-1], d[1:-1]) if a+1e-7 < dist < b-1e-7)
    pts.append(_point(path, d, b))
    return pts


def _perimeter(p):
    x, y = p
    if y == 0:
        return x
    if x == 1920:
        return 1920+y
    if y == 1080:
        return 3000+1920-x
    return 4920+1080-y


def _outer_corners(a, b):
    pa, pb = _perimeter(a), _perimeter(b)
    if pb < pa:
        pb += 6000
    corners = [(1920, (1920, 0)), (3000, (1920, 1080)),
               (4920, (0, 1080)), (6000, (0, 0)), (7920, (1920, 0))]
    return [p for pos, p in corners if pa+1e-7 < pos < pb-1e-7]


def fracture_cells(seed=510, hero=False):
    """Cover the source rectangle except the traced hole; no second crack overlay.

    Adjacent wedges share the exact same long fracture paths.  Each wedge has
    staggered transverse branches, concentrated near the impact, so there are
    no regular rings.  T junctions are intentional branching crack intersections.
    """
    rng = random.Random(seed)
    result = []
    for index, a in enumerate(FRACTURE_PATHS):
        b = FRACTURE_PATHS[(index+1) % len(FRACTURE_PATHS)]
        la, lb = _lengths(a), _lengths(b)
        shortest = min(la[-1], lb[-1])
        cuts_a, cuts_b = [0.0], [0.0]
        # Finer, more numerous shards around the impact, long slivers farther out.
        candidates = [13, 30, 58, 98, 158, 255, 420, 670]
        if hero:
            # Independent branch distances keep large unequal hero plates
            # instead of repeating concentric transverse seams.
            candidates = sorted(rng.uniform(25, shortest*.78) for _ in range(rng.choice([2,3,3,4])))
        for distance in candidates:
            if distance > shortest*.83:
                continue
            if distance > 160 and rng.random() < .30:
                continue
            da = distance*rng.uniform(.79, 1.18)
            db = distance*rng.uniform(.80, 1.23)
            if da < la[-1]*.90 and db < lb[-1]*.90:
                cuts_a.append(da)
                cuts_b.append(db)
        cuts_a.sort(); cuts_b.sort()
        cuts_a.append(la[-1]); cuts_b.append(lb[-1])
        for level in range(len(cuts_a)-1):
            aa = _subpath(a, la, cuts_a[level], cuts_a[level+1])
            bb = _subpath(b, lb, cuts_b[level], cuts_b[level+1])
            corners = _outer_corners(a[-1], b[-1]) if level == len(cuts_a)-2 else []
            poly = aa+corners+list(reversed(bb))
            clean = []
            for p in poly:
                if not clean or math.dist(p, clean[-1]) > 1e-6:
                    clean.append(p)
            if len(clean) > 2 and abs(_area(clean)) > .1:
                if _area(clean) < 0:
                    clean.reverse()
                result.append({'polygon': clean, 'ray': index, 'branch': level,
                               'near_impact': level < 3})
    return result


def geometry_report():
    data = fracture_cells()
    hole = [path[0] for path in FRACTURE_PATHS]
    covered = sum(abs(_area(c['polygon'])) for c in data)
    hole_area = abs(_area(hole))
    return {'source_dimensions': [1920, 1080], 'shard_count': len(data),
            'primary_paths': len(FRACTURE_PATHS), 'hole_polygon_pixels': hole,
            'hole_area_pixels': hole_area, 'covered_area_pixels': covered,
            'coverage_area_error_pixels': covered+hole_area-1920*1080,
            'topology_origin': 'Manually interpreted fracture paths from reference frame 510',
            'shared_assembly_and_seam_topology': True}


def build_finale(ctx):
    import bpy
    from mathutils import Vector

    P, S, F = ctx['P'], ctx['S'], ctx['F']
    collection, mesh, empty = ctx['collection'], ctx['mesh'], ctx['empty']
    key, visible, native_anim = ctx['key'], ctx['visible'], ctx['native_anim']
    camera, emission, light = ctx['camera'], ctx['emission'], ctx['light']
    image_mat, cube, line = ctx['image_mat'], ctx['cube'], ctx['line']
    boxes_mesh, text_obj = ctx['boxes_mesh'], ctx['text_obj']
    rng = random.Random(20510)
    collection('07 • FINALE v2 / 同源裂片、真实缺口与反射')
    final_cam = camera('CAM • Finale', 50)
    final_root = empty('CTRL • 片尾整体缩放')
    final_root.location = (0, 12, 0)
    for t, scale in [(15.2, 1.06), (16.2, 1.02), (19.84, 1.005)]:
        key(final_root, 'scale', t, (scale,)*3)
    native_anim(final_root)
    final_root['fracture_design'] = 'Every permanent seam is the boundary of an actual assembling shard. No post-assembly random cracks.'
    final_root['hole_story_constraint'] = 'User: the impact opening on the large foreground female marks her death; retain the missing region.'
    final_root['source_coordinate_system'] = '1920x1080, top-left pixel origin. UV uses bottom-left origin.'

    # The corrected illustration is preferred; original/previous versions remain intact.
    candidates = [P/'assets/finale/background-repaired-v2-2x.png',
                  P/'assets/upscaled/finale/background-repaired-v2.png',
                  P/'assets/finale/background-repaired-v2-2k.png',
                  P/'assets/finale/background-repaired-v2.png',
                  P/'assets/finale/background-inpaint-v1.png']
    artwork = next(p for p in candidates if p.exists())
    image = bpy.data.images.load(str(artwork), check_existing=True)

    # The image-bearing layer uses a dielectric clear coat.  Reflections are
    # light/view dependent; low emission keeps the original painted colours legible.
    front = bpy.data.materials.new('FINALE v2 • 图像层 / 真实介质涂层反射')
    front.use_nodes = True
    nt = front.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = image
    tex.name = 'REPLACE_IMAGE • 替换修复后的白发图像'; tex.label = artwork.name
    tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.03
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = .20
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Coat Weight'].default_value = 1.0
    bsdf.inputs['Coat Roughness'].default_value = .065
    bsdf.inputs['Coat IOR'].default_value = 1.48
    front['image_layer'] = 'Painted image bonded to a clear dielectric glass face; not a uniformly emissive card.'

    edge_mat = bpy.data.materials.new('FINALE v2 • 断面玻璃 / IOR 1.48')
    edge_mat.use_nodes = True
    eb = edge_mat.node_tree.nodes.get('Principled BSDF')
    eb.inputs['Base Color'].default_value = (.75, .83, .86, 1)
    eb.inputs['Roughness'].default_value = .095
    eb.inputs['IOR'].default_value = 1.48
    eb.inputs['Transmission Weight'].default_value = .76
    eb.inputs['Coat Weight'].default_value = .6
    eb.inputs['Coat Roughness'].default_value = .045
    edge_mat['thickness_metres'] = .018
    seam_mat = emission('FINALE v2 • 裂片边界暗线', (.018, .020, .024), 1)

    # A broad luminous environment lies well behind the image, so the missing
    # opening reveals light through an actual hole. It is not a hole-shaped decal.
    back = emission('FINALE v2 • 后方柔亮环境', (.93, .945, .96), 1.05)
    bg = mesh('FINALE v2 • 缺口后方环境平面', [(-20, 18, -12), (20, 18, -12), (20, 18, 12), (-20, 18, 12)], [(0, 1, 2, 3)], back)
    visible(bg, 15.20, 19.84)
    bg['purpose'] = 'Large background environment visible through missing glass and seams, not a painted impact patch.'

    width, height, thickness = 8.64, 4.86, .018
    data = fracture_cells()
    for j, info in enumerate(data):
        poly = info['polygon']
        uv = [(x/1920, 1-y/1080) for x, y in poly]
        cx = sum(u for u, v in uv)/len(uv)
        cz = sum(v for u, v in uv)/len(uv)
        n = len(uv)
        verts = [((u-cx)*width, -.5*thickness, (v-cz)*height) for u, v in uv]
        verts += [((u-cx)*width, .5*thickness, (v-cz)*height) for u, v in uv]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
        o = mesh('FINALE_SHARD_%03d • 同源玻璃片' % j, verts, faces, front, final_root, uv+uv)
        o.data.materials.append(edge_mat)
        for face in o.data.polygons[2:]:
            face.material_index = 1
        bevel = o.modifiers.new('真实玻璃断边微倒角', 'BEVEL')
        bevel.width = .0022; bevel.segments = 2; bevel.affect = 'EDGES'
        bevel.material = 1
        origin = Vector(((cx-.5)*width, 0, (cz-.5)*height))
        distance = math.hypot(cx-.361, (cz-.348)*9/16)
        delay = rng.uniform(-.045, .065)
        start = 15.15+delay
        end = 15.88+min(.10, distance*.12)+delay*.25
        # Fragments contract around the impact zone, with depth and independent tilt.
        expansion = 1.40+rng.random()*.45
        drift = Vector((rng.uniform(-.35, .35), -rng.uniform(.4, 4.8), rng.uniform(-.25, .25)))
        start_pos = Vector((origin.x*expansion, 0, origin.z*expansion))+drift
        start_rot = (rng.uniform(-.95, .95), rng.uniform(-.35, .35), rng.uniform(-.85, .85))
        key(o, 'location', start, start_pos)
        key(o, 'rotation_euler', start, start_rot)
        key(o, 'location', 15.52+delay, origin*.96+drift*.28)
        key(o, 'rotation_euler', 15.52+delay, tuple(v*.34 for v in start_rot))
        settled_depth = rng.uniform(-.0007, .0007)
        key(o, 'location', end, origin+Vector((0, settled_depth, 0)))
        key(o, 'rotation_euler', end, (0, 0, 0))
        # Tiny separation exposes the same actual cut boundaries after assembly.
        o.scale = (.99935, .99935, .99935)
        visible(o, max(15.14, start-.025), 19.84)
        native_anim(o)
        o['source_polygon_pixels'] = [coordinate for p in poly for coordinate in p]
        o['fracture_path_index'] = info['ray']
        o['transverse_branch_index'] = info['branch']
        o['glass_thickness_m'] = thickness
        o['same_geometry_after_assembly'] = True
        # These contours are derived directly from the moving shard perimeter,
        # are present during flight, and remain attached through final assembly.
        edge_pts = [((u-cx)*width, -.5*thickness-.0008, (v-cz)*height) for u, v in uv]
        edge = line('FINALE_EDGE_%03d • 此碎片真实边界' % j, edge_pts+edge_pts[:1], .00155, seam_mat, o)
        visible(edge, max(15.14, start-.025), 19.84)
        edge['topology_source'] = o.name

    # Broad, physically illuminated highlights crest during the last approach.
    # Each light is real and each shard has a different incidence angle.
    for index, (loc, colour, energy, size) in enumerate([
        ((-4.2, 3.5, 3.4), (1.0, .94, .91), 1150, 6.0),
        ((3.4, 5.0, 1.6), (.88, .94, 1.0), 1550, 7.0),
        ((0.0, 5.5, 4.7), (1.0, 1.0, 1.0), 1000, 8.0),
    ]):
        o = light('FINALE v2 • 组装反射光 %d' % index, loc, colour, 0, size, (0, 12, 0))
        o.data.shape = 'RECTANGLE'; o.data.size_y = 1.7
        for t, factor in [(15.14, .02), (15.30, .15), (15.42, .85), (15.62, 1), (15.82, .65), (16.12, .13), (16.45, .015), (19.84, .015)]:
            o.data.energy = energy*factor*.32
            o.data.keyframe_insert(data_path='energy', frame=F(t))
        visible(o, 15.14, 19.84)

    # Reintroduce source-projected overlays as independent editable objects.
    source_path = P/'assets/finale/reference-static-plate.png'
    source_mat = image_mat(source_path.name)
    def plate_piece(name, coords, depth=-.045, onset=15.61):
        uv = [(x/1920, 1-y/1080) for x, y in coords]
        o = mesh(name, [((u-.5)*width, depth, (v-.5)*height) for u, v in uv],
                 [tuple(range(len(uv)))], source_mat, final_root, uv)
        visible(o, onset, 19.84)
        key(o, 'scale', onset, (.98, .98, .98)); key(o, 'scale', 15.88, (1, 1, 1)); native_anim(o)
        return o
    woman = plate_piece('FINALE • 前景角色 独立剪影', [(942,552),(968,543),(982,565),(978,595),(995,622),(1007,685),(1002,719),(985,806),(999,818),(981,823),(962,812),(957,760),(948,801),(934,810),(922,803),(927,765),(909,729),(883,745),(850,753),(850,733),(857,695),(880,667),(902,648),(918,625),(926,604),(935,588)], -.085)
    logo = plate_piece('FINALE • BABEL标题 独立贴片', [(808,314),(935,106),(992,105),(1004,139),(1050,145),(1101,167),(1169,183),(1195,217),(1155,239),(1112,247),(1115,314),(1047,314),(1047,380),(887,380),(887,315)], -.06)
    # Remove the pale backing around the lower Chinese title with a native
    # material mask; preserve the white letters inside the red emblem above.
    logo_mat=source_mat.copy();logo_mat.name='FINALE • Logo 原生亮度遮罩'
    logo.data.materials[0]=logo_mat
    ln=logo_mat.node_tree.nodes;ll=logo_mat.node_tree.links
    ltex=next(n for n in ln if n.type=='TEX_IMAGE');lem=next(n for n in ln if n.type=='EMISSION');lout=next(n for n in ln if n.type=='OUTPUT_MATERIAL')
    bw=ln.new('ShaderNodeRGBToBW');ll.new(ltex.outputs['Color'],bw.inputs[0])
    dark=ln.new('ShaderNodeMath');dark.operation='LESS_THAN';dark.inputs[1].default_value=.55;ll.new(bw.outputs[0],dark.inputs[0])
    coord=ln.new('ShaderNodeTexCoord');sep=ln.new('ShaderNodeSeparateXYZ');ll.new(coord.outputs['UV'],sep.inputs[0])
    upper=ln.new('ShaderNodeMath');upper.operation='GREATER_THAN';upper.inputs[1].default_value=1-314/1080;ll.new(sep.outputs['Y'],upper.inputs[0])
    maximum=ln.new('ShaderNodeMath');maximum.operation='MAXIMUM';ll.new(dark.outputs[0],maximum.inputs[0]);ll.new(upper.outputs[0],maximum.inputs[1])
    trans=ln.new('ShaderNodeBsdfTransparent');mix=ln.new('ShaderNodeMixShader');ll.new(maximum.outputs[0],mix.inputs[0]);ll.new(trans.outputs[0],mix.inputs[1]);ll.new(lem.outputs[0],mix.inputs[2]);ll.new(mix.outputs[0],lout.inputs['Surface'])
    logo_mat.surface_render_method='DITHERED'
    reflection = plate_piece('FINALE • 前景人物倒影 独立层', [(853,839),(1012,839),(1026,901),(1001,947),(978,1000),(952,1004),(933,964),(914,938),(892,893)], -.025)

    ruler_mat = emission('FINALE • 年代尺底色', (.78, .75, .76))
    rn, rl = ruler_mat.node_tree.nodes, ruler_mat.node_tree.links
    tc = rn.new('ShaderNodeTexCoord'); sep = rn.new('ShaderNodeSeparateXYZ'); ramp = rn.new('ShaderNodeValToRGB')
    rl.new(tc.outputs['Generated'], sep.inputs[0]); rl.new(sep.outputs['X'], ramp.inputs[0])
    stops = [(0,(.11,.025,.035,1)),(.125,(.30,.045,.055,1)),(.135,(.82,.79,.81,1)),(.755,(.82,.79,.81,1)),(.77,(.40,.018,.025,1)),(1,(.12,.04,.045,1))]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    ramp.color_ramp.elements[0].position = 0; ramp.color_ramp.elements[0].color = stops[0][1]
    for pos, col in stops[1:]:
        ramp.color_ramp.elements.new(pos).color = col
    rl.new(ramp.outputs['Color'], next(n for n in rn if n.type == 'EMISSION').inputs[0])
    ruler = cube('FINALE • 年代尺底板', (0, -.07, -1.18), (width, .001, .22), ruler_mat, final_root)
    visible(ruler, 15.71, 19.84)
    tickmat = emission('FINALE • 年代尺刻度', (.18, .17, .18))
    tick_boxes = []
    for i in range(321):
        x = -4.32+width*i/320; h = .057 if i % 5 == 0 else .025
        tick_boxes.extend([((x,-.076,-1.07-h/2),(.002,.001,h)),((x,-.076,-1.29+h/2),(.002,.001,h))])
    ticks = boxes_mesh('FINALE • 642条独立刻度几何', tick_boxes, tickmat, final_root)
    visible(ticks, 15.71, 19.84)
    for label, px in [('898',244),('1031',617),('1085',1194),('1090',1297),('1094',1498)]:
        o = text_obj('YEAR • '+label, label, .067, ((px/1920-.5)*width,-.08,-1.235), tickmat, final_root)
        visible(o, 15.71, 19.84)
    red = ctx.get('red') or emission('FINALE • 赤红火星', (1, .055, .035), 3)
    for i in range(70):
        sz = rng.uniform(.0015, .004)
        o = mesh('FINALE_EMBER_%03d' % i, [(-sz,0,0),(0,0,-sz*3),(sz,0,0),(0,0,sz*3)], [(0,1,2,3)], red)
        x, y, z = rng.uniform(-4,4), rng.uniform(5,10), rng.uniform(-2,2)
        key(o, 'location', 15.2, (x,y,z)); key(o, 'location', 19.84, (x+.25,y-1,z+.5))
        visible(o, 15.2, 19.84)
    final_root['artwork_limit'] = 'Corrected AI-derived background painting; foreground, title, ruler, glass solid meshes and fracture topology remain separate editable objects.'
    report = geometry_report()
    report.update({'artwork': str(artwork.relative_to(P)), 'glass_thickness_metres': thickness,
                   'reflection_method': 'Principled dielectric coat and animated area lights',
                   'assembly_start_seconds': 15.14, 'assembly_end_seconds_max': 16.01,
                   'validation_status': 'Geometry checks only; rendered visual comparison still required'})
    return {'final_cam': final_cam, 'final_root': final_root, 'fracture_manifest': report,
            'finale_overlay_objects': [woman, logo, reflection]}


if __name__ == '__main__':
    import json
    print(json.dumps(geometry_report(), ensure_ascii=False, indent=2))
