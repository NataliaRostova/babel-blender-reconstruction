"""Package V2 source and existing evidence; never infer a visual QA pass.

python scripts/package_delivery_v2.py --check-only  # read-only inventory
python scripts/package_delivery_v2.py              # requires completed media
python scripts/package_delivery_v2.py --verify deliverables/BABEL_v2_editable_package.zip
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
ARCHIVE_ROOT = 'BABEL_V2'
REQUIRED = [
    'BABEL_Reconstruction_v2_delivery.blend', 'Render-V2.ps1', 'README-V2.md',
    'deliverables/BABEL_v2_1440p.mp4', 'config/scene-v2.json',
    'assets/audio/reference_mix.m4a', 'assets/reference/EXAMPLE.mp4',
    'knowledge/graph.json', 'docs/rework-v2.md',
]
SCRIPTS = [
    'build_scene_v2.py', 'rework_opening.py', 'rework_tunnel.py', 'rework_finale.py', 'refine_v2_petals.py',
    'render_sequence.py', 'encode_video.py', 'serve_review.py', 'upscale_assets.py',
    'validate_rework_v2.py', 'validate_video_v2.py', 'package_delivery_v2.py',
    'patch_v2_metadata.py', 'make_comparison_v2.py',
    'refine_v2_hero_separation.py', 'validate_portability_v2.py',
]
QA_EXPECTED = [
    'acceptance-v2.md', 'video-audit-v2.json', 'rework-v2-audit.json',
    'browser-v2.json', 'review-v2.html', 'build-manifest-v2.json',
    'finale-v2-topology.json', 'upscale-audit.json',
]
QA_OPTIONAL = [
    'browser-delivery-v2.png',
    'delivery-version-v2.json',
    'browser-qa-v2.json', 'project-audit-v2.json', 'ui-edit-v2.json',
    'ui-edit-persistence-v2.json', 'frame-map.json', 'frame-map-v2.json',
    'comparison-v2.png', 'comparison-v2.jpg', 'visual-review-v2.md',
    'independent-visual-review-v2.md', 'portability-v2.json', 'metadata-patch-v2.json',
    'finale-light-refinement-v2.json', 'unaffected-frame-comparison-v2.json',
    'encode-path-audit-v2.json',
    'comparison-v2-1.jpg', 'comparison-v2-2.jpg', 'comparison-v2-3.jpg', 'comparison-v2.json',
    'hero-separation-refinement-v2.json',
]
# Include report formats only. Never sweep the QA directory: it contains test
# blend files, probes, cache extracts and obsolete V1 acceptance reports.
QA_PATTERNS = ['rework-v2-audit-initial-*.json', 'render-v2*.json',
               'render-final-v2*.json', 'browser-v2*.json', 'ui-v2*.json']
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
    required = REQUIRED + ['scripts/'+name for name in SCRIPTS]
    missing = [relative for relative in required if not (P/relative).is_file()]
    selected.update(P/relative for relative in required if (P/relative).is_file())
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
        manifest_name = ARCHIVE_ROOT+'/manifest-v2.json'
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
    parser.add_argument('--output', type=Path, default=P/'deliverables/BABEL_v2_editable_package.zip')
    parser.add_argument('--overwrite', action='store_true', help='Explicitly replace an existing V2 archive')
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
        raise FileNotFoundError('Cannot package incomplete V2 deliverables: '+', '.join(missing))
    output = args.output.resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('Output must use .zip')
    if output.exists() and not args.overwrite:
        raise FileExistsError('Archive already exists; choose a different --output or explicitly use --overwrite')
    manifest = {'schema_version': 1, 'archive_root': ARCHIVE_ROOT,
                'created_at_utc': datetime.now(timezone.utc).isoformat(),
                'path_base': 'All file paths are relative to the extracted BABEL_V2 directory.',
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
        archive.writestr(ARCHIVE_ROOT+'/manifest-v2.json', json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    verification = verify_archive(temp)
    temp.replace(output)
    output.with_suffix(output.suffix+'.sha256').write_text(verification['sha256']+'  '+output.name+'\n', encoding='ascii')
    (output.parent/'manifest-v2.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    report = {**verification, 'archive': str(output), 'archive_bytes': output.stat().st_size,
              'recorded_at_utc': datetime.now(timezone.utc).isoformat(), 'QA_evidence': evidence}
    (P/'qa').mkdir(exist_ok=True)
    (P/'qa/package-audit-v2.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
