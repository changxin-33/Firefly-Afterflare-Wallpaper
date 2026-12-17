from portrait import *
p=sp.Popen([ff,'-v','error','-i',src,'-an','-vf','crop=580:320:1040:880,scale=in_color_matrix=bt709','-frames:v','660','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
a=np.frombuffer(p.stdout.read(),np.uint8).reshape(-1,320,580,3)
np.save('eye.npy',a)
def stamp(i):
 img=cv.resize(a[i],(152,84),interpolation=cv.INTER_AREA)
 cv.putText(img,str(i),(1,17),0,.5,(0,0,0),2)
 cv.putText(img,str(i),(1,17),0,.5,(255,255,255),1)
 return img
cv.imwrite('eyes.jpg',np.vstack([np.hstack([stamp(i+j) for j in range(0,60,5)]) for i in range(0,660,60)]))
print(p.wait())
