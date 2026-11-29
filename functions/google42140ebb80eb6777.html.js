// Google Search Console checks this file at its exact .html URL and does not
// accept the clean-URL redirect Pages would otherwise send, so serve it here.
const BODY = "google-site-verification: google42140ebb80eb6777.html";
export const onRequest = () =>
  new Response(BODY, { headers: { 'Content-Type': 'text/html; charset=utf-8' } });
