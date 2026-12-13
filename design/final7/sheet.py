import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
names=sys.argv[2:]; out=sys.argv[1]
W,H=432,540; cols=min(5,len(names)); rows=(len(names)+cols-1)//cols
S=Image.new('RGB',(cols*(W+12)+12,rows*(H+36)+12),'#bbb')
f=ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf',17);d=ImageDraw.Draw(S)
for i,n in enumerate(names):
    im=Image.open(n+'.png').convert('RGB').resize((W,H),Image.LANCZOS)
    x=12+(i%cols)*(W+12);y=12+(i//cols)*(H+36);S.paste(im,(x,y));d.text((x,y+H+6),n,fill='#111',font=f)
S.save(out)
