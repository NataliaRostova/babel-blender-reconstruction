"""Create QA comparison sheets from the actual reference and encoded V2 videos.

Requires OpenCV and Pillow. This does not alter media or certify visual similarity.
Run from any directory: python path/to/scripts/make_comparison_v2.py
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FRAMES = [0, 90, 140, 145, 155, 169, 227, 240, 252, 310, 360, 420, 468, 510, 594]
PANEL_SIZE = (960, 540)
ROW_LABEL_HEIGHT = 42
PAGE_HEADER_HEIGHT = 70


def sha256(path: Path) -> str:
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def extract(path: Path, requested: list[int]):
    """Decode sequentially from frame zero; no time seeking or keyframe approximation."""
    before = sha256(path)
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise RuntimeError('Could not open video: '+str(path))
    metadata = {
        'path': str(path.resolve()), 'sha256': before,
        'file_bytes': path.stat().st_size,
        'reported_frame_count': int(capture.get(cv2.CAP_PROP_FRAME_COUNT)),
        'reported_fps': capture.get(cv2.CAP_PROP_FPS),
        'reported_width': int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
        'reported_height': int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        'extraction': 'Sequential decode from zero; source frame index, no seek.',
        'frames': [],
    }
    wanted = set(requested)
    images = {}
    try:
        for index in range(max(requested)+1):
            ok, bgr = capture.read()
            if not ok:
                raise RuntimeError(f'Decode stopped before requested frame {max(requested)} at {index}: {path}')
            if index not in wanted:
                continue
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            height, width = bgr.shape[:2]
            images[index] = Image.fromarray(rgb)
            metadata['frames'].append({
                'source_frame_zero_based': index,
                'source_time_seconds': index / metadata['reported_fps'] if metadata['reported_fps'] else None,
                'width': width, 'height': height,
                'decoded_rgb_sha256': hashlib.sha256(rgb.tobytes()).hexdigest(),
                'gray_mean_0_255': float(gray.mean()),
                'gray_max_0_255': int(gray.max()),
                'all_black_diagnostic': bool(gray.max() <= 1),
            })
    finally:
        capture.release()
    if sha256(path) != before:
        raise RuntimeError('Video changed during extraction; rerun after encoding finishes: '+str(path))
    metadata['source_unchanged_during_extraction'] = True
    return images, metadata


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, default=ROOT/'assets/reference/EXAMPLE.mp4')
    parser.add_argument('--video', type=Path, default=ROOT/'deliverables/BABEL_v2_1440p.mp4')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'qa')
    args = parser.parse_args()
    reference, reference_meta = extract(args.reference.resolve(), FRAMES)
    result, result_meta = extract(args.video.resolve(), FRAMES)
    if sha256(args.reference) != reference_meta['sha256'] or sha256(args.video) != result_meta['sha256']:
        raise RuntimeError('A source changed between extractions; rerun after encoding finishes.')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = {
        'recorded_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_script_sha256': sha256(Path(__file__)),
        'frame_convention': 'Both videos are 30 fps; zero-based frame n. Authoring Blender frame = (5*n+3)//6+1.',
        'requested_frames': FRAMES,
        'reference': reference_meta, 'v2': result_meta,
        'display': {'panel_width': PANEL_SIZE[0], 'panel_height': PANEL_SIZE[1],
                    'resize': 'Full decoded image contained in panel; Lanczos resizing, no crop or color adjustment.',
                    'left': 'reference', 'right': 'V2 encoded video'},
        'visual_acceptance': 'Not inferred. Read the sheets and review continuous playback.',
        'sheets': [],
    }
    for page, start in enumerate(range(0, len(FRAMES), 5), 1):
        indices = FRAMES[start:start+5]
        width = PANEL_SIZE[0]*2
        row_height = PANEL_SIZE[1]+ROW_LABEL_HEIGHT
        sheet = Image.new('RGB', (width, PAGE_HEADER_HEIGHT+len(indices)*row_height), (18, 21, 27))
        draw = ImageDraw.Draw(sheet)
        draw.text((18, 12), f'REFERENCE  |  EXAMPLE.mp4  |  Sheet {page}/3', font=font(23), fill=(235, 240, 248))
        draw.text((PANEL_SIZE[0]+18, 12), 'V2 RENDER  |  Actual encoded 2560 x 1440 output', font=font(23), fill=(235, 240, 248))
        draw.text((18, 43), 'Matched zero-based source frames. Full composition; no cropping.', font=font(17), fill=(172, 186, 203))
        for row, index in enumerate(indices):
            top = PAGE_HEADER_HEIGHT+row*row_height
            text = f'FRAME {index:03d}  |  {index/30:.3f}s  |  Blender {(5*index+3)//6+1:03d}'
            for column, images in enumerate([reference, result]):
                left = column*PANEL_SIZE[0]
                draw.text((left+16, top+10), text, font=font(20), fill=(230, 235, 244))
                image = ImageOps.contain(images[index], PANEL_SIZE, method=Image.Resampling.LANCZOS)
                xy = (left+(PANEL_SIZE[0]-image.width)//2,
                      top+ROW_LABEL_HEIGHT+(PANEL_SIZE[1]-image.height)//2)
                sheet.paste(image, xy)
            draw.line((PANEL_SIZE[0]-1, top, PANEL_SIZE[0]-1, top+row_height), fill=(90, 98, 112), width=2)
        path = args.output_dir/f'comparison-v2-{page}.jpg'
        sheet.save(path, 'JPEG', quality=94, subsampling=0)
        report['sheets'].append({'path': str(path.resolve()), 'frames': indices,
                                 'width': sheet.width, 'height': sheet.height,
                                 'sha256': sha256(path), 'bytes': path.stat().st_size})
    report['checks'] = {
        'both_sources_30fps': all(abs(m['reported_fps']-30) < 1e-6 for m in [reference_meta, result_meta]),
        'all_requested_frames_decoded': all(len(m['frames']) == len(FRAMES) for m in [reference_meta, result_meta]),
        'v2_selected_frames_2560x1440': all((f['width'], f['height']) == (2560, 1440) for f in result_meta['frames']),
        'reference_selected_frames_1920x1080': all((f['width'], f['height']) == (1920, 1080) for f in reference_meta['frames']),
        'three_comparison_sheets_written': len(report['sheets']) == 3,
    }
    target = args.output_dir/'comparison-v2.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'report': str(target.resolve()), 'checks': report['checks'],
                      'sheets': [s['path'] for s in report['sheets']]}, ensure_ascii=False, indent=2))
    if not all(report['checks'].values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
