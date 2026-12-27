// Fit a local perspective Earth to the photographed limb. Additional sunlit haze
// and direct beam use the tangent optical-depth integral in orbit27.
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
double edge(double x,bool rise){
 return rise?705+.000050*(x-475)*(x-475):709+.000026*(x-1290)*(x-1290);
}
// impact parameter at camera ray angle. Intersect the shallow cloud deck
// and reproject its longitude in the source camera as the observer advances.
V camera(int x,int y,double t,bool rise){
 double u=.82*(x-960),v=.82*(y-540);
 double roll=(rise?-.034:.057)*(t-.5),q=u*cos(roll)-v*sin(roll);
 double X=960+q+(rise?115:-84)*(t-.5);
 double Y=705+v*cos(roll)+u*sin(roll)+(rise?42:-35)*(t-.5);
 double h=edge(X,rise)-Y;
 double H=R+430,D=sqrt(H*H-R*R),alpha=asin(R/H);
 double theta=alpha+h/4950;
 double b=H*sin(theta);
 double d=H*cos(theta)-sqrt(max(0.,R*R-b*b));
 double arc=atan2(d*sin(theta),H-d*cos(theta));
 double shift=(t-.5)*7.66*(rise?4.25:4.75);
 double a=arc+shift/R;
 double dh=(atan2(R*sin(a),H-R*cos(a))-theta)*4950;
 double X2=X+4950*shift*.41/d;
 double Y2=edge(X2,rise)-h-dh;
 double f=ramp(0,30,-h);
 V im=blend(sample(X,Y),sample(X2,Y2),f);
 double hkm=b-R;
 if(rise){
 double sunx=835+114*t,dx=(X-sunx)*D/4950;
 double elev=-18+26*t;
 double dist=hypot(dx,(hkm-elev)*1.23);
 // Forward scattering and wavelength-dependent attenuation of the direct beam
 double vis=ramp(-1,1,hkm),I=ramp(11.4,9.9,dist)*vis;
 V direct=expneg(depth(R+max(hkm,0.),-1200))*(I*240);
 double l=exp(-abs(hkm-5)/10.)*exp(-abs(dx)/63.);
 V glow=V{1,.21,.024}*((.012+.31*t*t)*l);
 double axial=(hkm-elev);
 double aperture=ramp(.32,.96,t);
 double flare=exp(-abs(dx+axial*.055)/5.-abs(axial)/38.);
 double bloom=exp(-dist/12)*aperture;
 V scatter=glow+direct+V{1,.135,.016}*(1.9*bloom)+V{1,.052,.006}*(flare*aperture*.47);
 V base=im*(1./255);
 double day=ramp(-5,6,hkm);
 base=base*base*(.036+.06*t+(.43+.33*t)*day);
 base=base*blend(V{1.,.61,.43},white,ramp(1,15,hkm));
 V rgb=white-(white-base)*expneg(scatter);return V{sqrt(rgb.x),sqrt(rgb.y),sqrt(rgb.z)}*255;
 }
 double r=hypot((X-1000)*.42,hkm+8+19*t);
 double transmission=exp(-r/72.);
 V tint=blend(white,V{1.,.84,.81},t);
 return im*tint*(1.03-.42*t)+V{38,14,4}*(transmission*(1-t)*ramp(-15,0,hkm));
}
int main(int argc,char**argv){
 bool rise=atoi(argv[1])==25;int count=atoi(argv[2]);
 if(fread(texture.data(),1,texture.size(),stdin)!=texture.size())return 4;
 table();
 vector<B> out(1920*1080*3);
 for(int k=0;k<count;k++){
 auto worker=[&](int m){
 for(int y=m;y<1080;y+=4)for(int x=0;x<1920;x++){
 auto col=camera(x,y,k/double(count-1),rise);int i=3*(y*1920+x);
 double d=(((unsigned)i*2654435761u+k*257u)>>16)/65536.;
 for(double c:{col.x,col.y,col.z})out[i++]=clamp(c+d,0.,255.);
 }};
 thread workers[4];for(int m=0;m<4;m++)workers[m]=thread(worker,m);
 for(auto& w:workers)w.join();
 fwrite(out.data(),1,out.size(),stdout);
 }
}
