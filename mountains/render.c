// Camera-matched terrain renderer: true shadows, sky light, snow and rock, distance haze.
// Writes 10 float layers per pixel so the light can be graded afterwards.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <dispatch/dispatch.h>
static float *Z; static int GW,GH; static float CELL,E0,N0;
static inline float hgt(float e,float n){ float x=(e-E0)/CELL,y=(n-N0)/CELL; if(x<1||y<1||x>GW-3||y>GH-3) return -1e4f; int i=x,j=y; float u=x-i,v=y-j; const float*p=Z+(size_t)j*GW+i; return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[GW]*(1-u)+p[GW+1]*u)*v; }
static inline uint32_t hsh(int x,int y,int k){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)k*2246822519u; h=(h^(h>>13))*1274126177u; return h^(h>>16); }
static float vn(float x,float y,int k){ int ix=floorf(x),iy=floorf(y); float fx=x-ix,fy=y-iy; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy);
  #define V(a,b) ((hsh(ix+a,iy+b,k)&0xffffff)/8388607.5f-1.f)
  float a=V(0,0)+(V(1,0)-V(0,0))*fx,b=V(0,1)+(V(1,1)-V(0,1))*fx; return a+(b-a)*fy; }
static float fbm(float x,float y,int k,int o){ float s=0,a=.5f; while(o--){ s+=a*vn(x,y,k+o); x=x*2.03f+7.1f; y=y*2.03f-3.7f; a*=.5f; } return s; }
static inline float rf(uint32_t*s){ *s^=*s<<13; *s^=*s>>17; *s^=*s<<5; return (*s>>8)*(1.f/16777216.f); }
static inline float ss(float a,float b,float x){ float t=(x-a)/(b-a); t=t<0?0:t>1?1:t; return t*t*(3-2*t); }
static const float DROP=(1-.13f)/(2*6371000.f);
// fraction of light getting through from p towards d (0 or 1), up to max distance
static int clear_to(float e,float n,float z,float dx,float dy,float dz,float maxd){ float h=sqrtf(dx*dx+dy*dy); if(h<1e-3f) return 1; dx/=h;dy/=h;dz/=h; float t=CELL*.8f;
  while(t<maxd){ float zz=z+t*dz; if(zz>8300) return 1; float c=zz-hgt(e+t*dx,n+t*dy); if(c>9000) return 1; if(c<0) return 0; t+=CELL*.7f+c*.45f; } return 1; }
