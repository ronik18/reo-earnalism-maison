"""Small, deterministic pre-render warnings for matched image and motion proofs.

The author supplies a subject region, a stationary anchor and a halo/background
region. A known-good image or clip should use identical projection, scale and display
transfer. Report measurement flags for human review. No output is an acceptance.
"""
import math
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Thresholds:
    detail_ratio: float = .75
    spread_ratio: float = .75
    anchor_px: float = 1.0
    highlight_fraction: float = .08
    motion_step_spike: float = 2.7

    def __post_init__(self):
        if not all(math.isfinite(x) and x>0 for x in vars(self).values()):
            raise ValueError('Invalid diagnostic thresholds')


def luma(rgb):
    if len(rgb.shape)!=3 or rgb.shape[2]!=3 or rgb.dtype!=np.uint8:
        raise ValueError('Expected an 8-bit display RGB image')
    return (rgb.astype(np.float32) @ np.array([.2126,.7152,.0722],np.float32))/255


def crop(image,box):
    x0,y0,x1,y1=box
    h,w=image.shape[:2]
    if not (0<=x0<x1<=w and 0<=y0<y1<=h and x1-x0>=12 and y1-y0>=12):
        raise ValueError('Invalid or insufficient matched region')
    return image[y0:y1,x0:x1]


def spatial_metrics(im):
    q=np.percentile(im,[5,95,99])
    high=np.hypot(np.diff(im,axis=1)[:-1],np.diff(im,axis=0)[:,:-1])
    return {'luma_p95_minus_p05':float(q[1]-q[0]),'detail_rms':float(np.sqrt(np.mean(high**2))),
            'luma_p99':float(q[2]),'bright_fraction':float((im>.975).mean())}


def spatial_compare(rgb,reference,roi,thresholds=Thresholds()):
    if rgb.shape!=reference.shape:
        raise ValueError('Compare matched resolution and framing')
    v=spatial_metrics(crop(luma(rgb),roi))
    r=spatial_metrics(crop(luma(reference),roi))
    if r['detail_rms']<=1e-6 or r['luma_p95_minus_p05']<=1e-6:
        raise ValueError('The reference region needs identifiable edges and tonal spread')
    flags=[]
    if v['detail_rms']/r['detail_rms']<thresholds.detail_ratio:flags.append('SOFT_DETAIL')
    if v['luma_p95_minus_p05']/r['luma_p95_minus_p05']<thresholds.spread_ratio:flags.append('LOW_LOCAL_CONTRAST')
    if v['bright_fraction']>r['bright_fraction']+thresholds.highlight_fraction:flags.append('POSSIBLE_CLOUD_HIGHLIGHT_CRUSH')
    return dict(metrics=v,reference_metrics=r,warnings=flags,acceptance='HUMAN_REVIEW_REQUIRED')


def phase_delta(first,second):
    h,w=first.shape
    window=np.hanning(h)[:,None]*np.hanning(w)[None,:]
    a=np.fft.rfft2((first-first.mean())*window)
    b=np.fft.rfft2((second-second.mean())*window)
    z=a*np.conj(b)
    magnitude=np.abs(z)
    if magnitude.max()<1e-8:
        raise ValueError('Cannot register a flat image region')
    corr=np.fft.irfft2(z/np.maximum(magnitude,1e-8),s=(h,w))
    index=np.unravel_index(corr.argmax(),corr.shape)
    out=[int(v if v<=n//2 else v-n) for v,n in zip(index,(h,w))]
    return out,float(corr[index])


def temporals(decoded,anchor,moving,thresholds=Thresholds()):
    previous=None
    deltas=[];energy=[]
    for raw in decoded:
        im=luma(raw)
        still,image=crop(im,anchor),crop(im,moving)
        if previous is not None:
            delta,confidence=phase_delta(previous[0],still)
            deltas.append((delta,confidence))
            energy.append(float(np.abs(image-previous[1]).mean()))
        previous=still,image
    if len(deltas)<11:
        raise ValueError('At least 12 consecutive decoded frames are required')
    good=[math.hypot(*delta) for delta,conf in deltas if conf>.2]
    median=float(np.median(energy))
    flags=[]
    if not good:flags.append('ANCHOR_REGISTRATION_INCONCLUSIVE')
    if any(value>thresholds.anchor_px for value in good):flags.append('STATIONARY_ANCHOR_SHIFT')
    if median<.0002:flags.append('MOTION_REGISTRATION_INCONCLUSIVE_OR_STATIC')
    if median>.0002 and max(energy)>thresholds.motion_step_spike*median:flags.append('MOTION_STEP_OUTLIER')
    return dict(pairs=len(deltas),phase_registration_good_pairs=len(good),anchor_max_measured_px=max(good,default=None),
                median_normalized_motion_delta=median,maximum_normalized_motion_delta=max(energy),warnings=flags,
                acceptance='HUMAN_REVIEW_REQUIRED')
