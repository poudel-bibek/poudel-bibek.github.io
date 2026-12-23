// Carve fine ridges and gullies into a terrain grid with water droplets.
// usage: erode in.f32 out.f32 W H cell droplets_per_cell roughness
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <dispatch/dispatch.h>
static int W,H; static float *z; static float cell;
static inline uint32_t rnd(uint32_t *s){ *s^=*s<<13; *s^=*s>>17; *s^=*s<<5; return *s; }
static inline float rf(uint32_t *s){ return (rnd(s)>>8)*(1.f/16777216.f); }
static inline uint32_t hsh(int x,int y,int k){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)k*2246822519u; h=(h^(h>>13))*1274126177u; return h^(h>>16); }
static float vnoise(float x,float y,int k){ int ix=floorf(x),iy=floorf(y); float fx=x-ix,fy=y-iy; fx=fx*fx*fx*(fx*(fx*6-15)+10); fy=fy*fy*fy*(fy*(fy*6-15)+10);
  #define V(a,b) ((hsh(ix+a,iy+b,k)&0xffffff)/8388607.5f-1.f)
  float a=V(0,0)+(V(1,0)-V(0,0))*fx,b=V(0,1)+(V(1,1)-V(0,1))*fx; return a+(b-a)*fy; }
#define R 3
static float brush[2*R+1][2*R+1];
int main(int c,char**v){
  W=atoi(v[3]);H=atoi(v[4]);cell=atof(v[5]); float dpc=atof(v[6]),rough=atof(v[7]); size_t N=(size_t)W*H; z=malloc(N*4); FILE*f=fopen(v[1],"rb"); if(fread(z,4,N,f)!=N) return 1; fclose(f);
  float *z0=malloc(N*4); memcpy(z0,z,N*4); int T=6;
  // roughen, more on steep ground, so the water has something to find
  dispatch_apply(H,dispatch_get_global_queue(QOS_CLASS_UTILITY,0),^(size_t j){ for(int i=0;i<W;i++){ int a=i>0?i-1:i,b=i<W-1?i+1:i,p=j>0?j-1:j,q=j<H-1?j+1:j;
    float gx=(z0[j*W+b]-z0[j*W+a])/((b-a)*cell),gy=(z0[q*W+i]-z0[p*W+i])/((q-p)*cell),s=sqrtf(gx*gx+gy*gy); float al=(z0[j*W+i]-2600)/2600; al=al<0?0:al>1?1:al; float amp=rough*fminf(1.2f,s*1.1f)*(.12f+.88f*al); float n=0,A=1,F=cell/260.f; for(int o=0;o<5;o++){ float r=1-fabsf(vnoise(i*F+o*17.3f,j*F-o*9.1f,o)); n+=A*(r*r-.45f); A*=.52f; F*=2.03f; }
    z[j*W+i]=(z0[j*W+i]+amp*n)/cell; } });
  float sum=0; for(int y=-R;y<=R;y++)for(int x=-R;x<=R;x++){ float w=fmaxf(0,R-sqrtf(x*x+y*y)); brush[y+R][x+R]=w; sum+=w; } for(int y=0;y<2*R+1;y++)for(int x=0;x<2*R+1;x++) brush[y][x]/=sum;
  long total=(long)(N*dpc); int chunks=T*8; long per=total/chunks;
  dispatch_queue_t q=dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0); dispatch_semaphore_t sem=dispatch_semaphore_create(T);
  dispatch_group_t g=dispatch_group_create();
  for(int k=0;k<chunks;k++){ dispatch_semaphore_wait(sem,DISPATCH_TIME_FOREVER); dispatch_group_async(g,q,^{ uint32_t s=0x9E3779B9u*(k+1)|1; for(int w=0;w<8;w++) rnd(&s);
    for(long d=0;d<per;d++){ float x=R+1+rf(&s)*(W-2*R-4),y=R+1+rf(&s)*(H-2*R-4),dx=0,dy=0,sp=1,wa=1,se=0;
      for(int life=0;life<48;life++){ int ix=x,iy=y; float u=x-ix,t=y-iy; float *p=z+(size_t)iy*W+ix; float a=p[0],b=p[1],cc=p[W],e=p[W+1];
        float gx=(b-a)*(1-t)+(e-cc)*t,gy=(cc-a)*(1-u)+(e-b)*u,h=a*(1-u)*(1-t)+b*u*(1-t)+cc*(1-u)*t+e*u*t;
        dx=dx*.05f-gx*.95f; dy=dy*.05f-gy*.95f; float l=sqrtf(dx*dx+dy*dy); if(l<1e-5f) break; dx/=l; dy/=l; x+=dx; y+=dy;
        if(x<R+1||y<R+1||x>W-R-3||y>H-R-3) break; int jx=x,jy=y; float uu=x-jx,tt=y-jy; float *r=z+(size_t)jy*W+jx; float nh=r[0]*(1-uu)*(1-tt)+r[1]*uu*(1-tt)+r[W]*(1-uu)*tt+r[W+1]*uu*tt,dh=nh-h;
        float cap=fmaxf(-dh*sp*wa*.55f,.002f);
        if(se>cap||dh>0){ float am=dh>0?fminf(dh,se):(se-cap)*.25f; se-=am; p[0]+=am*(1-u)*(1-t); p[1]+=am*u*(1-t); p[W]+=am*(1-u)*t; p[W+1]+=am*u*t; }
        else { float am=fminf((cap-se)*.28f,-dh); for(int m=-R;m<=R;m++)for(int n=-R;n<=R;n++) p[m*W+n]-=am*brush[m+R][n+R]; se+=am; }
        sp=sqrtf(fmaxf(0,sp*sp-dh*3.f)); if(sp>4) sp=4; wa*=.985f; } }
    dispatch_semaphore_signal(sem); }); }
  dispatch_group_wait(g,DISPATCH_TIME_FOREVER);
  double mean=0,mx=0; for(size_t i=0;i<N;i++){ z[i]*=cell; double d=fabs(z[i]-z0[i]); mean+=d; if(d>mx) mx=d; } printf("changed by %.1f m on average, %.0f m at most\n",mean/N,mx);
  f=fopen(v[2],"wb"); fwrite(z,4,N,f); fclose(f); return 0; }
