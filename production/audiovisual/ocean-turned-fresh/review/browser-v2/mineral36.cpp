// Photographic rock surface projected across a pair of moving relief faces.
#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
using namespace std;
const int W=1920,H=1080;
using B=unsigned char;
double sq(double a){return a*a;}
double sat(double a){return clamp(a,0.,1.);}
double lit(double a){return 1./(1+a*a);}
double hash2(int x,int y){
 unsigned a=unsigned(x)*319711u+unsigned(y)*47117u;
 a=(a^(a>>13))*1274126177u;return (a^(a>>16))/4294967296.;
}
double rock(double x,double y){
 int i=floor(x),j=floor(y);x-=i;y-=j;x=x*x*(3-2*x);y=y*y*(3-2*y);
 return (1-y)*((1-x)*hash2(i,j)+x*hash2(i+1,j))+y*((1-x)*hash2(i,j+1)+x*hash2(i+1,j+1));
}
int wrap(int n,int r){n=abs(n)%(2*r);return n>=r?2*r-n-1:n;}
int main(int argc,char** argv){
 vector<B> tex(1920*1080*3),out(W*H*4);
 if(fread(tex.data(),1,tex.size(),stdin)!=tex.size())return 2;
 int mode=atoi(argv[1]),count=atoi(argv[2]);
 for(int f=0;f<count;f++){
  double t=f/24.,angle=-.19+.31*t/(count/24.);
  for(int y=0;y<H;y++){
   double sy=y+29*t;
   double u=sy+(mode?815:0);
   double center=960+112*sin(u*.0041)+54*sin(u*.0097+1.6)+64*(rock(u*.018,2)-.5)+22*(rock(u*.095,23)-.5);
   double width=213+37*sin(u*.0071+2)+52*(rock(u*.024,3)-.5)+17*(rock(u*.16,11)-.5);
   double advance=t*342-y;
   for(int x=0;x<W;x++){
    double side=x<center?-1:1;
    double edge=abs(x-center)-width;
    double depth=clamp(edge/99.,-1.,1.);
    double h=rock(.015*x,.022*sy)*.55+rock(.06*x,.058*sy)*.3+rock(.29*x,.25*sy)*.15;
    double z=92*depth+h*84;
    int xx=wrap(int((x+z*angle+17*h+sy*.084)*.89)+35,1918);
    int yy=wrap(int(sy*.71+14*h+.14*z+x*.052),1079);
    int i=(yy*1920+xx)*3;
    double e=edge+(h-.5)*46;
    double rim=lit(e/6.)*.78+lit((e-26)/15.)*.3;
    double q=sat((e+71)/136.);
    double l=(.47+q*.63+rim+.7*(h-.5))*(.8+.15*side);
    double head=mode?1.:sat((advance+102*sin(.021*x+.003*y)+67*sin(.038*x+.006*y)+110*(h-.5)-abs(x-center)*.61+36*cos(x*.125+.009*sy)+124)/96);
    double damp=sat((head-.42)*2.)*sat((43-e)/57.);
    double scatter=lit((e+16)/9.)*.47+lit((e+66)/38.)*.24;
    double caustic=sin(.061*sy+.014*x-3*t+3.2*sin(.031*x+.033*y-1.72*t));
    double ref=lit(8*(caustic-.55));
    double stream=lit((e+14+8*caustic)/3.)*.58+ref*.24;
    int k=(y*W+x)*4;
    double alpha=sat((x-10)/73.)*sat((W-x-10)/73.)*sat((y-13)/90.)*sat((H-y-13)/90.);
    for(int c=0;c<3;c++){
     double base=tex[i+c]*l;
     if(mode)base=(.34*base+tex[i+1]*l*(.04+c*.105))*(.82+.26*rock(.005*x,.008*sy))+4+c*6;
     double liquid=(mode?12+c*29:17+c*32)+46*scatter+stream*121+19*h;
     double value=base*(1-damp*.72)+damp*.72*liquid+rim*18+hash2(x,y)*3;
     out[k+c]=clamp(value,0.,255.);
    }
    out[k+3]=255;
   }
  }
  fwrite(out.data(),1,out.size(),stdout);
 }
}
