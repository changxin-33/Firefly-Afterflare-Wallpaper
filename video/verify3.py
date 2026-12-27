import sys,subprocess as sp
import numpy as np,cv2 as cv
ff,video=sys.argv[1:3]
show_near='--hide-near-hand' not in sys.argv[3:]
def check_headband():
 # Measure the bow and the lower piping after removing head translation and tilt.
 raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-vf',
                      'crop=384:336:326:1170,extractplanes=y','-f','rawvideo','-'])
 frames=np.frombuffer(raw,np.uint8).reshape(660,336,384)
 points=np.float32([(70,198),(172,82),(165,180),(83,304),(269,66),(327,118)])
 p=points-points.mean(0)
 cols=np.arange(184,306)
 line=np.interp(cols,[184,199,219,249,269,305],[182,179,169,152,143,130])
 rows=np.rint(line).astype(int)+np.arange(-13,14)[:,None]
 profiles=[]
 centers=[]
 for n,frame in enumerate(frames):
  q,ok,_=cv.calcOpticalFlowPyrLK(frames[0],frame,points,None,winSize=(31,31),maxLevel=3)
  assert ok.all(), f'Missing headband landmark at frame {n}'
  centers.append(q.mean(0))
  theta=np.arctan2((p[:,0]*q[:,1]-p[:,1]*q[:,0]).sum(),(p*q).sum())
  a,b=np.cos(theta),np.sin(theta)
  r=np.float32([[a,-b],[b,a]])
  mat=np.column_stack((r,q.mean(0)-r@points.mean(0)))
  aligned=cv.warpAffine(frame,mat,(384,336),flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP)
  leaf=aligned[128:155,181:213].argmin(axis=1)
  piping=aligned[rows,cols].argmin(axis=0)
  profiles.append(np.r_[leaf,piping])
 drift=abs(np.array(profiles)-profiles[0])
 centers=np.array(centers)
 step=abs(centers-np.roll(centers,1,axis=0)).max()
 print('headband: leaf and piping deviation, max step',drift[:,:27].max(),drift[:,27:].max(),step)
 assert drift.max()<=2, f'Distorted headband at frame {drift.max(axis=1).argmax()}'
 assert step<2 and np.ptp(centers,axis=0)[1]>20, 'Headband jumped or stopped following the head'
check_headband()

