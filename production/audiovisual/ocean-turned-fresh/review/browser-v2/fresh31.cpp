#define main orbital_entry
#include "orbit27.cpp"
#undef main
double sq(double x){return x*x;}
double bell(double x){return exp(-sq(x));}
double noise(int x,int y){
 unsigned h=(unsigned)x*37241817u+(unsigned)y*74839839u;
 h=(h^(h>>13))*1274126177u;return (h^(h>>16))/4294967295.;
}
double field(double x,double y){
 int i=floor(x),j=floor(y);
 double a=ramp(0,1,x-i),b=ramp(0,1,y-j);
 return (noise(i,j)*(1-a)+noise(i+1,j)*a)*(1-b)+(noise(i,j+1)*(1-a)+noise(i+1,j+1)*a)*b;
}
double rock(double x,double y){
 return field(x/87,y/106)*.43+field(x/27,y/35)*.26+field(x/9,y/11)*.18+field(x/3,y/3)*.13;
}
double fracture(double y){
 return 940+95*sin(.009*y)+95*field(1,y/58)+33*field(5,y/22)+11*field(9,y/6);
}
double height(double x,double y){
 double d=abs(x-fracture(y));
 return 122*rock(x,y)-130*exp(-d/61.);
}
V stone(double x,double y,double t){
 x+=t*34-11;y+=t*109;
 double h=height(x,y),d=x-fracture(y);
 V norm=V{h-height(x+1,y),h-height(x,y+1),1}.unit();
 double nz=clamp01(norm.dot(V{-.56,-.61,.56}));
 double l=(.25+.86*nz)*(.72+.004*h)*(.6+.4*ramp(4,85,abs(d)));
 V c=V{168,133,105}*l+V{10,12,18};
 double head=120+970*ramp(0,.74,t);
 double w=17+12*field(12,y/70)+4*sin(y*.08-40*t);
 if(y<head+30 && abs(d)<w+4){
  double a=d/w;
  V col=V{9,49,68}+V{35,113,135}*(.5+.5*sin(y*.038-49*t+2*a))+white*(92*bell((a+.52)*8));
  c=blend(c,col,ramp(w+4,w-3,abs(d))*ramp(head+30,head,y));
 }
 return c;
}
V ocean(double x,double y,double t){
 double q=x*.011+y*.002,r=sin(q+1.4*t)+.65*sin(1.91*q-t*.72)+.27*sin(3.7*q+.7*t);
 double caustic=(.5+.34*r+.3*pow(abs(sin(.03*x+.021*y+.5*t)),7));
 return V{2,11,23}+V{8,71,82}*((.78+.28*caustic)*exp(-y/700));
}
V fish(double x,double y,double t,int id){
 V bg=ocean(x,y,t);
 double a=(x-288-17*sin(t*1.4))/1300;
 if(a<-.02||a>1.125)return bg;
 double Y=y-552-10*sin(t*2)-28*sq(a)*sin(4*t-5*a);
 double r=192*sqrt(max(0.,1-sq((a-.422)/.455)))*(1.13-.59*a);
 r*=sqrt(ramp(0.,.042,a));if(a<.002)return bg;
 r=max(r,45*ramp(.42,.78,a));
 double v=Y/max(1.,r);
 double tail=ramp(.825,1.12,a);
 if(a>.80&&abs(Y)<44+tail*149 && a<.985+.132*abs(Y)/184){
  double edge=.33+.25*sin(68*atan2(Y,(a-.72)*1300)+.7*sin(t));
  bg=blend(bg,V{105,176,177},edge+.2);
 }
 if(a>.34&&a<.68&&Y<0&&-Y<r+114*ramp(.34,.47,a)*ramp(.68,.46,a))
  bg=blend(bg,V{122,176,171},.49+.16*sin(a*400+Y*.12));
 if(abs(v)>1||a>.92)return bg;
 double z=sqrt(max(0.,1-v*v));
 double shine=pow(clamp01(z*.78-.625*v),24);
 double scales=sin(a*336+sin(Y*.335))*cos(Y*.335);
 V body=blend(V{23,81,91},V{207,220,202},ramp(-.86,.78,v));
 body=body*(.36+.67*z+.042*scales)+V{69,101,108}*shine;
 double stripe=(v-.1+.08*sin(8*a));
 body=body+V{27,36,42}*bell(stripe*21);
 if(a<.13&&abs(Y-31+157*a)<3)return V{13,35,43};
 double eye=hypot((a-.126)*1300,Y+42);
 if(eye<33)return eye<19?(hypot((a-.119)*1300,Y+49)<6?white*251:V{6,14,20}):V{210,179,99}*(.98-.34*sq((eye-23)/7));
 double gill=(a-.243)*1300+sq((Y+4)/110)*44;
 if(abs(Y)<114&&abs(gill)<25){
  double f=.55+.39*sin(1.34*gill+.016*Y);
  body=V{243,100,91}*f+V{40,18,19};
 }
 if(id==21||id==22){
  double cut=sq((a-.495)/.24)+sq((Y+16)/112);
  body=blend(body,V{19,55,71}+V{16,38,32}*(.5+.5*sin(a*104+Y*.011)),.88*ramp(1.08,.85,cut));
  double duct=Y+82-24*sin((a-.30)*4.6);
  if(a>.309&&a<.654&&abs(duct)<19+6*cos(a*83))
   body=V{248,127,91}*(.65+.35*bell((duct+6)/10));
  if(a>.63&&a<.707&&abs(duct-170*ramp(.63,.71,a))<6)body=V{180,236,244};
 }
 return blend(bg,body,ramp(.92,.87,a));
}
// A submerged cross-section. Each horizontal slice has a curved front and back.
V bay(double x,double y,double t,int id){
 V bg=ocean(x,y,t*.32)*.6;
 bool macro=id==33||id==34;
 bool saline=macro||x>=960;
 double u=(x-(macro?960:saline?1394:526))/(macro?790:391);
 if(abs(u)>1.004)return bg;
 double z=sqrt(max(0.,1-u*u)),w=macro?108:68;
 double top=macro?308:386;
 double wave=4*sin(11*u+2*t)+2*sin(22*u-1.3*t)+sin(48*u+t);
 double back=top-w*z+wave,front=top+w*z+wave,base=macro?1250:819;
 if(y<back||y>base+42*z)return bg;
 double depth=(y-front)/(base-top);
 double layer=ramp(.265,.23,depth)*(!saline);
 double side=pow(1-z,2);
 V water=blend(V{4,40,73},V{12,129,151},.15+.74*exp(-3*max(0.,depth))+.26*layer);
 water=water+V{16,43,52}*(.48+.28*sin(26*u+1.8*t+depth*4)+.18*sin(13*u-1.4*t))*exp(-2*abs(depth));
 if(y<front)water=blend(water,V{48,155,184}+V{81,84,79}*sq(sin(u*23+.2*y+t+1.62*sin(.032*x+.054*y+t*.4))),.76);
 double growth=macro?clamp01((t+.02)/3.9):id==30&&!saline?ramp(0,3.1,t):0;
 double height=(macro?197:72)*growth;
 if(growth>0){
  double ny=y-front;
  double b=rock(x*1.5,y*.85);
  double underside=height*(.62+.55*b+.08*sin(u*39)+.04*cos(u*107));
  double gap=0;
  if(macro&&ny>0&&id!=33){
   double v=(x+24*sin(y*.021+x*.003)+10*sin(y*.064+.013*x)+6*b)/138;
   gap=ramp(.056,.009,abs(v-round(v)))*ramp(.18,.65,ny/max(1.,height));
  }
  if(ny<underside){
   V frost=V{134,207,229}*(.35+.81*b+.19*bell(ny/6)+.21*(ny<0));
   frost=frost+V{31,32,28}*(noise(int(x),int(y))+.24*sin(x*.34+y*.04+24*b));
   water=blend(water,blend(frost,V{34,95,98},gap),ramp(0,65,height));
  }
 }
 double spec=bell((abs(u)-.965)/.019)+bell((y-back)/3)+.66*bell((y-front)/3)+.72*bell((y-base-42*z)/4);
 return water+V{126,157,168}*(spec+side*.45);
}
int main(int argc,char**argv){
 int id=atoi(argv[1]),frames=atoi(argv[2]);
 vector<B> out(1920*1080*3);
 for(int f=0;f<frames;f++){
 double t=argc>3?atof(argv[3]):f/24.;
 if(id==22)t+=181./24;if(id==34)t+=8.5;
 auto render=[&](int k){
 for(int y=k;y<1080;y+=5)for(int x=0;x<1920;x++){
 V c=id==53?stone(x,y,t/(196./24)):id==21||id==22?fish(x,y,t,id):id==39||id==40?ocean(x,y,t*.42):bay(x,y,t,id);
 int i=(y*1920+x)*3;double d=noise(x,y);
 for(double q:{c.x,c.y,c.z})out[i++]=clamp(q+d,0.,255.);
 }};
 thread workers[5];for(int k=0;k<5;k++)workers[k]=thread(render,k);for(auto &w:workers)w.join();
 fwrite(out.data(),1,out.size(),stdout);
 }}
