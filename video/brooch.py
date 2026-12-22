"""Visible setting and dress behind the arm, in the torso plate."""
import cv2 as cv
import numpy as np
from folded import drawing
from mattes import path,blur,s


class Brooch:
 area=np.s_[555:844,322:616]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-322
  self.v=y-555
  layer,mask,paint,line,spot=drawing(x,y)
  # Follow the facets that remain in the plate. The upper setting
  # travels less than the soft fabric and pendant at the bottom.
  edge=np.interp(y,[580,613,626,650,670,690,719,740,757,777,795],
                  [346,357,365,375,383,394,411,428,463,488,530]).astype('f')
  cover=s((x-edge+4)/10)*s((y-581)/26)*s((602-x)/69)
  cover=np.maximum(cover,s((x-483)/32)*s((595-x)/68)*s((y-690)/48))
  cover*=s((824-y)/37)
  cloth=np.float32([183,145,179])+spot(444,675,99,95,-18)[...,None]*np.float32([58,66,54])
  cloth-=spot(461,727,89,27,-19)[...,None]*np.float32([38,41,33])
  cloth+=spot(528,738,81,12,-30)[...,None]*np.float32([23,29,22])
  cloth-=spot(557,698,55,13,-35)[...,None]*np.float32([19,21,22])
  paint(cover,cloth)
  dark=[49,15,33]
  gold=[212,168,224]
  shine=[250,238,255]
  # Turned satin fold returning behind the clasp.
  fold=path((467,783),(490,757,528,739,574,736),
            (525,743,511,775,488,779),(468,790))
  paint(mask(fold)*.48,[152,109,147])
  line(path((466,784),(484,762,548,735,574,736)),[107,61,89],1.45,.59,True)
  line(path((470,784),(493,759,534,746,567,740)),[246,214,241],3,.62,True)
  # Leave a clean turning edge where the two silk panels meet.
  turned=path((459,783),(501,777,519,741,583,738),
              (539,750,542,782,492,796),(466,795))
  paint(mask(turned)*.65,[178,141,174])
  line(path((466,787),(522,779,527,749,578,741)),[121,79,109],1.5,.60,True)
  line(path((495,788),(526,778,529,757,577,743)),[246,220,239],3,.74,True)
  paint(mask(path((459,786),(501,814,501,798,568,768),
                  (551,790),(577,780),(547,821,505,846,459,816)))*.45,
        [211,187,203])
  line(path((463,823),(499,840,531,825,567,793)),[111,72,108],1.66,.79,True)
  # The rose gold arm of the setting overlaps the folded ribbon.
  clasp=path((424,739),(446,729,477,704,492,672),
             (509,681,504,717,494,738),(486,752,477,765,461,783),
             (447,780,437,777,423,775),(424,739))
  shade=cv.warpAffine(blur(mask(clasp),5),np.float32([[1,0,6],[0,1,6]]),x.shape[::-1])
  paint(shade*.31,[95,49,93])
  paint(mask(clasp),np.float32([96,55,91])+spot(483,754,22,39,33)[...,None]*np.float32([65,55,56]))
  paint(mask(path((425,746),(444,748,478,724,496,685),
                  (496,723,478,751,466,767),(428,770))),[137,97,134])
  line(path((427,739),(449,737,481,697,492,672),(515,686,500,740,462,783)),dark,2.5,.93)
  paint(mask(path((434,752),(459,753),(478,737),(466,758),(451,766),(435,767)))*.50,[184,137,176])
  line(path((440,760),(452,759,465,755,472,747)),[244,193,232],2.1,.66,True)
  line(path((428,769),(442,769,457,773,465,770)),[199,154,193],2.8,.75,True)
  line(path((430,740),(459,736,482,696,493,673)),gold,4.3,.92)
  line(path((439,740),(465,729,485,695,493,673)),shine,2.4,.95,True)
  line(path((429,771),(449,774,460,777,465,773),(487,750,504,702,496,681)),gold,5.2,.85)
  line(path((465,773),(482,759,503,703,496,681)),shine,2.7,.9,True)
  line(path((459,783),(478,768,508,709,499,681)),[70,33,68],1.8,.76,True)
  # Faceted sapphire under the near edge of the arm.
  stone=path((385,667),(399,624),(433,625),(480,674),
             (480,697),(454,742),(429,740),(410,712),(385,667))
  paint(mask(stone),[69,28,46])
  jewel=path((393,665),(419,626),(440,639),(472,673),
             (475,697),(451,734),(424,726),(393,665))
  paint(mask(jewel),np.float32([117,48,25])+spot(447,679,28,38)[...,None]*np.float32([94,58,26]))
  paint(mask(path((394,664),(423,643),(441,674),(424,726))),[95,48,27])
  paint(mask(path((401,669),(422,647),(436,676),(423,703))),[157,79,26])
  paint(mask(path((430,717),(445,677),(470,675),(448,716))),[212,109,56])
  paint(mask(path((448,716),(475,697),(451,735),(429,726))),[111,51,37])
  paint(mask(path((428,681),(442,679),(448,693),(438,691)))*.55,[238,194,134])
  paint(mask(path((454,690),(466,678),(460,697),(441,709))),[234,159,95])
  line(path((443,678),(463,681,468,677,473,673)),[255,224,174],1.67,.8,True)
  line(path((445,677),(436,706,433,710,424,725)),[239,154,94],1.65,.73,True)
  line(path((432,624),(480,674),(480,698),(454,742),(434,741)),dark,3,.92)
  line(path((429,625),(476,675),(476,697),(451,738),(432,737)),gold,3.67,.96)
  line(path((476,691),(476,697),(451,738),(433,737)),shine,2.1,.95)
  # Dark return and a narrow gold rim going behind the existing leaf.
  cap=path((363,625),(372,609,402,594,420,609),
           (438,620,443,667,431,697),(421,713,411,723,398,728),
           (387,704),(370,678),(363,625))
  paint(mask(cap),[74,33,49])
  paint(mask(path((364,625),(374,615,388,610,394,624),
                  (402,640,382,653,375,675),(364,668))),[135,90,70])
  line(path((372,677),(377,651,390,619,408,622),
            (437,628,438,693,413,713)),gold,4.2,.97)
  line(path((372,677),(377,656,387,630,401,624)),shine,2.2,.97)
  petal=path((382,681),(384,658,397,636,408,638),
             (423,642,431,680,416,702),(410,715),(399,706),(382,681))
  paint(mask(petal),[59,26,48])
  paint(mask(path((388,674),(396,647,410,639,417,665),
                  (410,655,401,661,393,683))),[130,87,127])
  line(path((385,678),(394,650,404,639,413,645)),[235,184,210],3.8,.98)
  line(path((385,678),(392,654,399,649,409,644)),shine,2.65,.95,True)
  line(path((406,711),(416,700,423,675,417,665)),gold,2.8,.92,True)
  line(path((390,684),(396,694,405,719,412,723)),[246,235,252],3.5,.91)
  # Feather into the intact centre and base, keeping the right contour crisp.
  join=s((x-edge+5)/10)*s((y-586)/25)
  join=np.maximum(join,s((x-421)/14)*s((780-y)/13)*s((y-693)/18))
  join=np.maximum(join,s((x-392)/12)*s((y-666)/13)*s((726-y)/10))
  self.layer=blur(layer*join[...,None],.4)
  self.dx=-1.2+1.7*s((y-649)/80)
  self.dy=1.87+2.33*s((y-665)/60)+7.7*s((y-742)/62)

 def apply(self,plate,z):
  sample=cv.remap(self.layer,self.u-z*self.dx,self.v+z*self.dy,cv.INTER_CUBIC)
  q=plate[self.area]
  q[:]=np.clip(q*(1-np.clip(sample[:,:,3:],0,1))+sample[:,:,:3]+.5,0,255).astype('uint8')
