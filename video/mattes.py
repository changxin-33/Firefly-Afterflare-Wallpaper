from stabilize import *
import cv2 as c
def path(first,*curves):
 pts=[first];t=np.linspace(0,1,64)[:,None]
 for k in curves:
  if len(k)==2:pts.append(k);continue
  a,b,d=np.array(k).reshape(3,2)
  pts.extend(((1-t)**3*pts[-1]+3*t*(1-t)**2*a+3*t*t*(1-t)*b+t**3*d)[1:])
 return np.float32(pts)
def mask(shape,lines):
 k=5
 a=np.zeros((shape[0]*k,shape[1]*k),np.uint8)
 for l in lines:c.fillPoly(a,[np.int32(np.round(l*k+2))],255)
 return c.resize(a,shape[:2][::-1],interpolation=c.INTER_AREA).astype('f')/255
def blur(a,r):return c.GaussianBlur(a,(0,0),r)
def trace(p,points,color,w):
 c.polylines(p,[np.int32(points*16)],False,color,w,c.LINE_AA,4)
def left(shape):
 main=path((357,74),(370,112,367,138,363,181),(358,229,327,266,286,286),
 (243,284,211,262,173,231),(133,197,98,180,77,189),
 (51,198,51,219,51,270),(59,263),
 (61,216,67,193,91,200),(120,205,144,234,173,253),
 (141,248,92,274,64,292),(49,301,47,308,49,327),
 (48,310,53,300,73,295),(107,284,139,289,178,300),
 (242,324,278,327,355,273),(395,238,428,153,418,84),(357,74))
 # tucked strand & narrow highlight
 low=path((354,273),(324,287),(300,326,256,384,181,393),
 (214,392,245,382,264,378),(319,356,334,320,354,273))
 slim=path((423,89),(424,156,418,204,397,249),(381,284,361,315,321,331),(403,304,434,192,436.5,89))
 long=path((-20,532),(75,602,174,628,366,630),(367,658),(245,663,131,657,-20,635))
 return mask(shape,[main,low,slim]),mask(shape,[long])
def right(shape):
 curl=path((202,137),(219,169),(235,199,239,223,240,228),
 (233,239,215,250,204,245),(212,252,222,253,240,242),
 (239,255,228,272,224,283),(228,281,239,275,247,260),
 (239,273,227,279,219,290),(243,291,259,283,269,277),
 (302,260,309,218,320,182),(317,116),(202,137))
 tail=path((284,145),(291,190,292,258,263,279),
 (272,295,293,301,311,313),(331,327,338,337,353,346),
 (363,352,377,359,383,371),(393,392),(405,370),(413,366),
 (414,320,379,232,342,171),(313,133))
 wisp=path((137,199),(136,220),(123,273,166,348,196,349),
 (210,351,235,351,248,347),(209,349,194,344,184,339),
 (146,286,170,218,174,185),(137,199))
 return mask(shape,[curl,tail]),mask(shape,[wisp])
def inpaint(f,m,r=3):
 hole=c.dilate(np.uint8(m>.12),np.ones((2*r+1,2*r+1),'uint8'))
 plate=c.inpaint(f,hole,5,c.INPAINT_NS)
 return mix(plate,blur(plate,2.2),blur(hole.astype('f'),1.4))
def part(f,m):
 # discard any remaining subpixel fringe outside the contour
 a=blur(m,.57)
 core=np.uint8(m<.58)
 pad=c.dilate(1-core,np.ones((7,7),'uint8'))*core
 rgb=c.inpaint(f,pad,2,c.INPAINT_NS)
 return np.dstack((rgb,a*255)).round().astype('uint8')
