"""Composite the costume and hair, then the live foreground, beneath the near palm."""
import cv2 as cv
import numpy as np
from whole17 import outline,phase,follow,matrix,mix,blur,s,ramp,warp
from mattes import path
from folded import FoldedArm,ShoulderStrap
from portrait20 import ShoulderLight
from uncovered import Garment
from brooch import Brooch
from textiles import Ruffle
from oversleeve import OuterSleeve
breath=follow(phase.astype('f'),.2,1.3).astype('f')

def blend(p,q,w):
 return p+(q-p)*w[...,None]

def window(x,y,x1,y1,x2,y2,k):
 return s((x-x1)/k)*s((y-y1)/k)*s((x2-x)/k)*s((y2-y)/k)

def spread(p,r):
 k=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))
 return cv.morphologyEx(p,cv.MORPH_CLOSE,k)

class Firelight:
 # Read the unmodified source once. These coordinates are relative to
 # the hand plate so the original foreground stays in screen space.
 area=np.s_[96:548,320:864]
 backdrop=np.s_[0:704,416:1040]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.window=s((x-366)/28)*s((y-96)/16)*s((856-x)/16)
  self.sky=s((x-494)/57)*s((365-y)/106)
  self.sparks=s((x-467)/42)*s((365-y)/57)
  self.ignition=s((x-482)/35)*s((614-x)/27)*s((y-290)/51)*s((483-y)/22)
  self.release=s((x-534)/54)*s((408-y)/70)
  self.fold=s((567-x)/40)*s((y-278)/43)
  self.lock=s((503-x)/29)*s((y-222)/50)
  self.flame=(x>488)&(x<643)&(y<442)&(y>202)
  self.small=cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))
  self.near=cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))
  # Stop the diffuse edge before the crop and let the sky keep its
  # original light as the butterfly flies into the shot.
  self.fade=self.window*s((548-y)/38)*(1-.47*self.sky)
  self.lower_left=s((y-374)/26)*s((x-451)/26)*s((566-x)/38)*s((512-y)/29)
  self.flare=cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23))
  # Exposed sky behind the lifted fingers, before sleeve compositing.
  v,u=np.mgrid[self.backdrop].astype('f')
  self.sky_weight=s(v/54)*s((704-v)/86)*s((u-425)/49)
  self.sky_weight*=s((u-430-.65*np.maximum(v-204,0))/53)
  self.sky_kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(11,11))

 def sky_floor(self,patch):
  # Exclude small stars and sparks from the broad illumination estimate.
  low=cv.resize(patch,None,fx=.25,fy=.25,interpolation=cv.INTER_AREA)
  return blur(cv.morphologyEx(low,cv.MORPH_OPEN,self.sky_kernel).astype('f'),2)

 def clear_sky(self,plate,n):
  # Frame zero is processed before the render workers start. Store only
  # its low-frequency colour so the flying sparks remain live.
  patch=plate[self.backdrop]
  if n==0:
   self.dark_sky=self.sky_floor(patch)
   self.floor=cv.resize(self.dark_sky,patch.shape[1::-1],interpolation=cv.INTER_LINEAR)
  burn=s((n-125)/17)*s((360-n)/19)
  if not burn:return
  lift=self.sky_floor(patch)-self.dark_sky
  # The source already contains a cyan wash. Isolate its green and
  # blue increase over the unlit sky, leaving the flame itself intact.
  strength=s((lift[:,:,1]-lift[:,:,2]-1)/7)*s((lift[:,:,0]-1)/8)
  strength*=s((51-self.dark_sky[:,:,1])/20)
  spill=cv.resize(lift*strength[...,None],patch.shape[1::-1],interpolation=cv.INTER_LINEAR)
  # Do not cut a dark moat around moving glints or the flame tip.
  spill=np.minimum(spill,np.maximum(patch-self.floor+2,0))
  b,g,_=cv.split(patch.astype('f'))
  protect=s((g-85)/72)*s((b-138)/77)
  amount=self.sky_weight*burn*(1-protect)
  patch[:]=cv.subtract(patch,spill*amount[...,None],dtype=cv.CV_8U)

 def matte(self,src,n):
  b,g,r=cv.split(src.astype('f'))
  cyan=g-r
  burn=s((n-140)/7)*s((335-n)/7)
  # Identify the connected light in the flight path. The pale folds of
  # the old costume and the fingers below the flame are separate islands.
  edge=10*self.fold
  wing=s((b-214-edge)/(26-edge*.6))*s((g-140)/46)*s((cyan-20)/23)
  fire=s((b-230)/23)*s((g-175)/40)*s((cyan-41)/53)
  white=s((b-244)/10)*s((g-218)/19)*s((cyan-4)/13)
  hot=s((b-245)/9)*s((g-233)/10)*burn
  seed=np.maximum.reduce([wing+(fire-wing)*burn,white,hot])
  count,labels=cv.connectedComponents(np.uint8(seed>.66))
  keep=np.zeros(count,'f')
  keep[labels[self.flame]]=1
  keep[0]=0
  support=blur(cv.dilate(keep[labels],self.near),1.5)
  # Restore only the bright perimeter of those connected shapes. Fill
  # white-hot centres even where saturation has erased the blue hue.
  body=s((b-216-9*burn-edge*(1-burn))/26)*s((g-135-31*burn)/49)*s((cyan-20)/34)
  pearl=s((b-236)/17)*s((g-208)/26)*s((cyan+3)/14)
  body=np.maximum.reduce([body,pearl,seed])*support
  # Keep the old silver strand out at the left edge of open wings.
  body*=1-self.lock*(1-burn)*s((50-cyan)/22)
  # The translucent ignition front precedes the saturated flame.
  onset=s((n-140)/4)*s((149-n)/4)
  if onset:
   base=s((b-200)/39)*s((g-145)/57)*s((cyan-19)/31)
   base=blur(cv.morphologyEx(base,cv.MORPH_CLOSE,self.flare),2.2)
   body=np.maximum(body,self.ignition*base*onset)
  # Wing tips, separate sparks and the two fine trails over the sky.
  glint=s((b-186)/56)*s((g-112)/71)*s((cyan-22)/39)
  detail=s((g-blur(g,6)-5)/19)*glint
  violet=s((b-216)/33)*s((g-122)/51)*s((b-r-20)/36)
  upper=np.maximum.reduce([detail,seed,glint*self.sky,violet*self.sky])
  core=np.maximum(body,upper*self.sparks)
  core*=1-s((n-329)/6)*(1-self.release)
  core=cv.morphologyEx(core,cv.MORPH_CLOSE,self.small)
  return blur(core,.78)*self.window*s(min(n-46,383-n)/12)

 def glow(self,back,src,alpha,n):
  # Scatter only the light emitted by the current wings and fire.
  # Work below the sharp foreground so its antialiased edges stay intact.
  fade=s(min(n-73,353-n)/13)
  if not fade:return back
  power=alpha*(.38+.62*s((src[:,:,1].astype('f')-117)/113))
  half=cv.resize(np.float32(power),None,fx=.5,fy=.5,interpolation=cv.INTER_AREA)
  burn=s((n-138)/16)*s((337-n)/14)
  # A narrow rim plus a fainter falloff. The larger flame needs less
  # gain per pixel than a folded wing.
  spill=blur(half,2.4)*.62+blur(half,7.4)*.38
  light=cv.resize(spill,alpha.shape[::-1],interpolation=cv.INTER_LINEAR)
  light*=self.fade*(1.18-.21*burn)*fade
  return mix(back,np.float32([255,243,132]),np.minimum(light,1))

 def apply(self,plate,source,n):
  if 46<n<383:
   src=source[self.area]
   alpha=self.matte(src,n)
   # The first translucent frames still contain a line from the old
   # neckline. Restore colour only within the existing flame matte.
   onset=s((n-140)/4)*s((149-n)/3)
   if onset:
    src=mix(src,np.maximum(src,np.uint8([248,212,124])),onset)
    # The old collar makes a thin spur in the first translucent
    # frames. Remove it before it can emit a second line of light.
    local=self.lower_left*onset
    opened=cv.morphologyEx(alpha,cv.MORPH_OPEN,self.near)
    alpha+=(blur(opened,2.6)-alpha)*local
    src=mix(src,blur(src,4.2),local)
   back=self.glow(plate[self.area],src,alpha,n)
   plate[self.area]=mix(back,src,alpha)


