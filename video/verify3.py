import sys,subprocess as sp
import numpy as np,cv2 as cv
ff,video=sys.argv[1:3]
show_near='--hide-near-hand' not in sys.argv[3:]
# At preview scale a half-pixel shift can hide a fine ink line.
# Match the full-resolution knot and project its motion into the preview.
raw=sp.check_output([ff,'-v','error','-xerror','-i',video,'-an','-vf',
                     'crop=146:268:734:1668,extractplanes=y','-f','rawvideo','-'])
detail=np.frombuffer(raw,np.uint8).reshape(660,268,146)
shoulder=detail[:,40:]
# Inspect the moving lower edge across the white band. The strip is
# above the bow and to the left of the flame even at maximum lift.
join=detail[:,17:63,53:64].astype('f')
edge=join.argmin(axis=1)
row=np.arange(len(edge))[:,None]
col=np.arange(edge.shape[1])
assert edge.min()>=4 and edge.max()<len(join[0])-4, 'Missing hair over shoulder strap'
dark=join[row,edge,col]
above=join[row,edge-4,col]
below=join[row,edge+4,col]
contrast=np.median(np.minimum(above,below)-dark,axis=1)
step=np.abs(edge-np.roll(edge,1,axis=0)).max()
bend=np.abs(np.diff(edge,axis=1)).max()
print('silver hair over strap: minimum contrast, max step, column step',contrast.min(),step,bend)
assert contrast.min()>18, f'Band crosses silver hair at frame {contrast.argmin()}'
assert step<=3 and bend<=3, 'Discontinuous hair over strap'
bow=shoulder[0,49:159,34:131]
p=sp.Popen([ff,'-v','error','-xerror','-i',video,'-an','-vf','scale=432:960:flags=area:in_color_matrix=bt709','-pix_fmt','bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
seq=[0,70,124,180,252,318,397,490,659]
stills=[]; v=[]; differences=[]
wings=[]; fringe=[]
lock=np.full(660,np.nan)
sleeve_edges=np.empty((660,2),int)
knot=np.full((660,2),np.nan)
# The lower band runs down and out towards the bodice on screen right.
# Search either side of its centre for the two ink lines, not the lining.
rows=np.arange(157,209)
centre=np.rint(np.interp(rows,[157,182,208],[71,75,79])).astype(int)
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
lens=432*960*3
for n in range(660):
 f=np.frombuffer(p.stdout.read(lens),np.uint8).reshape(960,432,3)
 if n in seq:stills.append(cv.resize(f,(180,400),interpolation=cv.INTER_AREA))
 if n==0:first=f
 else:differences.append(cv.absdiff(f,prev).mean())
 prev=f
 # Follow the sleeve edge in the gaps between the near fingers.
 # Red separates the cloth from the cyan glow on the adjacent sky.
 for i,(cx,cy) in enumerate(((363,552),(398,633))):
  strip=f[cy-2:cy+2,cx-6:cx+6,2].mean(axis=0)
  assert strip[:3].mean()>63 and strip[-3:].mean()<55, f'Lost outer sleeve at frame {n}'
  sleeve_edges[n,i]=cx-6+np.argmax(strip<59)
 # The dark embroidered hem extends below the horizontal finger.
 hem=f[702:708,342:348].mean(axis=(0,1))
 assert hem[0]>60 and hem[0]-hem[1]>27 and hem[2]<70, f'Lost drape at frame {n}'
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
  assert score>.82, f'Lost shoulder bow at frame {n}'
  knot[n]=mx-34,my-49
  u=centre+mx-34
  row=rows+my-49
  for j,side in enumerate((-1,1)):
   offsets=side*np.arange(3,15)
   strip=region[row[:,None],u[:,None]+offsets]
   edge=u+offsets[strip.argmin(axis=1)]
   contrast=region[row,u].astype(int)-region[row,edge]
   assert contrast.min()>20, f'Faded left shoulder strap at frame {n}'
   band_edges[n,:,j]=edge
  if show_near:
   # Just above the palm, the satin between the two strap outlines
   # must stay clear of the transverse seam. Follow the bow's motion.
   lower=region[my+166:my+177,mx+43:mx+50]
   assert np.median(lower,axis=1).min()>180, f'Visible dress seam at frame {n}'
  dx,dy=np.rint(.3*knot[n]).astype(int)
  # The facing has moved out from under the silver lock. Its old
  # position should now show the warm shoulder to the right of the bow.
  skin=f[532+dy:537+dy,266+dx:271+dx].mean(axis=(0,1))
  lining=f[551+dy:556+dy,278+dx:283+dx].mean(axis=(0,1))
  outer=f[551+dy:556+dy,294+dx:299+dx].mean(axis=(0,1))
  assert skin[2]>230 and skin[1]>200 and skin[0]-skin[1]<30, f'Covered shoulder at frame {n}'
  assert lining[0]-lining[1]>40 and lining[2]-outer[2]>65, f'Lost pink lining at frame {n}'
  # The near palm covers the wrist and cuff in the two-hand render.
  if not show_near:
   wrist=f[615+dy:620+dy,274+dx:279+dx].mean(axis=(0,1))
   # Measure the curved sleeve edge relative to the moving bow.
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
sleeve_step=np.abs(sleeve_edges-np.roll(sleeve_edges,1,axis=0)).max()
print('outer sleeve edges and max step in preview pixels',sleeve_edges.min(0),sleeve_edges.max(0),sleeve_step)
assert np.abs(sleeve_edges-[363,398]).max()<=3 and sleeve_step<=2, 'Broken outer sleeve outline'
missing=np.flatnonzero(lock<0)
assert not missing.size, f'Missing right curl at frame {missing[0]}'
travel=np.nanmax(lock)-np.nanmin(lock)
step=np.nanmax(np.abs(lock-np.roll(lock,1)))
print('right curl travel and max step in preview pixels',travel,step)
assert 11<=travel<=19 and step<=2, 'Right curl is frozen or discontinuous'
bow_step=np.nanmax(np.abs(knot-np.roll(knot,1,axis=0)))
side,rise=np.ptp(knot[np.isfinite(knot[:,0])],axis=0)
print('left shoulder bow travel and max step in source pixels',side,rise,bow_step)
assert side<=6 and 14<=rise<=22 and bow_step<=2, 'Bow is detached from the shoulder'
# Measure the actual direction, independently of the width check.
centres=band_edges.mean(axis=2)
outward=centres[:,-5:].mean(axis=1)-centres[:,:5].mean(axis=1)
print('left strap outward travel to dress',np.nanmin(outward),np.nanmax(outward))
assert np.nanmin(outward)>4 and np.nanmax(outward)<11, 'Strap turned away from bodice'
width=band_edges[:,:,1]-band_edges[:,:,0]
jump=np.nanmax(np.abs(band_edges-np.roll(band_edges,1,axis=0)))
bend=np.nanmax(np.abs(np.diff(band_edges,axis=1)))
print('left strap edge spacing and max step',np.nanmin(width),np.nanmax(width),jump)
assert np.nanmin(width)>=14 and np.nanmax(width)<=22 and jump<=3 and bend<=2, 'Broken left shoulder strap'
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
dx,dy=knot[visible].astype(int).T
levels=np.arange(438,454)
centre=np.interp(levels,[438,442,447,453],[439,442,446,452.5])
rows=levels-268+dy[:,None]
cols=np.rint(centre).astype(int)-334+dx[:,None]
samples=shoulder[visible[:,None,None],rows[:,:,None],cols[:,:,None]+np.arange(-5,6)].astype(int)
contrast=np.minimum(samples[:,:,0],samples[:,:,-1])-samples.min(axis=2)
track=np.full((len(knot),len(levels)),np.nan)
track[visible]=cols+samples.argmin(axis=2)-5
span=track[visible,-1]-track[visible,0]
step=np.nanmax(abs(track-np.roll(track,1,axis=0)))
print('right underarm: horizontal span, weakest contrast, maximum step',span.min(),span.max(),contrast.min(),step)
assert span.min()>=10 and span.max()<=17, 'Right crease should run down towards the elbow'
assert contrast.min()>20 and abs(track[visible]-cols).max()<=3, 'Missing right underarm crease'
assert step<=2, 'Discontinuous right underarm crease'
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
