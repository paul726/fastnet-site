// www.getfastnet.com → getfastnet.com, same as Vercel did (308, path and query kept).
// Also counts installer downloads and visits to /buy (functions/_lib/stats.js).
import { record, serverEvent } from './_lib/stats.js';

export function onRequest({ request, env, next, waitUntil }) {
  const url = new URL(request.url);
  if (url.hostname === 'www.getfastnet.com') {
    url.hostname = 'getfastnet.com';
    return Response.redirect(url.toString(), 308);
  }
  const event = serverEvent(request);
  if (event && waitUntil) waitUntil(record(env, request, event));
  return next();
}
