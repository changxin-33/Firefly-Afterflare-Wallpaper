import sys,subprocess as sp, numpy as np, cv2 as cv
from pathlib import Path
ff,src,dest=sys.argv[1:4]
cv.setNumThreads(4)
W,H=1440,3200
X=738
T=555
B=T+2160
def smooth(z):
 z=np.clip(z,0,1)
 return z*z*(3-2*z)
def prepare():
 global sky,fy,fx,alpha,starlight
 y,x=np.mgrid[:H,:W].astype('f')
 rng=np.random.default_rng(6730)
 sky=np.zeros((H,W,3),'f')
 sky[:]=[26,6,6]
 def glow(xx,yy,sx,sy,colors):
  v=np.exp(-(((x-xx)/sx)**2+((y-yy)/sy)**2))
  for i,c in enumerate(colors):sky[:,:,i]+=v*c
 glow(1200,300,840,800,[39,13,9])
 glow(-180,660,700,615,[79,34,42])
 glow(1300,2650,520,540,[65,17,8])
 glow(700,2940,850,340,[22,4,8])
 glow(-290,3210,550,510,[31,9,2])
 glow(200,220,620,520,[18,6,8])
 sky+=rng.normal(0,.85,(H,W,1)).astype('f')
 alpha=smooth((y[:,0]-340)/640)*smooth((B+12-y[:,0])/215)
 alpha=alpha[:,None,None]
 fy=y[:T+465]-T
 fy+=215*(np.clip((465-fy)/(465+215),0,1))**2
 fx=x[:T+465].copy()
 stars=np.zeros((3,H,W,3),'f')
 for _ in range(475):
  u=rng.integers(0,W)
  v=rng.integers(0,930) if rng.random()<0.57 else rng.integers(2450,3200)
  intensity= (1-smooth((v-380)/500) if v<1800 else smooth((v-2440)/400))*(rng.random()**4*.89+.09)
  r=rng.uniform(.45,1.45)*(1+intensity*.8)
  if rng.uniform()<.04:r*=1.65
  a,b=max(u-50,0),min(u+51,W)
  c,d=max(v-50,0),min(v+51,H)
  j,i=np.mgrid[c-v:d-v,a-u:b-u]
  d2=i*i+j*j
  light=(np.exp(-d2/(2*r*r))+.32*np.exp(-d2/(22*r*r))+.07*np.exp(-d2/(180*r*r)))*intensity
  col=light[:,:,None]*rng.choice([[213,168,142],[207,132,148],[220,174,191]])
  phase=rng.random()*np.pi*2
  stars[0,c:d,a:b]+=col*.82
  stars[1,c:d,a:b]+=col*.28*np.cos(phase)
  stars[2,c:d,a:b]+=col*.28*np.sin(phase)
 starlight=[]
 for region in [slice(0,T+465),slice(B-206,H)]:
  a=np.broadcast_to(alpha[region],sky[region].shape).copy()
  base=sky[region]*(1-a)+stars[0,region]
  starlight.append((region,a,base,stars[1,region].copy(),stars[2,region].copy()))
 fx,fy=cv.convertMaps(fx,fy,cv.CV_16SC2)
 sky=None
def process(f,num=0):
 out=np.empty((H,W,3),'uint8')
 t=T+465
 b=B-206
 out[t:b]=f[465:-206]
 for k,(region,a,base,v1,v2) in enumerate(starlight):
  phase=2*np.pi*num/660*(2+k)
  bg=cv.addWeighted(v1,np.cos(phase),v2,np.sin(phase),0)
  cv.add(bg,base,dst=bg)
  raw=cv.remap(f,fx,fy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE) if k==0 else cv.copyMakeBorder(f[-206:],0,H-B,0,0,cv.BORDER_REPLICATE)
  fg=cv.multiply(raw,a,dtype=cv.CV_32F)
  cv.add(bg,fg,dst=out[region],dtype=cv.CV_8U)
 return out
def sample(time):
 p=sp.check_output([ff,'-v','error','-ss',str(time),'-i',src,'-an','-vf',f'crop={W}:2160:{X}:0,scale=in_color_matrix=bt709','-frames:v','1','-pix_fmt','bgr24','-f','rawvideo','-'])
 return np.frombuffer(p,np.uint8).reshape(2160,W,3)
if __name__=='__main__':
 prepare()
 cv.imwrite('demo.png',np.hstack([cv.resize(process(sample(i)),(486,1080),interpolation=cv.INTER_AREA) for i in [0,4.15,6]]))
