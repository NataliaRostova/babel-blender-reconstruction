"""Read a saved V2 Blender project and audit its actual geometry and animation.

Run: blender --background --python-exit-code 1 --python validate_rework_v2.py
Optional arguments after --: --blend PATH --output PATH
No render, save, scene construction, external manifest pass flags or UI mutation.
Frame changes affect only this background process. A structural pass is never an
artistic acceptance. Numeric thresholds are reconstruction targets, not measured
properties of the original author's project.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import traceback

import bpy
from mathutils import Vector

P = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def curves(owner):
    """Read only the active slot of an action, supporting layered Blender 5 data."""
    ad = getattr(owner, 'animation_data', None)
    action = ad.action if ad else None
    if not action:
        return []
    if getattr(action, 'is_action_legacy', False):
        return list(action.fcurves)
    found = []
    slot = getattr(ad, 'action_slot', None)
    if slot:
        for layer in action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot)
                if bag:
                    found.extend(bag.fcurves)
    return found


def animation(owner):
    return [{'path': fc.data_path, 'axis': fc.array_index,
             'keys': len(fc.keyframe_points),
             'frame_range': [min((k.co.x for k in fc.keyframe_points), default=0),
                             max((k.co.x for k in fc.keyframe_points), default=0)],
             'value_range': [min((k.co.y for k in fc.keyframe_points), default=0),
                             max((k.co.y for k in fc.keyframe_points), default=0)]}
            for fc in curves(owner)]


def animated_paths(owner, paths):
    data = animation(owner)
    return all(any(x['path'] == path and x['keys'] >= 2 and
                   x['value_range'][1]-x['value_range'][0] > 1e-8
                   for x in data) for path in paths)


def find(prefix):
    return next((o for o in bpy.data.objects if o.name.startswith(prefix)), None)


def polygon_area(points):
    return abs(sum(a[0]*b[1]-b[0]*a[1]
                   for a, b in zip(points, points[1:]+points[:1])))*.5


def geometry(obj):
    """Check authored prism topology, independent of custom thickness properties."""
    if obj.type != 'MESH' or not obj.data.vertices:
        return {'object': obj.name, 'closed': False, 'nonzero_volume': False}
    mesh = obj.data
    counts = Counter()
    directed = Counter()
    for face in mesh.polygons:
        ids = list(face.vertices)
        for a, b in zip(ids, ids[1:]+ids[:1]):
            counts[tuple(sorted((a, b)))] += 1
            directed[(a, b)] += 1
    mesh.calc_loop_triangles()
    volume = abs(sum(mesh.vertices[t.vertices[0]].co.dot(
        mesh.vertices[t.vertices[1]].co.cross(mesh.vertices[t.vertices[2]].co))
        for t in mesh.loop_triangles)/6)
    ys = [v.co.y for v in mesh.vertices]
    thickness = max(ys)-min(ys)
    uv = mesh.uv_layers.active
    front_uv = [tuple(uv.data[li].uv) for li in mesh.polygons[0].loop_indices] if uv else []
    return {'object': obj.name, 'vertices': len(mesh.vertices), 'faces': len(mesh.polygons),
            'closed': bool(counts) and all(n == 2 for n in counts.values()),
            'consistent_winding': all(directed[(a, b)] == directed[(b, a)] for a, b in counts),
            'local_thickness_m': thickness, 'signed_volume_absolute_m3': volume,
            'nonzero_volume': volume > 1e-12,
            'front_uv_area': polygon_area(front_uv) if front_uv else 0,
            'side_faces_material': len(mesh.polygons) > 2 and
                all(f.material_index == 1 for f in list(mesh.polygons)[2:]),
            'bevel': any(m.type == 'BEVEL' and m.width > 0 and m.show_render for m in obj.modifiers)}


def geometry_summary(objects):
    data = [geometry(o) for o in objects]
    valid = lambda r: (r.get('closed') and r.get('consistent_winding') and r.get('nonzero_volume') and
                       r.get('local_thickness_m', 0) > .001 and r.get('front_uv_area', 0) > 0 and
                       r.get('side_faces_material') and r.get('bevel'))
    return {'count': len(data), 'all_closed_textured_solids': bool(data) and all(map(valid, data)),
            'thickness_range_m': [min((r.get('local_thickness_m', 0) for r in data), default=0),
                                  max((r.get('local_thickness_m', 0) for r in data), default=0)],
            'summed_front_uv_area': sum(r.get('front_uv_area', 0) for r in data),
            'failures': [r for r in data if not valid(r)]}


def surface(mat):
    """Trace the active surface connection, not an unused BSDF node."""
    result = {'material': mat.name, 'physical_connected_surface': False, 'images': []}
    if not mat.use_nodes:
        return result
    output = next((n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    links = output.inputs['Surface'].links if output else []
    bsdf = links[0].from_node if links else None
    result['surface_node_type'] = bsdf.type if bsdf else None
    if bsdf and bsdf.type == 'BSDF_PRINCIPLED':
        for name in ['IOR', 'Roughness', 'Coat Weight', 'Transmission Weight', 'Emission Strength']:
            result[name] = bsdf.inputs[name].default_value
        result['physical_connected_surface'] = (result['IOR'] > 1 and
            result['Roughness'] < 1 and result['Coat Weight'] > 0 and bsdf.inputs['Base Color'].is_linked)
    result['images'] = [{'name': n.image.name, 'filepath': n.image.filepath,
                         'size': list(n.image.size), 'packed': bool(n.image.packed_file)}
                        for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    return result


def edge_matches_shard(edge):
    parent = edge.parent
    if not parent or not parent.name.startswith('FINALE_SHARD_') or edge.type != 'CURVE':
        return False
    if len(edge.data.splines) != 1:
        return False
    # Compare X/Z in parent coordinates; the dark line is offset by 0.8 mm in Y.
    points = [edge.matrix_local @ Vector(p.co[:3]) for p in edge.data.splines[0].points]
    front = [parent.data.vertices[i].co for i in parent.data.polygons[0].vertices]
    if len(points) != len(front)+1 or (points[0]-points[-1]).length > 1e-5:
        return False
    def close(a, b):
        return abs(a.x-b.x) < 1e-5 and abs(a.z-b.z) < 1e-5 and abs(a.y-b.y) < .003
    if not all(any(close(p, v) for v in front) for p in points[:-1]):
        return False
    # Reject a line that uses the right vertices in the wrong order.
    return all(any((close(a, u) and close(b, v)) or (close(a, v) and close(b, u))
                   for u, v in zip(front, front[1:]+front[:1]))
               for a, b in zip(points, points[1:]))


def ray_hits(shards, root, u, v, width, height, depsgraph):
    # Only the actual glass surfaces count. The distant light background is intentionally excluded.
    origin = root.matrix_world @ Vector(((u-.5)*width, -1, (v-.5)*height))
    direction = (root.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    hits = []
    for obj in shards:
        evaluated = obj.evaluated_get(depsgraph)
        inv = evaluated.matrix_world.inverted()
        local_origin = inv @ origin
        local_direction = (inv.to_3x3() @ direction).normalized()
        hit, *_ = evaluated.ray_cast(local_origin, local_direction, distance=5)
        if hit:
            hits.append(obj.name)
    return hits


def audit(path):
    config = json.loads((P/'config/scene-v2.json').read_text(encoding='utf-8'))
    before = digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = next(s for s in bpy.data.scenes if s.name.startswith('BABEL'))
    bpy.context.window.scene = scene
    checks, details = {}, {}
    details['scene'] = {'name': scene.name, 'resolution': [scene.render.resolution_x, scene.render.resolution_y],
                        'percentage': scene.render.resolution_percentage, 'fps': scene.render.fps,
                        'fps_base': scene.render.fps_base, 'frame_start': scene.frame_start,
                        'frame_end': scene.frame_end, 'objects': len(scene.objects),
                        'engine': scene.render.engine, 'motion_blur': scene.render.use_motion_blur,
                        'raytracing': getattr(scene.eevee, 'use_raytracing', None)}
    checks['native_2560x1440_at_100_percent'] = details['scene']['resolution'] == [2560, 1440] and scene.render.resolution_percentage == 100
    checks['timeline_25fps_496_frames'] = (scene.render.fps == 25 and scene.render.fps_base == 1 and scene.frame_start == 1 and scene.frame_end == 496)
    checks['no_frame_change_handlers'] = not bpy.app.handlers.frame_change_pre and not bpy.app.handlers.frame_change_post
    checks['motion_blur_enabled'] = bool(scene.render.use_motion_blur)
    details['assets'] = {
        'images': [{'name': i.name, 'size': list(i.size), 'packed': bool(i.packed_file), 'filepath': i.filepath}
                   for i in bpy.data.images if i.source == 'FILE'],
        'fonts': [{'name': f.name, 'packed': bool(f.packed_file)} for f in bpy.data.fonts if f.filepath and f.filepath != '<builtin>'],
        'sounds': [{'name': s.name, 'packed': bool(s.packed_file)} for s in bpy.data.sounds]}
    for kind in ['images', 'fonts', 'sounds']:
        checks['all_'+kind+'_packed'] = bool(details['assets'][kind]) and all(x['packed'] for x in details['assets'][kind])

    ribs = find('ARCH • 重复矩形框架')
    if ribs and ribs.type == 'MESH':
        sizes = [max(v.co[k] for v in ribs.data.vertices)-min(v.co[k] for v in ribs.data.vertices) for k in [0, 2]]
        details['tunnel_cross_section'] = {'actual_rib_mesh_XZ_extent_m': sizes, 'ratio': sizes[0]/sizes[1],
                                          'note': 'Outer rib extents include unequal trim margins; read from local mesh, not configuration.'}
        checks['tunnel_near_square'] = .9 <= sizes[0]/sizes[1] <= 1.1
    else:
        checks['tunnel_near_square'] = False

    groups = sorted([o for o in scene.objects if re.match(r'^CG_\d\d • ', o.name)], key=lambda o: o.name)
    group_reports, materials = [], {}
    for index, group in enumerate(groups):
        shards = [o for o in group.children if re.match(r'^CG_\d\d_SHARD_', o.name)]
        # Encounter from config is an inspection time, not a claimed measured result.
        time = config['cg_encounters'][index][1] if index < len(config['cg_encounters']) else 11
        scene.frame_set(1+int(round(time*scene.render.fps)))
        depths = [o.location.y for o in shards]
        summary = geometry_summary(shards)
        summary.update({'group': group.name, 'inspection_seconds': time,
                        'actual_local_depth_span_m': max(depths)-min(depths) if depths else 0,
                        'independent_motion': bool(shards) and all(animated_paths(o, ['location', 'rotation_euler']) for o in shards)})
        group_reports.append(summary)
        for o in shards:
            if o.data.materials:
                m = o.data.materials[0]
                materials.setdefault(m.name, surface(m))
    details['CG_groups'] = group_reports
    details['CG_materials'] = list(materials.values())
    checks['ten_CG_groups_each_144_shards'] = len(groups) == len(config['cg_encounters']) == 10 and all(r['count'] == 144 for r in group_reports)
    checks['CG_closed_thick_bevelled_UV_solids'] = bool(group_reports) and all(r['all_closed_textured_solids'] for r in group_reports)
    checks['CG_nonplanar_depth_over_1m_each'] = bool(group_reports) and all(r['actual_local_depth_span_m'] > 1 for r in group_reports)
    checks['CG_individual_native_motion'] = bool(group_reports) and all(r['independent_motion'] for r in group_reports)
    checks['CG_source_UV_coverage'] = bool(group_reports) and all(abs(r['summed_front_uv_area']-1) < 1e-5 for r in group_reports)
    checks['CG_connected_physical_image_materials'] = len(materials) == 10 and all(m['physical_connected_surface'] for m in materials.values())
    checks['CG_actual_texture_sizes_2k'] = len(materials) == 10 and all(m['images'] and all(i['size'] == [2560, 1440] for i in m['images']) for m in materials.values())
    micro = [o for o in scene.objects if o.name.startswith('CG_MICRO_')]
    details['micro_debris'] = geometry_summary(micro)
    details['micro_debris']['independent_motion'] = bool(micro) and all(animated_paths(o, ['location', 'rotation_euler']) for o in micro)
    details['micro_debris']['uses_CG_material'] = bool(micro) and all(o.data.materials and o.data.materials[0].name in materials for o in micro)
    checks['980_volumetric_image_micro_shards'] = (len(micro) == 980 and details['micro_debris']['all_closed_textured_solids'] and details['micro_debris']['uses_CG_material'])
    checks['micro_individual_native_motion'] = details['micro_debris']['independent_motion']

    shake, yaw, cam = find('CTRL_04'), find('CTRL_03'), find('CAM • Tunnel')
    details['shake'] = {'name': shake.name if shake else None, 'curves': animation(shake) if shake else [],
                        'parent': shake.parent.name if shake and shake.parent else None,
                        'camera_parent': cam.parent.name if cam and cam.parent else None}
    checks['independent_shake_parent_chain'] = bool(shake and yaw and cam and shake.parent == yaw and cam.parent == shake)
    checks['shake_native_location_and_rotation_keys'] = bool(shake and animated_paths(shake, ['location', 'rotation_euler']))
    controls = [find('CTRL_0'+str(i)) for i in [1, 2, 3, 4]]
    checks['four_native_controls'] = all(o and curves(o) for o in controls)

    opening, background = find('CAM • Opening'), find('CTRL • 开头背景纵深')
    samples = []
    if opening and background:
        for frame in [1, 36, 81, 118, 121]:
            scene.frame_set(frame)
            direction = opening.matrix_world.to_quaternion() @ Vector((0, 0, -1))
            samples.append({'frame': frame, 'camera_y': opening.matrix_world.translation.y,
                            'forward_y': direction.y,
                            'target_distance': (background.matrix_world.translation-opening.matrix_world.translation).length,
                            'lens_mm': opening.data.lens})
    details['opening_push_in'] = samples
    checks['opening_moves_forward_plus_Y_at_fixed_focal_length'] = (len(samples) == 5 and
        all(b['camera_y'] > a['camera_y'] and b['target_distance'] < a['target_distance'] for a, b in zip(samples, samples[1:])) and
        all(r['forward_y'] > .99 and abs(r['lens_mm']-samples[0]['lens_mm']) < 1e-6 for r in samples))
    petals = [o for o in scene.objects if o.name.startswith('WIPE_V2_PETAL_')]
    details['petals'] = {'count': len(petals), 'clusters': len({o.parent.name for o in petals if o.parent}),
                        'curved_shells': bool(petals) and all(len(o.data.polygons) > 30 and
                         max(v.co.y for v in o.data.vertices)-min(v.co.y for v in o.data.vertices) > .01 and
                         any(m.type == 'SOLIDIFY' and m.thickness > 0 for m in o.modifiers) for o in petals)}
    checks['clustered_curved_petal_shells'] = len(petals) >= 100 and details['petals']['clusters'] >= 5 and details['petals']['curved_shells']

    finale = sorted([o for o in scene.objects if o.name.startswith('FINALE_SHARD_')], key=lambda o: o.name)
    edges = [o for o in scene.objects if o.name.startswith('FINALE_EDGE_')]
    root = find('CTRL • 片尾整体缩放')
    scene.frame_set(451)
    data = geometry_summary(finale)
    data['edge_count'] = len(edges)
    data['invalid_edges'] = [o.name for o in edges if not edge_matches_shard(o)]
    data['uncovered_UV_fraction'] = 1-data['summed_front_uv_area']
    checks['finale_162_closed_glass_shards'] = len(finale) == 162 and data['all_closed_textured_solids']
    checks['finale_edge_per_parent_shard_geometry'] = (len(edges) == len(finale) == 162 and not data['invalid_edges'] and
        len({o.parent.name for o in edges if o.parent}) == len(finale))
    checks['finale_missing_image_area'] = .001 < data['uncovered_UV_fraction'] < .01
    checks['finale_assembly_native_motion'] = bool(finale) and all(animated_paths(o, ['location', 'rotation_euler']) for o in finale)
    if finale and root:
        root_inverse = root.matrix_world.inverted()
        points = [root_inverse @ o.matrix_world @ v.co for o in finale for v in o.data.vertices]
        width = max(v.x for v in points)-min(v.x for v in points)
        height = max(v.z for v in points)-min(v.z for v in points)
        deps = bpy.context.evaluated_depsgraph_get()
        probes = [('inside_impact', .361, .348), ('outside_left', .310, .348),
                  ('outside_right', .415, .348), ('outside_above', .361, .435), ('outside_below', .361, .260)]
        data['ray_probes'] = [{'label': label, 'uv': [u, v], 'glass_hits': ray_hits(finale, root, u, v, width, height, deps)}
                              for label, u, v in probes]
        checks['finale_actual_empty_center_surrounded_by_glass'] = not data['ray_probes'][0]['glass_hits'] and all(r['glass_hits'] for r in data['ray_probes'][1:])
        data['material'] = surface(finale[0].data.materials[0])
        checks['finale_physical_connected_image_surface'] = data['material']['physical_connected_surface']
        checks['finale_repaired_white_hair_source_selected'] = bool(data['material']['images']) and all('background-repaired-v2' in i['filepath'] for i in data['material']['images'])
    else:
        checks['finale_actual_empty_center_surrounded_by_glass'] = False
        checks['finale_physical_connected_image_surface'] = False
        checks['finale_repaired_white_hair_source_selected'] = False
    details['finale'] = data
    lights = [o for o in scene.objects if o.type == 'LIGHT' and o.name.startswith('FINALE v2 • 组装反射光')]
    details['finale_lights'] = [{'name': o.name, 'type': o.data.type, 'animation': animation(o.data)} for o in lights]
    checks['finale_animated_area_reflections'] = len(lights) >= 3 and all(o.data.type == 'AREA' and animated_paths(o.data, ['energy']) for o in lights)
    checks['blend_file_unchanged'] = before == digest(path)
    return {'source_file': str(path), 'source_sha256': before,
            'status': 'structural_pass' if all(checks.values()) else 'structural_fail',
            'checks': checks, 'measurements': details,
            'visual_acceptance': 'pending',
            'limits': ['This audit neither renders nor watches animation and does not validate resemblance.',
                       'Thickness, depth, topology and shader connectivity cannot prove visible reflections or image readability.',
                       'Repaired artwork selection does not establish correct hair anatomy or painting.',
                       'Counts and numeric tolerances are implementation targets, not recovered reference authoring parameters.',
                       'Read-only process frame changes are not saved; the source file hash is compared before and after.']}


def main():
    args_in = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blend', type=Path, default=P/'BABEL_Reconstruction_v2_delivery.blend')
    parser.add_argument('--output', type=Path, default=P/'qa/rework-v2-audit.json')
    args = parser.parse_args(args_in)
    path = args.blend.resolve()
    try:
        result = audit(path) if path.exists() else {'status': 'pending', 'source_file': str(path),
            'reason': 'Saved V2 project does not exist yet.', 'checks': {}, 'visual_acceptance': 'pending'}
    except Exception as exc:
        result = {'status': 'audit_error', 'source_file': str(path), 'error': str(exc),
                  'traceback': traceback.format_exc(), 'checks': {}, 'visual_acceptance': 'pending'}
    result['recorded_at_utc'] = datetime.now(timezone.utc).isoformat()
    result['audit_script_sha256'] = digest(Path(__file__))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(args.output), 'status': result['status'],
                      'failed_checks': [k for k, v in result.get('checks', {}).items() if not v]}, ensure_ascii=False))
    if result['status'] != 'structural_pass':
        raise RuntimeError('V2 audit did not pass: '+result['status']+'; see '+str(args.output))


if __name__ == '__main__':
    main()
