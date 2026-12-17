import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const vendor = await readFile(new URL('../../preview/vendor/wff-web.js', import.meta.url), 'utf8');
const moduleText = `${vendor}\nexport { evaluateExpression };`;
const { evaluateExpression } = await import(`data:text/javascript;base64,${Buffer.from(moduleText).toString('base64')}`);
const xml = await readFile(new URL('./watchface.xml', import.meta.url), 'utf8');
const geometry = xml.match(/<Group name="solarGeometry"[\s\S]*?<\/Group>/)?.[0];
assert.ok(geometry);
const refs = [...geometry.matchAll(/<PartDraw name="([^"]+)"[^>]*>\s*<Transform target="angle" value="([^"]+)"\s*\/>\s*<Reference name="([^"]+)" source="angle"/g)]
  .map(([, name, expression, ref]) => {
    assert.equal(name, ref);
    return [name, expression.replaceAll('&gt;', '>').replaceAll('&lt;', '<').replaceAll('&amp;', '&')];
  });
assert.ok(refs.length > 70);

function evaluate(timestamp) {
  const date = new Date(timestamp);
  const sources = { SECONDS_SINCE_EPOCH: timestamp / 1000, MINUTE: date.getUTCMinutes(), HOUR_0_23: date.getUTCHours() };
  for (const [name, expression] of refs) {
    const angle = evaluateExpression(expression, { sources });
    assert.ok(Number.isFinite(angle) && angle > 0 && angle < 360, `${name}: ${angle}`);
    sources[`REFERENCE.${name}`] = angle;
  }
  const decodeTime = name => Math.round((sources[`REFERENCE.${name}`] - 100) * 15);
  return {
    daylight: Math.round((sources['REFERENCE.daylight'] - 50) / 100),
    sunrise: Math.round(decodeTime('sunrise')),
    sunset: Math.round(decodeTime('sunset')),
    now: Math.round(decodeTime('utcMinute')),
    start: decodeTime('phaseStart'),
    end: decodeTime('phaseEnd'),
  };
}

for (const [day, expectedRise, expectedSet] of [
  ['2026-03-20', 852, 1581],
  ['2026-06-21', 767, 1654],
  ['2026-12-17', 919, 1492],
  ['2028-02-29', 881, 1562],
]) {
  const midnight = Date.parse(`${day}T00:00:00Z`);
  const noon = evaluate(midnight + 20 * 3600000);
  assert.ok(Math.abs(noon.sunrise - expectedRise) <= 2);
  assert.ok(Math.abs(noon.sunset - expectedSet) <= 2);
  for (const [minute, daylight] of [[noon.sunrise - 1, 0], [noon.sunrise, 1], [noon.sunset - 1, 1], [noon.sunset, 0]]) {
    const result = evaluate(midnight + minute * 60000);
    assert.equal(result.daylight, daylight, `${day}, minute ${minute}`);
    assert.ok(result.start <= result.now && result.now < result.end);
  }
  for (const hour of [0, 8, 23, 24, 32]) {
    const result = evaluate(midnight + hour * 3600000);
    assert.ok(result.start <= result.now && result.now < result.end, `${day}, hour ${hour}`);
  }
}
console.log('Daymark solar transitions and on-screen reference values passed');
