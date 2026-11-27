"""Rebuild Hadal's dial, translucent annelid poses, and WFF scene."""
from pathlib import Path
from math import cos, sin, tau
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
FRAMES = 32
SECTIONS = ((120, 180, .18), (60, 120, .31), (0, 60, .45))


def pose_name(frame, section):
    return f'hadal_pose_{frame:02}' + ('', '_middle', '_tip')[section]


def save_sections(image, frame):
    for section, (top, bottom, _) in enumerate(SECTIONS):
        strip = image.crop((0, top, image.width, min(image.height, bottom + 1)))
        strip.save(ASSETS / f'{pose_name(frame, section)}.png')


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


def organism(frame):
    # The tapered tubes share a longitudinal coordinate. The surface normal
    # shades the cylindrical cut, and a moving annular fold catches side light.
    scale = 3
    y, x = np.mgrid[:180*scale, :48*scale] / scale
    u = np.clip((177 - y) / 173, 0, 1)
    envelope = np.sin(np.pi * u) ** .73
    phase = tau * frame / FRAMES
    wave = tau * (2.1 * u) - phase
    axis = 24 + envelope * (2.6 * np.sin(wave) + 1.5 * np.sin(9*u + phase))
    width = 10.5 * envelope + .65
    canvas = np.zeros((*x.shape, 4))

    def layer(color, alpha):
        # Keep premultiplied color until all translucent tissue is composed.
        opacity = np.clip(alpha, 0, 1)[..., None]
        canvas[..., :3] = np.asarray(color) * opacity + canvas[..., :3] * (1-opacity)
        canvas[..., 3:] = opacity + canvas[..., 3:] * (1-opacity)

    inside = (y >= 4) & (y <= 177)
    for side in (-1, 1):
        braid = np.sin(wave * 1.0 + side * 1.3)
        center = axis + side * width * (.78 + .37 * braid)
        r = (.38 + 4.3 * envelope) * (.9 + .15 * np.cos(wave + side))
        ridge = tau * (30*u + .26*np.sin(9*u) - frame/FRAMES)
        r *= 1 + .075 * np.cos(ridge)
        normal = (x - center) / r
        z = np.sqrt(np.maximum(0, 1-normal**2))
        mask = np.clip((1 - abs(normal))*r*scale, 0, 1)*inside
        light = .29 + .7*np.clip(.76*z - .43*normal, 0, 1)
        band = np.exp(-((np.sin((ridge + 1.7*z)/2))/.27)**2)
        glint = np.exp(-((normal + .49)/.16)**2)
        # A periodic photophore chain stays on the animal across the loop seam.
        cells = np.exp(-((normal+.23)/.27)**2 - (np.sin(10*np.pi*u + .4*np.sin(phase))/.19)**2)
        color = np.stack((9 + 17*light + 64*band + 47*glint + 90*cells,
                          46 + 79*light + 33*band + 44*glint + 112*cells,
                          49 + 78*light + 27*band + 38*glint + 112*cells), -1)
        layer([58, 186, 177], gaussian_filter(mask*cells, 5)*.68)
        layer(color, mask*(.75+.21*z))
        # Hair-thin palps root at the outer flank and rejoin further up.
        for strand in range(2):
            feeler = center + side*(r + envelope*(1+strand+2.8*np.sin(14*u+phase+strand)**2))
            layer([69, 148, 149], np.exp(-((x-feeler)/.31)**2)*envelope*.66*inside)
    alpha = canvas[..., 3:]
    canvas[..., :3] /= np.maximum(alpha, 1e-8)
    canvas[..., 3:] *= 255
    return Image.fromarray(canvas.clip(0,255).astype('uint8')).resize((48,180), Image.Resampling.LANCZOS)


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: str(v) for k,v in attrs.items()})


def group(parent, name):
    return node(parent, 'Group', name=name, x=0, y=0, width=450, height=450)


def picture(parent, resource, x, y, w, h):
    node(node(parent, 'PartImage', x=x, y=y, width=w, height=h), 'Image', resource=resource)


