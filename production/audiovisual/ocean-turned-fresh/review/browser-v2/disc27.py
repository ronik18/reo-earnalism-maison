"""Measure the rendered disc in the decoded film. Compare to the approximate projected diameters."""
import numpy as np, json, subprocess as sp
from pathlib import Path
lat=np.radians(19.98)
f=1-1/298.257223563
d=5.2
a=2540/np.sqrt(d*d-1)
b=np.sqrt(np.cos(lat)**2*f*f+np.sin(lat)**2)
data=dict(equatorial_radius_km=6378.137,polar_radius_km=6378.137*f,polar_ratio=f,eye_equatorial_radii=d,focal_px=2540,center_px=[959.5,539.5],camera_lat_deg=19.98,central_longitude_deg=[-160,-140],approximate_projected_diameters_px=[2*a,2*a*b],cloud_shell_ratio=1.0015)
def span(q):
    idx=np.flatnonzero(q>22)
    return [int(idx[0]),int(idx[-1]),int(idx[-1]-idx[0]+1)]
rows=[]
with sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(6775/24),'-i','final27/ocean-master-v2.7.mp4','-frames:v','125','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE) as p:
    for i in range(125):
        im=np.frombuffer(p.stdout.read(1920*1080*3),np.uint8).reshape(1080,1920,3)
        rows.append([i,*span(im[540].max(1)),*span(im[:,960].max(1))])
assert p.returncode==0
for name,start,end in [('pinned_render',0,18),('blend',18,32),('model',32,125)]:
    X=np.array(rows[start:end])
    data[name]=[[min(col).item(),max(col).item()] for col in (X[:,3],X[:,6],X[:,6]/X[:,3])]
print(data)
data['frame_horizontal_vertical_bounds_and_widths']=rows
Path('evidence/27/disc.json').write_text(json.dumps(data,indent=2)+'\n')
