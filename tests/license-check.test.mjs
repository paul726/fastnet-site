// node tests/license-check.test.mjs — the daily license check against an
// in-memory KV, a throwaway signing key and a stubbed Stripe.
import assert from 'node:assert/strict';
import { mintLicense } from '../functions/api/license.js';
import * as check from '../functions/api/license-check.js';

class FakeKV {
  constructor() { this.map = new Map(); }
  async get(key) { return this.map.has(key) ? this.map.get(key).value : null; }
  async put(key, value, opts = {}) { this.map.set(key, { value, opts }); }
  async delete(key) { this.map.delete(key); }
  async list({ prefix = '' } = {}) {
    const keys = [...this.map.keys()].filter((k) => k.startsWith(prefix)).sort()
      .map((name) => ({ name, metadata: this.map.get(name).opts.metadata }));
    return { keys, list_complete: true };
  }
}

// A key pair of our own: the real private key never comes near the tests.
const pair = await crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
const pkcs8 = Buffer.from(await crypto.subtle.exportKey('pkcs8', pair.privateKey)).toString('base64');
const pem = `-----BEGIN PRIVATE KEY-----\n${pkcs8}\n-----END PRIVATE KEY-----`;
const publicB64 = Buffer.from(await crypto.subtle.exportKey('raw', pair.publicKey)).toString('base64');

// Stripe, stubbed: which orders are refunded, and whether it answers at all.
const stripe = { refunded: new Set(), down: false, calls: 0 };
globalThis.fetch = async (url) => {
  stripe.calls++;
  if (stripe.down) return new Response(JSON.stringify({ error: { message: 'unavailable' } }), { status: 503 });
  const u = new URL(url);
  if (u.pathname.startsWith('/v1/checkout/sessions/')) {
    const id = decodeURIComponent(u.pathname.split('/').pop());
    return new Response(JSON.stringify({ id, payment_intent: 'pi_' + id }));
  }
  if (u.pathname === '/v1/charges') {
    const order = u.searchParams.get('payment_intent').slice(3);
    return new Response(JSON.stringify({ data: [{ refunded: stripe.refunded.has(order) }] }));
  }
  return new Response('{}', { status: 404 });
};

const env = { LICENSES: new FakeKV(), LICENSE_PUBLIC_KEY: publicB64, STRIPE_SECRET_KEY: 'test' };
const machineA = 'a'.repeat(64), machineB = 'b'.repeat(64);
const post = (body, e = env) => check.onRequestPost({
  request: new Request('https://x/api/license-check', { method: 'POST', body: typeof body === 'string' ? body : JSON.stringify(body) }),
  env: e,
});
const ask = async (body, e = env) => { const res = await post(body, e); return { http: res.status, ...(await res.json()) }; };
const req = (key, machine = machineA, more = {}) => ({ key, machine, platform: 'mac', version: '1.0 (21)', ...more });

const good = await mintLicense(pem, 'buyer@example.com', 'cs_test_good', 1700000000);

// A good license on its first computer.
let out = await ask(req(good));
assert.deepEqual(out, { http: 200, status: 'ok', machines: 1 });
const stored = env.LICENSES.map.get('m:cs_test_good:' + machineA);
assert.ok(stored, 'the computer is noted against the order');
assert.deepEqual(Object.keys(JSON.parse(stored.value)).sort(), ['checks', 'first', 'last', 'platform', 'version'],
  'what is kept: dates, platform, version, a count. No email, no key, no address');
assert.equal(stored.opts.expirationTtl, 400 * 86400, 'a computer not seen for 400 days drops out');
assert.ok(![...env.LICENSES.map.values()].some((v) => v.value.includes('buyer@example.com')), 'the email is stored nowhere');

