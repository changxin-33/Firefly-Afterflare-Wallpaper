from light_blink import *
import sys,subprocess as sp
def pair(pic):return np.hstack([pic[113:273,38:238],pic[15:175,284:484]])
def inspect(images,cols,name,zoom=1):
 frames=[]
 for i,pic in images:
  img=pair(pic).copy()
  c.putText(img,str(i),(3,154),0,.48,(0,0,0),1,c.LINE_AA)
  frames.append(img)
 result=np.vstack([np.hstack(frames[j:j+cols]) for j in range(0,len(frames),cols)])
 c.imwrite(name+'.png',c.resize(result,None,fx=zoom,fy=zoom,interpolation=c.INTER_CUBIC))
def extract(ff,file,start,n):
 raw=sp.check_output([ff,'-v','error','-ss',str(start/60),'-i',file,'-vf','crop=580:320:302:1434,scale=in_color_matrix=bt709','-frames:v',str(n),'-pix_fmt','bgr24','-f','rawvideo','-'])
 return np.frombuffer(raw,np.uint8).reshape(-1,320,580,3)
if __name__=='__main__':
 for i in [597,605,604,599,601]:
  c.imwrite('ref18_%d.png'%i,c.resize(pair(align(i)),None,fx=4,fy=4,interpolation=c.INTER_CUBIC))
 for st in [168,476]:
  raw=extract(*sys.argv[1:],st,36)
  inspect([(st+j,f) for j,f in enumerate(raw)],4,'prev18_'+str(st))
 inspect([(k,align(k)) for k in [0,55,63,100,158,177,178,181,186,195,207,359,481,490,590,604]],4,'orig18')
