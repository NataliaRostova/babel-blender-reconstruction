"""Reproducible screen-space measurements; not a 3-D camera calibration."""
from pathlib import Path
import json
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FRAMES = HERE.parent / 'frames'
FONT = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 17)
SMALL = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 13)
KEYS = [282, 300, 318, 336, 348, 360, 366, 372, 378, 390, 402, 408, 414, 420, 426, 432, 444, 456]


def circular_distance(a, b):
    return np.abs((a - b + 90) % 180 - 90)


def measure(frame):
    bgr = cv2.imread(str(FRAMES / f'{frame:04d}.jpg'))
    grey = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    lines = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(grey)[0]
    measured = []
    for x1, y1, x2, y2 in lines.reshape(-1,4) if lines is not None else []:
        length = math.hypot(x2-x1, y2-y1)
        # Reject letterbox boundaries, tiny segments, image-border artifacts.
        if length < 180 or min(x1, x2) < 3 or max(x1, x2) > 1916:
            continue
        if abs(y2-y1) < 3 and (y1 < 150 or y1 > 930):
            continue
        angle = math.degrees(math.atan2(y2-y1, x2-x1)) % 180
        measured.append({'endpoints': [round(float(v), 2) for v in [x1,y1,x2,y2]],
                         'length_px': round(length, 2), 'angle_deg': round(angle, 3)})
    if not measured:
        return bgr, measured, []
    angles = np.array([line['angle_deg'] for line in measured])
    weights = np.array([line['length_px'] for line in measured])
    grid = np.arange(180, dtype=float)
    density = np.sum(weights[:,None] * np.exp(-0.5 * (circular_distance(angles[:,None],grid[None,:])/3.0)**2),axis=0)
    peaks = []
    work = density.copy()
    for _ in range(3):
        peak = int(np.argmax(work))
        if work[peak] <= 0:
            break
        support = circular_distance(angles, peak) <= 5
        peaks.append({'angle_deg': peak, 'support_count': int(support.sum()),
                      'support_length_px': round(float(weights[support].sum()),1),
                      'fraction_total_length': round(float(weights[support].sum()/weights.sum()),3)})
        work[circular_distance(grid,peak)<15] = 0
    return bgr, measured, peaks


def image_with_grid(bgr, frame, lines, peaks):
    rgb = Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(rgb)
    for x in range(0,1920,120):
        draw.line((x,0,x,1080),fill=(70,90,100),width=1)
        draw.text((x+3,147),str(x),font=FONT,fill='yellow')
    for y in range(120,1080,120):
        draw.line((0,y,1920,y),fill=(70,90,100),width=1)
        draw.text((5,y+3),str(y),font=FONT,fill='yellow')
    draw.rectangle((4,4,1550,42),fill=(0,0,0))
    draw.text((10,10),f'f{frame} / {frame/30:.2f}s | coordinates: x right, y down | grid 120px',font=FONT,fill='white')
    rgb.save(HERE / f'grid-{frame:04d}.jpg',quality=93)
    detected = Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(detected)
    for line in lines:
        best = int(np.argmin([circular_distance(line['angle_deg'],p['angle_deg']) for p in peaks]))
        colors = [(30,255,225),(255,190,30),(255,50,200)]
        if circular_distance(line['angle_deg'],peaks[best]['angle_deg']) <= 5:
            d.line(line['endpoints'],fill=colors[best],width=3)
    d.rectangle((4,4,1900,50),fill=(0,0,0))
    text = ' ; '.join(f"{p['angle_deg']}deg n={p['support_count']} share={p['fraction_total_length']}" for p in peaks)
    d.text((10,10),f'f{frame} / {frame/30:.2f}s | {text}',font=FONT,fill='white')
    detected.resize((960,540)).save(HERE / f'lines-{frame:04d}.jpg',quality=92)


def main():
    HERE.mkdir(parents=True,exist_ok=True)
    data = []
    all_lines = {}
    for frame in range(282,457,6):
        bgr, lines, peaks = measure(frame)
        data.append({'frame_zero_based':frame,'time_seconds':frame/30,'line_count':len(lines),'orientation_peaks':peaks})
        all_lines[str(frame)] = lines
        if frame in KEYS:
            image_with_grid(bgr,frame,lines,peaks)
    (HERE/'orientation-measurements.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    (HERE/'detected-lines.json').write_text(json.dumps(all_lines,indent=2),encoding='utf-8')
    sheet = Image.new('RGB',(1920,540*9),(15,20,27))
    for i,frame in enumerate(KEYS):
        sheet.paste(Image.open(HERE/f'lines-{frame:04d}.jpg'),((i%2)*960,(i//2)*540))
    sheet.save(HERE/'line-detection-overview.jpg',quality=90)
    print(json.dumps(data,indent=2))


if __name__ == '__main__':
    main()
