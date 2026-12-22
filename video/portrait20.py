import numpy as np, cv2 as cv
from geom19 import motion,marks
from cheeks19 import smoothstep as s,mix
from study20 import aligned,seq,plate,pair,montage
from whole17 import matrix
from animate import wisp_shift
def curve(t,x,y):
 x=np.float64(x);y=np.float64(y);t=np.clip(t,x[0],x[-1])
 i=np.clip(np.searchsorted(x,t,side='right')-1,0,len(x)-2)
 step=x[i+1]-x[i];u=(t-x[i])/step
 deriv=np.gradient(y,x)
 return (y[i]+(y[i+1]-y[i])*u*u*(3.-2.*u)+step*u*(1-u)*((1-u)*deriv[i]-u*deriv[i+1])).astype('f')
def browcurve(r,x):
 if not r:return curve(x,[210,225,240,260,275,290,305,318,333,350,362,375],[355,348,338.8,323.8,313.8,304.7,297,292.5,288.7,286.5,286,286])
 return curve(x,[467,480,486,498,511,523,538,550,565,582,595,610],[250,240,234,224.9,217.1,212.4,208.4,205.1,201.9,199.1,197.9,196.8])
def invxy(i,X,Y):
 a=cv.invertAffineTransform(motion[i]).astype('f')
 return a[0,0]*X+a[0,1]*Y+a[0,2],a[1,0]*X+a[1,1]*Y+a[1,2]
def project(i,X,Y):
 a=motion[i].astype('f')
 return a[0,0]*X+a[0,1]*Y+a[0,2],a[1,0]*X+a[1,1]*Y+a[1,2]
def get(f,x,y,method=cv.INTER_CUBIC):
 return cv.remap(f,np.float32(x),np.float32(y),method,borderMode=cv.BORDER_REPLICATE)
def inkcenter(g,y,guess,r=10):
 a=int(round(guess))-r
 q=g[y,a:a+2*r+1,1].astype('f')
 den=np.minimum(q[0],q[-1])
 t=np.argmax(den-q)
 s=np.arange(len(q))
 m=(np.maximum(0,den-q)*np.exp(-.5*((s-t)/2.0)**2))**1.6
 return float(np.sum(m*s)/max(1e-4,m.sum())+a) if m.sum()>1 else guess
fringe=np.load('bang20.npz')['track']
class Brow:
 def __init__(self,ref,r):
  self.r=r
  self.ref=ref
  self.roi=np.s_[100:304,427:662] if r else np.s_[192:406,164:412]
  self.Y,self.X=np.mgrid[self.roi].astype('f')
  self.bound=(486,596) if r else (225,362)
  self.clean=ref.copy()
  x,y=self.X,self.Y
  a,b=self.bound
  d=y-browcurve(r,x)
  # Remove the old brow along the directions of the individual bangs,
  # so the uninterrupted strands can move below the new single ink line.
  if not r:
   slope=np.interp(x,[208,244,265,287,301,309,315,325,337,365],[.28,.34,.41,.39,.37,.37,-.32,-.42,-.52,-.3]).astype('f')
  else:
   slope=np.interp(x,[460,500,514,532,540,546,554,570,595],[.18,.41,.41,.32,.28,.75,1.,1.12,.42]).astype('f')
  p=6.7 if not r else 5.4
  up=get(ref,x-slope*(p+d),y-(p+d))
  down=get(ref,x+slope*(p-d),y+(p-d))
  fill=mix(up,down,s(d,-p,p))
  mask=s(x,a-6,a)*s(x,b+6,b)*s(np.abs(d),5.3,3.2)
  if not r:mask=np.maximum(mask,s(x,303,311)*s(x,326,320)*s(abs(d),6.2,4.4))
  self.clean[self.roi]=mix(ref[self.roi],fill,mask)
  self.pts=[(194,501,240,517),(175,528,228,544),(168,597,221,617)] if r else [(315,238,359,252),(289,269,331,287),(269,296,316,315)]
  self.locs=[[inkcenter(ref,y,x) for y,x in [(t,z),(e,u)]] for t,z,e,u in self.pts]
 def apply(self,f,n):
  x,y=invxy(n,self.X,self.Y)
  a,b=self.bound
  d=y-browcurve(self.r,x)
  track=[];centers=[]
  for k,(y0,u,y1,v) in enumerate(self.pts):
   p,q=self.locs[k]
   first,last=fringe[n,self.r,k]
   if k==0 and self.r:
    first=np.clip(first,-5,8.3)
    last=np.clip(last,-3.5,3.5)
   if k==0 and not self.r:
    first=np.clip(first,-6,5)
    last=np.clip(last,-5,5)
   t=s(y,y0-5,y1+5)
   track.append(first+(last-first)*t)
   centers.append(p+(q-p)*t+track[-1])
  dx=track[0]
  for j in range(1,len(track)):
   dx=dx+(track[j]-dx)*s(x,centers[j-1]+4,centers[j]-4)
  if not self.r:dx=dx*s(x,349,319)
  surface=get(self.clean,x-dx,y)
  # Two slender tapered arches, following the same pose as the jaw.
  if self.r:
   wt=s(x,484,502)*s(x,598,568)
   width=.57+.18*wt
   col=np.float32([69.,30.,65.])
  else:
   wt=s(x,224,266)*s(x,365,351)
   width=.54+.19*wt+.57*np.exp(-((x-318)/9)**2)
   col=np.float32([74.,38.,72.])
  tone=(.43+.40*wt)*s(x,a-2,a+7)*s(x,b+3,b-2)
  if not self.r:tone*=1-.24*np.exp(-((x-311)/19)**2)
  ink=np.exp(-.5*(d/width)**2)*tone
  # Keep dark outlines of crossing bangs intact.
  surface=mix(surface,np.minimum(surface,col),ink)
  distance=np.maximum(np.abs(d),-np.minimum(x-a,b-x))
  alpha=s(distance,27,15)
  f[self.roi]=mix(f[self.roi],surface,alpha)


