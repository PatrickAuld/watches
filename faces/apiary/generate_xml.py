#!/usr/bin/env python3
"""Generate canonical WFF v4. Dynamic state is expressed entirely in WFF."""
from math import cos, sin, pi, sqrt
from pathlib import Path

from make_art import CELLS, INTERIOR, TILE

HERE = Path(__file__).resolve().parent
HOUR = "([HOUR_0_23] % 12)"
HALF = INTERIOR * sqrt(3) / 2
BOTTOM = TILE / 2 + HALF
LEVEL = f"({BOTTOM:.5f} - {2*HALF:.5f} * [MINUTE] / 60.0)"
# Width of a horizontal cross-section through the hexagon, slightly inset.
WIDTH = f"({2*INTERIOR-2.5:.5f} - abs({LEVEL} - {TILE/2:g}) * 1.15470)"
FULL = "255 * clamp({} - {}, 0, 1)"
PLATES = (0, 1, 0, 2, 1, 2, 0, 1, 2, 0, 2, 1)

def variant(value):
    return f'<Variant mode="AMBIENT" target="alpha" value="{value}" />'

def part_image(x, y, w, h, name, inner=""):
    return (f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}">'
            f'{inner}<Image resource="{name}" /></PartImage>')

def transform(target, value):
    return f'<Transform target="{target}" value="{value}" />'

def line(x1,y1,x2,y2,color,thickness):
    return (f'<Line startX="{x1:.3f}" startY="{y1:.3f}" endX="{x2:.3f}" endY="{y2:.3f}">'
            f'<Stroke color="{color}" thickness="{thickness}" cap="ROUND" /></Line>')

def hexagon(cx, cy, radius, color, thickness):
    pts = [(cx+radius*cos(i*pi/3),cy+radius*sin(i*pi/3)) for i in range(6)]
    return "".join(line(*pts[i-1],*pts[i],color,thickness) for i in range(6))

def group(x,y,w,h,name,body,attrs=""):
    return f'<Group x="{x}" y="{y}" width="{w}" height="{h}" name="{name}"{attrs}>{body}</Group>'

def draw(w,h,body,attrs=""):
    return f'<PartDraw x="0" y="0" width="{w}" height="{h}" {attrs}>{body}</PartDraw>'

def ellipse(x,y,w,h,color,inner=""):
    return f'<Ellipse x="{x:.3f}" y="{y:.3f}" width="{w}" height="{h}">{inner}<Fill color="{color}" /></Ellipse>'

def surface(color, height, offset):
    return ellipse(0,0,56,height,color,
                   transform("x",f"({TILE:g} - {WIDTH}) / 2.0") +
                   transform("y",f"{LEVEL} + {offset}") +
                   transform("width",WIDTH))

def construct():
    from xml.dom.minidom import parseString
    ticks = ""
    for sec in range(60):
        a = sec*pi/30
        sa, ca = sin(a), cos(a)
        if sec % 5 == 0:
            r = 76.6 if sec % 15 else 79
            ticks += line(225+72*sa,225-72*ca,225+r*sa,225-r*ca,
                          "#967044" if sec % 15 else "#E0AB72",1.15 if sec % 15 else 1.55)
        else:
            ticks += ellipse(225+73.8*sa-.68,225-73.8*ca-.68,1.36,1.36,"#614221")

    full = "".join(part_image(x-36,y-36,TILE,TILE,f"honey_{PLATES[i]}",
                             transform("alpha",FULL.format(HOUR,i)))
                   for i,(x,y) in enumerate(CELLS))

    # One small offscreen mask per visible frame, not one full-screen mask
    # or 60 pre-rendered minute images. The bright edge is a vector meniscus.
    expressions = "".join(f'<Expression name="cell{i}">{HOUR} == {i} &amp;&amp; [MINUTE] &gt; 0</Expression>'
                          for i in range(12))
    branches = ""
    for i,(x,y) in enumerate(CELLS):
        mask = (f'<Rectangle x="0" y="{BOTTOM:.5f}" width="{TILE}" height="1">'
                +transform("y",LEVEL)+transform("height",f"{TILE} - {LEVEL}")
                +'<Fill color="#FFFFFF" /></Rectangle>')
        cut = group(0,0,TILE,TILE,f"minute-mask-{i+1}",part_image(0,0,TILE,TILE,f"honey_{PLATES[i]}")
                    +draw(TILE,TILE,mask,'renderMode="MASK"'))
        lip = draw(TILE,TILE,surface("#BBFFCF78",2.5,-.7)+surface("#9EFFF1AE",.9,-.25))
        branches += f'<Compare expression="cell{i}">' + group(x-36,y-36,TILE,TILE,f"minute-cell-{i+1}",cut+lip) + '</Compare>'
    active = f"<Condition><Expressions>{expressions}</Expressions>{branches}</Condition>"

    # Sparse and readable AOD: no bitmap, pooling, glow, or seconds updates.
    empty_aod = draw(450,450,"".join(hexagon(x,y,28,"#493324",1.25) for x,y in CELLS))
    filled_aod = "".join(draw(450,450,transform("alpha",FULL.format(HOUR,i))+
                              hexagon(x,y,28,"#BD864B",1.8)) for i,(x,y) in enumerate(CELLS))
    aod_minutes = ""
    for i,(x,y) in enumerate(CELLS):
        aod_minutes += f'<Compare expression="cell{i}">' + group(x-36,y-36,TILE,TILE,f"aod-minute-{i+1}",
                            draw(TILE,TILE,surface("#BD864B",1.55,-.60))) + '</Compare>'
    ambient = group(0,0,450,450,"ambient",variant(255)+empty_aod+filled_aod+
                    f"<Condition><Expressions>{expressions}</Expressions>{aod_minutes}</Condition>",
                    ' alpha="0"')

    # Rotating bounded group keeps the bee on a clockwise tangent. Its vector
    # source is baked to a tiny bitmap; no animation frames or per-pixel work.
    bee = group(126,126,198,198,"seconds-bee",transform("angle","[SECOND] * 6")
                +part_image(78,5,42,42,"bee"))
    # Small apiary maker's mark in the otherwise quiet middle.
    mark = ('<PartText x="168" y="213" width="114" height="24">'
            '<Text align="CENTER"><Font family="serif" size="13" color="#D0A56F">A P I A R Y</Font></Text></PartText>')
    brand = draw(450,450,line(212,241,220,241,"#6D4627",1)+line(230,241,238,241,"#6D4627",1)
                 +hexagon(225,241,2.7,"#A37139",.85))
    awake = group(0,0,450,450,"awake",variant(0)+part_image(0,0,450,450,"wax")
                  +full+active+draw(450,450,ticks)+mark+brand+bee)
    xml = ('<WatchFace width="450" height="450" clipShape="CIRCLE">'
           '<Metadata key="CLOCK_TYPE" value="ANALOG" />'
           '<Metadata key="PREVIEW_TIME" value="10:09:08" />'
           f'<Scene backgroundColor="#000000">{awake}{ambient}</Scene></WatchFace>')
    formatted = parseString(xml).toprettyxml(indent="  ",encoding="utf-8").decode("utf-8")
    header, rest = formatted.split("\n",1)
    return header+"\n<!-- Generated by generate_xml.py; edit the generator, then regenerate. -->\n"+rest

if __name__ == "__main__":
    (HERE/"watchface.xml").write_text(construct(),encoding="utf-8")
