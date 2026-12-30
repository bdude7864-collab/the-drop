// THE DROP - the glass of water's shader (glass.hlsl, trace.hlsl) as C++, to look at it and to trace the lamp's light through it.
//   g++ -O2 -fopenmp -std=c++17 -fpermissive -w test.cpp -o test
//   ./test view around.raw out.raw 1280 720 <fill 0|1> <shake 0..1> <time s> <zoom>     what the close camera sees
//   ./test light out.raw 60000000                                                       where the lamp's light lands: calm, and two moments of trembling
// .raw: two int32 (width, height), then float32 RGB. pictures.py turns them into what the engine imports, and makes around.raw from Blender's render.
#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
#include <random>
#include <cstring>
#include <cstdlib>
#include <omp.h>
using std::max; using std::min;
struct float2{float x,y; float2(float a=0,float b=0):x(a),y(b){}};
struct float3{ union{ struct{float x,y,z;}; }; float2 xy_()const{return float2(x,y);} float3(float a=0,float b=0,float c=0):x(a),y(b),z(c){} };
#define xy xy_()
static float2 operator+(float2 a,float2 b){return{a.x+b.x,a.y+b.y};} static float2 operator-(float2 a,float2 b){return{a.x-b.x,a.y-b.y};} static float2 operator*(float2 a,float b){return{a.x*b,a.y*b};} static float2 operator/(float2 a,float b){return{a.x/b,a.y/b};}
static float3 operator+(float3 a,float3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};} static float3 operator-(float3 a,float3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static float3 operator-(float3 a){return{-a.x,-a.y,-a.z};}
static float3 operator*(float3 a,float b){return{a.x*b,a.y*b,a.z*b};} static float3 operator*(float3 a,float3 b){return{a.x*b.x,a.y*b.y,a.z*b.z};} static float3 operator/(float3 a,float b){return{a.x/b,a.y/b,a.z/b};}
static float dot(float2 a,float2 b){return a.x*b.x+a.y*b.y;} static float dot(float3 a,float3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static float length(float2 a){return sqrtf(dot(a,a));} static float length(float3 a){return sqrtf(dot(a,a));} static float3 normalize(float3 a){return a/max(length(a),1e-20f);}
static float saturate(float a){return min(1.f,max(0.f,a));} static float clamp(float a,float b,float c){return min(c,max(b,a));}
static float3 max(float3 a,float3 b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};} static float max(float a,double b){return max(a,(float)b);} static float max(double a,double b,int){return a>b?a:b;}
static float3 exp(float3 a){return{expf(a.x),expf(a.y),expf(a.z)};}
static float3 reflect(float3 d,float3 n){return d-n*(2*dot(d,n));}
static float3 refract(float3 d,float3 n,float e){float c=-dot(d,n);float k=1-e*e*(1-c*c);if(k<0)return reflect(d,n);return d*e+n*(e*c-sqrtf(k));}
#include "glass.hlsl"
struct Env{int w,h;std::vector<std::vector<float>> mip;std::vector<int> mw,mh;
 void load(const char*f){FILE*p=fopen(f,"rb");int q[2];fread(q,4,2,p);w=q[0];h=q[1];mip.push_back(std::vector<float>(w*h*3));fread(mip[0].data(),4,w*h*3,p);fclose(p);mw={w};mh={h};
  for(int l=1;l<7;l++){int a=mw[l-1]/2,b=mh[l-1]/2;std::vector<float>m(a*b*3);for(int y=0;y<b;y++)for(int x=0;x<a;x++)for(int c=0;c<3;c++){float s=0;for(int j=0;j<4;j++)s+=mip[l-1][((y*2+(j>>1))*mw[l-1]+x*2+(j&1))*3+c];m[(y*a+x)*3+c]=s/4;}mip.push_back(m);mw.push_back(a);mh.push_back(b);}}
 float3 at(int l,float u,float v){int a=mw[l],b=mh[l];float x=u*a-.5f,y=v*b-.5f;int x0=floorf(x),y0=floorf(y);float fx=x-x0,fy=y-y0;float3 r;for(int j=0;j<2;j++)for(int i=0;i<2;i++){int X=((x0+i)%a+a)%a,Y=std::min(b-1,std::max(0,y0+j));float k=(i?fx:1-fx)*(j?fy:1-fy);float*p=&mip[l][(Y*a+X)*3];r=r+float3(p[0],p[1],p[2])*k;}return r;}
 float3 get(float2 uv,float lod){lod=clamp(lod,0,5.99f);int l=lod;float f=lod-l;return at(l,uv.x,uv.y)*(1-f)+at(l+1,uv.x,uv.y)*f;}};
static Env E; static bool photon=false; static float3 landed; static float power;
static float3 envl(float2 uv,float lod){return E.get(uv,lod);}
#define ENV(uv,lod) envl(uv,lod)
static bool hull(float3 o,float3 d,float3&P,float3&N){ // cylinder with a softened foot and lip
  const float R=0.0345,H=0.108; float t=1e9;
  float a=dot(d.xy,d.xy),b=dot(o.xy,d.xy),c=dot(o.xy,o.xy)-R*R,q=b*b-a*c; if(q>0){float s=(-b-sqrtf(q))/a;float z=o.z+d.z*s;if(s>0&&z>0&&z<H){t=s;P=o+d*s;N=float3(P.x/R,P.y/R,0);float e=0.0016f;if(z>H-e){float k=(z-(H-e))/e;N=normalize(float3(N.x*sqrtf(max(0.f,1-k*k*.96f)),N.y*sqrtf(max(0.f,1-k*k*.96f)),k));} if(z<0.003f){float k=(0.003f-z)/0.003f;N=normalize(float3(N.x,N.y,-k*k));}}}
  if(d.z<0){float s=(H-o.z)/d.z;float3 p=o+d*s;float r=length(p.xy);if(s>0&&s<t&&r<R){t=s;P=p;N=float3(0,0,1);if(r>0.0322f){float k=(r-0.03335f)/0.00115f;N=normalize(float3(p.x/r*k*.8f,p.y/r*k*.8f,1));}}}
  return t<1e8;}
int main(int argc,char**argv){
  const char*mode=argv[1];
  if(!strcmp(mode,"view")){ E.load(argv[2]); int W=atoi(argv[4]),Hh=atoi(argv[5]); float Fill=atof(argv[6]),Shake=atof(argv[7]),Time=atof(argv[8]);
    // camera of the close shot, in the glass's frame (y south): set (0.130,-0.860,1.015) looks at (0.145,-0.300,0.825), glass foot at (0.075,-0.335,0.75)
    float zoom=atof(argv[9]);
    float3 Eye(0.055f,0.525f,0.265f), At(0.070f,-0.035f,0.075f); if(zoom>1.01f) At=float3(0,0,0.055f);
    float3 f=normalize(At-Eye),r=normalize(float3(-f.y,f.x,0)),u=float3(r.y*f.z-r.z*f.y,r.z*f.x-r.x*f.z,r.x*f.y-r.y*f.x); u=-u; if(u.z<0)u=-u;
    float tf=tanf(33.f/2*3.14159f/180)/zoom; std::vector<float> im(W*Hh*3);
    TumblerCode Code;
    #pragma omp parallel for
    for(int y=0;y<Hh;y++)for(int x=0;x<W;x++){float3 Tot;for(int k=0;k<4;k++){float sx=(x+.25f+.5f*(k&1))/W*2-1,sy=1-(y+.25f+.5f*(k>>1))/Hh*2;float3 d=normalize(f+r*(sx*tf)+u*(sy*tf*Hh/W));float3 P,Nrm;float3 Sum;
        if(hull(Eye,d,P,Nrm)){
          #include "trace.hlsl"
        } else Sum=ENV(Code.Look(Eye,d),2.6f); // the picture itself
        Tot=Tot+Sum;}
      im[(y*W+x)*3]=Tot.x/4;im[(y*W+x)*3+1]=Tot.y/4;im[(y*W+x)*3+2]=Tot.z/4;}
    FILE*p=fopen(argv[3],"wb");int q[2]={W,Hh};fwrite(q,4,2,p);fwrite(im.data(),4,W*Hh*3,p);fclose(p);}
  if(!strcmp(mode,"light")){ // where the lamp's light lands: three maps, calm and two moments of trembling
    const int N=512; const float S=0.18f, cx=-0.020f, cy=0.040f; std::vector<float> out(N*N*3); TumblerCode Code; const long M=atol(argv[3]);
    for(int ch=0;ch<3;ch++){ float Fill=1,Shake=ch?1:0,Time=ch==2?0.555f:0.31f; std::vector<float> acc(N*N);
      #pragma omp parallel
      { std::vector<float> mine(N*N); std::mt19937 g(17+ch*7+omp_get_thread_num()*131); std::uniform_real_distribution<float> U(0,1);
        #pragma omp for
        for(long m=0;m<M;m++){ float3 l; do{l=float3(U(g)*2-1,U(g)*2-1,U(g)*2-1);}while(dot(l,l)>1); float3 Eye=float3(0.125f,-0.435f,0.905f)+l*0.026f;
          float3 T(cx+(U(g)-.5f)*0.34f,cy+(U(g)-.5f)*0.34f,0); float3 d=normalize(T-Eye),P,Nrm; float X=T.x,Y=T.y,k=1;
          if(hull(Eye,d,P,Nrm)){ float3 Sum; float3 eo,ed,ew; 
            #define PHOTON(o,d,w) eo=o;ed=d;ew=w;
            #undef ENV
            #define ENV(uv,lod) float3(0,0,0)
            #include "trace.hlsl"
            if(ed.z>-1e-3f) continue; float t=-eo.z/ed.z; X=eo.x+ed.x*max(t,0.f); Y=eo.y+ed.y*max(t,0.f); k=(ew.x+ew.y+ew.z)/3; }
          int ix=floorf((X-cx+S/2)/S*N), iy=floorf((Y-cy+S/2)/S*N); if(ix>=0&&iy>=0&&ix<N&&iy<N) mine[iy*N+ix]+=k; }
        #pragma omp critical
        for(int i=0;i<N*N;i++) acc[i]+=mine[i]; }
      float e=M*(S*S)/(0.34f*0.34f)/(N*N); for(int i=0;i<N*N;i++) out[i*3+ch]=acc[i]/e; }
    FILE*p=fopen(argv[2],"wb");int q[2]={N,N};fwrite(q,4,2,p);fwrite(out.data(),4,N*N*3,p);fclose(p); }
  return 0;}
