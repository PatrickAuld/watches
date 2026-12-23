"""Generate Futeiji's canonical Wear OS Watch Face Format scene.

Futeiji (不定時法) is the Edo-period system of unequal hours: the daylight
between sunrise and sunset is shared out as six hours and the night as six
more, so an hour stretches and shrinks with the seasons. The face is a pillar
of twelve plates, sized each day from the day's sunrise and sunset. A pointer
moves down the pillar; the plate it is in names the Edo hour.
"""

from pathlib import Path
import math
import xml.etree.ElementTree as ET


SIZE = 450
TOP, BOTTOM = 46, 404
SPAN = BOTTOM - TOP
X0, X1 = 196, 254  # pillar edges
LATITUDE = math.radians(37.7652)
LONGITUDE = -122.2416

NAMES = ['Rabbit', 'Dragon', 'Snake', 'Horse', 'Sheep', 'Monkey',
         'Rooster', 'Dog', 'Boar', 'Rat', 'Ox', 'Tiger']
COUNTS = [6, 5, 4, 9, 8, 7, 6, 5, 4, 9, 8, 7]

GROUND = '#120E0C'
DAY_FILL, DAY_EDGE, DAY_INK = '#C49654', '#ECCE96', '#28190D'
NIGHT_FILL, NIGHT_EDGE, NIGHT_INK = '#343A56', '#60688C', '#C8CEE6'
POINTER = '#E84834'
PAPER = '#F6ECDC'
DIM = '#968C80'


def element(parent, tag, **attributes):
    return ET.SubElement(parent, tag, {key: str(value) for key, value in attributes.items()})


def transform(part, target, value):
    element(part, 'Transform', target=target, value=value)


def ambient(part, alpha):
    element(part, 'Variant', mode='AMBIENT', target='alpha', value=alpha)


def group(parent, name):
    return element(parent, 'Group', name=name, x=0, y=0, width=SIZE, height=SIZE)


def draw(parent, name=None, **attributes):
    if name:
        attributes['name'] = name
    return element(parent, 'PartDraw', **{'x': 0, 'y': 0, 'width': SIZE, 'height': SIZE, **attributes})


def line(part, x1, y1, x2, y2, color, thickness, cap='ROUND'):
    shape = element(part, 'Line', startX=x1, startY=y1, endX=x2, endY=y2)
    element(shape, 'Stroke', color=color, thickness=thickness, cap=cap)
    return shape


def dot(part, x, y, diameter, color):
    shape = element(part, 'Ellipse', x=x - diameter / 2, y=y - diameter / 2,
                    width=diameter, height=diameter)
    element(shape, 'Fill', color=color)


# Values the face works out once per frame are kept as references. Each is
# encoded in the rotation of a tiny on-screen source behind the ground, as on
# Daymark, so fractional values survive and the watch never discards them.
ENCODING = {
    'day': None,
    'minute': (100, 1 / 15),     # UTC minutes, roughly -1500..3900
    'angle': (20, 0.5),          # degrees, 0..360 -> 20..200
    'ratio': (50, 100),          # 0..2.5
    'y': (20, 0.5),              # screen y, 0..450 -> 20..245
    'index': (50, 10),           # 0..11 -> 50..160
}


def reference(parent, name, formula, kind):
    if kind == 'day':
        return f'({formula})'
    origin, scale = ENCODING[kind]
    part = element(parent, 'PartDraw', name=name, x=224, y=224, width=2, height=2)
    transform(part, 'angle', f'{origin} + ({formula}) * {scale:.12g}')
    element(part, 'Reference', name=name, source='angle', defaultValue=origin)
    dot(part, 1, 1, 1, GROUND)
    return f'(([REFERENCE.{name}] - {origin}) / {scale:.12g})'


