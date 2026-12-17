import cv2 as c, numpy as np
a=np.load('eye.npy',mmap_mode='r')
g=[c.cvtColor(i,c.COLOR_BGR2GRAY) for i in a]
ref=601
Y,X=np.mgrid[:320,:580].astype('f')
def ellipse(x,y,rx,ry):
 return ((X-x)/rx)**2+((Y-y)/ry)**2
dist=np.minimum(ellipse(143,201,106,77),ellipse(382,102,100,80))
mask=((dist>1.15)&(X<463)&(X>35)&(Y>15)&(Y<307)).astype('uint8')
pts=c.goodFeaturesToTrack(g[ref],400,.0008,7,mask=mask)
def motion(i):
 p,status,error=c.calcOpticalFlowPyrLK(g[ref],g[i],pts,None,winSize=(23,23),maxLevel=3,minEigThreshold=.00001)
 valid=((error<12)&(status>0)).ravel()
 m,ok=c.estimateAffinePartial2D(pts[valid],p[valid],ransacReprojThreshold=1.4)
 return m,ok.sum()
if __name__=='__main__':
 print(len(pts))
 out=[]
 for i in [0,59,64,166,181,202,359,474,490,510,601]:
  m,n=motion(i)
  print(i,n,m.round(4))
  f=c.warpAffine(a[i],m,(580,320),flags=c.INTER_CUBIC|c.WARP_INVERSE_MAP)
  out.append(f)
 out.append(a[601])
 c.imwrite('aligned.png',np.vstack([np.hstack(out[j:j+3]) for j in range(0,len(out),3)]))
