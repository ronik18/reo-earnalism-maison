"""Offline layout and sound checks. Never grants release clearance."""
from fractions import Fraction
from math import ceil,isfinite

def minimum_frames(words):
    if type(words) is not int or words < 1:
        raise ValueError('positive word count required')
    return max(48,24+8*words)

def design_findings(labels,static_runs,frames,large_water_frames,lufs,peak):
    if type(frames) is not int or frames<=0 or type(large_water_frames) is not int or not 0<=large_water_frames<=frames:
        raise ValueError('invalid coverage')
    if not labels or not static_runs or not all(isfinite(v) for v in (lufs,peak)):
        raise ValueError('missing measurements')
    if any(type(n) is not int or n<=0 for n in static_runs) or sum(static_runs)!=frames:
        raise ValueError('incomplete run partition')
    issues=[]
    if max(static_runs)>144: issues.append('static')
    if large_water_frames<ceil(Fraction(35*frames,100)): issues.append('water-share')
    if not -15<=lufs<=-13: issues.append('loudness')
    if peak > -1: issues.append('peak')
    for i,row in enumerate(labels):
        height=row['cap_px']
        if not isfinite(height) or height<30 or (height<40 and row['space_for_40'] is not False):
            issues.append((i,'height'))
        count=row['consecutive_full_frames']
        if type(count) is not int or not minimum_frames(len(row['text'].split()))<=count<=frames:
            issues.append((i,'duration'))
        for key in ('box_complete','watermark_clear','keyed_at_entry'):
            if row[key] is not True: issues.append((i,key))
    return issues