from hand import outline
from geom19 import smooth
outline0=outline()
end=int(np.argmax(outline0[:,0]>485))
outline0=outline0[:end]
def handline(x,n):
 top=(outline0@matrix(n)[:,:2].T)+matrix(n)[:,2]+[270,180]
 return np.interp(x,top[:,0],top[:,1],left=776,right=738).astype('f')
def shadow(q,bg,alpha):return mix(q,np.broadcast_to(np.float32(bg),q.shape),alpha)
edge=np.load('edge20.npz')['edge']
# Relative shoulder travel, retaining the slight delay from the head.
r=np.array([425.,655.])
chest=smooth(np.array([matrix(i)@np.r_[r-[270,180],1]+[270,180]-motion[i]@np.r_[r,1] for i in range(660)]),1.75)
def neckpose(x,y,n):
 # The choker rests near the jaw. The lower strap follows the shoulders.
 w=.74*s(y,542,698)
 return np.float32(x-w*chest[n,0]),np.float32(y-w*chest[n,1])
jaw_side=marks[np.argmax(marks[:,1]):][::-1]

def jaw_shadow(x,y):
 jaw=np.interp(y,jaw_side[:,1],jaw_side[:,0]).astype('f')
 light=s(y-.7*(x-575),445,535)
 return jaw,np.float32([210,149,198])+light[...,None]*np.float32([10,30,20])

