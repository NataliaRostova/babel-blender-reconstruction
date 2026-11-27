"""Extract time-aligned review sheets from the actual encoded final videos."""
from pathlib import Path
import json
import cv2
from PIL import Image, ImageDraw

P=Path(__file__).resolve().parents[1]
out=P/'qa/v31-final-comparison';out.mkdir(exist_ok=True)
frames=[75,138,160,180,243,251,263,312,313,340,400,452,460,468,476,490,510,550]
caps=[cv2.VideoCapture(str(P/p)) for p in ['assets/reference/EXAMPLE.mp4','deliverables/BABEL_v3_1440p.mp4','deliverables/BABEL_v3_1_1440p.mp4']]
assert all(c.isOpened() for c in caps)
roi=[]
for n in frames:
    sheet=Image.new('RGB',(1920,390),(16,20,20));draw=ImageDraw.Draw(sheet)
    for col,(cap,label) in enumerate(zip(caps,['REFERENCE','V3','V3.1'])):
        cap.set(cv2.CAP_PROP_POS_FRAMES,n);ok,a=cap.read();assert ok,(label,n)
        im=Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB));w,h=im.size
        sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),(col*640,30))
        draw.text((col*640+8,9),f'{label} - REF FRAME {n}',fill='white')
        if n in [468,476,490,510,550]:
            gray=im.convert('L').crop((round(w*.08),round(h*.12),round(w*.43),round(h*.65)))
            from PIL import ImageStat
            roi.append({'frame':n,'version':label,'left_roi_gray_mean':ImageStat.Stat(gray).mean[0]})
    sheet.save(out/f'comparison-{n:04d}.jpg',quality=94)
for cap in caps:cap.release()
(out/'left-roi.json').write_text(json.dumps({'normalized_bounds':[.08,.12,.43,.65],
    'scope':'Luminance diagnostic only, not a visual or identity similarity score.','measurements':roi},indent=2),encoding='utf-8')
print(f'Wrote {len(frames)} aligned comparison sheets to {out}')
