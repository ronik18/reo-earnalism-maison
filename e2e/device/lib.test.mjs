import assert from 'node:assert/strict';
import path from 'node:path';
import test from 'node:test';
import { classify, keyboardOutcome, evidenceDirAllowed, sanitiseUrl } from './lib.mjs';

test('only a phone that says it is hardware counts as device evidence', () => {
  assert.equal(classify({ platform: 'emulation' }), 'emulation');
  assert.equal(classify({ platform: 'android', qemu: '', characteristics: 'phone' }), 'physical-device');
  assert.equal(classify({ platform: 'android', qemu: '1', characteristics: 'emulator' }), 'emulation');
  assert.equal(classify({ platform: 'android' }), 'unconfirmed');
  assert.equal(classify({ platform: 'ios', simulator: false }), 'physical-device');
  assert.equal(classify({ platform: 'ios', simulator: true }), 'emulation');
  assert.equal(classify({ platform: 'ios' }), 'unconfirmed');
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

test('addresses are kept without credentials, query or fragment', () => {
  assert.equal(sanitiseUrl('https://user:secret@site.example/en/?token=abc#x'), 'https://site.example/en/');
});
