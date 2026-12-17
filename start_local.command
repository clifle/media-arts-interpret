#!/bin/bash
# ---------------------------------------------------------------------------
# Media Arts · Interpretation Platform — local launcher (OpenAI hosted API)
#
# Double-click this file (or run it in Terminal). It starts the platform at
# http://127.0.0.1:8768 with live OpenAI critical readings, the same way as the
# narratives launcher. Keep the Terminal window open while you use it.
#
# Your OpenAI key: the script reads it from (in order)
#   1) the OPENAI_API_KEY environment variable, or
#   2) a file next to this script named  openai.key  (just paste the key in it), or
#   3) it will prompt you once and save it to openai.key (git-ignored).
# ---------------------------------------------------------------------------
set -e
cd "$(dirname "$0")"

echo "== Media Arts · Interpretation Platform =="

# --- locate a usable Python (3.11-3.13 preferred; avoid 3.14 build issues) ---
PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "No python3 found. Install Python from https://www.python.org/downloads/macos/ and try again."
  read -r -p "Press Enter to close."; exit 1
fi
echo "Using: $($PY --version)"

# --- one-time virtualenv + deps ---
cd backend
if [ ! -d ".venv" ]; then
  echo "First run: creating environment (this takes a minute)…"
  "$PY" -m venv .venv
  ./.venv/bin/pip install --quiet --upgrade pip
  ./.venv/bin/pip install --quiet -e ".[ai]" || {
    echo "Dependency install failed (likely a very new Python). Install Python 3.12 from python.org and re-run."
    read -r -p "Press Enter to close."; exit 1
  }
fi
cd ..

# --- OpenAI key ---
if [ -z "$OPENAI_API_KEY" ] && [ -f openai.key ]; then
  OPENAI_API_KEY="$(tr -d '\r\n' < openai.key)"
fi
if [ -z "$OPENAI_API_KEY" ]; then
  echo
  read -r -p "Paste your OpenAI API key (sk-...): " OPENAI_API_KEY
  echo "$OPENAI_API_KEY" > openai.key
  echo "Saved to openai.key (git-ignored). It will be reused next time."
fi
export OPENAI_API_KEY
export AI_PROVIDER=openai
export LENS_MODEL="${LENS_MODEL:-gpt-4.1-mini}"
export EMBEDDING_MODEL="${EMBEDDING_MODEL:-text-embedding-3-small}"

echo
echo "API key loaded. Model: $LENS_MODEL"

# --- generate the real critical readings with OpenAI, then bake the site ---
# This writes the readings into frontend/public/catalogue.json. Results are
# cached (data/deploy/reading_cache.json) so re-runs are fast and cheap.
echo "Generating critical readings with OpenAI (first run takes a few minutes; cached after)…"
( cd backend && ./.venv/bin/python -m app.platform.export_static --out ../frontend/public/catalogue.json )

# --- build the interface and serve it ---
if command -v npm >/dev/null 2>&1; then
  echo "Building the interface…"
  ( cd frontend && npm install --silent && VITE_BASE=/ npm run build --silent )
  SERVE_DIR="frontend/dist"
else
  # No Node: serve the committed prebuilt app, but refresh its data with the
  # readings we just generated so you see the real OpenAI readings.
  echo "Node/npm not found — serving the prebuilt app (install Node from https://nodejs.org to rebuild from source)."
  cp frontend/public/catalogue.json frontend/prebuilt/catalogue.json 2>/dev/null || true
  SERVE_DIR="frontend/prebuilt"
fi

echo
echo "Ready at http://127.0.0.1:8768/  — keep this Terminal open."
( sleep 2; open "http://127.0.0.1:8768/" >/dev/null 2>&1 || true ) &

# simple static server over the built site
exec backend/.venv/bin/python -m http.server 8768 --directory "$SERVE_DIR"
