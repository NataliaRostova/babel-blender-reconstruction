from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis'
OUT.mkdir(exist_ok=True)
FONT = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 18)

def contact(items, dest, columns=4, cell=(384, 216)):
    width, height = cell
    rows = (len(items) + columns - 1) // columns
    sheet = Image.new('RGB', (columns*(width+12)+12, rows*(height+40)+12), '#141821')
    draw = ImageDraw.Draw(sheet)
    for i, (label, img) in enumerate(items):
        x, y = 12+(i%columns)*(width+12), 12+(i//columns)*(height+40)
        thumb = ImageOps.contain(img, cell)
        sheet.paste(thumb, (x+(width-thumb.width)//2,y+(height-thumb.height)//2))
        draw.text((x,y+height+7), label, font=FONT, fill='#e3ebf5')
    sheet.save(dest)

cap = cv2.VideoCapture(str(ROOT/'EXAMPLE.mp4'))
fps = cap.get(cv2.CAP_PROP_FPS)
count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
metadata = {'fps':fps, 'frames':count, 'duration_seconds':count/fps,
            'width':int(cap.get(3)), 'height':int(cap.get(4))}
overview, dense, metrics = [], [], []
previous = None
frame_dir = OUT/'frames'
frame_dir.mkdir(exist_ok=True)
for i in range(count):
    ok, frame = cap.read()
    if not ok:
        break
    small = cv2.resize(frame, (320,180))
    delta = float(np.mean(np.abs(small.astype(float)-previous.astype(float)))) if previous is not None else 0
    metrics.append({'frame':i, 'seconds':round(i/fps,4), 'mean_frame_difference':round(delta,3)})
    previous = small
    if i % 6 == 0 or i == count-1:
        im = Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
        im.save(frame_dir/f'{i:04d}.jpg',quality=92)
        dense.append((f'{i/fps:05.2f}s | f{i:03d}',im))
        if i % 30 == 0 or i == count-1:
            overview.append((f'{i/fps:05.2f}s | f{i:03d}',im))
cap.release()
contact(overview, OUT/'video_overview.jpg')
for p in range(0,len(dense),24):
    contact(dense[p:p+24],OUT/f'video_sequence_{p//24+1:02d}.jpg',(4),(320,180))
assets = []
asset_meta = []
for p in sorted(ROOT.glob('*.jpg')):
    im=Image.open(p)
    asset_meta.append({'file':p.name,'width':im.width,'height':im.height,'mode':im.mode,'bytes':p.stat().st_size})
    assets.append((p.name,im.copy()))
contact(assets,OUT/'asset_overview.jpg',3,(480,270))
(OUT/'video_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
(OUT/'asset_metadata.json').write_text(json.dumps(asset_meta,indent=2),encoding='utf-8')
(OUT/'frame_motion.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
print(json.dumps({'video':metadata,'assets':asset_meta,'top_frame_changes':sorted(metrics,key=lambda m:m['mean_frame_difference'],reverse=True)[:25]},indent=2))
