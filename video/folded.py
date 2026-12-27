"""Left shoulder and the arm folded across the chest, in hand plate coordinates."""
import cv2 as cv
import numpy as np
from mattes import path,blur,s
from textiles import far_lining,shoulder_knot,far_sleeve


def drawing(x,y):
 # Supersample the outlines once. Colours stay premultiplied when the
 # layers move so a subpixel edge never picks up the black background.
 origin=np.float32([x[0,0],y[0,0]])
 hi=np.zeros((4*len(y),4*x.shape[1]),'uint8')
 layer=np.zeros((*x.shape,4),'f')

 def mask(p):
  hi.fill(0)
  cv.fillPoly(hi,[np.rint((p-origin)*4+1.5).astype('i4')],255,cv.LINE_AA)
  return cv.resize(hi,(x.shape[1],x.shape[0]),interpolation=cv.INTER_AREA).astype('f')/255

 def paint(a,bgr):
  layer[:,:,:3]+=(np.float32(bgr)-layer[:,:,:3])*a[...,None]
  layer[:,:,3]+=(1-layer[:,:,3])*a

 def line(p,bgr,width,strength,taper=False):
  d=np.gradient(p,axis=0)
  norm=np.stack([-d[:,1],d[:,0]],axis=1)
  norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),.001)
  if taper:
   norm*=np.sin(np.linspace(0,np.pi,len(p)))[:,None]**.6
  side=norm*width*.5
  paint(blur(mask(np.vstack([p+side,(p-side)[::-1]])),.30)*strength,bgr)

 def spot(x0,y0,rx,ry,angle=0):
  c=np.cos(np.deg2rad(angle));d=np.sin(np.deg2rad(angle))
  u=(x-x0)*c+(y-y0)*d
  v=(y-y0)*c-(x-x0)*d
  return np.exp(-.5*((u/rx)**2+(v/ry)**2))

 return layer,mask,paint,line,spot


def lining_edge():
 # The upper sleeve and the fabric exposed by the hand share this edge.
 return (path((419,537),(438,493,444,462,451,425),(460,376,473,308,421,235)),
         path((427,537),(447,489,452,458,459,421),(468,373,480,312,435,249)))


def shoulder_rim():
 # Both the exposed shoulder and the turned facing meet on this arc.
 return (path((465,252),(521,291,586,311,586,365)),
         path((586,365),(586,441,459,470,426,520)))


def shoulder_cut(x,y):
 # Place the facing farther out on the shoulder, with both ends still
 # tucked beneath the hair and the palm. The rolled edge, its shadow
 # and the two sets of folds use the same coordinates at rest.
 neck,_=lining_edge()
 row=y[:,:1]
 edge=np.interp(row,neck[::-1,1],neck[::-1,0]).astype('f')
 # Roll the opening off the shoulder in one arc. It turns back towards
 # the seam behind the palm without pulling the free strap along.
 upper,lower=shoulder_rim()
 rim=np.vstack([upper,lower[1:]])
 opening=np.interp(row,rim[:,1],rim[:,0]).astype('f')
 offset=np.where(row<252,82*s((row-202)/115),
                 np.maximum(opening-edge,0)*s((520-row)/10))
 opening=edge+offset
 inside=s((x-369)/(opening-376))
 outside=s((opening+131-x)/126)
 return x-offset*inside*outside


def open_shoulder(layer,x,y,cut=None):
 # The narrow rolled edge compresses along both axes as the cuff
 # recedes. Integrate the source footprint to retain the thin ink.
 u=(shoulder_cut(x,y) if cut is None else cut)-x[0,0]
 v=y-y[0,0]
 uy,ux=np.gradient(u)
 result=cv.remap(layer,u,v,cv.INTER_CUBIC)
 rows=np.flatnonzero(np.any(ux>1.1,axis=1))
 if len(rows):
  r=slice(rows[0],rows[-1]+1)
  avg=np.zeros_like(result[r])
  for dx in (-1/3,0,1/3):
   for dy in (-1/3,0,1/3):
    avg+=cv.remap(layer,u[r]+dx*ux[r]+dy*uy[r],v[r]+dy,cv.INTER_CUBIC)
  result[r]+=(avg/9-result[r])*s((ux[r]+abs(uy[r])-1)/.8)[...,None]
 return result


def sleeve_light(layer,cloth,y):
 # Skylight lifts the blue midtones on the upper sleeve. The deepest
 # pleats, outlines, metallic highlights and underside keep their depth.
 rgb=layer[:,:,:3]
 mid=s((rgb[:,:,0]-25)/54)*s((238-rgb[:,:,0])/72)
 lift=mid*cloth*(1-.56*s((y-615)/287))
 rgb+=lift[...,None]*np.float32([16,16,15])
 # Bring the bright folds and deep valleys closer to the same muted
 # violet. Work on premultiplied fabric before the hair and near hand.
 fall=s((y-474)/340)
 dye=np.float32([117,96,100])-fall[...,None]*np.float32([46,52,46])
 weight=cloth*(.41-.22*fall)
 rgb+=(dye*layer[:,:,3:4]-rgb)*weight[...,None]


