"""Draw garment details once on each moving cloth plate, below hair and hands.
Colours are local BGR shifts, preserving the existing shaded planes and light.
"""
import cv2 as cv
import numpy as np
from mattes import path,s


class Fabric:
 def __init__(self,rgb,origin,clip=None):
  self.rgb=rgb[:,:,:3]
  self.origin=np.float32(origin)
  self.clip=clip

 def patch(self,p,pad):
  a=np.maximum(np.floor(p.min(0)-pad).astype(int),0)
  b=np.minimum(np.ceil(p.max(0)+pad).astype(int),self.rgb.shape[1::-1])
  return np.s_[a[1]:b[1],a[0]:b[0]],a

 def add(self,roi,alpha,colour):
  if self.clip is not None:alpha*=self.clip[roi]
  self.rgb[roi]+=alpha[...,None]*np.float32(colour)

 def facet(self,p,colour,soft=.34):
  p=np.float32(p)-self.origin
  roi,offset=self.patch(p,2+3*soft)
  h,w=self.rgb[roi].shape[:2]
  if not (w and h):return
  a=np.zeros((h*4,w*4),'uint8')
  cv.fillPoly(a,[np.rint((p-offset)*4+1.5).astype('i4')],255,cv.LINE_AA)
  a=cv.resize(a,(w,h),interpolation=cv.INTER_AREA).astype('f')/255
  self.add(roi,cv.GaussianBlur(a,(0,0),soft),colour)

 def stroke(self,p,colour,width=1.6):
  # Taper the reflected light toward both ends of a crease.
  d=np.gradient(p,axis=0)
  n=np.stack([-d[:,1],d[:,0]],axis=1)
  n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),.001)
  n*=(.5*width*np.sin(np.linspace(0,np.pi,len(p)))**.65)[:,None]
  self.facet(np.vstack([p+n,(p-n)[::-1]]),colour)

 def light(self,centre,rx,ry,angle,colour):
  x,y=np.float32(centre)-self.origin
  c,d=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
  radius=np.hypot([c*rx,d*rx],[d*ry,c*ry])*3
  roi,_=self.patch(np.float32([x,y])+np.stack([-radius,radius]),1)
  v,u=np.mgrid[roi].astype('f')
  u-=x
  v-=y
  self.add(roi,np.exp(-.5*(((c*u+d*v)/rx)**2+((c*v-d*u)/ry)**2)),colour)

 def piping(self,p,shadow,light,width=1.8,step=(0,2)):
  self.stroke(p,shadow,width*1.5)
  self.stroke(p+np.float32(step),light,width)


