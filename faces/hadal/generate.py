"""Rebuild Hadal's dial, swimming larvae, and WFF scene."""
from pathlib import Path
from math import cos, sin, tau
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
def dial():
    rng = np.random.default_rng(117)
    y, x = np.mgrid[:900, :900] / 2
    radius = np.hypot(x - 225, y - 225)

    def noise(scale):
        grid = rng.normal(size=(int(450 / scale) + 5,) * 2)
        return map_coordinates(grid, (y / scale + 2, x / scale + 2), order=3)

    field = noise(87) + 0.32 * noise(39) + 0.09 * noise(17)
    relief = np.exp(-((field + .15) / .44) ** 2)
    caustic = np.exp(-(np.sin(17 * field + .6 * noise(18)) / .14) ** 2)
    veil = np.exp(-(np.sin(9 * field + 1.3 * noise(31)) / .08) ** 2)
    light = (4 + 15 * relief + 13 * relief * caustic + 4 * veil
             + 2.2 * noise(38) + rng.normal(0, 1, x.shape))
    light *= np.clip((232 - radius) / 43, .18, 1)
    rgb = np.stack([2 + light * .13, 12 + light * 1.05, 17 + light * 1.08], -1)
    im = Image.fromarray(rgb.clip(0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    for i in range(60):
        a = tau * i / 60
        major = i % 5 == 0
        def point(r):
            return (450 + 2 * r * sin(a), 450 - 2 * r * cos(a))
        if major:
            d.line([point(204), point(214)], fill=(111, 158, 158), width=3)
            d.line([point(210), point(214)], fill=(180, 210, 201), width=2)
        else:
            d.line([point(212), point(214)], fill=(39, 76, 79), width=2)
    for _ in range(620):
        px, py = rng.integers(0, 900, 2)
        if radius[py, px] < 199:
            b = int(rng.uniform(30, 78))
            d.ellipse((px, py, px + 1, py + 1), fill=(12, b, b + 5))
    im.resize((450, 450), Image.Resampling.LANCZOS).save(ASSETS / 'hadal_dial.webp', lossless=True)


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k,v in attrs.items()})


def group(parent, name):
    return node(parent, 'Group', name=name, x=0, y=0, width=450, height=450)


def picture(parent, resource, x, y, w, h):
    node(node(parent, 'PartImage', x=x, y=y, width=w, height=h), 'Image', resource=resource)


def ambient(parent, value):
    node(parent, 'Variant', mode='AMBIENT', target='alpha', value=value)


def swimmer(variant):
    """Draw one glass larva pointing outward, with a curled tail and paired eyes."""
    scale = 5
    y, x = np.mgrid[:32*scale, :16*scale] / scale
    t = np.clip((y-3)/27, 0, 1)
    axis = 8 + (1 - np.cos(t*np.pi)) * (1.9+variant*.2) * np.sin(7*t + variant*1.9)
    radius = .16 + (3.4 + variant*.28) * np.sin(np.pi*t)**.64 * (1-t)**1.55
    normal = (x-axis)/radius
    body = np.sqrt(np.maximum(0, 1-normal**2))
    mask = np.clip((1-abs(normal))*radius*scale, 0, 1) * (y>=3) * (y<=30)
    glint = np.exp(-((normal+.43)/.21)**2)
    bands = (.5+.5*np.cos(61*t+body))**7
    eye = np.exp(-((abs(x-axis)-1.33)/.5)**2 - ((y-8.3)/.72)**2)
    core = np.exp(-((x-axis)/.57)**2 - ((y-12)/4)**2)
    color = np.stack([20 + 58*body + 86*glint + 130*eye + 50*core,
                      78 + 75*body + 52*glint + 91*eye + 55*core + 25*bands,
                      85 + 77*body + 50*glint + 77*eye + 38*core + 21*bands], -1)
    aura = gaussian_filter(mask, 3.8)*.42
    alpha = mask + (1-mask)*aura
    rgb = (color*mask[...,None] + (aura*(1-mask))[...,None]*[25,147,151])/np.maximum(alpha[...,None],1e-8)
    image = np.dstack((rgb,alpha*255)).clip(0,255).astype('uint8')
    Image.fromarray(image).resize((32,64),Image.Resampling.LANCZOS).save(ASSETS/f'hadal_larva_{variant}.png')


