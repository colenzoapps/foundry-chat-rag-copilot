#!/usr/bin/env bash
# Fail if anything private is tracked by git. Run before every push.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0

problem() { echo "BLOCKED: $1" >&2; fail=1; }

tracked="$(git ls-files --cached)"

grep -E '(^|/)\.env$' <<<"$tracked" && problem ".env file is tracked"
grep -E '^private/' <<<"$tracked" && problem "files under private/ are tracked"
grep -E '(^|/)\.vector_store$' <<<"$tracked" && problem ".vector_store is tracked"

# Real Azure resource hostnames (placeholders like <your-resource> and 'example' are fine)
if git grep -I -n -E 'https://[A-Za-z0-9-]+\.services\.ai\.azure\.com' -- . \
    | grep -v -E '<your-resource>|https://example\.' ; then
  problem "a real Azure endpoint hostname appears in tracked files"
fi

# The local endpoint's resource name, if a backend/.env exists
if [[ -f backend/.env ]]; then
  resource="$(sed -n -E 's#^AZURE_OPENAI_ENDPOINT=.*https://([^.]+)\..*#\1#p' backend/.env)"
  if [[ -n "$resource" ]] && git grep -I -n -F "$resource" -- . ; then
    problem "your Azure resource name ($resource) appears in tracked files"
  fi
fi

# Personal email addresses
if git grep -I -n -i -E '[A-Za-z0-9._%+-]+@(gmail|googlemail|hotmail|outlook|yahoo)\.' -- . ; then
  problem "a personal email address appears in tracked files"
fi

if [[ $fail -eq 0 ]]; then echo "OK: nothing private is tracked."; fi
exit $fail
