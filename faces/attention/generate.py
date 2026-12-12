"""Generate Attention's print, timed brushwork and WFF (Pillow, NumPy)."""
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
FONT = "/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf"
CENTERS = (93, 176, 274, 357)
Y, X = np.mgrid[0:450, 0:450]
rng = np.random.default_rng(31)


def typeset():
    font = ImageFont.truetype(FONT, 760)
    for n in range(10):
        mask = Image.new("L", (700, 900))
        ImageDraw.Draw(mask).text((50, 50), str(n), 255, font, stroke_width=12)
        mask = mask.crop(mask.getbbox()).resize((54 if n == 1 else 78, 224), Image.Resampling.LANCZOS)
        stock = rng.normal(0, 5, (224, 78, 1)) + [241, 232, 210]
        digit = Image.fromarray(stock.clip(0, 255).astype("uint8"))
        alpha = Image.new("L", digit.size)
        alpha.paste(mask, ((78 - mask.width) // 2, 0))
        digit.putalpha(alpha)
        digit.save(ASSETS / f"figure_{n}.png")


def brush(start, end, width, bend):
    # Coordinates along and across the stroke. Bristles keep their own
    # pressure and run out of pigment at different points along the path.
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    length = np.hypot(dx, dy)
    t = ((X - x) * dx + (Y - y) * dy) / length**2
    normal = ((X - x) * dy - (Y - y) * dx) / length
    arc = bend * np.sin(np.pi*t) + 2 * np.sin(9*t)
    pressure = np.interp(t, [0, .09, .32, .7, 1], [.62, 1.12, .82, .64, .33])
    q = (normal - arc) / (width * pressure)
    fiber = np.clip((q * 32 + 64).astype(int), 0, 127)

    def noise():
        return rng.normal(size=128)[fiber]

    edge = rng.normal(size=t.shape)
    first = .013 * noise() + .035 * q + .005 * edge
    last = .94 + .09 * noise() + .014 * edge
    density = 1.34 - abs(q)**3 - .59*t + .31*noise() + .09*edge
    ink = np.clip(3*density, 0, 1) * (t >= first) * (t <= last)
    red = np.array([255, 55, 20]) + (noise()*11 + edge*8)[:, :, None]
    paint = np.dstack((red, 255*ink)).clip(0, 255).astype("uint8")
    return Image.fromarray(paint), t


def performance():
    gestures = [
        ((123, 102), (67, 357), 19, -7),
        ((205, 55), (143, 392), 24, 4),
        ((299, 66), (245, 410), 20, 8),
        ((379, 115), (324, 362), 21, -6),
        ((39, 304), (422, 138), 18, 11),
    ]
    layer = Image.new("RGBA", (450, 450))
    frames = [layer]
    times = [1000]
    for i, gesture in enumerate(gestures):
        mark, t = brush(*gesture)
        prior = layer
        for step in range(1, 7):
            progress = step / 6
            layer = prior.copy()
            if i < 4:
                # The eraser runs just ahead of the brush. Keep neighbouring
                # figures intact and take the colon with the second digit.
                left, right = (0, 135, 232, 316, 450)[i:i+2]
                front = 78 + progress * 310 + rng.normal(0, 5, X.shape)
                wipe = (X >= left) & (X < right) & (Y < front)
                layer.paste((0, 0, 0, 255), mask=Image.fromarray(wipe))
            fresh = Image.new("RGBA", layer.size)
            fresh.paste(mark, mask=Image.fromarray(t <= progress * 1.23))
            layer = Image.alpha_composite(layer, fresh)
            frames.append(layer)
            times.append(35 if step < 6 else 825)
    frames[0].save(ASSETS / "glance.webp", save_all=True, append_images=frames[1:],
                   duration=times, lossless=True, method=4, loop=1)
    frames[0].save(ASSETS / "clear.png")


def score():
    add = ET.SubElement
    face = ET.Element("WatchFace", width="450", height="450", clipShape="CIRCLE")
    add(face, "Metadata", key="CLOCK_TYPE", value="DIGITAL")
    add(face, "Metadata", key="PREVIEW_TIME", value="18:42:00")
    scene = add(face, "Scene", backgroundColor="#000000")
    clock = add(scene, "Group", name="clock", x="0", y="0", width="450", height="450")
    add(clock, "Variant", mode="AMBIENT", target="alpha", value="54")
    for x, source, count in zip(CENTERS, ("floor([HOUR_0_23] / 10)", "[HOUR_0_23] % 10",
                                        "floor([MINUTE] / 10)", "[MINUTE] % 10"), (3, 10, 6, 10)):
        for n in range(count):
            part = add(clock, "PartImage", x=str(x-39), y="113", width="78", height="224")
            add(part, "Transform", target="alpha", value=f"255 * clamp(1 - abs({source} - {n}), 0, 1)")
            add(part, "Image", resource=f"figure_{n}")
    colon = add(clock, "PartDraw", x="218", y="170", width="14", height="110")
    for y in ("0", "96"):
        dot = add(colon, "Ellipse", x="0", y=y, width="14", height="14")
        add(dot, "Fill", color="#f1e8d2")
    ink = add(scene, "Group", name="attention", x="0", y="0", width="450", height="450")
    add(ink, "Variant", mode="AMBIENT", target="alpha", value="0")
    part = add(ink, "PartAnimatedImage", x="0", y="0", width="450", height="450")
    add(part, "AnimationController", play="ON_VISIBLE TAP", beforePlaying="HIDE", afterPlaying="HIDE")
    add(part, "AnimatedImage", resource="glance", format="WEBP")
    add(part, "Thumbnail", resource="clear")
    ET.indent(face)
    ET.ElementTree(face).write(ROOT / "watchface.xml", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    typeset()
    performance()
    score()
