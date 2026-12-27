#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Website Uptime Monitoring Platform — Uninstall Script
set -euo pipefail
PRODUCT_ID="J1K-MS-WUM-002"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
./stop.sh 2>/dev/null || true
rm -rf "$DATA_DIR"
echo "Website Uptime Monitoring Platform uninstalled."
# Copyright © Devin B. Royal. All Rights Reserved.
