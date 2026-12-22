"""Continuous eyelid animation for the 11 s portrait. All coordinates refer
to two 200x160 crops of the aligned source drawings. Upper lashes act as
occluders, so neither the iris nor the reflected light is stretched."""
import cv2 as c, numpy as np
from light_blink import params, mats, alpha, ease, poses, intervals
from tracking import a as source_eyes, X, Y
from functools import lru_cache

S=3
W,H=200,160
yy,xx=np.mgrid[:S*H,:S*W].astype(np.float32)
x=(xx+.5)/S-.5
y=(yy+.5)/S-.5
def mix(a,b,w):
 if np.ndim(w)==2:w=w[:,:,None]
 return a+(b-a)*w
def soft(z,w=1.6):return ease(.5+z/w)
def span(z,l,r,w=2.):return soft(z-l,w)*soft(r-z,w)
def ramp(x,a,b):return ease((x-a)/(b-a))
def rgb(z):return np.float32(z[::-1])
def mat(poly,blur=.55):
 v=np.rint((np.float32(poly)+.5)*S-.5).astype('i')
 canvas=np.zeros_like(x)
 c.fillPoly(canvas,[v],1.)
 return c.GaussianBlur(canvas,(0,0),blur*S)
def sample(f,u,v):
 return c.remap(f,((u+.5)*S-.5).astype('f'),((v+.5)*S-.5).astype('f'),c.INTER_CUBIC,borderMode=c.BORDER_REPLICATE)
def spline(k,v,domain=None):
 k=np.float64(k);v=np.float64(v)
 dx=np.diff(k);d=np.diff(v)/dx
 slope=np.r_[d[0],(dx[:-1]*d[1:]+dx[1:]*d[:-1])/(dx[:-1]+dx[1:]),d[-1]]
 if domain is None:domain=x[:1]
 z=np.clip(domain,k[0],k[-1])
 i=np.searchsorted(k,z,side='right').clip(1,len(k)-1)-1
 h=dx[i];t=(z-k[i])/h
 return (v[i]+(v[i+1]-v[i])*t*t*(3-2*t)+t*(1-t)*h*((1-t)*slope[i]-t*slope[i+1])).astype('f')
def pick(q,u):
 return float(np.interp(u,x[0],q[0]))
L=np.s_[113:273,38:238]
R=np.s_[15:175,284:484]
# x, centreline and full thickness for the upper lashes in the two drawings.
paths=[
 ([39,50,60,70,82,94,105,120,134,146,156,165,175],
  [92,95,81,70,58,51,46,42,43,46,50,57,66],
  [.15,2.8,5,8,13,14,16,17.8,16,13.6,10.8,5.3,.35],
  [36,48,57,65,75,87,100,111,123,134,144,151,156],
  [91,96,101,107,112,115,116.8,116.6,113.6,109,103,97,91],
  [.1,1.7,2.6,4.2,5.6,6.6,6.9,6.8,6.4,5.1,3.6,2.3,.4]),
 ([47,52,58,66,77,88,99,110,122,132,141,149,156,163],
  [105,91,80,70,61,56,51,49,48,48.8,50.3,49,45.5,38],
  [.2,7,9,11,13,15,17,17.4,17.3,17,15.5,12.7,8,.3],
  [44,49,54,62,70,78,87,96,106,116,126,135,143,151],
  [110,111.5,113,115,117,118.5,119.1,118.8,116.8,113.1,107.1,100,91.8,82],
  [.25,1.25,2.4,3.7,4.8,5.6,6.2,6.5,6.3,5.9,4.9,3.3,2.3,.3])]
