// The runner's judgements, kept apart from any browser so that they can be tested.
import path from 'node:path';

/** What a run may be called. Anything that does not say it is hardware is not device evidence. */
export function classify({ platform, qemu, characteristics, simulator }) {
  if (platform === 'emulation') return 'emulation';
  if (platform === 'android') {
    if (qemu === '1' || /emulator/.test(characteristics ?? '')) return 'emulation';
    return characteristics ? 'physical-device' : 'unconfirmed';
  }
  if (simulator === true) return 'emulation';
  return simulator === false ? 'physical-device' : 'unconfirmed';
}

/** `before` and `after` are the visual viewport around a tap, `field` the focused field's box in the layout viewport. */
export function keyboardOutcome(before, after, field, uncovered) {
  const taken = Math.round(before.height - after.height);
  if (taken < 100) return { outcome: 'unverified', note: 'no on-screen keyboard was seen to open' };
  const visible = field.top >= after.offsetTop && field.bottom <= after.offsetTop + after.height;
  return { outcome: visible && uncovered ? 'pass' : 'fail', note: `keyboard took ${taken}px; field ${visible ? '' : 'not '}in the visible part${uncovered ? '' : ', covered'}` };
}

export function evidenceDirAllowed(dir, repo) {
  const from = path.relative(path.resolve(repo), path.resolve(dir));
  return from !== '' && (from === '..' || from.startsWith(`..${path.sep}`) || path.isAbsolute(from));
}

export function sanitiseUrl(address) {
  const url = new URL(address);
  return `${url.origin}${url.pathname}`;
}
