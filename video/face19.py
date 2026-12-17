import numpy as np,cv2 as cv,subprocess as sp,sys
from pathlib import Path
cv.setNumThreads(4)
# f19 coordinate axes, origin (130, 1260) in 1440x3200 output
points=np.float32([(476,502),(513,481),(478,426),(467,402),(526,377),(420,346),(360,287),(536,206),(580,377),(607,386),(610,411),(592,461),(560,509),(511,575),(448,566),(385,550),(340,532),(314,518),(295,506),(346,497),(365,473),(313,457),(293,426),(273,400),(263,568),(298,556),(636,427),(639,361),(641,295),(216,506),(166,392),(226,415),(478,394),(552,364),(487,236),(379,364),(311,262),(584,218),(450,169),(569,123)])
names='mouthL mouthR nose bangs1 bangs2 bangs3 browL browR tuftR cheekR1 cheekR2 cheekR3 chinR chin jaw1 jaw2 jaw3 jaw4 leftIntersection leftShort leftFine thinBaseL innerL leftRoot leftOuter neckL rightOuter sideR sideR2 sideL sideL2 sideL3 bangEnd bangHead eyeR eyeL leftBrowEdge rightBrowEdge head part'.split()
def smooth(q,s=2.5):
 k=np.arange(-int(s*3),int(s*3)+1);w=np.exp(-.5*(k/s)**2)
 return np.sum([np.roll(q,i,axis=0)*v for i,v in zip(k,w/w.sum())],axis=0)
def get(ff,file):
 p=sp.Popen([ff,'-v','error','-xerror','-i',file,'-vf','crop=790:690:130:1260,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
 for n in range(660):
  f=np.frombuffer(p.stdout.read(790*690*3),np.uint8).reshape(690,790,3)
  yield n,f
 assert not p.stdout.read() and not p.wait()
def measure(ff,file,suffix):
 ds=[];es=[]
 for n,f in get(ff,file):
  g=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
  if n==0:ref=g
  q,st,e=cv.calcOpticalFlowPyrLK(ref,g,points,None,winSize=(35,35),maxLevel=3,minEigThreshold=.000001)
  ds.append(q-points);es.append(e.ravel())
  if n in [0,25,51,65,87,106,135,146,167,205,271,338,402,464,495,527,550,589,630,659]:cv.imwrite('snap%s_%d.png'%(suffix,n),f)
 D=np.array(ds);E=np.array(es)
 np.savez('face%s.npz'%suffix,d=D,e=E)
 return D,E
def analyze(D,E):
 sel=[0,1,2,3,4,5,6,7,32,33]
 shift=np.median(D[:,sel],axis=1)
 resid=D-shift[:,None]
 print('Global',np.percentile(shift,[1,99],axis=0))
 for j,k in enumerate(names):
  def short(t):return ' '.join('%5.1f'%z for z in t)
  print('%2d %-16s'%(j,k),short(np.percentile(resid[:,j],[2,98],axis=0).ravel()),' at65,135,464,527',short(resid[[65,135,464,527],j].ravel()),'err95',int(np.percentile(E[:,j],95)))
 print('nose shift',shift[[0,65,135,205,464,527]])
 for k in [0,6,7,13,17,18,19,24,26]:
  print(names[k],(np.argmax(resid[:,k],axis=0)),np.argmin(resid[:,k],axis=0))
if __name__=='__main__':
 analyze(*measure(*sys.argv[1:]))
