import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { classify, keyboardOutcome, evidenceDirAllowed, forwardToPhone, sanitiseUrl, servedRevision } from './lib.mjs';

const PHONE = { platform: 'android', serial: 'R5CT1234ABC', androidPackage: 'com.android.chrome',
  userAgent: 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36',
  props: { 'ro.kernel.qemu': '', 'ro.boot.qemu': '', 'ro.hardware': 'qcom', 'ro.product.model': 'SM-S911B', 'ro.product.manufacturer': 'samsung',
    'ro.build.fingerprint': 'samsung/dm1qxxx/dm1q:14/UP1A/1:user/release-keys', 'ro.build.characteristics': 'phone' } };
const withProps = (props) => ({ ...PHONE, props: { ...PHONE.props, ...props } });
const HEADLESS = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/140.0.0.0 Safari/537.36';

test('an Android run is device evidence only when the browser is proven to be that phone\'s', () => {
  assert.equal(classify({ platform: 'emulation' }), 'emulation');
  assert.equal(classify(PHONE), 'physical-device');
  // A desktop browser behind a stubbed or mismatched adb.
  assert.equal(classify({ ...PHONE, userAgent: HEADLESS, androidPackage: undefined }), 'emulation');
  assert.equal(classify({ ...PHONE, androidPackage: undefined }), 'unconfirmed');
  assert.equal(classify({ ...PHONE, userAgent: 'Mozilla/5.0 (Macintosh) Chrome/140.0' }), 'unconfirmed');
  assert.equal(classify({ ...PHONE, serial: undefined }), 'unconfirmed');
  assert.equal(classify({ ...PHONE, serial: '192.168.1.5:5555' }), 'unconfirmed');
  assert.equal(classify({ platform: 'android' }), 'unconfirmed');
});

test('emulator signs are emulation, and a missing or unknown value is never a phone', () => {
  for (const props of [{ 'ro.kernel.qemu': '1' }, { 'ro.boot.qemu': '1' }, { 'ro.hardware': 'ranchu' }, { 'ro.hardware': 'goldfish' }, { 'ro.hardware': 'vbox86' },
    { 'ro.hardware': 'cutf_cvm' }, { 'ro.product.model': 'sdk_gphone64_arm64' }, { 'ro.product.model': 'Android SDK built for x86' },
    { 'ro.product.manufacturer': 'Genymotion' }, { 'ro.build.fingerprint': 'generic/sdk/generic:14/x:userdebug/test-keys' }, { 'ro.build.characteristics': 'emulator' }])
    assert.equal(classify(withProps(props)), 'emulation', JSON.stringify(props));
  assert.equal(classify({ ...PHONE, serial: 'emulator-5554' }), 'emulation');
  for (const name of ['ro.hardware', 'ro.product.model', 'ro.product.manufacturer', 'ro.build.fingerprint', 'ro.build.characteristics'])
    for (const value of ['', 'unknown', undefined]) assert.equal(classify(withProps({ [name]: value })), 'unconfirmed', `${name}=${value}`);
  assert.equal(classify(withProps({ 'ro.kernel.qemu': 'yes' })), 'unconfirmed');
});

test('an iPhone run needs the driver to say hardware and the browser to say iPhone', () => {
  const iphone = { platform: 'ios', simulator: false, userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) Safari/605' };
  assert.equal(classify(iphone), 'physical-device');
  assert.equal(classify({ ...iphone, simulator: true }), 'emulation');
  assert.equal(classify({ ...iphone, simulator: undefined }), 'unconfirmed');
  assert.equal(classify({ ...iphone, userAgent: HEADLESS }), 'emulation');
  assert.equal(classify({ ...iphone, userAgent: undefined }), 'unconfirmed');
});

test('the browser is reached only through a forward this run opened to the one attached phone', () => {
  const calls = [];
  const adb = (devices) => (...args) => { calls.push(args.join(' ')); return args[0] === 'devices' ? `List of devices attached\n${devices}` : '40123'; };
  assert.deepEqual(forwardToPhone(adb('R5CT1234ABC\tdevice')), { serial: 'R5CT1234ABC', port: 40123 });
  assert.equal(calls.at(-1), '-s R5CT1234ABC forward tcp:0 localabstract:chrome_devtools_remote');
  assert.throws(() => forwardToPhone(adb('')), /one authorised/);
  assert.throws(() => forwardToPhone(adb('A\tdevice\nB\tdevice')), /one authorised/);
  assert.throws(() => forwardToPhone(adb('A\tunauthorized')), /one authorised/);
  assert.equal(forwardToPhone(adb('A\tdevice\nB\tdevice'), 'B').serial, 'B');
});

test('the served revision is unknown unless it is given', () => {
  assert.equal(servedRevision(undefined), 'unknown');
  assert.equal(servedRevision('9b623a5'), '9b623a5');
});

const rect = (top) => ({ top, bottom: top + 44 });

test('a keyboard check passes only when a keyboard came up and the focused field stayed in sight', () => {
  const before = { height: 800, offsetTop: 0 }, after = { height: 450, offsetTop: 0 };
  assert.equal(keyboardOutcome(before, after, rect(200), true).outcome, 'pass');
  assert.equal(keyboardOutcome(before, after, rect(600), true).outcome, 'fail');
  assert.equal(keyboardOutcome(before, after, rect(200), false).outcome, 'fail');
  assert.equal(keyboardOutcome(before, before, rect(200), true).outcome, 'unverified');
});

test('evidence is never written inside the repository', () => {
  const repo = path.resolve('/work/repo');
  assert.equal(evidenceDirAllowed('/work/evidence', repo), true);
  assert.equal(evidenceDirAllowed('/work/repo-evidence', repo), true);
  assert.equal(evidenceDirAllowed('/work/repo', repo), false);
  assert.equal(evidenceDirAllowed('/work/repo/e2e/out', repo), false);
});

test('a link into the repository does not get evidence in', (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'evidence-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const repo = path.join(root, 'repo');
  fs.mkdirSync(path.join(repo, 'e2e'), { recursive: true });
  fs.mkdirSync(path.join(root, 'out'));
  fs.symlinkSync(path.join(repo, 'e2e'), path.join(root, 'link'));
  fs.symlinkSync(path.join(repo, 'not-yet'), path.join(root, 'dangling'));
  fs.symlinkSync(repo, path.join(root, 'repo-alias'));
  assert.equal(evidenceDirAllowed(path.join(root, 'link'), repo), false);
  assert.equal(evidenceDirAllowed(path.join(root, 'link', 'new', 'deeper'), repo), false);
  assert.equal(evidenceDirAllowed(path.join(root, 'dangling'), repo), false);
  assert.equal(evidenceDirAllowed(path.join(repo, 'e2e'), path.join(root, 'repo-alias')), false);
  assert.equal(evidenceDirAllowed(path.join(root, 'out', 'run'), repo), true);
});

test('addresses are kept without credentials, query or fragment', () => {
  assert.equal(sanitiseUrl('https://user:secret@site.example/en/?token=abc#x'), 'https://site.example/en/');
});
