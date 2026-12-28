#!/usr/bin/env bash
set -euo pipefail
echo "Testing outbound TCP Port 25 to gmail-smtp-in.l.google.com..."
if nc -vz -w 5 gmail-smtp-in.l.google.com 25; then
  echo "OPEN: Outbound Port 25 is reachable."
else
  echo "BLOCKED/FILTERED: Check provider Port 25 & KYC rules: https://servercostindex.online/en/tools/port-25-kyc-checker/"
fi