def sleeve_fade(layer,x,y):
 # Both pieces of fabric recede towards the same outer silhouette.
 # Work in their rest pose, keeping the cuff, lapel and hem in register
 # with their own folds as the arm rises and the loose end trails it.
 row=y[:,:1]
 rim=np.interp(row,[240,330,380,470,564,640,694,760,817,880,950,1030],
                   [695,750,797,827,857,912,929,912,889,840,757,682]).astype('f')
 start=610+36*s((y-370)/240)-69*s((y-695)/250)
 outer=s((x-start)/(rim-start))
 outer*=.68+.32*outer
 hem=s((y-740)/280)*s((x-567)/107)
 fade=1-(1-(.86-.15*s((y-705)/155))*outer)*(1-.94*hem**2)
 # Match the violet sky, the dark gap behind the fingers and the
 # blue lower sky. Keep alpha intact to cover the original costume.
 stops=[235,350,464,565,658,765,850,945,1030]
 colors=np.float32([[56,23,32],[51,21,28],[43,17,24],[47,20,23],
                    [31,13,16],[36,15,17],[47,19,21],[40,13,13],[43,11,11]])
 sky=np.stack([np.interp(row,stops,c) for c in colors.T],axis=2).astype('f')
 rgb=layer[:,:,:3]
 # Enrich the blue-violet dye before the fade. Taper the effect on
 # neutral highlights and keep the BT.709 luma of each fold.
 b,g,r=cv.split(rgb)
 dye=s((x-490)/110)*s((b-r)/15)*s((b-g-8)/19)
 weights=np.float32([.0722,.7152,.2126])
 light=(rgb@weights)[...,None]
 skylight=(sky@weights)[...,None]
 rgb+=dye[...,None]*(.12*(rgb-light)+.05*light*(sky/skylight-1))
 rgb+=(sky*layer[:,:,3:4]-rgb)*fade[...,None]


def lining_light(layer,cloth):
 # Pearl reflection on the turned lining only. Leave the adjacent
 # shoulder, floating ribbon and boundary ink clear.
 rgb=layer[:,:,:3]
 weight=.44*cloth*s((rgb[:,:,0]-99)/69)
 rgb+=(np.float32([209,183,207])*layer[:,:,3:4]-rgb)*weight[...,None]


def rolled_edge(neck,lip,cloth,mask,paint,line):
 paint(mask(np.vstack([neck,lip[::-1]]))*cloth*.36,[161,102,152])
 line(lip,[251,196,235],2.24,.76,True)
 line(path((434,494),(455,432,463,375,465,341)),[132,81,135],1.54,.63,True)
 line(neck,[66,33,72],1.73,.79)


