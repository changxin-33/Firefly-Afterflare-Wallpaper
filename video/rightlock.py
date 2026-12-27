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
  # Let the short fringe shade the root. Cool light catches the arch,
  # while the returning lock turns away from the light above the face.
  arch=s((x-295)/116)
  back=s((x-364)/38)*s((y-105+.56*(x-440))/32)
  base=np.float32([246,228,237])+arch[...,None]*np.float32([7,9,2])
  base-=s((x-423)/69)[...,None]*np.float32([30,43,50])
  base-=back[...,None]*np.float32([20,36,47])
  paint(silver,np.vstack([upper,lower]),base)
  shade=surface()
  # Cool underside, with a little rose light reflected from the cheek.
  paint(shade,path((169,108),(226,88),(232,138,275,159,328,124),
                   (270,192),(185,179)),[190,160,167],.87)
  paint(shade,path((181,103),(201,91),(221,166,261,175,302,150),
                   (255,193),(177,166)),[137,105,109],.79)
  paint(shade,path((214,77),(233,66),(267,111,277,112,299,119),
                   (270,117,237,119,218,99)),[155,122,131],.94)
  paint(shade,path((213,104),(235,125,257,126,277,128),
                   (270,126,238,111,231,97)),[186,159,169],.63)
  paint(shade,path((231,145),(255,169,289,157,327,129),
                   (293,155,265,179,231,145)),[248,215,219],.61)
  # Taper the shadow up the inner edge as the fibres fan out.
  paint(shade,path((269,175),(314,151,346,104,374,99),
                   (398,95,420,104,429,119),(387,153),(312,178)),[185,150,160],.87)
  paint(shade,path((361,103),(402,70,436,97,434,122),
                   (405,108,382,99,361,103)),[209,184,189],.83)
  paint(shade,path((401,91),(423,88,443,100,442,117),
                   (431,107,422,99,401,91)),[213,186,187],.64)
  # The turnover has a silver ridge above a steel-blue shaded plane.
  paint(shade,path((354,167),(429,121),(469,106,478,79,460,53),
                   (521,67),(516,180),(460,271),(343,258)),[189,150,138],.79)
  paint(shade,path((442,129),(485,95,483,80,471,65),
                   (510,82),(494,119),(440,156)),[162,127,122],.8)
  paint(shade,path((361,162),(405,155),(369,188,385,242,430,247),
                   (346,262)),[147,102,105],.91)
  paint(shade,path((389,181),(401,141,478,130,476,84),
                   (490,125,416,141,389,181)),[240,212,199],.87)
  paint(shade,path((412,243),(377,223,389,181,424,157),
                   (399,189,388,211,412,243)),[235,211,205],.72)
  a=silver[:,:,3:4]
  pigment=silver[:,:,:3]
  pigment[:]=pigment*(1-shade[:,:,3:4])+shade[:,:,:3]*a
  shade_depth=s((y-133)/101)*s((x-341)/41)
  pigment-=a*shade_depth[...,None]*np.float32([28,38,31])
  # Blue-violet occlusion under the crossing bang, fading before the arch.
  root=s((277-x)/57)*s((y-101)/42)
  pigment-=a*root[...,None]*np.float32([14,26,27])
  # Continue the warmer half-tone of the live fringe through the join.
  reflected=s((249-x+.36*(y-158))/49)*s((y-111)/31)
  pigment+=(a*np.float32([190,144,176])-pigment)*reflected[...,None]*.91
  # Narrow skylight on the crest and a broken reflection along the grain.
  gleam=np.exp(-((x+1.32*y-525)/32)**2)*s((x-314)/85)*s((130-y)/35)
  pigment+=(a*np.float32([255,254,254])-pigment)*gleam[...,None]*.77
  ink=[62,30,55]
  paint(silver,upper,ink,.84-.33*s((x-271)/119),1.45)
  tip=s((y-217)/12)*s((x-414)/50)
  paint(silver,lower,ink,(.88-.19*s((x-256)/134))*(1-tip),1.51)
  def streak(dst,*args):
   # Keep every reflection within the moving strand, including the tip.
   tint=surface()
   paint(tint,*args)
   dst[:,:,:3]+=tint[:,:,:3]*dst[:,:,3:4]-dst[:,:,:3]*tint[:,:,3:4]
  streak(silver,path((213,135),(229,162,253,168,268,164),
                     (248,172,221,154,213,135)),[106,80,100],.66)
  streak(silver,path((207,111),(233,133,257,140,282,141),
                    (251,140,226,131,207,111)),[116,87,107],.69)
  streak(silver,path((223,128),(248,149,264,151,282,150),
                    (256,155,241,145,223,128)),[243,224,235],.43)
  streak(silver,path((219,77),(247,105,277,108,306,122),
                    (280,115,244,109,219,77)),[253,249,255],.92)
  streak(silver,path((309,128),(348,100,379,69,420,69),
                    (388,70,356,100,309,128)),[255,254,255],.89)
  streak(silver,path((393,68),(438,54,482,70,486,85)),[255,247,255],.78,1.1)
  streak(silver,path((413,73),(445,63,467,76,461,99),
                    (458,81,446,72,413,73)),[255,253,255],.97)
  streak(silver,path((438,122),(457,117,477,92,476,76)),[126,82,103],.65,.95)
  streak(silver,path((398,187),(410,156,445,149,466,127),
                    (449,149,415,158,398,187)),[251,232,217],.85)
  streak(silver,path((405,241),(425,246,444,241,454,238)),[217,188,207],.54,.9)
  streak(silver,path((384,189),(381,225,401,246,433,243),
                    (410,244,385,231,384,189)),[247,222,226],.78)

  # The strand separating from the inside of the bend tapers to a point.
  split=path((474,92),(445,140,350,115,339,180),
             (352,134,456,144,474,92))
  paint(silver,split,[64,35,67],.82,1.15)
  split_light=s((x-334)/50)*s((482-x)/64)
  paint(silver,split,np.float32([174,133,143])+split_light[...,None]*np.float32([64,79,73]))
  streak(silver,path((345,165),(368,126,442,142,470,101)),[255,247,249],.82,1.)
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
  paint(fly,arc,[53,32,61],.8,1.15)
  tip=s((x-474)/58)
  paint(fly,arc,np.float32([213,189,195])-tip[...,None]*np.float32([72,91,99]))
  streak(fly,path((432,50),(460,23,504,15,524,42)),[255,244,251],.9,1.35)
  streak(fly,path((502,34),(524,37,532,53,525,64)),[236,223,249],.86,1.)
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
