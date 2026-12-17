from hand import *
from skin16 import tone
from math import sin,cos,pi
def key(t,p):
 # Monotone cubic timing with zero velocity at each change of direction.
 keys=np.float64(p);u=keys[:,0];v=keys[:,1]
 m=np.gradient(v)/np.gradient(u)
 m[0]=m[-1]=0
 slope=np.diff(v)/np.diff(u)
 for k in range(1,len(v)-1):
  if slope[k-1]*slope[k]<=0:m[k]=0
  else:m[k]=np.sign(m[k])*min(abs(m[k]),2*min(abs(slope[k-1]),abs(slope[k])))
 k=np.clip(np.searchsorted(u,t,side='right')-1,0,len(u)-2)
 dt=(u[k+1]-u[k]);x=(t-u[k])/dt
 return v[k]+(v[k+1]-v[k])*x*x*(3-2*x)+dt*x*(1-x)*(m[k]*(1-x)-m[k+1]*x)
# One continuous transform for the entire hand. All five fingertips, the palm,
# the nails and both rings are held at their original relative positions.
frames=np.arange(660)
energy=key(frames,[(0,0),(101,0),(131,.1),(151,.75),(175,1),(214,.81),(252,1),(278,.85),(304,.92),(329,.52),(360,0),(660,0)])

# Shoulder and sleeve track the chest, while the hanging pendant swings
# independently. Take reliable landmarks and smooth across the loop boundary.
trace16=np.load("torso_track16.npz")["d"].astype(np.float64)
def follow(values,lag,width):
 shifts=np.arange(-16,17)
 weights=np.exp(-.5*((shifts-lag)/width)**2)
 return sum(w*np.roll(values,int(k),axis=0) for k,w in zip(shifts,weights))/weights.sum()
def wrist_motion():
 y=trace16[:,:6,1]@np.array([.38,.12,.2,.17,.0,.13])
 x=trace16[:,:6,0]@np.array([.19,.07,.09,.2,.12,.33])
 # A little inertia from shoulder to wrist, a little more at the fingertips.
 wrist=follow(y,1.55,2.9)*.963
 distal=follow(y,3.05,3.5)*.997
 side=follow(x,2.15,3.45)*.94
 return side,wrist,distal
side,wrist,distal=wrist_motion()
def matrix(n):
 # A single rotation and translation, preserving finger spacing exactly.
 angle=np.degrees(np.arcsin((wrist[n]-distal[n])/498.0))
 m=c.getRotationMatrix2D((373.,647.),angle,1.)
 m[0,2]+=side[n]
 m[1,2]+=wrist[n]
 return m
def shape():
 p=outline()
 return mask((H,W),[p])
def lookup(mat):
 # normal extension of the *outside*, clipped to stop contours before corners
 dist,lab=c.distanceTransformWithLabels(np.uint8(mat>.5),c.DIST_L2,5,labelType=c.DIST_LABEL_PIXEL)
 points=np.zeros((np.max(lab)+1,2),np.float32)
 y,x=np.where(mat<=.5)
 points[lab[y,x]]=np.stack([x,y],axis=-1)
 return points[lab],dist
