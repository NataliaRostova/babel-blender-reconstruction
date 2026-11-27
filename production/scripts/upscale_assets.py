"""Reproducible local waifu2x 2x CG preprocessing; never changes source files.

Default: python production/scripts/upscale_assets.py
First-image check: add --only 2-1000048981
Requires the user's existing waifu2x installation and Pillow for validation.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import time

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOOL = Path(r'D:\app\waifu2x\waifu2x-extension-gui\waifu2x-ncnn-vulkan\waifu2x-ncnn-vulkan_waifu2xEX.exe')


def sha256(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dimensions(path: Path) -> list[int]:
    with Image.open(path) as image:
        image.load()
        return list(image.size)


def alpha_info(path: Path) -> dict:
    with Image.open(path) as image:
        if 'A' not in image.getbands():
            return {'present': False}
        alpha = image.getchannel('A')
        histogram = alpha.histogram()
        return {'present': True, 'extrema': list(alpha.getextrema()), 'transparent_pixels': histogram[0], 'opaque_pixels': histogram[255]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, default=DEFAULT_TOOL)
    parser.add_argument('--source', type=Path, default=ROOT / 'assets/cg')
    parser.add_argument('--output', type=Path, default=ROOT / 'assets/cg-2k')
    parser.add_argument('--model', type=Path)
    parser.add_argument('--noise', type=int, choices=[-1, 0, 1, 2, 3], default=0)
    parser.add_argument('--tile', type=int, default=256)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--only', help='One input filename stem for sample validation')
    parser.add_argument('--suffix', default='', help='Suffix for output stem, e.g. -2x for derivatives beside originals')
    parser.add_argument('--manifest-name', default='provenance.json')
    parser.add_argument('--source-kind', choices=['supplied-cg', 'ai-derived'], default='supplied-cg')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args()
    tool = args.tool.resolve()
    model = (args.model or tool.parent / 'models-cunet').resolve()
    if not tool.is_file() or not model.is_dir():
        raise FileNotFoundError(f'Local executable or model unavailable: {tool}, {model}')
    args.output.mkdir(parents=True, exist_ok=True)
    log_dir = ROOT / 'qa' / 'upscale-logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / args.manifest_name
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {'assets': []}
    previous = {entry['source_name']: entry for entry in manifest.get('assets', [])}
    model_prefix = 'scale2.0x_model' if args.noise == -1 else f'noise{args.noise}_scale2.0x_model'
    models = [{'path': str(model / (model_prefix + suffix)), 'sha256': sha256(model / (model_prefix + suffix))} for suffix in ('.bin', '.param')]
    runtime = {
        'executable': str(tool), 'executable_sha256': sha256(tool),
        'model_directory': str(model), 'model_files': models,
        'noise': args.noise, 'scale': 2, 'tile': args.tile, 'gpu': args.gpu,
        'threads': '1:1:1', 'tta': False, 'format': 'png',
    }
    sources = sorted(p for p in args.source.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png') and (not args.only or p.stem == args.only))
    if not sources:
        raise RuntimeError('No matching source image')
    for source in sources:
        output = args.output / (source.stem + args.suffix + '.png')
        if output.resolve() == source.resolve():
            raise ValueError('Output must not overwrite source; choose --suffix=-2x or a separate output directory')
        source_size = dimensions(source)
        input_alpha = alpha_info(source)
        wanted_size = [value * 2 for value in source_size]
        source_hash = sha256(source)
        old = previous.get(source.name)
        alpha_valid = not input_alpha['present'] or (output.is_file() and alpha_info(output).get('extrema', [0, 0])[1] >= input_alpha['extrema'][1] * .95)
        if output.is_file() and old and alpha_valid and not args.overwrite and old.get('source_sha256') == source_hash and old.get('runtime') == runtime and dimensions(output) == wanted_size and sha256(output) == old.get('output_sha256'):
            print(f'Verified existing {output.name}: {wanted_size}', flush=True)
            continue
        # The user's waifu2xEX binary corrupts RGBA input. Run neural color
        # enlargement on RGB only and retain the original alpha independently.
        actual_input, actual_output = source.resolve(), output.resolve()
        if input_alpha['present']:
            actual_input = (log_dir / (source.stem + '-rgb-input.png')).resolve()
            actual_output = (log_dir / (source.stem + '-rgb-2x.png')).resolve()
            with Image.open(source) as original:
                original.convert('RGB').save(actual_input)
        command = [str(tool), '-i', str(actual_input), '-o', str(actual_output), '-n', str(args.noise), '-s', '2', '-t', str(args.tile), '-m', str(model), '-g', str(args.gpu), '-j', '1:1:1', '-f', 'png']
        started = time.monotonic()
        print(f'Upscaling {source.name} -> {output.name}', flush=True)
        completed = subprocess.run(command, cwd=tool.parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        log = completed.stdout.decode('utf-8', errors='replace')
        (log_dir / (source.stem + '.log')).write_text(log, encoding='utf-8')
        if completed.returncode:
            raise RuntimeError(f'waifu2x exit {completed.returncode} for {source.name}: {log[-2000:]}')
        if input_alpha['present']:
            with Image.open(source) as original, Image.open(actual_output) as enlarged:
                rgba = enlarged.convert('RGBA')
                rgba.putalpha(original.getchannel('A').resize(tuple(wanted_size), Image.Resampling.BILINEAR))
                rgba.save(output)
        output_size = dimensions(output)
        if output_size != wanted_size:
            raise RuntimeError(f'{output.name}: expected {wanted_size}, found {output_size}')
        output_alpha = alpha_info(output)
        if input_alpha['present'] and input_alpha['extrema'][0] < 255 and (not output_alpha['present'] or output_alpha['extrema'][0] == 255):
            raise RuntimeError(f'{output.name}: source transparency was lost')
        if input_alpha['present'] and output_alpha['extrema'][1] < input_alpha['extrema'][1] * .95:
            raise RuntimeError(f'{output.name}: alpha amplitude was corrupted')
        previous[source.name] = {
            'source_name': source.name, 'source': str(source.resolve()), 'source_sha256': source_hash,
            'source_dimensions': source_size, 'output': str(output.resolve()), 'output_sha256': sha256(output),
            'output_dimensions': output_size, 'runtime': runtime, 'command': command,
            'source_kind': args.source_kind, 'source_alpha': input_alpha, 'output_alpha': output_alpha,
            'alpha_pipeline': 'Original alpha resized 2x with bilinear interpolation; RGB enlarged with waifu2x separately to avoid local RGBA binary corruption' if input_alpha['present'] else 'No alpha channel',
            'source_provenance': 'OpenAI image generation derivative supplied by the parent production step; see assets/generated-provenance.json' if args.source_kind == 'ai-derived' else 'User-supplied original CG image',
            'seconds': round(time.monotonic() - started, 3), 'completed_utc': datetime.now(timezone.utc).isoformat(),
        }
        manifest = {
            'schema': 1, 'purpose': 'User-requested local waifu2x 2x enlargement before rendering; native aspect ratios are preserved',
            'limitations': 'Neural enlargement preserves illustration layout but does not recover ground-truth missing detail. Original files remain unchanged.',
            'assets': [previous[name] for name in sorted(previous)],
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f'Validated {output.name}: {output_size}; {previous[source.name]["seconds"]} seconds', flush=True)
    print(f'Manifest: {manifest_path}', flush=True)


if __name__ == '__main__':
    main()
