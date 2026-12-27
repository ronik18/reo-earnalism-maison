// Scene is the frozen section.cpp with the projection and material hooks in ship28.py.
#include <thread>
#include <cstdint>
inline float hash2(int x,int y){
 unsigned a=uint32_t(x)*107339u+uint32_t(y)*7919u;
 a=(a^(a>>13))*1274126177u;return (a^(a>>16))/4294967296.f;
}
inline float noise(float x,float y){
 int i=floorf(x),j=floorf(y);x-=i;y-=j;x*=x*(3-2*x);y*=y*(3-2*y);
 return (1-y)*((1-x)*hash2(i,j)+x*hash2(i+1,j))+y*((1-x)*hash2(i,j+1)+x*hash2(i+1,j+1));
}
inline double bell(double x){return 1/(1+x*x);}
using Bytes=vector<unsigned char>;
V readAt(const Bytes& b,int x,int y){
 int k=(clamp(y,0,H-1)*W+clamp(x,0,W-1))*3;
 return {double(b[k]),double(b[k+1]),double(b[k+2])};
}
void contact(Bytes& b,int frame){
 // Intersect the exact original cylindrical shell and animated water plane.
 double t=frame/24.,D=t<9?2.68-.286*(t-5.2):1.593,cx=t<9?-.62+.09*(t-5.2):-.278;
 if(t>=19){D=1.04-.069*(t-19);cx=.12+.039*(t-19);}
 Bytes src=b;
 for(int x=0;x<W;x++){
  double u=(x-960)/1550.,B=D+1.2,F=1+u*u,A=B-u*(cx-.39),disc=A*A-F*(B*B+(cx-.39)*(cx-.39)-1.44);
  if(disc<=0)continue;
  double Z=(A-sqrt(disc))/F,X=cx+u*Z;
  double line=436+1550/Z*((t>=19?.18:.33)-.009*sin(4*X+3*t)-.005*sin(9*X-5*t)-.002*sin(17*X+6*t));
  double edge=smooth(0,.19,disc),crest=2.8*noise(x*.029-t*.76,t*.8)+1.4*noise(x*.086+t,t)-.6;
  for(int y=int(line)-80;y<min(H,int(line)+302);y++){
   double d=y-line,h=d+crest;
   V c=readAt(src,x,y),k=c;
   if(h<0){
    double wet=bell(h/14),bounce=noise(x*.024+t*.55,h*.085-t);
    k=c*(1-.29*wet)+V{31,52,62}*(wet*bounce)+V{17,20,24}*(bell(h/41)*bounce);
   }else{
    double a=noise(x*.017-t*.49,d*.15+t*1.16),r=noise(x*.043+t*.7,d*.38-t*2.1);
    double ripple=(a-.5)*1.5+(r-.5)*.63;
    int sx=x+int((5+.12*h)*ripple),sy=max(200,int(line-5-max(0.,h*(.91+ripple*.94)+9*ripple)));
    V reflection=readAt(src,sx,sy)*.67+V{6,14,21};
    double strength=bell(h/110)*(.51-.28*ripple)*(1-smooth(196,298,h));
    k=mix(c,reflection,strength);
    k=k*(1-.44*bell(h/4))+V{87,123,141}*(smooth(.36,.84,ripple)*bell(h/85));
    k=mix(k,{172,208,209},(.11+.61*smooth(.24,.76,a*r))*bell((h-1.9)/1.1));
   }
   k=mix(c,k,edge);
   int p=3*(y*W+x);b[p]=min(255.,k.x+.5);b[p+1]=min(255.,k.y+.5);b[p+2]=min(255.,k.z+.5);
  }
 }
}
thread_local double dx,dy,zoom,ox,oy;
double level(double x,double t){
 return 1.35*sin(x*.007+t*.8)+.85*sin(x*.014-t*1.35)+.46*sin(x*.049+2*t);
}
V coat(V k,V q,V n,V base,double x,double y,double t,double sea,bool tank,int mat,double fresh){
 double m=noise(q.x*1.5,q.y*2.4),fine=noise(q.x*6,q.y*8);
 if(mat==1){
  double plate=floor(q.x/(tank?2.:5.)),row=floor(q.y/1.75);
  double weld=abs(remainder(q.x,tank?2.:5.));
  double panel=hash2(int(plate),int(row));
  double streak=noise(q.x*3,q.y*.55);
  k=k*(.91+.09*m+.08*panel+.06*(fine-.5)+.08*(streak-.5)-.2*bell(weld/.035)+.10*bell((weld-.082)/.043));
  if(!tank){
   double turn=smooth(16,47,q.x);
   k=k*(.84+.24*bell((q.x+24)/14)) + V{75,104,127}*(.52*bell((q.x+32)/6)+.18*bell((q.x-8)/14)+.26*turn);
   k=k+V{122,80,36}*(.55*bell((q.x-42)/3.6));
   double lip=bell((y-488)/7);
   k=k*(1-.32*lip);
  }else k=k*(.88+.18*smooth(-7,7,q.x))+V{45,32,18}*bell((q.x-6.8)/.55);
 }else if(!tank){
  k=k*(.86+.18*smooth(-36,-23,q.x)+.09*m);
  if(base.x<30&&q.y>8)k=k+V{23,56,68}*(.3+.65*m);
 }
 if(sea>0){
  double pattern=noise(x*.023+t*.39,y*.042-t*.41)+.42*noise(x*.064-t*.65,y*.053+t*.42);
  k=k*(1-.32*smooth(16,175,sea)) + V{20,47,55}*(bell(sea/65)*smooth(.68,1.31,pattern));
 }else if(mat==1){
  k=k+V{33,60,69}*(bell(sea/24)*noise(x*.032+t,y*.13+t));
 }
 double r=noise(x*.043-t*.81,sea*.44+t);
 if(abs(sea)<2.8)k=mix(k,{193,245,238},(.62+.32*r)*(1-smooth(1.05,2.15,abs(sea))));
 return k;
}
// SECTION
void backdrop(Scene& s){
 double t=s.time;
 for(int x=0;x<W;x++){
  double wave=level(x,t),beam=noise(x*.012+t*.19,t*.32),glow=bell((x-1560)/300.);
  for(int y=0;y<H;y++){
   double d=y-s.cy-wave;
   V k;
   if(d<-17){
    double v=-d/s.cy;
    double cloud=.64*noise(x*.004+t*.029,y*.013)+.25*noise(x*.012+t*.046,y*.038)+.11*noise(x*.041+t*.084,y*.083);
    k=mix({255,211,155},{38,105,147},sqrt(v));
    k=mix(k,{254,239,219},.57*smooth(.38,.91,cloud)*smooth(.05,.38,v));
    k=k+V{86,65,43}*(glow*bell(v*3));
   }else if(d<0){
    double w=noise(x*.029-t*.45,d*.73+t*1.4);
    k=mix({13,66,91},{253,222,176},w*w+.32*glow);
   }else{
    double v=sqrt(sat(d/550)),ray=noise((x+d*.22)*.008+t*.16,d*.0015+t*.07);
    k=mix(mix({62,192,197},{93,193,225},s.fresh),{3,23,48},v);
    k=k+V{34,67,72}*((ray+.46*beam-.54)*(1-v));
    if(s.cy>500){
     double shadow=smooth(0,100,d)*(1-smooth(165,345,d))*(1-smooth(455,813,abs(x-960.)));
     k=k*(1-.47*shadow);
    }
    k=k+V{108,82,58}*bell(d/3);
   }
   s.put(x,y,k+V{1,1,1}*((hash2(x,y)-.5)*2.6));
  }
 }
}
void render(int f,Bytes& out){
 Scene s;double t=f/24.;s.time=t-1093/24.;s.sample=false;
 bool tank=f>=1741;
 s.fresh=tank?smooth(73.62,74.41,t):smooth(51.47,53.67,t);
 // Gentle orbit while preserving orthographic scale and vertical draft.
 double a=.19+.17*sin((t-51)*.32);
 if(tank)s.camera(.15,0,46,940,375);
 else s.camera(a,0,17.1,960,604);
 backdrop(s);out=s.rgb;
 double drop=tank?.25*smooth(74.09,75.8,t):s.sink()*smooth(56.54,59.56,t);
 for(int pass=0;pass<=int(tank);pass++){
  zoom=pass?5:1;ox=pass?1216:0;oy=pass?334:0;
  int w=pass?400:W,h=pass?400:H;
  vector<unsigned short> sum(w*h*3);
  int samples=pass?4:2;
  Bytes bg=out;
  if(pass)for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int c=0;c<3;c++)
   bg[(y*W+x)*3+c]=out[((334+y/5)*W+1216+x/5)*3+c];
  for(int j=0;j<samples;j++)for(int i=0;i<samples;i++){
   dx=(i+.5)/samples;dy=(j+.5)/samples;
   s.rgb=bg;fill(s.depth.begin(),s.depth.end(),-1.e6f);
   if(tank)s.pontoon(drop);else s.ship(drop);
   for(int y=0;y<h;y++)for(int x=0;x<w*3;x++)sum[y*w*3+x]+=s.rgb[y*W*3+x];
  }
  for(int y=0;y<h;y++)for(int x=0;x<w*3;x++)
   out[((y+(pass?270:0))*W+(pass?1440:0))*3+x]=(sum[y*w*3+x]+samples*samples/2)/(samples*samples);
 }
}
int main(int argc,char**argv){
 int start=atoi(argv[1]),count=atoi(argv[2]);Bytes b(W*H*3);
 if(start>=1093){
  for(int i=start;i<start+count;i+=3){
   int size=min(3,start+count-i);
   thread th[3];Bytes images[3];
   for(int j=0;j<size;j++)th[j]=thread(render,i+j,ref(images[j]));
   for(int j=0;j<size;j++){
    th[j].join();
    if(fwrite(images[j].data(),1,b.size(),stdout)!=b.size())return 2;
   }
  }
  return 0;
 }
 for(int i=start;i<start+count;i++){
  if(i<1093){if(fread(b.data(),1,b.size(),stdin)!=b.size())return 1;contact(b,i);}
  else render(i,b);
  if(fwrite(b.data(),1,b.size(),stdout)!=b.size())return 2;
 }
}