class Satin:
 roi=np.s_[300:720,80:680]
 satin=np.s_[492:778,32:371]
 strap=np.s_[410:620,:160]
 def __init__(self):
  self.light=Firelight()
  self.outer_sleeve=OuterSleeve()
  self.shoulder_light=ShoulderLight()
  self.folded=FoldedArm()
  self.far_strap=ShoulderStrap()
  self.garment=Garment()
  self.brooch=Brooch()
  self.ruffle=Ruffle()
  self.y,self.x=np.mgrid[110:530,-120:480].astype('f')
  self.v,self.u=np.mgrid[132:418,32:371].astype('f')
  top=outline()
  self.top=top[:np.where(top[:,0]>711)[0][0]]
  # Screen x, and y relative to 1800. Match the tangents of the trim
  # emerging behind the silver lock and the two lines above the bow.
  self.sy,self.sx=np.mgrid[50:260,400:560].astype('f')
  self.outer=path((390,103.7),(396,106,401,111,407,118),
                  (420,132,432,139,445,152),(460,167,474.3,193,483.5,210),
                  (493.5,228.5,504,247,517.2,265))
  self.inner=path((390,84),(399,85,406,94,412,101),
                  (426,115.8,438,122,452,137),(471,157.35,486,184,500,210),
                  (509.9,228.4,521,247,535.4,265))

 def shoulder(self,plate,z,strand):
  # Move both edges with the shoulder, independent of the hand's lag.
  # Blend into the slightly faster motion of the chest below the thumb.
  y=self.sy+22.8*z
  x=self.sx+z*(8.45-7.05*s((y-162)/122))
  left=x-ramp(y,self.outer[:,1],self.outer[:,0])
  right=x-ramp(y,self.inner[:,1],self.inner[:,0])
  weight=s((self.sx-400)/7)*s((x-404)/12)*s((y-80)/16)*s((256-y)/24)
  weight*=s((left+31)/15)*s((36-right)/16)
  # Remove the old crossing and the duplicated strokes on either side.
  skin=blend(np.float32([212,178,208]),np.float32([214,189,211]),s((left+5)/17))
  skin=blend(skin,np.float32([226,200,232]),s((y-143)/22)*s((5-left)/12))
  skin=blend(skin,np.float32([254,251,248]),s((y-152+.52*left)/35))
  silk=blend(np.float32([241,218,221]),np.float32([252,249,246]),s((y-110)/73))
  sheen=np.exp(-.5*((left+right-5)/8)**2)*s((x-411)/22)*s((190-y)/45)
  silk=blend(silk,np.float32([255,249,255]),.29*sheen)
  # The rolled satin edges stay inside the moving shoulder strap.
  turn=s((y-94)/17)*s((223-y)/24)
  silk-=np.exp(-.5*((left-2.4)/1.65)**2)[...,None]*turn[...,None]*np.float32([8,16,10])
  silk+=np.exp(-.5*((right+3.5)/1.36)**2)[...,None]*turn[...,None]*np.float32([7,14,13])
  patch=blend(skin,silk,s((left+1)/2)*s((1-right)/2))
  light=s((y-120)/62)
  width=1.0-.16*light
  stroke=(.92-.15*light)*np.exp(-.5*(left/width)**2)
  stroke+=(.91-.36*light)*np.exp(-.5*(right/width)**2)
  patch=blend(patch,np.float32([109,69,97]),stroke)
  # The hair plate starts at y=1735. Composite its moving alpha before
  # the original foreground hand matte is laid over the entire strap.
  hair=strand[115:325,400:560]
  under=patch[:,:hair.shape[1]]
  under[:]=blend(under,hair[:,:,:3],hair[:,:,3].astype('f')/255)
  plate[self.strap]=mix(plate[self.strap],patch,weight)

 def dress(self,plate,z):
  # Chest coordinates are relative to (400,1800) on the final screen.
  p=plate[self.satin].astype('f')
  u=self.u; v=self.v
  # Keep the source underarm crease and its shadow down to the first
  # white ruffle. They already move together on this plate.
  # Fade the small pink notch and broken streaks in the light field above
  # the brooch. Guard the blue trim and the silver band separately.
  x=u+2.05*z; y=v+21.3*z
  distance=y-(302.-2.5*z+(.865-.08*z)*(x-290))
  short=s((x-270)/15)*s((335-x)/8)*s((19-abs(distance))/11)
  color=s((p[:,:,2]-p[:,:,0]+35)/31)
  short*=color*s((338.4-y)/4.8)
  new=blur(warp(p,u-32-45,v-132-1),3)
  p=blend(p,new,short)
  stripe=ramp(v+30*z,[175,195,220,245,275,300,325,350],[85,95,106,121,143,165,191,219])-7*z
  # Recover a smooth transition between the white and lavender highlights.
  # The plate follows the live illumination, even through the explosion.
  area=window(u,v,124,156,368,320,31)*s((u-stripe-6)/23)
  area*=s((318-u)/23)+s((u-295)/23)*s((300-y)/29)
  area*=s((p[:,:,1]-206)/21)
  soft=blur(spread(p,5),9)
  soft=np.maximum(soft,p-2)
  p=blend(p,soft,area)
  patch=window(u,v,176,160,294,263,28)
  gradient=blend(blur(warp(p,u-32-31,v-132+3),4),blur(warp(p,u-32+45,v-132+4),4),s((u-170)/116))
  p=blend(p,gradient,patch*s((u-stripe-37)/7))
  # Retain the narrow band, clearing the orphaned diagonal inside it.
  a=v+30.5*z
  right=ramp(a,[285,300,310,320,330,340,351],[151.0,165,175,185.6,196.4,208.1,220.1])-6.7*z
  inner=window(u-right,a,-19,307,-1,350,6)
  p=blend(p,blur(spread(p,3),2.3),inner*.90)
  plate[self.satin]=np.clip(np.rint(p),0,255).astype('uint8')

 def apply(self,plate,n,strand,right,source):
  z=breath[n]
  self.light.clear_sky(plate,n)
  self.dress(plate,z)
  self.ruffle.apply(plate,z)
  self.garment.apply(plate,z)
  self.shoulder(plate,z,strand)
  self.brooch.apply(plate,z)
  back=plate[self.roi].astype('f')
  # Clear the old strand and its baked-in lines below the choker.
  neck=np.s_[55:231,137:354]
  q=back[neck]
  x=self.x[neck]+200+4.5*z
  y=self.y[neck]-170+18.7*z
  edge=ramp(y,[0,30,55,71,85,93,105,111,126,148],[308,315,323,329,337,349,380,405,411,420])
  curved=window(x,y,243,22,387,171,19)*s((edge-x-4)/12)
  curved*=s((x-297+.59*(y-44))/17)
  curved=np.maximum(curved,window(x,y,246,79,314,116,10))
  # The restored shoulder covers the old lower edge of the strand.
  # Keep the rolling edge of the lining out of the neck clean-up.
  curved*=s((359-x)/24)
  curved=np.maximum(curved,window(x,y,276,13,308,87,12)*s((x-291+.62*(y-50))/8))
  clean=blur(spread(q,5),5.25)
  q[:]=blend(q,clean,curved)
  plate[self.roi]=back
  self.shoulder_light.apply(plate,n,z)
  # Finish the jaw shadow first so it cannot erase the inner bow edge.
  self.far_strap.apply(plate,phase[n],n,right.ribbon_mask(n))
  # The near edge of the ruffle occludes the drifting ribbon end.
  self.outer_sleeve.apply(plate,z,breath[n-4],breath[n-9])
  right.curl(plate[115:695,182:832],n)
  self.folded.apply(plate,z)
  self.light.apply(plate,source,n)
  # Only the near palm outline receives this soft reflection.
  if 81<=n<380:
   b,g,r=cv.split(plate[self.roi].astype('f'))
   t=s((n-81)/17)*s((380-n)/24)
   return blur(s((g-r+5)/89),15.5)*t*s((462-self.y)/114)
  return 0.

 def finish(self,result,n,cyan):
  # Keep the original fine ink line around the moving near palm.
  roi=self.roi
  affine=matrix(n)
  path=self.top@affine[:,:2].T+affine[:,2]-[200,190]
  level=np.interp(self.x[0],path[:,0],path[:,1]).astype('f')
  d=self.y-level[None,:]
  strength=.86*s((self.x-275)/66)*s((467-self.x)/36)*np.exp(-.5*((d-.26)/.92)**2)
  ink=np.float32([96,45,142])+np.asarray(cyan)[...,None]*np.float32([61,31,-49])
  z=result[roi]
  result[roi]=mix(z,np.minimum(z,ink),strength)
  return result
