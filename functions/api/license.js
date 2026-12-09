// Cloudflare Pages Function: GET /api/license?session_id=cs_…
// Port of api/license.js (the Vercel version) to the Workers runtime: Stripe is
// called over its REST API with fetch, and the Ed25519 signature uses WebCrypto.
// Ed25519 is deterministic, so a given session yields the same key on both
// hosts, byte for byte.
//
// Retrieves the Checkout Session, confirms it's paid, mints an Ed25519-signed
// license bound to the buyer's email, and returns an HTML page that shows the
// key. Stateless + idempotent (iat = session.created). A fully refunded order
// gets no key.
//
// Env (Pages secrets): STRIPE_SECRET_KEY, LICENSE_SIGNING_KEY (Ed25519 private
// key, PKCS#8 PEM).

import { page } from '../_lib/license-page.js';

const STRIPE_API_VERSION = '2025-02-24.acacia'; // what stripe@17.7 sent by default

// Same expiry as the Vercel version: effectively unlimited.
const LICENSE_EXP = 4102444800; // 2100-01-01T00:00:00Z, unix seconds

const b64url = (bytes) => {
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
};

async function importSigningKey(pem) {
  const body = String(pem)
    .replace(/\\n/g, '\n')
    .replace(/-----(BEGIN|END) PRIVATE KEY-----/g, '')
    .replace(/\s+/g, '');
  const der = Uint8Array.from(atob(body), (c) => c.charCodeAt(0));
  return crypto.subtle.importKey('pkcs8', der, { name: 'Ed25519' }, false, ['sign']);
}

export async function mintLicense(signingKeyPem, email, order, iat) {
  const payload = new TextEncoder().encode(
    JSON.stringify({ email, order, iat, product: 'fastnet-mac', exp: LICENSE_EXP }));
  const key = await importSigningKey(signingKeyPem);
  const sig = new Uint8Array(await crypto.subtle.sign({ name: 'Ed25519' }, key, payload));
  return b64url(payload) + '.' + b64url(sig);
}

export async function stripeGet(env, path) {
  const res = await fetch('https://api.stripe.com/v1/' + path, {
    headers: {
      Authorization: 'Bearer ' + env.STRIPE_SECRET_KEY,
      'Stripe-Version': STRIPE_API_VERSION,
    },
  });
  const body = await res.json();
  if (!res.ok) {
    const err = new Error((body.error && body.error.message) || 'Stripe HTTP ' + res.status);
    err.status = res.status;   // license-check tells "no such order" (404) from "Stripe is down"
    throw err;
  }
  return body;
}

// A Checkout Session stays "paid" after a refund, so the refund has to be read
// from the charge. If the lookup itself fails, the key is still shown: a Stripe
// hiccup must not lock out a buyer.
async function wasRefunded(env, session) {
  const intentId = typeof session.payment_intent === 'string'
    ? session.payment_intent
    : session.payment_intent && session.payment_intent.id;
  if (!intentId) return false;
  try {
    const charges = await stripeGet(env,
      'charges?limit=10&payment_intent=' + encodeURIComponent(intentId));
    return charges.data.some((charge) => charge.refunded === true);
  } catch (e) {
    console.error('refund lookup failed:', e.message);
    return false;
  }
}

const text = (status, body) =>
  new Response(body, { status, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });

export async function onRequestGet({ request, env }) {
  const sessionId = new URL(request.url).searchParams.get('session_id');
  if (!sessionId) return text(400, 'Missing session_id');
  try {
    const session = await stripeGet(env, 'checkout/sessions/' + encodeURIComponent(sessionId));
    if (session.payment_status !== 'paid') return text(402, 'Payment not completed for this session.');
    if (await wasRefunded(env, session)) {
      return text(410, 'This order was refunded, so its license key is no longer available.');
    }
    const email = (session.customer_details && session.customer_details.email) || '';
    const license = await mintLicense(env.LICENSE_SIGNING_KEY, email, session.id, session.created);
    return new Response(page(email, license), {
      status: 200,
      headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' },
    });
  } catch (e) {
    return text(500, 'License error: ' + e.message);
  }
}
