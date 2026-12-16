from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=2048,1152
card=Image.open('/home/claude/fundamental-peace-pulse/public/premiere/premiere-card.jpg').convert('RGB')
navy=card.getpixel((40,600)); print(navy)
bg=Image.new('RGB',(W,H),navy)
# ambient: blurred pets field across, darkened
amb=Image.open('/home/claude/fundamental-peace-pulse/public/film/pets.jpg').convert('RGB').resize((W,H)).filter(ImageFilter.GaussianBlur(18))
amb=Image.blend(Image.new('RGB',(W,H),navy),amb,0.28); bg.paste(amb)
art=card.crop((560,0,1200,630)); s=760/630; art=art.resize((round(art.width*s),760),Image.LANCZOS)
ax=W-art.width; ay=(H-760)//2
# feather left edge of art
m=Image.new('L',art.size,255); dm=ImageDraw.Draw(m)
for x in range(140): dm.line([(x,0),(x,art.height)],fill=int(255*x/140))
import numpy as np
a=np.array(m,dtype=np.float32)
for yy in range(90):
    f=yy/90; a[yy,:]*=f; a[-1-yy,:]*=f
m=Image.fromarray(a.astype('uint8'))
bg.paste(art,(ax,ay),m)
# fade top/bottom of art into bg
dr=ImageDraw.Draw(bg)
BOLD='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; MED='/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
PL='/root/.fonts/PlayfairDisplay-Italic[wght].ttf'
gold=(244,200,110); white=(255,255,255); soft=(225,228,245)
x=430; y=404
dr.text((x,y),'ONLINE PREMIERE · ESTRENO ONLINE',font=ImageFont.truetype(MED,27),fill=gold)
dr.text((x,y+38),'Unlocking Your Light Within',font=ImageFont.truetype(BOLD,60),fill=white)
dr.text((x,y+118),'Despertando tu luz interior',font=ImageFont.truetype(PL,36),fill=soft)
dr.text((x,y+178),'Saturday 26 December · Sábado 26 de diciembre',font=ImageFont.truetype(BOLD,34),fill=white)
dr.text((x,y+226),"11:00 New York · 17:00 Madrid · Free on Zoom · English & Español",font=ImageFont.truetype(MED,26),fill=soft)
t='metapetsworld.org/premiere'; f=ImageFont.truetype(BOLD,28); tw=dr.textlength(t,font=f)
yb=y+272; dr.rounded_rectangle([x,yb,x+tw+56,yb+46],radius=23,fill=gold); dr.text((x+28,yb+4),t,font=f,fill=(20,20,40))
print('bottom',yb+46)
bg.save('banner_premiere.jpg',quality=92)
pv=bg.copy(); d2=ImageDraw.Draw(pv)
d2.rectangle([(W-1235)/2,(H-338)/2,(W+1235)/2,(H+338)/2],outline=(255,0,0),width=4)
d2.rectangle([0,(H-423)/2,W,(H+423)/2],outline=(0,255,0),width=4)
pv.resize((1024,576)).save('preview.jpg',quality=85)
