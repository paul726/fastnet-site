#!/bin/bash
# Reads the diagnostic reports users sent with "Send Report" (functions/api/report.js).
# They sit in the Cloudflare KV namespace fastnet-reports and can only be read
# through the Cloudflare account, which is what wrangler is signed in to: there
# is no page or endpoint on the site that shows them, so no viewing password.
#
#   tools/reports.sh                 list, newest first
#   tools/reports.sh TXMGXRNN        print one report (by its 8-character reference)
#   tools/reports.sh delete TXMGXRNN remove one (they expire by themselves after 90 days)
set -euo pipefail
NAMESPACE=54e8235b7cc545158fad513726325c59
kv() { npx -y wrangler@4 kv key "$@" --namespace-id "$NAMESPACE" --remote; }

keys() { kv list --prefix r: 2>/dev/null; }

key_for() {
  keys | python3 -c '
import json, sys
ref = sys.argv[1].upper()
for k in json.load(sys.stdin):
    if k["name"].endswith(":" + ref):
        print(k["name"]); break
' "$1"
}

case "${1:-}" in
  "")
    keys | python3 -c '
import json, sys
rows = sorted(json.load(sys.stdin), key=lambda k: k["name"], reverse=True)
if not rows:
    print("No reports."); sys.exit()
for k in rows:
    m = k.get("metadata") or {}
    print("{}  {}  {} {}  {}{}".format(
        m.get("at", "")[:16].replace("T", " "), m.get("id", "?"), m.get("app", ""), m.get("version", ""),
        "reply address given  " if m.get("contact") else "", m.get("note", "")))
print("\n{} report(s). Print one with: tools/reports.sh <reference>".format(len(rows)))
'
    ;;
  delete)
    key=$(key_for "${2:?usage: tools/reports.sh delete <reference>}")
    [ -n "$key" ] || { echo "No report with reference $2."; exit 1; }
    kv delete "$key" >/dev/null
    echo "Deleted $2."
    ;;
  *)
    key=$(key_for "$1")
    [ -n "$key" ] || { echo "No report with reference $1."; exit 1; }
    kv get "$key" 2>/dev/null | python3 -c '
import json, sys
r = json.load(sys.stdin)
print("Reference: {}\nSent:      {}\nApp:       {} {}\nSystem:    {}\nReply to:  {}\nNote:      {}\n".format(
    r["id"], r["at"], r["app"], r["version"], r.get("os") or "-", r.get("contact") or "-", r.get("note") or "-"))
print(r["report"])
'
    ;;
esac
