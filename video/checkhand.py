import cv2 as c, numpy as np,sys,subprocess as sp
from pathlib import Path
def grid(f,a,b,w,h,k=2):
 p=c.resize(f[b:b+h,a:a+w],(w*k,h*k),interpolation=c.INTER_CUBIC)
 for x in range(0,w,20):
  for y in range(0,h,20):
   i=x*k;j=y*k
   c.drawMarker(p,(i,j),(20,152,220),0,5,1)
   if x%100==0 or y%100==0:c.putText(p,str(a+x) if y%100==0 else str(b+y),(i,j+9),0,.32,(10,120,206),1,c.LINE_AA)
 return p
def get(ff,video):
 p=sp.Popen([ff,'-v','error','-i',video,'-vf','crop=1040:1140:400:1440,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-pix_fmt','bgr24','-an','-f','rawvideo','-'],stdout=sp.PIPE)
 a=np.lib.format.open_memmap('hcache.npy',mode='w+',dtype=np.uint8,shape=(660,1140,1040,3))
 for i in range(len(a)):a[i]=np.frombuffer(p.stdout.read(1140*1040*3),np.uint8).reshape(1140,1040,3)
 assert p.wait()==0
 for name,box in zip(['thumb','finger','rings','last'],[(40,440,680,400),(600,240,400,440,3),(440,580,560,360),(440,760,320,360,3)]):
  c.imwrite('grid'+name+'.png',grid(a[0],*box))
 t=np.float32([[60,541],[130,554],[235,565],[338,511],[555,572],[503,790],[643,724],[708,565],[770,277],[921,462],[938,831],[677,1054],[411,726],[394,567]])
 data=[]
 r=c.cvtColor(a[0],c.COLOR_BGR2GRAY)
 for i in range(0,660,3):
  q,ok,e=c.calcOpticalFlowPyrLK(r,c.cvtColor(a[i],c.COLOR_BGR2GRAY),t,None,winSize=(39,39),maxLevel=4)
  data.append(q-t)
 for pt,d in zip(t,np.array(data).transpose(1,0,2)):print(pt,np.percentile(d,[2,98],axis=0).round(1).tolist(),np.ptp(d[130:],axis=0).round(2))
if __name__=='__main__':get(*sys.argv[1:])
