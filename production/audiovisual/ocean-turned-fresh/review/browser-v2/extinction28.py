"""Independent direct-beam numerical check. No inference about the empirical glow term."""
import hashlib,json,subprocess as sp
from pathlib import Path
import numpy as np
# Read actual depth() values from exactly the source bound in the asset inventory.
assets={i['id']:i for i in json.load(open('final28/final-assets.json'))['assets']}
for k in ('orbit27','sun28'):
 assert hashlib.sha256(Path(assets[k]['file']).read_bytes()).hexdigest()==assets[k]['sha256']
code=r'''
#define main solar_renderer
#include "orbit27.cpp"
#undef main
int main(){
 table();
 for(int i=0;i<=200;i++){
  double alt=.1*i;V x=depth(R+alt,-1200);
  printf("%.1f %.10f %.10f %.10f\n",alt,x.x,x.y,x.z);
 }
}
'''
exe='sessions/v28/test-path'
sp.run(['clang++','-I.','-std=c++17','-O2','-x','c++','-','-o',exe],input=code.encode(),check=True)
obs=np.fromstring(sp.check_output([exe]),sep=' ').reshape(-1,4)
# 25 m trapezoid quadrature on a symmetric tangent path 3000 km long.
s=np.arange(60001)*.025
weight=np.full(len(s),.05)
weight[[0,-1]]=.025
table=[]
for alt,*v in obs:
 z=np.hypot(6378.137+alt,s)-6378.137
 m=sum(weight*np.exp(-z/8))
 a=sum(weight*np.exp(-z/1.2))
 o=sum(weight*np.maximum(0,1-abs(z-25)/15))
 expected=np.array([m*.0058+a*.021+o*.00065,m*.0135+a*.021+o*.00188,m*.0331+a*.021+o*.000085])
 table.append([alt,*np.exp(-np.array(v)),*np.exp(-expected)])
a=np.array(table)
result=dict(master=assets['ocean-master']['sha256'],model=assets['sun28']['sha256'],grid='0.0 to 20 km tangent altitude in 100 m steps',terms='RGB direct transmission under the specified molecular, aerosol and ozone approximation',peak_absolute_error=float(np.max(abs(a[:,1:4]-a[:,4:]))),increasing_each_channel=bool((np.diff(a[:,1:4],axis=0)>0).all()),samples_alt_km_actual_rgb_expected_rgb=a[::20].tolist(),limits='Numerical agreement tests the stated extinction only. Does not validate in-scattered light, empirical exposure, artistic flare or absolute radiometry.')
print(result['peak_absolute_error'],result['increasing_each_channel'])
Path('evidence/28/extinction.json').write_text(json.dumps(result,indent=2)+'\n')