int main(int c,char**v){ if(c<25){ puts("args"); return 1; } int a=1; const char*in=v[a++]; GW=atoi(v[a++]);GH=atoi(v[a++]);CELL=atof(v[a++]);E0=atof(v[a++]);N0=atof(v[a++]);
  float ce=atof(v[a++]),cn=atof(v[a++]),ch=atof(v[a++]),az=atof(v[a++])*M_PI/180,f=atof(v[a++]),fv=atof(v[a++]),yh=atof(v[a++]),tilt=atof(v[a++]); int W=atoi(v[a++]); float vy0=atof(v[a++]),vy1=atof(v[a++]); int spp=atoi(v[a++]); float saz=atof(v[a++])*M_PI/180,sel=atof(v[a++])*M_PI/180; float hazeKm=atof(v[a++]),mistKm=atof(v[a++]),snowline=atof(v[a++]); const char*out=v[a++]; int pano=c>a?atoi(v[a++]):0; float fogTop=c>a?atof(v[a++]):-1e4f;
  size_t N=(size_t)GW*GH; Z=malloc(N*4); FILE*fp=fopen(in,"rb"); if(fread(Z,4,N,fp)!=N){puts("grid?");return 1;} fclose(fp);
  float S=W/1600.f; int H=(int)((vy1-vy0)*S); enum{L=10}; float*B=calloc((size_t)W*H*L,4); float fe=sinf(az),fn=cosf(az),re=cosf(az),rn=-sinf(az);
  float sx=cosf(sel)*sinf(saz),sy=cosf(sel)*cosf(saz),sz=sinf(sel); dispatch_semaphore_t sem=dispatch_semaphore_create(6); dispatch_group_t g=dispatch_group_create(); dispatch_queue_t q=dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0);
  for(int Y0=0;Y0<H;Y0+=8){ dispatch_semaphore_wait(sem,DISPATCH_TIME_FOREVER); dispatch_group_async(g,q,^{ for(int Y=Y0;Y<Y0+8&&Y<H;Y++) for(int X=0;X<W;X++){ float*o=B+((size_t)Y*W+X)*L; uint32_t s=hsh(X,Y,99)|1; rf(&s);rf(&s); float dsum=0;
    for(int k=0;k<spp;k++){ float x=(X+(k%4+rf(&s))/4.f)/S,y=vy0+(Y+((k/4)%4+rf(&s))/ (spp>=16?4.f:(spp+3)/4))/S; float r=(x-800)/f,u=(yh+tilt*(x-800)-y)/fv,hl=pano?1:sqrtf(1+r*r),dx,dy,m=u/hl; if(pano){ dx=sinf(az+r); dy=cosf(az+r); } else { dx=(fe+r*re)/hl; dy=(fn+r*rn)/hl; }
      float t=600,pt=t; int hit=0; while(t<62000){ float z=ch+t*m+t*t*DROP; if(z>8300&&m>0) break; float h=hgt(ce+t*dx,cn+t*dy),cl=z-h; if(h<-9000){ t+=200; pt=t; continue; } if(cl<0){ hit=1; break; } pt=t; t+=CELL*.55f+t*.00008f+cl*.32f; }
      if(!hit) continue; float lo=pt,hi=t; for(int b=0;b<7;b++){ float md=.5f*(lo+hi); if(ch+md*m+md*md*DROP<hgt(ce+md*dx,cn+md*dy)) hi=md; else lo=md; } t=hi; float e=ce+t*dx,n=cn+t*dy,z=hgt(e,n);
      float px=t/(f*S),w=fmaxf(CELL*.75f,px*.8f); float gx=(hgt(e+w,n)-hgt(e-w,n))/(2*w),gy=(hgt(e,n+w)-hgt(e,n-w))/(2*w); float W2=45,bx=(hgt(e+W2,n)-hgt(e-W2,n))/(2*W2),by=(hgt(e,n+W2)-hgt(e,n-W2))/(2*W2),lap=(hgt(e+W2,n)+hgt(e-W2,n)+hgt(e,n+W2)+hgt(e,n-W2))*.25f-z;
      float gsl=sqrtf(gx*gx+gy*gy),bsl=sqrtf(bx*bx+by*by); float slope=atanf(.6f*gsl+.4f*bsl)*57.3f; float n1=fbm(e/420,n/420,1,4),n2=fbm(e/70,n/70,9,3);
      float alt=z+n1*620+n2*200-(slope-30)*11; float thr=40+21*ss(4600,6400,z)+n1*9+n2*14+fmaxf(-15,fminf(15,lap*.75f)); float snow=ss(snowline-260,snowline+260,alt)*ss(thr+7,thr-7,slope); float veg=(1-snow)*ss(4350,3450,z+n1*450+(slope-35)*9);
      float rock=1-snow-veg; if(rock<0) rock=0; float dn=(1-snow)*.32f+.05f; float mx=vn(e/16,n/16,31)*dn*fminf(1.f,gsl+.25f),my=vn(e/16,n/16,37)*dn*fminf(1.f,gsl+.25f); float can=0; if(veg>.02f){ float A=.5f,F=1/34.f; for(int o=0;o<4;o++){ float k2=ss(.9f/F*.5f,.16f/F,px); if(k2<=0) break; float r0=1-fabsf(vn(e*F+o*5.1f,n*F-o*3.3f,80+o)); can+=A*k2*(r0*r0-.45f); mx+=veg*A*k2*1.1f*vn(e*F*1.3f,n*F*1.3f,90+o); my+=veg*A*k2*1.1f*vn(e*F*1.3f+40,n*F*1.3f,95+o); A*=.62f; F*=2.1f; } } float nx=-gx+mx,ny=-gy+my,nz=1,nl=1/sqrtf(nx*nx+ny*ny+1); nx*=nl;ny*=nl;nz*=nl;
      float ja=(rf(&s)-.5f)*.02f,jb=(rf(&s)-.5f)*.02f; float lx=sx+ja*sy,ly=sy-ja*sx,lz=sz+jb; float nd=nx*lx+ny*ly+nz*lz; float sun=0; if(nd>0&&clear_to(e+nx*4,n+ny*4,z+nz*4,lx,ly,lz,30000)) sun=nd;
      float p1=6.2832f*rf(&s),r2=rf(&s),rr=sqrtf(r2); float tx,ty,tz; if(fabsf(nz)<.99f){ float q=1/sqrtf(nx*nx+ny*ny); tx=-ny*q;ty=nx*q;tz=0; } else { tx=1;ty=0;tz=0; } float ux=ny*tz-nz*ty,uy=nz*tx-nx*tz,uz=nx*ty-ny*tx; float cx=cosf(p1)*rr,cy=sinf(p1)*rr,cz=sqrtf(1-r2); float ax=tx*cx+ux*cy+nx*cz,ay=ty*cx+uy*cy+ny*cz,azz=tz*cx+uz*cy+nz*cz;
      float amb=.16f; if(azz>0&&clear_to(e+nx*5,n+ny*5,z+nz*5,ax,ay,azz,5000)) amb=.55f+.45f*azz;
      float D=t*sqrtf(1+m*m)/1000,dz=(z-ch)/1000,h1=8.f,h2=1.05f; float A1=fabsf(dz)<.01f?expf(-ch/1000/h1):h1*(expf(-ch/1000/h1)-expf(-z/1000/h1))/dz,A2=fabsf(dz)<.01f?expf(-ch/1000/h2):h2*(expf(-ch/1000/h2)-expf(-z/1000/h2))/dz;
      float t1=D/hazeKm*A1,t2=D/mistKm*A2,T=expf(-t1-t2),sc=1-T,wm=t2/(t1+t2+1e-6f); float band=vn(e/900+n/2600,z/75,51)*.5f+vn(e/300,z/28,53)*.5f,rv=.78f+.5f*(.5f+.5f*band)+.18f*n2,vv=fmaxf(.25f,.85f+.26f*fbm(e/700,n/700,61,3)+1.15f*can);
      float fg=0; if(fogTop>0){ float ft=fogTop+190*fbm(e/2600,n/2600,111,4)+60*fbm(e/420,n/420,117,3); fg=ss(ft+60,ft-150,z); fg*=.96f; T*=1-fg; sc*=1-fg; } o[0]+=1;o[1]+=snow*sun*T;o[2]+=rock*sun*T*rv;o[3]+=veg*sun*T*vv;o[4]+=snow*amb*T;o[5]+=rock*amb*T*rv;o[6]+=veg*amb*T*vv;o[7]+=sc*(1-wm);o[8]+=sc*wm+fg*(.80f+.20f*sun);dsum+=t; }
    float hits=o[0]; for(int l=0;l<9;l++) o[l]/=spp; o[9]=hits>0?dsum/hits/1000:0; } dispatch_semaphore_signal(sem); }); }
  dispatch_group_wait(g,DISPATCH_TIME_FOREVER); fp=fopen(out,"wb"); fwrite(B,4,(size_t)W*H*L,fp); fclose(fp); printf("%d x %d\n",W,H); return 0; }
