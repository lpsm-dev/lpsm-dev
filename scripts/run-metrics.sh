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
if ! command -v node >/dev/null || ! command -v npm >/dev/null; then
  echo "Node.js and npm are required on the runner" >&2
  exit 1
fi
echo "metrics: node $(node -v) npm $(npm -v)"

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
echo "metrics: using Chrome at $chrome"

if ! node -e "require(process.argv[1])" "$src/node_modules/sharp" >/dev/null 2>&1; then
  echo "metrics: installing renderer modules"
  (
    cd "$src"
    # Keep optional JS packages the action imports at startup. Skip install
    # scripts so canvas and libxmljs2 do not compile. Sharp still needs its
    # platform binary, rebuilt after the ignore-scripts install.
    stdbuf -oL -eL npm ci --omit=dev --ignore-scripts --no-audit --no-fund
    stdbuf -oL -eL npm rebuild sharp --foreground-scripts
  )
fi

echo "metrics: preparing /renders"
sudo mkdir -p /renders
sudo chown "$(id -u):$(id -g)" /renders

echo "metrics: applying action input defaults"
# core.getInput returns "" for unset variables. The renderer treats only
# "<default-value>" as unspecified, so an empty boolean becomes the raw
# default string "no", which is truthy and enables mocks, dry-run and plugins.
while IFS= read -r assignment; do
  export "$assignment"
done < <(
  python3 - "$src/action.yml" <<'PYTHON'
import os
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text()
skip = {"config_presets", "steps"}
for key in re.findall(r"^  ([a-z0-9_]+):\s*$", text, re.M):
    if key in skip:
        continue
    env = "INPUT_" + key.upper()
    if env not in os.environ:
        print(f"{env}=<default-value>")
PYTHON
)

echo "metrics: rendering"
cd "$src"
stdbuf -oL -eL node source/app/action/index.mjs