def lplate(f,m,b):
 p=inpaint(f,m,3)
 x,y=grid(*m.shape)
 # shoulder silhouette through both occlusions
 for i,j,xs,ys in [(280,322,[282,273,266,263],[280,296,310,322]),(359,385,[258,258,259,262],[359,370,376,385])]:
  pts=path((xs[0],ys[0]),tuple(np.stack((xs[1:],ys[1:]),axis=-1).ravel()))
  edge=ramp(y,pts[:,1],pts[:,0])

  # continue fabric and skin shading along the ink line
  a=warp(f,x-edge+(283 if i==280 else 258),np.full_like(x,i-5))
  d=warp(f,x-edge+(262 if i==280 else 263),np.full_like(x,j+3))
  z=mix(a,d,s((y-i)/(j-i)))
  z=mix(z,np.broadcast_to([49,13,53],z.shape),s((2.1-abs(x-edge))/1.35))
  p=mix(p,z,s((y-i+1)/6)*s((j-y+1)/5)*s((15-abs(x-edge))/9))
 # white trim crossing behind the long silver lock
 g=p.copy()
 white=path((349,168),(379,139,394,148,415,171),(429,184),(425,204),(403,185),(383,162,369,174,349,181))
 g=mix(g,np.broadcast_to([238,213,206],g.shape),mask(m.shape,[white]))
 trace(g,path((349,164),(377,137,393,146,415,171),(430,186)),(109,65,96),1)
 trace(g,path((349,181),(380,161,385,163,403,184),(426,204)),(100,58,89),1)
 # Restore the strap across its full width
 top=path((338,173),(381,142,390,141,412,166),(429,184,450,193,469,222))
 bottom=path((338,187),(377,162,387,160,407,183),(431,208,452,211,459,239))
 q=mask(m.shape,[np.vstack([top,bottom[::-1]])])
 g=blur(p,3)
 g=mix(g,np.broadcast_to([241,218,221],g.shape),q)
 trace(g,top,(109,65,96),1)
 trace(g,bottom,(108,67,103),1)
 p=mix(p,g,s((x-352)/9)*s((457-x)/21)*s((y-117)/24)*s((229-y)/12))
 # plain fabric above strap (the small floating lock is supplied by the original)

 uv=warp(f,np.full_like(x,325),np.minimum(y,162+0*y))
 m0=s((x-268)/8)*s((387-x)/16)*s((183-y-.52*(x-307))/8)
 p=mix(p,uv,m0)
 # remove the corner of the small lock where the cloth is exposed
 uv=warp(f,0*x+325,np.minimum(y,163+0*y))
 uv=mix(uv,warp(f,0*x+292,np.maximum(y,191+0*y)),s((y-162)/32))
 p=mix(p,uv,s((x-262)/6)*s((327-x-.82*(y-175))/5)*s((y-128)/15)*s((202-y)/14))
 # Reconnect the edge of the cloth underneath the loop.
 shore=path((44,281),(51,265,64,264,83,238))
 trace(p,shore,(81,48,78),1)
 edge1=path((102,215),(114,203,131,191,159,185))
 line=ramp(x,edge1[:,0],edge1[:,1])
 bg=warp(f,x,np.minimum(line-23,173+0*x))
 fg=mix(np.broadcast_to(np.uint8([151,86,126]),p.shape),np.broadcast_to(np.uint8([191,104,160]),p.shape),s((x-104)/50))
 area=s((x-99)/12)*s((155-x)/17)*s((14-abs(y-line))/9)
 p=mix(p,mix(bg,fg,s((y-line+1.25)/2.5)),area)
 # continuation of the outer contour
 g=p.copy()
 trace(g,path((326,178),(345,164,366,138,363,112)),(58,18,49),2)
 p=mix(p,g,s((y-115)/12)*s((171-y)/10))

 # shoulder ink continuity
 edge0=path((259,345),(257,361,259,378,264,390))
 trace(p,edge0,(54,14,47),2)

 # reconnect the seam in the dark fabric under the loose blue strand
 u=np.arange(m.shape[1])
 edge=ramp(u,[0,30,60,90,120,150,180,210,240,270,300,330,363],[542,561,578,592,603,613,620,625,628,630,631,631,631])
 end=ramp(u,[0,60,120,180,240,300,363],[637,645,652,657,660,660,658])
 band=s((y-edge+3)/3)*s((end+3-y)/3)*s((364-x)/7)
 a=blur(warp(f,x,y*0+edge-10),2);d=blur(warp(f,x,y*0+end+9),2)
 q=mix(a,d,s((y-edge)/(end-edge)))
 p=mix(p,q,s((y-edge+10)/7)*s((end+8-y)/7)*s((364-x)/7))
 return p,band
def rplate(f,m,b):
 p=inpaint(f,np.maximum(m,b),2)
 x,y=grid(*m.shape)
 # restore the boundary where the tucked hair disappears beneath the ruffle
 g=p.copy()
 trace(g,path((346,335),(361,350,372,384,378,399)),(70,39,73),1)
 p=mix(p,g,s((y-339)/7)*s((397-y)/9))
 return p
if __name__=='__main__':
 from roto import L,R
 for name,f,gen in [('left',L[0,:,:650],left),('right',R[0],right)]:
  m,b=gen(f.shape)
  if name=='left': p,b=lplate(f,m,b)
  else:p=rplate(f,m,b)
  c.imwrite(name+'_clean.png',p)
  for j,t in enumerate([m,b]):c.imwrite(name+str(j)+'_alpha.png',part(f,t))
  matte=mix(np.full_like(f,131),f,np.maximum(m,b))
  c.imwrite(name+'_cut.png',np.hstack([matte,p]))
