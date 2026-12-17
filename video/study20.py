from geom19 import motion,cv,np,sys,sp
def get20(ff,video):
 # Origin in full output: (130, 1260)
 proc=sp.Popen([ff,'-v','error','-xerror','-i',video,'-vf','crop=940:900:130:1260,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
 for i in range(660):
  f=np.frombuffer(proc.stdout.read(940*900*3),np.uint8).reshape(900,940,3)
  yield i,f
 assert not proc.stdout.read() and not proc.wait()
def aligned(f,n):
 return cv.warpAffine(f,motion[n],(940,900),flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP)
seq=[0,33,65,106,137,166,180,201,237,263,288,330,358,366,405,437,464,490,527,566,587,615,650,659]
def pair(f):
 return np.hstack([f[242:377,177:407],f[148:283,440:670]])
def plate(f):
 return f[435:757,150:775]
def montage(pics,cols,s,name):
 rows=np.vstack([np.hstack(pics[j:j+cols]) for j in range(0,len(pics),cols)])
 cv.imwrite(name+'.png',cv.resize(rows,None,fx=s,fy=s,interpolation=cv.INTER_AREA if s<1 else cv.INTER_CUBIC))
if __name__=='__main__':
 ff,file,post=sys.argv[1:];faces=[];necks=[]
 for i,f in get20(ff,file):
  if i not in seq:continue
  q=aligned(f,i)
  cv.imwrite('n'+post+'_'+str(i)+'.png',f)
  b=pair(q);c=plate(q).copy()
  for t in [b,c]:cv.putText(t,str(i),(5,20),0,.6,(0,230,255),1,cv.LINE_AA)
  faces.append(b);necks.append(c)
 montage(faces,3,1,'brows'+post)
 montage(necks[:12],3,.8,'neckA'+post)
 montage(necks[12:],3,.8,'neckB'+post)
