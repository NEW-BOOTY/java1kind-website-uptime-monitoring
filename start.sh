#!/usr/bin/env bash
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# Website Uptime Monitoring Platform — Start Script
set -euo pipefail
PRODUCT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PRODUCT_ID="$(cat "$PRODUCT_DIR/PRODUCT-ID" 2>/dev/null || echo 'J1K-MS-WUM-002')"
DATA_DIR="${DATA_DIR:-${HOME}/.java1kind/${PRODUCT_ID}}"
PORT="${PORT:-5102}"
export PORT
mkdir -p "$DATA_DIR"
export FLASK_APP="$PRODUCT_DIR/src/app.py"
export DATA_DIR
"$DATA_DIR/venv/bin/python" "$PRODUCT_DIR/src/app.py" &
echo $! > "$DATA_DIR/app.pid"
echo "Website Uptime Monitoring Platform started on http://localhost:$PORT (PID: $(cat $DATA_DIR/app.pid))"
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
