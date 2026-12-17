"""Generate Daymark's canonical Wear OS Watch Face Format scene."""

from pathlib import Path
import math
import xml.etree.ElementTree as ET


SIZE = 450
HORIZON = 151
FOREGROUND = 415
AMBER = '#F2BA78'
WATER = '#A9FFF4'
LATITUDE = math.radians(37.7652)
LONGITUDE = -122.2416


def element(parent, tag, **attributes):
    return ET.SubElement(parent, tag, {key: str(value) for key, value in attributes.items()})


def transform(part, target, value):
    element(part, 'Transform', target=target, value=value)


def ambient(part, alpha):
    element(part, 'Variant', mode='AMBIENT', target='alpha', value=alpha)


def group(parent, name):
    return element(parent, 'Group', name=name, x=0, y=0, width=SIZE, height=SIZE)


def draw(parent, **attributes):
    return element(parent, 'PartDraw', x=0, y=0, width=SIZE, height=SIZE, **attributes)


def reference(parent, name, formula):
    # Keep the reference source on screen, behind the seascape. Encoding in a
    # rotation preserves fractional values without moving the source offscreen.
    if name == 'observingDay':
        return f'({formula})'
    if name.startswith('meanLongitude'):
        origin, scale = 20, 0.5
    elif name.startswith('eclipticLongitude'):
        origin, scale = 20, 25
    elif name.startswith('declination'):
        origin, scale = 100, 180
    elif name == 'sunElevation':
        origin, scale = 100, 1
    elif name == 'daylight' or name == 'perspective' or name.endswith('Ratio'):
        origin, scale = 50, 100
    elif name.endswith('Y'):
        origin, scale = 20, 0.5
    else:
        origin, scale = 100, 1 / 15
    part = element(parent, 'PartDraw', name=name, x=224, y=224, width=2, height=2)
    transform(part, 'angle', f'{origin} + ({formula}) * {scale:.12g}')
    element(part, 'Reference', name=name, source='angle', defaultValue=origin)
    dot(part, 1, 1, 1, '#000000')
    decoded = f'(([REFERENCE.{name}] - {origin}) / {scale:.12g})'
    if name in {'utcMinute', 'sunrise', 'sunset', 'daylight', 'phaseStart',
                'phaseEnd', 'phaseMinutes', 'minutesToHorizon'}:
        return f'round({decoded})'
    return decoded


def solar_events(parent, day, offset):
    # USNO approximate solar coordinates at Alameda solar noon. The hour angle
    # includes refraction and the Sun's radius (standard -0.833 degree altitude).
    suffix = {-1: 'Previous', 0: 'Today', 1: 'Tomorrow'}[offset]
    d = f'({day} + {offset + 0.83:g} - 10957.5)'
    anomaly = f'rad((357.529 + 0.98560028 * {d}) % 360)'
    mean = reference(parent, f'meanLongitude{suffix}', f'(280.459 + 0.98564736 * {d}) % 360')
    longitude = reference(parent, f'eclipticLongitude{suffix}',
                          f'rad({mean} + 1.915 * sin({anomaly}) + 0.020 * sin(2 * {anomaly}))')
    obliquity = f'rad(23.439 - 0.00000036 * {d})'
    declination = reference(parent, f'declination{suffix}', f'asin(sin({obliquity}) * sin({longitude}))')
    ascension = f'deg(atan2(cos({obliquity}) * sin({longitude}), cos({longitude})))'
    correction = f'(({mean} - {ascension} + 540) % 360 - 180)'
    noon = f'({720 - 4 * LONGITUDE:.4f} - 4 * {correction} + {offset * 1440})'
    hour_angle = (f'deg(acos(({math.sin(math.radians(-0.833)):.9f} - '
                  f'{math.sin(LATITUDE):.9f} * sin({declination})) / '
                  f'({math.cos(LATITUDE):.9f} * cos({declination}))))')
    return noon, hour_angle, declination


