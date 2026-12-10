#!/usr/bin/env bash
# Launcher that sets the Playwright lib path and runs the full detail harvest.
set -euo pipefail
cd "$(dirname "$0")"
DRIVERDIR="$(.venv/bin/python -c 'import playwright,os;print(os.path.dirname(playwright.__file__))')/driver"
export LD_LIBRARY_PATH="$DRIVERDIR:${LD_LIBRARY_PATH:-}"
exec .venv/bin/python -m app.harvester.run_detail \
  --out data/harvest/ft_detail.jsonl \
  --expected 1171 --delay 0.1 --step-wait 1700
