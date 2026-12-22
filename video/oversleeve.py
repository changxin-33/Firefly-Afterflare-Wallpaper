"""Loose outer sleeve behind the raised cuff, in hand-plate coordinates."""
import cv2 as cv
import numpy as np
from folded import drawing,LeftShoulder,open_shoulder,sleeve_light
from mattes import blur,path,s
from textiles import Fabric,embroidery


class OuterSleeve:
 area=np.s_[96:1072,400:976]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-400
  self.v=y-96
  layer,mask,paint,line,spot=drawing(x,y)

  # Projected from the marked silhouette. A high sleeve cap, two
  # gathered folds across the upper arm and a low, hanging elbow.
  edge=path((425,151),(469,132,539,171,574,193),
            (620,219,643,263,687,292),(732,324,775,342,797,381),
            (819,412,813,437,827,470),(845,507,834,528,857,564),
            (881,601,930,640,929,691),(929,747,905,766,892,811),
            (872,866,793,906,757,950),(725,988,713,1020,682,1027))
  inside=path((682,1027),(654,1033,611,866,574,799),(582,610),
              (495,462),(514,424,538,411,545,363),
              (553,304,503,256,471,211),(425,151))
  cloth=mask(np.vstack([edge,inside]))
  # Cool satin on the shoulder becomes deep indigo on the underside.
  base=np.float32([58,27,35])+spot(515,201,99,79,32)[...,None]*np.float32([65,46,41])
  base+=spot(705,358,123,92,32)[...,None]*np.float32([73,61,59])
  base+=spot(790,522,98,126,-25)[...,None]*np.float32([61,57,47])
  base+=spot(882,693,65,81,21)[...,None]*np.float32([37,31,21])
  base-=spot(737,852,124,78,-34)[...,None]*np.float32([20,17,22])
  base-=spot(575,301,17,98,-23)[...,None]*np.float32([25,21,19])
  base-=spot(861,537,18,65,-32)[...,None]*np.float32([31,25,23])
  base+=spot(785,909,24,98,46)[...,None]*np.float32([29,16,12])
  paint(np.ones_like(x),base)
  ink=[44,20,37]
  def fold(p,color,amount):
   paint(mask(p)*amount,color)

  # Broad planes turn away from the sky and tuck beneath the lock.
  fold(path((418,147),(537,149,574,211,591,307),(574,262),
            (572,294,598,345,634,363),(594,353,544,315,514,232),
            (477,160,458,182,418,147)),[84,41,60],.72)
  fold(path((465,147),(538,156,542,178,566,242),
            (536,189,506,180,495,181),(511,200),(471,164)),[174,119,139],.49)
  fold(path((538,170),(627,211,605,260,642,302),
            (611,280,594,251,588,237),(593,263),
            (582,214,567,190,538,170)),[156,104,126],.58)
  fold(path((597,202),(640,285,711,296,760,392),
            (707,334,646,332,604,291),(629,303),
            (588,277,624,262,597,202)),[74,41,71],.64)
  fold(path((552,377),(581,318,659,330,709,352),
            (669,349,645,358,613,374),(632,359),
            (586,374,552,421,514,433)),[69,37,56],.69)
  line(path((527,165),(585,186,568,290,633,345)),ink,2.0,.89,True)
  line(path((550,189),(583,220,568,270,608,318)),[207,155,161],2.1,.69,True)
  line(path((527,438),(559,368,612,319,710,351)),ink,2.13,.93,True)
  line(path((651,343),(688,341,724,369,746,400)),[213,175,183],2.9,.64,True)

  # Shallow pleats behind the two raised fingers. Short highlights
  # alternate with long, shaded return folds across the stretch.
  fold(path((558,421),(624,381,719,432,785,365),
            (782,398,751,413,703,424),(728,427),
            (656,455,620,408,558,421)),[67,36,59],.77)
  fold(path((622,401),(681,416,737,380,756,351),
            (747,370,746,379,731,385),(751,377),
            (720,399,692,407,622,401)),[196,143,164],.69)
  fold(path((629,424),(713,472,761,392,807,384),
            (775,415,758,452,690,468),(717,450),
            (679,464,658,451,629,424)),[103,65,90],.64)
  fold(path((709,473),(758,452,782,405,793,399),
            (786,450,825,433,830,490),(809,464,776,462,772,439),
            (765,449,735,471,709,473)),[174,136,161],.55)
  fold(path((778,429),(840,467,812,495,887,581),
            (828,535,815,497,820,555),(795,497,808,460,778,429)),[84,53,79],.6)
  fold(path((691,500),(752,439,772,488,823,540),
            (796,515,779,500,735,501),(738,529),(688,541)),[182,159,175],.7)
  fold(path((712,504),(765,461,827,539,828,589),
            (805,547,767,525,734,538),(756,524),
            (737,514,727,510,712,504)),[207,185,188],.68)
  fold(path((800,517),(848,536,841,581,885,622),
            (855,612,822,587,800,517)),[180,143,148],.67)
  line(path((532,427),(610,389,729,452,795,367)),ink,2.25,.91,True)
  line(path((663,426),(708,433,763,404,780,390)),[201,165,185],1.9,.72,True)
  line(path((786,382),(802,418,763,422,831,463)),ink,1.94,.82,True)
  line(path((697,502),(746,453,805,516,819,539)),[76,40,80],2.1,.9,True)
  line(path((788,454),(817,483,814,513,852,557)),[229,185,176],2.4,.69,True)

  # The fabric falls past the raised cuff and gathers back behind
  # the wrist. Let the dark underside recede below the two rings.
  fold(path((734,562),(827,544,898,615,910,679),
            (882,642,865,658,839,625),(852,655),(774,636)),[144,107,118],.64)
  fold(path((781,605),(853,567,923,678,898,746),
            (895,700,877,686,837,658),(855,698),(778,686)),[70,34,56],.65)
  fold(path((865,581),(882,648,947,642,893,767),
            (908,679,872,653,865,581)),[132,90,119],.58)
  fold(path((773,817),(834,797,916,732,924,673),
            (921,763,878,782,852,855),(838,884),(817,805,717,930,656,1003),
            (700,880,826,831,880,780)),[103,59,84],.46)
  fold(path((656,855),(746,796,813,847,870,774),
            (816,852,753,842,702,908),(732,861),
            (698,868,676,894,650,935)),[85,44,59],.58)
  fold(path((590,760),(641,824,736,813,803,800),
            (769,829,714,810,686,854),(700,834),(658,866,665,902,651,923)),
       [29,10,23],.75)
  fold(path((669,1036),(693,938,752,957,836,853),
            (821,893,718,951,737,1004)),[22,7,17],.68)
  line(path((801,570),(892,585,945,716,848,797)),ink,2.34,.94,True)
  line(path((809,578),(879,599,901,635,902,685)),[207,153,154],2.87,.69,True)
  line(path((655,948),(681,849,847,836,881,771)),[23,8,22],2.48,.82,True)
  line(path((710,881),(767,837,823,843,863,808)),[161,95,117],1.87,.52,True)
  line(path((701,994),(718,942,764,923,797,903)),[107,68,91],2.4,.51,True)
  trim=Fabric(layer,(400,96))
  embroidery(trim,path((899,750),(886,852,735,883,691,977)),1.19)
  trim.piping(path((903,752),(889,852,763,887,703,987)),
              (-19,-11,-18),(32,16,22),2.2,(3,1))
  trim.light((826,855),81,13,-35,(14,7,13))
  trim.light((687,372),77,18,9,(14,11,14))

  trim.light((516,192),48,19,32,(18,7,3))
  trim.light((789,426),22,56,-24,(7,7,9))
  trim.light((868,588),20,55,-36,(11,9,6))
  # Use the same two scales of dye variation as the turned cuff.
  rng=np.random.default_rng(431)
  for scale,contrast in ((21,1.45),(6,.9)):
   grain=rng.normal(0,contrast,(len(y)//scale,x.shape[1]//scale)).astype('f')
   layer[:,:,:3]+=cv.resize(grain,x.shape[::-1],interpolation=cv.INTER_CUBIC)[...,None]

  # The outside catches a broken violet reflection. Keep the deep
  # fold behind the silver hair and the lower edge quiet.
  line(edge,ink,3.25,.97)
  line(path((451,148),(520,153,585,190,623,238)),[205,132,154],2.7,.66,True)
  line(path((694,301),(773,348,809,364,818,462)),[192,150,161],2.71,.7,True)
  line(path((868,596),(925,646,947,698,898,778)),[153,99,131],2.3,.62,True)
  line(path((876,832),(829,900,783,899,727,985)),[109,66,103],2.64,.41,True)
  # Keep the original turned lining. The inside edge fades under the
  # existing moving cuff where the upper arm is already in shadow.
  inset=np.interp(y,[145,181,241,286,329,362,389,421,450,494,552,610,760,859,956,1034],
                  [438,448,486,520,537,536,531,516,496,510,553,580,567,595,626,649]).astype('f')
  opacity=cloth*s((x-inset)/15)
  sleeve_light(layer,1,y)
  self.layer=blur(open_shoulder(layer*opacity[...,None],x,y),.52)
  # The sleeve head is sewn to the shoulder. Farther down, soft folds
  # settle later than the forearm. Both delays wrap through frame zero.
  self.loose=s((y-260)/487)
  self.fall=s((y-648)/338)

 def apply(self,plate,z,lag,hem):
  dx,dy=LeftShoulder.travel
  u=self.u+dx*z+(1.6*lag-dx*z)*self.loose+2.4*(hem-lag)*self.fall
  v=self.v+dy*z+(8.3*lag-dy*z)*self.loose+4.6*(hem-lag)*self.fall
  layer=cv.remap(self.layer,u,v,cv.INTER_CUBIC)
  patch=plate[self.area]
  rgb=layer[:,:,:3]
  a=np.clip(layer[:,:,3:4],0,1)
  patch[:]=np.clip(patch*(1-a)+rgb+.5,0,255).astype('uint8')
