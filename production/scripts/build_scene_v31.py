"""Apply verified optical refinements to the preserved V3 baseline.

Blender --background --python-exit-code 1 --python scripts/build_scene_v31.py
Creates a separate project; refuses to overwrite either input or existing output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'scripts'))
from refine_hero_optics_v31 import apply as hero_apply
from refine_finale_optics_v31 import apply as finale_apply


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=P/'BABEL_Reconstruction_v3.blend')
    ap.add_argument('--output', type=Path, default=P/'BABEL_Reconstruction_v3_1.blend')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    src, dst = args.input.resolve(), args.output.resolve()
    if src == dst or dst.exists():
        raise FileExistsError('Choose a new output path; input and existing projects are preserved.')
    before = sha(src)
    bpy.ops.wm.open_mainfile(filepath=str(src))
    scene = next(s for s in bpy.data.scenes if s.name.startswith('BABEL V3'))
    bpy.context.window.scene = scene
    report = {'input': str(src), 'baseline_sha256': before,
              'hero': hero_apply(scene), 'finale': finale_apply(scene)}
    scene['production_version'] = 'V3.1'
    scene['acceptance_status'] = 'Read qa/acceptance-v31.md; building does not certify visual acceptance.'
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 64
    scene.render.use_sequencer = False
    scene.render.filepath = '//renders/v31-user/'
    scene.frame_set(260)
    for txt in bpy.data.texts:
        if txt.name.startswith('START HERE'):
            body = txt.as_string().replace('README-V3.md', 'README-V3.1.md')
            txt.clear()
            txt.write(body + '\n\nV3.1: physical hero fracture rim reflections and local finale reflection decay.\n'
                'Native geometry, UVs, lights, cameras and keyframes remain editable.\n'
                'Baseline V3 is preserved. No rigid-body/stress simulation is claimed.\n'
                'Reference is review evidence only. See qa/acceptance-v31.md for actual tests and residual differences.\n')
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    report.update(output=str(dst), output_sha256=sha(dst), baseline_unchanged=sha(src)==before,
                  author_frames=496, author_fps=25, output_size=[2560,1440],
                  visual_acceptance='Not determined by construction; requires rendered comparison and playback.')
    assert report['baseline_unchanged']
    (P/'qa/build-manifest-v31.json').write_text(json.dumps(report,ensure_ascii=False,indent=2), encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    main()
