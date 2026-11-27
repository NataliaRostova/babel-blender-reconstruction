"""Reference / previous V2 / current native V3 render comparison sheets."""
from pathlib import Path
import cv2,argparse
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--folder',default='v3-probes');args=ap.parse_args()
folder=P/'qa'/args.folder
ref=cv2.VideoCapture(str(P/'assets/reference/EXAMPLE.mp4'));old=cv2.VideoCapture(str(P/'deliverables/BABEL_v2_1440p.mp4'))
paths=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
for start in range(0,len(paths),3):
    rowpaths=paths[start:start+3];sheet=Image.new('RGB',(1920,390*len(rowpaths)),(14,18,19));draw=ImageDraw.Draw(sheet)
    for row,path in enumerate(rowpaths):
        n=int(path.stem)
        for col,(cap,title) in enumerate([(ref,'REFERENCE'),(old,'V2')]):
            cap.set(cv2.CAP_PROP_POS_FRAMES,n);ok,frame=cap.read()
            if not ok:raise RuntimeError(f'Cannot decode {title}:{n}')
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((640,360))
            sheet.paste(im,(col*640,row*390+30));draw.text((col*640+10,row*390+8),f'{title} FRAME {n}',fill='white')
        im=Image.open(path).convert('RGB').resize((640,360));sheet.paste(im,(1280,row*390+30));draw.text((1290,row*390+8),f'V3 CANDIDATE FRAME {n}',fill='white')
    sheet.save(folder/f'comparison-{start//3+1}.jpg',quality=94)
ref.release();old.release()
print(folder)
