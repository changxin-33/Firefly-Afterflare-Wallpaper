from portrait import *
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import clean23, portrait20, cheeks19, whole17, time, blink18 as soft, animate as st
cv.setNumThreads(4)

def take(n):
 global retouch,left,right,hand,jaw,detail
 raw=sp.check_output([ff,'-v','error','-ss',str(n/60),'-i',src,'-vf','crop=1440:2160:738:0,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-an','-frames:v','1','-pix_fmt','bgr24','-f','rawvideo','-'])
 if n==0:retouch=clean23.Satin()
 frame=np.frombuffer(raw,np.uint8).reshape(2160,W,3)
 if soft.params(n):
  frame=frame.copy()
  patch=frame[880:1200,1040-X:1620-X]
  patch[:]=soft.adjust(patch,n)
 if n==0: left=st.Left(frame[1180:,:650]);right=st.Right(frame[1000:1580,582:1232])
 if not frame.flags.writeable:frame=frame.copy()
 frame[1180:,:650]=left.apply(frame[1180:,:650],n)
 frame[1000:1580,582:1232]=right.apply(frame[1000:1580,582:1232],n)
 if n==0:hand=whole17.Hand(frame[885:2025,400:])
 plate,fg,alpha=hand.apply(frame[885:2025,400:],n,True)
 cyan=retouch.apply(plate,n)
 frame[885:2025,400:]=whole17.mix(plate,fg,alpha)
 # Isolate the cheek contour after the foreground locks have been animated.
 face=frame[705:1395,130:920]
 if n==0:jaw=cheeks19.Cheeks(face)
 jaw.apply(face,n)
 # Restore the neck and eyebrows in their own spaces after the jaw,
 # retaining foreground bangs, animated eyes and the hand.
 region=frame[705:1605,130:1070]
 if n==0:detail=portrait20.Portrait(region.copy())
 detail.apply(region,n)
 retouch.finish(frame[885:2025,400:],n,cyan)
 cv.imwrite('proof23_%d.png'%n,frame[1105:1685,280:1170])
 if n in (0,192,465):
  f=frame[664:1909,215:1409]
  cv.imwrite('context23_%d.png'%n,cv.resize(f,(719,750),interpolation=cv.INTER_AREA))
 return frame[1225:1665,440:1100]
frames=[take(n) for n in [0]+list(map(int,sys.argv[4:]))]
if len(frames)%2==0:cv.imwrite('stage23.png',np.vstack([np.hstack(frames[j:j+2]) for j in range(0,len(frames),2)]))
