#!/usr/bin/env bash
#
# scan-secrets.sh — Run gitleaks + trufflehog against the full git history.
#
# Usage:
#   bash scripts/scan-secrets.sh
#
# Output:
#   gitleaks-report.json
#   trufflehog-report.json
#
# Both reports are gitignored. Review findings before making the repo public.

set -e

echo "=== gitleaks (full history) ==="
if command -v gitleaks >/dev/null 2>&1; then
  gitleaks detect --source . --log-opts="--all" --report-path=gitleaks-report.json || true
  echo "  -> gitleaks-report.json"
else
  echo "  SKIP: gitleaks not installed. See https://github.com/gitleaks/gitleaks"
fi

echo ""
echo "=== trufflehog (only verified) ==="
if command -v trufflehog >/dev/null 2>&1; then
  trufflehog git file://. --only-verified --json > trufflehog-report.json || true
  echo "  -> trufflehog-report.json"
else
  echo "  SKIP: trufflehog not installed. See https://github.com/trufflesecurity/trufflehog"
fi

echo ""
echo "Done. Review the reports above."
