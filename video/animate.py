from mattes import *
from rightlock import RightLock
from folded import LeftShoulder
from textiles import near_sleeve
def smooth(data,r=2):
 return sum(np.roll(data,i,axis=0)*np.exp(-.5*(i/r)**2) for i in range(-3*r,3*r+1))/sum(np.exp(-.5*(i/r)**2) for i in range(-3*r,3*r+1))
j=smooth(np.load('join.npy'),2)
j-=j[0].copy()
lz=smooth(np.load('rootsL.npy'),1)
rz=smooth(np.load('rootsR.npy'),2)
angle=2*np.pi*np.arange(660)/660
def wind(k):
 t=(angle-k)*1.
 return np.sin(t*4+.2)+.43*np.sin(t*7-1.3)+.22*np.sin(t*2+1.2)
def over(back,layer,x,y):
 src=warp(layer,x,y)
 return mix(back,src[:,:,:3],src[:,:,3].astype('f')/255)
class Left:
 def __init__(self,ref):
  m,b=left((760,650))
  p,b=lplate(ref[:760],m,b)
  self.p=ref.copy()
  near_sleeve(p)
  self.p[:760]=p
  self.h=part(ref[:435,:470],m[:435,:470])
  # clean two intersections where the former shoulder outline touched the hair
  a=self.h
  for i in range(254,263):
   a[357:371,i]=a[357+i-253:371+i-253,253]

  # Refine the inner edge of the very narrow silver strand, removing bits of trim.
  for v in range(135,239):
   k=np.flatnonzero(m[v]>.5)[-1]
   offset=np.clip(np.interp(v,[135,158,182,198,209,230,238],[11,9,6,5,5,4,5]),4,11)
   for u in range(k-15,k):
    a[v,u,3]=min(a[v,u,3],round(255*float(s((u-k+offset+1)/1.7))))
  # Replace baked-in line crossing with an antialiased silver highlight.
  for v in range(146,241):
   rightlim=np.interp(v,[146,160,170,180,190,200,210,220,230,240],[432.6,430.8,428.9,426.7,424.5,422,419.1,415.9,412,408])
   width=np.interp(v,[146,161,181,205,228,240],[11,9,7.5,6,5,4.5])
   opacity=s((v-146)/19)*s((240-v)/19)
   t=(np.arange(397,436)-rightlim)/width+1
   alpha=s(t*width/1.7+.46)*s((1-t)*width/1.6+.4)
   shine=s((v-156)/65)
   cols=np.float32([[131,88,107],[192,155,166],[186,147,161],[100,60,78]])*(1-shine)+np.float32([[225,197,210],[255,249,250],[252,239,245],[141,99,117]])*shine
   rgba=np.stack([np.interp(t,[0,.33,.71,1],ch) for ch in cols.T]+[alpha*255],axis=1)
   cov=(abs(t-.5)<1.08)[:,None]*opacity
   a[v,397:436]=np.clip(a[v,397:436]*(1-cov)+rgba*cov,0,255)
  # Match the original ends of the fine lock to the silver over the strap.
  # Recolour before warping so the same rim is used on both shoulder layers.
  v,u=np.mgrid[96:334,315:439].astype('f')
  strand=a[96:334,315:439,:3]
  inner=ramp(v,[96,150,200,245,278,303,334],[417,415,412,392,375,353,312])
  weight=s((u-inner)/4)*s((v-96)/52)*(1-s((v-146)/19)*s((240-v)/19))
  blue,g,r=cv.split(strand.astype('f'))
  silver=cv.merge((np.minimum(blue,g+35),g,np.minimum(255,g+10)))
  strand[:]=mix(strand,silver,weight*s((blue-r-5)/15))
  self.blue=part(ref[455:755,:390],b[455:755,:390])
  x,y=grid(*ref.shape[:2]);self.x=x;self.y=y
  self.m=s((615-x)/125)*s((923-y)/130)
  self.blend=s((x-360)/119)*s((y-320)/120)
  self.threshold=ramp(x[0],[0,317,455,560,650],[377,381,404,493,545])
  self.breath=s((y-155)/204)*s((964-y)/206)*s((628-x)/235)
  self.fore=s((x-424)/32)*s((419-y)/77)
  self.dx=s((x-286)/283)
  self.dy=s((x-83)/192)
  self.protect=s((x-418)/37)*s((322-y)/57)



  self.wind=wind(.18);self.swing=wind(.32)

  self.band=(hair[:,:,0].mean(axis=1)-body[:,0,1])
  self.band=smooth(self.band,3)
  self.band-=self.band.mean()
 def apply(self,f,n):
  z=phase[n]
  ax,ay=body[n,:3].mean(0)
  x,y=self.x,self.y
  tx=ax+(body[n,3,0]-ax)*self.dx+(body[n,5,0]-ax)*(1-self.dy)
  ty=ay+(body[n,3,1]-ay)*self.dx+(body[n,5,1]-ay)*(1-self.dy)
  # keep the clothing and the foreground hand in the same coordinate system
  w=(z-.5)*self.breath
  ux=x-w*3.8
  uy=y-w*10
  tx=tx+z*3*(1-self.blend)+w*3.8*self.blend
  ty=ty+z*(10-3*self.dx)*(1-self.blend)+w*10*self.blend
  # Anchor the unobscured edge of the hand and neckline
  tx=tx*(1-self.protect)
  ty=ty*(1-self.protect)
  px=x-tx
  py=y-ty
  base=warp(self.p,px,py)
  # independent hair layer: full head translation at roots, progressively delayed tips
  area=np.s_[:435,:470]
  u=x[area];v=y[area]
  t=s((v-120)/172)
  w=s((360-u)/275)
  mid=j[n,1]
  dx=ramp(u[0],[364+mid*1.1,409+mid,435+j[n,2]],[1.1*mid,mid,j[n,2]])
  fx=-17*z+6*self.wind[n]-5*z*w+5*w*self.swing[n]
  fy=-31*z+(6+7*w)*self.swing[n]
  # The blue end is behind the far edge of the shoulder
  k=s((137-u)/67)*s((301-py[area])/32)*s((py[area]-195)/63)
  motion=dx*(1-t)+fx*t
  motion=motion+(tx[area]-motion)*.46*s((197-u)/110)*s((270-py[area])/56)
  xx=u-motion*(1-k)-k*tx[area]
  yy=v-(fy*s((v-126)/110))*(1-k)-k*ty[area]
  under=base[area].copy()
  strand=warp(self.h,xx,yy)
  base[area]=mix(under,strand[:,:,:3],strand[:,:,3].astype('f')/255)
  occlude=s((py[area]-320+px[area])/2)*s((83-px[area])/10)*s((275-yy)/5)
  base[area]=mix(base[area],under,occlude)
  area=np.s_[455:755,:390]
  a=px[area];d=py[area]
  amplitude=s((356-a)/325)
  disp=self.band[n]*.79*amplitude+9*self.wind[n]*amplitude*(1-amplitude)
  base[area]=over(base[area],self.blue,a,d-455-disp)
  # use the original at the free roots, and dissolve only in the flat midtones

  dx,dy=lz[n,9]
  shoulder=324+dx-.78*(y-178-dy)
  boundary=np.minimum(335+dx,shoulder)
  top=s((x-boundary+3)/6)
  start=166+ty+12*s((x-168)/65)
  start=start+(192+dy-start)*s((x-168)/68)
  m0=s((y-start+9)/17)
  m1=s((y-105-32*s((x-428)/33))/18)
  m=np.maximum(m0,top*m1)*self.m
  lower=s((py-self.threshold)/36)
  m*=1-self.fore
  m=m*(1-self.blend)+lower*self.m*self.blend
  raw=warp(f,x+(ux-x)*self.blend,y+(uy-y)*self.blend)
  # Reuse the exact strand pixels where the dress is restored below the hand.
  return mix(raw,base,m),strand
