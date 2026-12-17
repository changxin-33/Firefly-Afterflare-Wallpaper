import numpy as np,cv2 as cv,sys,subprocess as sp
ff,src=sys.argv[1:3]
w,h=760,760
p=sp.Popen([ff,'-v','error','-i',src,'-an','-vf',f'crop={w}:{h}:738:1180,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-frames:v','660','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
a=np.lib.format.open_memmap('left.npy',mode='w+',dtype=np.uint8,shape=(660,h,w,3))
for i in range(660):
 a[i]=np.frombuffer(p.stdout.read(w*h*3),np.uint8).reshape(h,w,3)
assert not p.wait()
def thumb(n):
 f=cv.resize(a[n][:680,:550],(352,435),interpolation=cv.INTER_AREA)
 cv.putText(f,str(n),(8,35),0,1,(255,255,255),2)
 return f
cv.imwrite('left.jpg',np.vstack([np.hstack([thumb(i+j) for j in range(0,75,15)]) for i in [0,75,150]]),[cv.IMWRITE_JPEG_QUALITY,97])