def solar_events(parent, day, offset):
    """Sunrise and sunset in UTC minutes from 00:00 UTC on the observing day.

    US Naval Observatory approximate solar coordinates at Alameda solar noon,
    with the standard -0.833 degree altitude for refraction and the Sun's
    radius. Same model as Daymark and Sundial II.
    """
    suffix = {-1: 'Previous', 0: 'Today', 1: 'Tomorrow'}[offset]
    d = f'({day} + {offset + 0.83:g} - 10957.5)'
    anomaly = f'rad((357.529 + 0.98560028 * {d}) % 360)'
    mean = reference(parent, f'meanLongitude{suffix}', f'(280.459 + 0.98564736 * {d}) % 360', 'angle')
    longitude = f'rad({mean} + 1.915 * sin({anomaly}) + 0.020 * sin(2 * {anomaly}))'
    obliquity = f'rad(23.439 - 0.00000036 * {d})'
    declination = reference(parent, f'declination{suffix}',
                            f'deg(asin(sin({obliquity}) * sin({longitude}))) + 90', 'angle')
    declination = f'rad({declination} - 90)'
    ascension = f'deg(atan2(cos({obliquity}) * sin({longitude}), cos({longitude})))'
    correction = f'(({mean} - {ascension} + 540) % 360 - 180)'
    noon = f'({720 - 4 * LONGITUDE:.4f} - 4 * {correction} + {offset * 1440})'
    hour_angle = reference(parent, f'hourAngle{suffix}',
                           f'deg(acos(({math.sin(math.radians(-0.833)):.9f} - '
                           f'{math.sin(LATITUDE):.9f} * sin({declination})) / '
                           f'({math.cos(LATITUDE):.9f} * cos({declination}))))', 'angle')
    noon = reference(parent, f'solarNoon{suffix}', noon, 'minute')
    sunrise = reference(parent, f'sunrise{suffix}', f'round({noon} - 4 * {hour_angle})', 'minute')
    sunset = reference(parent, f'sunset{suffix}', f'round({noon} + 4 * {hour_angle})', 'minute')
    return sunrise, sunset


def edo_day(parent):
    # The observing date rolls over at midnight Alameda standard time, as on
    # Daymark, so the same solar day holds on both sides of midnight UTC.
    day = reference(parent, 'observingDay', 'floor(([SECONDS_SINCE_EPOCH] - 28800) / 86400)', 'day')
    now = reference(parent, 'utcMinute', f'[SECONDS_SINCE_EPOCH] / 60 - 1440 * {day}', 'minute')
    rise_previous, set_previous = solar_events(parent, day, -1)
    rise_today, set_today = solar_events(parent, day, 0)
    rise_tomorrow, _ = solar_events(parent, day, 1)
    # The Edo day runs from sunrise to the next sunrise. Before dawn we are
    # still in the night that began at yesterday's sunset.
    after = f'({now} >= {rise_today})'
    start = reference(parent, 'dawn', f'{after} ? {rise_today} : {rise_previous}', 'minute')
    dusk = reference(parent, 'dusk', f'{after} ? {set_today} : {set_previous}', 'minute')
    end = reference(parent, 'nextDawn', f'{after} ? {rise_tomorrow} : {rise_today}', 'minute')
    day_hour = reference(parent, 'dayHour', f'({dusk} - {start}) / 6', 'minute')
    night_hour = reference(parent, 'nightHour', f'({end} - {dusk}) / 6', 'minute')
    cycle = f'({end} - {start})'
    current = reference(parent, 'edoHour',
                        f'{now} < {dusk} ? clamp(floor(({now} - {start}) / {day_hour}), 0, 5) '
                        f': clamp(6 + floor(({now} - {dusk}) / {night_hour}), 6, 11)', 'index')
    current = f'round({current})'
    # The watch's offset from UTC, from its own clock, so plate times read in
    # local time through daylight saving.
    offset = reference(parent, 'utcOffset',
                       '([HOUR_0_23] * 60 + [MINUTE] - floor([SECONDS_SINCE_EPOCH] / 60) % 1440 + 2160) % 1440 - 720',
                       'minute')
    bounds = []
    for i in range(13):
        at = f'{start} + {i} * {day_hour}' if i <= 6 else f'{dusk} + {i - 6} * {night_hour}'
        bounds.append(at)
    ys = [reference(parent, f'plate{i}Y', f'{TOP} + {SPAN} * (({at}) - {start}) / {cycle}', 'y')
          for i, at in enumerate(bounds)]
    pointer = reference(parent, 'pointerY', f'{TOP} + {SPAN} * clamp(({now} - {start}) / {cycle}, 0, 1)', 'y')
    return dict(now=now, start=start, dusk=dusk, day_hour=day_hour, night_hour=night_hour,
                current=current, offset=offset, bounds=bounds, ys=ys, pointer=pointer)