def flight(slots, step, rng):
    """Simulate a startle response with finite-radius separation, alignment and cohesion."""
    angle = np.radians(-step)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    start = slots @ rotation.T
    n = len(slots)
    pos, vel = start.copy(), np.zeros_like(start)
    delay = rng.uniform(.09, .34, n)
    burst = np.column_stack((rng.choice([-1,1], n)*rng.uniform(22,50,n),
                             rng.uniform(-19,22,n)))
    history = [pos.copy()]
    dt = 1/120
    for k in range(1,121):
        t = k*dt
        delta = pos[None,:,:] - pos[:,None,:]
        dist = np.linalg.norm(delta,axis=2)
        near = (dist>0) & (dist<34)
        weights = near / np.maximum(near.sum(axis=1,keepdims=True),1)
        crowd = np.maximum(0, 15-dist)*near
        separation = -(delta * (crowd/np.maximum(dist,.01))[:,:,None]).sum(axis=1)
        alignment = weights @ vel - vel * near.any(axis=1)[:,None]
        cohesion = (weights[:,:,None]*delta).sum(axis=1)
        p = np.clip((t-delay)/.28,0,1)[:,None]
        goal = slots + burst*np.sin(np.pi*p)
        force = 235*(goal-pos) - 20*vel + 17*separation + 1.5*alignment + 3*cohesion
        vel += dt*force
        pos += dt*vel*(t>=delay)[:,None]
        vel[t<delay] = 0
        # Return exactly to the formation before the clock advances again.
        home = np.clip((t-.78)/.22,0,1)
        history.append(pos*(1-home**2*(3-2*home)) + slots*home**2*(3-2*home))
    return np.asarray(history)


def coordinate_curve(samples, phase):
    # A sine series with fixed endpoints compresses the offline trajectory
    # to an expression the watch can evaluate at any refresh rate.
    t = np.linspace(0,1,len(samples))
    start, end = samples[0], samples[-1]
    baseline = start + (end-start)*t
    harmonics = np.arange(1,7)
    basis = np.sin(np.outer(t, np.pi*harmonics))
    coefficients = np.linalg.lstsq(basis,samples-baseline,rcond=None)[0]
    terms = [f'{start:.3f}', f'({end-start:.3f} * {phase})']
    terms.extend(f'({c:.3f} * sin({np.pi*k:.6f} * {phase}))'
                 for c,k in zip(coefficients,harmonics) if abs(c)>.08)
    return ' + '.join(terms)


