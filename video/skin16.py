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
 # Two short, low-contrast accents, no lines or shading across the joints.
 stroke((437,555),(430,579,415,600,383,611),1.7,.275)
 stroke((542,703),(550,675,559,649,581,631),1.45,.21)
 def scale(a):
  return blur(c.resize(a,(w,h),interpolation=c.INTER_AREA).astype('f')/255,.71)
 return scale(ink),scale(bounce)
def tone():
 ink,bounce=creases()
 x,y=grid(1140,1040)
 def spot(u,v,r,q,angle=0):
  a=math.radians(angle)
  xx=(x-u)*math.cos(a)+(y-v)*math.sin(a); yy=-(x-u)*math.sin(a)+(y-v)*math.cos(a)
  return np.exp(-((xx/r)**2+(yy/q)**2))
 # Soft volumes on the thenar pad and centre of the palm.
 shadow=spot(487,630,68,80,15)+.36*spot(434,588,42,15,-46)
 light=spot(363,544,68,34,11)+.48*spot(592,640,40,36)
 paint=-(ink+.38*blur(ink,2.7))[...,None]*np.float32([70,87,44])
 paint-=shadow[...,None]*np.float32([3.,5.6,2.5])
 paint+=(light+.55*bounce)[...,None]*np.float32([4.,7.,4.])
 sheen=spot(558,613,120,66)+.35*spot(380,546,65,46)+.6*spot(738,448,31,54)
 glint=spot(660,686,9,14,37)+spot(536,749,11,5,-24)
 return paint,sheen,glint