class LeftShoulder:
 # The upper part of the dress is in the right hair plate. Its origin
 # relative to the hand plate is (182,115). Draw before the loose lock.
 area=np.s_[85:453,148:498]
 travel=(3.6,17.5)
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  x+=182
  y+=115
  self.u=x-330
  self.v=y-200
  layer,mask,paint,line,spot=drawing(x,y)
  ink=[66,33,72]
  # Follow the light from the collarbone, across the shoulder and
  # into the reflected pink of the turned lining. The jaw shadow
  # ends on the shoulder, without a second outline around the skin.
  skin=np.float32([202,156,213])+spot(372,399,94,87,-24)[...,None]*np.float32([33,69,39])
  skin+=spot(352,462,73,55,9)[...,None]*np.float32([13,21,8])
  skin-=spot(449,355,12,58,12)[...,None]*np.float32([9,27,16])
  skin-=spot(406,292,48,21,18)[...,None]*np.float32([11,24,14])
  skin+=spot(425,358,14,49,8)[...,None]*np.float32([3,12,8])
  light=s((y-337+.77*(x-333))/84)*s((399-x)/68)
  skin+=(np.float32([253,243,251])-skin)*light[...,None]
  paint(np.ones_like(x),skin)
  paint(mask(path((362,240),(404,256,427,287,460,287),
                  (462,319),(438,301,401,312,362,240)))*.34,[172,115,172])
  paint(mask(path((462,307),(469,366,443,419,434,472),
                  (459,425,480,368,470,323)))*.44,[181,124,168])
  line(path((449,341),(450,363,448,382,444,399)),[148,86,130],1.25,.35,True)

  # Dark outer cloth. Keep the gathered edge of the original sleeve.
  outer=path((460,206),(546,207),(641,380),(685,485),
             (681,560),(420,562),(484,425))
  base=np.float32([95,53,51])+spot(563,417,71,65,-34)[...,None]*np.float32([56,40,44])
  base+=spot(543,312,31,71,-20)[...,None]*np.float32([31,21,22])
  base-=spot(568,369,10,49,25)[...,None]*np.float32([26,22,24])
  paint(mask(outer),base)
  deep=[65,33,57]
  line(path((518,235),(553,277,563,349,543,392)),deep,2.5,.8,True)
  line(path((535,429),(553,385,572,379,607,360)),deep,2.1,.65,True)
  line(path((554,397),(574,371,610,370,626,387)),[184,134,145],2,.52,True)
  edge=path((471,444),(522,436,570,436,658,389))
  facing=path((658,389),(690,559),(421,568),(453,475))
  lower=np.float32([106,71,72])+spot(543,455,46,46,-26)[...,None]*np.float32([51,47,50])
  lower+=spot(605,496,26,68,-38)[...,None]*np.float32([25,26,19])
  paint(mask(np.vstack([edge,facing])),lower)
  paint(mask(path((525,441),(542,445,546,485,532,516),(500,523),
                  (514,500,536,466,525,441)))*.58,[146,103,112])
  paint(mask(path((586,423),(600,444,608,483,599,512),
                  (606,462,572,436,586,423)))*.41,[107,68,93])
  line(edge,deep,1.71,.76)
  line(path((516,437),(551,432,573,433,597,425)),[203,150,179],1.65,.69,True)
  paint(mask(path((536,440),(547,477,519,464,515,498),
                  (526,474,554,482,536,440)))*.26,[105,71,103])
  line(path((603,514),(621,485,640,468,668,456)),[98,52,86],1.92,.59,True)

  # The pink lining turns up to a pointed fold behind the white knot.
  # It returns towards the chest on the inside of the blue outer seam.
  rim=path((508,235),(511,276,551,313,539,363),
           (535,394,521,423,499,441),(473,462,450,479,437,517))
  neck,lip=lining_edge()
  cloth=mask(np.vstack([rim,neck,path((421,235),(452,220,478,222,508,235))]))
  silk=np.float32([205,140,190])+spot(480,333,42,64,23)[...,None]*np.float32([21,16,25])
  silk+=spot(453,448,67,56,31)[...,None]*np.float32([34,59,29])
  silk-=spot(455,353,24,43,24)[...,None]*np.float32([36,31,45])
  silk-=spot(533,381,9,60,9)[...,None]*np.float32([20,18,26])
  silk-=spot(451,298,56,18,-10)[...,None]*np.float32([12,24,21])
  silk+=spot(488,317,12,61,25)[...,None]*np.float32([7,12,13])
  silk-=spot(479,432,37,7,-15)[...,None]*np.float32([12,28,16])
  silk+=spot(482,388,59,10,-39)[...,None]*np.float32([6,10,8])
  paint(cloth,silk)
  paint(mask(path((463,377),(502,367,501,307,518,295),
                  (500,323,533,383,463,377)))*cloth*.69,[226,153,219])
  paint(mask(path((438,431),(476,426,492,442,529,379),
                  (511,423,491,448,438,431)))*cloth*.59,[161,106,158])
  valley=path((459,361),(479,331,495,286,510,237))
  paint(mask(np.vstack([valley,[(427,212),(404,242),(410,329)]]))*cloth*.63,[152,102,161])
  turn=path((492,255),(516,290,517,344,536,362),
            (550,342),(525,238))
  paint(mask(turn)*cloth*.6,[163,120,152])
  line(valley,[76,38,84],3.4,.87,True)
  line(path((478,325),(498,279,499,277,505,256)),[250,188,232],2.2,.72,True)
  line(path((487,405),(516,366,516,346,514,309)),[238,174,223],2.2,.65,True)
  paint(mask(path((460,452),(488,434,512,409,525,363),
                  (525,400,489,435,460,452)))*cloth*.54,[245,193,240])
  paint(mask(path((449,401),(466,435,485,439,501,441),
                  (483,427,475,413,449,401)))*cloth*.49,[185,123,184])
  line(path((471,455),(494,438,503,421,517,400)),[143,85,136],1.55,.46,True)
  line(rim,[85,49,99],1.84,.83)
  line(path((450,506),(468,465,522,445,541,373)),[192,143,181],2.3,.39,True)
  line(path((445,494),(457,470,476,465,506,427)),[250,197,236],2.3,.59,True)
  line(path((503,434),(518,412,533,380,536,366)),[225,169,218],2.1,.63,True)
  # Narrow rolled edge, separate from the white shoulder strap.
  rolled_edge(neck,lip,cloth,mask,paint,line)
  far_lining(layer,cloth)
  sleeve_light(layer,mask(outer)*(1-cloth),y)
  # A soft rose reflection along the shoulder, separate from the
  # lilac lining. Keep the brightest part of the collarbone exposed.
  layer[:,:,:3]+=cloth[...,None]*np.float32([6,8,7])
  lining_light(layer,cloth)
  cut=shoulder_cut(x,y)
  layer[:]=open_shoulder(layer,x,y,cut)
  boundary=np.interp(y[:,:1],neck[::-1,1],neck[::-1,0]).astype('f')
  exposed=s((boundary-cut-1)/14)*s((x-398)/30)*s((y-238)/49)*s((484-y)/51)
  light=spot(464,375,65,89,27)
  layer[:,:,:3]+=exposed[...,None]*(np.float32([6,6,7])+light[...,None]*np.float32([8,5,4]))

  # Follow the anterior axillary fold from the chest towards the
  # inside of the arm. The soft wedge deepens at the sleeve opening.
  crease=path((450,396),(456,422,479,450,504,468))
  shade=path((504,468),(481,462,450,424,450,396))
  depth=s((y-396)/64)
  skin_only=s((boundary-cut-.55)/1.5)
  shadow=blur(mask(np.vstack([crease,shade[1:]])),1.4)
  paint(shadow*depth*skin_only*.39,[138,66,179])
  line(crease,[90,44,143],1.52,skin_only*(.39+.43*depth)*s((y-396)/19))

  # Feather only at the boundaries with the original neck and sleeve.
  top=np.interp(cut,[330,367,392,446,487,508,538,560,600,680],
                 [289,243,240,224,235,251,313,374,423,510]).astype('f')
  bottom=np.interp(x,[330,400,440,483,537,603,680],
                    [483,493,503,520,547,543,512]).astype('f')
  left=330+21*s((333-y)/65)
  opacity=s((y-top)/29)*s((bottom-y)/28)*s((x-left)/9)*s((672-x)/67)
  # Keep a narrow overlap under the resting hand.
  opacity=np.maximum(opacity,s((x-390)/32)*s((y-438)/22)*s((bottom+10-y)/16)*s((662-x)/57))
  self.layer=blur(layer*opacity[...,None],.37)

 def apply(self,frame,z):
  q=frame[self.area]
  dx,dy=self.travel
  layer=cv.remap(self.layer,self.u+z*dx,self.v+z*dy,cv.INTER_CUBIC)
  alpha=np.clip(layer[:,:,3:4],0,1)
  rgb=layer[:,:,:3]
  q[:]=np.clip(q*(1-alpha)+rgb+.5,0,255).astype('uint8')


def bodice_motion(x,y):
 # Share the dress motion at the seam, including behind the near palm.
 dx=6*s((450-x)/250)
 dy=20*s((800-y)/279)
 shoulder=s((x-309)/65)*s((554-x)/70)*s((544-y)/62)
 sx,sy=LeftShoulder.travel
 return dx+(sx-dx)*shoulder,dy+(sy-dy)*shoulder