def check_neck():
 # Match the band below the jaw without the thumb or the moving hair.
 raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-vf',
                      'crop=320:156:450:1770,extractplanes=y','-f','rawvideo','-'])
 frames=np.frombuffer(raw,np.uint8).reshape(660,156,320)
 ref=frames[0,81:130,85:174]
 offsets=[]
 for frame in frames:
  _,_,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(frame[:,:208],ref,cv.TM_CCOEFF_NORMED))
  offsets.append((x-85,y-81))
 dx,dy=np.array(offsets).T[:,:,None,None]
 n=np.arange(len(frames))[:,None,None]
 # Inspect perpendicular profiles on the lower arc and the upturned trim.
 pos=np.arange(382,443)
 line=np.interp(pos,[382,400,430,442],[616,622,628,630])
 row=np.rint(line).astype(int)[:,None]-510+dy
 col=pos[:,None]-320+dx
 arc=frames[n,row+np.arange(-5,6),col]
 pos=np.arange(597,631)
 line=np.interp(pos,[597,610,620,630],[481,476,472,467])
 row=pos[:,None]-510+dy
 col=np.rint(line).astype(int)[:,None]-320+dx
 trim=frames[n,row,col+np.arange(-5,6)]
 for name,p,shift in [('arc',arc,dy),('trim',trim,dx)]:
  contrast=np.minimum(p[:,:,0],p[:,:,-1]).astype(int)-p.min(axis=2)
  low=np.median(contrast,axis=1).min()
  offset=p.argmin(axis=2)-5
  trace=offset+shift[:,:,0]
  step=np.abs(trace-np.roll(trace,1,axis=0)).max()
  print('neck',name,'minimum contrast, deviation and step',low,abs(offset).max(),step)
  assert low>55 and abs(offset).max()<=3 and step<=3, f'Faded or unstable neck {name}'
 # Measure the exposed middle of each tapered stroke. Search across
 # the contour, using both flanks to reject the step in the jaw shadow.
 levels=np.arange(554,589)
 axis=np.interp(levels,[554,565,578,588],[576.3,573,570.3,569])
 row=levels[:,None]-510+dy
 col=np.rint(axis).astype(int)[:,None]-320+dx
 side=frames[n,row,col+np.arange(-12,13)]
 cols=np.arange(575,611)
 ridge=np.interp(cols,[575,590,610],[610.4,603,593.7])
 row=np.rint(ridge).astype(int)[:,None]-510+dy
 col=cols[:,None]-320+dx
 clavicle=frames[n,row+np.arange(-12,13),col]
 # Check the lower extension separately so the middle cannot mask
 # an early fade. The clavicle should stay much lighter.
 for name,strip,shift,low,high in [('neck side',side[:,:25],dx,10,42),
                                  ('neck base',side[:,25:],dx,9,38),
                                  ('clavicle',clavicle,dy,5,20)]:
  p=strip.astype(int)
  relief=np.minimum(p[:,:,:-8],p[:,:,8:])-p[:,:,4:-4]
  profile=np.median(relief,axis=1)
  contrast=profile.max(axis=1)
  offset=profile.argmax(axis=1)-8
  centre=offset+shift[:,0,0]
  step=abs(centre-np.roll(centre,1)).max()
  print(name,'contrast range, offset and step',contrast.min(),contrast.max(),abs(offset).max(),step)
  assert low<contrast.min() and contrast.max()<high, f'Faded or heavy {name} line'
  assert abs(offset).max()<=6 and step<=2, f'Discontinuous {name} line'
  if name=='clavicle':
   # Measure the visible arc on both sides, independent of the neck's
   # vertical motion. A flat mark can still pass the contrast test.
   height=np.rint(ridge)+relief.argmax(axis=2)-8
   rise=np.median(height[:,:12],axis=1)-np.median(height[:,-12:],axis=1)
   print('clavicle rise across 24 pixels',rise.min(),rise.max())
   assert rise.min()>=8 and rise.max()<=15, 'Clavicle does not follow raised shoulder'
check_neck()

# At preview scale a half-pixel shift can hide a fine ink line.
# Match the full-resolution knot and project its motion into the preview.
raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-vf',
                     'crop=374:316:734:1668,extractplanes=y','-f','rawvideo','-'])
