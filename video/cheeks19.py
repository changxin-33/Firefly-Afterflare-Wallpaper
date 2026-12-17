"""Rigid cheek and chin ink above the animated neck, below the face-framing
hair. Only the strip exposed behind the new silhouette samples the live
background. Motion of the eyes and moving highlights are not projected."""
from geom19 import *
def ease(z):
 z=np.clip(z,0.,1.)
 return z*z*(3.-2.*z)
def smoothstep(v,a,b):return ease((v-a)/(b-a))
def mix(a,b,t):
 return np.clip(a+(b.astype('f')-a)*t[:,:,None]+.5,0,255).astype('uint8')
# Measure the nonrigid part of the original outline in face coordinates.
pos=np.load('line18.npz')['pos'].copy()
pos[:,:41]=pos[:,41,None]
pos[:,909:]=pos[:,908,None]
# Edge offset relative to the neutral drawing, separated from the head motion.
delta=pos-pos[0]
delta=cv.GaussianBlur(delta,(29,1),4.5,borderType=cv.BORDER_REPLICATE)
delta=smooth(delta,.85).astype('f')
def nearest(x,y):
 # Project onto piecewise segments of the cheek boundary.
 l=np.zeros_like(x);p=np.full_like(x,1.e7)
 for k in range(0,len(u)-1,6):
  b=min(k+6,len(u)-1)
  r=line[k].astype('f');v=(line[b]-r).astype('f')
  h=np.clip(((x-r[0])*v[0]+(y-r[1])*v[1])/(v@v),0,1)
  d=(x-r[0]-h*v[0])**2+(y-r[1]-h*v[1])**2
  l=np.where(d<p,k+(b-k)*h,l);p=np.minimum(d,p)
 def curve(v):return np.interp(l,np.arange(len(u)),v).astype('f')
 nx,ny=[curve(q) for q in normal.T]
 d=(x-curve(line[:,0]))*nx+(y-curve(line[:,1]))*ny
 return l,d,nx,ny
roi=np.s_[283:640,247:737]
class Cheeks:
 def __init__(self,ref):
  self.ref=ref.copy()
  self.Y,self.X=np.mgrid[roi].astype('f')
  y,x=self.Y,self.X
  self.l,d,nx,ny=nearest(x,y)
  # Use the vertical and horizontal normals at the boundary, extending
  # them towards the hair and collar without driving the background.
  self.dist=d
  self.index=cv.GaussianBlur(self.l,(0,0),2.25)
  self.nx=cv.GaussianBlur(nx,(0,0),2.25)
  self.ny=cv.GaussianBlur(ny,(0,0),2.25)
  # At the left crossing the exposed red ink starts just under the hair.
  # On the right it runs under the pale lock, with blue hair behind it.
  self.cover=smoothstep(x,300,315)*smoothstep(y,384,392)
  self.cover*=smoothstep(d,-24,-12)*smoothstep(d,3.15,1.25)
  self.cover*=smoothstep(y,495,508)+(1-smoothstep(y,495,508))*smoothstep(x,330,355)
  root=smoothstep(x,523,602)*smoothstep(y,517,443)
  strength=smoothstep(x,280,311)*smoothstep(y,334,383)
  strength*=smoothstep(y,500,519)+(1-smoothstep(y,500,519))*smoothstep(x,316,359)
  strength*=smoothstep(d,-26-root*16,-7)
  strength*=smoothstep(d,28+root*49,5)
  # Limit the correction to the region between the cheek and the next
  # lock of hair. A broad falloff avoids a kink in the moving strand.
  self.strength=strength
  self.freeze=smoothstep(y,388,403)*smoothstep(y,474,453)*smoothstep(x,565,603)
  self.root=root
  self.zero=np.zeros_like(x)
 def apply(self,frame,n):
  mat=motion[n].astype('f')
  inv=cv.invertAffineTransform(mat)
  u=inv[0,0]*self.X+inv[0,1]*self.Y+inv[0,2]
  v=inv[1,0]*self.X+inv[1,1]*self.Y+inv[1,2]
  def at(d):
   return cv.remap(d,u-247,v-283,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
  correction=cv.remap(delta[n:n+1],self.index,self.zero,cv.INTER_LINEAR)
  # If a cheek extends over the clothing, that clothing simply continues
  # underneath. Positive corrections only fill newly uncovered pixels.
  scale=self.strength*correction
  scale*=1-(1-self.root)*smoothstep(correction,0,-4)*.94
  dx=at(scale*self.nx);dy=at(scale*self.ny)
  sx=self.X+dx*mat[0,0]+dy*mat[0,1]
  sy=self.Y+dx*mat[1,0]+dy*mat[1,1]
  background=cv.remap(frame,sx,sy,cv.INTER_CUBIC)
  ink=cv.remap(self.ref,u,v,cv.INTER_CUBIC)
  alpha=at(self.cover*(1-self.freeze*smoothstep(self.dist,1.0,2.65)))
  frame[roi]=mix(background,ink,alpha)
  return frame
if __name__=='__main__':
 rows=[]
 for n in [0,51,166,190,287,366,435,586,647]:
  file='snap18_%d.png'%n
  if Path(file).is_file():pic=cv.imread(file)
  else:pic=cv.warpAffine(cv.imread('local19_%d.png'%n),motion[n],(790,690),flags=cv.INTER_CUBIC)
  if not n:face=Cheeks(pic)
  pic=face.apply(pic,n)
  cv.imwrite('trial19_%d.png'%n,pic)
  f=cv.warpAffine(pic,motion[n],(790,690),flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP)
  t=np.hstack([f[442:602,237:397],f[314:474,535:695],f[460:620,448:608]])
  cv.putText(t,str(n),(4,18),0,.5,(0,200,200),1)
  rows.append(t)
 cv.imwrite('results19.png',np.vstack([np.hstack(rows[k:k+3]) for k in range(0,len(rows),3)]))