def solar_phase(parent):
    # The observing date rolls over at midnight Alameda standard time. This
    # keeps the same solar day on both sides of midnight UTC and across DST.
    day = reference(parent, 'observingDay', 'floor(([SECONDS_SINCE_EPOCH] - 28800) / 86400)')
    now = reference(parent, 'utcMinute', f'floor([SECONDS_SINCE_EPOCH] / 60) - 1440 * {day}')
    previous_noon, previous_angle, _ = solar_events(parent, day, -1)
    noon, angle, declination = solar_events(parent, day, 0)
    next_noon, next_angle, _ = solar_events(parent, day, 1)
    noon = reference(parent, 'solarNoon', noon)
    elevation = reference(parent, 'sunElevation',
                          f'deg(asin({math.sin(LATITUDE):.9f} * sin({declination}) + '
                          f'{math.cos(LATITUDE):.9f} * cos({declination}) * cos(rad(({now} - {noon}) / 4))))')
    rising = f'({now} < {noon})'
    sunrise = reference(parent, 'sunrise', f'round({noon} - 4 * {angle})')
    sunset = reference(parent, 'sunset', f'round({noon} + 4 * {angle})')
    last_sunset = f'round({previous_noon} + 4 * {previous_angle})'
    next_sunrise = f'round({next_noon} - 4 * {next_angle})'
    daylight = reference(parent, 'daylight', f'{now} >= {sunrise} && {now} < {sunset} ? 1 : 0')
    start = reference(parent, 'phaseStart', f'{daylight} ? {sunrise} : ({now} < {sunrise} ? {last_sunset} : {sunset})')
    end = reference(parent, 'phaseEnd', f'{daylight} ? {sunset} : ({now} < {sunrise} ? {sunrise} : {next_sunrise})')
    length = reference(parent, 'phaseMinutes', f'{end} - {start}')
    remaining = reference(parent, 'minutesToHorizon', f'{end} - {now}')
    # The short season gives more weight to the cubic term, crowding distant
    # bands while leaving more room between the near, elapsed hour contours.
    curve = reference(parent, 'perspective', f'clamp((930 - {length}) / 360, 0.24, 0.9)')
    return daylight, start, now, remaining, length, curve, elevation, rising


def line(part, x1, y1, x2, y2, color, thickness):
    shape = element(part, 'Line', startX=x1, startY=y1, endX=x2, endY=y2)
    element(shape, 'Stroke', color=color, thickness=thickness, cap='ROUND')
    return shape


def dot(part, x, y, diameter, color):
    shape = element(part, 'Ellipse', x=x - diameter / 2, y=y - diameter / 2,
                    width=diameter, height=diameter)
    element(shape, 'Fill', color=color)


def image(parent, resource, height, y, opacity=None, scale=None):
    part = element(parent, 'PartImage', x=0, y=0 if isinstance(y, str) else y,
                   width=SIZE, height=height)
    if isinstance(y, str):
        transform(part, 'y', y)
    if opacity is not None:
        transform(part, 'alpha', opacity)
    if scale is not None:
        transform(part, 'scaleX', scale)
    element(part, 'Image', resource=resource)
    return part


def sky(parent, elevation, rising):
    # The clear-sky palette follows elevation through the twilight thresholds.
    # Crossfades leave some of the underlying cloud texture visible.
    twilight = f'clamp(({elevation} + 18) / 12, 0, 1)'
    low_sun = f'clamp(({elevation} + 8) / 8, 0, 1)'
    daylight = f'clamp(({elevation} - 2) / 24, 0, 1)'
    layers = (
        ('blueHour', '#0D1733 #29385A #645172 #A66C78', f'235 * {twilight}'),
        ('dawnLight', '#182947 #4F5978 #AF7981 #F7B874', f'{rising} ? 237 * {low_sun} : 0'),
        ('duskLight', '#19263F #4D3F65 #A45265 #F39255', f'{rising} ? 0 : 237 * {low_sun}'),
        ('daylightBlue', '#153853 #245B88 #3A81A6 #6DA9BF', f'242 * {daylight}'),
    )
    for name, colors, opacity in layers:
        layer = draw(parent, name=name)
        transform(layer, 'alpha', opacity)
        rect = element(layer, 'Rectangle', x=0, y=0, width=SIZE, height=HORIZON)
        fill = element(rect, 'Fill', color=colors.split()[0])
        element(fill, 'LinearGradient', startX=0, startY=24, endX=0, endY=HORIZON,
                colors=colors, positions='0 0.5 0.82 1')


