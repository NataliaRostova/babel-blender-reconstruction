from pathlib import Path
import json
import numpy as np

OUT=Path(__file__).resolve().parent
motion=json.loads((OUT/'frame_motion.json').read_text(encoding='utf-8'))[1:]
low=[r for r in motion if r['mean_frame_difference']<0.35]
repeat=[r for r in motion if r['frame']%6==4]
others=[r for r in motion if r['frame']%6!=4]
audio=json.loads((OUT/'audio_envelope.json').read_text(encoding='utf-8'))
signal=np.array([r['positive_spectral_flux'] for r in audio['samples']])
signal=(signal-signal.mean())/signal.std()
scores=[{'lag_seconds':lag*0.01,'correlation':float(np.mean(signal[:-lag]*signal[lag:]))} for lag in range(30,101)]
best=sorted(scores,key=lambda r:r['correlation'],reverse=True)[:5]
result={
 'method':'Adjacent frame mean absolute difference at 320x180, RGB intensity range 0..255; near-duplicate threshold 0.35.',
 'frames':595,'container_fps':30,'near_duplicate_count':len(low),
 'near_duplicate_indices':[r['frame'] for r in low],
 'all_near_duplicates_match_frame_mod6_equals4':all(r['frame']%6==4 for r in low),
 'all_mod6_equals4_are_near_duplicates':all(r['mean_frame_difference']<0.35 for r in repeat),
 'periodic_repeat_mad_range':[min(r['mean_frame_difference'] for r in repeat),max(r['mean_frame_difference'] for r in repeat)],
 'other_frame_mad_range':[min(r['mean_frame_difference'] for r in others),max(r['mean_frame_difference'] for r in others)],
 'inference':'Consistent with 25fps source converted to 30fps by duplication. Original source frame rate is not verified.',
 'suggested_reference_index_to_unique_index':'n - floor((n+2)/6), n is zero-based reference frame index',
 'production_caution':'Match observed cadence during final export; do not hold object animation before motion-blur sampling. Render unique frames with continuous subframe animation, then apply repeat map.',
 'audio_periodicity_candidates':best,
 'audio_caution':'Signal periodicity only; not a verified tempo or perceptual beat/transient classification.'
}
(OUT/'cadence_analysis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='near_duplicate_indices'},indent=2))
