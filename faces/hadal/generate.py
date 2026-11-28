"""Rebuild Hadal's dial, segmented worms, and WFF scene."""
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


WORM_POSES = 16


def worm_sprite(pose):
    """Shade a ringed, blunt-ended tube along a contracting S-shaped spine."""
    phase = tau * pose / WORM_POSES
    y, x = np.mgrid[:160, :80] / 5
    distance = np.full_like(x, np.inf)
    along = np.zeros_like(x)
    side = np.zeros_like(x)
    for t in np.linspace(0, 1, 128):
        wave = tau * 1.08 * t - phase
        cx = 8 + 4.6*np.sin(wave) + .48*np.sin(2*wave + .6)
        cy = 16 + (t-.5)*(21.0 + 2.7*np.cos(phase))
        dx, dy = x-cx, y-cy
        d = np.hypot(dx, dy)
        closer = d < distance
        distance[closer] = d[closer]
        along[closer] = t
        side[closer] = dx[closer]
    rings = tau*(5.8*along + .16*np.sin(tau*along-phase))
    radius = 2.05 + .24*np.cos(rings) + .32*np.sin(tau*along-phase)
    mask = np.clip((radius-distance)*5+.5, 0, 1)
    dome = np.sqrt(np.maximum(0, 1-(distance/radius)**2))
    ridge = (.5+.5*np.cos(rings))**2
    highlight = np.exp(-((side/radius+.42)/.31)**2)
    color = np.stack([28+45*dome+70*ridge+43*highlight,
                      82+55*dome+62*ridge+35*highlight,
                      85+54*dome+52*ridge+31*highlight], -1)
    rgba = np.dstack((color, 255*mask)).clip(0,255).astype('uint8')
    Image.fromarray(rgba).resize((32,64),Image.Resampling.LANCZOS).save(ASSETS/f'hadal_worm_{pose}.png')


def crawling_worm(parent, index, width, height):
    cycle = (1.2, 1.5, 2)[index % 3]
    phase = f'floor(([SECOND_MILLISECOND] % {cycle}) * {WORM_POSES} / {cycle})'
    condition = node(parent,'Condition')
    expressions = node(condition,'Expressions')
    for frame in range(WORM_POSES):
        label = f'bend_{frame}'
        node(expressions,'Expression',name=label).text = f'{phase} == {frame}'
        choice = node(condition,'Compare',expression=label)
        picture(choice,f'hadal_worm_{(frame + 3*index) % WORM_POSES}',0,0,width,height)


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
    lateral = lanes * 1.2 + rng.uniform(-1.8,1.8,count)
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
        # Opposite points on the same ellipse exchange sides twice per orbit.
        # Stagger the orbit down the bearing so the crossing travels outward.
        pair = i // 2
        period = {'hour': 4, 'minute': 3, 'second': 2.5}[name]
        orbit = f'([SECOND_MILLISECOND] * {tau/period:.8f} - {pair*0.86:.4f} + {(i%2)*np.pi:.6f})'
        breadth = (spread + 3.5) * (.65 + .35*np.sin(np.pi*distance[i]/length))
        weave = (f'{breadth:.3f} * sin({orbit})', f'6.5 * cos({orbit})')
        node(fish,'Transform',target='alpha',value=f'219 + 36 * cos({orbit})')
        for axis,origin,idle in [(0,225-w/2,1.6),(1,225-h/2,.9)]:
            path = coordinate_curve(paths[:,i,axis]+origin,phase)
            variation = f' + 5 * {parity} * {excursion}' if axis==0 else ''
            node(fish,'Transform',target=('x','y')[axis],value=f'{path} + {idle} * sin({beat}) + {weave[axis]}{variation}')
        velocity = np.gradient(paths[:,i,:],1/120,axis=0)
        yaw = np.degrees(np.arctan2(velocity[:,0], 60+abs(velocity[:,1])*.35))
        yaw[[0,-1]]=0
        node(fish,'Transform',target='angle',value=coordinate_curve(yaw,phase)+f' + 17 * sin({beat}) + 24 * cos({orbit})')
        crawling_worm(fish,i,w,h)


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
    for pose in range(WORM_POSES):
        worm_sprite(pose)
    scene()