def text(parent, label, *, x, y, width, size, color, align='CENTER', family='serif',
         parameters=(), opacity=None, spacing=0, weight=None):
    height = size + 8
    # WFF wants whole numbers for part geometry and font sizes.
    part = element(parent, 'PartText', x=0 if isinstance(x, str) else round(x),
                   y=0 if isinstance(y, str) else round(y - height / 2), width=width, height=height)
    if isinstance(x, str):
        transform(part, 'x', x)
    if isinstance(y, str):
        transform(part, 'y', f'{y} - {height / 2:g}')
    if opacity is not None:
        transform(part, 'alpha', opacity)
    font_attributes = dict(family=family, size=size, color=color, letterSpacing=spacing)
    if weight:
        font_attributes['weight'] = weight
    font = element(element(part, 'Text', align=align), 'Font', **font_attributes)
    if parameters:
        template = element(font, 'Template')
        template.text = label
        for value in parameters:
            element(template, 'Parameter', expression=value)
    else:
        font.text = label
    return part


def build():
    root = ET.Element('WatchFace', width=str(SIZE), height=str(SIZE), clipShape='CIRCLE')
    element(root, 'Metadata', key='CLOCK_TYPE', value='DIGITAL')
    element(root, 'Metadata', key='PREVIEW_TIME', value='10:09:00')
    scene = element(root, 'Scene', backgroundColor='#000000')
    edo = edo_day(group(scene, 'edoDay'))
    ys, current = edo['ys'], edo['current']

    ground = draw(scene, 'ground')
    ambient(ground, 0)
    element(element(ground, 'Rectangle', x=0, y=0, width=SIZE, height=SIZE), 'Fill', color=GROUND)

    # The pillar: six day plates from sunrise, six night plates from sunset.
    pillar = group(scene, 'pillar')
    # Plate outlines are drawn only in ambient: the group is hidden otherwise.
    outlines = element(scene, 'Group', name='ambientOutlines', x=0, y=0, width=SIZE, height=SIZE, alpha=0)
    element(outlines, 'Variant', mode='AMBIENT', target='alpha', value=255)
    for i in range(12):
        day = i < 6
        top, bottom = ys[i], ys[i + 1]
        plate = draw(pillar, f'plate{i}')
        ambient(plate, 0)
        transform(plate, 'alpha', f'{current} == {i} ? 255 : {i} < {current} ? 150 : 215')
        rect = element(plate, 'Rectangle', x=X0, y=0, width=X1 - X0, height=10)
        transform(rect, 'y', f'{top} + 1')
        transform(rect, 'height', f'clamp({bottom} - {top} - 2, 1, {SPAN})')
        element(rect, 'Fill', color=DAY_FILL if day else NIGHT_FILL)
        element(rect, 'Stroke', color=DAY_EDGE if day else NIGHT_EDGE, thickness=0.8)

        outline = draw(outlines, f'plateOutline{i}')
        transform(outline, 'alpha', f'{current} == {i} ? 210 : 90')
        rect = element(outline, 'Rectangle', x=X0, y=0, width=X1 - X0, height=10)
        transform(rect, 'y', f'{top} + 1')
        transform(rect, 'height', f'clamp({bottom} - {top} - 2, 1, {SPAN})')
        element(rect, 'Stroke', color='#8C8C8C', thickness=1)

        middle = f'(({top} + {bottom}) / 2)'
        count = text(pillar, str(COUNTS[i]), x=X0, y=middle, width=X1 - X0, size=11,
                     color=DAY_INK if day else NIGHT_INK, weight='BOLD')
        ambient(count, 0)

        # Hour names to the left: dim, with the present hour lit.
        dim = text(pillar, NAMES[i], x=86, y=middle, width=90, size=10, color=DIM, align='END')
        transform(dim, 'alpha', f'{current} == {i} ? 0 : 255')
        ambient(dim, 0)
        lit = text(pillar, NAMES[i], x=86, y=middle, width=90, size=10, color=PAPER, align='END')
        transform(lit, 'alpha', f'{current} == {i} ? 255 : 0')

        # Where each plate begins, by the clock.
        local = f'((round({edo["bounds"][i]}) + {edo["offset"]} + 2880) % 1440)'
        start = text(pillar, '%02d:%02d', x=X1 + 7, y=f'{top} + 6', width=40, size=8,
                     color='#6E665E', align='START', family='monospace',
                     parameters=(f'floor({local} / 60)', f'{local} % 60'))
        ambient(start, 0)

    captions = group(scene, 'captions')
    ambient(captions, 0)
    text(captions, 'SUNRISE · DAY HOUR %d MIN', x=105, y=28, width=240, size=8,
         color='#AA9678', spacing=0.12, parameters=(f'round({edo["day_hour"]})',))
    text(captions, 'SUNSET', x=X1 + 7, y=f'{ys[6]} + 15', width=50, size=7,
         color='#8A7E70', align='START', family='monospace', spacing=0.1)
    text(captions, 'NIGHT HOUR %d MIN', x=105, y=422, width=240, size=8,
         color='#7A7EA0', spacing=0.12, parameters=(f'round({edo["night_hour"]})',))

    # The pointer, and the clock time beside it.
    py = edo['pointer']
    hand = group(scene, 'pointer')
    mark = element(hand, 'PartDraw', x=0, y=0, width=SIZE, height=20, name='pointerMark')
    transform(mark, 'y', f'{py} - 10')
    line(mark, X0 - 15, 10, X0 - 5, 10, POINTER, 6)
    line(mark, X0 - 4, 10, X1 + 3, 10, POINTER, 1.6)
    dot(mark, X0 - 15, 10, 6, POINTER)

    # The digits follow the pointer but stay inside the round display.
    label_y = f'clamp({py}, 120, 334)'
    tether = draw(hand, 'tether')
    ambient(tether, 120)
    # It starts past the column of plate times so it never strikes one out.
    link = line(tether, X1 + 38, 0, X1 + 46, 0, '#C0E84834', 1, cap='BUTT')
    transform(link, 'startY', py)
    transform(link, 'endY', label_y)

    clock = '%d:%02d'
    hours = '[IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12]'
    text(hand, clock, x=X1 + 48, y=label_y, width=140, size=30, color=PAPER, align='START',
         parameters=(hours, '[MINUTE]'))
    # AM or PM sits above the digits, the Edo hour below them.
    for label, state in (('AM', 0), ('PM', 1)):
        period = text(hand, label, x=X1 + 50, y=f'{label_y} - 25', width=30, size=8,
                      color='#BEB09C', align='START', spacing=0.12)
        transform(period, 'alpha', f'[IS_24_HOUR_MODE] == 0 && [AMPM_STATE] == {state} ? 255 : 0')
    for i, name in enumerate(NAMES):
        hour = text(hand, f'hour of the {name}', x=X1 + 50, y=f'{label_y} + 24', width=120,
                    size=9, color='#D6C6AE', align='START')
        transform(hour, 'alpha', f'{current} == {i} ? 255 : 0')
    return root


if __name__ == '__main__':
    face = build()
    ET.indent(face, '  ')
    Path(__file__).with_name('watchface.xml').write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- Generated by faces/futeiji/generate_xml.py. -->\n'
        + ET.tostring(face, encoding='unicode') + '\n', encoding='utf-8')
