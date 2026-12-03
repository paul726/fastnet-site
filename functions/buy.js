// /buy: an in-app purchase (client_reference_id=app_…) goes to /app-buy first,
// which adds the partner the buyer arrived through and continues at /buy/go.
// Everything else goes to the Stripe Payment Link with its query intact.
//
// utm_medium used to be what told the second visit from the first, and
// /app-buy came back here with it. A browser that removes tracking parameters
// from links took it off, so the visit looked like the first one again and the
// buyer went round between here and /app-buy without ever reaching checkout
// (2026-12-02: one buyer, 2,002 requests in 19 minutes). The second step now
// has its own address. utm_medium is still honoured for copies of the old
// /app-buy page that a browser may have kept.
import { STRIPE_LINK } from './_lib/checkout.js';

export function onRequest({ request }) {
  const url = new URL(request.url);
  const ref = url.searchParams.get('client_reference_id') || '';
  const fromApp = /^app_/.test(ref) && !url.searchParams.has('utm_medium');
  const target = fromApp
    ? new URL('/app-buy' + url.search, url.origin).toString()
    : STRIPE_LINK + url.search;
  return Response.redirect(target, 307);
}
