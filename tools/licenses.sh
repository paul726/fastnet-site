#!/bin/bash
# The license checks (functions/api/license-check.js): how many computers each
# license is used on, and withdrawing a license by hand. Reads and writes the
# Cloudflare KV namespace fastnet-licenses through the Cloudflare account that
# wrangler is signed in to; nothing on the site shows this.
#
#   tools/licenses.sh                      one line per license order: computers, platforms, last seen
#   tools/licenses.sh <order>              the computers of one order
#   tools/licenses.sh revoke-email <email> withdraw every license issued to that address
#   tools/licenses.sh revoke-order <order> withdraw one license
#   tools/licenses.sh restore-email <email> | restore-order <order>
#   tools/licenses.sh revoke-hash <sha256>  the same as revoke-email, given the SHA-256 of the lower-cased address
#
# An order is what the license was issued for: a Stripe Checkout session id
# (cs_live_…) or the name given to a hand-made license. A withdrawal takes
# effect at each computer's next daily check. Refunds need nothing here: the
# check reads them from Stripe.
set -euo pipefail
NAMESPACE="${FASTNET_LICENSES_NAMESPACE:-178f85602d244413a1b24118ce040cd9}"
if [ "$NAMESPACE" = "SET_AT_SETUP" ]; then
  echo "The fastnet-licenses namespace id is not filled in yet (see the top of this script)." >&2
  exit 1
fi
kv() { npx -y wrangler@4 kv key "$@" --namespace-id "$NAMESPACE" --remote; }
email_hash() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]' | shasum -a 256 | cut -d' ' -f1; }
today() { date -u +%Y-%m-%d; }

case "${1:-}" in
  "")
    kv list --prefix m: 2>/dev/null | python3 -c '
import json, sys
orders = {}
for k in json.load(sys.stdin):
    _, order, machine = k["name"].split(":", 2)
    orders.setdefault(order, []).append(k.get("metadata") or {})
if not orders:
    print("No license has checked in yet."); sys.exit()
rows = sorted(orders.items(), key=lambda kv: max(m.get("last", "") for m in kv[1]), reverse=True)
for order, machines in rows:
    platforms = sorted({m.get("platform", "?") for m in machines})
    print("{:>3} computer(s)  {:<14} last seen {}  {}".format(
        len(machines), "+".join(platforms), max(m.get("last", "?") for m in machines), order))
print("\n{} license(s), {} computer(s).".format(len(rows), sum(len(m) for _, m in rows)))
'
    ;;
  revoke-email)  kv put "revoked:$(email_hash "$2")" "$(today)" >/dev/null && echo "Withdrawn. Takes effect at the next daily check." ;;
  revoke-hash)   [[ "$2" =~ ^[0-9a-f]{64}$ ]] || { echo "not a SHA-256" >&2; exit 1; }
                 kv put "revoked:$2" "$(today)" >/dev/null && echo "Withdrawn. Takes effect at the next daily check." ;;
  restore-email) kv delete "revoked:$(email_hash "$2")" >/dev/null && echo "Restored." ;;
  revoke-order)  kv put "revoked-order:$2" "$(today)" >/dev/null && echo "Withdrawn. Takes effect at the next daily check." ;;
  restore-order) kv delete "revoked-order:$2" >/dev/null && echo "Restored." ;;
  *)
    kv list --prefix "m:$1:" 2>/dev/null | python3 -c '
import json, sys
rows = json.load(sys.stdin)
if not rows:
    print("No computer has checked in for that order."); sys.exit()
for k in rows:
    m = k.get("metadata") or {}
    print("{}…  {:<8} {:<10} first {}  last {}  checks {}".format(
        k["name"].rsplit(":", 1)[1][:12], m.get("platform", "?"), m.get("version", "?"),
        m.get("first", "?"), m.get("last", "?"), m.get("checks", "?")))
'
    ;;
esac
