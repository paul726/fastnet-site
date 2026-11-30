// POST /api/report — a diagnostic report that a user chose to send from the
// Diagnose window of FastNet Connect ("Send Report").
//
// What is kept is what the user saw before pressing Send: the report text,
// plus the optional note and reply address they typed. Nothing else: no IP
// address, no cookies, no account. Reports live in the REPORTS KV namespace
// for 90 days. Nothing on the public site can read them back: the developer
// reads them through the Cloudflare account (tools/reports.sh).
//
// There is no sign-in, so abuse is bounded instead: one report is at most
// 64 KB and at most 300 are accepted per day.

export const MAX_BYTES = 64 * 1024;
export const KEEP_DAYS = 90;
export const DAILY_CAP = 300;

const json = (status, body) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' },
});

// Text fields: a string, trimmed, no longer than `max`. Anything else is a bad request.
function text(value, max, { required = false } = {}) {
  if (value === undefined || value === null || value === '') return required ? null : '';
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (trimmed.length > max || (required && !trimmed)) return null;
  return trimmed;
}

function newId() {
  const alphabet = 'ABCDEFGHJKMNPQRSTVWXYZ23456789'; // no look-alikes: read out over email
  const bytes = crypto.getRandomValues(new Uint8Array(8));
  return [...bytes].map((b) => alphabet[b % alphabet.length]).join('');
}

export async function onRequestPost({ request, env }) {
  if (!env.REPORTS) return json(503, { error: 'Reports are not set up on this server.' });

  if (Number(request.headers.get('content-length') || 0) > MAX_BYTES) {
    return json(413, { error: 'The report is too large.' });
  }
  const raw = await request.text();
  if (new TextEncoder().encode(raw).length > MAX_BYTES) return json(413, { error: 'The report is too large.' });

  let body;
  try { body = JSON.parse(raw); } catch { return json(400, { error: 'The report could not be read.' }); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return json(400, { error: 'The report could not be read.' });

  const app = text(body.app, 40, { required: true });
  const version = text(body.version, 40, { required: true });
  const os = text(body.os, 80);
  const report = text(body.report, 60000, { required: true });
  const note = text(body.note, 2000);
  const contact = text(body.contact, 200);
  if ([app, version, os, report, note, contact].includes(null)) {
    return json(400, { error: 'The report is missing a field or a field is too long.' });
  }

  const now = new Date();
  const day = now.toISOString().slice(0, 10);
  const countKey = `count:${day}`;
  const count = Number((await env.REPORTS.get(countKey)) || 0);
  if (count >= DAILY_CAP) return json(429, { error: 'Too many reports today. Please email support instead.' });
  await env.REPORTS.put(countKey, String(count + 1), { expirationTtl: 3 * 86400 });

  const id = newId();
  const at = now.toISOString();
  await env.REPORTS.put(`r:${at}:${id}`, JSON.stringify({ id, at, app, version, os, note, contact, report }), {
    expirationTtl: KEEP_DAYS * 86400,
    metadata: { id, at, app, version, os, note: note.slice(0, 120), contact: Boolean(contact) },
  });
  return json(200, { ok: true, id });
}

export function onRequest({ request }) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { allow: 'POST' } });
  return json(405, { error: 'Send reports with POST.' });
}
