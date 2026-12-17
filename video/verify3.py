import sys,subprocess as sp
import numpy as np,cv2 as cv
ff,video=sys.argv[1:]
p=sp.Popen([ff,'-v','error','-xerror','-i',video,'-an','-vf','scale=432:960:flags=area:in_color_matrix=bt709','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
seq=[0,70,124,180,252,318,397,490,659]
stills=[]; v=[]; differences=[]
lens=432*960*3
for n in range(660):
 f=np.frombuffer(p.stdout.read(lens),np.uint8).reshape(960,432,3)
 if n in seq:stills.append(cv.resize(f,(180,400),interpolation=cv.INTER_AREA))
 if n==0:first=f
 else:differences.append(cv.absdiff(f,prev).mean())
 prev=f
 eyes=f[435:517,110:231].astype('i2')
 v.append(((eyes[:,:,0]-eyes[:,:,2]>30)&(eyes[:,:,0]>200)).sum())
assert p.stdout.read()==b'' and p.wait()==0
print('seam vs typical',cv.absdiff(first,prev).mean(),np.median(differences),max(differences))
print(np.percentile(v,[0,5,10,50,90,100]))
print('eyes at previous blink points:',[(i,int(v[i])) for i in [63,181,359,490,601]])
print('blinks',np.where(np.diff(np.r_[False,np.array(v)<np.median(v)*.72,False].astype(int)))[0]/60)
cv.imwrite('storyboard.png',np.vstack([np.hstack(stills[j:j+3]) for j in (0,3,6)]))
