"""Generate Arachne Nocturne's WFF scene and raster engraving plates."""
import math
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parent
TAU = 2 * math.pi
ANGLE = "([MINUTE_SECOND] * 6)"
TURN = "(([HOUR_0_23] % 12) + [MINUTE_SECOND] / 60)"
FULL = dict(x="0", y="0", width="450", height="450")


def point(radius, degrees):
    a = math.radians(degrees)
    return 225 + radius * math.sin(a), 225 - radius * math.cos(a)


def radius(turn):
    a = TAU * turn
    base = 184 - 12.6 * turn + 1.9 * math.sin(a / 3)
    return base * (1 - .060 * abs(math.sin(6*a)) * (1 + .28*math.cos(a-1)))


def silk(degrees):
    return point(radius(degrees/360), degrees)


def coords(points):
    return ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)


def plate(name, size, body, crop=False):
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / 'art.svg'
        png = Path(tmp) / 'art.png'
        svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">{body}</svg>')
        subprocess.run(['inkscape', str(svg), '-w', str(size*3), '-o', str(png)], check=True, capture_output=True)
        with Image.open(png) as image:
            output = image.resize((size, size), Image.Resampling.LANCZOS)
        left, top, right, bottom = output.getbbox() if crop else (0, 0, size, size)
        output.crop((left, top, right, bottom)).save(ROOT/'assets'/f'{name}.png')
        return dict(x=left, y=top, width=right-left, height=bottom-top)


def dial():
    parts = ['''<defs>
      <radialGradient id="enamel" cx=".29" cy=".21" r=".86">
        <stop stop-color="#194747"/><stop offset=".45" stop-color="#0c302f"/>
        <stop offset=".82" stop-color="#071c22"/><stop offset="1" stop-color="#050e15"/>
      </radialGradient>
      <linearGradient id="metal" x2=".8" y2="1"><stop stop-color="#775342"/>
        <stop offset=".22" stop-color="#ffdaa4"/><stop offset=".46" stop-color="#946546"/>
        <stop offset=".7" stop-color="#533e39"/><stop offset=".87" stop-color="#ddb886"/>
        <stop offset="1" stop-color="#533f37"/></linearGradient></defs>
      <circle cx="225" cy="225" r="223" fill="#12191b" stroke="url(#metal)" stroke-width="2"/>
      <circle cx="225" cy="225" r="217" fill="none" stroke="#65574a" stroke-width=".65"/>
      <circle cx="225" cy="225" r="194" fill="url(#enamel)" stroke="url(#metal)" stroke-width="2"/>''']
    for minute in range(60):
        a = minute*6
        parts.append(f'<polyline points="{coords([point(214 if minute%5 else 212,a),point(216,a)])}" stroke="#cbab80" stroke-width="1"/>')
        if minute % 5 == 0:
            x,y = point(204.5,a)
            parts.append(f'<text x="{x}" y="{y+4.3}" text-anchor="middle" fill="#f5d3a1" font-family="DejaVu Serif" font-size="12">{minute:02}</text>')
    for a in range(0,360,30):
        parts.append(f'<polyline points="{coords([point(2.3,a),point(192,a)])}" stroke="#719898" stroke-width=".85"/>')
        x,y = point(191,a)
        parts.append(f'<circle cx="{x}" cy="{y}" r="1.65" fill="#e9c98e"/>')
    for loop in range(12):
        pts = [silk(loop*360+i) for i in range(361)]
        parts.append(f'<polyline points="{coords(pts)}" fill="none" stroke="#72918b" stroke-opacity=".48" stroke-width=".85"/>')
    for i in range(46):
        angle = (i*137.508 + 11) % 360
        x,y = silk((i*7%12)*360+angle)
        r = .8 + (i*3%7)*.23
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#203e41" stroke="#99bfb7" stroke-width=".5"/><circle cx="{x-r*.28}" cy="{y-r*.35}" r="{r*.39}" fill="#e2efe0"/>')
    plate('enamel',450,''.join(parts))


def spider():
    art = ['''<defs><radialGradient id="opal" cx=".32" cy=".25" r=".78">
    <stop stop-color="#efffed"/><stop offset=".2" stop-color="#9df5cf"/>
    <stop offset=".52" stop-color="#20a49f"/><stop offset=".8" stop-color="#146066"/>
    <stop offset="1" stop-color="#122a38"/></radialGradient></defs>''']
    for sign in (1,-1):
        art.append(f'<g transform="translate(34 34) scale(1 {sign})" fill="none" stroke-linecap="round" stroke-linejoin="round">')
        for d in ['M4 2 Q12 6 16 15 L26 18','M2 3 L8 18 Q15 21 17 25',
                  'M0 3 L-6 17 Q-11 18 -14 23','M-2 2 L-15 11 L-25 9']:
            art.append(f'<path d="{d}" stroke="#1a191a" stroke-width="3.4"/><path d="{d}" stroke="#d9ad75" stroke-width="1.75"/>')
        art.append('</g>')
    art.append('''<path d="M13 34 Q18 21 29 24 Q38 26 37 34 Q38 41 29 44 Q18 46 13 34Z" fill="url(#opal)" stroke="#f6d9a3" stroke-width="1.5"/>
    <path d="M17 34 L23 31 L29 34 L23 37Z" fill="#175452" stroke="#e7e7b7" stroke-width=".8"/>
    <ellipse cx="39" cy="34" rx="6.2" ry="5.7" fill="url(#opal)" stroke="#dfba81" stroke-width="1.4"/>
    <path d="M44 31 Q48 29 49 31 M44 37 Q48 39 49 37" fill="none" stroke="#edc795" stroke-width="1.5"/>''')
    plate('orb_weaver',68,''.join(art))


