from pathlib import Path
import json, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'analysis'
FONT = ImageFont.truetype('C:/Windows/Fonts/consola.ttf',16)

def sheet(frames, name):
    cols=5; w,h=320,180
    canvas=Image.new('RGB',(cols*332+12,((len(frames)+cols-1)//cols)*212+12),'#151b24')
    draw=ImageDraw.Draw(canvas)
    for j,(i,frame) in enumerate(frames):
        x=12+(j%cols)*332; y=12+(j//cols)*212
        im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).resize((w,h))
        canvas.paste(im,(x,y));draw.text((x,y+h+4),f'f{i:03d} | {i/30:0.4f}s',font=FONT,fill='white')
    canvas.save(OUT/name,quality=95)

ranges={'first_transition':(140,156),'crack_onset':(216,234),'shatter_onset':(247,266),
        'corridor_turn':(368,383),'final_transition':(450,476)}
frames={}; bounds=[]
cap=cv2.VideoCapture(str(ROOT/'EXAMPLE.mp4'))
for i in range(595):
    ok,frame=cap.read()
    if not ok:break
    active=np.flatnonzero(frame.mean(axis=(1,2))>2)
    bounds.append({'frame':i,'top':int(active[0]),'bottom_exclusive':int(active[-1]+1)})
    if any(a<=i<=b for a,b in ranges.values()) or i in range(162,219,6) or i in [486,510,540,570,594]:
        frames[i]=frame
cap.release()
for name,(a,b) in ranges.items():
    sheet([(i,frames[i]) for i in range(a,b+1)],f'detail_{name}.jpg')
fitrows=[r for r in bounds if 265<=r['frame']<=450]
slope,intercept=np.polyfit([r['frame'] for r in fitrows],[r['top'] for r in fitrows],1)
fit={'top_pixels_per_frame':float(slope),'intercept_pixels':float(intercept),
     'linear_fit_window_frames':[265,450],
     'residual_mae_pixels':float(np.mean([abs(r['top']-(slope*r['frame']+intercept)) for r in fitrows])),
     'estimated_zero_top_frame':float(-intercept/slope),
     'estimated_130_top_frame':float((130-intercept)/slope)}
(OUT/'picture_bounds_all_frames.json').write_text(json.dumps({'fit':fit,'frames':bounds},indent=2),encoding='utf-8')

sift=cv2.SIFT_create(nfeatures=2500)
matcher=cv2.BFMatcher()
def features(im):
    return sift.detectAndCompute(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),None)
def match(source,target):
    ks,ds=source; kt,dt=target
    if ds is None or dt is None:return None
    pairs=matcher.knnMatch(ds,dt,k=2)
    good=[a for a,b in pairs if a.distance<0.72*b.distance]
    if len(good)<10:return {'good_matches':len(good)}
    a=np.float32([ks[m.queryIdx].pt for m in good]).reshape(-1,1,2)
    b=np.float32([kt[m.trainIdx].pt for m in good]).reshape(-1,1,2)
    H,mask=cv2.findHomography(a,b,cv2.RANSAC,3.0)
    if H is None:return {'good_matches':len(good)}
    residual=np.linalg.norm(cv2.perspectiveTransform(a,H)-b,axis=2).ravel()
    pts=np.float32([[0,0],[1280,0],[1280,720],[0,720],[640,360],[740,360],[640,460]]).reshape(-1,1,2)
    mapped=cv2.perspectiveTransform(pts,H).reshape(-1,2)
    return {'good_matches':len(good),'inliers':int(mask.sum()),
            'inlier_median_residual_px_at_1280':float(np.median(residual[mask.ravel()==1])),
            'homography_at_1280':H.tolist(), 'mapped_points_at_1920':(mapped*1.5).tolist()}
src=features(cv2.imread(str(ROOT/'2-1000048981.jpg')))
cg=[]
for i in range(162,219,6):
    target=features(cv2.resize(frames[i],(1280,720)))
    cg.append({'frame':i,**match(src,target)})
tail_src=features(cv2.resize(frames[486],(1280,720)))
tail=[]
for i in [510,540,570,594]:
    tail.append({'frame':i,**match(tail_src,features(cv2.resize(frames[i],(1280,720))))})
(OUT/'image_motion_estimates.json').write_text(json.dumps({'method':'SIFT ratio 0.72; homography RANSAC 3px; image coordinates only, not camera calibration','cg':cg,'finale_relative_to_frame486':tail},indent=2),encoding='utf-8')

with wave.open(str(OUT/'reference_audio.wav'),'rb') as wav:
    sr=wav.getframerate(); samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype=np.int16).astype(float)/32768
hop=240; window=1024
audio=[]; prev=None
for j in range(0,len(samples)-window,hop):
    segment=samples[j:j+window]
    spectrum=np.abs(np.fft.rfft(segment*np.hanning(window)))
    flux=float(np.maximum(spectrum-prev,0).sum()) if prev is not None else 0
    audio.append({'seconds':round((j+window/2)/sr,4),'rms':float(np.sqrt(np.mean(segment**2))),'positive_spectral_flux':flux})
    prev=spectrum
candidates=sorted((r for j,r in enumerate(audio[1:-1],start=1) if r['positive_spectral_flux']>audio[j-1]['positive_spectral_flux'] and r['positive_spectral_flux']>=audio[j+1]['positive_spectral_flux']),key=lambda r:r['positive_spectral_flux'],reverse=True)
peaks=[]
for r in candidates:
    if all(abs(r['seconds']-p['seconds'])>0.25 for p in peaks):peaks.append(r)
    if len(peaks)==16:break
(OUT/'audio_envelope.json').write_text(json.dumps({'analysis':'mono 24kHz; RMS and positive spectral flux only, no perceptual listening or beat verification','peak_candidates':sorted(peaks,key=lambda p:p['seconds']),'samples':audio},indent=2),encoding='utf-8')
print(json.dumps({'black_bars_fit':fit,'cg':[{k:r.get(k) for k in ['frame','inliers','inlier_median_residual_px_at_1280','mapped_points_at_1920']} for r in cg],'tail':tail,'audio_peak_candidates':sorted(peaks,key=lambda p:p['seconds'])},indent=2))
