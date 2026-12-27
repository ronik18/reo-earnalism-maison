#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <thread>
using namespace std;
using B=unsigned char;
const double rad=M_PI/180.,R=6378.137,F=1-1/298.257223563;
double clamp01(double a){return clamp(a,0.,1.);}
double ramp(double a,double b,double x){double q=clamp01((x-a)/(b-a));return q*q*(3-2*q);}
struct V{
 double x,y,z;
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(double k)const{return {x*k,y*k,z*k};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
 double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V unit()const{return *this*(1/sqrt(dot(*this)));}
};
V white{1,1,1};
V expneg(V v){return {exp(-v.x),exp(-v.y),exp(-v.z)};}
V blend(V a,V b,double k){return a*(1-k)+b*k;}
struct Map{
 int w,h,c;vector<B> data;
 void load(const char* path,int size,int channels){
 w=size;h=w/2;c=channels;data.resize(w*h*c);
 auto f=fopen(path,"rb"); if(!f||fread(data.data(),1,data.size(),f)!=data.size())exit(4);fclose(f);}
 V read(int x,int y){
 B *p=&data[(y*w+(x&(w-1)))*c];return c==1?white*p[0]:V{double(p[0]),double(p[1]),double(p[2])};}
 V uv(double u,double v){
 double x=(u+.5)*w-.5,y=clamp((.5-v)*h-.5,0.,h-1.001);
 int i=floor(x),j=floor(y);
 return blend(blend(read(i,j),read(i+1,j),x-i),blend(read(i,j+1),read(i+1,j+1),x-i),y-j);}
} land,sky,lights;
const V blue{.0058,.0135,.0331},mie{.021,.021,.021},ozone{.00065,.00188,.000085};
V absorb(double h){
 return blue*exp(-h/8)+mie*exp(-h/1.2)+ozone*max(0.,1-abs(h-25)/15);}
V optical[601][1281];
void table(){
 for(int i=0;i<=600;i++){
 double b=R+i*.2;V total{};
 for(int j=1280;j>=0;j--){double z=(j-640)*2.;total=total+absorb(hypot(b,z)-R)*2;optical[i][j]=total;}
 }}
V depth(double b,double z){
 double i=clamp((b-R)*5,0.,599.999),j=clamp(z*.5+640,0.,1279.999);
 int a=i,d=j;
 return blend(blend(optical[a][d],optical[a][d+1],j-d),blend(optical[a+1][d],optical[a+1][d+1],j-d),i-a);
}
// Tangent-ray integral in kilometres. Integrate single scattering on both sides of closest approach.
V scatter(double alt,double sun,double sep){
 double b=R+alt;V sum{},tau{};
 double start=b<R?sqrt(R*R-b*b): -1152.;
 double mu=cos(hypot(sun,sep)),g=.76;
 double pR=.05968*(1+mu*mu),pM=.07958*(1-g*g)/pow(1+g*g-2*g*mu,1.5);
 for(double z=1152;z>start;z-=8){
 double h=hypot(b,z)-R;if(h>110)continue;
 V d=absorb(h)*8;
 double along=b*sin(sun)-z*cos(sun),impact=sqrt(b*b+z*z-along*along);
 double vis=along>0?1:ramp(R-1.2,R+1.2,impact);
 V source=blue*(pR*exp(-h/8))+mie*(.9*pM*exp(-h/1.2));
 sum=sum+expneg(tau+d*.5+depth(impact,along))*source*(8*vis);
 tau=tau+d;
 }
 return sum;
}
V profile[1201][41];
double sy,sx,km,curve;
void atmosphere(double t,bool dawn){
 km=dawn?.31:.38;
 sx=dawn?1140-198*t:880+258*t;
 sy=dawn?-17+24*t:2-27*t;
 curve=km/(2*R);
 for(int i=0;i<=1200;i++){
 double h=i*.1-16;
 for(int j=0;j<=40;j++)
 profile[i][j]=scatter(h,(sy-h)/2350.,j*.012);
 }}
V limb(int x,int y,double t,bool dawn){
 double X=x-960,edge=(dawn?610:545)+curve*X*X+(dawn?-.033:.11)*X+(dawn?-34:42)*t;
 double h=(edge-y)*km, dx=(x-sx),dz=h-sy;
 double i=clamp((h+16)*10,0.,1199.99),j=abs(dx)*km/2350/.012;
 int a=i,b=j;
 V v=blend(blend(profile[a][b],profile[a][b+1],j-b),blend(profile[a+1][b],profile[a+1][b+1],j-b),i-a);
 double dist=hypot(dx*km,dz);
 double disc=ramp(11,10.6,dist)*ramp(-1,1,h);
 V beam=expneg(depth(R+max(h,0.),-1200))* (disc*610.);
 V radiance=v*(dawn?36:24)+beam;
 double u=.1+t*.027+X*.000029;
 double c=sky.uv(u,.24+h*.00094).x/255.;
 double clouds=c*ramp(4,-4,h)*exp(min(0.,h*.048));
 V sea=V{.19,.26,.33}*(clouds*(.39+.28*t));
 double halo=exp(-dist/12.)*ramp(-15,14,sy);
 radiance=radiance+V{1,.47,.21}*(halo*2);
 V mapped=white-expneg(radiance);
 return (V{sqrt(mapped.x),sqrt(mapped.y),sqrt(mapped.z)}*ramp(-13,0,h)+sea)*252;
}
V earth(int x,int y,double t){
 double lat0=19.98*rad,lon0=(-160+20*t)*rad;
 V cam{0,sin(lat0),cos(lat0)},up{0,cam.z,-cam.y};
 V eye=cam*5.2;
 V ray=(up*(539.5-y)+V{1,0,0}*(x-959.5)-cam*2540).unit();
 V eyeN{eye.x,eye.y/F,eye.z},dir{ray.x,ray.y/F,ray.z};
 double a=dir.dot(dir),b=eyeN.dot(dir),c=eyeN.dot(eyeN);
 double delta=b*b-a*(c-1);
 if(delta<-.004)return {};
 auto hit=[&](double r){return eye+ray*((-b-sqrt(max(0.,b*b-a*(c-r*r))))/a);};
 V p=hit(1),q=hit(1.0015);
 V n=V{p.x,p.y/(F*F),p.z}.unit();
 double mu=clamp01(-n.dot(ray));
 double u=(atan2(p.x,p.z)+lon0)/(2*M_PI),v=asin(n.y)/M_PI;
 double w=(atan2(q.x,q.z)+lon0)/(2*M_PI),l=asin(q.unit().y)/M_PI;
 double drift=t*(.012*cos(17*l)+.006);
 auto clouds=[&](double i,double j){
 return sky.uv(i+drift,j+.003*t*sin(24*i+19*j)).x/255.;
 };
 double opacity=ramp(.0,.94,clouds(w,l)),shadow=clouds(u+.00075,v-.00045);
 V tex=land.uv(u,v);
 double ocean=ramp(0,17,tex.z-tex.x);
 V albedo=blend(tex*1.14,tex*1.40+V{11,17,23},ocean);
 V sun=(cam*.91+up*.26+V{.31,0,0}).unit();
 double light=clamp01(n.dot(sun));
 V base=albedo*(1-.46*shadow);
 double gloss=pow(clamp01(n.dot((sun-ray).unit())),75)*ocean;
 base=base+V{32,39,40}*gloss;
 V scene=blend(base,V{244,244,242},opacity)*(.11+.78*sqrt(light));
 return (scene+V{30,65,109}*pow(1-mu,3))*ramp(-.004,-.001,delta);
}
V composite(int x,int y,double t){
 double lon=-92+146*(x+.5)/1920+6*t,lat=73-82.125*(y+.5)/1080;
 double u=lon/360,v=lat/180;
 double angle=(lon+72+39*t)*rad;
 double mu=cos(lat*rad)*cos(angle)*.986-sin(lat*rad)*.166;
 double day=ramp(-.043,.042,mu);
 V tex=land.uv(u,v);
 double ocean=ramp(-1,11,tex.z-tex.x);
 double cloud=sky.uv(u+.007*t,v).x/255.;
 V lit=blend(tex*1.27,tex*1.9+V{6,57,79},ocean);
 lit=blend(lit,V{240,245,249},cloud*.43)*(.84+.24*sqrt(max(0.,mu)));
 double em=clamp01((lights.uv(u,v).x-21)/234);
 V dark=tex*V{.088,.121,.187}+V{2,5,14}+V{243,187,103}*pow(em,.72);
 return blend(dark,lit,day)+V{24,16,9}*exp(-mu*mu*1100);
}
int main(int argc,char**argv){
 int id=atoi(argv[1]),frames=atoi(argv[2]);
 sky.load("sessions/v27/sky",2048,1);
 if(id==37||id==90)land.load("sessions/v27/land",8192,3);
 if(id==90)lights.load("sessions/v27/light",8192,1);
 if(id==25||id==65)table();
 vector<B> out(1920*1080*3);
 for(int f=0;f<frames;f++){
 double t=argc>3?atof(argv[3]):f/double(frames-1);
 if(id==25||id==65)atmosphere(t,id==25);
 auto render=[&](int k){
 for(int y=k;y<1080;y+=5)for(int x=0;x<1920;x++){
 V c=id==37?earth(x,y,t):id==90?composite(x,y,t):limb(x,y,t,id==25);
 int i=(y*1920+x)*3;
 unsigned hash=(unsigned)i*2654435761u+f*7927u;double d=(hash>>16)/65536.;
 for(double q:{c.x,c.y,c.z})out[i++]=clamp(q+d,0.,255.);
 }};
 thread workers[5];for(int k=0;k<5;k++)workers[k]=thread(render,k);for(auto &w:workers)w.join();
 fwrite(out.data(),1,out.size(),stdout);
 }return 0;}