def near_sleeve(plate):
 # On the image left the raised edge of the lining turns over a dark bow.
 # Work on the clean plate so both loose locks can cross the new folds.
 rgb=plate.astype('f')
 # Stop the broader glints at the skin and the top edge of the lining.
 y,x=np.mgrid[:len(rgb),:rgb.shape[1]].astype('f')
 inner=np.interp(y,[165,190,232,273,300,340,380,403],
                 [346,318,300,281,269,258,258,265]).astype('f')
 top=np.interp(x,[32,50,76,96,125,165,240,305],
               [319,270,246,218,199,183,177,170]).astype('f')
 t=Fabric(rgb,(0,0),s((inner-x)/5)*s((y-top)/5))
 t.light((220,232),42,15,-17,(14,18,21))
 t.light((239,302),27,7,-45,(-12,-17,-11))
 t.facet(path((84,248),(123,207,193,193,246,193),
              (217,196,174,205,143,232),(165,215,216,210,247,210),
              (190,217,156,232,139,257),(142,226,98,245,84,248)),(10,10,14),1.25)
 t.facet(path((74,272),(113,247,169,261,181,274),
              (151,265,82,283,56,313),(63,289,80,278,101,267)),(-11,-9,-17),1.1)
 t.facet(path((120,378),(178,357,183,331,248,314),
              (209,333,177,369,168,389)),(-12,-12,-17),1.3)
 t.facet(path((164,386),(206,365,226,330,256,318),
              (231,337,232,358,226,368),(239,352,245,352,251,348),
              (244,365,223,380,201,387)),(9,12,16),.87)
 t.stroke(path((150,210),(175,198,208,195,238,195)),(31,29,30),2.4)
 t.stroke(path((183,369),(216,345,224,332,249,320)),(14,16,24),2.3)
 t.piping(path((57,331),(104,381,178,359,244,392)),
          (-13,-13,-16),(34,24,30),1.7,(0,2.6))
 t.stroke(path((80,361),(121,385,184,380,218,395)),(35,20,31),1.35)
 t.clip=None
 # The inlaid diamond and two overlapping tails sit below the rolled rim.
 t.light((155,402),37,9,13,(-9,-9,-11))
 t.facet([(100,412),(144,400),(132,443)],(12,12,9))
 t.facet([(104,413),(142,403),(126,421)],(24,21,21))
 t.facet([(132,442),(144,402),(159,422)],(-8,-10,-7))
 t.stroke(path((101,416),(108,422,121,436,132,441)),(47,40,26),1.6)
 t.stroke(path((128,448),(144,436,150,431,167,421)),(54,35,33),1.35)
 t.light((155,416),12,3,48,(28,21,18))
 t.facet(path((166,469),(169,437,177,424,193,413),
              (180,438,183,457,191,483),(177,464,180,452,177,443)),(25,11,22))
 t.stroke(path((154,477),(164,434,169,421,189,411)),(44,24,40),2.4)
 t.stroke(path((202,430),(208,435,217,447,215,461)),(52,29,47),2.5)
 t.light((198,442),16,12,35,(14,7,23))
 t.stroke(path((63,454),(78,464,86,476,101,487)),(26,18,20),1.45)
 t.facet(path((91,447),(126,466,130,457,153,458),
              (146,458,114,475,127,485)),(13,10,16))
 t.stroke(path((112,483),(117,469,128,466,137,464)),(59,38,45),1.65)
 t.stroke(path((119,485),(125,489,138,492,150,504)),(37,21,29),1.3)
 t.facet(path((181,506),(203,501,226,509,242,500),
              (224,509,211,537,194,550),(209,516,204,511,181,506)),(17,7,17))
 t.stroke(path((204,552),(209,528,231,506,243,501)),(37,20,27),1.5)
 # Alternating lit edges, undersides and short return folds in the ruffle.
 t.light((258,468),24,9,-36,(19,13,14))
 t.facet(path((232,434),(258,463,256,428,267,428),
              (259,451,265,451,251,459)),(-24,-23,-20))
 t.piping(path((224,482),(251,492,252,451,281,463)),
          (-19,-22,-16),(53,39,37),2,(0,-2))
 t.facet(path((269,510),(267,495,272,477,282,479),
              (273,486,285,505,272,520)),(-20,-23,-19))
 t.stroke(path((277,481),(293,489,291,491,313,486)),(33,29,30),2.4)
 t.stroke(path((275,524),(292,539,304,544,324,538)),(49,42,37),2.1)
 t.facet(path((294,596),(309,598,309,571,329,566),
              (311,587,315,603,301,612)),(-18,-19,-15))
 t.stroke(path((286,584),(292,603,311,609,331,583)),(38,27,31),2)
 t.stroke(path((326,576),(337,592,344,579,362,560)),(35,24,25),2)
 t.stroke(path((252,578),(247,605,215,637,267,700)),(21,14,13),2.3)
 t.facet(path((271,587),(259,625,258,680,314,725),
              (279,678,289,615,296,600)),(10,5,7),2.2)
 t.stroke(path((295,651),(305,696,348,696,359,741)),(23,12,15),2.2)
 # Folded silver-blue knot, then the dark fabric tails underneath it.
 t.light((392,604),18,12,-20,(23,19,18))
 t.facet(path((369,596),(396,595,417,608,435,602),
              (398,617,397,638,383,649)),(-15,-18,-14))
 t.facet(path((440,618),(459,617,487,606,516,595),
              (481,624,468,632,462,651),(462,637,457,621,440,618)),(19,20,18),.6)
 t.stroke(path((452,623),(475,615,492,604,537,589)),(45,37,40),2.2)
 t.piping(path((456,660),(477,675,528,667,551,643)),
          (-23,-26,-24),(25,23,22),1.8,(0,-2.7))
 t.facet(path((372,705),(384,679,433,681,463,676),
              (425,687,396,690,385,711),(386,732)),(9,5,11))
 t.facet(path((405,684),(439,670,472,674,506,663),
              (474,679,447,710,402,736),(438,695,414,698,405,684)),(14,8,12),.67)
 t.stroke(path((378,692),(406,685,462,678,480,671)),(27,14,18),1.8)
 t.stroke(path((444,756),(470,726,484,697,503,682)),(24,16,18),2)
 plate[:]=np.clip(rgb+.5,0,255).astype('uint8')


def far_lining(layer,cloth):
 # The deep diagonal fold turns back at the rolled edge of the lining.
 t=Fabric(layer,(330,200),cloth)
 t.light((504,336),22,52,18,(4,12,19))
 t.light((476,316),10,46,24,(-16,-17,-17))
 t.facet(path((451,360),(488,336,490,300,509,267),
              (499,303,504,321,491,345),(502,334,509,323,514,306),
              (500,351,470,365,453,380)),(11,13,18),1)
 t.piping(path((450,354),(488,322,488,294,510,252)),
          (-19,-16,-15),(34,31,27),1.65,(3,.5))
 t.stroke(path((479,366),(508,356,515,326,516,303)),(39,35,34),2.55)
 t.facet(path((422,461),(461,460,490,432,517,402),
              (504,425,478,451,446,459)),(-13,-19,-12))
 t.stroke(path((429,465),(459,464,494,438,513,416)),(34,29,30),2.5)
 t.light((449,413),29,10,8,(-12,-22,-18))
 # Outer sleeve piping stays on the cloth as the knot moves inward.
 t=Fabric(layer,(330,200))
 t.piping(path((526,428),(539,403,551,366,545,341)),
          (-22,-21,-19),(49,31,34),1.7,(3,0))
 t.stroke(path((512,439),(549,429,572,434,594,416)),(50,34,45),2.1)


