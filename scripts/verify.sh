#!/usr/bin/env bash
set -euo pipefail

tuist generate --no-open
xcodebuild build -scheme WiFiGuard -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardTests -destination 'platform=macOS'
xcodebuild test -scheme WiFiGuard -only-testing:WiFiGuardUITests -destination 'platform=macOS'

for forbidden in 'import Network' 'NWConnection' 'NWBrowser' 'import CoreWLAN' 'CWWiFiClient' 'NWPathMonitor' 'Process('; do
  if rg -n --glob '*.swift' --fixed-strings "$forbidden" WiFiGuard; then
    echo "Forbidden first-launch capability: $forbidden" >&2
    exit 1
  fi
done
