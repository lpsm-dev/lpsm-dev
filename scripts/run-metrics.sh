#!/usr/bin/env bash
# Run the pinned lowlighter/metrics renderer on the runner Node.js.
# The official action pulls an ~850MB image on every job; that pull is the
# current success-path cost. Sharp still needs its native install script.
set -euo pipefail

src=${METRICS_SRC:?METRICS_SRC must point at the pinned metrics checkout}
if [[ ! -f "$src/source/app/action/index.mjs" || ! -f "$src/package-lock.json" ]]; then
  echo "METRICS_SRC is not a metrics checkout" >&2
  exit 1
fi

chrome=""
for candidate in /usr/bin/google-chrome /usr/bin/google-chrome-stable /usr/bin/chromium-browser /usr/bin/chromium; do
  if [[ -x "$candidate" ]]; then
    chrome=$candidate
    break
  fi
done
if [[ -z "$chrome" ]]; then
  echo "Chrome is required to resize the metrics SVG" >&2
  exit 1
fi

export PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
export PUPPETEER_BROWSER_PATH=$chrome

if ! node -e "require(process.argv[1])" "$src/node_modules/sharp" >/dev/null 2>&1; then
  (
    cd "$src"
    # Native addons (sharp) need install scripts. Chromium stays skipped
    # because the runner image already provides Chrome.
    npm ci --omit=dev --no-audit --no-fund
  )
fi

sudo mkdir -p /renders
sudo chown "$(id -u):$(id -g)" /renders

cd "$src"
node source/app/action/index.mjs