detail=np.frombuffer(raw,np.uint8).reshape(660,316,374)
shoulder=detail[:,40:]
# Anchor the silver curl just before it meets the upper strap.
# Along the slanted lower edge, vertical minima alone can also
# pick up the two ribbon outlines and the tip of the moving bow.
root=17+detail[:,17:48,40:44].argmin(axis=1).mean(axis=1)
col=np.arange(48,70)
offset=np.interp(col,[48,54,62,69],[5.5,10,15.8,20])
expected=np.rint(root[:,None]+offset).astype(int)
row=np.arange(len(detail))[:,None]
search=expected[:,:,None]+np.arange(-5,6)
strip=detail[row[:,:,None],search,col[:,None]].astype('f')
# Estimate one offset across the short arc to reject the vertical ink.
shift=np.median(strip,axis=1).argmin(axis=1)-5
fit=expected+shift[:,None]
local=detail[row[:,:,None],fit[:,:,None]+np.arange(-1,2),col[:,None]]
# Weight the centre column more heavily so the slanted neighbours
# cannot pull the fitted edge away from its local minimum.
edge=fit+cv.GaussianBlur(local.astype('f'),(1,5),0).argmin(axis=2)-1
dark=detail[row[:,:,None],edge[:,:,None]+np.arange(-1,2),col[:,None]].min(axis=2).astype('f')
above=detail[row,edge-4,col]
below=detail[row,edge+4,col]
contrast=np.median(np.minimum(above,below)-dark,axis=1)
step=np.abs(edge-np.roll(edge,1,axis=0)).max()
bend=np.abs(np.diff(edge,axis=1)).max()
print('silver hair over strap: minimum contrast, max step, column step',contrast.min(),step,bend)
assert contrast.min()>18, f'Band crosses silver hair at frame {contrast.argmin()}'
assert step<=3 and bend<=3, 'Discontinuous hair over strap'
bow=shoulder[0,78:112,52:80]
# Anchor on the junction of the crease and frill, beyond the ribbon.
lining_ref=shoulder[0,174:204,173:208]
# The dark fastening and pleats are sewn into the sleeve. Unlike the
# floating white strap they must stay aligned with the opening.
trim_marks=[('clasp',301,124,53,46),('ruffle',172,183,39,32)]
trim_drift=[]
p=sp.Popen([ff,'-v','error','-xerror','-i',video,'-an','-vf','scale=432:960:flags=area:in_color_matrix=bt709','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
seq=[0,70,124,180,252,318,397,490,659]
stills=[]; v=[]; differences=[]
wings=[]; fringe=[]
lock=np.full(660,np.nan)
sleeve_fade=np.empty((660,2,3))
knot=np.full((660,2),np.nan)
# Track the garment separately. The bow floats beyond the shoulder
# and the lower ribbon curves down and right, inside the arm fold.
garment=np.full_like(knot,np.nan)
rows=np.arange(139,201)
centre=np.interp(rows+268,np.arange(400,471,10),[76.9,81.7,86.8,92.2,98,104.1,110.6,117.6])
def smooth(v):
 v=np.clip(v,0,1)
 return v*v*(3-2*v)
free=smooth((256-rows)/124)
tail=smooth((rows-117)/96)
band_edges=np.full((660,len(rows),2),np.nan)
# In the 432x960 preview, measure both pupils relative to the nose.
landmarks=np.float32([[24,57],[89,32],[72,71]])
gaze=np.full((660,2,2),np.nan,dtype='f')
# Measure the narrow cyan falloff separately from diffuse spill. Compare
# two bands of midtones outside each bright silhouette at preview scale.
def edge_glow(roi,levels):
 b,g,r=cv.split(roi.astype('i2'))
 core=(b>231)&(g>173)&(g-r>38)
 d=cv.distanceTransform(np.uint8(~core),cv.DIST_L2,5)
 mid=(r<160)&(r>50)
 near=(d>=2)&(d<=3.5)&mid
 far=(d>=7)&(d<10)&mid
 if near.sum()>=30 and far.sum()>=30:
  levels.append(np.median((g-r)[near])-np.median((g-r)[far]))

wing_light=[]; fire_light=[]
sky_levels=[]
lens=432*960*3
for n in range(660):
 f=np.frombuffer(p.stdout.read(lens),np.uint8).reshape(960,432,3)
 if n in seq:stills.append(cv.resize(f,(180,400),interpolation=cv.INTER_AREA))
 if n==0:first=f
 else:differences.append(cv.absdiff(f,prev).mean())
 prev=f
 # Follow the soft transition in the two gaps between the fingers.
 # Compare the cloth, its rim and the adjacent sky in red to exclude
 # the blue light of the flame. The upper gap is narrower.
 for i,(cx,cy,width) in enumerate(((363,552,8),(398,633,24))):
  strip=f[cy-2:cy+2,:,2]
  inside,rim,sky=[np.median(strip[:,p:p+4]) for p in (cx-width,cx-2,cx+6)]
  sleeve_fade[n,i]=inside,rim,sky
  assert 3<inside-rim<26 and abs(rim-sky)<15, f'Broken sleeve fade at frame {n}'
 # The embroidered hem should retain a little blue above the sky.
 hem=f[702:708,342:348].mean(axis=(0,1))
 assert 43<hem[0]<65 and hem[0]-hem[1]>23 and hem[2]<35, f'Lost drape at frame {n}'
 # At x=280 the silver lock passes over the shoulder. Exclude frames
 # where a wing or the flame can hide the edge, but check the seam.
 if n<70 or n>=390:
  bright=f[479:508,279:281,1].mean(axis=1)>150
  turn=f[466:503,307:340,1]>150
  lock[n]=bright.argmax() if bright.sum()>=3 and turn.sum()>95 else -1
  # Track the white bow independently of the moving silver lock.
  # Sample the bare shoulder, turned lining and outer fold with the shoulder
  # motion removed. The flame can cover these areas in mid-loop.
  region=shoulder[n]
  _,score,_,(mx,my)=cv.minMaxLoc(cv.matchTemplate(region,bow,cv.TM_CCOEFF_NORMED))
  assert score>.74, f'Lost shoulder bow at frame {n}'
  knot[n]=mx-52,my-78
  _,score,_,(lx,ly)=cv.minMaxLoc(cv.matchTemplate(region[148:209,166:212],lining_ref,cv.TM_CCOEFF_NORMED))
  assert score>.75, f'Lost shoulder lining at frame {n}'
  garment[n]=lx-7,ly-26
  for name,x,y,w,h in trim_marks:
   ref=shoulder[0,y:y+h,x:x+w]
   sample=region[y-24:y+h+6,x-10:x+w+8]
   _,quality,_,(tx,ty)=cv.minMaxLoc(cv.matchTemplate(sample,ref,cv.TM_CCOEFF_NORMED))
   assert quality>.85, f'Lost sleeve {name} at frame {n}'
   trim_drift.append(np.abs([tx-10,ty-24]-garment[n]).max())
  # Use the measured bow and garment displacement to centre a
  # search on the ink. Allow for the delayed bend near the free end.
  t=2*np.pi*n/660
  lag=3.8*(np.sin(3*t-1.62)+np.sin(1.62))+1.1*(np.sin(5*t-.9)+np.sin(.9))
  tilt=.039*(np.sin(3*t-.8)+np.sin(.8))
  drift=knot[n]+(garment[n]-knot[n])*(1-free[:,None])
  u=np.rint(centre+drift[:,0]-free*tilt*(rows-95)+tail*lag).astype(int)
  row=np.rint(rows+drift[:,1]+free*tilt*(centre-65)).astype(int)
  for j,side in enumerate((-1,1)):
   offsets=side*np.arange(3,17)
   strip=region[row[:,None],u[:,None]+offsets]
   # Average along the ribbon tangent to isolate each ink line.
   response=cv.blur(strip.astype('f'),(1,7),borderType=cv.BORDER_REPLICATE)
   edge=u+offsets[response.argmin(axis=1)]
   # The tangent fit can land on the antialiased fringe. Measure
   # contrast at the local ink minimum, keeping the fitted position
   # for the width and motion checks below.
   ink=region[row[:,None],edge[:,None]+np.arange(-1,2)].min(axis=1)
   contrast=region[row,u].astype(int)-ink
   assert contrast.min()>20, f'Faded left shoulder strap at frame {n}'
   band_edges[n,:,j]=edge
  if show_near:
   # The join must remain hidden beneath the palm.
   gx,gy=garment[n].astype(int)
   lower=region[260+gy:267+gy,71+gx:87+gx]
   assert np.median(lower,axis=1).min()>180, f'Visible dress seam at frame {n}'
  dx,dy=np.rint(.3*garment[n]).astype(int)
  skin=f[532+dy:537+dy,254+dx:259+dx].mean(axis=(0,1))
  # The former lining position now shows the upper arm. Check the
  # three surfaces separately to catch any overlap or uncovered gap.
  arm=f[549+dy:554+dy,273+dx:278+dx].mean(axis=(0,1))
  lining=f[532+dy:538+dy,314+dx:320+dx].mean(axis=(0,1))
  velvet=f[558+dy:564+dy,304+dx:310+dx].mean(axis=(0,1))
  silver=f[563+dy:567+dy,286+dx:290+dx].mean(axis=(0,1))
  assert skin[2]>230 and skin[1]>200 and skin[0]-skin[1]<30, f'Covered shoulder at frame {n}'
  assert arm[2]>230 and arm[1]>200 and arm[0]-arm[1]<30, f'Covered upper arm at frame {n}'
  assert 35<lining[0]-lining[1]<70 and lining[2]-velvet[2]>65, f'Lost turned lining at frame {n}'
  assert silver[0]>silver[2]+15 and silver[1]-velvet[1]>85, f'Lost silver pleats at frame {n}'
  # The upper sleeve should retain its folds without bright, high-
  # contrast ridges behind the foreground hand.
  folds=f[574+dy:587+dy,285+dx:310+dx]
  contrast=cv.cvtColor(folds,cv.COLOR_BGR2GRAY).std()
  assert 9<contrast<22, f'Unexpected sleeve contrast at frame {n}'
  # The near palm covers the wrist and cuff in the two-hand render.
  if not show_near:
   wrist=f[615+dy:620+dy,274+dx:279+dx].mean(axis=(0,1))
   # Measure the curved sleeve edge relative to the lining.
   trim=f[615+dy:620+dy,298+dx:303+dx].mean(axis=(0,1))
   sleeve=f[628+dy:633+dy,309+dx:314+dx].mean(axis=(0,1))
   assert trim[0]-trim[2]>16 and trim[1]-sleeve[1]>100, f'Lost silver cuff trim at frame {n}'
   profile=f[625+dy:630+dy,273+dx:308+dx,1].mean(axis=0)
   cuff=273+np.argmax(profile<155)
   assert wrist[2]>wrist[0] and wrist[1]>185, f'Purple shading on wrist at frame {n}'
   assert wrist[1]-sleeve[1]>60 and sleeve[0]>sleeve[2], f'Lost cuff at frame {n}'
   assert 288<=cuff<=293, f'Cuff shifted relative to the shoulder at frame {n}'
 if show_near:
  # Check both magenta settings independently of their specular glints.
  for cx,cy in ((284,656),(317,640)):
   b,g,r=cv.split(f[cy-15:cy+10,cx-11:cx+10].astype('i2'))
   assert ((r-g>80)&(r>146)&(b>55)).sum()>25, f'Missing ring at frame {n}'
 else:
  # The dark sleeve or sky should remain visible in the single-hand proof.
  for cx,cy in ((346,529),(387,571),(398,680),(321,733)):
   assert f[cy-3:cy+3,cx-3:cx+3,2].mean()<115, f'Near hand visible at frame {n}'
 eyes=f[435:517,110:231].astype('i2')
 v.append(((eyes[:,:,0]-eyes[:,:,2]>30)&(eyes[:,:,0]>200)).sum())
 if not (167<n<199 or 477<n<506):
  face=cv.cvtColor(f[435:535,110:231],cv.COLOR_BGR2GRAY)
  if n==0:reference=face
  points,ok,_=cv.calcOpticalFlowPyrLK(reference,face,landmarks,None,winSize=(11,11),maxLevel=2)
  assert ok.all(), f'Lost eye or nose landmark at frame {n}'
  gaze[n]=points[:2]-points[2]
 if 86<=n<=105:
  # Even with folded wings, the cyan butterfly should stay visible over the hair.
  b,g,r=cv.split(f[503:561,249:350].astype('i2'))
  wings.append(int(((g-r>38)&(b>186)&(g>155)).sum()))
 if 90<=n<=140:
  edge_glow(f[502:569,250:330],wing_light)
 if 94<=n<=140:
  # Look for a broad cyan fringe beyond the wing pixels. Leave three
  # preview pixels for thin tips, antialiasing and separate sparks.
  b,g,r=cv.split(f[500:563,245:319].astype('i2'))
  core=(b>233)&(g>165)&(g-r>32)
  outside=cv.dilate(core.astype('uint8'),np.ones((7,7),'uint8'))==0
  fringe.append(np.count_nonzero(outside&(g-r>23)&(b>152)&(g>109)))
 # A dark patch beyond the raised finger stays clear of both the
 # ascending butterflies and their trails. Ignore isolated stars.
 if 125<=n<=360:
  sky_levels.append(np.median(f[524:552,362:383],axis=(0,1)))
 if 150<=n<=325:
  edge_glow(f[537:592,263:334],fire_light)
  # One fold to the right and one beneath the flame stay out of its
  # silhouette. Check that the bright centre is still present as well.
  for patch in (f[571:583,318:331],f[582:589,285:310]):
   b,g,r=cv.split(patch.astype('i2'))
   assert np.median(g-r)<10, f'Blue wash on rear sleeve at frame {n}'
  b,g,r=cv.split(f[544:573,268:295].astype('i2'))
  assert np.count_nonzero((b>235)&(g>200)&(g-r>20))>140, f'Missing flame at frame {n}'
assert p.stdout.read()==b'' and p.wait()==0
sky_delta=np.array(sky_levels)-np.median(first[524:552,362:383],axis=(0,1))
sky_luma=sky_delta@np.array([.0722,.7152,.2126])
sky_step=np.abs(np.diff(sky_luma)).max()
print('sky behind flame: peak luma change, max step',abs(sky_luma).max(),sky_step)
assert abs(sky_luma).max()<8 and sky_step<5, 'Background lit up or flickered during the flame'
assert np.max(sky_delta[:,1]-sky_delta[:,2])<10, 'Cyan wash behind the flame'
print('clasp and ruffle maximum drift relative to shoulder',max(trim_drift))
assert max(trim_drift)<=2, 'Fastening or pleats sliding on the shoulder'
sleeve_step=np.abs(sleeve_fade-np.roll(sleeve_fade,1,axis=0)).max()
print('sleeve fade: median cloth, rim and sky, max step',np.median(sleeve_fade,axis=0),sleeve_step)
assert sleeve_step<=10, 'Flickering sleeve fade'
missing=np.flatnonzero(lock<0)
assert not missing.size, f'Missing right curl at frame {missing[0]}'
travel=np.nanmax(lock)-np.nanmin(lock)
step=np.nanmax(np.abs(lock-np.roll(lock,1)))
print('right curl travel and max step in preview pixels',travel,step)
assert 11<=travel<=19 and step<=2, 'Right curl is frozen or discontinuous'
bow_step=np.nanmax(np.abs(knot-np.roll(knot,1,axis=0)))
side,rise=np.ptp(knot[np.isfinite(knot[:,0])],axis=0)
print('left shoulder bow travel and max step in source pixels',side,rise,bow_step)
relative=knot-garment
sway=np.ptp(relative[np.isfinite(relative[:,0])],axis=0)
print('bow motion relative to lining',sway)
assert 10<=sway[0]<=19 and 6<=sway[1]<=14 and bow_step<=2, 'Frozen or discontinuous bow'
centres=band_edges.mean(axis=2)
# A floating end should bend relative to the bow as well as the sleeve.
swing=centres[:,-5:].mean(axis=1)
arc=swing-knot[:,0]
drift=swing-garment[:,0]
print('end travel relative to bow and trim',np.nanmax(arc)-np.nanmin(arc),np.nanmax(drift)-np.nanmin(drift))
assert np.nanmax(arc)-np.nanmin(arc)>5 and np.nanmax(drift)-np.nanmin(drift)>5, 'Rigid ribbon end'
outward=centres[:,-5:].mean(axis=1)-centres[:,:5].mean(axis=1)
print('strap travel towards screen right',np.nanmin(outward),np.nanmax(outward))
assert np.nanmin(outward)>24 and np.nanmax(outward)<44, 'Strap turned away from bodice'
width=band_edges[:,:,1]-band_edges[:,:,0]
jump=np.nanmax(np.abs(band_edges-np.roll(band_edges,1,axis=0)))
bend=np.nanmax(np.abs(np.diff(band_edges,axis=1)))
print('left strap edge spacing and max step',np.nanmin(width),np.nanmax(width),jump)
assert np.nanmin(width)>=12 and np.nanmax(width)<=26 and jump<=3 and bend<=3, 'Broken left shoulder strap'
assert min(wings)>=200, f'Butterfly obscured at frame {86+np.argmin(wings)} ({min(wings)} cyan pixels)'
print('wing fringe pixels, mean and maximum',np.mean(fringe),max(fringe))
assert np.mean(fringe)<25 and max(fringe)<115, 'Halo around the incoming butterfly'
for label,levels,minimum in [('wings',wing_light,35),('flame',fire_light,160)]:
 assert len(levels)>=minimum, f'Lost {label} glow samples'
 strength=np.median(levels)
 print(label,'median cyan falloff',strength)
 assert 10<strength<32, f'Unexpected glow strength around {label}'
# Catch jumps across a short crossfade, excluding the two intentional blinks.
drift=np.linalg.norm(gaze-np.roll(gaze,4,axis=0),axis=2).max(axis=1)
peak=np.nanargmax(drift)
assert drift[peak]<.7, f'Pupil jump near frame {peak} ({drift[peak]:.2f} preview pixels in 4 frames)'
# Decode only the seven small tracking windows in full-resolution luma.
# All coordinates below are relative to the hand plate at (400,1440).
if show_near:
 # Use the nail edge below the passing butterfly, clear of its glow.
 marks=[(80,540),(770,302),(924,458),(950,844),(680,1068),(546,748),(658,694)]
 crops=''.join(f'[s{i}]crop=80:104:{x+360}:{y+1376}[c{i}];' for i,(x,y) in enumerate(marks))
 filters='extractplanes=y,split=7'+''.join(f'[s{i}]' for i in range(7))+';'+crops
 filters+=''.join(f'[c{i}]' for i in range(7))+'hstack=inputs=7'
 raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-filter_complex',
                      filters,'-f','rawvideo','-'])
 windows=np.frombuffer(raw,np.uint8).reshape(660,104,7,80)
 motion=np.empty((7,660,2),int)
 for i in range(7):
  ref=windows[0,41:87,i,19:61]
  for n,roi in enumerate(windows[:,:,i,:]):
   _,score,_,(mx,my)=cv.minMaxLoc(cv.matchTemplate(roi,ref,cv.TM_CCOEFF_NORMED))
   assert score>.9 and ref.std()>8, f'Lost near hand marker {i} at frame {n}'
   motion[i,n]=mx-19,my-41
 step=np.abs(motion-np.roll(motion,1,axis=1)).max()
 travel=np.ptp(motion,axis=1)
 drift=np.ptp(motion,axis=0).max()
 print('near fingertips and rings: max step',step,'relative drift',drift,'travel',travel.tolist())
 assert step<=2 and drift<=3, 'Near fingers or rings separating'
 assert np.all((travel[:,1]>=20)&(travel[:,1]<=26)), 'Near hand motion missing'
