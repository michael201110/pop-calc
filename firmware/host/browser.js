import createCalculator from './calculator.js';
let lastState, run, wasm;
import { createTutor } from './tutor.js';
const updateTutor = createTutor(sendCommand);
let motionFrame = 0;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
function syncMotionPreference() { if (wasm?._set_ui_motion) wasm._set_ui_motion(reducedMotion.matches ? 0 : 1); }
const image = lcdCtx.createImageData(854,480);
const pending = [];
const themeKey = 'popcalc.appearance';
function readTheme() {
  try { return localStorage.getItem(themeKey) === 'light' ? 'light' : 'dark'; }
  catch { return 'dark'; }
}
function rememberTheme(theme) {
  try { localStorage.setItem(themeKey, theme); } catch { /* private storage may be unavailable */ }
}
function sendCommand(cmd) {
  if (!run) { pending.push(cmd); return; }
  const state = run(cmd);
  const next = JSON.parse(state);
  if ((next.theme === 'dark' || next.theme === 'light') && next.theme !== lastState?.theme) rememberTheme(next.theme);
  if (!lastState || next.page !== lastState.page || next.message !== lastState.message ||
      next.expression !== lastState.expression || next.camera_motion !== lastState.camera_motion ||
      next.camera_position_mm !== lastState.camera_position_mm) pollState(next);
  else lastState = next;
  updateTutor(next);
  const ptr = wasm._pixels();
  if ((wasm._ui_motion_active?.() || next.camera_moving) && !document.hidden && !motionFrame) {
    motionFrame = requestAnimationFrame(() => {
      motionFrame = 0;
      if (!document.hidden) sendCommand('');
    });
  }
  if (!ptr) return;
  const src = wasm.HEAPU16, dest = image.data;
  for (let i=ptr>>>1, j=0; j<dest.length; ++i,j+=4) {
    const c = src[i];
    dest[j] = (c>>>11)*255/31;
    dest[j+1] = ((c>>>5)&63)*255/63;
    dest[j+2] = (c&31)*255/31;
    dest[j+3] = 255;
  }
  lcdCtx.putImageData(image,0,0);
  screenTex.needsUpdate = true;
}
async function startScreen() {
  try {
    wasm = await createCalculator();
    wasm._boot();
    syncMotionPreference();
    reducedMotion.addEventListener('change', () => { syncMotionPreference(); sendCommand(''); });
    run = wasm.cwrap('dispatch','string',['string']);
    sendCommand('theme ' + readTheme());
    for (const cmd of pending.splice(0)) sendCommand(cmd);
    setInterval(() => { if (!document.hidden && !motionFrame) sendCommand(''); }, 80);
  } catch (error) {
    console.error(error);
    $('fwState').textContent = 'Reload to retry';
  }
}
