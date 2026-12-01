// POST /api/e — a page view or a button click, sent by ref.js.
// See functions/_lib/stats.js for what is kept. Always answers 204 with no
// body, whether or not anything was recorded.
import { record, label } from '../_lib/stats.js';

const MAX_BYTES = 1024;
const done = () => new Response(null, { status: 204, headers: { 'cache-control': 'no-store' } });

export async function onRequestPost({ request, env, waitUntil }) {
  // Only our own pages report here.
  const origin = request.headers.get('origin');
  if (origin && origin !== new URL(request.url).origin) return done();
  if (Number(request.headers.get('content-length') || 0) > MAX_BYTES) return done();

  let body;
  try {
    const raw = await request.text();
    if (raw.length > MAX_BYTES) return done();
    body = JSON.parse(raw);
  } catch { return done(); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return done();
  if (body.k !== 'view' && body.k !== 'click') return done();
  if (body.k === 'click' && !label(body.t, 60)) return done();

  const work = record(env, request, {
    kind: body.k,
    path: body.p,
    target: body.k === 'click' ? body.t : '',
    source: body.s,
    landing: body.l,
    touchMac: body.m === 1,
  });
  if (waitUntil) waitUntil(work); else await work;
  return done();
}
