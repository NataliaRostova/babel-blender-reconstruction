"""Independent read-only review of analysis inputs. Writes only beside this file."""
from pathlib import Path
import json, math
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
def read(name): return json.loads((ROOT/'analysis'/name).read_text(encoding='utf-8'))
motion = read('frame_motion.json')
bounds = read('picture_bounds_all_frames.json')
images = read('image_motion_estimates.json')
def stats(values):
    a=np.asarray(values,dtype=float)
    return {'count':len(a),'min':float(a.min()),'max':float(a.max()),'mean':float(a.mean()),'median':float(np.median(a))}
def fit(x,y):
    m,b=np.polyfit(x,y,1); r=np.asarray(y)-(m*np.asarray(x)+b)
    return {'slope':float(m),'intercept':float(b),'mae':float(np.abs(r).mean()),'max_absolute_error':float(np.abs(r).max()),'zero_at':float(-b/m),'at130':float((130-b)/m)}

low=[r['frame'] for r in motion[1:] if r['mean_frame_difference']<.35]
u=[n-(n+2)//6 for n in range(len(motion))]
groups={k:[n for n,v in enumerate(u) if v==k] for k in set(u)}
result={'frame_cadence':{
    'metadata_rows':len(motion),'exact_sequential_indices':all(r['frame']==i for i,r in enumerate(motion)),
    'near_duplicate_count':len(low),'indices_equal_mod6_4':low==list(range(4,595,6)),
    'unique_index_range':[min(u),max(u)],'index_group_count':len(groups),
    'mapping_holds_exactly_at_low_mad_pairs':[n for n in range(1,595) if u[n]==u[n-1]]==low,
    'equivalent_half_up_mapping':all(u[n]==(5*n+3)//6 for n in range(595)),
    'first20_mapping':u[:20],
    'threshold_counts_from_rounded_saved_mad':{str(t):sum(r['mean_frame_difference']<t for r in motion[1:]) for t in [.1,.2,.25,.286,.3,.35,.37,.4,.5]},
    'repeat_saved':stats([motion[n]['mean_frame_difference'] for n in low]),
    'other_saved':stats([r['mean_frame_difference'] for r in motion[1:] if r['frame'] not in low]),
    'unique_time_minus_container_time_seconds':stats([u[n]/25-n/30 for n in range(595)])}}

bs=bounds['frames']; fitrows=[r for r in bs if 265<=r['frame']<=450]
result['bounds']={
    'refit_top_by_container_frame':fit([r['frame'] for r in fitrows],[r['top'] for r in fitrows]),
    'refit_top_by_unique_index':fit([u[r['frame']] for r in fitrows],[r['top'] for r in fitrows]),
    'bottom_bar_fit':fit([r['frame'] for r in fitrows],[1080-r['bottom_exclusive'] for r in fitrows]),
    'top_minus_bottom_bar_in_fit':stats([r['top']-(1080-r['bottom_exclusive']) for r in fitrows]),
    'initial_0_240_top':stats([r['top'] for r in bs if r['frame']<=240]),
    'samples_245_270':[r for r in bs if 245<=r['frame']<=270],
    'samples_455_480':[r for r in bs if 455<=r['frame']<=480],
    'first_top_zero':next((r['frame'] for r in bs if r['top']==0),None),
    'first_both_zero':next((r['frame'] for r in bs if r['top']==0 and r['bottom_exclusive']==1080),None),
}

def mappt(H,p):
    a=H@np.array([*p,1.]); return a[:2]/a[2]
def analyse_h(r,source_is_video=False):
    H=np.array(r['homography_at_1280']); p=np.array([640.,360.]); q=mappt(H,p)
    w=H[2,:2]@p+H[2,2]
    J=(H[:2,:2]-np.outer(q,H[2,:2]))/w
    sv=np.linalg.svd(J,compute_uv=False)
    out_scale=1. if source_is_video else 1.5
    points=np.array(r['mapped_points_at_1920'])
    dx=points[5]-points[4]; dy=points[6]-points[4]
    similarity=J.copy()
    uu,ss,vv=np.linalg.svd(J); similarity=(ss.mean())*(uu@vv)
    grid=np.array([(x,y) for y in [0,180,360,540,720] for x in [0,320,640,960,1280]],dtype=float)
    sim_deviations=[np.linalg.norm((mappt(H,xy)-(q+similarity@(xy-p)))*1.5) for xy in grid]
    # OpenCV resize maps coordinate centers by (x+0.5)*scale - 0.5.
    true_center_src=[639.5,359.5]
    true_center_full=(mappt(H,true_center_src)+.5)*1.5-.5
    return {'frame':r['frame'],'inliers':r['inliers'],'median_residual_output_px':r['inlier_median_residual_px_at_1280']*1.5,
       'mapped_nominal_center_output_px':points[4].tolist(),
       'pixel_center_corrected_image_center_output_px':true_center_full.tolist(),
       'center_correction_px':(true_center_full-points[4]).tolist(),
       'finite_x_scale':float(np.linalg.norm(dx)/(150 if source_is_video else 100)),
       'finite_y_scale':float(np.linalg.norm(dy)/(150 if source_is_video else 100)),
       'exact_center_jacobian_x_scale':float(np.linalg.norm(J[:,0])*out_scale),
       'exact_center_jacobian_y_scale':float(np.linalg.norm(J[:,1])*out_scale),
       'finite_x_direction_degrees_y_down':float(np.degrees(np.arctan2(dx[1],dx[0]))),
       'jacobian_singular_values':(sv*out_scale).tolist(),
       'jacobian_anisotropy_ratio':float(sv[0]/sv[1]),
       'max_corner_grid_difference_from_center_similarity_output_px':float(max(sim_deviations))}
result['cg']=[analyse_h(r) for r in images['cg']]
result['finale']=[analyse_h(r,True) for r in images['finale_relative_to_frame486']]
result['cg_endpoint_changes']={
 'center_x_px':result['cg'][-1]['mapped_nominal_center_output_px'][0]-result['cg'][0]['mapped_nominal_center_output_px'][0],
 'center_y_px':result['cg'][-1]['mapped_nominal_center_output_px'][1]-result['cg'][0]['mapped_nominal_center_output_px'][1],
 'scale_percent':100*(result['cg'][-1]['finite_x_scale']/result['cg'][0]['finite_x_scale']-1),
 'angle_degrees':result['cg'][-1]['finite_x_direction_degrees_y_down']-result['cg'][0]['finite_x_direction_degrees_y_down']}

# Decode the original again without rewriting any source analysis data.
cap=cv2.VideoCapture(str(ROOT/'EXAMPLE.mp4'))
thresholds=[.5,1.,2.,4.,8.]
native={'repeat':[],'other':[]}; fresh_mad=[]; sensitivity={str(t):[] for t in thresholds}
previous=None; prev_small=None; i=0
while True:
    ok,frame=cap.read()
    if not ok:break
    small=cv2.resize(frame,(320,180))
    if previous is not None:
        d=float(cv2.absdiff(frame,previous).mean())
        native['repeat' if i%6==4 else 'other'].append(d)
        fresh_mad.append({'frame':i,'mad':float(cv2.absdiff(small,prev_small).mean())})
    rowmean=frame.mean(axis=(1,2))
    for t in thresholds:
        act=np.flatnonzero(rowmean>t)
        sensitivity[str(t)].append({'frame':i,'top':int(act[0]),'bottom_exclusive':int(act[-1]+1)})
    previous=frame;prev_small=small;i+=1
cap.release()
result['fresh_video_decode']={
    'decoded_frames':i,'small_matches_saved_after_rounding':all(round(r['mad'],3)==motion[r['frame']]['mean_frame_difference'] for r in fresh_mad),
    'small_repeat':stats([r['mad'] for r in fresh_mad if r['frame']%6==4]),
    'small_other':stats([r['mad'] for r in fresh_mad if r['frame']%6!=4]),
    'native_repeat':stats(native['repeat']),'native_other':stats(native['other']),
    'near_duplicate_count_by_native_threshold':{str(t):sum(v<t for values in native.values() for v in values) for t in [.35,.5,1,2]},
    'native_repeat_max_frame':4+6*int(np.argmax(native['repeat'])),
    'bounds_thresholds':{}
}
for t,rows in sensitivity.items():
    rr=[r for r in rows if 265<=r['frame']<=450]
    result['fresh_video_decode']['bounds_thresholds'][t]={
       'fit':fit([r['frame'] for r in rr],[r['top'] for r in rr]),
       'first_top_zero':next((r['frame'] for r in rows if r['top']==0),None),
       'first_both_zero':next((r['frame'] for r in rows if r['top']==0 and r['bottom_exclusive']==1080),None),
       'top_f240_f253_f468':[rows[n]['top'] for n in [240,253,468]],
       'maximum_top_difference_from_threshold2_fitwindow':max(abs(r['top']-bs[r['frame']]['top']) for r in rr),
       'threshold2_matches_existing':all(r==bs[r['frame']] for r in rows) if t=='2.0' else None}
(OUT/'recomputed.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:result[k] for k in ['frame_cadence','bounds','cg_endpoint_changes','cg','finale','fresh_video_decode']},ensure_ascii=False,indent=2))
