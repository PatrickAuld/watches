"""Regenerate with Python, Pillow and numpy."""
from pathlib import Path
from math import sin, cos, pi, hypot
from random import Random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

root = Path(__file__).parent
assets = root / 'assets'
rng = Random(410)
u = rng.uniform
y,x = np.indices((450,450))
mist = np.exp(-((y-184+31*np.sin(x/92)) / 92)**2)
light = np.exp(-((x-168)**2+(y-175)**2)/29000)
noise = np.random.default_rng(31)
grain = noise.normal(0,1.5,x.shape)
for scale in (6,17,39):
    grain += np.asarray(Image.fromarray(noise.normal(0,2,(scale,scale)).astype('f')).resize((450,450)))
rgb = np.stack([3+light*10,15+mist*19+light*42,29+mist*16+light*33],axis=-1)
sky = Image.fromarray(np.clip(rgb+grain[:,:,None]*[.4,1,1],0,255).astype('uint8'))
for layer,blur in enumerate([5,2,.6,0]):
    field = Image.new('RGBA',(1350,1350))
    pen = ImageDraw.Draw(field)
    for i in range(420):
        a = u(-100,550)
        b = 237+layer*56+32*sin(a/90+layer)-abs(a-225)*.24+u(-34,65)
        if rng.random()<.07:
            b -= u(45,121)
        lean = u(-70,70)+24*sin(a/65)
        w = u(1,5)
        color = [(8,49,53),(5,35,41),(3,24,30),(1,13,20)][layer]
        def point(t,offset=0):
            return (3*(a+lean*(1-t)**2+offset),3*(b+(474-b)*t))
        pen.polygon([point(j/16) for j in range(17)]+[point(j/16,w*j/16) for j in reversed(range(17))],color)
        if rng.random()<.09:
            for j in range(12):
                t = j*.009
                pen.line([point(t),point(t-.028,(-1)**j*u(1,5))],color,3)
    sky.paste(field:=field.resize(sky.size,Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(blur)),mask=field)
for i in range(150):
    a,b = u(0,450),u(0,450)
    d = (x-a)**2+(y-b)**2
    s = u(1,10)
    glow = np.exp(-d/s**2)*u(.04,.25)
    sky = Image.composite(Image.new('RGB',sky.size,(146,179,70)),sky,Image.fromarray((255*glow).astype('uint8')))
sky.save(assets/'dusk.png')

y,x = np.indices((80,80))
d = np.hypot(x-39.5,y-39.5)
for name,tint in [('lime',(181,255,54)),('gold',(255,173,26)),('sun',(255,230,76))]:
    alpha = 1.45*np.exp(-(d/3.3)**4)+.64*np.exp(-(d/7)**2)+.32*np.exp(-(d/16)**2)+.1*np.exp(-(d/24)**2)
    white = np.exp(-(d/3.2)**4)[:,:,None]
    rgb = np.array(tint)*(1-white)+np.array([255,255,211])*white
    Image.fromarray(np.dstack((rgb,255*np.minimum(alpha,1))).astype('uint8')).save(assets/(name+'.png'))

xml = ['''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:42:00"/>
  <Scene backgroundColor="#000000">
    <Group name="meadow" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450"><Image resource="dusk"/></PartImage>''']
add = xml.append
def spark(a,b,size,name,alpha):
    add(f'''      <PartImage x="{round(a-size/2)}" y="{round(b-size/2)}" width="{size}" height="{size}">
        <Transform target="alpha" value="{alpha}"/>
        <Image resource="{name}"/>
      </PartImage>''')

hour = '(([HOUR_0_23] + 11) % 12 + 1)'
minute = '[MINUTE]'
swell = '(0.45 + 0.55 * (clamp([MINUTE] / 42.0, 0, 1) - clamp(([MINUTE] - 42) / 18.0, 0, 1)))'
points = []
for h in range(1,13):
    for i in range(11):
        while True:
            angle = (h+u(-.49,.49))*pi/6
            r = (u(18**2,192**2))**.5
            a,b = 225+r*sin(angle),225-r*cos(angle)
            if all(hypot(a-c,b-e)>13 for c,e in points):
                break
        points.append((a,b))
        delay = (a-225)/87 + .72*sin(b/58+a/94)
        wave = f'cos([SECOND_MILLISECOND] * 1.5707963 + ({delay:.4f}) * clamp(12 - {hour} - [MINUTE] / 60.0, 0, 1))'
        solo = f'cos([SECOND_MILLISECOND] * {rng.randint(9,27)*pi/30:.7f} + {u(0,6.28):.3f})'
        lock = f'clamp({hour} - {h-1} + clamp(([MINUTE] - {i*4}) / 20.0, 0, 1), 0, 1)'
        beat = f'({solo} + {lock} * ({wave} - {solo}))'
        alpha = f'10 + 245 * {swell} * pow(0.5 + 0.5 * {beat}, 2)'
        spark(a,b,rng.choice([28,36,42,50,62,76,88]),rng.choice(['gold','lime','sun','lime']),alpha)
add('    </Group>')
for ambient in (False,True):
    add(f'''    <Group name="{"rest" if ambient else "rim"}" x="0" y="0" width="450" height="450" alpha="{0 if ambient else 255}">
      <Variant mode="AMBIENT" target="alpha" value="{255 if ambient else 0}"/>''')
    for h in range(1,13):
        a,b = 225+199*sin(h*pi/6),225-199*cos(h*pi/6)
        spark(a,b,34 if ambient else 36,'gold',f'34 + {158 if ambient else 211} * clamp({hour} - {h-1}, 0, 1)')
    add(f'''      <Group name="minute-{"rest" if ambient else "awake"}" x="0" y="0" width="450" height="450">
        <Transform target="angle" value="{minute} * 6"/>''')
    spark(225,12,58 if ambient else 86,'sun',180 if ambient else 255)
    add('      </Group>\n    </Group>')
add('  </Scene>\n</WatchFace>')
(root/'watchface.xml').write_text('\n'.join(xml)+'\n')
