from key import *
def ease(t):
 t=np.clip(t,0.,1.)
 return t*t*(3.-2.*t)
# Each row follows the upper lashes in one aligned drawing.
ids=[597,605,604,599,601]
poses=[align(i) for i in ids]
left=np.array([
 [203,195,185,177,168,162,157,155,155,156,160,165,176],
 [205,204,198,190,183,179,175,172,171,171,173,176,182],
 [205,209,205,202,199,196,193,190,188,187,186,186,187],
 [201,208,212,214,214,213,212,211,209,207,204,200,195],
 [207,212,218,223,227,230,231,230,227,222,216,207,195]])
right=np.array([
 [113,96,85,75,68,63,61,60,61,62,62,58,50],
 [111,102,94,88,83,79,77,76,76,77,75,69,59],
 [120,114,108,104,100,96,93,90,87,84,81,75,67],
 [125,123,120,118,115,112,109,105,101,97,92,85,73],
 [124,128,131,133,133,132,129,125,120,112,101,91,78]])
def curve(k):
 ll=np.interp(X[0],np.arange(80,201,10),left[k])
 rr=np.interp(X[0],np.arange(330,451,10),right[k])
 return np.where(X[0]<260,ll,rr)[None,:].astype('f')
curves=[curve(i) for i in range(5)]
blendx=(ease((X-66)/27)*ease((216-X)/32)+ease((X-324)/26)*ease((451-X)/34)).astype('f')
def eyelids(value):
 if value<=0:return poses[0]
 if value>=1:return poses[-1]
 pos=np.interp(value,[0,.245,.505,.76,1],np.arange(5))
 k=int(pos)
 t=pos-k
 mid=curves[k]*(1-t)+curves[k+1]*t
 diff=Y-mid
 fade=blendx*ease((np.where(diff>0,36,54)-np.abs(diff))/np.where(diff>0,31,49))
 def warp(j):
  return c.remap(poses[j],X,(Y+(curves[j]-mid)*fade).astype('f'),c.INTER_CUBIC)
 # Prefer the already drawn iris under the moving upper lid.
 prev,nxt=warp(k).astype('f'),warp(k+1).astype('f')
 top=ease((-diff-2)/12)
 bottom=ease((diff-2)/8)
 w=ease((t-.5)*1.42+.5+top*.17-bottom*.32)
 return np.clip(prev+(nxt-prev)*w[...,None]+.5,0,255).astype('uint8')
def matte():
 l=ellipse(140,196,103,79)
 r=ellipse(386,100,87,82)
 return ease((1.25-np.minimum(l,r))/.54).astype('f')
alpha=matte()
intervals=[(51,74),(156,215),(348,371),(467,518),(589,614)]
def params(i):
 for a0,b in intervals:
  if a0<=i<=b:
   return ease(min(i-a0,b-i)/6)
 return 0.
def close(i):
 # Soft close, brief rest, slightly longer reopening.
 for a0,b,d,e in [(169,179,185,200),(478,487,491,505)]:
  if a0<=i<=e:
   return ease((i-a0)/(b-a0))*ease((e-i)/(e-d))
 return 0
def matrices():
 ms={}
 for begin,end in intervals:
  ns=np.arange(begin-3,end+4)
  vals=np.array([motion(i)[0] for i in ns])
  weights=np.array([1,3,6,8,6,3,1])/28
  for i in range(begin,end+1):
   m=np.sum(vals[i-begin:i-begin+7]*weights[:,None,None],axis=0)
   ms[i]=m
 return ms
mats=matrices()
def adjust(raw,i):
 weight=params(i)
 if not weight:return raw
 m=mats[i]
 lid=eyelids(close(i))
 layer=c.warpAffine(lid,m,(580,320),flags=c.INTER_CUBIC)
 mask=c.warpAffine(alpha,m,(580,320),flags=c.INTER_LINEAR)[:,:,None]*weight
 return np.clip((layer.astype('f')-raw)*mask+raw+.5,0,255).astype('uint8')
if __name__=='__main__':
 out=[]
 for i in [63,168,169,171,173,175,181,359,482,490,500,601]:
  img=adjust(a[i],i)
  out.append(img[30:290,30:490])
 c.imwrite('checkeye.jpg',np.vstack([np.hstack(out[i:i+4]) for i in range(0,len(out),4)]),[c.IMWRITE_JPEG_QUALITY,97])
