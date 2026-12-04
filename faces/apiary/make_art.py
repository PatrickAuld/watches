#!/usr/bin/env python3
"""Bake the static wax and honey plates. Requires Pillow, NumPy, SciPy, Inkscape."""
from pathlib import Path
from math import cos, sin, pi
import subprocess

import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
DIM = 450
TILE = 72
INTERIOR = 29.5
CELLS = [
    (round(225 + 142 * sin(i * pi / 6)), round(225 - 142 * cos(i * pi / 6)))
    for i in range(12)
]
rng = np.random.default_rng(89)


def grid(n, ss):
    j, i = np.indices((n * ss, n * ss), dtype=np.float32)
    return (i + .5) / ss - n / 2, (j + .5) / ss - n / 2


def g(x, y, cx, cy, a, b):
    return np.exp(-(((x-cx)/a)**2 + ((y-cy)/b)**2))


def norm(x, y):
    # Signed distance in the normal direction to the nearest hex side.
    return np.maximum(abs(y), abs(x)*(.75**.5)+abs(y)*.5)


def noise(shape, ss):
    fine = rng.normal(size=shape).astype(np.float32)
    medium = gaussian_filter(fine, ss*1.2) * ss * 3
    large = gaussian_filter(fine, ss*5) * ss * 13
    return .43*fine + .42*medium + .75*large


def field(base, tint, intensity):
    return np.array(base) + intensity[..., None] * np.array(tint)


def mix(a, b, alpha):
    return a * (1-alpha[..., None]) + b * alpha[..., None]


def save_plate():
    ss = 3
    x, y = grid(DIM, ss)
    r = np.hypot(x, y)
    n = noise(r.shape, ss)
    ambient = .31*g(x,y,-85,-123,173,169)+.46*g(x,y,15,122,174,110)
    halo = np.exp(-((r-149)/48)**2)
    wax = field((10, 6, 5), (44, 25, 13), ambient+halo*.27+.07*n)
    wax *= (1-.68*np.clip((r-171)/58,0,1))[..., None]
    # Discrete carved bezel lips, with light coming from upper left.
    facing = -(x*.45 + y*.89) / np.maximum(1,r)
    bevel = np.exp(-((r-203)/2.3)**2) * (.10 + .12*np.maximum(0,facing))
    bevel += np.exp(-((r-197)/.85)**2) * (.25 + .36*np.maximum(0,facing))
    bevel += np.exp(-((r-92)/.75)**2) * (.11 + .21*np.maximum(0,-facing))
    wax += field((0,0,0),(72,40,21),bevel)
    # Wax cavities: a rounded raised lip and an inner wall with opposite illumination.
    for i,(cx,cy) in enumerate(CELLS):
        u=x+225-cx
        v=y+225-cy
        v2=v + .26*np.sin(u*.165+i*3)
        u2=u + .35*np.sin(v*.125+i*2)
        d = norm(u2,v2)
        lit = np.clip((-.62*u-.8*v)/34,-1,1)
        wax *= (1-.30*np.exp(-((norm(u-2,v-4)-30)/4.6)**2))[...,None]
        outer = np.exp(-((d-30.7)/2.1)**2)
        rim = field((42,23,13),(62,36,21), .35+.43*lit+.25*n)
        wax = mix(wax,rim,outer*.88)
        recess = np.clip((29.8-d)*ss,0,1)
        inner = np.exp(-((d-28.4)/1.75)**2)
        floor = field((13,7,5),(35,20,11),.12+.13*n+.28*g(u,v,12,17,25,16))
        floor += field((0,0,0),(40,22,11),inner*(.39-.27*lit))
        wax = mix(wax,floor,recess)
    plate = Image.fromarray(np.uint8(np.clip(wax,0,255))).resize((DIM,DIM),Image.Resampling.LANCZOS)
    # A few embedded pollen motes in the wax, not a repeating noise overlay.
    d = ImageDraw.Draw(plate)
    for _ in range(290):
        x,y = rng.uniform(27,423,2)
        if 97 < np.hypot(x-225,y-225) < 196:
            faint = rng.uniform(.20,.51)
            rgb = tuple(np.uint8(np.asarray(plate.getpixel((int(x),int(y))))*(1-faint) +
                                 faint*np.array([111,64,29])))
            d.point((int(x),int(y)), fill=rgb)
    plate.save(ASSETS/"wax.png",optimize=True)


def save_honey(variant):
    ss=5
    x,y = grid(TILE,ss)
    d = norm(x,y)
    n = noise(d.shape,ss)
    shift = (-1.8, 2.5, .25)[variant]
    light = np.clip(.29+.33*g(x,y,-9+shift,-15,35,35)+.34*g(x,y,9+shift,14,21,25)
                    +.15*g(x,y,4,21,21,10)-.34*(d/30)**4 + .012*n,0,1)
    stops = [(0,(105,41,9)),(.29,(156,67,11)),(.50,(212,104,19)),
             (.73,(247,157,44)),(1,(255,220,115))]
    rgb = np.stack([np.interp(light,[p for p,_ in stops],[c[ch] for _,c in stops])
                    for ch in range(3)],axis=-1)
    # A reflected window, distorted by the honey. The reflection does not move
    # with the fill; the separately drawn meniscus moves over it.
    contour = y+13+shift+.014*(x+6)**2+(.075+shift*.02)*x
    reflection = np.exp(-(contour/1.16)**2)*g(x,y,-7,-12,16,9)
    reflection += .34*np.exp(-((contour-3.2)/.52)**2)*g(x,y,-7,-10,18,8)
    crescent = np.exp(-((d-24.65)/.76)**2)*g(x,y,7,21,19,9)
    rgb = mix(rgb,np.array([255,226,159]),np.clip(.75*reflection+.44*crescent,0,1))
    # Submerged bubbles have a dark optical edge and two small caustics.
    for bx,by,br in (
        [(-14,5,2.5),(12,-8,1.5),(16,12,2.1),(-6,18,1.25),(-19,-5,.9),(4,9,1.1)],
        [(-6,8,2.1),(16,-8,1.4),(18,-5,.6),(6,16,1.25),(-17,2,.8),(3,19,.6)],
        [(-5,-2,1.2),(18,6,2.5),(-17,8,1.15),(-6,-16,1.45),(-10,-13,.7),(3,20,.6)],
    )[variant]:
        q = np.hypot(x-bx,y-by)
        rim=np.exp(-((q-br)/.35)**2)
        rgb=mix(rgb,np.array([113,45,6]),rim*.38)
        rgb=mix(rgb,np.array([255,219,133]),rim*g(x,y,bx-br*.65,by-br*.65,br,br)*.84)
    alpha=np.clip((INTERIOR*.75**.5-d)*ss,0,1)*255
    rgba=np.dstack((rgb,alpha))
    Image.fromarray(np.uint8(np.clip(rgba,0,255))).resize((TILE,TILE),Image.Resampling.LANCZOS).save(ASSETS/f"honey_{variant}.png",optimize=True)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    save_plate()
    for variant in range(3):
        save_honey(variant)
    subprocess.run(["inkscape",str(HERE/"bee.svg"),"--export-width=72",
                    f"--export-filename={ASSETS/'bee.png'}"],check=True)
