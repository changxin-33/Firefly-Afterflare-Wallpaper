import cv2 as c,numpy as np
from stabilize import *
L=np.load('left.npy',mmap_mode='r');R=np.load('right.npy',mmap_mode='r')
def tiled(f,a,b,w,h,k=3):
 p=c.resize(f[b:b+h,a:a+w],(w*k,h*k),interpolation=c.INTER_CUBIC)
 for x in range(0,w,20):
  for y in range(0,h,20):
   i=x*k+1;j=y*k+1
   c.drawMarker(p,(i,j),(48,152,255),0,6,1)
   if x%100==0 or y%100==0:c.putText(p,str(a+x) if y%100==0 else str(b+y),(i,j+11),0,.34,(20,96,196),1,c.LINE_AA)
 return p
if __name__=='__main__':
 c.imwrite('lg.png',tiled(L[0],0,0,480,420))
 c.imwrite('rg.png',tiled(R[0],100,60,340,360))
 c.imwrite('bg.png',tiled(L[0],0,480,400,260))
 for a,p in [(L,[[370,100],[407,117],[318,171],[104,210],[320,320],[135,290],[189,368],[231,404],[454,174],[421,71],[335,90],[235,122],[200,60],[72,121],[272,101],[149,301],[319,362],[63,409],[150,460]]),(R,[[184,131],[264,167],[134,235],[205,344],[224,281],[364,342],[379,403],[437,261],[268,53],[312,126],[210,103],[341,180],[322,322],[405,309],[407,424],[169,58]])]:
  t=np.float32(p)
  d=np.stack([c.calcOpticalFlowPyrLK(a[0],a[i],t,None,winSize=(29,29),maxLevel=4)[0]-t for i in [66,141,341,401,460,544,594,659]])
  for pt,j in zip(p,d.transpose(1,0,2)):print(pt,j.round().astype(int).tolist())
