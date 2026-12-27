#define main unused_orbit
#include "orbit27.cpp"
#undef main
vector<B> texture(3840*2560*3);
V lookup(int i,int j){
 auto p=&texture[(j*3840+i)*3];return {double(p[0]),double(p[1]),double(p[2])};
}
V sample(double x,double y){
 x=clamp(x*2,0.,3838.999);y=clamp(y*2,0.,2558.999);
 int i=int(x),j=int(y);
 return blend(blend(lookup(i,j),lookup(i+1,j),x-i),blend(lookup(i,j+1),lookup(i+1,j+1),x-i),y-j);
}

// Optical depth from (impact,z) toward +infinity. Negative tangent altitudes
// are needed for outward solar paths that miss the ground ahead of them.
constexpr int nh=1400,nz=1280;
V column[nh+1][nz+1];
void columns(){
 for(int i=0;i<=nh;i++){
  double b=R-20+i*.1; V sum{};
  for(int j=nz-1;j>=0;j--){
   sum=sum+absorb(max(0.,hypot(b,2.*j-1279)-R))*2.;
   column[i][j]=sum;
  }
 }
}
V path(double b,double z){
 double i=clamp((b-R+20)*10,0.,nh-.00001),j=clamp(z*.5+640,0.,nz-.00001);
 int a=i,d=j;
 return blend(blend(column[a][d],column[a][d+1],j-d),
              blend(column[a+1][d],column[a+1][d+1],j-d),i-a);
}
const double eye=R+430, horizon=sqrt(eye*eye-R*R), alpha0=asin(R/eye);
double elevation(double t){return alpha0+(-18+26*t)/horizon;}
constexpr int rows=481,cols=41;
V grid[rows][cols];
// z increases toward the observer. Sun direction decomposed along inward
// viewing ray (mu) and outward impact vector (nu) at closest approach.
V solve(double h,double az,double t){
 double b=R+h,theta=asin(b/eye),sun=elevation(t);
 double mu=cos(theta)*cos(sun)+sin(theta)*sin(sun)*cos(az);
 double nu=cos(theta)*sin(sun)*cos(az)-sin(theta)*cos(sun);
 double g=.76,pr=3*(1+mu*mu)/(16*M_PI);
 double pm=(1-g*g)/(4*M_PI*pow(1+g*g-2*g*mu,1.5));
 V tau{},sum{};
 for(double z=1278;z>-1280;z-=4){
  double r=hypot(b,z),a=r-R;
  if(a>120)continue;
  double along=b*nu-z*mu,impact=sqrt(r*r-along*along);
  V d=absorb(a)*4;
  if(along>0||impact>=R){
   V source=blue*(pr*exp(-a/8))+mie*(.9*pm*exp(-a/1.2));
   sum=sum+expneg(tau+d*.5+path(impact,along))*source*4;
  }
  tau=tau+d;
 }
 return sum;
}
V skyLight(double h,double az){
 if(h<0||h>=120)return {};
 double i=h*4,j=abs(az)*200;
 int a=i,b=j;
 if(b>=cols-1)abort();
 return blend(blend(grid[a][b],grid[a][b+1],j-b),
              blend(grid[a+1][b],grid[a+1][b+1],j-b),i-a);
}
// Lens response follows the integral of transmitted red over the visible disk.
double aperture;
double response(double t){
 double flux=0, radius=.00465*horizon;
 for(double h=.025;h<20;h+=.05){
  double y=h+18-26*t;
  flux+=.1*sqrt(max(0.,radius*radius-y*y))*expneg(path(R+h,-1280)).x;
 }
 return 1-exp(-flux/22);
}
double edge(double x){return 705+.000050*(x-475)*(x-475);}
// impact parameter at camera ray angle. Intersect the shallow cloud deck
// and reproject its longitude in the source camera as the observer advances.
V camera(int x,int y,double t){
 double u=.82*(x-960),v=.82*(y-540);
 double roll=(-.034)*(t-.5),q=u*cos(roll)-v*sin(roll);
 double X=960+q+115*(t-.5);
 double Y=705+v*cos(roll)+u*sin(roll)+42*(t-.5);
 double h=edge(X)-Y;
 double H=R+430,D=sqrt(H*H-R*R),alpha=asin(R/H);
 double theta=alpha+h/4950;
 double b=H*sin(theta);
 double d=H*cos(theta)-sqrt(max(0.,R*R-b*b));
 double arc=atan2(d*sin(theta),H-d*cos(theta));
 double shift=(t-.5)*7.66*4.25;
 double a=arc+shift/R;
 double dh=(atan2(R*sin(a),H-R*cos(a))-theta)*4950;
 double X2=X+4950*shift*.41/d;
 double Y2=edge(X2)-h-dh;
 double f=ramp(0,30,-h);
 V im=blend(sample(X,Y),sample(X2,Y2),f);
 double hkm=b-R;

 double az=(X-835-114*t)/(4950*sin(alpha0));
 double sun=elevation(t),axial=(theta-sun)*D,dx=az*sin(alpha0)*D;
 double dist=D*sqrt(2*(1-cos(theta-sun)+sin(theta)*sin(sun)*(1-cos(az))));
 double disc=ramp(.00465*D+.28,.00465*D-.28,dist);
 V direct=hkm>=0?expneg(path(b,-1280))*(disc*240):V{};
 V skyRadiance=skyLight(hkm,az)*(4+4*t);
#ifdef NO_SCATTER_TEST
 skyRadiance={};
#endif
 // Display response of lens and sensor, separate from atmospheric radiance.

 double flare=exp(-abs(dx+axial*.055)/5.-abs(axial)/38.);
 double bloom=exp(-dist/12)*aperture;
 V lens=V{1,.135,.016}*(1.9*bloom)+V{1,.052,.006}*(flare*aperture*.47);
 V scatter=skyRadiance+direct+lens;
 V base=im*(1./255);
 double day=ramp(-5,6,hkm);
 base=base*base*(.036+.06*t+(.36+.30*t)*day);
 base=base*blend(V{1.,.61,.43},white,ramp(1,15,hkm));
 V rgb=white-(white-base)*expneg(scatter);return V{sqrt(rgb.x),sqrt(rgb.y),sqrt(rgb.z)}*255;
}
int main(int argc,char**argv){
 columns();
 bool probe=argc==1;
 if(!probe&&fread(texture.data(),1,texture.size(),stdin)!=texture.size())return 4;
 vector<B> out(1920*1080*3);
 for(int k=0;k<102;k++){
 if(probe&&k!=0&&k!=51&&k!=101)continue;
 if(!probe&&argc>2&&k!=atoi(argv[2]))continue;
 double t=k/101.; aperture=response(t);
 auto prepare=[&](int m){
  for(int i=m;i<rows;i+=4)for(int j=0;j<cols;j++)
   grid[i][j]=solve(i*.25,j*.005,t);
 };
 thread workers[4];
 for(int m=0;m<4;m++)workers[m]=thread(prepare,m);
 for(auto& w:workers)w.join();
 if(probe){
  for(double h:{0.,.38,1.75,3.14,5.61,8.,12.42,18.86,25.,34.3,48.68,67.,91.15})
  for(double az:{0.,.0037,.0362,.0881,.165}){
   V v=skyLight(h,az),d=expneg(path(R+h,-1280));
   printf("%d %.8f %.8f %.12g %.12g %.12g %.12g %.12g %.12g\n",k,h,az,v.x,v.y,v.z,d.x,d.y,d.z);
  }
  continue;
 }
 auto worker=[&](int m){
 for(int y=m;y<1080;y+=4)for(int x=0;x<1920;x++){
 auto col=camera(x,y,t);int i=3*(y*1920+x);
 double d=(((unsigned)i*2654435761u+k*257u)>>16)/65536.;
 for(double c:{col.x,col.y,col.z})out[i++]=clamp(c+d,0.,255.);
 }};
 for(int m=0;m<4;m++)workers[m]=thread(worker,m);
 for(auto& w:workers)w.join();
 fwrite(out.data(),1,out.size(),stdout);
 }
}