# Include the folded hand and the moving strap in one full-resolution patch.
raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-vf',
                     'crop=330:380:436:1820,extractplanes=y','-f','rawvideo','-'])
chest=np.frombuffer(raw,np.uint8).reshape(660,380,330)
def magnify(tile):
 return cv.resize(tile,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC)

# The index and little fingertips are behind the middle and ring
# fingers even in the single-hand proof. Track the visible edge of the
# proximal index phalanx only when the near thumb is out of the way.
patches=[('thumb',225,65,40,40),('middle',107,216,32,26),('ring',130,247,31,25)]
if not show_near:
 patches.append(('index',198,155,44,33))
tips=[]
for name,x,y,w,h in patches:
 # Match the thin line at half-pixel intervals. An integer search can
 # miss the peak as a curved nail moves across pixel boundaries.
 region=chest[:,y-33:y+h+7,x-13:x+w+8]
 ref=magnify(region[0])[66:66+2*h,26:26+2*w]
 offsets=[]
 for n,frame in enumerate(region):
  roi=magnify(frame)
  _,score,_,(mx,my)=cv.minMaxLoc(cv.matchTemplate(roi,ref,cv.TM_CCOEFF_NORMED))
  assert score>=.9 and roi[my:my+2*h,mx:mx+2*w].std()>=6, f'Lost folded {name} contour at frame {n}'
  offsets.append((mx/2-13,my/2-33))
 tips.append(offsets)
