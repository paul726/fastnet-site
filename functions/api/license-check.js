// POST /api/license-check — the daily check FastNet Connect makes once a
// licensed computer is connected.
//
// The apps verify a license key by its signature, offline, and that stays the
// gate: this endpoint can only take a license away, never grant one. It answers
// whether the key is still good (not refunded, not withdrawn) and keeps count of
// the computers each license is used on.
//
// Request (JSON): { key, machine, platform, version }
//   key       the license key as pasted into the app
//   machine   SHA-256 (hex) the app derives from the computer's hardware id;
//             the id itself never leaves the computer
//   platform  "mac" | "windows"
//   version   app version, e.g. "1.0 (21)"
//
// Answer (200, JSON): { status, machines }
//   status    "ok" | "refunded" | "revoked" | "invalid"
//   machines  how many computers this license has been seen on
// Anything but a 200 with one of the three refusing statuses means "no answer",
// and the app carries on: a fault here must never cut off a paying customer.
//
// Stored in the LICENSES KV namespace, per license order and machine hash:
// platform, app version, first and last day seen, number of checks. No IP
// address, no email. A computer not seen for 400 days drops out of the count.
//
// Env: LICENSES (KV), STRIPE_SECRET_KEY. LICENSE_PUBLIC_KEY (base64, raw
// Ed25519) overrides the built-in key; the tests use it.

import { stripeGet } from './license.js';

// The public half of the signing key, as shipped in the apps.
const PUBLIC_KEY_B64 = 'ht+IgkW7v9VMq2XNXDUwuP8Ihw8/zKSIZcDkzEDHjBM=';
// Every key issued so far says 'fastnet-mac'; the Windows client also accepts
// 'fastnet-windows', so the check does too.
const PRODUCTS = new Set(['fastnet-mac', 'fastnet-windows']);

export const MAX_BYTES = 8 * 1024;
export const MACHINE_KEEP_DAYS = 400;
export const MACHINES_RECORDED_PER_ORDER = 50;
const REFUND_CACHE_OK_SECONDS = 20 * 3600;      // a refund is seen within a day
const REFUND_CACHE_REFUNDED_SECONDS = 30 * 86400;

const json = (status, body) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
});

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
const sha256 = async (s) => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)));

function b64urlDecode(s) {
  if (!/^[A-Za-z0-9_-]+$/.test(s)) return null;
  const b64 = s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (s.length % 4)) % 4);
  try { return Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)); } catch { return null; }
}

// The license inside a key whose signature is ours, or null.
export async function readLicense(rawKey, publicKeyB64 = PUBLIC_KEY_B64) {
  const parts = String(rawKey).replace(/\s+/g, '').split('.');
  if (parts.length !== 2) return null;
  const payload = b64urlDecode(parts[0]);
  const sig = b64urlDecode(parts[1]);
  if (!payload || !sig || sig.length !== 64) return null;
  const pub = await crypto.subtle.importKey(
    'raw', Uint8Array.from(atob(publicKeyB64), (c) => c.charCodeAt(0)), { name: 'Ed25519' }, false, ['verify']);
  if (!(await crypto.subtle.verify({ name: 'Ed25519' }, pub, sig, payload))) return null;
  let lic;
  try { lic = JSON.parse(new TextDecoder().decode(payload)); } catch { return null; }
  if (!lic || typeof lic !== 'object' || !PRODUCTS.has(lic.product)) return null;
  if (typeof lic.order !== 'string' || !/^[A-Za-z0-9_-]{1,120}$/.test(lic.order)) return null;
  if (typeof lic.exp === 'number' && Date.now() / 1000 >= lic.exp) return null;
  return lic;
}

async function isRevoked(env, lic) {
  const emailHash = await sha256(String(lic.email || '').trim().toLowerCase());
  if (await env.LICENSES.get('revoked:' + emailHash)) return true;
  return Boolean(await env.LICENSES.get('revoked-order:' + lic.order));
}