def ambient(parent, value):
    node(parent, 'Variant', mode='AMBIENT', target='alpha', value=value)


def scene():
    root = ET.Element('WatchFace', width='450', height='450')
    node(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
    node(root,'Metadata',key='PREVIEW_TIME',value='10:10:30')
    scene = node(root,'Scene',backgroundColor='#000000')
    active = group(scene,'bathypelagic_dial')
    ambient(active,0)
    picture(active,'hadal_dial',0,0,450,450)
    hands = [
        ('hour', '[HOUR_0_11] * 30', '([MINUTE] * 60 + [SECOND_MILLISECOND])', 30, 2.8, 134, 46, 4, 3),
        ('minute', '[MINUTE] * 6', '[SECOND_MILLISECOND]', 6, 1.65, 182, 40, 5, 15),
        ('second', '[SECOND] * 6', '([MILLISECOND] / 1000.0)', 6, .96, 200, 20, 3, 24),
    ]
    for name,angle,age,step,settle,length,width,cycle,offset in hands:
        hand = group(active,name)
        node(hand,'Transform',target='angle',value=angle)
        picture(hand,'hadal_void',225-width//2,225-length,width,length)
        # The root pulls first. Each successive joint keeps the old
        # direction longer, then straightens into the new hand axis.
        parent = hand
        previous_lag = None
        for section, (top, bottom, onset) in enumerate(SECTIONS):
            tissue = group(parent, f'{name}_joint_{section}')
            joint_y = 225 - round(length * (180 - bottom) / 180)
            tissue.set('pivotY', str(joint_y / 450))
            progress = f'clamp(({age} / {settle} - {onset}) / 0.55, 0, 1)'
            lag = f'({step} * (cos(3.14159265 * {progress}) + 1) / 2)'
            relative = f'{previous_lag} - {lag}' if previous_lag else f'0 - {lag}'
            node(tissue, 'Transform', target='angle', value=relative)
            condition = node(tissue, 'Condition')
            expressions = node(condition, 'Expressions')
            # A one-pixel overlap keeps the cuticles joined during flexion.
            y = 225 - round(length * (180 - top) / 180)
            edge = 225 - round(length * (180 - min(180, bottom + 1)) / 180)
            for i in range(FRAMES):
                expr = node(expressions, 'Expression', name=f'pose_{i}')
                expr.text = f'floor(([SECOND_MILLISECOND] % {cycle}) * {FRAMES} / {cycle}) == {i}'
                choice = node(condition, 'Compare', expression=f'pose_{i}')
                picture(choice, pose_name((i + offset) % FRAMES, section),
                        225 - width // 2, y, width, edge - y)
            parent = tissue
            previous_lag = lag
    picture(active,'hadal_nucleus',214,214,22,22)
    quiet = group(scene,'ambient_hours_and_minutes')
    quiet.set('alpha','0')
    ambient(quiet,255)
    for name,angle,_,_,_,length,width,_,_ in hands[:2]:
        hand = group(quiet,'quiet_'+name)
        node(hand,'Transform',target='angle',value=angle)
        picture(hand,'hadal_outline',225-width//2,225-length,width,length)
    ET.indent(root,space='  ')
    ET.ElementTree(root).write(ROOT/'watchface.xml',encoding='utf-8',xml_declaration=True)


def static_sprites():
    for name in ['void','outline']:
        im = Image.new('RGBA',(144,540))
        d = ImageDraw.Draw(im)
        half = lambda t: 1 + 8.8 * max(0,sin(np.pi*t))**.78
        edge = [(int(72 + side*3*half(t)),int(3*(177-173*t)))
                for side in (-1,1) for t in (np.linspace(0,1,140) if side==-1 else np.linspace(1,0,140))]
        if name=='void':
            d.polygon(edge,fill=(0,3,5,255))
        else:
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
    for frame in range(FRAMES):
        save_sections(organism(frame), frame)
    scene()