def add(parent, tag, **attrs):
    return ET.SubElement(parent,tag,{key:str(value) for key,value in attrs.items()})


def transform(node,target,value):
    add(node,'Transform',target=target,value=value)


def image(parent,name,**box):
    node = add(parent,'PartImage',**box)
    add(node,'Image',resource=name)
    return node


def line(parent,p,q,color,width):
    shape = add(parent,'Line',startX=f'{p[0]:.2f}',startY=f'{p[1]:.2f}',endX=f'{q[0]:.2f}',endY=f'{q[1]:.2f}')
    add(shape,'Stroke',color=color,thickness=width)


def weave(parent):
    for loop in range(12):
        condition = add(parent,'Condition')
        expressions = add(condition,'Expressions')
        add(expressions,'Expression',name='complete').text = f'{TURN} >= {loop + 1}'
        add(expressions,'Expression',name='weaving').text = f'{TURN} >= {loop}'
        complete = add(condition,'Compare',expression='complete')
        weaving = add(condition,'Compare',expression='weaving')
        segments = []
        # The current turn still fades in span by span. Completed turns
        # draw the same geometry from a single bitmap each.
        for j in range(loop * 360, (loop + 1) * 360, 6):
            a = math.radians(j)
            light = (.5+.5*math.cos(a+.9))**1.6
            rgb = [round(c+(h-c)*light) for c,h in zip((103,161,157),(255,211,144))]
            color = '#'+bytes(rgb).hex()
            part = add(weaving,'PartDraw',**FULL)
            transform(part,'alpha',f'255 * clamp(({TURN} * 360 - {j}) / 6, 0, 1)')
            for k in (j,j+3):
                points = silk(k), silk(k+3)
                line(part,*points,color,1.5)
                segments.append(f'<polyline points="{coords(points)}" stroke="{color}" stroke-width="1.5" />')
        name = f'silk_turn_{loop}'
        image(complete,name,**plate(name,450,''.join(segments),crop=True))


def build():
    root = ET.Element('WatchFace',width='450',height='450',clipShape='CIRCLE')
    add(root,'Metadata',key='CLOCK_TYPE',value='ANALOG')
    add(root,'Metadata',key='PREVIEW_TIME',value='08:10:00')
    scene = add(root,'Scene',backgroundColor='#000000')
    active = add(scene,'Group',name='active',**FULL)
    add(active,'Variant',mode='AMBIENT',target='alpha',value='0')
    image(active,'enamel',**FULL)
    weave(active)
    orbit = add(active,'Group',name='orbit',**FULL)
    transform(orbit,'angle',ANGLE)
    r = f'(184 - 12.6 * {TURN} + 1.9 * sin(rad({TURN} * 120))) * (1 - 0.060 * abs(sin(rad({ANGLE} * 6))) * (1 + 0.28 * cos(rad({ANGLE}) - 1)))'
    pointer = add(orbit,'PartDraw',**FULL)
    for left,right in [((222,29),(225,33)),((225,33),(228,29))]:
        line(pointer,left,right,'#ffe5ac',2.3)
    carrier = add(orbit,'Group',name='spider_carrier',**FULL)
    transform(carrier,'y',f'-({r})')
    image(carrier,'orb_weaver',x=198,y=198,width=54,height=54)
    ambient = add(scene,'Group',name='ambient',alpha=0,**FULL)
    add(ambient,'Variant',mode='AMBIENT',target='alpha',value='255')
    ticks = add(ambient,'PartDraw',**FULL)
    for a in range(0,360,30):
        line(ticks,point(195,a),point(202,a),'#81918a',1.5)
    marker = add(ambient,'Group',name='ambient_minute',**FULL)
    transform(marker,'angle','[MINUTE] * 6')
    mark = add(marker,'PartDraw',**FULL)
    line(mark,point(179,0),point(194,0),'#c8d6c6',3)
    hour = add(ambient,'Group',name='ambient_hour',**FULL)
    transform(hour,'angle','([HOUR_0_23] % 12) * 30 + [MINUTE] / 2')
    hour_mark = add(hour,'PartDraw',**FULL)
    line(hour_mark,point(145,0),point(159,0),'#d1b48d',5)
    ET.indent(root)
    (ROOT/'watchface.xml').write_text(ET.tostring(root,encoding='unicode')+'\n')


if __name__ == '__main__':
    dial()
    spider()
    build()
