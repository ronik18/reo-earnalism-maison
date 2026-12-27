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
// Map sampler and WGS84 intersection adapted from orbit27.cpp.
// Camera and sun expressed in the pin's local meridian basis.
constexpr int W=1920,H=1080,N=30;
const V cam{0,sin(20*rad),cos(20*rad)},up{0,cam.z,-cam.y},eye=cam*5.2;
const V sun=cam*.91115277-up*.05620301+V{.40821789,0,0};
constexpr double lens=47.63438*W/36;
V coeff[N],res[H][W];
B pin[H][W][3],out[H][W][3];
V original(int x,int y){auto p=pin[y][x];return {double(p[0]),double(p[1]),double(p[2])};}
V correction(V pos,double angle,double latShift){
 double r=hypot(pos.x,pos.z),lon=atan2(pos.x,pos.z)+angle;
 double lat=atan2(pos.y/F,r)+latShift;
 V h=V{cos(lat)*sin(lon),F*sin(lat),cos(lat)*cos(lon)}*hypot(r,pos.y/F);
 double scale=lens/(5.2-cam.dot(h)),x=959.5+scale*h.x,y=539.5-scale*up.dot(h);
 int i=floor(x),j=floor(y);
 if(i<0||i>=W-1||j<0||j>=H-1)return {};
 return blend(blend(res[j][i],res[j][i+1],x-i),blend(res[j+1][i],res[j+1][i+1],x-i),y-j);
}
V render(int x,int y,double t,bool fit){
 V ray=(up*(539.5-y)+V{1,0,0}*(x-959.5)-cam*lens).unit();
 V e{eye.x,eye.y/F,eye.z},d{ray.x,ray.y/F,ray.z};
 double a=d.dot(d),b=e.dot(d),c=e.dot(e),delta=b*b-a*(c-1);
 if(delta<=0)return original(x,y);
 auto hit=[&](double r){return eye+ray*((-b-sqrt(b*b-a*(c-r*r)))/a);};
 V p=hit(1),q=hit(1.0015),n=V{p.x,p.y/(F*F),p.z}.unit();
 double mu=clamp01(-n.dot(ray)),sunDot=n.dot(sun);
 double light=sqrt(clamp01(sunDot)),rim=pow(1-mu,3);
 double spin=20*t*rad,lon=-160*rad+spin;
 auto latitude=[](V h){return atan2(h.y/F,hypot(h.x,h.z))/M_PI;};
 double u=(atan2(p.x,p.z)+lon)/(2*M_PI),v=latitude(p);
 double w=(atan2(q.x,q.z)+lon)/(2*M_PI),l=latitude(q);
 // Periodic longitude field, tapered at poles. Backtrace weather independently.
 double drift=t*(.012*cos(17*l)+.006),north=.003*t*sin(8*M_PI*w+19*l)*cos(M_PI*l);
 auto alpha=[&](double i,double j){return clamp01((sky.uv(i+drift,j+north).x/255.-.03)/.82);};
 double cloud=alpha(w,l),m=sqrt(cloud),z=1-cloud;
 double shadow=alpha(u+.00075,v-.00045);
 V tex=land.uv(u,v)*(1./255);
 double ocean=ramp(0,17./255,tex.z-tex.x),r=tex.x,g=tex.y,h=tex.z;
 // Fit one fixed display transfer to the approved plate. No frame auto-exposure.
 double f[N]={1,light,light*light,mu,rim,rim*light,m,m*light,cloud,cloud*light,
     cloud*cloud,cloud*cloud*light,m*mu,m*rim,cloud*rim,
     z*r,z*g,z*h,z*r*light,z*g*light,z*h*light,z*ocean,z*ocean*light,
     z*shadow,z*r*shadow,z*g*shadow,z*h*shadow,z*ocean*shadow,
     m*light*light,z*ocean*mu};
 if(fit){if(x%3==0&&y%3==0&&mu>.09){fwrite(f,sizeof(double),N,stdout);fwrite(pin[y][x],1,3,stdout);}return {};}
 V model{};for(int i=0;i<N;i++)model=model+coeff[i]*f[i];
 // Suppress extrapolated bright land values outside the sunlit hemisphere.
 model=blend(V{3,6,11},model,ramp(-.07,.065,sunDot));
 if(t==0){res[y][x]=original(x,y)-model;return original(x,y);}
 // Carry only the fine initial shading error on the corresponding shells.
 double weight=1-ramp(0,.28,t);
 if(weight>0){
   V s=correction(p,spin,0),k=correction(q,spin+2*M_PI*drift,M_PI*north);
   model=model+blend(s,k,ramp(.01,.18,cloud))*weight;
 }
 return blend(original(x,y),model,ramp(.02,.17,mu));
}
int main(int argc,char**argv){
 land.load("sessions/v27/land",8192,3);sky.load("sessions/v27/sky",2048,1);
 if(fread(pin,1,sizeof(pin),stdin)!=sizeof(pin))return 2;
 if(argc==1){for(int y=0;y<H;y++)for(int x=460;x<1460;x++)render(x,y,0,true);return 0;}
 if(fread(coeff,1,sizeof(coeff),stdin)!=sizeof(coeff))return 3;
 for(int frame=0;frame<=atoi(argv[1]);frame++){
  double t=(frame-8*(1-exp(-frame/8.)))/(106-8*(1-exp(-106/8.)));
  auto row=[&](int k){
   for(int y=k;y<H;y+=4)for(int x=460;x<1460;x++){
    V color=render(x,y,t,false);
    int ch=0;for(double a:{color.x,color.y,color.z})out[y][x][ch++]=clamp(a+.5,0.,255.);
   }};
  thread threads[4];for(int k=0;k<4;k++)threads[k]=thread(row,k);for(auto &th:threads)th.join();
  if(frame>=2&&fwrite(out,1,sizeof(out),stdout)!=sizeof(out))return 4;
 }
}
