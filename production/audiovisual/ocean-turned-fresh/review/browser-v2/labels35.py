from field35 import *
def bays(im,i):
 write(im,76,84,'Model   /   Two bays')
 if i>=12:write(im,1440,340,'Seawater',69,True)
 if i>=66:write(im,480,340,'Fresh water',69,True)
 if i>=130:
  for x in (480,1440):
   d=ImageDraw.Draw(im)
   h=425+min(304,(i-130)*6)
   d.line((x,425,x,h),fill='#022c41',width=18)
   d.line((x,425,x,h),fill='#b3f7fd',width=8)
   for y in (425,h):d.ellipse((x-13,y-13,x+13,y+13),fill='#fff5c6',outline='#0e384b',width=4)
   write(im,x,570,'6 °C',83,True,'#fff0b9')
