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

blur = .62*np.exp(-(d/4.8)**2)+.24*np.exp(-(d/11)**2)+.13*np.exp(-(d/21)**2)
rgb = np.array([164,229,63])+np.exp(-(d/4)**2)[:,:,None]*[91,26,131]
Image.fromarray(np.dstack((rgb,255*blur)).astype('uint8')).save(assets/'drift.png')

xml = ['''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:42:36"/>
  <Scene backgroundColor="#000000">
    <Group name="meadow" x="0" y="0" width="450" height="450">
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <PartImage x="0" y="0" width="450" height="450">
        <Transform target="alpha" value="132 - 82 * clamp(([HOUR_0_23] + 11) % 12 - 10, 0, 1) * pow(0.5 - 0.5 * cos([SECOND_MILLISECOND] * 0.52359878), 2)"/>
        <Image resource="dusk"/></PartImage>''']
add = xml.append
def spark(a,b,size,name,alpha):
    add(f'''      <PartImage x="{round(a-size/2)}" y="{round(b-size/2)}" width="{size}" height="{size}">
        <Transform target="alpha" value="{alpha}"/>
        <Image resource="{name}"/>
      </PartImage>''')

hour = '(([HOUR_0_23] + 11) % 12 + 1)'
minute = '[MINUTE]'
swell = '(0.45 + 0.55 * (clamp([MINUTE] / 42.0, 0, 1) - clamp(([MINUTE] - 42) / 18.0, 0, 1)))'
# Three overlapping currents. Their phase modulation closes on the hour.
def pulse(a,b,index,peak,layer=0):
    h = round(np.arctan2(a-225,225-b)*6/pi) % 12 or 12
    dx = (a-225)/100
    delay = (dx+.5*sin(b/53+a/72), -dx+.45, .7*dx-.7)[layer]
    cycles = (43,29,53)[layer]
    phase = (0,2.1,4.2)[layer] + dx*(.92,-1.1,.76)[layer]
    drift = f'sin(([MINUTE] * 60 + [SECOND_MILLISECOND]) * {cycles*pi/1800:.10f} + ({phase:.5f}))'
    spread = f'clamp(12 - {hour} - [MINUTE] / 60.0, 0, 1)'
    wave = f'cos([SECOND_MILLISECOND] * 0.52359878 + (({delay:.4f}) + 1.55 * {drift}) * {spread})'
    solo = f'cos([SECOND_MILLISECOND] * {rng.randint(4,10)*pi/30:.8f} + {u(0,6.28):.3f})'
    lock = f'clamp({hour} - {h-1} + clamp(([MINUTE] - {index%11*4}) / 20.0, 0, 1), 0, 1)'
    beat = f'({solo} + {lock} * ({wave} - {solo}))'
    return f'{peak} * {swell} * pow(0.5 + 0.5 * {beat}, 2)'

for layer,count in [(1,28),(0,42),(2,22)]:
    for i in range(count):
        t = i/(count-1)
        a = (51,93,76)[layer] + (346,283,274)[layer]*t + u(-6,6)
        path = (230-.48*(a-225)+47*sin((a-210)/41),
                124+32*sin(a/48)+.19*(a-200),
                304+36*sin(a/51)-.14*(a-220))[layer]
        b = path + rng.gauss(0,14+6*sin(a/43))
        size = round((96-.14*a,53,91)[layer]+u(-10,10))
        peak = rng.randint(158,235) if layer==0 else rng.randint(102,177)
        spark(a,b,size,f'cloud_{i%10}',pulse(a,b,i,peak,layer))

points = []
for i in range(39):
    while True:
        a,b = u(44,406),u(49,386)
        if hypot(a-225,b-225) < 183 and all(hypot(a-c,b-e)>17 for c,e in points):
            break
    points.append((a,b))
    spark(a,b,rng.choice([19,23,30,39,50]),rng.choice(['gold','sun','lime']),pulse(a,b,i,224,i%3))

for i,(a,b,size) in enumerate([(98,301,120),(145,342,77),(312,253,102),(360,183,65),(195,149,62)]):
    phase = i*1.7
    add(f'''      <PartImage x="0" y="0" width="{size}" height="{size}">
        <Transform target="x" value="{a-size/2} + 14 * sin([SECOND_MILLISECOND] * 0.20943951 + {phase:.2f})"/>
        <Transform target="y" value="{b-size/2} + 9 * cos([SECOND_MILLISECOND] * 0.31415927 + {phase:.2f})"/>
        <Transform target="alpha" value="{pulse(a,b,i,210,i%3)}"/>
        <Image resource="drift"/>
      </PartImage>''')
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