tips=np.array(tips)
drift=np.ptp(tips,axis=0).max()
step=np.abs(tips-np.roll(tips,1,axis=1)).max()
travel=np.ptp(tips[:,:,1],axis=1)
print('folded hand max step',step,'relative drift',drift,'vertical travel',travel)
assert step<=3 and drift<=2, 'Folded fingers jump or separate'
assert travel.min()>=20, 'The folded hand should follow the chest'
# Follow the original underarm crease down to the first white pleat.
# The upper end is fine and the shadow deepens toward the ruffle.
rise=-tips[0,:,1,None]/25.45
level=np.arange(293,386,2)
centre=np.interp(level,[293,311,320,355,385],[91,99,105,136,163])
rows=np.rint(level-20-30*rise).astype(int)
cols=np.rint(centre-36-9*rise).astype(int)
strip=chest[np.arange(len(chest))[:,None,None],rows[:,:,None],cols[:,:,None]+np.arange(-8,9)].astype(int)
crease=cols+strip.argmin(axis=2)-8
contrast=np.minimum(strip[:,:,0],strip[:,:,-1])-strip.min(axis=2)
tip=contrast[:,:10].mean(axis=1)
base=contrast[:,-10:].mean(axis=1)
step=np.abs(crease-np.roll(crease,1,axis=0)).max()
print('underarm: minimum contrast at top and bottom, max step',tip.min(),base.min(),step)
assert tip.min()>25 and (base>tip+15).all(), 'Lost taper of underarm crease'
assert contrast.min()>12 and np.abs(crease-cols).max()<=4, 'Broken underarm line'
assert step<=3, 'Underarm line moved abruptly'
# The crease below the bow follows the upper arm down and right.
# Stay above the lining and skip frames obscured by the flame.
visible=np.flatnonzero(np.isfinite(knot[:,0]))
dx,dy=garment[visible].astype(int).T
# The strap stays on the chest side, leaving one continuous fold.
levels=np.arange(414,457)
centre=np.interp(levels,[410,420,430,440,450,460],[454.7,459.8,466.2,473.9,483,493.8])
rows=levels-268+dy[:,None]
cols=np.rint(centre).astype(int)-334+dx[:,None]
samples=shoulder[visible[:,None,None],rows[:,:,None],cols[:,:,None]+np.arange(-5,6)].astype(int)
contrast=np.minimum(samples[:,:,0],samples[:,:,-1])-samples.min(axis=2)
track=np.full((len(knot),len(levels)),np.nan)
track[visible]=cols+samples.argmin(axis=2)-5
span=track[visible,-1]-track[visible,0]
step=np.nanmax(abs(track-np.roll(track,1,axis=0)))
print('right underarm: horizontal span, weakest contrast, maximum step',span.min(),span.max(),contrast.min(),step)
assert span.min()>=29 and span.max()<=37, 'Right crease should run down towards the elbow'
assert contrast.min()>20 and abs(track[visible]-cols).max()<=3, 'Missing right underarm crease'
assert step<=2, 'Discontinuous right underarm crease'
# Compare the two slopes near the dress, away from the knot.
strap_slope=(centres[visible,-1]-centres[visible,-31])/30
crease_slope=(track[visible,-1]-track[visible,-31])/30
angle=np.rad2deg(abs(np.arctan(strap_slope)-np.arctan(crease_slope)))
print('strap and underarm maximum angle difference',angle.max())
assert strap_slope.min()>.35 and angle.max()<20, 'Strap diverges from the arm fold'
# The silver pleat must occlude the end, including when the ribbon
# swings furthest towards the elbow. Track the continuous dark hem.
x=np.arange(115,146)
y=np.rint(228-.68*(x-115)).astype(int)
columns=x+dx[:,None]
samples=shoulder[visible[:,None,None],y[None,:,None]+dy[:,None,None]+np.arange(-4,5),columns[:,:,None]]
rim=samples.argmin(axis=2)-4
print('ruffle over strap: maximum error and lightest ink',abs(rim).max(),samples.min(axis=2).max())
assert abs(rim).max()<=3 and samples.min(axis=2).max()<105, 'Ribbon end visible over silver pleats'
# Track both strap edges between the moving hair and thumb.
strip=chest[:,78:146,:14]
first_line=strip.argmin(axis=1)
near=np.abs(np.arange(68)[None,:,None]-first_line[:,None,:])<=12
second_line=np.where(near,255,strip).argmin(axis=1)
edges=np.sort([first_line,second_line],axis=0)
gap=edges[1]-edges[0]
step=np.abs(edges-np.roll(edges,1,axis=1)).max(axis=(0,2))
bend=np.abs(np.diff(edges,axis=2)).max(axis=(0,2))
print('strap max frame step',step.max(),'max column step',bend.max(),'edge spacing',gap.min(),gap.max())
bad=(step>3)|(bend>3)|(gap.min(axis=1)<17)|(gap.max(axis=1)>25)
if bad.any():
 raise ValueError(f'Discontinuous shoulder strap at frame {np.flatnonzero(bad)[0]}')
print('seam vs typical',cv.absdiff(first,prev).mean(),np.median(differences),max(differences))
print(np.percentile(v,[0,5,10,50,90,100]))
print('eyes at previous blink points:',[(i,int(v[i])) for i in [63,181,359,490,601]])
print('blinks',np.where(np.diff(np.r_[False,np.array(v)<np.median(v)*.72,False].astype(int)))[0]/60)
cv.imwrite('storyboard.png',np.vstack([np.hstack(stills[j:j+3]) for j in (0,3,6)]))
