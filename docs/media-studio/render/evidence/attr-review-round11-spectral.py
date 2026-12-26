import numpy as np
exec(open('ozone.py').read().split("lam=np.array")[0])   # reuse atmosphere, slant() defined below again
R=6371.0
def o3(z,zc,s): n=8.07e18/(s*1e5*np.sqrt(2*np.pi)); return n*np.exp(-(z-zc)**2/(2*s*s))
def slant(zt,f):
    s=np.linspace(-1500,1500,30001); ds=(s[1]-s[0])*1e5
    z=np.sqrt((R+zt)**2+s**2)-R; return (f(z)*ds).sum()
lam=np.arange(380,701,5.0)
def g(l,m,s1,s2): s=np.where(l<m,s1,s2); return np.exp(-0.5*((l-m)/s)**2)
xb=1.056*g(lam,599.8,37.9,31.0)+0.362*g(lam,442.0,16.0,26.7)-0.065*g(lam,501.1,20.4,26.2)
yb=0.821*g(lam,568.8,46.9,40.5)+0.286*g(lam,530.9,16.3,31.1)
zb=1.217*g(lam,437.0,11.8,36.0)+0.681*g(lam,459.0,26.0,13.8)
M=np.array([[3.2406,-1.5372,-0.4986],[-0.9689,1.8758,0.0415],[0.0557,-0.2040,1.0570]])
def bb(l,T=5772.0):
    l=l*1e-9; h=6.626e-34;c=3e8;k=1.381e-23; return 1/l**5/(np.exp(h*c/(l*k*T))-1)
tab=np.array([[380,0.0],[400,0.005],[420,0.03],[440,0.15],[460,0.35],[480,0.8],[500,1.4],[525,2.2],[550,3.3],[575,4.8],[600,5.1],[625,4.2],[650,2.4],[675,1.5],[700,0.85]])
sO3=np.interp(lam,tab[:,0],tab[:,1])*1e-21
um=lam/1000; tR0=0.00864*um**-(3.916+0.074*um+0.050/um)
H_sea=8.43
def rgb(spec):
    X=(spec*xb).sum();Y=(spec*yb).sum();Z=(spec*zb).sum(); return M@np.array([X,Y,Z])
sun=bb(lam); s0=rgb(sun); print('Sun itself, linear sRGB normalised: R %.3f G %.3f B %.3f -> G/R %.3f B/R %.3f'%(*(s0/s0[0]),s0[1]/s0[0],s0[2]/s0[0]))
print(' zt km | Rayleigh only G/R B/R | +O3 sigma5 G/R B/R | +O3 sigma7 G/R B/R | relative to the Sun (sigma 7): G/R B/R | rel. luminance')
Y0=(sun*yb).sum()
for zt in [5,7.5,9.6,10,12,14,16.7,17.5,19.2,22,25,30]:
    NR=slant(zt,lambda z: np.array([ndens(v) for v in z])); tR=tR0*NR/(n0*H_sea*1e5)
    out=[]
    for sg in [None,5,7]:
        tO=0 if sg is None else sO3*slant(zt,lambda z: o3(z,22,sg))
        c=rgb(sun*np.exp(-(tR+tO))); out.append((c[1]/c[0],c[2]/c[0])); 
        if sg==7: Y=(sun*np.exp(-(tR+tO))*yb).sum()
    rel=(out[2][0]/(s0[1]/s0[0]),out[2][1]/(s0[2]/s0[0]))
    print(f'{zt:5.1f} | {out[0][0]:.3f} {out[0][1]:.3f} | {out[1][0]:.3f} {out[1][1]:.3f} | {out[2][0]:.3f} {out[2][1]:.3f} | {rel[0]:.3f} {rel[1]:.3f} | {Y/Y0:.3f}')
