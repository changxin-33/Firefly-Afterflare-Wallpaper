"""Reconstruct the parts of the collar and dress exposed under the hands."""
import cv2 as cv
import numpy as np
from folded import drawing,lining_edge,lining_light,rolled_edge,bodice_motion,open_shoulder
from mattes import path,blur,s


class Garment:
 area=np.s_[385:962,34:896]
 def __init__(self):
  y,x=np.mgrid[self.area].astype('f')
  self.u=x-34
  self.v=y-385
  self.dx,self.dy=bodice_motion(x,y)
  layer,mask,paint,line,spot=drawing(x,y)
  # Light satin under the choker, behind the resting hand.
  satin=np.float32([253,247,250])+spot(167,590,141,84)[...,None]*np.float32([2,6,3])
  satin-=spot(304,468,118,67,-6)[...,None]*np.float32([6,13,3])
  satin-=spot(135,466,85,24,-7)[...,None]*np.float32([26,44,27])
  satin-=spot(431,488,57,120,10)[...,None]*np.float32([15,31,14])
  cover=s((x-66)/34)*s((618-y)/42)*s((535-x)/58)
  paint(cover,satin)
  # Continue both sides of the rolled facing behind the moving hand.
  neck,lip=lining_edge()
  cloth=mask(np.vstack([neck,[(497,405),(498,441)],path((498,441),(461,472,437,501,428,558))]))
  lining=np.float32([213,151,196])+spot(426,473,47,30,-45)[...,None]*np.float32([23,39,23])
  paint(cloth,lining)
  rolled_edge(neck,lip,cloth,mask,paint,line)
  line(path((471,450),(452,477,443,493,438,520)),[252,211,247],3,.47,True)
  lining_light(layer,cloth)
  layer[:]=open_shoulder(layer,x,y)
  layer*=s((y-449)/32)[...,None]
  # A continuation of the rose fabric underneath the clasp.
  cover=s((x-427)/40)*s((y-522)/40)*s((837-y)/60)*s((717-x)/70)
  base=np.float32([155,112,153])+spot(531,700,109,84)[...,None]*np.float32([69,69,50])
  paint(cover,base)
  # The far edge of the folded sleeve is against the night sky.
  cover=s((x-588)/22)*s((y-707)/50)*s((960-y)/32)*s((882-x)/46)
  sky=np.float32([38,17,19])+spot(729,744,145,80)[...,None]*np.float32([27,21,18])
  paint(cover,sky)
  # Continue the side seam along the silhouette. Fold the returning
  # blue pleats under the upper arm and over the far end of the satin.
  side=path((525,676),(686,692),(668,789),(631,847,649,865,606,883),
            (593,868,583,850,571,833),(528,793))
  dark=[56,28,58]
  cloth=np.float32([70,31,43])+spot(614,804,53,47,-34)[...,None]*np.float32([43,44,54])
  paint(mask(side),cloth)
  paint(mask(side)*mask(path((580,827),(625,832,610,872,606,881),
                             (659,869),(678,750),(606,767))),[55,24,32])
  line(side,dark,1.96,.82)
  line(path((641,805),(603,834,627,856,605,878)),[180,120,127],1.7,.9,True)
  ribbon=path((465,816),(506,779,537,739,577,707),
              (627,749),(610,760,603,779,594,801),
              (575,837,560,844,536,861),(509,858,484,842,465,816))
  silver=np.float32([155,124,156])+spot(524,816,60,20,-49)[...,None]*np.float32([55,64,54])
  silver+=spot(548,791,54,11,-51)[...,None]*np.float32([11,10,9])
  weight=s((x-455)/56)*s((862-y)/49)
  paint(mask(ribbon)*weight,silver)
  line(path((544,853),(595,816,582,773,623,747)),[81,45,81],1.72,.82,True)
  paint(mask(ribbon)*mask(path((542,852),(566,787,605,806,590,760),
                               (574,778),(627,742),(613,803)))*.57,[131,93,119])
  line(path((559,830),(570,799,585,806,597,777)),[232,199,214],2.72,.78,True)
  self.layer=blur(layer,.46)

 def apply(self,plate,z):
  patch=plate[self.area]
  layer=cv.remap(self.layer,self.u+self.dx*z,self.v+self.dy*z,cv.INTER_CUBIC)
  patch[:]=np.clip(patch*(1-np.clip(layer[:,:,3:],0,1))+layer[:,:,:3]+.5,0,255).astype('uint8')