// The same computer again is still one computer; a second one makes two.
out = await ask(req(good));
assert.equal(out.machines, 1);
assert.equal(JSON.parse(env.LICENSES.map.get('m:cs_test_good:' + machineA).value).checks, 2);
out = await ask(req(good, machineB, { platform: 'windows', version: '0.1.6' }));
assert.deepEqual(out, { http: 200, status: 'ok', machines: 2 });

// The store's list lags behind writes (seen live: the second check of a
// computer came back as 0 computers). A computer that is checking in counts
// whether or not the list shows it yet.
{
  const laggy = { ...env, LICENSES: Object.assign(Object.create(env.LICENSES), { list: async () => ({ keys: [] }) }) };
  assert.equal((await ask(req(good), laggy)).machines, 1, 'never fewer than the one that is asking');
}

// Stripe is asked once per order per day, not once per check.
assert.equal(stripe.calls, 2, 'one session lookup and one charge lookup for three checks');

// A key with a pasted line break is the same key.
out = await ask(req(good.slice(0, 30) + '\n' + good.slice(30)));
assert.equal(out.status, 'ok');

// A refunded order is refused, and the refusal is remembered.
const refundedKey = await mintLicense(pem, 'gone@example.com', 'cs_test_refunded', 1700000000);
stripe.refunded.add('cs_test_refunded');
out = await ask(req(refundedKey));
assert.deepEqual(out, { http: 200, status: 'refunded', machines: 1 });
assert.equal(env.LICENSES.map.get('refund:cs_test_refunded').value, '1');

// A refund made after the last check is seen once the day's answer has lapsed.
stripe.refunded.add('cs_test_good');
assert.equal((await ask(req(good))).status, 'ok', 'still the cached answer');
env.LICENSES.map.delete('refund:cs_test_good');
assert.equal((await ask(req(good))).status, 'refunded');
stripe.refunded.delete('cs_test_good');
env.LICENSES.map.delete('refund:cs_test_good');

// Stripe being down never turns a good license into a refused one, and the
// non-answer is not remembered.
const fresh = await mintLicense(pem, 'new@example.com', 'cs_test_fresh', 1700000000);
stripe.down = true;
assert.equal((await ask(req(fresh))).status, 'ok');
assert.equal(env.LICENSES.map.has('refund:cs_test_fresh'), false);
stripe.down = false;

// A license withdrawn by hand, by email or by order.
const withdrawn = await mintLicense(pem, ' Withdrawn@Example.com ', 'gift-1', 1700000000);
assert.equal((await ask(req(withdrawn))).status, 'ok', 'a gift license needs no Stripe order');
const emailHash = Buffer.from(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('withdrawn@example.com'))).toString('hex');
await env.LICENSES.put('revoked:' + emailHash, '2026-12-01');
assert.equal((await ask(req(withdrawn))).status, 'revoked');
await env.LICENSES.delete('revoked:' + emailHash);
assert.equal((await ask(req(withdrawn))).status, 'ok', 'and given back');
await env.LICENSES.put('revoked-order:gift-1', '2026-12-01');
assert.equal((await ask(req(withdrawn))).status, 'revoked');

// A key we did not sign: refused, and nothing is looked up or stored for it.
const other = await crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
const otherPem = `-----BEGIN PRIVATE KEY-----\n${Buffer.from(await crypto.subtle.exportKey('pkcs8', other.privateKey)).toString('base64')}\n-----END PRIVATE KEY-----`;
const forged = await mintLicense(otherPem, 'buyer@example.com', 'cs_test_forged', 1700000000);
const sizeBefore = env.LICENSES.map.size, callsBefore = stripe.calls;
assert.deepEqual(await ask(req(forged)), { http: 200, status: 'invalid', machines: 0 });
assert.deepEqual(await ask(req('not.a-key')), { http: 200, status: 'invalid', machines: 0 });
const tampered = good.replace(/^./, (c) => (c === 'e' ? 'f' : 'e'));
assert.equal((await ask(req(tampered))).status, 'invalid');
assert.equal(env.LICENSES.map.size, sizeBefore, 'nothing stored');
assert.equal(stripe.calls, callsBefore, 'Stripe not asked');

