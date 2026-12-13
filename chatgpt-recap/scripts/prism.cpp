#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
using u=unsigned;
const float tau=6.2831853f;
float sat(float f){return min(1.f,max(0.f,f));}
float sq(float x){return x*x;}
float sm(float x){x=sat(x);return x*x*(3-2*x);}
struct V{
 float x,y,z;
 V operator+(V o)const{return {x+o.x,y+o.y,z+o.z};}
 V operator-(V o)const{return {x-o.x,y-o.y,z-o.z};}
 V operator*(float o)const{return {x*o,y*o,z*o};}
 V cross(V o){return {y*o.z-z*o.y,z*o.x-x*o.z,x*o.y-y*o.x};}
 float dot(V o){return x*o.x+y*o.y+z*o.z;}
 V norm(){return *this*(1/sqrtf(max(1.e-12f,dot(*this))));}
 V rot(float a){float c=cosf(a),s=sinf(a);return {x*c-y*s,x*s+y*c,z};}
 V tilt(float a){float c=cosf(a),s=sinf(a);return {x,y*c-z*s,y*s+z*c};}
 u pack(){return (255<<24)|(int(clamp(x,0.f,255.f))<<16)|(int(clamp(y,0.f,255.f))<<8)|int(clamp(z,0.f,255.f));}
};
V mix(V a,V b,float f){return a+(b-a)*f;}
V hx(int k){return V{float((k>>16)&255),float((k>>8)&255),float(k&255)};}
constexpr int Wm=432,Hm=768,sz=Wm*Hm;
static float lev[5][sz],temp[sz];
void blur(const float *in,float *out,int r){
 for(int j=0;j<sz;j+=Wm){
  float a=in[j]*(r+1);
  for(int i=1;i<=r;i++)a+=in[j+i];
  for(int i=0;i<Wm;i++){
   temp[i+j]=a/(2*r+1);
   a+=in[j+min(Wm-1,i+1+r)]-in[j+max(0,i-r)];
  }
 }
 for(int j=0;j<Wm;j++){
  float a=temp[j]*(r+1);
  for(int i=1;i<=r;i++)a+=temp[j+i*Wm];
  for(int i=0;i<Hm;i++){
   out[j+i*Wm]=a/(2*r+1);
   a+=temp[j+min(Hm-1,i+1+r)*Wm]-temp[j+max(0,i-r)*Wm];
  }
 }
}
float readM(int k,float x,float y){
 x=clamp(x,0.f,Wm-1.01f);y=clamp(y,0.f,Hm-1.01f);
 int i=x,j=y;float *a=lev[k]+j*Wm+i;
 x-=i;y-=j;return (1-y)*(a[0]*(1-x)+a[1]*x)+y*(a[Wm]*(1-x)+a[Wm+1]*x);
}
float focus(float d,float x,float y){
 d=clamp(d,0.f,3.999f);int k=d;float a=sm(d-k);
 return readM(k,x,y)*(1-a)+readM(k+1,x,y)*a;
}
extern "C" void render(unsigned *data,unsigned char*mask,int base,int dye,int tone,int mode,float q,float b,float h,float s,float adj){
 V A=hx(base),B=hx(dye),C=hx(tone);
 if(mode<6){
  for(int i=0;i<sz;i++)lev[0][i]=mask[i]/255.f;
  int rad[5]={0,3,10,22,41};
  for(int k=1;k<5;k++){
   int r=rad[k];blur(lev[k-1],lev[k],r);blur(lev[k],lev[k],r);blur(lev[k],lev[k],r);
  }
 }
 float cx=cosf(q*.61f+.4f),sy=sinf(q*.61f+.4f);
 for(int j=0;j<Hm;j++){
 float y=(j-Hm*.5f)/216.f;
 for(int i=0;i<Wm;i++){
 float x=(i-216)*.00462963f;
 V col=A;
 if(mode<6){
  float v=x*cx+y*sy*.72f;
  float u=sm(.48f+.81f*v+.115f*sinf(y*3.6f+q));
  float d=(.12f+3.79f*u+.35f*h-.30f*b);
  float xp=i,yp=j;
  if(mode==1){d=1.34f+2.45f*u+.38f*h;xp+=11*sinf(y*4+q)*b;yp+=12*cosf(x*2+q*.7f);}
  if(mode==2){d=.34f+3.7f*sm(.5f+.62f*y-.37f*cx+.27f*x)+.2f*b;xp+=10*sinf(y*3.3f+q);}
  if(mode==3){d=adj*(2.3f+1.7f*u);}
  if(mode==4){d+=.24f;float z=(x+1)*10+.4f*sy;float f=z-floorf(z);xp+=21*(f-.5f)*(.52f+.4f*h);}
  if(mode==5){d=1.8f+2.1f*u;yp+=14*cosf(y*3-q+x);}
  float a=focus(d,xp,yp);
  float rim=focus(d+.7f,xp+(13+12*h)*sy,yp-(11+10*b)*cx);
  float l=sm(.36f+.26f*sinf(2.9f*x-2.45f*y+q*.8f)+.25f*h+.20f*y);
  if(mode==3){rim*=adj;l*=adj;}
  col=mix(A,C,sat(rim*(1.0f+.32f*h)));
  col=mix(col,mix(B,C,l*(mode==5?.62f:.24f)),sat(a*(1.05f+.13f*b)));
  if(mode==5)col=mix(A,col,.36f+.64f*sm((fabsf(y)-.12f)*1.28f));
 }else if(mode==6 ||mode==7){
  // Fluted light and twisted printing inks
  float F=x,G=y;
  float z=(x+1)*9.7f+.48f*cx+.38f*y*adj;
  float f=z-floorf(z);
  if(mode==6){F+=.20f*(f-.5f);G+=.21f*(f-.5f)+.24f*y;}
  float p=q*.57f;
  for(int k=0;k<(mode==6?2:5);k++){
   float l=1.38f+.74f*k;
   float amp=(.54f+.13f*b)/l;
   F+=amp*sinf(l*G+p+.84f*k+.46f*cosf(F*2.55f-p));
   G+=amp*cosf(l*F-.81f*p+.68f*k+.31f*sinf(G*2.3f+p));
  }
  float t=.5f+.5f*sin((mode==6?2.3f:5.2f)*F+1.45f*G-.93f*p);
  float r=.5f+.5f*cos((mode==6?1.94f:6.2f)*G-1.12f*F+.94f*p);
  col=mix(mix(A,B,sm(t)),C,sm(r)*(.78f+.18f*h));
  if(mode==6)col=mix(col,A,.38f*powf(f,2.4f)+.12f*sm((.19f-f)*6));
  else col=mix(col,A,.24f*sm((t-.84f)*7)*r);
  col=mix(col,A,.86f*sm((fabsf(y)-1.36f)*2.6f));
 }else if(mode==8){
  // Abstract asymmetric tide
  float p=q*.49f;
  float v=(y-.52f*adj)+.29f*sinf(x*3.7f+p+.57f*cosf(y*4.4f+p))+.20f*cosf(x*2.31f-1.4f*p+y*2.f);
  float m=.23f+.15f*sinf(4*x+1.72f*p)+.23f*b;
  float l=sm(.5f+.52f*cosf(2.9f*y+p-2*x)+.3f*h);
  float e=expf(-sq((v+.1f)/(m+.36f)));
  col=mix(A,C,sat(e*1.12f));
  col=mix(col,mix(B,C,.41f*l),sat(expf(-sq((v-.07f)/(m+.1f)))*1.33f));
 }else if(mode==9){
  float u=x+.22f*cosf(y*1.6f+q*.56f);
  float v=y+.26f*sinf(x*2.3f-q*.55f);
  float a=atan2f(v,u);
  float r=sqrtf(u*u+v*v)+.135f*sinf(3*a+q)+.11f*cosf(2*a-q);
  float p=(r-.72f-.16f*b-.1f*cx);
  float streak=(.5f+.5f*sinf(a*169+q))*(.5f+.5f*sinf(a*49+q))+.2f*cosf(a*257-q);
  float w=.23f+.13f*sy+.098f*streak+.08f*h;
  col=mix(A,C,sm(1.28f-fabsf(p-.12f)/(.26f+w)));
  col=mix(col,B,sm(1.36f-fabsf(p+.1f)/(.13f+w)));
 }
 data[i+j*Wm]=col.pack();
 }}
}
static const int W=1080,H=1920;
static int8_t grains[W*H];
static uint32_t hash1(uint32_t v){v^=v>>16;v*=0x7feb352d;v^=v>>15;v*=0x846ca68b;return v^(v>>16);}
extern "C" void grain(unsigned char*data,int frame){
 static bool ready=false;
 if(!ready){for(int i=0;i<W*H;i++){u h=hash1(i+541);grains[i]=((h&31)+((h>>5)&31)+((h>>10)&31))-46;}ready=true;}
 int offset=209*W;
 for(int i=0;i<W*H;i++){
 int g=grains[i]*3+grains[(i+offset)%(W*H)]+grains[((i/W/2)*(W/2)+i%W/2)+800000];
 g=g/(frame?12:10);
 for(int j=0;j<3;j++)data[i*4+j]=clamp(data[i*4+j]+g,0,255);
 }}
