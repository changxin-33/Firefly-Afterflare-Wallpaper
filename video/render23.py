from portrait import *
from headband import Headband
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import clean23, portrait20, cheeks19, whole17, time, blink18 as soft, animate as st
show_near='--hide-near-hand' not in sys.argv[4:]
cv.setNumThreads(1)
prepare()
start=time.time()
dest=Path(dest)
dest.mkdir(exist_ok=True)
def render():

 dec=sp.Popen([ff,'-v','error','-ss','0','-i',src,'-an','-vf',f'crop={W}:2160:{X}:0,scale=in_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int','-frames:v','660','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
 enc=sp.Popen([ff,'-hide_banner','-v','warning','-f','rawvideo','-pix_fmt','bgr24','-s','1440x3200','-r','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_inp,format=yuv420p,setsar=1/1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:v','libx264','-profile:v','high','-level:v','5.2','-preset','medium','-threads','10','-crf','16','-maxrate','39M','-bufsize','50M','-g','180','-movflags','+faststart','-y','whole23.mp4'],stdin=sp.PIPE)

 retouch=clean23.Satin()
 left=right=hand=jaw=detail=band=None
 def produce(n,raw):
  nonlocal left,right,hand,jaw,detail,band
  source=np.frombuffer(raw,np.uint8).reshape(2160,W,3)
  frame=source.copy()
  if n==0:band=Headband(source)
  band.apply(frame,n)
  if soft.params(n):
   patch=frame[880:1200,1040-X:1620-X]
   patch[:]=soft.adjust(patch,n)
  if n==0: left=st.Left(frame[1180:,:650]);right=st.Right(frame[1000:1580,582:1232])
  frame[1180:,:650],strand=left.apply(frame[1180:,:650],n)
  frame[1000:1580,582:1232]=right.background(frame[1000:1580,582:1232],n)
  if n==0:hand=whole17.Hand(frame[885:2025,400:])
  plate,fg,alpha=hand.apply(frame[885:2025,400:],n,True,show_near)
  cyan=retouch.apply(plate,n,strand,right,source[885:2025,400:])
  frame[885:2025,400:]=whole17.mix(plate,fg,alpha) if show_near else plate
  # Isolate the cheek contour after the foreground locks have been animated.
  face=frame[705:1395,130:920]
  if n==0:jaw=cheeks19.Cheeks(face)
  jaw.apply(face,n)
  # Restore the neck and eyebrows in their own spaces after the jaw,
  # retaining foreground bangs, animated eyes and the hand.
  region=frame[705:1605,130:1070]
  if n==0:detail=portrait20.Portrait(region.copy(),show_near)
  detail.apply(region,n)
  if show_near:retouch.finish(frame[885:2025,400:],n,cyan)
  return process(frame,n)
 def send(n,out):
  enc.stdin.write(memoryview(out))
  if n%30==0: print(n,round(time.time()-start,2),flush=True)
 # Initialise all layers on the original neutral pose, then process each
 # time sample independently. Emit in numeric order into one continuous GOP stream.
 send(0,produce(0,dec.stdout.read(W*2160*3)))
 with ThreadPoolExecutor(max_workers=4) as executor:
  todo=deque()
  for n in range(1,660):
   todo.append((n,executor.submit(produce,n,dec.stdout.read(W*2160*3))))
   if len(todo)>=7:
    index,work=todo.popleft()
    send(index,work.result())
  for index,work in todo:send(index,work.result())
 enc.stdin.close()
 assert dec.wait()==0 and enc.wait()==0
 print('Done',time.time()-start)
render()
