// /buy/go: where /app-buy continues to. Always on to the Stripe Payment Link,
// whatever the query holds, so nothing removed from the link on the way can
// send the buyer back (see ../buy.js). Not counted as a second checkout visit:
// the statistics count /buy alone.
import { STRIPE_LINK } from '../_lib/checkout.js';

export function onRequest({ request }) {
  return Response.redirect(STRIPE_LINK + new URL(request.url).search, 307);
}
