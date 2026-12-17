import numpy as np,cv2 as cv,sys,subprocess as sp
ff,src=sys.argv[1:3]
w,h=650,580
p=sp.Popen([ff,'-v','error','-i',src,'-an','-vf',f'crop={w}:{h}:1320:1000,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-frames:v','660','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
a=np.lib.format.open_memmap('right.npy',mode='w+',dtype=np.uint8,shape=(660,h,w,3))
for i in range(660):
 a[i]=np.frombuffer(p.stdout.read(w*h*3),np.uint8).reshape(h,w,3)
assert not p.wait()

for k,ids in enumerate([[0,75,130,341],[362,405,468,590]]):
 cv.imwrite(f'right{k}.png',np.vstack([np.hstack([a[i] for i in ids[j:j+2]]) for j in (0,2)]))
