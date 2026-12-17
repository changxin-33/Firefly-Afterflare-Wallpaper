"""Retouch the moving thorax on the separated video plate before the near
palm is composited. The original flame and sparks share that same plate."""
import cv2 as cv
import numpy as np
from whole17 import outline,phase,follow,matrix,mix,blur,s,ramp,warp
breath=follow(phase.astype('f'),.2,1.3).astype('f')

def blend(p,q,w):
 return p+(q-p)*w[...,None]

def window(x,y,x1,y1,x2,y2,k):
 return s((x-x1)/k)*s((y-y1)/k)*s((x2-x)/k)*s((y2-y)/k)

def spread(p,r):
 k=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))
 return cv.morphologyEx(p,cv.MORPH_CLOSE,k)

class Satin:
 roi=np.s_[300:720,80:680]
 satin=np.s_[492:778,32:371]
 def __init__(self):
  self.y,self.x=np.mgrid[110:530,-120:480].astype('f')
  self.v,self.u=np.mgrid[132:418,32:371].astype('f')
  top=outline()
  self.top=top[:np.where(top[:,0]>711)[0][0]]

 def dress(self,plate,z):
  # Chest coordinates are relative to (400,1800) on the final screen.
  p=plate[self.satin].astype('f')
  u=self.u; v=self.v
  x=u+7.75*z
  y=v+30.7*z
  # Keep the edge of the little folded ribbon in front of the chest.
  line=ramp(y,[269,285,300,311,320,335,355,380,398],[81,87,94,99,105,119,136,158,177])
  edge=ramp(y,[325,360,370,375,380,385,390,395,405],[202,198,194,188,184,180,177,174,172])
  below=s((edge-x-.2)/2.7)
  # Follow the colour gradient under the original long diagonal mark.
  # Protect the narrow ink line of the bow at the very end.
  fabric=warp(p,u-32+16*s((v-290)/80),v-132-27)
  fabric=blur(fabric,4.2)
  light=np.float32([254,252,250])
  fabric=light+(np.maximum(fabric,light-5)-light)*.44
  m=s((y-268)/17)*s((404-y)/8)*s((x-line+18)/11)*s((line+49-x)/18)*below
  p=blend(p,fabric,m)
  # Reconnect the bow edge left by the diagonal, with a smooth taper
  # toward the original lower fold. Limit the join to the two short ends.
  contour=ramp(y,[378,383,388,392,396,400,403,407,410,414],[186,181.1,177.8,175.6,173.8,172.7,172.4,172.6,173.2,174.4])
  dx=x-contour-.58*z
  side=window(dx,y,-8,380,7,413,6)
  side*=s((y-380)/9)*s((413-y)/7)
  satin=blend(np.float32([254,252,250]),np.float32([253,248,253]),s((dx+1)/3))
  satin=blend(satin,np.float32([91,61,79]),(.71-.18*s((y-388)/20))*np.exp(-.5*(dx/.81)**2))
  p=blend(p,satin,side)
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
  # Rejoin the two narrow silver edges where the thumb passes over them.
  # Do this below the thumb matte so it cannot affect the fingertip.
  a=v+20.3*z
  mid=ramp(a,[154,170,186,198,214,230,247],[55,63,71.6,77.5,85.5,94.6,105.0])
  mid-=z*ramp(a,[152,180,195,211,230,247],[9.0,8.6,7.9,6.1,4.3,2.2])
  d=u-mid
  d2=d-18.2+.065*(a-197)
  wt=window(d,a,-13,169,32,232,10)*s((230-a)/15)
  ribbon=blur(warp(p,u-32+47-d,v-132+11),3.)
  ribbon=np.maximum(ribbon,np.float32([250,248,244]))
  ribbon=blend(ribbon,np.float32([251,249,246]),.39*s((d+1)/4)*s((20-d)/3))
  ink=np.float32([112,83,94])
  ribbon=blend(ribbon,ink,.77*np.exp(-.5*(d/.85)**2)+.55*np.exp(-.5*(d2/.82)**2))
  p=blend(p,ribbon,wt)
  plate[self.satin]=np.clip(np.rint(p),0,255).astype('uint8')

 def apply(self,plate,n):
  z=breath[n]
  self.dress(plate,z)
  p=plate[self.roi].astype('f')
  back=p.copy()
  # The thin branched strokes below the choker lie between the neck
  # and a pale blue lock of hair. Keep the lock's outside rim crisp.
  neck=np.s_[55:231,137:354]
  q=back[neck]
  x=self.x[neck]+200+4.5*z
  y=self.y[neck]-170+18.7*z
  edge=ramp(y,[0,30,55,71,85,93,105,111,126,148],[308,315,323,329,337,349,380,405,411,420])
  curved=window(x,y,243,22,387,171,19)*s((edge-x-4)/12)
  curved*=s((x-297+.59*(y-44))/17)
  curved=np.maximum(curved,window(x,y,246,79,314,116,10))
  # The contour of the strand moves above a second, detached trace.
  hair=window(x,y,342,104,429,140,9)*s((y-106)/7)
  curved=np.maximum(curved,hair)
  curved=np.maximum(curved,window(x,y,276,13,308,87,12)*s((x-291+.62*(y-50))/8))
  clean=blur(spread(q,5),5.25)
  q[:]=blend(q,clean,curved)
  q[:]=blend(q,blur(spread(q,4),3.3),hair)
  # The shoulder travels less than the breastbone. Retain one tapering
  # sweep between the braid and the upper sleeve, with no doubled v.
  cuff=np.s_[96:295,356:600]
  q=back[cuff]
  x=self.x[cuff]+200+1.8*z
  y=self.y[cuff]-170+15.55*z
  soft=blur(spread(q,5),6.3)
  seam=ramp(y,[70,80,89,95,100,105,110,120,130,144,154,169,180,193,207,220],
              [499,511,522,529,534.8,539,541.9,546.2,549.5,552.6,555.2,559.6,564,570.5,580.6,593])
  d=x-seam
  # Sample on both sides of the edge. Do not flatten the moving highlights.
  L=warp(soft,x-(436+1.8*z)-16,y-(36+15.55*z))
  R=warp(soft,x-(436+1.8*z)+18,y-(36+15.55*z))
  base=blend(L,R,s((d+1.5)/3.6))
  base=blend(soft,base,s((24-abs(d))/18))
  edge=s((y-89)/16)*s((224-y)/27)
  fade=s((d+25)/15)*s((654-x)/31)*edge
  fade*=s((y-104+.63*(x-589))/39)+s((104-.63*(x-589)-y+39)/39)*s((585-x)/13)
  fold=window(x,y,559,132,677,224,23)*s((y-147+.36*(x-605))/14)
  patch=np.maximum(fade,fold)
  # Stop at the outline of the far ruffle.
  patch*=s((663-x)/15)
  # Retain a single broad fold on the sleeve under the ribbon.
  crease=y-(171.3-.38*(x-621)+.0044*(x-621)**2)
  taper=s((x-575)/30)*s((667-x)/31)
  base*=1-(np.exp(-.5*(crease/1.22)**2)*taper)[:,:,None]*np.float32([.09,.17,.18])
  base*=1-(np.exp(-.5*(d/.93)**2)*(.37+.35*s((147-y)/42)))[:,:,None]*np.float32([.58,.9,.83])
  q[:]=blend(q,base,patch)
  # Fade the abrupt square end of the hair into one tapered strand.
  dist=x-(589.95+.265*(y-96)-.0052*(y-96)**2-.000103*(y-96)**3)
  tip=window(x,y,564,89,609,163,16)*s((y-94)/12)
  center=blur(spread(q,4),4.3)
  mask=s((y-93)/16)*s((151-y)/30)
  center*=1-(np.exp(-.5*(dist/.91)**2)*mask)[:,:,None]*np.float32([.21,.40,.39])
  q[:]=blend(q,center,tip)
  # Preserve the fan of the sleeve with a single continuous arc.
  blend_edge=s((x-612)/18)*s((678-x)/10)*s((y-149)/11)*s((200-y)/12)
  hue=blur(spread(q,4),4.5)
  hue*=1-(np.exp(-.5*(crease/.99)**2)*s((682-x)/29))[:,:,None]*np.float32([.14,.25,.26])
  q[:]=blend(q,hue,blend_edge)
  # Soften the short diagonal shadow on the skin before it meets the palm.
  shadow=s((37-abs(x-(501+.29*(y-154))))/19)*s((y-101)/43)*s((220-y)/24)*s((-d-22)/12)
  q[:]=blend(q,blur(q,10),shadow*.91)
  cyan=0.
  out=back

  if 81<=n<380:
   b,g,r=cv.split(p)
   t=s((n-81)/17)*s((380-n)/24)
   # Compute a broad, smooth light field and a compact opaque core
   # separately. The wider halo should never bring old ink back.
   halo=blur(s((g-r+5)/89),15.5)*t
   white=s((g-204)/28)*s((b-214)/23)*s((g-r+4)/23)
   blue=s((g-r-92)/56)*s((b-204)/38)*s((g-154)/54)
   core=np.maximum(white,blue)
   center=s((self.x-210)/59)*s((321-self.y)/44)
   local=s((n-144)/12)*s((310-n)/9)
   # Isolate the white centre with an envelope that opens back up
   # when the butterflies emerge. Preserve the tiny bright sparks.
   gate=(1-local)+local*center
   lum=core*gate
   sealed=cv.morphologyEx(lum,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(15,15)))
   lum=lum+(sealed-lum)*local
   # Exclude light-toned dress and neck from the flame matte.
   gateX=s((self.x-172)/65)*s((328-self.y)/39)
   luminous=blur(lum,1.1)*t*gateX
   cyan=halo
   spot=local*center*s((self.y-140)/26)*s((465-self.x)/31)*s((g-201)/24)*s((b-209)/23)
   washed=cv.morphologyEx(p,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9)))
   p+=(washed-p)*spot[:,:,None]*.78
   out=back+(p-back)*luminous[:,:,None]
   # A soft volume inside the source fire. Fill only between bright
   # opposing rims. Leave the edge, sparks and butterfly silhouettes intact.
   onset=s((n-141)/7)*s((176-n)/9)
   release=s((n-299)/6)*s((335-n)/8)
   if onset+release>0:
    X,Y=self.x,self.y
    reach=s((X-204)/56)*s((448-X)/35)*s((320-Y)/29)*s((Y-140)/30)
    rim=np.maximum(blue,white*s((g-r-8)/37))
    rim*=reach*s((b-203)/36)
    small=cv.resize(rim,(150,105),interpolation=cv.INTER_AREA)
    # Surrounding flame on both sides supplies scattered light inside.
    box=cv.copyMakeBorder(small,18,18,18,18,cv.BORDER_CONSTANT)
    filled=cv.morphologyEx(box,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(33,33)))[18:-18,18:-18]
    body=cv.resize(blur(filled,1.18),(600,420),interpolation=cv.INTER_CUBIC)
    haze=cv.resize(blur(filled,5.2),(600,420),interpolation=cv.INTER_CUBIC)
    inward=s((body-.09)/.64)*s((haze-.15)/.39)
    light=s((Y-163)/98)
    veil=(onset+release)*reach*(.94*inward+.065*haze)
    veil*=1-.92*s((g-r-35)/65)
    tint=np.float32([255,224,113])+light[:,:,None]*np.float32([0,24,74])
    bloom=out+(tint-out)*veil[:,:,None]
    out=bloom

  plate[self.roi]=np.clip(np.rint(out),0,255).astype('uint8')
  return cyan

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
