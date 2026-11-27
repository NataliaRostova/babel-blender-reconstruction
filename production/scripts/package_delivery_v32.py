"""Package V3.2 source and existing evidence; never infer a visual QA pass.

python scripts/package_delivery_v32.py --check-only  # read-only inventory
python scripts/package_delivery_v32.py              # requires completed media
python scripts/package_delivery_v32.py --verify deliverables/BABEL_v3_2_editable_package.zip
This script does not render, modify Blender files or fabricate missing evidence.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

P = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = 'BABEL_V32'
REQUIRED = [
    'BABEL_Reconstruction_v3_2.blend', 'BABEL_Reconstruction_v3_1.blend', 'BABEL_Reconstruction_v3.blend',
    'Render-V3.2.ps1', 'Render-V3.1.ps1', 'Render-V3.ps1',
    'README-V3.2.md', 'README-V3.1.md', 'README-V3.md', 'README-V2.md',
    'deliverables/BABEL_v3_2_1440p.mp4', 'deliverables/BABEL_v3_1_1440p.mp4', 'deliverables/BABEL_v3_1440p.mp4',
    'config/scene-v3.json', 'assets/audio/reference_mix.m4a', 'assets/reference/EXAMPLE.mp4',
    'knowledge/graph.json', 'docs/rework-v3.md',
]
SCRIPTS = [
    'build_scene_v32.py', 'refine_finale_glass_v32.py', 'fix_finale_ellipse_v32.py', 'validate_v32_prefix.py',
    'build_scene_v31.py', 'refine_hero_optics_v31.py', 'refine_finale_optics_v31.py',
    'build_scene_v3.py', 'prepare_v3_build.py', 'build_scene_v2.py',
    'rework_opening.py', 'rework_tunnel.py', 'rework_finale.py',
    'rework_opening_v3.py', 'rework_tunnel_v3.py', 'rework_finale_v3.py',
    'refine_v2_petals.py', 'refine_finale_v3.py', 'render_sequence.py',
    'render_probes_v3.py', 'encode_video.py', 'serve_review.py',
    'upscale_assets.py', 'validate_v3_continuity.py', 'validate_video_v2.py',
    'validate_portability_v32.py', 'validate_edit_v31.py', 'patch_v2_metadata.py', 'package_delivery_v32.py',
    'compare_probes_v3.py', 'compare_video_v31.py',
]
QA_EXPECTED = [
    'acceptance-v32.md', 'video-audit-v32.json', 'v32-continuity-audit.json',
    'browser-v32.json', 'browser-v32.png', 'review-v32.html',
    'portability-v32.json', 'render-provenance-v32.json', 'delivery-version-v32.json',
    'frame-map.json', 'upscale-audit.json', 'build-manifest-v32.json',
    'edit-persistence-v32.json', 'prefix-v32.json',
]
QA_OPTIONAL = ['acceptance-v3.md', 'acceptance-v31.md', 'render-v32-full.log', 'render-v32-tail.log', 'render-v32-resume.log', 'encode-v32.log',
               'v32-ellipse-fixed/report.json', 'v32-ellipse-isolate/baseline.png', 'v32-ellipse-isolate/no-walls.png', 'v32-ellipse-isolate/no-newdisk.png']
# Explicit formats only; never collect candidate/test blends or full render caches.
QA_PATTERNS = ['render-v32*.json', 'v32-final-comparison/comparison-*.jpg',
               'v32-final-comparison/left-roi.json', 'browser-v32-*.png', 'v32-ellipse-fixed/compare-*.jpg']
SCRIPT_OPTIONAL = ['compare_video_v32.py', 'encode_video_v32.py']
SKIP_PARTS = {'__pycache__', '.git', '.pytest_cache', '.npm-cache', 'node_modules'}
SKIP_SUFFIXES = {'.pyc', '.pyo', '.tmp', '.part', '.blend1', '.blend2'}


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def safe_relative(path):
    if path.is_symlink():
        raise ValueError('Symbolic links are not packaged: '+str(path))
    resolved = path.resolve()
    try:
        relative = resolved.relative_to(P.resolve())
    except ValueError as exc:
        raise ValueError('Source outside project root: '+str(path)) from exc
    if any(part in SKIP_PARTS for part in relative.parts) or resolved.suffix.lower() in SKIP_SUFFIXES:
        return None
    return relative.as_posix()


def select_files():
    selected = set()
    required = REQUIRED + ['scripts/'+name for name in SCRIPTS] + ['qa/'+name for name in QA_EXPECTED]
    missing = [relative for relative in required if not (P/relative).is_file()]
    selected.update(P/relative for relative in required if (P/relative).is_file())
    selected.update(P/'scripts'/name for name in SCRIPT_OPTIONAL if (P/'scripts'/name).is_file())
    # These directories preserve originals, generated-asset provenance and the
    # source tree used by relative Path(__file__) based build/render scripts.
    for root in ['assets', 'config', 'docs', 'knowledge', 'skills']:
        selected.update(path for path in (P/root).rglob('*') if path.is_file())
    for name in QA_EXPECTED + QA_OPTIONAL:
        if (P/'qa'/name).is_file():
            selected.add(P/'qa'/name)
    for pattern in QA_PATTERNS:
        selected.update((P/'qa').glob(pattern))
    dependencies = P/'tools/dependencies.json'
    if dependencies.is_file():
        selected.add(dependencies)
    selected.update(p for p in (P/'tools/docs').rglob('*') if p.is_file())
    selected.update(p for p in (P/'tools/vendor').rglob('*') if p.is_file() and
                    p.name.lower() in {'license', 'license.md', 'license.txt', 'readme.md'})
    safe = {}
    for path in sorted(selected):
        relative = safe_relative(path)
        if relative:
            safe[relative] = path
    return safe, missing


def safe_archive_path(name):
    path = PurePosixPath(name)
    return (not path.is_absolute() and len(path.parts) >= 2 and
            path.parts[0] == ARCHIVE_ROOT and all(part not in {'..', ''} for part in path.parts) and
            '\\' not in name and ':' not in name)


def verify_archive(path):
    """Verify archive bytes and all hashes without extracting or trusting paths."""
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or not all(safe_archive_path(n) for n in names):
            raise ValueError('Unsafe or duplicate ZIP entries')
        manifest_name = ARCHIVE_ROOT+'/manifest-v32.json'
        manifest = json.loads(archive.read(manifest_name))
        expected = {ARCHIVE_ROOT+'/'+entry['path']: entry for entry in manifest['files']}
        if set(names) != set(expected) | {manifest_name}:
            raise ValueError('ZIP entries differ from the manifest')
        for name, entry in expected.items():
            if not safe_archive_path(name):
                raise ValueError('Unsafe manifest path: '+name)
            info = archive.getinfo(name)
            with archive.open(info) as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            if info.file_size != entry['bytes'] or actual != entry['sha256']:
                raise ValueError('Archive size/hash mismatch: '+name)
        if archive.testzip() is not None:
            raise ValueError('Archive CRC failed')
    return {'archive_integrity': 'verified', 'entries': len(names),
            'manifest_files': len(expected), 'sha256': sha256(path),
            'note': 'CRC and file hashes only. No render, visual, UI-edit or relocated-Blender acceptance is implied.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--verify', type=Path)
    parser.add_argument('--output', type=Path, default=P/'deliverables/BABEL_v3_2_editable_package.zip')
    parser.add_argument('--overwrite', action='store_true', help='Explicitly replace an existing V3.2 archive')
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify_archive(args.verify), ensure_ascii=False, indent=2))
        return
    files, missing = select_files()
    evidence = {'present': [n for n in QA_EXPECTED if (P/'qa'/n).is_file()],
                'not_present': [n for n in QA_EXPECTED if not (P/'qa'/n).is_file()],
                'interpretation': 'Presence is not a pass. Read each evidence file and compare its source hashes.'}
    inventory = {'mode': 'read_only_inventory' if args.check_only else 'package',
                 'files': len(files), 'missing_required': missing, 'QA_evidence': evidence,
                 'excluded': ['V1 blend and video', 'V1 launchers/build/audit scripts and acceptance',
                              'test/probe blends', 'render caches', 'extracted test packages', 'external runtimes']}
    if args.check_only:
        print(json.dumps(inventory, ensure_ascii=False, indent=2))
        return
    if missing:
        raise FileNotFoundError('Cannot package incomplete V3.2 deliverables: '+', '.join(missing))
    output = args.output.resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('Output must use .zip')
    if output.exists() and not args.overwrite:
        raise FileExistsError('Archive already exists; choose a different --output or explicitly use --overwrite')
    manifest = {'schema_version': 1, 'archive_root': ARCHIVE_ROOT,
                'created_at_utc': datetime.now(timezone.utc).isoformat(),
                'path_base': 'All file paths are relative to the extracted BABEL_V32 directory.',
                'external_runtime_requirements': ['Blender 5.2 LTS', 'Python 3.11+', 'FFmpeg'],
                'QA_evidence': evidence,
                'acceptance': 'Packaging does not declare visual or technical project acceptance.',
                'files': [{'path': relative, 'bytes': path.stat().st_size, 'sha256': sha256(path)}
                          for relative, path in sorted(files.items())]}
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix('.zip.tmp')
    if temp.exists():
        raise FileExistsError('Temporary archive already exists: '+str(temp))
    # Entry names never contain local absolute paths. Hash verification detects
    # source files changed concurrently during packaging.
    with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative, path in sorted(files.items()):
            archive.write(path, ARCHIVE_ROOT+'/'+relative)
        archive.writestr(ARCHIVE_ROOT+'/manifest-v32.json', json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    verification = verify_archive(temp)
    temp.replace(output)
    output.with_suffix(output.suffix+'.sha256').write_text(verification['sha256']+'  '+output.name+'\n', encoding='ascii')
    (output.parent/'manifest-v32.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    report = {**verification, 'archive': str(output), 'archive_bytes': output.stat().st_size,
              'recorded_at_utc': datetime.now(timezone.utc).isoformat(), 'QA_evidence': evidence}
    (P/'qa').mkdir(exist_ok=True)
    (P/'qa/package-audit-v32.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
