"""Regenerate with Python, Pillow and numpy."""
from pathlib import Path
from math import sin, cos, pi, hypot
from random import Random
import numpy as np
from PIL import Image

root = Path(__file__).parent
assets = root / 'assets'
rng = Random(410)
u = rng.uniform
# Each texture carries its own bloom and a small cloud of distant lights.
y,x = np.indices((120,120))
for k in range(10):
    light = np.zeros((120,120))
    for j in range(26):
        a,b = (60,60) if not j else (u(27,93),u(32,88))
        d = np.hypot(x-a,y-b)
        radius = u(1.7,2.5) if not j else u(.38,1.14)
        light += (1.8*np.exp(-(d/radius)**2) + .47*np.exp(-(d/(radius*2.6))**2)
                  + .13*np.exp(-(d/(radius*7))**2) + .048*np.exp(-(d/15)**2))
    strength = np.clip(light,0,1)
    tint = [255,116+7*k,30]
    rgb = np.array(tint)+(np.array([255,255,205])-tint)*np.clip(light[:,:,None]-.28,0,1)
    Image.fromarray(np.dstack((rgb,255*strength)).astype('uint8')).save(assets/f'cloud_{k}.png')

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
        for attempt in range(500):
            angle = (h+u(-.49,.49))*pi/6
            r = u(16**2,188**2)**.5
            a,b = 225+r*sin(angle),225-r*cos(angle)
            crest = 225 - .38*(a-225) + 49*sin((a-160)/55)
            offset = b-crest
            distance = min(abs(offset),abs(offset+100),abs(offset-105))
            if u(0,1) < .12+.88*np.exp(-(distance/24)**2) and all(hypot(a-c,b-e)>14 for c,e in points):
                break
        points.append((a,b))
        delay = 1.65*sin(offset/35) + (a-225)/130
        wave = f'cos([SECOND_MILLISECOND] * 1.5707963 + ({delay:.4f}) * clamp(12 - {hour} - [MINUTE] / 60.0, 0, 1))'
        solo = f'cos([SECOND_MILLISECOND] * {rng.randint(9,27)*pi/30:.7f} + {u(0,6.28):.3f})'
        lock = f'clamp({hour} - {h-1} + clamp(([MINUTE] - {i*4}) / 20.0, 0, 1), 0, 1)'
        beat = f'({solo} + {lock} * ({wave} - {solo}))'
        alpha = f'14 + 241 * {swell} * (0.5 + 0.5 * {beat})'
        if i == 5:
            spark(a,b,76,"lime",alpha)
        spark(a,b,rng.choice([66,82,98,112,120]),f'cloud_{rng.randrange(10)}',alpha)
add('    </Group>')
for ambient in (False,True):
    add(f'''    <Group name="{"rest" if ambient else "rim"}" x="0" y="0" width="450" height="450" alpha="{0 if ambient else 255}">
      <Variant mode="AMBIENT" target="alpha" value="{255 if ambient else 0}"/>''')
    for h in range(1,13):
        a,b = 225+199*sin(h*pi/6),225-199*cos(h*pi/6)
        spark(a,b,34 if ambient else 36,'gold',f'34 + {158 if ambient else 211} * clamp({hour} - {h-1}, 0, 1)')
    add(f'''      <Group name="minute-{"rest" if ambient else "awake"}" x="0" y="0" width="450" height="450">
        <Transform target="angle" value="{minute} * 6"/>''')
    spark(225,12,58 if ambient else 104,'sun',180 if ambient else 255)
    add('      </Group>\n    </Group>')
add('  </Scene>\n</WatchFace>')
(root/'watchface.xml').write_text('\n'.join(xml)+'\n')
