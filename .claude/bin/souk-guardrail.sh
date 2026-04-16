#!/usr/bin/env bash
# Souk guardrail - PreToolUse hook for the Bash tool.
#
# Reads the Claude Code hook payload (JSON) from stdin, extracts
# tool_input.command, and blocks patterns that violate the Souk M13 rules:
#   - Docker / docker-compose (local dev is SQLite, no containers)
#   - Payment / checkout integrations (out of scope)
#   - Hardcoded secrets / API keys
#   - Destructive repo-wide operations
#
# Exit 0 = allow. Exit 2 = block with feedback to Claude.

set -u

payload=$(cat || true)

# Best-effort extract of the command string without requiring jq.
cmd=$(
  printf '%s' "$payload" \
    | python -c 'import json,sys
try:
    d = json.load(sys.stdin)
    print(d.get("tool_input", {}).get("command", ""))
except Exception:
    pass' 2>/dev/null
) || cmd=""

# Fallback: scan the whole payload if extraction failed.
[ -z "$cmd" ] && cmd="$payload"

block() {
  printf 'Souk guardrail blocked: %s\n' "$1" >&2
  printf 'Reason: M13 forbids Docker, payments/checkout, hardcoded secrets, and destructive repo-wide ops. Ask the user before overriding.\n' >&2
  exit 2
}

# Docker / docker-compose
if printf '%s' "$cmd" | grep -qiE '(^|[^a-z_-])docker([- ](compose|run|build|exec|ps|stop|kill|rm|rmi|pull|push|network|volume)\b|[[:space:]]+[a-z])'; then
  block "Docker command detected."
fi

# Hardcoded Stripe / payment keys
if printf '%s' "$cmd" | grep -qE '(sk|pk|rk)_live_[A-Za-z0-9]{10,}|sk_test_[A-Za-z0-9]{20,}'; then
  block "Hardcoded Stripe key detected."
fi

# Payment / checkout integration strings
if printf '%s' "$cmd" | grep -qiE '\b(stripe|paypal|braintree|adyen|razorpay)\b.*(charge|checkout|payment_intent|subscription|token|webhook)|checkout\.stripe\.com'; then
  block "Payment / checkout integration detected (out of scope for M13)."
fi

# Generic hardcoded secrets / credentials
if printf '%s' "$cmd" | grep -qE -- '-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|ghs_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}'; then
  block "Possible hardcoded credential detected."
fi

# Destructive filesystem operations
if printf '%s' "$cmd" | grep -qE '(^|[^A-Za-z_])rm[[:space:]]+-[rRf]{1,3}[[:space:]]+(/|~|\$HOME|\*|\.)([[:space:]]|$)'; then
  block "Destructive rm -rf on root/home/cwd detected."
fi

# Destructive git operations
if printf '%s' "$cmd" | grep -qE 'git[[:space:]]+push[[:space:]]+[^|;&]*(--force\b|-f\b)'; then
  block "git push --force detected - confirm with user before overwriting history."
fi

if printf '%s' "$cmd" | grep -qE 'git[[:space:]]+reset[[:space:]]+--hard|git[[:space:]]+clean[[:space:]]+-[fd]+|git[[:space:]]+branch[[:space:]]+-D\b|git[[:space:]]+checkout[[:space:]]+--\s*\.'; then
  block "Destructive git reset/clean/branch -D detected."
fi

# Bypassing hooks or signing
if printf '%s' "$cmd" | grep -qE '(--no-verify|--no-gpg-sign|-c[[:space:]]+commit\.gpgsign=false)'; then
  block "Bypassing git hooks or signing is not allowed."
fi

exit 0