class Eye:
 def __init__(self,r):
  self.r=r
  self.crop=R if r else L
  self.open,self.closed=[c.resize(img[self.crop].astype('f'),(W*S,H*S),interpolation=c.INTER_CUBIC) for img in (poses[0],poses[-1])]
  self.start=np.float32(paths[r][:3]);self.stop=np.float32(paths[r][3:])
  self.edge=spline(*self.stop[:2])
  self.lower=(spline([40,50,60,70,82,100,116,132,145,158,170],[98,101,116,125,131,132,130,124,116,104,88])
     if not r else spline([45,55,66,80,92,100,112,123,135,141,149,160],[113,125,133,138,139,138,134,128,114,99,79,56]))
  if not r:
   self.cover=mat([(80,37),(86,31),(98,24),(108,31),(115,49),(124,73),(110,62),(99,52),(88,43)],.67)
   self.cover*=ramp(y,29,44)
   self.shadow=span(x,49,165,20)
  else:
   # The wide fringe remains in front of the inner corner. The slimmer
   # translucent strand is brought forward again after the lashes are painted.
   self.fringe=spline([26,41,56,65,75,85,96,109,120,130,145],[60,62,63.5,64,63,60,57,54,50,47,42],y[:,0:1])
   self.strand=spline([24,40,60,80,97,112,124,140],[87,89,91,92,91,89.4,86,80],y[:,0:1])
   self.cover=soft(self.fringe-x,2.2)
   self.shadow=span(x,49,150,17)
  # Rebuild a narrow band of skin under the original ink contour, taking
  # texture from the upper eyelid. Keep the lower lid and cheek intact.
  dist=y-self.edge
  if not r:
   zone=span(dist,-22,11.6,5)*span(x,32,159,4)*ramp(y,72,76)*ramp(y,130,123)
   zone*=ramp(y,107-x*.61,111-x*.61)
   clean=sample(self.closed,x,np.minimum(y,self.edge-23.5))
   # Restore the painted temple gradient behind the moving lash.
   clean=mix(clean,mix(rgb([183,153,179]),rgb([239,221,241]),ramp(x,32,82)),ramp(x,80,64))
   clean=mix(clean,rgb([249,248,254]),ramp(x,143,156))
   self.skin=mix(self.closed,clean,zone)
  else:
   zone=span(dist,-33,12,6)*span(x,46,152,4)
   clean=sample(self.closed,x*0+np.clip(x,71,139),y*0+69)
   clean=mix(clean,rgb([253,230,248]),ramp(x,102,94))
   self.skin=mix(self.closed,clean,zone)
   u=self.fringe
   inner=spline([39,55,73,87,102,119,134,145],[43,44,44,44.2,43,39.5,35.5,32],y[:,0:1])
   outline=np.exp(-((x-inner)/1.24)**2)*.7+np.exp(-((x-u)/.79)**2)*.56
   hairline=mix(rgb([251,243,255]),rgb([89,54,85]),outline)
   self.skin=mix(self.skin,hairline,span(x,inner-2.,u+1.6,1.55)*span(y,78,130.5,5))
   self.cover=soft(u+1.-x,1.55)
   self.inner=inner
 def lid(self,p):
  # Sweep both margins without changing the shape of the iris.
  if self.r:p+=.028*4*p*(1-p)
  k,v,t=mix(self.start,self.stop,p)
  if not self.r:
   v=v+np.float32([-1,0,2,3,4,4,4,2,0,-1,-2,-1,0])*(p*(1-p)*4)
  else:
   v=v+np.float32([1,1,2,4,5,6,6,5,4,4,2,2,1,1])*(p*(1-p)*4)
  q=spline(k,v)
  width=spline(k,t)
  # Fair the ink contour, with a fine taper into each corner.
  sigma=S*(2.6+8.0*4*p*(1-p))
  if not self.r:
   axis=np.array([50,65,88,116,139,158,174])
   q=spline(axis,np.interp(axis,x[0],q[0]))
   q=np.where(x[:1]<50,spline(k,v),q)
  q=c.GaussianBlur(q,(0,1),sigma,borderType=c.BORDER_REPLICATE)
  width*=1-.24*4*p*(1-p)
  width*=.66+.34*ramp(x[:1],k[0],k[0]+22)
  return q,width,k
 def draw(self,p):
  r=self.r
  cen,th,knots=self.lid(p)
  off=y-cen
  upper=cen-th*.5
  bottom=cen+th*.5
  # A small, delayed lower-lid lift meets the descending lashes. Only
  # the narrow strip at the waterline moves. Highlights stay registered.
  rise=(self.lower-self.edge-2.)*ease(p**2.65)
  rise=np.maximum(rise,0)
  low=self.lower-rise
  dy=rise*ramp(y,low-9,low+1)*ramp(y,low+12,low+2)
  iris=sample(self.open,x,y+dy)
  allowed=soft(y-cen,1.3)*soft(low+3.0-y,4.)
  if not r:
   allowed*=span(x,50,155,6)*ramp(y,99-(x-50)*1.2,104-(x-50)*1.2)
   allowed*=soft(165-x-24*ramp(y,89,124),16)
  else:
   allowed*=span(x,48,152,9)
   allowed*=soft(144-x+13*ramp(y,95,50),4)
  allowed*=1-ramp(p,.85,.98)
  # Subtle shadow travels over the eye, especially in the last slit.
  shade=(.12+.09*p)*ramp(p,0,.23)*np.exp(-np.maximum(y-bottom,0)/12)
  shade+=.14*ramp(p,.51,.95)
  iris=mix(iris,rgb([104,42,81]),shade)
  surface=mix(self.skin,iris,allowed)
  # Delicate crease over the main stroke.
  gap=5.2+2.4*(1-p)
  crease=upper-gap-(.5 if r else .6)-ramp(x[:1],126,156)*(p*6+1)
  trace=span(x,58 if r else 57,144 if r else 154,19)
  trace*=ramp(p,.06,.28)
  surface=mix(surface,rgb([96,59,98]),.39*trace*np.exp(-((y-crease)/1.02)**2))
  # Lash shadow, core and tips. Antialias the vector lines in eye space.
  outer=span(x,knots[0],knots[-1],2)
  edge=soft((th*.5-np.abs(off)),1.65)*outer
  def lash(u,dx,dy,w):
   a=pick(upper,u)
   return mat([(u-w*.47,a+1.2),(u+dx*.28,a+dy*.33),(u+dx,a+dy),(u+w*.66,a+.64)],.45)
  if not r:
   tip1=lash(62+4*p,-3.3,-7.6+4*p,4)*ramp(p,0,.26)
   tip2=lash(140-7*p,6,-3.6,4.5)*ramp(p,.4,0)
   tail=mat([(149-7*p,pick(cen,149-7*p)),(161-10*p,pick(cen,161-10*p)+2),(169-11*p,pick(cen,163-10*p)-5),(146-7*p,pick(upper,146-7*p))])
   tip2=np.maximum(tip2,tail*ramp(p,.37,.0))
   color=mix(rgb([89,40,80]),rgb([116,25,59]),ramp(x,108,153))
   color=mix(rgb([95,67,103]),color,ramp(x,61,100))
   color=mix(rgb([147,119,144]),color,ramp(x,41,66))
  else:
   tip1=lash(126-8*p,6.7+3.*p,-7.-1.9*p,4.5-1.6*p)
   tip2=lash(142-7*p,11,-6,5)*ramp(p,.48,.04)
   color=mix(rgb([92,49,88]),rgb([114,29,61]),ramp(x,66,128))
   color=mix(color,rgb([182,73,106]),ramp(x,126,153)*ramp(p,.7,0))
  ink=np.maximum(edge,np.maximum(tip1,tip2))
  color=mix(color,rgb([49,7,39]),.53*(np.clip(np.abs(off)/np.maximum(1,th*.5),0,1)**4))
  shade=self.shadow*np.exp(-((off-th*.5-1.6)/4.3)**2)
  surface=mix(surface,rgb([110,42,71]),shade*.13)
  surface=mix(surface,color,ink)
  if r:
   # Both strands lie in front of the lid. Retain the source translucency
   # where the slim strand crosses the coloured iris.
   delta=x-self.strand
   stripe=span(delta,-1.6,2.25,1.75)*ramp(y,34,48)*ramp(y,145,126)
   surface=mix(surface,rgb([253,244,254]),stripe*(.93-.61*soft(off-th*.5-2,10)*allowed))
   surface=mix(surface,rgb([117,76,102]),.46*np.exp(-((delta+.55)/.85)**2)*span(y,56,132,10))
   surface=mix(surface,self.skin,self.cover)
   # Continue the two wisp contours across the moving corner of the eye.
   outline=np.exp(-((x-self.fringe)/.75)**2)
   surface=mix(surface,rgb([110,65,95]),.54*outline*span(y,102,133,11))
   surface=mix(surface,rgb([123,87,101]),.41*np.exp(-((delta-2.7)/.79)**2)*span(y,109,135,11))
  else:
   surface=mix(surface,self.closed,self.cover*ramp(p,.0,.085))
  # Ease into the exact open and closed drawings with displacement
  # compensated along the lash contour only.
  if p<.058:
   c0=self.lid(0)[0]
   dist=(c0-cen)*ramp(off-th*.5,2,-1)*ramp(off+th*.5,-15,-3)*outer
   if not r:dist*=1-self.cover*.85
   else:dist*=1-self.cover
   start=sample(self.open,x,y+dist)
   surface=mix(start,surface,ramp(p,.000,.058))
  if p>.872:
   d=(self.edge-cen)*ramp(abs(off),24,10)*outer
   last=sample(self.closed,x,y+d)
   surface=mix(surface,last,ramp(p,.872,.989))
  surface=mix(self.open,surface,span(x,21,182,24)*span(y,22,148,20))
  return np.clip(c.resize(surface,(W,H),interpolation=c.INTER_AREA)+.5,0,255).astype('uint8')

