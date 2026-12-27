// Compiled with the registered hull mesh by ship28b.py. World units in metres.
#include <thread>
#include <cstdint>
using Frame=vector<unsigned char>;
inline float rnd(int x,int y){
 unsigned h=uint32_t(x)*107339u+uint32_t(y)*7919u;
 h=(h^(h>>13))*1274126177u;return (h^(h>>16))/4294967296.f;
}
inline float noise(float x,float y){
 int i=floorf(x),j=floorf(y);x-=i;y-=j;x*=x*(3-2*x);y*=y*(3-2*y);
 return (1-y)*((1-x)*rnd(i,j)+x*rnd(i+1,j))+y*((1-x)*rnd(i,j+1)+x*rnd(i+1,j+1));
}
inline double lobe(double u){return 1/(1+u*u);}
thread_local double sx,sy,drop;
thread_local bool lens;
constexpr double dist=116,baseScale=20;
constexpr int L=1394,T=241,R=231,datum=438;
double sunbeam(double x,double d,double t){
 // Project several turbulent layers of refracted light through the water.
 double u=x+d*.47+12*sin(d*.008+x*.005+t*.43);
 double a=noise(u*.007+t*.15,d*.0007+t*.17);
 double b=noise(u*.022-t*.29,d*.0014+t*.16);
 double c=noise(u*.061+t*.4,d*.0019-t*.21);
 return (.18+.82*a)*(.2+.8*b)*(.64+.36*c);
}
V shade(V q,V n,V base,V eye,double t,int mat,double depth){
 double h=q.y+drop;
 V light=V{.84,.49,-.22}.unit();
 double lit=sat(n.dot(light)),rim=1-sat(n.dot(eye));
 double spec=sat(n.dot((light+eye).unit()));
 spec*=spec;spec*=spec;spec*=spec;spec*=spec;spec*=spec;
 V k=base*(.48+.72*lit+.26*n.y)+V{145,104,62}*spec+V{70,106,136}*(rim*rim);
 if(mat==1){
  double w=abs(remainder(q.x,4.8)),v=abs(remainder(h,1.6));
  double grain=noise(q.x*2.8,h*.54);
  k=k*(.83+.17*grain+.095*rnd(floor(q.x/4.8),floor(h/1.6))-.22*lobe(w/.032)+.13*lobe((w-.053)/.028)-.12*lobe(v/.028));
  k=k+V{12,34,47}*(.5+.5*noise(q.x*.25,h*.48))+V{121,69,29}*(lit*lit*.48);
  if(h>0&&h<6.6)k=k*(1-.44*lobe((h-6.57)/.34));
  if(abs(h-.09)<.091){
    double fleck=noise(43*q.x,87*h);
    k=mix(k,V{255,183,68}*(.69+.22*grain+.14*fleck),smooth(.11,.32,fleck));
  }
  double rust=noise(q.x*8,h*2)*.45+noise(q.x*39,h*6)*.23+noise(q.x*91,h*40)*.32;
  k=mix(k,{135,55,21},smooth(.65,.91,rust)*.82);
  k=k+V{26,29,31}*(noise(q.x*114,h*98)-.5);
  if(t>10.98)k=k+V{10,8,5}*(noise(q.x*73,h*54)-.5);
 }else if(q.y>7){
  k=k*(.66+.22*smooth(7,10,q.y)); if(base.x>200) k=mix(k,{208,177,128},.14);
  if(base.x<30)k=k+V{26,56,76}*(.4+.6*noise(q.x*1.2,h*.64));
 }
 if(q.y<0){
  double d=-q.y;
  double ripple=noise(q.x*.76+t*.39,q.y*1.27+t*.46);
  double caustic=lobe((ripple+.38*noise(q.x*1.8-t*.54,q.y*2.6)-.71)*13);
  double beam=sunbeam(q.x*20,d*20,t);
  k=k*(.94-.64*smooth(0,10,d))+V{22,81,96}*((.45+beam+caustic*.46)*lobe(d/4.3));
  k=mix(k,{3,36,53},.45*smooth(3,10,d));
 }else if(mat==1)k=k+V{33,68,75}*(lobe(q.y/.85)*noise(q.x*1.3+t,q.y*3+t));
 if(lens && mat!=1)k=V{248,248,230}*(q.y<0?.82:1.);
 if(!lens){
  double wave=.032*sin(q.x*1.7+t*2)+.023*sin(q.x*3.7-t*2.8);
  k=mix(k,{194,251,245},.88*lobe((q.y-wave)/(t>10.98?.017:.063)));
  k=mix(k,{142,182,191},.24*smooth(6,49,-depth));
 }
 return k;
}
// SECTION
void environment(Scene& s){
 double t=s.time;
 for(int x=0;x<W;x++){
  double g=lobe((x-1340)/305.),wave=1.9*sin(.017*x+t)+.87*sin(.062*x-t*1.8);
  for(int y=0;y<H;y++){
   double d=y-s.cy-wave;
   V k;
   if(d<-56){
    double a=-d/s.cy,u=x*.0032+t*.027,v=y*.012;
    double clouds=.65*noise(u,v)+.25*noise(u*3,v*3+t*.025)+.1*noise(u*8,v*8);
    k=mix({255,197,131},{22,74,117},sqrt(a));
    k=mix(k,{245,218,185},.64*smooth(.39,.88,clouds));
    k=k+V{94,70,39}*(g*lobe((d+204)/210))+V{100,93,72}*lobe(hypot(x-1340,d+204)/52);
   }else if(d<0){
    double a=noise(x*.018+t*.38,d*.29+t*.65);
    k=mix({14,70,94},{249,222,176},a*a*.76+g*.44+.17);
   }else{
    double b=sunbeam(x,d,t),v=exp(-d*.0057);
    double shadow=(1-smooth(270,580,abs(x-s.cx+d*.36)))*smooth(38,205,d)*(1-smooth(224,510,d));
    k=V{2,14,31}+mix({5,134,146},{11,110,163},s.fresh)*v+V{156,226,216}*(b*v*1.43);
    k=k*(1-.87*shadow)+V{64,89,86}*lobe(d/6);
   }
   s.put(x,y,k);
  }
 }
}
V pixel(Scene& s,int x,int y){
 int p=(y*W+x)*3;return {double(s.rgb[p]),double(s.rgb[p+1]),double(s.rgb[p+2])};
}
void motes(Scene& s){
 double t=s.time;
 for(int i=0;i<480;i++){
  double z=rnd(i,7),x=fmod(2050*rnd(i,2)+t*(3+z*15)+7*sin(t*.71+i),2050)-50;
  double y=s.cy+fmod(570*rnd(i,5)+t*(1+z*4)+4*cos(t+i),570);
  double r=.67+2.6*pow(z,6);
  if(x<7||x>W-8||y<s.cy+8||y>H-8)continue;
  if(z<.79&&s.depth[int(y)*W+int(x)]>-1e5)continue;
  double light=(.17+.64*sunbeam(x,y-s.cy,t))*(.5+.5*rnd(i,11));
  for(int j=y-2*r;j<=y+2*r;j++)for(int k=x-2*r;k<=x+2*r;k++){
   double h=((j-y)*(j-y)+(k-x)*(k-x))/(r*r);
   s.put(k,j,pixel(s,k,j)+V{140,199,202}*(light*exp(-h)));
  }
 }
}
void render(int frame,Frame& out){
 Scene s;
 double time=frame/24.,p=(frame-1224)/235.;
 s.time=time-1093/24.;s.sample=false;s.fresh=smooth(51.47,53.67,time);
 drop=s.sink()*smooth(56.54,59.56,time);
 double a=.982+.312*p;
 if(frame<1357) s.camera(a,.055-.020*p,baseScale,845+198*p,594);
 else {
  double phase=(frame-1357)/102.;
  s.camera(.52-.17*phase,.029,312,2500-360*phase,474);
 }
 environment(s);
 for(int pass=0;pass<1;pass++){
  lens=pass;
  if(lens)s.camera(0,0,baseScale*28,R-0.67*560,datum-T);
  int w=lens?2*R:W,h=lens?2*R:H;
  vector<unsigned short> sum(w*h*3);
  Frame bg=s.rgb;
  for(int j=0;j<4;j++){
   sx=(j%2+.5)/2;sy=(j/2+.5)/2;
   s.rgb=bg;fill(s.depth.begin(),s.depth.end(),-1.e6);
   s.ship(drop);
   if(!lens){
    // Fine deck rails, bridge wings and stays follow the actual deck edge.
    for(int side:{-1,1}){
     auto edge=[&](double u,double v){return V{s.length(17)*.5*u,7-drop+v,side*s.beam(17)*(1-pow(abs(u),u<0?5.:2.8))};};
     for(int i=-26;i<28;i++){
      double u=i/29.,v=(i+1)/29.;
      s.box(edge(u,.49),{.058,.98,.058},ivory);
      for(double y:{.51,.98})s.quad(edge(u,y),edge(v,y),edge(v,y+.048),edge(u,y+.048),ivory);
     }
    }
   }
   for(int y=0;y<h;y++)for(int x=0;x<w*3;x++)sum[y*w*3+x]+=s.rgb[y*W*3+x];
  }
  for(int y=0;y<h;y++)for(int x=0;x<w*3;x++)s.rgb[y*W*3+x]=(sum[y*w*3+x]+2)/4;
  if(!lens){motes(s);out=s.rgb;}
  else for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   if((x-R)*(x-R)+(y-R)*(y-R)>R*R)continue;
   for(int c=0;c<3;c++)out[((T+y)*W+L+x)*3+c]=s.rgb[(y*W+x)*3+c];
  }
 }
}
int main(int argc,char**argv){
 int first=atoi(argv[1]),end=first+atoi(argv[2]);
 if(first<1224||end>1460)return 2;
 Scene s;fprintf(stderr,"settling %.7f m, detail %.3f px\n",s.sink(),560*s.sink());
 for(int f=first;f<end;f+=3){
  thread threads[3];Frame images[3];int size=min(3,end-f);
  for(int j=0;j<size;j++)threads[j]=thread(render,f+j,ref(images[j]));
  for(int j=0;j<size;j++){
   threads[j].join();
   if(fwrite(images[j].data(),1,images[j].size(),stdout)!=images[j].size())return 3;
  }
 }
}