class ShoulderStrap:
 # A single floating ribbon under the silver lock. The two ends are
 # fixed to the costume, with the bow riding on the free middle section.
 area=np.s_[180:590,288:688]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-288
  self.v=y-180
  self.dx,self.dy=bodice_motion(x,y)
  # Keep the knot rigid and ease its motion into the attachment points.
  self.free=s((y-230)/71)*s((524-y)/124)
  knot=(399,363)
  self.trail=s((y-385)/96)*s((530-y)/49)
  self.rx=x-knot[0]
  self.ry=y-knot[1]
  layer,mask,paint,line,spot=drawing(x,y)
  ink=[74,48,86]
  # Leave the root behind the cheek lock. The lifted length bows
  # away from the neck before drifting across the sleeve opening.
  upper=path((414,232),(395,260,379,303,*knot))
  lower=path(knot,(418,420,454,470,496,521))
  axis=np.vstack([upper,lower[1:]])
  d=np.gradient(axis,axis=0)
  normal=np.stack([-d[:,1],d[:,0]],axis=1)
  normal/=np.linalg.norm(normal,axis=1,keepdims=True)
  radius=7.9-1.55*s((axis[:,1:2]-273)/109)+1.25*s((axis[:,1:2]-396)/110)
  inner=axis+normal*radius
  outer=axis-normal*radius
  band=mask(np.vstack([inner,outer[::-1]]))
  # Cool light on the lifted satin. Leave the skin clear beneath the
  # loose loop, with a soft shadow only where it returns to the dress.
  contact=s((y-432)/70)
  paint(blur(mask(np.vstack([inner,outer[::-1]])+[2,4]),4)*contact*.17,[140,91,136])
  silk=np.float32([241,226,234])+spot(390,312,43,67)[...,None]*np.float32([13,24,19])
  silk+=spot(459,481,40,35)[...,None]*np.float32([11,16,13])
  silk-=spot(400,372,26,27)[...,None]*np.float32([19,27,17])
  paint(band,silk)
  across=outer-inner
  line(inner,[92,67,108],1.6,.83)
  line(outer,[104,78,118],1.6,.80)
  line(inner+.73*across,[255,255,255],2.37,.94,True)
  line(inner+.16*across,[175,155,187],1.55,.54,True)
  # Keep the dress seam behind the palm.
  edge=path((353,557),(381,540,402,520,426,519))
  neck,_=lining_edge()
  end=neck[neck[:,1]>edge[-1,1]]-[1,0]
  facing=mask(np.vstack([edge,end[::-1],[(366,568)]]))
  satin=np.float32([221,201,222])+spot(391,547,39,22,-25)[...,None]*np.float32([32,41,30])
  paint(facing,satin)
  line(edge,[103,62,105],1.55,.86)
  line(edge[:-2]+[0,2.7],[255,254,255],2.4,.92,True)
  line(edge[20:-4]+[0,7],[160,127,161],1.47,.66,True)

  # Draw the two leaf-shaped folds in the same local coordinates as
  # their embroidery, then lay them over the uninterrupted satin band.
  origin=(288+398-knot[0],180+385-knot[1])
  bow,mask,paint,line,spot=drawing(self.u+origin[0],self.v+origin[1])
  loop=path((391,379),(377,368,371,349,379,335),
            (387,323,405,314,410,298),(428,313,436,336,426,354),
            (420,366,410,371,404,381),(391,379))
  tail=path((400,392),(427,402,443,384,466,399),
            (456,399,454,419,438,424),(422,429,407,416,400,392))
  tie=path((382,370),(392,374,402,375,410,374),
           (413,380,416,387,415,395),(404,393,392,398,385,401),
           (384,394,379,382,382,370))
  paint(mask(tail),np.float32([210,194,213])+spot(443,397,21,22,9)[...,None]*np.float32([44,49,36]))
  paint(mask(path((407,402),(424,412,440,402,452,401),
                  (437,409,430,434,407,402))),[178,151,178])
  line(tail,ink,1.53,.82)
  paint(mask(loop),np.float32([220,206,219])+spot(407,313,24,46,22)[...,None]*np.float32([35,43,36]))
  paint(mask(path((398,378),(386,345,415,335,411,310),
                  (429,336,419,355,398,378))),[184,157,188])
  paint(mask(path((383,346),(390,331,407,326,409,311),
                  (406,328,388,346,389,367))),[241,223,237])
  paint(mask(path((380,346),(378,337,400,320,407,312),
                  (390,329,388,333,380,346))),[255,255,255])
  line(loop,ink,1.52,.91)
  line(path((398,372),(391,352,411,342,413,324)),[170,131,169],1.26,.64,True)
  paint(mask(tie),np.float32([204,179,196])+spot(399,383,10,20,-20)[...,None]*np.float32([44,55,49]))
  line(tie,ink,1.58,.91)
  line(path((391,392),(396,390,408,388,413,392)),[177,141,166],1.32,.52,True)
  line(path((389,377),(395,377,400,378,405,378)),[255,255,255],1.75,.9,True)
  shoulder_knot(bow,origin)
  # Keep a sliver of the upper strap visible between the bow and hair.
  bow=cv.remap(bow,self.u+.15*self.rx,self.v+.15*self.ry,cv.INTER_CUBIC)
  # Pearl highlights face the sky, with cooler lavender in the folds.
  bow[:,:,:3]+=bow[:,:,3:4]*np.float32([13,12,6])
  # The folds cast onto the ribbon itself, away from the skin.
  cast=blur(bow[:,:,3],3.2)*band
  layer[:,:,:3]-=cast[...,None]*np.float32([20,33,23])
  layer[:]=layer*(1-bow[:,:,3:4])+bow
  shade=np.float32([232,209,226])*layer[:,:,3:4]
  layer[:,:,:3]+=(shade-layer[:,:,:3])*.16
  # Fade the buried anchor inside the opaque part of the silver curl,
  # well above the visible crossing at the cheek.
  self.layer=blur(layer*s((y-239)/14)[...,None],.37)

 def apply(self,plate,z,n,root_mask):
  q=plate[self.area]
  # Wind follows the slow curl with a delay. Use integer harmonics so
  # the position and velocity coincide at both ends of the loop.
  t=2*np.pi*n/660
  turn=.039*np.sin(3*t-.8)
  u=self.u+self.dx*z-self.free*(6.4*np.sin(3*t-.36)+1.2*np.sin(5*t)-turn*self.ry)
  v=self.v+self.dy*z-self.free*(4.8*np.cos(3*t-.64)+turn*self.rx)
  # A delayed bend travels past the bow while the tie stays rigid.
  u-=self.trail*(3.8*np.sin(3*t-1.62)+1.1*np.sin(5*t-.9))
  layer=cv.remap(self.layer,u.astype('f'),v.astype('f'),cv.INTER_CUBIC)
  # The original hair root is already on the plate. Protect its ink
  # before the animated continuation of the curl is laid on top.
  layer[200-180:309-180,336-288:413-288]*=root_mask[...,None]
  a=np.clip(layer[:,:,3:4],0,1)
  rgb=layer[:,:,:3]
  q[:]=np.clip(q*(1-a)+rgb+.5,0,255).astype('uint8')


