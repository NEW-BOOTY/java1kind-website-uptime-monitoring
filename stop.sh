#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# Website Uptime Monitoring Platform — Stop Script
PRODUCT_ID="J1K-MS-WUM-002"
DATA_DIR="${HOME}/.java1kind/${PRODUCT_ID}"
if [ -f "$DATA_DIR/app.pid" ]; then
    kill "$(cat "$DATA_DIR/app.pid")" 2>/dev/null || true
    rm -f "$DATA_DIR/app.pid"
    echo "Website Uptime Monitoring Platform stopped."
else
    echo "No running instance found."
fi
# Copyright © Devin B. Royal. All Rights Reserved.