class Neck:
 def __init__(self,ref,show_near):
  self.show_near=show_near
  self.roi=np.s_[446:753,209:666]
  self.Y,self.X=np.mgrid[self.roi].astype('f')
  x,y=self.X,self.Y
  self.ref=ref.copy()
  # Clean the neutral plate below the lower collar, including a small
  # extension where the hand can expose the satin as it rises and falls.
  limit=handline(x,0)
  pix=get(ref,x,np.minimum(y,limit-1.8))
  # The lower hem is briefly visible as the thumb moves. Use skin below
  # the hem instead of extending the dark piping into the foreground.
  color=cv.GaussianBlur(get(ref,x,limit-11),(0,0),6.5)
  block=s(x,347,386)*s(x,488,465)
  under=shadow(color,[211,183,209],.86*block)
  under=shadow(under,[220,194,227],s(x,437,478)*s(x,531,490))
  pix=mix(pix,under,s(y-limit,-2.2,.4)) if show_near else ref[self.roi].copy()
  endline=curve(x,[365,377,399,417,434,443,451,458,463,469,475],[647,648,650.4,650.6,650.1,649.7,648.1,644,636.4,625.4,610.8])
  patch=s(x,383,404)*s(x,467,453)*s(y,641,648)
  color=shadow(under,[211,187,191],s(endline-y,-1,5)*.82)
  color=shadow(color,[237,212,215],s(x,410,455)*s(endline-y,-1,3)*.8)
  color=shadow(color,[104,64,90],np.exp(-((y-endline)/.87)**2)*(.64-.34*s(x,412,427)*s(x,451,442)))
  pix=mix(pix,color,patch)
  # Construct the skin surface behind the dark blue strand, preserving
  # the original shading to the right of the occlusion.
  line=curve(y,[510,525,535,545,555,565,575,585,595,605,615,625,635,645,655],[285,291,296,301,304,307.5,311,314.5,319,323.6,329,336,345,358,378])
  trim=curve(y,[510,525,530,540,550,560,570,580,590,600],[283.5,295,300,305,307.5,313,320,328.5,339,353])
  inner=curve(y,[510,520,530,540,550,560,570,580],[294,301,306,311,316,321,327,336])
  lit=s(x,254,340)
  base=np.empty_like(pix)
  base[:]=[224,191,189]
  base=shadow(base,[217,185,210],lit)
  base=shadow(base,[234,205,203],.34*np.exp(-((y-613)/29)**2))
  base=shadow(base,[209,178,213],.56*s(y,627,654))
  side=shadow(base,[224,188,212],s(y,520,590)*.8+.2)
  side=shadow(side,[209,172,192],.6*s(y,595,538))
  base=mix(base,side,s(x-line,-1,2))
  base=shadow(base,[116,76,108],.74*np.exp(-((x-line)/1.04)**2)*s(y,541,568))
  base=shadow(base,[184,131,213],(.58+.24*s(y,567,521))*s(x-trim,-6,2))
  base=shadow(base,[129,80,147],.73*np.exp(-((x-trim)/1.18)**2)*s(y,518,539))
  # Bring back all detail on the visible side of the original curve.
  join=curve(y,[510,520,525,530,540,550,560,570,590,610,630,655],[301,299,301,302,305,307.7,308.5,309,309,309,306,301])
  boundary=s(x-join,-.3,2.6)
  boundary=np.maximum(boundary,s(x-inner,-1.6,-.45)*s(y,557,548))
  pix=mix(base,pix,boundary)
  # Clear the cyan patches under the choker on the neutral neck plate.
  # The outlines and the occluding lock already have independent motion.
  b,g,r=cv.split(pix.astype('f'))
  excess=np.maximum(b-r-4,0)
  skin=s(x,255,289)*s(x,506,479)*s(y,536,576)*s(y,675,651)
  warm=cv.merge((b-.33*excess,g,r+.67*excess))
  pix=mix(pix,warm,skin)
  self.ref[self.roi]=pix
  self.side=np.s_[383:610,535:665]
  self.sy,self.sx=np.mgrid[self.side].astype('f')

 def clear_side(self,f,n):
  # Reprojection of the jaw can expose a blue rim in the shadow.
  # Neutralize it here, keeping the linework and lit skin intact.
  q=f[self.side]
  x,y=invxy(n,self.sx,self.sy)
  jaw,target=jaw_shadow(x,y)
  b,g,r=cv.split(q.astype('f'))
  shade=s(y,413,445)*s(y,604,565)*s(x-jaw,.8,3.4)*s(x,653,626)*s(x,543,563)
  shade*=s(g,50,96)*s(g,221,178)*s(b-r,2,23)
  tone=target+(.26*(g-target[:,:,1])+.88*np.minimum(g-144,0))[...,None]
  q[:]=mix(q,tone,shade)

 def apply(self,f,n):
  X,Y=self.X,self.Y
  x,y=invxy(n,X,Y)
  u,v=neckpose(x,y,n)
  neck=get(self.ref,u,v)
  # The hand and the hair stay in front, with their live alpha edges.
  border=np.interp(y,np.arange(514,671),edge[n]).astype('f')
  hand=handline(X,n)
  start=curve(x,[220,282,295,305,320,340,360,380,400,425,450,480,500,510,516,525,540,550,562,575,590,605,640],[519,523,518,514.0,521,532,542.5,550.5,556.6,562.5,567.9,573.8,577.5,578.4,575.6,565.3,546.9,534.3,518,500,477,439,436])
  matte=s(x-border,0.6,2.35)*s(y-start,-1.4,.36)
  matte*=s(x,593,551)*s(y,477,515)
  if self.show_near:matte*=s(hand-Y,-.35,1.05)
  else:matte*=s(v,660,650)
  end=curve(x,[245,262,280,300,315,330,350,376,400,440,480,504,542,560,590],[594,605,617,631,649,666,672,679,685,688,687,676,665,642,616])
  matte*=s(y-end,1,-13)
  # Stop at the choker to avoid projecting the neutral neck over
  # the moving jaw shadow and the thumb.
  matte*=1-s(u,505,523)*s(y,519,540)
  f[self.roi]=mix(f[self.roi],neck,matte)
  self.clear_side(f,n)
  return f