def finger_profile(joints):
 # Rows give the projected centres and half widths at the knuckle,
 # PIP, DIP and fingertip pad. Round the end in the last joint's frame.
 pose=np.float32(joints)
 points=pose[:,:2]
 radii=pose[:,2]
 tangents=np.gradient(points,axis=0)
 tangents/=np.linalg.norm(tangents,axis=1,keepdims=True)
 normals=np.stack([-tangents[:,1],tangents[:,0]],axis=1)

 def side(sign):
  p=points+sign*radii[:,None]*normals
  spans=np.linalg.norm(np.diff(points,axis=0),axis=1)
  curves=[]
  for i,d in enumerate(spans):
   # The dorsal edge stays nearly straight between the slight rises
   # at the knuckles. The pad side rounds closer to the fingertip.
   along=(p[i+1]-p[i])/d
   a=p[i]+.31*d*(.65*along+.35*tangents[i])
   b=p[i+1]-.27*d*(.55*along+.45*tangents[i+1])
   if sign>0:
    a-=normals[i]*(1.6 if i==1 else .65)
    b-=normals[i+1]*(1.1 if i<2 else .3)
   else:
    a+=normals[i]*(1.4 if i else .5)
    b-=normals[i+1]*(.75 if i==2 else .5)
   curves.append((*a,*b,*p[i+1]))
  return path(p[0],*curves)

 upper=side(1)
 lower=side(-1)
 pad=points[-1]
 along=tangents[-1]*radii[-1]
 across=normals[-1]*radii[-1]
 cap=path((0,1),(.72,1,1.57,.65,1.57,.28),
          (1.57,-.39,.85,-1.03,0,-1))
 tip=pad+cap@np.stack([along,across])
 outline=np.vstack([upper,tip[1:],lower[-2::-1]])
 return outline,points,tangents,normals,radii