// Orders that came through Stripe Checkout carry the session id. The answer is
// kept for most of a day so the daily checks of one license cost one Stripe
// lookup. If Stripe cannot be asked, the license counts as not refunded and
// nothing is kept, so the next check asks again.
async function isRefunded(env, lic) {
  if (!lic.order.startsWith('cs_')) return false;   // a gift or hand-made license
  const cacheKey = 'refund:' + lic.order;
  const cached = await env.LICENSES.get(cacheKey);
  if (cached === '0' || cached === '1') return cached === '1';
  let refunded;
  try {
    const session = await stripeGet(env, 'checkout/sessions/' + encodeURIComponent(lic.order));
    const intentId = typeof session.payment_intent === 'string'
      ? session.payment_intent : session.payment_intent && session.payment_intent.id;
    if (!intentId) return false;
    const charges = await stripeGet(env, 'charges?limit=10&payment_intent=' + encodeURIComponent(intentId));
    refunded = charges.data.some((charge) => charge.refunded === true);
  } catch (e) {
    console.error('license-check: refund lookup failed:', e.message);
    return false;
  }
  await env.LICENSES.put(cacheKey, refunded ? '1' : '0', {
    expirationTtl: refunded ? REFUND_CACHE_REFUNDED_SECONDS : REFUND_CACHE_OK_SECONDS,
  });
  return refunded;
}

// Notes this computer against the license and returns how many computers the
// license has been seen on.
async function recordMachine(env, lic, machine, platform, version, now) {
  const prefix = 'm:' + lic.order + ':';
  const key = prefix + machine;
  const day = now.toISOString().slice(0, 10);
  let seen = null;
  try { seen = JSON.parse((await env.LICENSES.get(key)) || 'null'); } catch { seen = null; }
  // The list can lag behind a write by up to a minute, so this computer is
  // counted whether or not the list shows it yet.
  const listed = await env.LICENSES.list({ prefix });
  const others = listed.keys.filter((k) => k.name !== key).length;
  if (!seen && others >= MACHINES_RECORDED_PER_ORDER) return others;   // counted, not recorded
  const record = {
    first: (seen && seen.first) || day,
    last: day,
    platform,
    version,
    checks: ((seen && seen.checks) || 0) + 1,
  };
  await env.LICENSES.put(key, JSON.stringify(record), {
    expirationTtl: MACHINE_KEEP_DAYS * 86400,
    metadata: record,
  });
  return others + 1;
}

export async function onRequestPost({ request, env }) {
  if (!env.LICENSES) return json(503, { error: 'License checks are not set up on this server.' });

  if (Number(request.headers.get('content-length') || 0) > MAX_BYTES) return json(413, { error: 'Too large.' });
  const raw = await request.text();
  if (raw.length > MAX_BYTES) return json(413, { error: 'Too large.' });
  let body;
  try { body = JSON.parse(raw); } catch { return json(400, { error: 'The request could not be read.' }); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return json(400, { error: 'The request could not be read.' });

  const { key, machine, platform, version } = body;
  if (typeof key !== 'string' || !key || key.length > 4000
      || typeof machine !== 'string' || !/^[0-9a-f]{64}$/.test(machine)
      || (platform !== 'mac' && platform !== 'windows')
      || typeof version !== 'string' || version.length > 40 || !/^[\w .()+-]*$/.test(version)) {
    return json(400, { error: 'A field is missing or not in the expected form.' });
  }

  // Nothing is looked up or stored for a key we did not sign.
  const lic = await readLicense(key, env.LICENSE_PUBLIC_KEY || PUBLIC_KEY_B64);
  if (!lic) return json(200, { status: 'invalid', machines: 0 });

  const machines = await recordMachine(env, lic, machine, platform, version, new Date());
  if (await isRevoked(env, lic)) return json(200, { status: 'revoked', machines });
  if (await isRefunded(env, lic)) return json(200, { status: 'refunded', machines });
  return json(200, { status: 'ok', machines });
}

export function onRequest({ request }) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { allow: 'POST' } });
  return json(405, { error: 'Send license checks with POST.' });
}
