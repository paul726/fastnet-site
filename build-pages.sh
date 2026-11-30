#!/bin/sh
# Builds dist/ for Cloudflare Pages: every tracked file except the Vercel-only
# and source bits. Pages Functions come from ./functions at deploy time.
#   ./build-pages.sh && npx wrangler pages deploy dist --project-name fastnet-site
set -e
cd "$(dirname "$0")"
rm -rf dist && mkdir dist
git ls-files | grep -vE '^(api/|functions/|tests/|tools/|vercel\.json$|package(-lock)?\.json$|build-pages\.sh$|\.gitignore$)' |
  while IFS= read -r f; do mkdir -p "dist/$(dirname "$f")"; cp -p "$f" "dist/$f"; done
cp _redirects _headers dist/ 2>/dev/null || true
echo "dist: $(find dist -type f | wc -l | tr -d ' ') files, $(du -sh dist | cut -f1)"