# Both the hair compositor and the exposed neck sample the same moving edge.
right_wind=wind(.05)
right_tip=wind(.23)
def wisp_shift(n,e):
 z=phase[n]
 return -7*z+e*(5*right_tip[n]-4*z),-21*z+4*e*right_wind[n]

class Right:
 def __init__(self,ref):
  self.lock=RightLock()
  self.shoulder=LeftShoulder()
  m,b=right(ref.shape)
  self.p=rplate(ref,m,b)
  self.h=part(ref,m)
  self.w=part(ref,b)
  x,y=grid(*m.shape)
  self.x=x;self.y=y
  hand=ramp(x[0],[80,100,125,139,152,166,184,201,218,235,252,268,285,300,320,335,350,365,380,395,410,425,440,455,475,490,505],[383,388,390,389,385,381,380,382,386,392,402,415,427,436,445,450,454,457,458,457,454,450,444,437,427,418,408])
  self.hand=hand
  self.m=s((hand-y-5)/13)*s((x-83)/49)*s((485-x)/52)*s((y-132-68*s((219-x)/67))/48)
  self.wind=right_wind
  self.tip=right_tip
  self.a=s((x-195)/177)
  self.e=s((y-171)/118)
  self.rear=s((x-275)/80)
  self.pin=s((y-302)/75)

 def background(self,f,n):
  x,y=self.x,self.y
  z=phase[n]
  bx=(-9+8*self.a)*z
  by=(-19+5*self.a)*z*s((self.hand-y-5)/36)
  px=x-bx;py=y-by
  back=warp(self.p,px,py)
  root=rz[n,1,0]
  dx=root+(3*z-root)*self.a
  dx=dx*(1-self.e)+self.e*(-12*z+7*self.wind[n])
  dy=-15*z+self.e*(-3*z+4*self.tip[n])
  anchor=self.rear
  dx=dx*(1-anchor)+anchor*(-1*z+2.5*self.tip[n]*(1-self.pin))
  dy=dy*(1-anchor)+anchor*(-15*z+2*self.wind[n]*(1-self.pin))
  back=over(back,self.h,x-dx,y-dy)
  wx,wy=wisp_shift(n,self.e)
  back=over(back,self.w,x-wx,y-wy)
  # The original wings and flame are composited once, after the curl.
  result=mix(f,back,self.m)
  self.shoulder.apply(result,z)
  self.lock.tuck(result,f,root,z)
  return result

 def ribbon_mask(self,n):
  # Same hand-off from live hair to painted curl as RightLock.tuck.
  # Only mask the live end. The free curl has its own moving alpha.
  u=self.lock.cx-np.float32(rz[n,1,0]*.8)
  h=np.interp(u[0],*self.lock.edge.T).astype('f')-15*phase[n]
  return 1-s((211-u)/6)*s((h+2.1-self.lock.cy)/1.8)

 def curl(self,frame,n):
  self.lock.apply(frame,n,rz[n,1,0],phase[n])

 def apply(self,f,n):
  result=self.background(f,n)
  self.curl(result,n)
  return result
if __name__=='__main__':
 from roto import L,R
 l=Left(L[0,:,:650]);r=Right(R[0])
 A=[];B=[]
 for i in [0,65,135,207,268,341,400,460,545,588,638,659]:
  a,_=l.apply(L[i,:,:650],i)
  b=r.apply(R[i],i)
  A.append(a[75:440,:490]);B.append(b[87:472,70:512])
  if i in [0,65,341,545,588]:c.imwrite(f'layer{i}.png',np.hstack([a[:720,:520],c.copyMakeBorder(b[:510,:526],0,210,0,0,0)]))
 for name,frames in [('hairA',A),('hairB',B)]:
  c.imwrite(name+'.png',np.vstack([np.hstack(frames[i:i+3]) for i in range(0,12,3)]))
