// Looking across the exchange surface. Staggered cells, wet cell walls, flow on both sides.
V cells(double x,double y,double t){
 double z=x-960-36*sin(y*.008+.82*t),Y=y+19*t;
 V liquid=blend(V{83,25,47},V{3,45,74},ramp(-80,80,z));
 double incident=field((x+35*t)/221.,y/195.);
 V c=liquid*(.72+.56*incident)+V{40,61,64}*exp(-abs(z)/145.);
 if(abs(z)<248){
 double j=floor((Y+34*cos(z*.013))/162),v=Y+34*cos(z*.013)-162*j-81;
 double a=z/(194+17*sin(j*3.12)),b=v/83;
 double r=pow(abs(a),3.2)+pow(abs(b),4.2);
 if(r<1){
 double f=sqrt(1-r);
 double nucleus=hypot((z+38*cos(j))/55.,(v+6*sin(2*j))/35.);
 double tissue=field(z/9,Y/9)+.45*field(z/3,Y/3);
 c=blend(V{45,46,68},V{155,88,86},f)*(.78+tissue*.29);
 c=c+V{140,159,153}*(.75*bell((r-.86)*14)+.45*bell((r-.64)*22)*field(Y*.1,z*.1));
 c=blend(c,V{83,36,61}*(.66+.47*field(z/8,Y/8))+V{55,74,84}*bell((nucleus-.91)*10),ramp(1.06,.87,nucleus));
 c=c+white*(22*bell((v+45+11*sin(z*.038))*.054));
 }
 }
 for(int k=0;k<3;k++){
 double p=x*.004+(k+1)*3.34,q=(y-t*19*(1+k))*.004;
 double a=abs(field(p,q)-.5);
 c=c+V{16,27,35}*(bell(a*25)*exp(-abs(z)/370));
 }
 return c;
}
int main(int argc,char**argv){
 int n=atoi(argv[1]),N=atoi(argv[2]);
 vector<B> buf(1920*1080*3);
 for(int i=0;i<N;i++){
 double t=i/24.+(n==22?181./24:0);
 auto job=[&](int r){
 for(int y=r;y<1080;y+=4)for(int x=0;x<1920;x++){
 V c;
 if(n==18)c=cells(x,y,t);
 else if(n==29||n==30)c=bay(x,y,t,n);
 else {
 c=fish(x,y,t,n);
 double sheen=field((x+49*t)/90.,(y-20*t)/160.);
 double k=field(x/4.,y/4.);
 c=c*(.89+.16*sheen+.1*k)+V{19,32,34}*(bell(12*(sheen-.45))*exp(-y/670.));
 }
 int j=3*(y*1920+x);
 for(double v:{c.x,c.y,c.z})buf[j++]=clamp(v,0.,255.);
 }};
 thread workers[4];for(int r=0;r<4;r++)workers[r]=thread(job,r);
 for(auto&w:workers)w.join();
 fwrite(buf.data(),1,buf.size(),stdout);
 }
}