class ShoulderLight:
 # Remove the old cyan fringe on the skin before laying down
 # the strap or either hand. Work in face coordinates
 # on the hand plate, whose origin is (270,180) in this space.
 side=np.s_[203:491,265:418]
 def __init__(self):
  self.sy,self.sx=np.mgrid[self.side].astype('f')
  self.sx+=270
  self.sy+=180
  self.sway=s(self.sy,466,584)

 def apply(self,f,n,z):
  q=f[self.side]
  x,y=invxy(n,self.sx,self.sy)
  jaw,target=jaw_shadow(x,y)
  # The finer streak runs down onto the lit collarbone. Follow the
  # shoulder here, extending its light only across the pale cyan fringe.
  dx,dy=wisp_shift(n,self.sway)
  u=self.sx-dx
  v=self.sy-dy
  mid=np.interp(v,[502,533,550,570,590,611,628,642,656],
                [584,582,582,586,597,608,620,644,664]).astype('f')
  d=u-mid
  # Stop the neck retouch inside the rebuilt shoulder. The bow
  # and its lower strap already have their own highlights and ink.
  neck_only=s(self.sx,623,609)
  rim=s(v,496,537)*s(v,665,644)*s(abs(d),32,14)*neck_only
  b,g,r=cv.split(q.astype('f'))
  # Keep the changing value of the folded trim, including its thin ink.
  # Only the light side of the seam should merge into the collarbone.
  light=s(v,577,657)
  surface=np.float32([254,246,251])-light[...,None]*np.float32([4,14,5])
  seam=np.interp(v,[510,530,550,570,590,610,620,633,642],
                 [592,593.4,595.6,599.5,606,613.6,619.4,628,647]).astype('f')
  fill=s(v,579,595)*s(g,163,206)*s(seam-u,.4,4.5)*s(v,644,625)
  cast=np.maximum(0,b-r-5)
  red=r+.64*cast
  neutral=cv.merge((b-.36*cast,np.minimum(g,red-5),red))
  fixed=mix(neutral,surface,fill)
  q[:]=mix(q,fixed,rim)
  # Carry the jaw shadow into warm shoulder light. Cover the last
  # trace of the old folded edge even when the loose lock swings left.
  # The upper shadow travels with the jaw. Ease its lower edge onto
  # the source shadow at the neck, which rises with the chest.
  line=.84*(x-570)+.54*(y-552.5)
  chest_edge=.84*(self.sx-556+23*z)+.54*(self.sy-575)
  line+=(chest_edge-line)*s(y,480,547)
  soft=s(x,576,628)
  peach=np.float32([218,178,228])+s(y,473,586)[...,None]*np.float32([25,52,22])
  lit=mix(surface,peach,soft)
  shoulder=mix(target,lit,s(line,-1.,1.+20*soft))
  join=s(v,445,476)*s(v,634,606)*s(self.sx,557,581)*s(self.sx,634,615)
  join*=s(x-jaw,3,7)*s(x,556,570)
  q[:]=mix(q,shoulder,join)
  # A faint part of the original tendon moves in and out of the light
  # with the old strand. Lift that trace only on the lit side.
  clean=s(self.sx,541,556)*s(self.sx,600,581)*s(y,512,548)*s(y,633,615)
  clean*=s(q[:,:,1].astype('f'),200,227)*s(x-jaw,6,13)
  q[:]=mix(q,np.maximum(q,surface),clean)

class Portrait:
 def __init__(self,ref,show_near=True):
  self.parts=[Brow(ref,0),Brow(ref,1),Neck(ref,show_near)]
 def apply(self,f,n):
  for item in self.parts:item.apply(f,n)