def school(active, name, angle, step, age, duration, length, count, spread, seed):
    rng = np.random.default_rng(seed)
    hand = group(active,name)
    node(hand,'Transform',target='angle',value=angle)
    # A small black pore supplies an exact tick target even in full scatter.
    size = {'hour':12,'minute':9,'second':7}[name]
    picture(hand,'hadal_nucleus',225-size//2,225-length-size//2,size,size)
    lanes = np.where(np.arange(count)%2, 1, -1)
    distance = np.linspace(20,length-10,count)
    lateral = lanes * (2 + spread*np.sin(np.pi*distance/length)) + rng.uniform(-1.8,1.8,count)
    slots = np.column_stack((lateral,-distance))
    paths = flight(slots,step,rng)
    phase = f'clamp({age} / {duration}, 0, 1)'
    # Shared time advances continuously through minute and hour rollover.
    for i in range(count):
        h = int(rng.integers(*{'hour':(20,27),'minute':(17,24),'second':(14,19)}[name]))
        w = round(h*.74)
        fish = node(hand,'Group',name=f'{name}_swimmer_{i}',x=0,y=0,width=w,height=h)
        beat = f'([SECOND_MILLISECOND] * {tau / int(rng.choice([2,3,4,5,6])):.8f} + {rng.uniform(0,tau):.4f})'
        parity = f'cos(({angle}) / {step} * 3.14159265 + {i})'
        excursion = f'sin(3.14159265 * {phase})'
        for axis,origin,idle in [(0,225-w/2,1.6),(1,225-h/2,.9)]:
            path = coordinate_curve(paths[:,i,axis]+origin,phase)
            variation = f' + 5 * {parity} * {excursion}' if axis==0 else ''
            node(fish,'Transform',target=('x','y')[axis],value=f'{path} + {idle} * sin({beat}){variation}')
        velocity = np.gradient(paths[:,i,:],1/120,axis=0)
        yaw = np.degrees(np.arctan2(velocity[:,0], 60+abs(velocity[:,1])*.35))
        yaw[[0,-1]]=0
        node(fish,'Transform',target='angle',value=coordinate_curve(yaw,phase)+f' + 13 * sin({beat})')
        picture(fish,f'hadal_larva_{i%3}',0,0,w,h)


def scene():
    root = ET.Element('WatchFace',width='450',height='450')
    node(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
    node(root,'Metadata',key='PREVIEW_TIME',value='10:10:30')
    s = node(root,'Scene',backgroundColor='#000000')
    active = group(s,'deep_water')
    ambient(active,0)
    picture(active,'hadal_dial',0,0,450,450)
    hands = [
        ('hour','[HOUR_0_11] * 30',30,'([MINUTE] * 60 + [SECOND_MILLISECOND])',2.8,134,13,11,304),
        ('minute','[MINUTE] * 6',6,'[SECOND_MILLISECOND]',1.65,182,16,8,47),
        ('second','[SECOND] * 6',6,'([MILLISECOND] / 1000.0)',.96,200,14,4,121),
    ]
    for hand in hands:
        school(active,*hand)
    picture(active,'hadal_nucleus',214,214,22,22)
    quiet = group(s,'ambient_hours_and_minutes')
    quiet.set('alpha','0')
    ambient(quiet,255)
    for name,angle,_,_,_,length,*_ in hands[:2]:
        hand = group(quiet,'quiet_'+name)
        node(hand,'Transform',target='angle',value=angle)
        width = 46 if name=='hour' else 40
        picture(hand,'hadal_outline',225-width//2,225-length,width,length)
    ET.indent(root,space='  ')
    ET.ElementTree(root).write(ROOT/'watchface.xml',encoding='utf-8',xml_declaration=True)


def static_sprites():
    for name in ['outline']:
        im = Image.new('RGBA',(144,540))
        d = ImageDraw.Draw(im)
        half = lambda t: 1 + 8.8 * max(0,sin(np.pi*t))**.78
        edge = [(int(72 + side*3*half(t)),int(3*(177-173*t)))
                for side in (-1,1) for t in (np.linspace(0,1,140) if side==-1 else np.linspace(1,0,140))]
        d.line(edge+[edge[0]],fill=(77,137,134,255),width=5)
        im.resize((48,180),Image.Resampling.LANCZOS).save(ASSETS/f'hadal_{name}.png')
    y,x = np.mgrid[-11:11:.25,-11:11:.25]
    r = np.hypot(x,y)
    rim = np.exp(-((r-8.1)/.85)**2) * (.53+.43*np.cos(np.arctan2(y,x)+2))
    hub = np.stack((3+78*rim,9+156*rim,13+146*rim,255*np.clip(9.2-r,0,1)),-1)
    Image.fromarray(hub.astype('uint8')).resize((22,22),Image.Resampling.LANCZOS).save(ASSETS/'hadal_nucleus.png')


if __name__ == '__main__':
    dial()
    static_sprites()
    for variant in range(3):
        swimmer(variant)
    scene()
