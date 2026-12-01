import { renderWatchFace } from './vendor/wff-web.js';

const renderers = new WeakMap();

export async function renderWatchFaceFrame(canvas, options, elapsedMs, time) {
  const frameOptions = { ...options, elapsedMs, time, animate: false };
  let renderer = renderers.get(canvas);
  if (!renderer) {
    renderer = await renderWatchFace(canvas, frameOptions);
    renderers.set(canvas, renderer);
    return renderer;
  }
  await renderer.update(frameOptions);
  return renderer;
}
