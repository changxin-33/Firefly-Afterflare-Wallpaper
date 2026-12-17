import cv2 as cv,numpy as np
cv.setNumThreads(4)
def s(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
def grid(h,w):
 return np.mgrid[:h,:w][::-1].astype('f')
def ramp(x,p,q):
 return np.interp(x,p,q).astype('f')
def warp(frame,u,v):
 return cv.remap(frame,u.astype('f'),v.astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def mix(a,b,m):
 return np.clip(a+(b.astype('f')-a)*m[...,None]+.5,0,255).astype('uint8')
pose=np.load('pose.npz')
body=pose['body'];upper=pose['upper'];hair=pose['hair'].astype('f')
phase=-body[:,:3,1].mean(1)/32.8
class Left:
 def __init__(self,ref):
  self.ref=ref.copy()
  x,y=grid(980,650)
  self.x=x;self.y=y
  self.decay=s((615-x)/125)
  self.bottom=s((923-y)/130)
  self.sx=s((x-277)/285)
  self.sh=s((x-90)/190)
  self.LX=grid(450,485)[0]
  self.LY=grid(450,485)[1]
  self.cx=np.arange(650,dtype='f')
  # Stabilize the line of the upper arm, with soft falloff through the flowing strands.
  self.center=ramp(np.arange(450),[150,196,230,260,280,300,330,350,370,400],[324,304,292,278,267,258,252,253,258,266])
  self.begin=ramp(self.cx,[0,120,213,272,317,455,560,650],[377,390,406,398,381,404,493,545])
  self.fade=ramp(self.cx,[0,125,175,210,256,328,340],[1,0.76,.53,.37,.18,0,0])
  self.hstart=ramp(self.cx,[0,110,170,220,260,310,350],[487,523,560,578,583,600,612])
  # A reference with neutral trim and no pinching at the shoulder.
  self.edge=np.stack([np.interp(self.cx,np.arange(344),v) for v in hair[0]]).astype('f')
 def apply(self,f,n):
  z=phase[n]
  tracking=body[n]
  shift=tracking[:3].mean(0)
  ax,ay=shift
  x,y=self.x,self.y
  # Torso and brooch move independently of the long blue lock.
  tx=ax+(tracking[3,0]-ax)*self.sx+(tracking[5,0]-ax)*(1-self.sh)
  ty=ay+(tracking[3,1]-ay)*self.sx+(tracking[5,1]-ay)*(1-self.sh)
  px=x-tx
  py=y-ty
  # Keep the flowing tip independent and let its displacement vanish at the cuff.
  delta=self.fade
  du=np.stack([np.interp(self.cx,np.arange(344),v) for v in hair[n]]).astype('f')
  dest=self.edge+(du-ty[0]-self.edge)*delta
  dest[0]=np.maximum(dest[0],self.hstart+18)
  mask=s((py-self.begin)/ramp(self.cx,[0,90,180,270],[16,18,26,36]))*self.decay*self.bottom
  start,end=dest
  rise=(py-self.hstart)/(start-self.hstart)
  fall=(py-end)/(805-end)
  diff0=self.edge[0]-start
  diff1=self.edge[1]-end
  disp=diff0*s(rise)+ (diff1-diff0)*s((py-start)/(end-start))-diff1*s(fall)
  # The low-contrast part of the fabric absorbs only the motion of the loose tail.
  plate=warp(self.ref,px,py+disp)
  out=mix(f,plate,mask)
  # Correct the section of skin peeking between two moving locks.
  u=self.LX;v=self.LY
  t=v[:,0]-ay
  offset=ramp(t,np.arange(196,399),upper[n])
  center=ramp(t,np.arange(450),self.center)+ax
  influence=s((t-137)/76)*s((401-t)/42)
  width=np.where(u<center[:,None],134,112)
  strength=s((width-abs(u-center[:,None]))/(width-22)).astype('f')
  mx=u+(offset*influence*.92)[:,None]*strength
  out[:450,:485]=warp(out,mx,v)
  # Dampen breathing slightly across the shoulder, taper to zero at the neck.
  w=s((y-155)/204)*s((964-y)/206)*s((628-x)/235)
  out=warp(out,x-w*(z-.5)*3.8,y-w*(z-.5)*10.)
  return out
class Right:
 def __init__(self):
  x,y=grid(580,650)
  self.x=x;self.y=y
  # Motion measured perpendicular to the outline. The elbow and the outstretched
  # hand are separate surfaces: the field stops cleanly before their edge.
  limit=ramp(x,[0,80,145,176,224,252,308,347,387,422,470,510,535],[348,369,375,374,380,395,434,450,450,444,424,407,382])
  self.guard=s((limit-y)/46)*s((y-106)/112)*s((x-117)/101)*s((533-x)/50)
  knots=[114,163,205,253,275,286,306,325,343,352,362,374,388,411,438,458,479,493,509,520]
  profile=[0,-3,-5,-8,-10,-12,-13,-13,-12,-10,-7,-4,-3,-3,-3,-2,-1,-1,0,0]
  drop=ramp(x,knots,profile)
  # Relative to the middle of the breathing cycle, limit the shear across the seam.
  low=ramp(x,[125,205,278,318,349,367,380,399,415,432,456,480,498,513],[0,2,4,5,6,8,10,8,5,4,3,3,4,0])
  mid=ramp(x,[155,244,278,305,325,350,370,382,410,440,477,505],[290,264,285,299,315,336,356,361,330,305,310,310])
  self.v=(drop+(low-drop)*s((y-mid+6)/51))*self.guard
  self.u=(-2*s((x-180)/120)+3.2*s((x-348)/56)-9*s((x-455)/49)*s((y-266)/76))*self.guard
  self.v=cv.GaussianBlur(self.v,(0,0),3)
 def apply(self,f,n):
  z=phase[n]
  # Suppress correction locally only where bright, foreground fire masks the shoulder.
  if 90<=n<=358:
   b,g,r=cv.split(f.astype('f'))
   m=1-cv.GaussianBlur(s((g-r-12)/61),(0,0),8)
   strength=(z-.45)*m
  else: strength=z-.45
  return warp(f,self.x+strength*self.u,self.y+strength*self.v)
if __name__=='__main__':
 import sys,subprocess as sp
 ff,src=sys.argv[1:3]
 def get(n):
  raw=sp.check_output([ff,'-v','error','-ss',str(n/60),'-i',src,'-vf','crop=1440:2160:738:0,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-an','-frames:v','1','-pix_fmt','bgr24','-f','rawvideo','-'])
  return np.frombuffer(raw,np.uint8).reshape(2160,1440,3)
 l=Left(get(0)[1180:,:650]);r=Right()
 ls=[];rs=[]
 for i in [0,75,203,270,341,465]:
  fr=get(i)
  f=fr[1180:,:650];g=fr[1000:1580,582:1232]
  left=l.apply(f,i);right=r.apply(g,i)
  ls.append(left[130:825]);rs.append(right[175:470,130:530])
  if i in [270,341]:
   cv.imwrite(f'AB{i}.png',np.hstack([f[100:870],left[100:870]]))
 cv.imwrite('leftTest.jpg',np.vstack([np.hstack([cv.resize(f,(480,513),interpolation=cv.INTER_AREA) for f in ls[j:j+3]]) for j in (0,3)]),[1,98])
 cv.imwrite('rightTest.jpg',np.vstack([np.hstack(rs[j:j+3]) for j in (0,3)]),[1,98])
