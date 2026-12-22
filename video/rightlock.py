"""Silver lock curling out from the cheek, in the right hair plate coordinates."""
import cv2 as cv
import numpy as np
from mattes import path, s, blur, mix


class RightLock:
 # The fold, the split end and the flyaway follow separate arcs. The two
 # narrow light trails crossing them in the PV belong to the butterflies.
 area=np.s_[:306,172:586]

 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.x=x-172
  self.y=y
  # Antialias the fine contours before resampling. Keep premultiplied
  # colour at the edge of each strand to avoid a dark fringe in motion.
  hi=np.zeros((y.shape[0]*4,x.shape[1]*4),'uint8')
  def surface():
   return np.zeros((*x.shape,4),'f')
  def paint(dst,points,color,opacity=1.,width=0):
   hi.fill(0)
   p=np.rint((points-[172,0])*4+1.5).astype('i4')
   if width:cv.polylines(hi,[p],False,255,round(width*4),cv.LINE_AA)
   else:cv.fillPoly(hi,[p],255,cv.LINE_AA)
   a=cv.resize(hi,(x.shape[1],x.shape[0]),interpolation=cv.INTER_AREA).astype('f')*(1/255)*opacity
   dst[:,:,:3]+=(np.float32(color)-dst[:,:,:3])*a[...,None]
   dst[:,:,3]+=(1-dst[:,:,3])*a

  # Positions measured after aligning the eyes and jaw at 1:35–1:38.
  # Keep the original hair at the root, including the bang in front.
  upper=path((214,63),(229,93,261,105,297,118.3),
             (300,119.4,302,119.4,305,118.1),
             (345,104,383,65,427,62),(472,57,503,71,483,105))
  lower=path((483,105),(462,141,393,162,396,207),
             (398,238,427,252,465,233),(419,260,368,235,371,195),
             (373,154,437,134,430,117),(425,104,396,99,365,104.5),
             (335,111,296,174,248,175),(215,176,193,151,178,127))
  silver=surface()
  paint(silver,np.vstack([upper,lower]),[247,227,240])
  # Cel shading on the inside of the twist, soft reflected light on
  # the outside. All these shades are clipped to the same silhouette.
  shade=surface()
  paint(shade,path((165,117),(198,93),(214,147,249,169,303,153),
                   (279,187),(188,187)),[202,170,202],.69)
  paint(shade,path((211,76),(235,70),(267,116),(258,112,236,119,199,100)),[185,146,159],.82)
  paint(shade,path((174,123),(215,170,237,173,264,177),(184,184)),[161,122,159],.63)
  paint(shade,path((257,175),(308,155,341,107,364,103),
                   (422,85,429,104,437,112),(373,159),(314,175)),[235,201,199],.84)
  paint(shade,path((355,99),(390,76,425,79,436,117),
                   (451,137),(472,160),(514,81),(478,36),(389,51)),[255,246,239],.61)
  paint(shade,path((411,71),(451,65,474,76,458,105),
                   (454,89,448,79,411,71)),[255,255,255],.83)
  paint(shade,path((367,155),(436,119),(475,87,479,78,473,62),
                   (544,122),(482,264),(333,279)),[238,217,209],.94)
  paint(shade,path((358,144),(402,141),(373,181,377,222,420,245),
                   (478,251),(342,258)),[207,171,183],.66)
  paint(shade,path((494,72),(492,130,409,150,398,198),
                   (413,145,474,125,469,76)),[254,241,233],.86)
  paint(shade,path((390,181),(407,149,444,136,470,110),
                   (448,145,418,153,390,181)),[255,247,239],.77)
  a=silver[:,:,3:4]
  pigment=silver[:,:,:3]
  pigment[:]=pigment*(1-shade[:,:,3:4])+shade[:,:,:3]*a
  # Violet bounce from the shoulder and blue skylight along the folded tip.
  shadow=s((y-85)/89)*(1-s((x-290)/54))*.41+s((y-110)/121)*s((x-355)/48)*.84
  pigment-=a*shadow[...,None]*np.float32([18,43,45])
  gleam=np.exp(-((x+1.55*y-553)/33)**2)*s((x-346)/66)
  pigment+=(a*np.float32([255,255,254])-pigment)*gleam[...,None]*.63
  ink=[95,55,94]
  paint(silver,upper,ink,.8-.38*s((x-263)/139),1.25)
  paint(silver,lower,ink,.83-.48*s((x-239)/142),1.25)
  paint(silver,path((202,104),(224,125,249,137,273,142),
                    (232,137,216,119,202,104)),[152,92,146],.85)
  paint(silver,path((403,68),(450,54,507,71,477,111)),[255,241,255],.68,1.)
  paint(silver,path((438,122),(457,117,477,92,476,76)),[156,112,145],.38,.75)
  paint(silver,path((219,77),(247,105,277,108,306,122),
                    (280,115,244,109,219,77)),[253,249,255],.92)
  # The strand separating from the inside of the bend tapers to a point.
  split=path((474,92),(445,140,350,115,339,180),
             (352,134,456,144,474,92))
  paint(silver,split,[128,94,145],.66,1.)
  paint(silver,split,[250,231,237])
  paint(silver,path((346,163),(377,125,438,143,470,101)),[255,255,255],.7,.75)
  # The root in front of the satin meets the live fringe below the
  # two crossing tips. Keep the upper edge behind the short bang.
  self.edge=lower[lower[:,0]<=248][::-1]
  self.cross=np.s_[85:194,154:231]
  self.cy,self.cx=np.mgrid[self.cross].astype('f')
  self.contact=np.s_[108:206,:115]
  self.cast=s((x[self.contact]-191)/18)*s((276-x[self.contact])/39)*s((y[self.contact]-112)/24)
  join=s((x-195)/13)*s((y-118+.56*(x-194))/19)
  silver*=np.maximum(s((x-211)/44),join)[...,None]
  self.silver=blur(silver,.64)
  fly=surface()
  arc=path((350,106),(391,78,442,19,489,24),
           (517,26,536,39,525,64),(530,42,504,32,486,32),
           (447,30,397,79,350,106))
  paint(fly,arc,[84,61,104],.58,1.)
  paint(fly,arc,[237,209,222])
  paint(fly,arc,[216,164,156],s((x-434)/97)*.68)
  paint(fly,path((428,48),(464,20,502,17,524,42)),[255,242,245],.65,.75)
  self.fly=blur(fly,.58)
  self.free=s((x-225)/143)
  self.turn=s((x-299)/138)
  self.end=self.turn*s((y-97)/132)
  self.loose=s((x-365)/106)

 def tuck(self,frame,source,root,z):
  # Preserve the live crossing and continue its ink onto the animated
  # lock. The two tips move independently of the shoulder and bow.
  y,x=self.cy,self.cx
  u=x-np.float32(root*.8)
  h=np.interp(u[0],*self.edge.T).astype('f')-15*z
  d=y-h
  # Track the dark lower contour on the unpainted plate. Fit only the
  # short segment between the crossing and the first curl.
  crop=self.cross
  g=source[crop][:,:,1].astype('f')
  score=g+.33*d*d
  best=np.min(score,axis=0)
  w=np.maximum(0,best+86-score)**2
  delta=(w*d).sum(0)/w.sum(0)
  # Average over neighbouring columns so the join also moves subpixel.
  def at(center):
   return np.average(delta,weights=s((5-abs(u[0]-center))/3))
  left,mid=at(191),at(202)
  slope=(mid-left)/11
  offset=left+slope*np.clip(u-191,-6,16)
  # Leave the original tip unwarped. Join the two contours exactly
  # before fading from the live root into the cel-shaded curl.
  bend=(left-6*slope)*np.clip((206-u)/21,0,1)**1.65
  dist=d-bend
  v=y+(offset-bend)*s((d+32)/21)
  live=cv.remap(source,x,v,cv.INTER_CUBIC)
  tip=12*s((188-u)/11)
  opacity=s((u-158)/11)*s((211-u)/8)*s((5+tip-dist)/4)
  patch=frame[crop]
  patch[:]=mix(patch,live,opacity)

 def apply(self,frame,n,root,z):
  # A travelling bend. The turn trails the cheek, and the loose ends
  # keep moving as the fold reverses. All harmonics close at frame 660.
  t=np.float32(n*2*np.pi/660)
  x,y=self.x,self.y
  w=self.free
  k=self.turn
  e=self.end
  angle=3*t+.94-.65*w-.52*k-.58*e
  sway=np.sin(angle)+.16*np.sin(5*t+.9-k)
  lift=np.cos(angle)+.13*np.sin(7*t-.65*w)
  dx=root*(1-w)*.8+k*(14*sway-5*z)+e*(11*np.sin(3*t-1.2))
  dy=-15*z+w*(21*lift-2)+e*9*np.sin(3*t-1.6)
  def sample(layer,u,v):
   return cv.remap(layer,np.float32(u),np.float32(v),cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
  lock=sample(self.silver,x-dx,y-dy)
  # Keep the very top of the free strand inside the plate without
  # clipping it at maximum lift.
  loose=self.loose
  v=dy+loose*(7*np.sin(3*t-1)+4*np.sin(5*t))
  v+=s((93-y)/65)*np.logaddexp(0,(-15-v)*.25)*4
  fly=sample(self.fly,x-dx-loose*6*np.cos(5*t),y-v)
  layer=lock+fly*(1-lock[:,:,3:4])
  patch=frame[self.area]
  color=layer[:,:,:3]
  alpha=np.clip(layer[:,:,3],0,1)
  # Only the loose lock casts a short shadow on the strap. Its
  # silhouette follows the same subpixel motion as the visible hair.
  shade=blur(alpha[103:201,:115],3.1)*self.cast
  under=patch[self.contact]
  under[:]=np.clip(under-shade[...,None]*np.float32([10,22,17])+.5,0,255).astype('uint8')
  patch[:]=np.clip(patch*(1-alpha[...,None])+color+.5,0,255).astype('uint8')
