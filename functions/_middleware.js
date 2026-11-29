// www.getfastnet.com → getfastnet.com, same as Vercel did (308, path and query kept).
export function onRequest({ request, next }) {
  const url = new URL(request.url);
  if (url.hostname === 'www.getfastnet.com') {
    url.hostname = 'getfastnet.com';
    return Response.redirect(url.toString(), 308);
  }
  return next();
}
