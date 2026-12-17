from tracking import *
def align(n):
 return c.warpAffine(a[n],motion(n)[0],(580,320),flags=c.INTER_CUBIC|c.WARP_INVERSE_MAP)
keys=[597,605,604,599,603,601]
if __name__=='__main__':
 cols=[]
 for i in keys:
  f=align(i)
  print(i)
  for left,right,y0,y1 in [(70,211,147,236),(330,451,45,147)]:
   line=[]
   for x in range(left,right,10):
    y=np.argmin(f[y0:y1,x,1])+y0
    line.append('%s:%s/%s'%(x,y,f[y,x,1]))
   print(' '.join(line))
  cols.append(np.hstack([f[120:270,35:235],f[20:170,285:485]]))
 c.imwrite('key.png',c.resize(np.vstack(cols),None,fx=1.6,fy=1.6))
