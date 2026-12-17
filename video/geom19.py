from face19 import *
# The nose and mouth, plus stable details next to the eyes. Excludes tips of
# the moving hair, eyelids, eyelashes, neck, pendant and jawline.
def fit(D):
 idx=[0,1,2,4,19,20,21,33,36]
 w=np.float64([1,1,2,1.2,.65,.7,.85,.8,.7]);w/=w.sum()
 src=points[idx]
 middle=(src*w[:,None]).sum(0)
 v=src-middle
 B=np.stack([-v[:,1],v[:,0]],axis=1)
 angle=((D[:,idx]*B)*w[None,:,None]).sum((1,2))/(w*(v**2).sum(1)).sum()
 r=smooth(np.clip(angle,-.019,.019),2.6)
 ct=np.cos(r);st=np.sin(r)
 mat=np.array([[ct,-st],[st,ct]]).transpose(2,0,1)
 ds=smooth(np.sum(w[None,:,None]*D[:,idx],axis=1),1.6)
 offset=middle+ds-np.einsum('ijk,k->ij',mat,middle)
 return np.concatenate([mat,offset[:,:,None]],axis=2)
motion=fit(np.load('face18.npz')['d'])
marks=np.float64([(289,498),(300,505.5),(310,512),(320,518.1),(330,524.3),(340,530),(350,535),(360,539.7),(370,544),(380,547.7),(390,550.8),(400,553.9),(410,556.5),(420,559.1),(430,561.4),(440,563.5),(450,565.4),(460,567.5),(470,569.2),(480,571.2),(490,572.9),(500,574.9),(506,575.7),(510,575.5),(514,574.2),(517,572),(520,568.8),(530,556.3),(540,543),(550,530.3),(560,517),(570,504),(576,495),(583,485),(589,475),(594,465),(598.5,455),(602,445),(605.3,435),(607.8,425),(609.8,415),(610.9,405),(611.5,395),(611.6,385),(611,375),(610,365)])
# Uniform arc length spacing for subpixel profile sampling.
def build(f):
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(f,axis=0),axis=1))]
 u=np.arange(0,arc[-1],.5)
 a=np.stack([np.interp(u,arc,k) for k in f.T],axis=1)
 a=cv.GaussianBlur(a,(1,33),3,borderType=cv.BORDER_REPLICATE)
 v=np.gradient(a,axis=0)
 normals=np.array([-v[:,1],v[:,0]]).T
 normals/=np.linalg.norm(normals,axis=1)[:,None]
 return u,a,normals
u,line,normal=build(marks)
def project(mat,x):
 return x@mat[:,:2].T+mat[:,2]
def profile(img,M):
 taps=np.arange(-20,20.01,.25)
 coords=project(M,line[:,None]+taps[None,:,None]*normal[:,None])
 strip=cv.remap(img,coords.astype('f'),None,cv.INTER_CUBIC)
 B,G,R=cv.split(strip.astype('f'))
 # Skin is light on the inside. Both adjoining highlights and hair are
 # darker than the skin but have less red saturation than the jaw ink.
 score=(.86*R+.12*B-1.63*G)+.32*(np.roll(G,14,axis=1)-G)
 score-=.055*taps[None,:]**2
 score=cv.GaussianBlur(score,(7,11),1.7)
 peak=np.argmax(score,axis=1)
 idx=np.arange(len(u))
 weight=np.maximum(0,score-score[idx,peak,None]+66)**1.6
 weight*=abs(peak[:,None]-np.arange(len(taps)))<8
 loc=np.sum(weight*taps,axis=1)/np.maximum(.01,weight.sum(1))
 return loc,score[idx,peak]
def scan(ff,file,name):
 r=[];qual=[]
 for n,f in get(ff,file):
  h,k=profile(f,motion[n]);r.append(h);qual.append(k)
 r=np.float64(r);qual=np.float64(qual)
 np.savez('line'+name+'.npz',pos=r,qual=qual)
def report(name):
 z=np.load('line'+name+'.npz')
 O=z['pos'];Q=z['qual']
 print('min-max tilt',np.degrees(np.arcsin(motion[:,1,0])).min(),np.degrees(np.arcsin(motion[:,1,0])).max())
 for j in range(0,len(u),30):
  low,high=np.percentile(O[:,j],[.5,99.5])
  k=Q[:,j]
  print('%3d %3d %3d | %5.2f to %5.2f | @%3d,%3d | gray %.1f - %.1f'%(u[j],*line[j],low,high,O[:,j].argmin(),O[:,j].argmax(),k.min(),k.mean()))
if __name__=='__main__':
 scan(*sys.argv[1:]);report(sys.argv[-1])