class FoldedArm:
 # The hand rests on the moving chest. The raised forearm leads down
 # to the elbow, with the upper arm and the inside of the sleeve behind.
 area=np.s_[305:905,78:974]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-78
  self.v=y-305
  hand=s((770-x)/330)
  shoulder=s((666-y)/190)
  self.dx=(3.6*shoulder+1.5*(1-shoulder))*(1-hand)+6.5*hand
  self.dy=(17.5*shoulder+7*(1-shoulder))*(1-hand)+25.45*hand
  layer,mask,paint,line,spot=drawing(x,y)
  def shadow(shape,color,amount,dx,dy,radius):
   shifted=cv.warpAffine(shape,np.float32([[1,0,dx],[0,1,dy]]),x.shape[::-1])
   paint(blur(shifted,radius)*amount,color)
  ink=[49,20,95]
  seam=[36,12,25]
  # Left hand in three-quarter view, resting against the chest.
  # MCP, PIP, DIP and pad centres follow a relaxed knuckle arc.
  # The index and little finger curl slightly behind the other two.
  fingers=[
   finger_profile([(305,548,16.5),(244,566,13.7),(209,587,11.3),(184,602,8.4)]),
   finger_profile([(298,569,17.4),(228,581,14.4),(187,599,12.3),(160,612,8.5)]),
   finger_profile([(307,591,16.5),(244,609,14.1),(208,628,12.1),(183,639,8.2)]),
   finger_profile([(329,611,12.8),(278,617.5,10.5),(246,621.5,9),(216.5,626.1,6.8)])]
  # The thumb curves out of the radial side of the wrist, with
  # the first web space returning to the base of the index.
  top=path((708,623),(631,594,543,576,462,559),
           (425,551,413,538,388,520),(370,506,362,492,348,488.5),
           (330,485,314,476,302.5,465.5),(291.5,455,275,445,268,452),
           (260,460,272,477.5,284,487.5),(300,500,324,506,324,514),
           (323,524,307,526,300,527),(285,530,275,541,264,545.3))
  heel=path((268,628.3),(304,625.3,335,640,370,639),
            (398,638,413,631,441,641),(515,667,568,729,669,770))
  web=path((264,545.3),(258,555),(266,554,275,556,261,562),
           (264,583),(272,581,284,582,274,588),
           (285,606),(298,606,301,608,296,611))
  palm=mask(np.vstack([top,web,heel]))
  shapes=[mask(f[0]) for f in fingers]
  arm=np.maximum.reduce([palm,*shapes])
  # The chest receives a close, broken cast shadow. Fingers curl
  # towards the cloth, while the wrist lifts to clear the setting.
  lift=s((x-247)/158)
  cast=cv.remap(arm,self.u+3+6*lift,self.v-5-10*lift,cv.INTER_LINEAR)
  # Only the lifted wrist and forearm cast a broad shadow. Leave the
  # satin around the resting fingertips untouched by those soft layers.
  satin_light=s((409-x)/(87-63*s((566-y)/65)))
  wrist=s((x-365)/80)
  contact=wrist*(1-.60*satin_light)
  paint(blur(cast,5)*contact*.21,[153,104,151])
  paint(blur(cast,1.1)*contact*(.47-.18*lift),[187,143,184])
  shadow(arm,[103,43,91],contact*.31,-1.5,2,1.6)

  # A gathered upper sleeve under the turned-back cuff. The broad
  # shadow connects to the dark velvet on the opposite shoulder.
  outer=path((672,457),(691,470,698,493,710,503),
             (753,543,785,549,814,581),(835,591,845,607,854,629),
             (875,671,889,738,842,773))
  upper=path((416,554),(439,487,490,461,509,435),(574,408),(672,457))
  upper_mask=mask(np.vstack([upper,outer,[(698,720),(445,606)]]))*s((y-418)/55)
  base=np.float32([62,27,30])+spot(681,464,148,62,27)[...,None]*np.float32([72,56,55])
  base+=spot(782,548,104,32,29)[...,None]*[24,20,18]
  paint(upper_mask,base)
  def silk(p,col,level=1):
   paint(mask(p)*upper_mask*level,col)
  silk(path((389,531),(501,449),(520,476,551,495,550,548),
            (548,533),(582,598),(402,636)),[47,17,18],.84)
  silk(path((518,451),(543,491,590,471,587,534),
            (591,508,579,482,566,468),(592,493),
            (559,441,551,459,518,451)),[157,113,129],.61)
  silk(path((581,426),(624,485,576,509,599,548),
            (589,513,643,479,581,426)),[52,22,43],.93)
  silk(path((590,539),(620,486,651,487,707,524),
            (691,509,680,490,676,467),(779,536),(818,592),
            (753,557,714,539,685,518),(638,496,615,530,590,539)),[171,130,145],.79)
  silk(path((543,527),(591,549,605,533,630,518),
            (611,540),(663,524,696,562,725,567),
            (712,564,673,571,651,583),(560,591)),[42,15,23],.81)
  silk(path((474,470),(513,484,516,527,523,550),
            (525,524),(553,570),(528,607),(424,562)),[78,36,56],.75)
  silk(path((573,445),(579,459,573,464,596,495),
            (591,463,584,451,573,445)),[121,88,113],.76)
  line(path((408,578),(420,509,462,479,505,436)),seam,2.25,.96,True)
  line(path((419,569),(432,504,463,483,494,452)),[203,163,188],1.58,.56,True)
  line(outer,seam,2.4,.97,True)
  line(path((680,474),(733,553,805,548,830,615)),[227,176,148],2.15,.96,True)
  line(path((581,430),(630,491,574,506,606,558)),seam,2.16,.91,True)
  line(path((523,454),(570,495,555,509,576,547)),seam,1.56,.86,True)
  line(path((601,523),(641,483,685,507,727,541)),seam,1.43,.96,True)
  # Far lip and the shadowed inside of the cuff.
  back=path((561,615),(583,579,601,555,633,554),(645,549,667,557,682,570),
            (695,585,701,614,700,646),(573,661),(561,615))
  paint(mask(back),[122,81,78])
  line(back,seam,2.15,.96)
  paint(mask(path((567,612),(602,557,638,552,675,576),
                  (687,627),(582,645))),[39,13,19])
  line(path((581,588),(621,545,643,551,668,564)),[236,200,202],2.65,.84,True)
  rim=path((666,563),(632,556,605,589,588,627),
           (571,664,553,704,571,737),(581,757,609,776,635,777))
  outside=path((635,777),(653,796,683,778,710,799),
               (726,809,758,803,776,808),(827,811,863,788,884,750),
               (894,731,885,694,881,669),(866,640,842,627,821,607),
               (796,599,778,603,760,599),(738,593,727,580,705,585),
               (690,570,682,564,666,563))
  cuff=mask(np.vstack([rim,outside]))
  shadow(cuff,[61,20,52],.36,-7,9,9)
  shadow(cuff,[68,28,65],.53,-4,5,1.2)
  # The chin, shoulder and hand share a porcelain light plane and
  # a warmer outline. The lower edge catches lilac light from the dress.
  skin=np.float32([255,249,250])-s((x-325)/284)[...,None]*np.float32([17,28,3])
  skin-=spot(325,493,46,23,40)[...,None]*[9,17,2]
  skin+=spot(449,586,74,20,12)[...,None]*[4,8,3]
  skin-=spot(378,630,125,21,0)[...,None]*[13,20,4]
  skin-=spot(549,656,127,48,24)[...,None]*[19,26,10]
  skin+=spot(279,592,33,17,1)[...,None]*[3,5,3]
  skin-=spot(321,523,15,14,18)[...,None]*[4,13,6]
  # Soft relief along the metacarpals, fading before the wrist.
  skin-=spot(334,553,36,6,0)[...,None]*[6,11,5]
  skin+=spot(331,568,54,9,-4)[...,None]*[4,6,3]
  skin-=spot(313,583,36,7,-12)[...,None]*[5,11,5]
  paint(arm,skin)
  # Use the angle change at the wrist to break up the light and shade.
  def plane(curve,color,alpha=1):
   paint(arm*mask(curve)*alpha,color)
  underside=path((231,616),(285,620,316,623,351,618),
                 (377,620,387,612,397,612),(391,610),
                 (427,614,449,619,480,631),(505,647,532,651,589,657),
                 (633,752),(490,769),(229,620))
  rose=np.float32([213,172,209])+spot(330,628,87,20,0)[...,None]*np.float32([19,25,27])
  rose-=spot(551,694,60,26,30)[...,None]*np.float32([23,22,24])
  paint(arm*blur(mask(underside),.64)*.78,rose)
  plane(path((352,640),(384,638,400,626,413,632),(439,641),
             (477,654,496,668,514,683),(458,695),(366,659)),[244,209,226],.7)
  plane(path((268,459),(284,480,309,503,335,512),
             (343,516,349,525,367,532),(345,532,333,520,321,526),
             (284,499),(264,476)),[221,182,215],.7)
  plane(path((297,453),(316,471,354,482,371,509),
             (355,492,336,492,324,480),(343,500)),[241,209,231],.68)
  plane(path((340,564),(370,558,430,579,471,577),
             (433,577,402,589,394,583),(400,582)),[255,253,254],.49)
  # The upturned cuff stops the key light and reflects a blue edge.
  contact=cv.warpAffine(cuff,np.float32([[1,0,-16],[0,1,8]]),x.shape[::-1])
  paint(blur(contact,1.1)*arm*.76,[184,133,171])
  paint(blur(contact,8)*arm*.31,[154,92,146])
  line(path((396,531),(430,558,495,566,560,589)),[255,252,255],2.8,.88,True)
  line(path((511,675),(530,684,548,699,564,705)),[255,191,192],2,.66,True)
  line(path((443,584),(468,581,493,595,509,596)),[167,98,161],1.26,.32,True)
  line(path((351,623),(372,624,394,614,411,615)),[132,63,132],1.21,.46,True)
  line(path((314,523),(329,517,345,523,357,527)),ink,1.33,.4,True)
  line(path((268,457),(276,464,285,470.5,292,460)),[116,69,152],1.27,.31,True)
  line(path((308,471.5),(305,472.5,303,476,302,480)),ink,1.17,.21,True)
  nail=path((1.47,.43),(.66,.16,-.90,-.03,-1.14,1.02))
  # The index and little fingertips tuck behind the middle and ring
  # fingers respectively. Paint the far contours and nails first.
  for i in (0,3,1,2):
   digit,shape=fingers[i],shapes[i]
   outline,points,tangents,normals,radii=digit
   finger=shape*s((points[0,0]-x)/29)
   # Carry the shadow from the pad across the last two joints,
   # narrowing at the bend. Avoid a separate airbrushed cylinder per joint.
   pad,dip,pip,base=points[::-1]
   shade=path(pad+1.48*radii[-1]*tangents[-1],(*pad,*(dip+[1,3]),*(dip+[7,4])),
              (*(pip+[-4,5]),*(pip+[9,8]),*(base+[5,6])),
              base+[6,27],pad+[-18,31])
   tint=np.float32([222,182,215])+spot(*dip,40,16,10)[...,None]*np.float32([7,15,14])
   paint(finger,skin)
   paint(finger*blur(mask(shade),.65)*.75,tint)
   # One tapered stroke per seam: end the far edge at the next finger.
   half=len(outline)//2
   end=[253,210,278,268][i]
   cut=half+np.searchsorted(outline[half:,0],end)
   start=np.searchsorted(-outline[:half,0],-279) if i==0 else 0
   stroke=outline[start:cut]
   if i==3:
    # Continue the little finger into the heel without doubling the ink.
    line(np.vstack([stroke[half:],heel]),[38,14,90],2.08,.93)
    stroke=stroke[:half]
   line(stroke,ink,1.93,.86,True)
   t,n=tangents[-1],normals[-1]
   edge=pad+(radii[-1]*nail)@np.stack([t,n])
   paint(mask(edge)*finger*.25,[244,206,238])
   line(edge,[118,51,120],1.2,.44,True)
   line(edge[15:51]+1.2*n,[255,255,255],1.74,.45,True)
   if i in (1,2):
    k=2 if i==1 else 1
    joint=points[k]+normals[k]*radii[k]
    crease=path((0,0),(-1.2,-1.8,-3.4,-3.5,-3.1,-6))
    line(joint+crease@np.stack([tangents[k],normals[k]]),ink,1.2,.22,True)
  line(top,ink,1.8,.92)
  line(path((264,562),(285,555,302,553,335,552)),[157,79,149],1.14,.38,True)
  line(path((276,585),(301,578,317,574,343,572)),[157,79,149],1.07,.26,True)
  # Folds radiate from the seam and change direction around the elbow.
  # Resolve broad planes first, then add the narrow reflected lights.
  cloth=np.float32([51,22,23])+spot(721,641,153,68,28)[...,None]*np.float32([50,31,27])
  cloth+=spot(775,592,98,57,19)[...,None]*[26,16,19]
  cloth-=spot(650,725,52,99,-16)[...,None]*[14,12,10]
  paint(cuff,cloth)
  def fold(p,color,opacity=1):
   paint(mask(p)*cuff*opacity,color)
  fold(path((596,623),(666,627,665,674,754,703),
            (726,698),(796,735,840,696,878,662),
            (867,694,858,722,817,746),(840,741),
            (836,769,824,779,801,790),(640,814),(575,737)),[39,12,17],.88)
  fold(path((603,649),(686,645,627,740,733,778),
            (688,736,685,690,650,669),(679,679),
            (669,660,631,632,599,636)),[22,7,12],.90)
  fold(path((687,563),(734,637,762,620,811,651),
            (787,633),(835,635,848,652,870,655),
            (811,586),(751,587)),[157,120,117],.83)
  fold(path((637,600),(676,585,720,652,776,668),(742,664),
            (755,680),(715,651,681,666,637,600)),[151,105,98],.9)
  fold(path((655,604),(669,587,707,619,726,631),
            (714,621,700,586,673,584),(693,588),
            (663,553),(625,581)),[47,16,30])
  fold(path((606,668),(639,679,634,729,680,769),
            (620,750),(586,718)),[115,65,62],.56)
  fold(path((856,631),(876,658,883,703,858,744),
            (882,728),(843,778,822,778,803,800),
            (892,774),(906,684)),[119,73,64],.69)
  line(path((647,602),(674,574,711,627,734,635)),seam,1.89,.93,True)
  line(path((643,653),(678,658,681,692,733,699)),seam,1.81,.86,True)
  line(path((710,798),(807,821,838,736,859,710)),seam,1.59,.97,True)
  line(path((753,785),(789,780,801,767,823,749)),[172,88,66],2.3,.8,True)
  line(path((687,577),(715,590,714,610,754,615)),[205,164,154],2.8,.9,True)
  line(path((714,590),(741,590,748,624,807,637)),[224,185,170],1.6,.92,True)
  line(path((844,637),(862,652,858,664,858,685)),[82,44,67],1.85,.77,True)
  line(path((789,805),(805,803,822,791,845,783)),[155,85,66],1.84,.79,True)
  line(path((874,666),(886,706,879,747,863,765)),[226,153,116],2.55,.95,True)
  # A narrow folded facing. Match the grey-blue facets of the other
  # shoulder's ruffles and keep the exposed edge in deep shadow.
  band=path((703,583),(679,580,652,590,638,621),
            (627,642,632,651,614,667),(605,685,603,706,609,729),
            (614,743,607,762,644,782))
  facing=mask(np.vstack([rim,band[::-1]]))
  trim=np.float32([86,46,43])+spot(613,613,41,70,28)[...,None]*np.float32([95,105,113])
  paint(facing,trim)
  paint(facing*mask(path((580,620),(641,607,638,571,713,589),
                         (697,615),(642,630),(624,663),(635,640),
                         (597,656,589,670,568,692))),[199,176,171])
  paint(facing*mask(path((561,675),(600,673,592,655,648,658),
                         (615,676,582,709,601,754),(554,739))),[115,74,60])
  paint(facing*mask(path((556,710),(573,724,588,724,608,711),
                         (613,758),(650,784),(571,766))),[55,22,28])
  # Foreshortened top and a tuck on the lower side of the facing.
  paint(facing*mask(path((571,674),(587,654,622,641,632,620),
                         (614,638),(639,591),(612,606),(579,653))),[222,200,195])
  paint(facing*mask(path((629,575),(617,606,585,620,590,649),
                         (607,592),(598,576))),[129,86,87])
  paint(facing*mask(path((604,683),(587,700,578,723,582,748),
                         (586,731,590,729,599,725),(594,722))),[47,21,27])
  line(path((566,697),(583,710,594,693,606,680)),[46,21,39],1.42,.87,True)
  line(path((570,697),(583,708,598,688,603,678)),[228,143,108],2.4,.76,True)
  line(band,seam,2.32,.95)
  line(rim,seam,2.65,.98)
  line(outside,seam,2.55,.96)
  line(path((644,567),(590,586,560,700,577,733)),[239,204,192],2.05,.96,True)
  line(path((684,581),(635,587,639,620,626,644)),[242,216,213],3.5,.9,True)
  line(path((610,676),(601,703,615,730,614,739)),[228,177,152],2.25,.88,True)
  line(path((781,604),(832,606,839,626,871,652)),[186,125,110],2.45,.78,True)
  # The same cool fill catches the folds, the cuff and the hanging trim.
  # Keep the stroke boundaries while softening light inside each plane.
  cloth_mask=np.maximum(cuff,upper_mask*(1-arm))
  fill=spot(613,601,61,23,-38)[...,None]*np.float32([36,31,29])
  fill+=spot(676,671,72,13,31)[...,None]*[25,19,24]
  fill+=spot(738,616,81,28,35)[...,None]*[20,11,9]
  fill+=spot(823,763,85,35,-40)[...,None]*[23,10,4]
  fill+=spot(527,522,83,50,-27)[...,None]*[20,14,24]
  fill-=spot(751,761,70,33,13)[...,None]*[15,8,10]
  fill-=spot(720,691,41,31,9)[...,None]*[11,7,6]
  fill-=spot(599,668,20,20,0)[...,None]*[17,14,9]
  # Slight colour variation locked to the cloth, also while it moves.
  rng=np.random.default_rng(811)
  for scale,contrast in ((21,1.45),(6,.9)):
   pigment=rng.normal(0,contrast,(len(y)//scale,x.shape[1]//scale)).astype('f')
   fill+=cv.resize(pigment,x.shape[::-1],interpolation=cv.INTER_CUBIC)[...,None]
  layer[:,:,:3]+=cloth_mask[...,None]*fill
  far_sleeve(layer,upper_mask*(1-arm),cuff)
  sleeve_light(layer,cloth_mask,y)
  reflected=blur(layer,7)
  glaze=(.14*cloth_mask+.07*arm)[...,None]
  layer+=(reflected-layer)*glaze
  # Bounce from the white satin lifts the distant hand into the same
  # light as the chest. Keep it opaque where it crosses the strap.
  # The sleeve starts beyond this falloff. The near hand is still separate.
  light=np.float32([253,250,253])-spot(336,478,73,52)[...,None]*np.float32([5,7,3])
  rgb=layer[:,:,:3]
  rgb+=(light*layer[:,:,3:4]-rgb)*(.771*satin_light[...,None])
  # Add a short contact shadow behind the premultiplied fingers, after
  # the satin bounce. A light stroke keeps the hand quiet without defocus.
  close=cv.remap(arm,self.u+.5,self.v-1,cv.INTER_LINEAR)
  edge=blur(close,.55)*.045*(1-wrist)*(1-layer[:,:,3])
  layer+=edge[...,None]*np.float32([151,95,147,1])
  # The gathered sleeve emerges from below the fastening. Keep the
  # resting fingers and the silver cuff on their original silhouette.
  layer*=1-(s((x-408)/61)*s((536-y)/53)*(1-arm))[...,None]
  layer=open_shoulder(layer,x,y)
  sleeve_fade(layer,x,y)
  self.layer=blur(layer,.46)

 def apply(self,plate,z):
  back=plate[self.area]
  layer=cv.remap(self.layer,self.u+z*self.dx,self.v+z*self.dy,cv.INTER_CUBIC)
  a=np.clip(layer[:,:,3:4],0,1)
  rgb=layer[:,:,:3]
  back[:]=np.clip(back*(1-a)+rgb+.5,0,255).astype('uint8')
