#!/usr/bin/env bash
# Asks for the seller's legal name and street address and keeps them in the server's env file only, then restarts the site.
# Dvir runs it himself on the server and types both:  ssh -t <server> sudo bash /opt/letters/repo/letters/deploy/seller.sh
# It writes nothing to a log. A copy of the old env file stays next to it. If the site does not come back, the old file is put back.
set -euo pipefail
ENV=${LETTERS_ENV:-/opt/letters/letters.env}
HEALTH=${LETTERS_HEALTH:-http://127.0.0.1:8096/health}
ask() { # question
  local said
  while true; do
    read -r -p "$1: " said
    [[ "$said" =~ ^[A-Za-z0-9][A-Za-z0-9\ ,./-]{4,150}$ ]] && { printf '%s' "$said"; return; }
    echo "English letters, digits, spaces and , . / - only (5 to 150)." >&2
  done
}
[ -f "$ENV" ] || { echo "No env file at $ENV" >&2; exit 1; }
name=$(ask "Full legal name, in English")
address=$(ask "Full address in one line, in English: street and number, city, postal code, country")
printf '\n%s\n%s\n\n' "$name" "$address"
read -r -p "Show exactly this to customers in California? (yes/no): " ok
[ "$ok" = yes ] || { echo "Nothing changed."; exit 0; }
start() {
  local sha
  sha=$(docker inspect -f '{{.Config.Image}}' letters-app-1); sha=${sha#letters:}
  (cd /opt/letters && LETTERS_SHA=$sha docker compose -p letters -f repo/letters/deploy/compose.yml up -d app >/dev/null 2>&1) || true
  for _ in $(seq 20); do curl -fsS -m 3 "$HEALTH" 2>/dev/null | grep -q "$1" && return 0; sleep 2; done
  return 1
}
umask 077
cp -p "$ENV" "$ENV.before-seller"
new=$(mktemp "$ENV.XXXXXX")
{ grep -v '^LETTERS_SELLER_' "$ENV" || true; printf 'LETTERS_SELLER_NAME=%s\nLETTERS_SELLER_ADDRESS=%s\n' "$name" "$address"; } > "$new"
chown --reference="$ENV" "$new"; chmod --reference="$ENV" "$new"; mv "$new" "$ENV"
if start '"seller_details": "set"'; then echo "Done: the site is up with the new details."; else
  cp -p "$ENV.before-seller" "$ENV"; start '"ok": true' && echo "It did not work. The old settings are back and the site is up." >&2 || echo "The site did not come back. Tell DOM now." >&2
  exit 1
fi