// Requests that are not in the expected form are bad requests, not verdicts:
// the app treats those as "no answer" and carries on.
assert.equal((await post('not json')).status, 400);
assert.equal((await post(req(good, 'short'))).status, 400);
assert.equal((await post(req(good, machineA.toUpperCase()))).status, 400);
assert.equal((await post(req(good, machineA, { platform: 'linux' }))).status, 400);
assert.equal((await post(req(good, machineA, { version: 'x'.repeat(41) }))).status, 400);
assert.equal((await post({ machine: machineA, platform: 'mac', version: '1' })).status, 400);
assert.equal((await post(req('k'.repeat(9000)))).status, 413);

// One license cannot fill the store: past 50 computers they are counted, not recorded.
const many = await mintLicense(pem, 'many@example.com', 'gift-many', 1700000000);
for (let i = 0; i < 52; i++) await ask(req(many, i.toString(16).padStart(64, '0')));
assert.equal([...env.LICENSES.map.keys()].filter((k) => k.startsWith('m:gift-many:')).length, 50);

// Not set up: no verdict.
assert.equal((await post(req(good), { LICENSE_PUBLIC_KEY: publicB64 })).status, 503);
assert.equal((await check.onRequest({ request: new Request('https://x/api/license-check') })).status, 405);

// The built-in public keys are the ones the apps ship: a key signed by anyone else fails against them.
assert.equal(await check.readLicense(good), null);
assert.equal(check.PUBLIC_KEYS_B64.length, 2, 'two keys during the rotation');
assert.equal(check.PUBLIC_KEYS_B64[0], 'J6CgowtU/D91m/L6upG4qLKtE3q/woCT+zy3KLuHDrs=', 'the new key first');
assert.ok(check.PUBLIC_KEYS_B64.includes('ht+IgkW7v9VMq2XNXDUwuP8Ihw8/zKSIZcDkzEDHjBM='), 'the old key still accepted');

// ---- Signing-key rotation -------------------------------------------------
// Two pairs of our own: "v2" (new) and "v1" (retiring). Stripe, stubbed again:
// which checkout sessions exist, paid, and bought with which email.
const newPair = await crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
const pemOf = async (p) => `-----BEGIN PRIVATE KEY-----\n${Buffer.from(await crypto.subtle.exportKey('pkcs8', p.privateKey)).toString('base64')}\n-----END PRIVATE KEY-----`;
const rawOf = async (p) => Buffer.from(await crypto.subtle.exportKey('raw', p.publicKey)).toString('base64');
const newPem = await pemOf(newPair), newB64 = await rawOf(newPair);
const oldPem = pem, oldB64 = publicB64;   // the pair used above plays v1

const sessions = new Map([
  ['cs_real', { payment_status: 'paid', email: 'real@example.com' }],
  ['cs_unpaid', { payment_status: 'unpaid', email: 'unpaid@example.com' }],
]);
const lookups = { down: false, calls: 0 };
globalThis.fetch = async (url) => {
  lookups.calls++;
  if (lookups.down) return new Response(JSON.stringify({ error: { message: 'unavailable' } }), { status: 503 });
  const u = new URL(url);
  if (u.pathname.startsWith('/v1/checkout/sessions/')) {
    const id = decodeURIComponent(u.pathname.split('/').pop());
    const s = sessions.get(id);
    if (!s) return new Response(JSON.stringify({ error: { message: 'No such checkout.session' } }), { status: 404 });
    return new Response(JSON.stringify({ id, payment_intent: 'pi_' + id, payment_status: s.payment_status,
      customer_details: { email: s.email } }));
  }
  if (u.pathname === '/v1/charges') return new Response(JSON.stringify({ data: [{ refunded: false }] }));
  return new Response('{}', { status: 404 });
};