def shoulder_knot(layer,origin):
 t=Fabric(layer,origin,layer[:,:,3])
 t.facet(path((385,360),(381,336,405,335,411,308),
              (408,337,392,341,391,358),(392,371)),(19,13,20))
 t.facet(path((398,370),(422,345,420,339,416,319),
              (426,341,422,351,410,370)),(-20,-25,-22))
 t.stroke(path((398,366),(413,347,416,329,413,317)),(37,29,34),1.75)
 t.facet(path((384,373),(388,379,395,384,408,378),
              (401,385,395,387,384,384)),(-15,-19,-16))
 t.stroke(path((390,386),(395,383,408,382,412,385)),(28,25,27),2.4)
 t.stroke(path((408,399),(427,404,442,392,458,399)),(25,22,23),2)
 t.stroke(path((414,415),(435,426,435,419,449,408)),(-19,-22,-19),1.8)


def embroidery(t,p,scale=1):
 # A broken run of dark-on-dark embroidery bends with the cuff. Work in
 # arc length along the hem so the stitches turn with the cloth.
 distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 d=np.gradient(p,axis=0)
 n=np.stack([d[:,1],-d[:,0]],axis=1)
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),.001)
 def on_curve(uv):
  u,v=uv.T
  return np.stack([np.interp(u,distance,k)+v*np.interp(u,distance,j)
                   for k,j in zip(p.T,n.T)],axis=1).astype('f')
 t.stroke(p,(-16,-14,-13),6*scale)
 t.stroke(p+n*2.8*scale,(42,26,29),1.55)
 t.stroke(p-n*2.3*scale,(31,19,22),1.2)
 for i,x in enumerate(np.arange(9*scale,distance[-1]-9*scale,13*scale)):
  def warp(points):return on_curve(np.float32(points)*scale+[x,0])
  t.facet(warp([(-4,0),(0,1.6),(4,0),(0,-1.6)]),(35,24,20))
  t.facet(warp(path((-5,4),(0,7,0,8,3,13),(4,7,2,5,-5,4))),(27,15,22))
  t.stroke(warp(path((-5,4),(-2,5,2,10,3,13))),(46,32,28),1.25)
  if i%3==1:
   t.facet(warp([(3,15),(7,17),(9,22),(4,20)]),(38,21,27))
   t.facet(warp([(3,15),(2,19),(-2,21),(0,17)]),(33,14,20))
   t.stroke(warp(path((-7,6),(-3,13,0,12,4,14))),(42,29,30),1.6)
   t.facet(warp([(4,22),(7,26),(4,30),(2,26)]),(27,16,20))
  elif i%3==0:
   t.facet(warp([(4,10),(8,8),(10,5),(6,6)]),(22,17,20))


def far_sleeve(layer,upper,cuff):
 t=Fabric(layer,(78,305),upper)
 # Deep, gathered fabric between the shoulder seam and the crook of the arm.
 t.light((543,476),24,51,-32,(12,7,11))
 t.light((599,490),8,33,12,(-17,-11,-12))
 t.facet(path((453,525),(468,475,498,468,502,452),
              (489,475,489,483,486,496),(482,484,466,519,463,545)),(16,11,18),.8)
 t.piping(path((449,531),(477,481,495,467,518,445)),
          (-18,-14,-13),(46,29,39),1.7,(3,1))
 t.facet(path((467,504),(482,473,492,474,503,459),
              (493,496,506,493,525,520),(493,504,488,506,467,504)),(12,5,13),1.4)
 t.stroke(path((462,505),(469,493,480,484,484,476)),(37,22,34),1.6)
 t.facet(path((521,454),(552,453,568,478,577,498),
              (565,481,541,475,521,454)),(16,10,15))
 t.stroke(path((530,458),(565,474,568,500,578,521)),(31,25,29),1.7)
 t.facet(path((605,504),(615,473,613,458,627,452),
              (615,474,627,479,605,504)),(-16,-17,-16))
 t.stroke(path((610,501),(620,482,618,469,632,452)),(36,26,30),2.3)
 t.stroke(path((604,513),(638,486,668,503,688,514)),(46,29,37),1.8)
 t.stroke(path((622,540),(635,515,668,523,679,531)),(20,14,22),2.3)
 # Long satin reflections break at each change of angle across the elbow.
 t=Fabric(layer,(78,305),cuff)
 t.light((803,654),74,26,22,(16,8,13))
 t.light((773,715),60,18,22,(14,6,15))
 t.facet(path((712,616),(761,656,795,630,856,653),
              (845,652,816,649,798,652),(756,654,733,634,712,616)),(24,16,19),.75)
 t.facet(path((738,664),(784,692,825,690,863,655),
              (824,714,764,681,738,664)),(-17,-13,-15),1.15)
 t.stroke(path((710,590),(789,623,817,583,868,651)),(33,25,24),1.9)
 t.stroke(path((739,617),(772,644,810,628,838,650)),(45,24,27),1.8)
 t.piping(path((870,657),(868,698,819,741,792,761)),
          (-20,-15,-11),(38,22,25),1.6,(3,1))
 t.stroke(path((739,786),(766,786,796,767,809,760)),(24,16,22),1.7)
 t.facet(path((611,722),(617,738,639,770,670,769),
              (636,775,617,757,611,722)),(19,13,23))
 t.stroke(path((637,778),(660,785,683,778,709,793)),(39,21,33),2.2)
 embroidery(t,path((692,631),(748,648,806,694,870,659)),.88)
 embroidery(t,path((614,684),(629,759,699,799,776,785)),1.12)

