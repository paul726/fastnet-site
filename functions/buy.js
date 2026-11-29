// /buy — same rules as the vercel.json redirects:
// an in-app purchase (client_reference_id=app_…, no utm_medium) goes to /app-buy
// with its query intact; everything else goes to the Stripe Payment Link.
const STRIPE_LINK = 'https://buy.stripe.com/00wcN6b2z3Cj2xgdTL6EU00';

export function onRequest({ request }) {
  const url = new URL(request.url);
  const ref = url.searchParams.get('client_reference_id') || '';
  const fromApp = /^app_/.test(ref) && !url.searchParams.has('utm_medium');
  const target = fromApp
    ? new URL('/app-buy' + url.search, url.origin).toString()
    : STRIPE_LINK + url.search;
  return Response.redirect(target, 307);
}
