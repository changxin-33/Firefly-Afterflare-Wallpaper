from mattes import *
import math
# Painted at four times the delivery resolution. The two sides of a fold have
# slightly different values: a fine, tapered shadow and a short reflected edge.
def creases():
 h,w,k=1140,1040,4
 ink=np.zeros((k*h,k*w),np.uint8);bounce=np.zeros_like(ink)
 def stroke(a,b,width,strength,echo=1,soft=.9):
  pts=path(a,b)
  g=np.gradient(pts,axis=0);norm=np.stack([-g[:,1],g[:,0]],axis=-1)
  norm/=np.linalg.norm(norm,axis=1,keepdims=True)
  if norm[len(pts)//2,1]<0:norm=-norm
  t=np.linspace(0,1,len(pts))
  r=np.sin(t*np.pi)**soft*(1.2-.4*t)*width/2
  for canvas,off,d,z in [(bounce,echo*(width+.85),1.40,.72),(ink,0,1,1)]:
   if canvas is bounce and echo==0: continue
   center=pts+off*norm
   poly=np.concatenate((center+norm*r[:,None]*d,(center-norm*r[:,None]*d)[::-1]))
   c.fillPoly(canvas,[np.int32(np.rint(poly*k+k/2))],round(strength*z*255),c.LINE_AA)
 # The thumb folds back into the palm. Break the line where the
 # reflected light crosses it, then pick it up at the heel of the hand.
 stroke((206,483),(233,491,249,508,264,523),1.9,.38)
 stroke((342,599),(361,607,386,611,408,605),1.45,.2)
 stroke((349,602),(360,614,375,625,392,628),1.55,.25)
 # Keep the palm crease separate from the shadow of the raised finger.
 stroke((626,599),(597,621,565,627,536,658),1.65,.29)
 stroke((537,566),(553,572,571,578,592,581),1.45,.19)
 stroke((605,689),(599,695,590,709,587,719),1.45,.19)
 stroke((634,668),(648,655,650,630,654,620),1.6,.19)
 # Short flexion accents, fading into the sides of the finger pads.
 stroke((731,396),(740,401,751,403,759,400),1.45,.21)
 stroke((755,548),(766,550,775,557,779,571),1.7,.24)
 stroke((734,743),(741,736,747,731,755,731),1.5,.23)
 stroke((564,835),(573,824,586,825,595,828),1.55,.21)
 def scale(a):
  return blur(c.resize(a,(w,h),interpolation=c.INTER_AREA).astype('f')/255,.71)
 return scale(ink),scale(bounce)

def tint(paint,color,soft,first,*curves):
 # Paint a signed BGR change in hand space, keeping the moving light
 # and sparks from the source. Only supersample the extent of this shape.
 p=path(first,*curves)
 pad=int(np.ceil(4*soft))+2
 x,y=np.maximum(0,np.floor(p.min(0)).astype(int)-pad)
 u,v=np.ceil(p.max(0)).astype(int)+pad
 patch=paint[y:v,x:u]
 alpha=mask(patch.shape,[p-[x,y]])
 patch+=blur(alpha,soft)[...,None]*np.float32(color)

def palm(paint,spot):
 # Round the thumb pad into the palm. Let the underside carry most
 # of the tone so the lit rim can follow the original contour.
 pad=spot(335,554,91,38,12)+.58*spot(390,574,57,32,23)
 paint-=pad[...,None]*np.float32([13,19,12])
 tint(paint,(-6,-9,-5),6,(310,584),(388,611,426,588,433,554),
      (441,608,384,626,310,584))
 tint(paint,(4,9,4),5,(203,481),(237,484,280,513,319,508),
      (361,492,404,500,426,516),(369,504,319,527,276,528),(243,514,231,490,203,481))
 tint(paint,(-10,-14,-2),5,(202,483),(232,486,253,510,266,526),
      (242,517,230,495,202,483))
 tint(paint,(-6,-10,-6),3,(333,596),(359,603,362,619,395,629),
      (366,625,348,615,333,596))
 # The shadow widens and loses contrast away from the finger base.
 fold=spot(638,578,53,16,-51)+.45*spot(597,609,48,14,-28)
 paint-=fold[...,None]*np.float32([7,13,11])
 tint(paint,(-7,-12,-10),4,(617,587),(645,559,655,539,675,530),
      (654,554,649,586,622,601),(597,616,559,633,541,652),
      (558,626,601,607,617,587))
 # Confine contact shading to the web just above the two rings.
 tint(paint,(-10,-14,-6),5,(564,720),(586,732,588,705,605,691),
      (596,716,611,713,641,721),(641,736),(624,733,612,743,600,745),(575,733))
 # The underside of each band casts a short soft shadow onto the finger.
 tint(paint,(-8,-16,-6),4,(667,728),(663,698,680,674,710,676),
      (685,686,675,702,675,733))
 tint(paint,(-9,-15,-7),4,(519,799),(528,760,559,757,582,770),
      (548,763,536,779,525,803))

def fingers(paint):
 # Narrow, cool reflected edges on the two fingers facing the flame.
 tint(paint,(8,12,5),4,(719,489),(729,428,715,334,751,295),
      (728,334,729,393,737,432),(734,480,729,498,715,516))
 tint(paint,(4,9,5),3.5,(650,634),(661,599,706,575,735,543),
      (749,528,771,501,805,483),(770,512,751,545,738,559),
      (704,581,669,608,650,634))
 tint(paint,(-6,-10,-7),5,(752,547),(785,554,773,602,738,629),
      (709,648),(746,610,769,567,752,547))
 # The two near fingers catch a little rim light at the bend.
 tint(paint,(9,15,9),4,(714,717),(747,693,765,704,804,727),
      (853,752),(799,734,772,707,714,717))
 tint(paint,(-6,-9,-5),4,(749,732),(742,739,742,750,741,758),
      (728,754),(730,744,739,732,749,732))
 tint(paint,(12,14,10),4,(581,797),(616,822,636,850,658,889),
      (625,859,615,836,581,797))
 tint(paint,(-6,-10,-6),4,(557,842),(569,829,581,825,594,827),
      (575,834,572,841,570,856))

def facets(paint):
 # Alternate light and dark triangular cuts inside the original ruby bands.
 for a,b,d in [((505,779),(519,759),(521,776)),((528,761),(545,752),(544,765)),
               ((545,752),(569,749),(555,761)),((568,749),(584,752),(582,765)),
               ((647,699),(657,682),(654,708)),((654,708),(665,715),(653,728)),
               ((665,675),(681,663),(685,673)),((681,663),(700,660),(698,671))]:
  tint(paint,(32,26,32),.46,a,b,d)
 for a,b,d in [((508,781),(520,776),(503,796)),((521,776),(519,759),(528,761)),
               ((544,765),(545,752),(555,761)),((555,761),(568,749),(571,761)),
               ((654,708),(657,683),(665,692)),((647,699),(654,708),(646,719)),
               ((658,681),(665,675),(665,692)),((685,673),(681,663),(698,671))]:
  tint(paint,(-16,-12,-81),.46,a,b,d)
 # Tiny bevels where the upper faces catch the light.
 tint(paint,(55,69,32),.5,(519,759),(532,746),(528,761))
 tint(paint,(46,42,56),.45,(545,752),(555,761),(547,759))
 tint(paint,(58,65,31),.5,(658,681),(665,675),(663,689))
 tint(paint,(41,31,48),.45,(681,663),(696,659),(685,666))

def tone():
 ink,bounce=creases()
 x,y=grid(1140,1040)
 def spot(u,v,r,q,angle=0):
  a=math.radians(angle)
  xx=(x-u)*math.cos(a)+(y-v)*math.sin(a); yy=-(x-u)*math.sin(a)+(y-v)*math.cos(a)
  return np.exp(-((xx/r)**2+(yy/q)**2))
 light=spot(488,680,100,60,20)+.5*spot(605,652,49,45)
 paint=-(ink+.38*blur(ink,2.7))[...,None]*np.float32([70,87,44])
 paint+=(light+1.35*bounce)[...,None]*np.float32([4.,6.,4.])
 palm(paint,spot)
 fingers(paint)
 facets(paint)
 sheen=.78*spot(558,613,120,66)+.55*spot(380,546,78,48)+.65*spot(738,448,31,54)
 sheen+=.52*spot(666,600,61,26,-40)+.35*spot(590,659,84,28,-28)
 glint=spot(660,686,9,14,37)+spot(536,749,11,5,-24)
 return paint,sheen,glint
