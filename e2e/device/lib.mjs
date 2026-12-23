// The runner's judgements, kept apart from any browser so that they can be tested.
import fs from 'node:fs';
import path from 'node:path';

const NEEDED = ['ro.hardware', 'ro.product.model', 'ro.product.manufacturer', 'ro.build.fingerprint', 'ro.build.characteristics'];
export const ANDROID_PROPS = ['ro.kernel.qemu', 'ro.boot.qemu', ...NEEDED];

function emulatorSigns(serial, props) {
  return /^emulator-/.test(serial ?? '') || props['ro.kernel.qemu'] === '1' || props['ro.boot.qemu'] === '1'
    || /goldfish|ranchu|vbox|cutf|cuttlefish/i.test(props['ro.hardware'] ?? '') || /sdk_|emulator|android sdk built/i.test(props['ro.product.model'] ?? '')
    || /genymotion/i.test(props['ro.product.manufacturer'] ?? '') || /^generic|emulator|sdk_/i.test(props['ro.build.fingerprint'] ?? '')
    || /emulator/i.test(props['ro.build.characteristics'] ?? '');
}

/** What a run may be called. `physical-device` needs every part proven; anything missing or unknown is not. */
export function classify({ platform, simulator, userAgent = '', serial, androidPackage, props = {} }) {
  if (platform === 'emulation' || /headless/i.test(userAgent)) return 'emulation';
  if (platform === 'ios') {
    if (simulator === true) return 'emulation';
    return simulator === false && /\(iPhone;/.test(userAgent) ? 'physical-device' : 'unconfirmed';
  }
  if (emulatorSigns(serial, props)) return 'emulation';
  const cable = Boolean(serial) && !serial.includes(':') && !serial.includes('._');
  const qemuKnown = ['ro.kernel.qemu', 'ro.boot.qemu'].every((name) => ['', '0'].includes(props[name]));
  const described = NEEDED.every((name) => props[name] && props[name] !== 'unknown');
  // Chrome on Android names its package to the debugger; a desktop browser does not.
  const browser = /Android/.test(userAgent) && Boolean(androidPackage);
  return cable && qemuKnown && described && browser ? 'physical-device' : 'unconfirmed';
}

/** Opens this run's own forward to the Chrome of the one attached phone, so that the browser driven is that phone's. */
export function forwardToPhone(adb, serial) {
  const ready = adb('devices').split('\n').slice(1).map((line) => line.split('\t')).filter(([, state]) => state?.trim() === 'device').map(([id]) => id);
  const chosen = serial ? ready.find((id) => id === serial) : ready.length === 1 ? ready[0] : undefined;
  if (!chosen) throw new Error('attach one authorised Android phone, or name it with --serial');
  const port = Number(adb('-s', chosen, 'forward', 'tcp:0', 'localabstract:chrome_devtools_remote'));
  if (!port) throw new Error('adb did not say which port it forwarded');
  return { serial: chosen, port };
}

export const servedRevision = (given) => given ?? 'unknown';

/** `before` and `after` are the visual viewport around a tap, `field` the focused field's box in the layout viewport. */
export function keyboardOutcome(before, after, field, uncovered) {
  const taken = Math.round(before.height - after.height);
  if (taken < 100) return { outcome: 'unverified', note: 'no on-screen keyboard was seen to open' };
  const visible = field.top >= after.offsetTop && field.bottom <= after.offsetTop + after.height;
  return { outcome: visible && uncovered ? 'pass' : 'fail', note: `keyboard took ${taken}px; field ${visible ? '' : 'not '}in the visible part${uncovered ? '' : ', covered'}` };
}

/** Where a path really leads, following links, also where the end of it does not exist yet. */
function real(target) {
  try { return fs.realpathSync.native(target); } catch (error) { if (error.code !== 'ENOENT') throw error; }
  const parent = path.dirname(target);
  if (parent === target) return target;
  const here = path.join(real(parent), path.basename(target));
  const link = fs.lstatSync(here, { throwIfNoEntry: false });
  return link?.isSymbolicLink() ? real(path.resolve(path.dirname(here), fs.readlinkSync(here))) : here;
}

export function evidenceDirAllowed(dir, repo) {
  const from = path.relative(real(path.resolve(repo)), real(path.resolve(dir)));
  return from !== '' && (from === '..' || from.startsWith(`..${path.sep}`) || path.isAbsolute(from));
}

export function sanitiseUrl(address) {
  const url = new URL(address);
  return `${url.origin}${url.pathname}`;
}
