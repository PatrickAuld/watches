import { renderWatchFaceFrame } from './render-frame.js';
import { loadCatalog, loadFace, prepare } from './render.js';

const root = './';
const startedAt = performance.now();
// Share the frame budget across visible thumbnails, resuming where the
// previous pass stopped so an expensive face cannot starve its neighbors.
const BUDGET_MS = 10;
const thumbs = new Map();
let cursor = 0;
let looping = false;

function schedule() {
  if (looping || document.hidden || ![...thumbs.values()].some(thumb => thumb.visible && thumb.input)) return;
  looping = true;
  requestAnimationFrame(loop);
}

function fail(thumb, error) {
  observer.unobserve(thumb.canvas);
  thumbs.delete(thumb.canvas);
  thumb.canvas.closest('.thumb').classList.add('thumb-error');
  console.warn(`${thumb.entry.slug}: ${error.message}`);
}

async function loop() {
  const visible = [...thumbs.values()].filter(thumb => thumb.visible && thumb.input);
  const deadline = performance.now() + BUDGET_MS;
  for (let drawn = 0; drawn < visible.length && !document.hidden; drawn++) {
    const thumb = visible[cursor++ % visible.length];
    if (!thumb.visible) continue;
    const time = new Date();
    const second = Math.floor(time.getTime() / 1000);
    const size = Math.min(450, Math.ceil(thumb.canvas.clientWidth * devicePixelRatio));
    if (!size || (!thumb.input.updatesWithinSecond && thumb.second === second && thumb.size === size)) continue;
    try {
      await renderWatchFaceFrame(thumb.canvas, { ...thumb.input, width: size, height: size },
        performance.now() - startedAt, time);
      thumb.second = second;
      thumb.size = size;
    } catch (error) {
      fail(thumb, error);
    }
    if (performance.now() >= deadline) break;
  }
  looping = false;
  schedule();
}

document.addEventListener('visibilitychange', schedule);

async function load(thumb) {
  try {
    thumb.input = await prepare(await loadFace(root, thumb.entry));
    schedule();
  } catch (error) {
    fail(thumb, error);
  }
}

const observer = new IntersectionObserver(entries => {
  for (const { target, isIntersecting } of entries) {
    const thumb = thumbs.get(target);
    if (!thumb) continue;
    thumb.visible = isIntersecting;
    if (isIntersecting && !thumb.loading) thumb.loading = load(thumb);
  }
  schedule();
});

const catalog = new Map((await loadCatalog(root)).map(entry => [entry.slug, entry]));
for (const canvas of document.querySelectorAll('canvas[data-face]')) {
  const entry = catalog.get(canvas.dataset.face);
  if (!entry?.xml) continue;
  thumbs.set(canvas, { canvas, entry, visible: false });
  observer.observe(canvas);
}