const rot = (more = {}) => ({ LICENSES: new FakeKV(), STRIPE_SECRET_KEY: 'test',
  LICENSE_PUBLIC_KEY: `${newB64},${oldB64}`, LICENSE_LEGACY_KEYS: oldB64, ...more });
const askRot = (key, e) => ask(req(key), e);

const newReal = await mintLicense(newPem, 'real@example.com', 'cs_real', 1700000000);
const oldReal = await mintLicense(oldPem, 'real@example.com', 'cs_real', 1700000000);
const oldForged = await mintLicense(oldPem, 'thief@example.com', 'cs_made_up', 1700000000);
const oldWrongEmail = await mintLicense(oldPem, 'thief@example.com', 'cs_real', 1700000000);
const oldUnpaid = await mintLicense(oldPem, 'unpaid@example.com', 'cs_unpaid', 1700000000);
const oldGift = await mintLicense(oldPem, 'friend@example.com', 'gift-friend', 1700000000);
const newGift = await mintLicense(newPem, 'friend@example.com', 'gift-friend2', 1700000000);
const stranger = await mintLicense(await pemOf(await crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify'])),
  'x@example.com', 'cs_real', 1700000000);

// Phase 1 (not strict): either key is good, a stranger's is not.
const e1 = rot();
assert.equal((await askRot(newReal, e1)).status, 'ok', 'new-key license');
assert.equal((await askRot(oldForged, e1)).status, 'ok', 'phase 1 does not judge old-key orders');
assert.equal((await askRot(stranger, e1)).status, 'invalid', 'a key we never shipped');
const rotLic = await check.readLicense(oldReal, [newB64, oldB64]);
assert.equal(rotLic.signedWith, oldB64, 'the verifying key is reported');
assert.ok(!Object.keys(rotLic).includes('signedWith'), 'and kept out of anything serialised');

// Phase 2 (strict): old-key licenses must name a real paid order bought with that email.
const e2 = rot({ LEGACY_KEY_STRICT: '1' });
assert.equal((await askRot(newReal, e2)).status, 'ok', 'new-key licenses are never second-guessed');
assert.equal((await askRot(newGift, e2)).status, 'ok', 'nor are new-key gifts');
assert.equal((await askRot(oldReal, e2)).status, 'ok', 'a real old-key purchase');
assert.deepEqual(await askRot(oldForged, e2), { http: 200, status: 'invalid', machines: 0 }, 'an order Stripe never saw');
assert.ok(![...e2.LICENSES.map.keys()].some((k) => k.startsWith('m:cs_made_up:')), 'a forged key leaves no machine record');
assert.equal((await askRot(oldWrongEmail, e2)).status, 'invalid', 'a real order, someone else\'s email');
assert.equal((await askRot(oldUnpaid, e2)).status, 'invalid', 'an order never paid');
assert.equal((await askRot(oldGift, e2)).status, 'invalid', 'an old-key gift nobody vouched for');
await e2.LICENSES.put('legacy-ok:gift-friend', '1');
assert.equal((await askRot(oldGift, e2)).status, 'ok', 'a vouched-for old-key gift');

// The verdict is kept, so the daily checks of one license cost one Stripe lookup.
const lookupsBefore = lookups.calls;
assert.equal((await askRot(oldForged, e2)).status, 'invalid');
assert.equal(lookups.calls, lookupsBefore, 'cached verdict, Stripe not asked');

// Stripe down: no verdict, the customer carries on, and nothing is cached.
const e3 = rot({ LEGACY_KEY_STRICT: '1' });
lookups.down = true;
assert.equal((await askRot(oldForged, e3)).status, 'ok', 'Stripe unreachable never cuts anyone off');
assert.ok(![...e3.LICENSES.map.keys()].some((k) => k.startsWith('legacy:')), 'no verdict cached');
lookups.down = false;
assert.equal((await askRot(oldForged, e3)).status, 'invalid', 'asked again once Stripe answers');

console.log('license-check: all passed');