eyes=[Eye(False),Eye(True)]
@lru_cache(None)
def eyelids(p):
 if p<=0:return poses[0]
 if p>1:p=1.
 img=poses[0].copy()
 for eye in eyes:img[eye.crop]=eye.draw(p)
 return img
timing=[(167,179,181,199),(477,488,490,506)]
def close(n):
 for begin,touch,release,end in timing:
  if begin<n<end:
   if n<touch:
    t=(n-begin)/(touch-begin)
    return ease(t+.048*np.sin(np.pi*t))
   if n<=release:return 1.
   t=(n-release)/(end-release)
   return 1-ease(t+.075*np.sin(np.pi*t))
 return 0.

# Centres in the aligned open drawing. Track only the two unobscured
# frames bracketing each replacement, never a moving lid or a closed eye.
pupils=np.float32([(142,189),(358,107)])
def gaze_track():
 reference=c.cvtColor(poses[0],c.COLOR_BGR2GRAY)
 def offset(i):
  aligned=c.warpAffine(source_eyes[i],mats[i],(580,320),flags=c.INTER_CUBIC|c.WARP_INVERSE_MAP)
  points,ok,_=c.calcOpticalFlowPyrLK(reference,c.cvtColor(aligned,c.COLOR_BGR2GRAY),
                                    pupils,None,winSize=(27,27),maxLevel=2)
  if not ok.all():raise ValueError(f'Cannot locate pupils at frame {i}')
  return points-pupils
 offsets={}
 for start,end in intervals:
  first,last=offset(start),offset(end)
  for i in range(start,end+1):
   offsets[i]=mix(first,last,(i-start)/(end-start))
 return offsets