def text(parent, label, width, x, y, size, color, *, parameters=(), opacity=None, spacing=0):
    part = element(parent, 'PartText', x=0 if isinstance(x, str) else x,
                   y=0 if isinstance(y, str) else y, width=width, height=size + 8)
    if isinstance(x, str):
        transform(part, 'x', x)
    if isinstance(y, str):
        transform(part, 'y', y)
    if opacity is not None:
        transform(part, 'alpha', opacity)
    font = element(element(part, 'Text', align='CENTER'), 'Font', family='monospace',
                   size=size, color=color, letterSpacing=spacing)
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
    element(root, 'Metadata', key='CLOCK_TYPE', value='ANALOG')
    element(root, 'Metadata', key='PREVIEW_TIME', value='10:09:00')
    scene = element(root, 'Scene', backgroundColor='#000000')
    data = group(scene, 'solarGeometry')
    day, start, now, remaining, length, curve, elevation, rising = solar_phase(data)

    def project(name, minutes):
        ratio = reference(data, name + 'Ratio', f'clamp(({minutes}) / {length}, 0, 1)')
        return reference(data, name, f'{HORIZON} + {FOREGROUND - HORIZON} * '
                         f'{ratio} * (1 - {curve} + {curve} * {ratio} * {ratio})')

    water = project('waterlineY', remaining)
    crossed = project('crossedHourY', f'{remaining} + [MINUTE]')
    following = project('nextHourY', f'{remaining} + [MINUTE] - 60')

    active = group(scene, 'seaAndHourBands')
    ambient(active, 0)
    image(active, 'daymark_night', SIZE, 0)
    image(active, 'daymark_sea', SIZE, 0, f'255 * clamp(({elevation} + 12) / 24, 0, 1)')
    sky(active, elevation, rising)

    # Dark water in the wake. The next hour and previous hour use the same
    # projection as the water, including the partial hours at phase boundaries.
    wake = element(draw(active), 'Rectangle', x=0, y=HORIZON, width=SIZE, height=SIZE - HORIZON)
    transform(wake, 'y', water)
    transform(wake, 'height', f'{SIZE} - {water}')
    element(wake, 'Fill', color='#65030C18')

    # Draw only whole civil hours that fall within this solar phase. The small
    # labels fade before their contours are too close together to read.
    for delta in range(-15, 16):
        if delta == 0:
            continue
        minutes = f'({remaining} + [MINUTE] - ({delta * 60}))'
        y = project(f'hour{delta + 15}Y', minutes)
        visible = f'{minutes} > 0 && {minutes} < {length}'
        opacity = 61 if delta < 0 else 165 if delta == 1 else 123
        image(active, 'hour_contour', 16, f'{y} - 8',
              f'({visible}) ? {opacity} : 0', f'0.94 + ({y} - {HORIZON}) / 2400')
        # Near the horizon the cubic projection has a nonzero slope, but
        # that still produces bands too close for type.
        spacing = f'({y} - {HORIZON})'
        text(active, '%02d', 25, f'84 + clamp(({y} - 319) * 0.9, 0, 85)',
             f'{y} - 10', 11, '#ADCFD5', parameters=(f'([HOUR_0_23] + {delta + 24}) % 24',),
             opacity=f'({visible}) ? {105 if delta < 0 else 190} * clamp(({spacing} - 28) / 65, 0, 1) : 0')

    location = text(scene, 'ALAMEDA', 180, 135, 88, 10, '#D2E3EA', spacing=0.28)
    ambient(location, 0)

    # The horizon remains fixed while the day/night label identifies its event.
    horizon = draw(scene, name='horizon')
    ambient(horizon, 120)
    line(horizon, 41, HORIZON, 409, HORIZON, '#83F8AC68', 1)
    line(horizon, 160, HORIZON, 290, HORIZON, AMBER, 1.3)
    dot(horizon, 225, HORIZON, 6.2, '#FFE1A8')
    text(scene, 'SUNSET', 110, 170, 122, 12, AMBER, spacing=0.25, opacity=f'{day} ? 255 : 0')
    text(scene, 'SUNRISE', 110, 170, 122, 12, AMBER, spacing=0.25, opacity=f'{day} ? 0 : 255')

    ruler = group(scene, 'currentHourAndMinuteSpan')
    # A short sounding line makes the progress between the last and next hour
    # directly visible. Its caps still work during the first and last partial hours.
    gauge = draw(ruler)
    stem = line(gauge, 225, HORIZON, 225, HORIZON, '#A68AE2DF', 1.2)
    transform(stem, 'startY', following)
    transform(stem, 'endY', crossed)
    for y, width, color in ((following, 10, '#D49DD9D6'), (crossed, 24, '#C09DE4DF')):
        cap = line(gauge, 225 - width / 2, HORIZON, 225 + width / 2, HORIZON, color, 1.4)
        transform(cap, 'startY', y)
        transform(cap, 'endY', y)

    crossed_band = image(ruler, 'hour_contour', 16, f'{crossed} - 8',
                         f'{now} - [MINUTE] >= {start} ? 166 : 0', '0.98')
    ambient(crossed_band, 0)
    water_glow = image(ruler, 'waterline', 28, f'{water} - 14',
                       f'73 + 182 * clamp(({water} - {HORIZON}) / 12, 0, 1)', scale='1.04')
    ambient(water_glow, 0)
    marker = element(ruler, 'PartDraw', x=0, y=0, width=SIZE, height=18, name='minuteMarker')
    transform(marker, 'y', f'{water} - 9')
    line(marker, 208, 9, 242, 9, WATER, 1.4)
    dot(marker, 225, 9, 7.4, '#E6FFFB')
    dot(marker, 225, 9, 3.2, '#5DDDD4')

    # Bring the moving labels inward near the bottom of the round display.
    hour_inset = f'clamp(({crossed} - 330) * 0.58, 0, 50)'
    minute_inset = f'clamp(({water} - 330) * 0.55, 0, 47)'
    text(ruler, '%02d', 52, f'123 + {hour_inset}', f'clamp({crossed} + 4, 0, 397)',
         30, '#DCEBEA', parameters=('[HOUR_0_23]',))
    text(ruler, '%02d', 52, f'275 - {minute_inset}', f'{water} - 37',
         30, WATER, parameters=('[MINUTE]',))
    return root


if __name__ == '__main__':
    face = build()
    ET.indent(face, '  ')
    Path(__file__).with_name('watchface.xml').write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- Generated by faces/daymark/generate_xml.py. -->\n'
        + ET.tostring(face, encoding='unicode') + '\n', encoding='utf-8')