class Hand:
 def __init__(self,ref):
  x,y=grid(H,W)
  self.x=x; self.y=y
  m=shape()
  self.m=m

  depth=c.distanceTransform(np.uint8(m>.5),c.DIST_L2,5)-c.distanceTransform(np.uint8(m<=.5),c.DIST_L2,5)
  softness=1+.8*s((x-790)/98)+1.1*s((y-926)/101)
  self.alpha=blur(s((depth+.75*softness)/ (1.5*softness)),.70)
  self.alpha=mixf(self.alpha,blur(self.alpha,2.0),s((x-791)/140)*.67+s((y-890)/158)*.62)
  # clean plate is sampled on the opposite side of the edge from the hand.
  safe=7.5+4*s((y-856)/102)+2*s((x-805)/97)
  outer,dist=lookup((depth>-safe).astype('f'))
  self.outer=outer
  self.distance=dist
  self.fill=s((depth+safe-2.5*s((600-x)/220))/4.7)
  self.mix=s((depth-1)/20)
  self.dx,self.dy=thumb_offset(x,y)
  self.color,self.sheen,self.glint=tone()
  self.fullxy=np.dstack((x,y))
  self.delta=np.dstack((self.dx,self.dy))
  self.outer_shift=c.remap(self.delta,outer,None,c.INTER_LINEAR)
  self.fix=np.s_[807:975,501:688]
  u=x[self.fix];v=y[self.fix]
  self.pinkfix=s((v-817)/24)*s((955-v)/19)*s((u-510)/20)*s((670-u)/40)
  edge=588.2+.17*(v-897)-.00065*(v-893)**2
  self.dress=s((edge-u+1.5)/3)
  self.trim=895.4-1.23*(u-550)

  self.area=np.s_[480:604,12:160]
  self.sildepth=depth

  # Continue the top edge of the brooch under the wrist. Work in body
  # coordinates, independent of hand animation and flame timing.
  self.brooch=np.s_[547:862,255:562]
  u=x[self.brooch];v=y[self.brooch]
  self.falloff=s((u-261)/58)*s((550-u)/59)*s((v-533)/31)*s((855-v)/99)
  d=blur(depth[self.brooch],5.5)
  self.wristmask=s((d+99)/7)*s((46-d)/10)*s((550-u)/15)*s((v-600)/16)*s((853-v)/18)
  offset=31*s((d+82)/96)*self.falloff
  self.ox=u-offset*(.25+.26*s((457-u)/72))
  self.oy=v+offset
  self.ref=ref.copy()
  self.edge=s((x-311)/149)
  self.reflections=np.zeros((H,W),'f')
  for rx,ry,dx0,dy0 in [(546,748,23,-4),(657,694,11,-19)]:
   self.reflections+=np.exp(-((x-rx)**2+(y-ry)**2)/180)
  self.reflections*=s((ref[:,:,2].astype('f')-ref[:,:,1]-28)/65)
 def apply(self,f,n,debug=False):
  z=float(phase[n])
  mat=matrix(n)
  light=float(energy[n])*(1+.045*sin(n*.2))
  # Only sample the current-frame light and sparks. The thumb's source outline
  # used to inherit the collar warp. Lock its shape to the clean drawing.
  raw=self.ref
  if 75<n<387:
   raw=f.copy()
   sub=np.s_[405:634,:465]
   corrected=c.remap(f,self.fullxy[sub]+self.delta[sub]*z,None,c.INTER_LINEAR)
   residual=c.subtract(corrected,self.ref[sub],dtype=c.CV_32F)
   valid=s((self.sildepth[sub]-4)/11)
   diff=blur(residual*valid[...,None],5.8)
   fixed=c.add(self.ref[sub],diff,dtype=c.CV_8U)
   raw[sub]=mix(fixed,f[sub],self.edge[sub])
   raw=mix(self.ref,raw,s((n-75)/21)*s((387-n)/25))
  layer=c.add(raw,self.color,dtype=c.CV_8U)
  if light>.001:
   shade=light*(self.sheen[...,None]*np.float32([5,9,-4])+
      (self.glint+self.reflections*.55)[...,None]*np.float32([57,49,19]))
   layer=c.add(layer,shade,dtype=c.CV_8U)
  fg=c.warpAffine(layer,mat,(W,H),flags=c.INTER_CUBIC)
  alpha=c.warpAffine(self.alpha,mat,(W,H),flags=c.INTER_LINEAR)
  back=c.remap(f,self.outer+z*self.outer_shift,None,c.INTER_LINEAR,borderMode=c.BORDER_REPLICATE)
  soft=blur(c.resize(back,(W//4,H//4),interpolation=c.INTER_AREA),2.25)
  soft=c.resize(soft,(W,H),interpolation=c.INTER_CUBIC)
  back=mix(blur(back,1.56),soft,self.mix)
  bg=c.remap(back,self.fullxy-self.delta*z,None,c.INTER_LINEAR,borderMode=c.BORDER_REPLICATE)
  fill=c.remap(self.fill,self.fullxy-self.delta*z,None,c.INTER_LINEAR)
  plate=mix(f,bg,fill)
  a=self.brooch
  jewelry=warp(plate,self.ox,self.oy)
  plate[a]=mix(plate[a],jewelry,self.wristmask)
  area=self.fix
  u=self.x[area];v=self.y[area]
  sky=warp(f,np.full_like(u,713),v)
  sky=blur(sky,9)
  sleeve=warp(f,np.full_like(u,515),np.maximum(v+25,935+v*0))
  sleeve=blur(sleeve,4)
  d=v-(self.trim-4.5*z+.26*(u-550)*z)
  satin=warp(f,np.full_like(u,502),np.minimum(v+8,888+v*0))
  satin=blur(satin,7)
  satin=mix(satin,np.broadcast_to([161,134,141],satin.shape),s((u-521)/77)*.55)
  cloth=mix(sleeve,satin,s((1.8-d)/3.5))
  cloth=mix(cloth,np.broadcast_to([88,44,74],cloth.shape),np.exp(-d*d/2.25)*.95)
  garment=mix(sky,cloth,self.dress)
  plate[area]=mix(plate[area],garment,self.pinkfix*blur(fill[area],3.6))
  # The thin piping under the thumbnail continues on the collar at a slight angle.
  area=self.area
  u=self.x[area];v=self.y[area]
  p=plate[area]
  q=u-(83.9+7.8*z+(.52+z*.13)*(v-570))
  trim=warp(f,np.full_like(u,173),np.maximum(v+49,np.full_like(v,580)))
  trim=blur(trim,5)
  shade=np.exp(-q*q/1.75)*.88+.6*np.exp(-(q-18.4)**2/1.35)
  trim=mix(trim,np.broadcast_to([97,67,79],trim.shape),shade)
  weight=s((v-(539-21*z))/10)*s((132-u+11*z)/18)*s((u-45)/21)*s((567-v-9*z)/5)
  plate[area]=mix(p,trim,weight)

  if debug:return plate,fg,alpha
  return mix(plate,fg,alpha)
def mixf(a,b,t):return a+(b-a)*t