gaze=gaze_track()

def adjust(raw,i):
 weight=params(i)
 if not weight:return raw
 m=mats[i]
 # Combine head motion and gaze in one sampling pass. Translate the
 # pupil rigidly and let the correction fall off before the eye corners.
 inv=c.invertAffineTransform(m).astype('f')
 u=inv[0,0]*X+inv[0,1]*Y+inv[0,2]
 v=inv[1,0]*X+inv[1,1]*Y+inv[1,2]
 for (cx,cy),(dx,dy) in zip(pupils,gaze[i]):
  distance=((u-cx)/72)**2+((v-cy)/55)**2
  falloff=ease((1-distance)/.8)
  u-=dx*falloff
  v-=dy*falloff
 layer=c.remap(eyelids(close(i)),u,v,c.INTER_CUBIC)
 mask=c.warpAffine(alpha,m,(580,320),flags=c.INTER_LINEAR)[:,:,None]*weight
 return np.clip((layer.astype('f')-raw)*mask+raw+.5,0,255).astype('uint8')
if __name__=='__main__':
 from study18 import inspect
 inspect([(j,eyelids(j/100)) for j in [0,3,7,10,15,22,31,45,58,68,76,83,90,94,97,100]],2,'stages18',1.55)
 inspect([(j,eyelids(close(j))) for j in range(166,202)],4,'time18')