class Ruffle:
 # The white pleats straddle the join between the moving left sleeve and
 # the original bodice. Register their creases to the finished satin plate.
 area=np.s_[668:1068,74:274]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-74
  self.v=y-668
  # The frill and the tail below the knot have slightly different travel.
  self.rise=np.interp(x,[74,115,155,193,222,255],[24,25,27,29,30,26]).astype('f')
  self.layer=np.zeros((*x.shape,3),'f')
  t=Fabric(self.layer,(474,373))
  # The three pleats unfold toward the shoulder, then turn back over
  # themselves. Keep the raised tops luminous and darken the tucked edge.
  t.facet(path((597,447),(603,449,609,452,606,442),
               (615,447,605,455,599,460),(590,456)),(-17,-23,-16))
  t.facet(path((610,430),(631,432,629,444,634,441),
               (632,453,626,465,623,467),(624,452,620,441,610,430)),(-8,-14,-9))
  t.facet(path((575,478),(581,482,582,460,595,457),
               (587,469,609,471,608,505),(603,488,593,478,575,478)),(-7,-13,-7),.74)
  t.facet(path((606,473),(615,474,620,470,623,471),
               (614,482,619,505,625,522),(618,516,611,492,606,473)),(-16,-24,-15))
  t.stroke(path((618,478),(614,483,620,514,628,525)),(-17,-20,-12),1.6)
  t.light((560,522),18,7,-23,(-15,-22,-14))
  t.facet(path((541,508),(554,504,563,495,565,498),
               (556,504,566,507,569,522),(559,513,560,505,541,508)),(-13,-21,-14))
  t.facet(path((570,514),(581,514,579,488,589,483),
               (583,505,596,511,590,521),(575,525)),(-9,-13,-11))
  t.stroke(path((544,492),(553,483,580,479,586,483)),(-10,-15,-12),1.75)
  t.stroke(path((595,497),(598,500,603,511,604,519)),(-15,-19,-12),1.85)
  # Curled lip above the bow and the shadow it casts on the next tier.
  t.facet(path((532,564),(570,518,592,519,624,526),
               (603,523,583,530,566,537)),(-9,-14,-10))
  t.stroke(path((543,571),(568,543,576,533,610,533)),(-11,-19,-13),2.5)
  t.facet(path((631,533),(650,542,675,552,666,559),
               (664,551,650,554,644,555)),(-13,-20,-13))
  t.stroke(path((645,558),(652,564,667,560,670,551)),(22,21,24),2.2)
  t.light((568,610),22,9,-41,(-15,-22,-17))
  t.facet(path((558,587),(573,593,578,577,600,587),
               (586,586,584,600,563,609)),(23,25,23))
  t.stroke(path((559,618),(573,611,591,594,602,588)),(32,30,28),2.6)
  t.piping(path((523,678),(536,682,550,686,554,691)),
           (-12,-14,-12),(18,15,18),1.9,(0,3))
  t.facet(path((505,739),(511,722,529,699,548,694),
               (531,703,520,730,520,744)),(12,10,12))
  t.stroke(path((516,745),(545,744,551,760,558,752)),(24,16,19),1.7)

 def apply(self,plate,z):
  delta=cv.remap(self.layer,self.u+7*z,self.v+self.rise*z,cv.INTER_CUBIC)
  q=plate[self.area]
  cv.add(q,delta,dst=q,dtype=cv.CV_8U)
