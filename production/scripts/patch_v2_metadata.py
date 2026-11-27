"""After rendering, repair only relocatable output paths and the embedded guide.

Run with Blender --background --python-exit-code 1 --python this_script.py --
    --blend BABEL_Reconstruction_v2_delivery.blend
The normal default is the V2 file next to this project's scripts directory.
--check-only lists proposed fields without saving or writing an audit report.
No scene construction, rendering, frame change, or material/animation edit occurs.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import bpy

P = Path(__file__).resolve().parents[1]


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def plain(value):
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, bpy.types.ID):
        return [value.bl_rna.identifier, value.name_full]
    if isinstance(value, set):
        return sorted(value)
    try:
        return [plain(item) for item in value]
    except TypeError:
        return getattr(value, 'name', value.bl_rna.identifier)


def scalar_rna(block):
    # Ignore UI/computed properties; record all authored scalar/array properties.
    result = {}
    for prop in block.bl_rna.properties:
        if prop.is_readonly or prop.type in {'POINTER', 'COLLECTION'}:
            continue
        try:
            result[prop.identifier] = plain(getattr(block, prop.identifier))
        except (AttributeError, TypeError, ValueError):
            continue
    return result


def fingerprint(ignore_scale_for=None, record_sink=None):
    """Guard render-critical data before/after the explicitly allowed edits.

    This records authored geometry/UVs, transforms, camera/light optics, node
    values/connections and full action control points. It is not visual QA.
    """
    digest = hashlib.sha256()

    def record(kind, name, data):
        if record_sink is not None:
            record_sink[(kind,name)] = data
        digest.update(json.dumps([kind, name, data], sort_keys=True,
                                 ensure_ascii=False).encode('utf-8'))
        digest.update(b'\n')

    for ob in bpy.data.objects:
        properties = scalar_rna(ob)
        if ob.name == ignore_scale_for:
            properties['scale'] = 'excluded; scale is checked separately'
            for derived in ['matrix_basis','matrix_local','matrix_world','dimensions']:
                properties.pop(derived,None)
        record('object', ob.name, [properties, plain(ob.parent), plain(ob.data),
            plain(ob.matrix_parent_inverse),
            [plain(slot.material) for slot in ob.material_slots],
            [scalar_rna(m) for m in ob.modifiers],
            [scalar_rna(c) for c in ob.constraints]])
    for mesh in bpy.data.meshes:
        record('mesh', mesh.name, [[plain(v.co) for v in mesh.vertices],
            [list(edge.vertices) for edge in mesh.edges],
            [[list(p.vertices), p.material_index, p.use_smooth] for p in mesh.polygons],
            [[uv.name, [plain(p.uv) for p in uv.data]] for uv in mesh.uv_layers]])
    for curve in bpy.data.curves:
        record('curve', curve.name, [scalar_rna(curve), [
            [scalar_rna(spline), [scalar_rna(p) for p in spline.points],
             [scalar_rna(p) for p in spline.bezier_points]] for spline in curve.splines]])
    for blocks in [bpy.data.cameras, bpy.data.lights, bpy.data.materials, bpy.data.worlds]:
        for block in blocks:
            record(block.bl_rna.identifier, block.name, scalar_rna(block))
    trees = list(bpy.data.node_groups)
    trees += [owner.node_tree for blocks in [bpy.data.materials, bpy.data.worlds]
              for owner in blocks if owner.node_tree]
    for tree in trees:
        record('nodes', tree.name, [
            [[n.name, n.bl_idname, scalar_rna(n),
              plain(getattr(n, 'image', None)), plain(getattr(n, 'node_tree', None)),
              [scalar_rna(s) for s in n.inputs], [scalar_rna(s) for s in n.outputs]]
             for n in tree.nodes],
            [[link.from_node.name, link.from_socket.identifier,
              link.to_node.name, link.to_socket.identifier] for link in tree.links]])
    for action in bpy.data.actions:
        found = []
        if getattr(action, 'is_action_legacy', False):
            found = list(action.fcurves)
        else:
            for layer in action.layers:
                for strip in layer.strips:
                    for slot in action.slots:
                        bag = strip.channelbag(slot)
                        if bag:
                            found.extend(bag.fcurves)
        record('action', action.name, [[scalar_rna(fc),
            [scalar_rna(point) for point in fc.keyframe_points],
            [scalar_rna(point) for point in fc.sampled_points],
            [scalar_rna(modifier) for modifier in fc.modifiers]] for fc in found])
    for scene in bpy.data.scenes:
        record('scene', scene.name, [plain(scene.camera), scene.frame_current,
            scene.frame_start, scene.frame_end, scene.render.fps,
            scene.render.resolution_x, scene.render.resolution_y,
            [[m.name, m.frame, plain(m.camera)] for m in scene.timeline_markers]])
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blend', type=Path, default=P/'BABEL_Reconstruction_v2_delivery.blend')
    parser.add_argument('--report', type=Path, default=P/'qa/metadata-patch-v2.json')
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    path = args.blend.resolve()
    before_hash = file_hash(path)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    changes = []
    for scene in bpy.data.scenes:
        old = scene.render.filepath
        if old and not old.startswith('//'):
            # Expected assets/titles[-v2] paths are inside the blend directory.
            # Refuse unrelated destinations instead of silently redirecting them.
            absolute = Path(bpy.path.abspath(old)).resolve()
            absolute.relative_to(path.parent)
            new = bpy.path.relpath(str(absolute), start=str(path.parent))
            changes.append({'id': 'SCENE', 'name': scene.name,
                            'field': 'render.filepath', 'before': old, 'after': new})
    for text in bpy.data.texts:
        if text.name.startswith('START HERE'):
            old = text.as_string()
            new = old.replace('Documentation: README.md', 'Documentation: README-V2.md')
            if old != new:
                changes.append({'id': 'TEXT', 'name': text.name,
                                'field': 'body', 'before': old, 'after': new})
    if args.check_only:
        print(json.dumps({'mode': 'check_only', 'sha256': before_hash,
                          'proposed_field_changes': changes}, ensure_ascii=False, indent=2))
        return
    before_state = fingerprint()
    for change in changes:
        if change['id'] == 'SCENE':
            bpy.data.scenes[change['name']].render.filepath = change['after']
        else:
            text = bpy.data.texts[change['name']]
            text.clear()
            text.write(change['after'])
    after_state = fingerprint()
    if before_state != after_state:
        raise RuntimeError('Render-critical data fingerprint changed; refusing to save')
    if changes:
        bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False)
    report = {'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_file': str(path), 'before_sha256': before_hash,
        'after_sha256': file_hash(path), 'field_changes': changes,
        'render_critical_fingerprint_before': before_state,
        'render_critical_fingerprint_after': after_state,
        'render_critical_fingerprint_unchanged': before_state == after_state,
        'scope': 'Only scene render output paths and embedded documentation name were assigned.',
        'visual_acceptance': 'Not assessed. Existing render remains applicable because render-critical data was unchanged.'}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'report': str(args.report), 'field_changes': len(changes),
                      'before_sha256': before_hash, 'after_sha256': report['after_sha256']}, indent=2))


if __name__ == '__main__':
    main()
