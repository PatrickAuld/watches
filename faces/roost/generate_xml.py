"""Rebuild Roost's canonical WFF from the miniature prints in assets/."""
import math
import random
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

ROOT = Path(__file__).parent
element = ET.SubElement


def seat(i):
    row, j = divmod(i, 20)
    x = 225 + (j - 9.5) * (16 - row) + (j // 5 - 1.5) * 9
    y = 244 + 39 * row + 19 * (1 - ((x - 208) / 210) ** 2) - .043 * (x - 225)
    return round(x), round(y)


def flock():
    # The last bird stays on the wire until the hour resets.
    rng = random.Random(43)
    birds = []
    for _ in range(5000):
        t = rng.random()
        x = 34 + 358 * t
        y = 55 + 150 * (1 - t) ** 6 + 75 * t ** 5 + 23 * math.sin(t * 10 - 0.6)
        x += rng.gauss(0, 9)
        y += rng.gauss(0, 7 + 18 * t)
        size = round(rng.uniform(10, 18) + 22 * (1 - t) ** 5)
        if math.hypot(x - 225, y - 225) + size / 2 > 221:
            continue
        if x > 354 and y > 139:
            continue
        if abs(x - 207) < 81 and y > 97:
            continue
        if all(math.hypot(x - a, (y - b) * 1.45) > .54 * (size + w)
               for a, b, w in birds):
            birds.append((round(x), round(y), size))
        if len(birds) == 59:
            return birds
    raise ValueError("Could not fit flock")


def picture(parent, resource, left=0, top=0, w=450, h=450, **transforms):
    part = element(parent, "PartImage", x=str(left), y=str(top), width=str(w), height=str(h))
    for key, value in transforms.items():
        element(part, "Transform", target=key, value=value)
    element(part, "Image", resource=resource)


def generate():
    face = ET.Element("WatchFace", width="450", height="450", clipShape="CIRCLE")
    element(face, "Metadata", key="PREVIEW_TIME", value="10:27:35")
    scene = element(face, "Scene", backgroundColor="#000000")
    rng = random.Random(8)
    poses = [rng.randrange(6) for _ in range(60)]
    for mode, name in enumerate(("evening", "night")):
        layer = element(scene, "Group", name=name, x="0", y="0", width="450",
                        height="450", alpha=str(255 * (1 - mode)))
        element(layer, "Variant", mode="AMBIENT", target="alpha", value=str(255 * mode))
        picture(layer, name)
        for i, pose in enumerate(poses):
            x, y = seat(i)
            picture(layer, f"perch_{mode}_{pose}", x - 8, y - 18, 16, 22,
                    alpha=f"255 * clamp({i+1} - [MINUTE], 0, 1)")

    for hour in range(1, 13):
        name = f"hour_{hour}"
        with Image.open(ROOT / "assets" / f"{name}.png") as numeral:
            w, h = numeral.size
        picture(scene, name, 207 - w // 2, 113, w, h,
                alpha=f"255 * (1 - clamp(abs([HOUR_1_12] - {hour}), 0, 1))")

    sky = element(scene, "Group", name="flight", x="0", y="0", width="450", height="450")
    element(sky, "Variant", mode="AMBIENT", target="alpha", value="0")
    for i, (x, y, w) in enumerate(flock(), 1):
        sx, sy = seat(i - 1)
        h = round(w * .75)
        # Ease out into formation in the first twenty seconds of each minute.
        t = f"pow(clamp(1 - 3 * ([MINUTE_SECOND] - {i}), 0, 1), 2)"
        picture(sky, f"wing_0_{rng.randrange(4)}", x - w // 2, y - h // 2, w, h,
                alpha=f"255 * clamp([MINUTE] - {i-1}, 0, 1)",
                x=f"{x-w//2} + ({sx-x}) * {t}",
                y=f"{y-h//2} + ({sy-12-y}) * {t}")
    ET.indent(face)
    ET.ElementTree(face).write(ROOT / "watchface.xml", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    generate()
