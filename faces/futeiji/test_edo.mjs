import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const vendor = await readFile(new URL('../../preview/vendor/wff-web.js', import.meta.url), 'utf8');
const moduleText = `${vendor}\nexport { evaluateExpression };`;
const { evaluateExpression } = await import(`data:text/javascript;base64,${Buffer.from(moduleText).toString('base64')}`);
const xml = await readFile(new URL('./watchface.xml', import.meta.url), 'utf8');
const block = xml.match(/<Group name="edoDay"[\s\S]*?<\/Group>/)?.[0];
assert.ok(block);
const unescape = text => text.replaceAll('&gt;', '>').replaceAll('&lt;', '<').replaceAll('&amp;', '&');
const refs = [...block.matchAll(/<PartDraw name="([^"]+)"[^>]*>\s*<Transform target="angle" value="([^"]+)"\s*\/>\s*<Reference name="([^"]+)" source="angle"/g)]
  .map(([, name, expression, ref]) => {
    assert.equal(name, ref);
    return [name, unescape(expression)];
  });
assert.ok(refs.length > 30);

const zone = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Los_Angeles', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' });
const decode = (sources, name, origin, scale) => (sources[`REFERENCE.${name}`] - origin) / scale;

function evaluate(timestamp) {
  const parts = Object.fromEntries(zone.formatToParts(new Date(timestamp)).map(p => [p.type, Number(p.value)]));
  const sources = { SECONDS_SINCE_EPOCH: Math.floor(timestamp / 1000), HOUR_0_23: parts.hour, MINUTE: parts.minute };
  for (const [name, expression] of refs) {
    const angle = evaluateExpression(expression, { sources });
    assert.ok(Number.isFinite(angle) && angle > 0 && angle < 360, `${name}: ${angle}`);
    sources[`REFERENCE.${name}`] = angle;
  }
  const minute = name => decode(sources, name, 100, 1 / 15);
  const y = name => decode(sources, name, 20, 0.5);
  return {
    now: minute('utcMinute'), dawn: minute('dawn'), dusk: minute('dusk'), nextDawn: minute('nextDawn'),
    sunrise: Math.round(minute('sunriseToday')), sunset: Math.round(minute('sunsetToday')),
    offset: Math.round(minute('utcOffset')), hour: Math.round(decode(sources, 'edoHour', 50, 10)),
    plates: Array.from({ length: 13 }, (_, i) => y(`plate${i}Y`)), pointer: y('pointerY'),
  };
}

// Same USNO model as Daymark, so the same reference sunrise and sunset (UTC minutes).
for (const [day, rise, set] of [['2026-03-20', 852, 1581], ['2026-06-21', 767, 1654], ['2026-12-17', 919, 1492]]) {
  const noon = evaluate(Date.parse(`${day}T20:00:00Z`));
  assert.ok(Math.abs(noon.sunrise - rise) <= 2, `${day} sunrise ${noon.sunrise}`);
  assert.ok(Math.abs(noon.sunset - set) <= 2, `${day} sunset ${noon.sunset}`);
}

// Through a whole year, every ten minutes: the pointer stays inside the
// pillar and inside the plate that names the hour, and DST shows up in the
// local offset.
const start = Date.parse('2026-01-01T00:00:00Z');
for (let t = start; t < start + 366 * 86400000; t += 600000) {
  const r = evaluate(t);
  assert.ok(r.dawn <= r.now && r.now < r.nextDawn, new Date(t).toISOString());
  assert.ok(r.dawn < r.dusk && r.dusk < r.nextDawn);
  assert.ok([-480, -420].includes(r.offset), `offset ${r.offset}`);
  for (let i = 0; i < 12; i++) assert.ok(r.plates[i + 1] > r.plates[i] + 10, `plate ${i} too thin`);
  assert.ok(Math.abs(r.plates[0] - 46) < 0.5 && Math.abs(r.plates[12] - 404) < 0.5);
  assert.ok(r.plates[r.hour] - 0.5 <= r.pointer && r.pointer <= r.plates[r.hour + 1] + 0.5,
    `${new Date(t).toISOString()}: pointer ${r.pointer} outside plate ${r.hour}`);
  assert.equal(r.hour < 6, r.now < r.dusk);
}
console.log('Futeiji sunrise, sunset and hour plates passed for a year at ten-minute steps');
