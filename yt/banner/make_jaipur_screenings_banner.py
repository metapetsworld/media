from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
W,H=2048,1152; navy=(13,10,37)
bg=Image.new('RGB',(W,H),navy)
amb=Image.open('/home/claude/fundamental-peace-pulse/public/film/chapter12-poster.jpg').convert('RGB').resize((W,H)).filter(ImageFilter.GaussianBlur(22))
bg.paste(Image.blend(Image.new('RGB',(W,H),navy),amb,0.30))
src=Image.open('/home/claude/fundamental-peace-pulse/public/film/chapter12-poster.jpg').convert('RGB')
art=src.crop((400,0,1150,720)); s=780/720; art=art.resize((round(art.width*s),780),Image.LANCZOS)
m=np.full((art.height,art.width),255,np.float32)
for x in range(160): m[:,x]*=x/160
for y in range(90): f=y/90; m[y,:]*=f; m[-1-y,:]*=f
bg.paste(art,(W-art.width,(H-780)//2),Image.fromarray(m.astype('uint8')))
dr=ImageDraw.Draw(bg)
BOLD='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'; MED='/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
PL='/root/.fonts/PlayfairDisplay-Italic[wght].ttf'
gold=(244,200,110); white=(255,255,255); soft=(225,228,245)
x=430; y=404
dr.text((x,y),'WORLD PREMIERE OF THE MUSICAL · ESTRENO MUNDIAL',font=ImageFont.truetype(MED,26),fill=gold)
dr.text((x,y+38),'Unlocking Your Light Within',font=ImageFont.truetype(BOLD,60),fill=white)
dr.text((x,y+116),'Jaipur, India · 13 February 2027 · 13 de febrero',font=ImageFont.truetype(PL,36),fill=soft)
dr.text((x,y+176),'Host a premiere of the film in your school or community',font=ImageFont.truetype(BOLD,30),fill=white)
dr.text((x,y+220),'Lleva la película a tu colegio o comunidad · 8 languages',font=ImageFont.truetype(MED,26),fill=soft)
t='metapetsworld.org/screenings'; f=ImageFont.truetype(BOLD,28); tw=dr.textlength(t,font=f)
yb=y+272; dr.rounded_rectangle([x,yb,x+tw+56,yb+46],radius=23,fill=gold); dr.text((x+28,yb+4),t,font=f,fill=(20,20,40))
print('bottom',yb+46, 'right', x+dr.textlength('Host a premiere of the film in your school or community',font=ImageFont.truetype(BOLD,30)))
bg.save('banner_phase2.jpg',quality=92)
pv=bg.copy(); d2=ImageDraw.Draw(pv)
d2.rectangle([(W-1235)/2,(H-338)/2,(W+1235)/2,(H+338)/2],outline=(255,0,0),width=4)
d2.rectangle([0,(H-423)/2,W,(H+423)/2],outline=(0,255,0),width=4)
pv.resize((1024,576)).save('preview2.jpg',quality=85)
