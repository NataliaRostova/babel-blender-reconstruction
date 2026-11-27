"""Read-only structural/continuity audit of a saved V3 scene; never visual approval.

Run with Blender --background --python-exit-code 1 --python this_script.py --
    --blend PATH --output PATH
No build, render or .blend save occurs. Temporary frame changes affect this
background process only. Projection counts are bounding-box diagnostics, not
occlusion-aware image segmentation or a substitute for watching the animation.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

P = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def author_frame(n):
    return (5*n+3)//6+1


def curves(owner):
    ad = getattr(owner, 'animation_data', None)
    if not ad or not ad.action:
        return []
    action = ad.action
    if getattr(action, 'is_action_legacy', False):
        return list(action.fcurves)
    slot = getattr(ad, 'action_slot', None)
    result = []
    if slot:
        for layer in action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot)
                if bag:
                    result.extend(bag.fcurves)
    return result


def active_camera(scene, frame):
    markers = [m for m in scene.timeline_markers if m.camera and m.frame <= frame]
    return max(markers, key=lambda m: m.frame).camera if markers else scene.camera


def group_of(obj):
    name = obj.name
    if re.match(r'CG_\d\d_SHARD_', name):
        return name[:5]
    if name.startswith('HERO_') and 'SHARD_' in name:
        return 'hero'
    if name.startswith('FINALE') and 'SHARD_' in name:
        return 'finale'
    return None


def projection(scene, cam, obj):
    center = obj.matrix_world.translation
    points = [world_to_camera_view(scene, cam, obj.matrix_world @ Vector(v))
              for v in obj.bound_box]
    positive = [p for p in points if p.z > cam.data.clip_start]
    center_depth = -(cam.matrix_world.inverted() @ center).z
    if not positive:
        return {'intersects': False, 'center_depth_m': center_depth}
    xs, ys = [p.x for p in positive], [p.y for p in positive]
    bounds = [min(xs), min(ys), max(xs), max(ys)]
    intersects = bounds[2] >= 0 and bounds[0] <= 1 and bounds[3] >= 0 and bounds[1] <= 1
    return {'intersects': intersects, 'center_depth_m': center_depth,
            'screen_bbox_normalized': bounds,
            'partially_crosses_camera_plane': len(positive) != len(points)}


def geometry(obj):
    mesh = obj.data
    edges = Counter()
    directed = Counter()
    for face in mesh.polygons:
        ids = list(face.vertices)
        for a, b in zip(ids, ids[1:]+ids[:1]):
            edges[tuple(sorted((a, b)))] += 1
            directed[(a, b)] += 1
    mesh.calc_loop_triangles()
    volume = abs(sum(mesh.vertices[t.vertices[0]].co.dot(
        mesh.vertices[t.vertices[1]].co.cross(mesh.vertices[t.vertices[2]].co))
        for t in mesh.loop_triangles)/6)
    thickness = max(v.co.y for v in mesh.vertices)-min(v.co.y for v in mesh.vertices)
    return {'object': obj.name, 'closed': bool(edges) and all(n == 2 for n in edges.values()),
            'winding_consistent': all(directed[(a, b)] == directed[(b, a)] for a, b in edges),
            'volume_m3': volume, 'local_y_extent_m': thickness,
            'has_uv': bool(mesh.uv_layers),
            'bevel_render_enabled': any(m.type == 'BEVEL' and m.show_render and m.width > 0
                                       for m in obj.modifiers),
            'material_slots': len(mesh.materials)}


def audit(path):
    before = digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'))
    bpy.context.window.scene = scene
    checks, details = {}, {}
    shards = [o for o in scene.objects if o.type == 'MESH' and group_of(o)]
    tunnel = [o for o in shards if group_of(o).startswith('CG_')]
    finale = [o for o in shards if group_of(o) == 'finale']
    hero = [o for o in shards if group_of(o) == 'hero']
    details['scene'] = {'name': scene.name, 'fps': scene.render.fps,
                        'resolution': [scene.render.resolution_x, scene.render.resolution_y],
                        'resolution_percentage': scene.render.resolution_percentage,
                        'frames': [scene.frame_start, scene.frame_end],
                        'object_count': len(scene.objects)}
    checks['saved_native_1440p'] = (scene.render.resolution_x, scene.render.resolution_y,
                                    scene.render.resolution_percentage) == (2560, 1440, 100)
    checks['25fps_496_author_frames'] = scene.render.fps == 25 and scene.frame_start == 1 and scene.frame_end == 496
    checks['no_runtime_frame_handlers'] = not bpy.app.handlers.frame_change_pre and not bpy.app.handlers.frame_change_post

    cameras = {}
    for n in range(450, 481):
        frame = author_frame(n)
        cam = active_camera(scene, frame)
        cameras[str(n)] = cam.name if cam else None
    details['camera_450_480'] = cameras
    checks['same_camera_450_through_480'] = len(set(cameras.values())) == 1 and None not in cameras.values()

    # Every reference frame is checked for visibility flips. A hide is unsafe
    # only if the same object overlapped the image immediately before it.
    visibility_events, unsafe_hides = [], []
    previous = {}
    tracked = tunnel+finale
    for n in range(252, 481):
        frame = author_frame(n)
        scene.frame_set(frame)
        cam = active_camera(scene, frame)
        hidden = {o.name: bool(o.hide_render) for o in tracked}
        changed = [o for o in tracked if o.name in previous and hidden[o.name] != previous[o.name]]
        if changed:
            for o in changed:
                event = {'reference_frame': n, 'object': o.name, 'group': group_of(o),
                         'hidden_now': hidden[o.name]}
                visibility_events.append(event)
                if hidden[o.name]:
                    scene.frame_set(author_frame(n-1))
                    prev_cam = active_camera(scene, author_frame(n-1))
                    bbox = projection(scene, prev_cam, o)
                    scene.frame_set(frame)
                    if bbox['intersects']:
                        unsafe_hides.append({**event, 'prior_projection': bbox})
        previous = hidden
    details['visibility_events_252_480'] = visibility_events
    details['unsafe_visible_to_hidden'] = unsafe_hides
    checks['no_on_screen_shard_hidden_252_480'] = bool(tracked) and not unsafe_hides
    checks['no_visibility_flip_312_313'] = not any(e['reference_frame'] in [312, 313] for e in visibility_events)

    flags = {}
    for n in [420, 444, 450, 452, 456, 460, 464, 480]:
        scene.frame_set(author_frame(n))
        flags[str(n)] = {'finale_total': len(finale),
                         'finale_render_enabled': sum(not o.hide_render for o in finale),
                         'architecture_render_enabled': sum(not o.hide_render for o in scene.objects if o.name.startswith('ARCH'))}
    details['finale_early_presence_flags'] = flags
    checks['finale_geometry_enabled_before_assembly'] = bool(finale) and flags['420']['finale_render_enabled'] == len(finale)
    checks['tunnel_not_hidden_at_456_or_460'] = all(flags[str(n)]['architecture_render_enabled'] > 0 for n in [456, 460])

    projected = []
    for n in [243, 257, 263, 275, 287, 299, 312, 313, 330, 348, 360, 380, 400, 420, 440, 450, 452, 456, 460, 464, 480]:
        scene.frame_set(author_frame(n))
        cam = active_camera(scene, scene.frame_current)
        groups = {}
        for o in shards:
            g = groups.setdefault(group_of(o), {'render_enabled': 0, 'projected_bbox_count': 0,
                                                'camera_depths_m': [], 'projected_names': []})
            if o.hide_render:
                continue
            g['render_enabled'] += 1
            p = projection(scene, cam, o)
            if p['intersects']:
                g['projected_bbox_count'] += 1
                g['camera_depths_m'].append(p['center_depth_m'])
                g['projected_names'].append(o.name)
        for g in groups.values():
            depths = g.pop('camera_depths_m')
            g['projected_camera_depth_range_m'] = [min(depths), max(depths)] if depths else None
            g['depth_bands_m'] = {label: sum(lo <= d < hi for d in depths)
                                 for label, lo, hi in [('near_0_4', 0, 4), ('mid_4_12', 4, 12), ('far_12_plus', 12, float('inf'))]}
        projected.append({'reference_frame': n, 'camera': cam.name, 'groups': groups})
    details['projected_diagnostics'] = projected
    details['projection_limit'] = 'Bounding boxes can intersect even when polygons are offscreen, clipped or occluded. Counts/depth bands are diagnostics only; no visual pass is inferred.'

    scene.frame_set(author_frame(263))
    geometry_data = [geometry(o) for o in shards]
    failures = [g for g in geometry_data if not(g['closed'] and g['winding_consistent'] and
                g['volume_m3'] > 1e-12 and g['local_y_extent_m'] > 0 and g['has_uv'])]
    details['glass_geometry'] = {'groups': dict(Counter(group_of(o) for o in shards)),
                                'failures': failures,
                                'local_y_extents_m': [min((g['local_y_extent_m'] for g in geometry_data), default=0),
                                                      max((g['local_y_extent_m'] for g in geometry_data), default=0)],
                                'bevel_render_enabled_count': sum(g['bevel_render_enabled'] for g in geometry_data)}
    checks['hero_tunnel_finale_closed_textured_solids'] = bool(hero) and bool(tunnel) and bool(finale) and not failures
    details['dark_curve_objects'] = [{'name': o.name, 'bevel_depth': o.data.bevel_depth}
                                    for o in scene.objects if o.type == 'CURVE' and
                                    any(s in o.name for s in ['HERO_V2_SEAM', 'HERO_V3_SEAM', 'FINALE_EDGE'])]

    motes = [o for o in scene.objects if o.name.startswith('HERO_V3_MOTE_')]
    scene.frame_set(author_frame(180))
    details['hero_motes'] = {'total': len(motes), 'render_enabled_at_180': sum(not o.hide_render for o in motes),
                            'animated_location_count': sum(any(fc.data_path == 'location' and len(fc.keyframe_points) > 1 for fc in curves(o)) for o in motes)}
    checks['hero_motes_present_and_animated'] = bool(motes) and details['hero_motes']['animated_location_count'] == len(motes) and details['hero_motes']['render_enabled_at_180'] > 0
    volumes = []
    for o in scene.objects:
        if o.type != 'MESH':
            continue
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:
                continue
            outputs = [n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
            if any(n.inputs['Volume'].is_linked for n in outputs):
                volumes.append({'object': o.name, 'material': mat.name})
    details['connected_volume_objects'] = volumes
    checks['connected_volume_layer_present'] = bool(volumes)

    assets = []
    for kind, datablocks in [('image', bpy.data.images), ('font', bpy.data.fonts), ('sound', bpy.data.sounds)]:
        for block in datablocks:
            filepath = getattr(block, 'filepath', '')
            if not filepath or filepath == '<builtin>' or (kind == 'image' and block.source not in ['FILE', 'MOVIE', 'SEQUENCE']):
                continue
            packed = bool(getattr(block, 'packed_file', None))
            resolved = Path(bpy.path.abspath(filepath, library=block.library))
            assets.append({'kind': kind, 'name': block.name, 'filepath': filepath,
                           'packed': packed, 'external_exists': resolved.is_file(),
                           'available': packed or resolved.is_file()})
    details['assets'] = assets
    checks['all_referenced_assets_available'] = bool(assets) and all(a['available'] for a in assets)
    checks['all_referenced_assets_packed'] = bool(assets) and all(a['packed'] for a in assets)
    after = digest(path)
    checks['blend_unchanged_by_audit'] = before == after
    return {'created_utc': datetime.now(timezone.utc).isoformat(), 'blend': str(path),
            'sha256': before, 'checks': checks, 'all_structural_checks_pass': all(checks.values()),
            'visual_acceptance': 'NOT DETERMINED. Requires actual rendered frame and continuous playback review.',
            'details': details}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--blend', type=Path, default=P/'BABEL_Reconstruction_v3.blend')
    ap.add_argument('--output', type=Path, default=P/'qa/v3-continuity-audit.json')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    result = audit(args.blend.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(args.output), 'sha256': result['sha256'],
                      'checks': result['checks'], 'visual_acceptance': result['visual_acceptance']}, ensure_ascii=False))
    if not result['all_structural_checks_pass']:
        raise SystemExit(1)
