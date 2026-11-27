"""Find geometrically supported CG sightings. Scores are not visibility boundaries."""
from pathlib import Path
import json
import argparse
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--mirror',action='store_true',help='Analyze horizontally reflected source images; originals remain untouched.')
args=parser.parse_args()
OUT=ROOT/'analysis'/'asset-matching'
if args.mirror:OUT=OUT/'mirrored'
OUT.mkdir(parents=True,exist_ok=True)
cv2.setRNGSeed(42)
cv2.setNumThreads(4)
sift=cv2.SIFT_create(nfeatures=3500)
assets={}
for path in sorted(ROOT.glob('*.jpg')):
    im=cv2.imread(str(path))
    if args.mirror:im=cv2.flip(im,1)
    kp,desc=sift.detectAndCompute(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),None)
    assets[path.name]={'image':im,'kp':kp,'descriptors':desc}

frame_indices=list(range(276,457,3))
cap=cv2.VideoCapture(str(ROOT/'EXAMPLE.mp4'))
results=[];best={};targets={}
for fi in frame_indices:
    cap.set(cv2.CAP_PROP_POS_FRAMES,fi)
    ok,full=cap.read()
    if not ok:continue
    im=cv2.resize(full,(1280,720))
    kp,desc=sift.detectAndCompute(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),None)
    matcher=cv2.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=80))
    matcher.add([desc]);matcher.train()
    for name,a in assets.items():
        matched=matcher.knnMatch(a['descriptors'],k=2)
        candidates=sorted([x for x,y in matched if x.distance<.75*y.distance],key=lambda x:x.distance)
        # Multiple source descriptors must not collapse onto the same target point.
        good=[];used_targets=set()
        for m in candidates:
            if m.trainIdx not in used_targets:
                good.append(m);used_targets.add(m.trainIdx)
        row={'file':name,'frame':fi,'seconds':round(fi/30,4),'ratio_matches':len(good),'planes':[]}
        if len(good)>=8:
            sp=np.float32([a['kp'][m.queryIdx].pt for m in good]).reshape(-1,1,2)
            tp=np.float32([kp[m.trainIdx].pt for m in good]).reshape(-1,1,2)
            ids=np.arange(len(good))
            for _ in range(3):
                if len(ids)<8:break
                H,mask=cv2.findHomography(sp[ids],tp[ids],cv2.RANSAC,3.,maxIters=3000,confidence=.995)
                if H is None:break
                inids=ids[mask.ravel()==1]
                if len(inids)<8:break
                if abs(np.linalg.det(H))<1e-8:break
                back=np.linalg.norm(cv2.perspectiveTransform(tp[inids],np.linalg.inv(H))-sp[inids],axis=2).ravel()
                inids=inids[back<6.0]
                if len(inids)<8:break
                sarea=cv2.contourArea(cv2.convexHull(sp[inids]))
                tarea=cv2.contourArea(cv2.convexHull(tp[inids]))
                residual=np.linalg.norm(cv2.perspectiveTransform(sp[inids],H)-tp[inids],axis=2).ravel()
                supported=sarea>1500 and tarea>350 and float(np.median(residual))<1.6
                if supported:
                    row['planes'].append({'inliers':len(inids),'source_area':sarea,'target_area_at1280':tarea,
                      'median_residual_at1280':float(np.median(residual)),
                      'source_points':sp[inids].reshape(-1,2).tolist(),
                      'target_points_at1920':(tp[inids].reshape(-1,2)*1.5).tolist()})
                ids=ids[mask.ravel()==0]
        row['supported_inliers']=sum(p['inliers'] for p in row['planes'])
        results.append(row)
        if name not in best or row['supported_inliers']>best[name]['supported_inliers']:
            best[name]=row;targets[name]=full.copy()
    if (fi-276)%30==0:print(f'Analyzed f{fi}',flush=True)
cap.release()

summary=[]
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)
for name,a in assets.items():
    supported=[r for r in results if r['file']==name and r['supported_inliers']>=10]
    strong=[r for r in supported if r['supported_inliers']>=20]
    summary.append({'file':name,'best_frame':best[name]['frame'],'best_inliers':best[name]['supported_inliers'],
                    'supported_frames':[r['frame'] for r in supported],
                    'strong_frames':[r['frame'] for r in strong]})
    if True:
        source=Image.fromarray(cv2.cvtColor(a['image'],cv2.COLOR_BGR2RGB)).resize((640,360))
        target=Image.fromarray(cv2.cvtColor(targets[name],cv2.COLOR_BGR2RGB)).resize((640,360))
        canvas=Image.new('RGB',(1280,400),'#151b24');canvas.paste(source,(0,0));canvas.paste(target,(640,0))
        d=ImageDraw.Draw(canvas)
        colors=['#00ffda','#ffcd39','#fa47a3']
        for j,plane in enumerate(best[name]['planes']):
            for sp,tp in zip(plane['source_points'],plane['target_points_at1920']):
                sx,sy=sp[0]/2,sp[1]/2;tx,ty=640+tp[0]/3,tp[1]/3
                d.ellipse((sx-2,sy-2,sx+2,sy+2),fill=colors[j]);d.ellipse((tx-2,ty-2,tx+2,ty+2),fill=colors[j])
        d.text((10,370),f"{name} | f{best[name]['frame']} {best[name]['frame']/30:.2f}s | supported inliers {best[name]['supported_inliers']}",font=font,fill='white')
        canvas.save(OUT/(name[:-4]+'-match.jpg'),quality=95)

(OUT/'matches.json').write_text(json.dumps({'method':'SIFT / FLANN ratio 0.75 / unique target descriptors / iterative planar RANSAC and inverse reprojection check; non-matches do not prove absence; every positive result still requires visual review','source_horizontal_mirror':args.mirror,'source_point_coordinates':'reflected source' if args.mirror else 'original source','frames':frame_indices,'summary':summary,'results':results},indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
