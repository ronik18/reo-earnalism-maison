import numpy as np
R=6371.0
# US Standard Atmosphere 1976 (to 47 km): layers (base km, base T K, lapse K/km)
L=[(0,288.15,-6.5),(11,216.65,0.0),(20,216.65,1.0),(32,228.65,2.8),(47,270.65,0.0)]
def TP(z):
    g0=9.80665;M=0.0289644;Rg=8.31446; p=101325.0
    for i,(zb,Tb,lap) in enumerate(L):
        zt=L[i+1][0] if i+1<len(L) else 100
        top=min(z,zt)
        if lap==0: p*=np.exp(-g0*M*(top-zb)*1000/(Rg*Tb))
        else: p*=((Tb+lap*(top-zb))/Tb)**(-g0*M/(Rg*lap/1000))
        if z<=zt: return Tb+lap*(z-zb),p
    return Tb,p
def ndens(z):  # molecules per cm3
    T,p=TP(z); return p/(1.380649e-23*T)*1e-6
n0=ndens(0)
lam=np.array([436,547,617,686.])
# sea-level vertical Rayleigh optical depth, Bucholtz (1995)-type fit, lambda in um
def tauR0(l):
    um=l/1000; A,B,C,D=(0.00864,3.916,0.074,0.050); return A*um**-(B+C*um+D/um)
tR0=tauR0(lam)
H_sea=8.43  # km: column = n0*H gives the sea-level column
# ozone: Gaussian profile, column 300 DU = 8.07e18 cm-2
def o3(z,zc,s): n=8.07e18/(s*1e5*np.sqrt(2*np.pi)); return n*np.exp(-(z-zc)**2/(2*s*s))
xs=np.array([0.15e-21,3.2e-21,4.6e-21,1.3e-21])   # cm2, Chappuis, from memory (+-20%; 436 nm only to a factor 2)
def slant(zt,f):
    s=np.linspace(-1500,1500,30001); ds=(s[1]-s[0])*1e5
    z=np.sqrt((R+zt)**2+s**2)-R; return (f(z)*ds).sum()
colR=lambda z: np.array([ndens(v) for v in z])
for zt in [7.5,10,12,14,16.7,17.5,19.2,22,25]:
    NR=slant(zt,colR)      # molecules cm-2 along tangent
    tauR=tR0*NR/(n0*H_sea*1e5)
    for zc,sg in [(22,5),(22,7)]:
        NO=slant(zt,lambda z: o3(z,zc,sg)); tauO=xs*NO
        T=np.exp(-(tauR+tauO)); Tn=np.exp(-tauR)
        # sun ~ flat in these 4 bands relative ratio: report transmission ratios (multiply by solar colour in linear RGB separately)
        if sg==5: print(f'zt {zt:5.1f}  tauR {np.round(tauR,2)}  ', end='')
        print(f'O3({zc},{sg}) tauO {np.round(tauO,2)} T436/T617 {T[0]/T[2]:.2f} T547/T617 {T[1]/T[2]:.2f} | no O3: {Tn[0]/Tn[2]:.2f} {Tn[1]/Tn[2]:.2f}', end='   ')
    print()
