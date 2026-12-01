#!/bin/bash
# Reads the visit counts of getfastnet.com (functions/_lib/stats.js). They sit
# in the Cloudflare D1 database fastnet-stats and are read through the
# Cloudflare account that wrangler is signed in to: nothing on the site shows them.
#
#   tools/stats.sh            the last 14 days
#   tools/stats.sh 30         the last 30 days
#   tools/stats.sh today      today only
#   tools/stats.sh --local …  the database a local run wrote:
#                             npx wrangler pages dev dist --d1 STATS=fastnet-stats
#
# Days are days in this computer's time zone. "People" are counted per day: the
# same person on two days counts twice.
set -euo pipefail
cd "$(dirname "$0")/.."

WHERE=(--remote)
if [ "${1:-}" = "--local" ]; then WHERE=(--local); shift; fi
DAYS="${1:-14}"
[ "$DAYS" = "today" ] && DAYS=1
case "$DAYS" in ''|*[!0-9]*) echo "usage: tools/stats.sh [--local] [days|today]" >&2; exit 2;; esac

exec python3 -I tools/stats.py "$DAYS" "${WHERE[@]}"
