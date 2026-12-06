#!/usr/bin/env bash
# Webcognita LLC — Proprietary FAR/AIM + Drone SSoT Staging Script
set -euo pipefail

RAW_ECFR="$HOME/webcognita-faraim/raw_ssot/ecfr"
RAW_AIM="$HOME/webcognita-faraim/raw_ssot/aim"
mkdir -p "$RAW_ECFR" "$RAW_AIM"

# Lightweight 56-day FAA AIM cycle currency check
AIM_IDX="$RAW_AIM/index.html"
if [ -f "$AIM_IDX" ]; then
  AGE_DAYS=$(( ( $(date +%s) - $(stat -c %Y "$AIM_IDX") ) / 86400 ))
  if [ "$AGE_DAYS" -ge 56 ]; then
    echo "WARNING: Local AIM snapshot is ${AGE_DAYS} days old (>= 56-day FAA AIM cycle). Refreshing SSoT..."
  else
    echo "INFO: Local AIM snapshot is ${AGE_DAYS} days old (< 56-day FAA AIM cycle)."
  fi
fi

echo "=== [0/3] Resolving latest published eCFR snapshot dates ==="
DATES=$(python3 - << 'PY'
import json, urllib.request
data = json.loads(urllib.request.urlopen("https://www.ecfr.gov/api/versioner/v1/titles.json").read())
by_num = {t["number"]: t["up_to_date_as_of"] for t in data["titles"]}
print(by_num[14], by_num[49])
PY
)
DATE_14=$(echo "$DATES" | awk '{print $1}')
DATE_49=$(echo "$DATES" | awk '{print $2}')

PARTS_14=(1 43 48 61 65 68 71 73 89 91 97 107)

echo "=== [1/3] Fetching eCFR Title 14 Parts (Snapshot: ${DATE_14}) ==="
for PART in "${PARTS_14[@]}"; do
  echo "  -> Downloading 14 CFR Part ${PART}..."
  curl -fsSL --compressed "https://www.ecfr.gov/api/versioner/v1/full/${DATE_14}/title-14.xml?part=${PART}" \
    -o "$RAW_ECFR/title14_part_${PART}.xml"
done

echo "=== [2/3] Fetching NTSB Part 830 (49 CFR, Snapshot: ${DATE_49}) ==="
curl -fsSL --compressed "https://www.ecfr.gov/api/versioner/v1/full/${DATE_49}/title-49.xml?part=830" \
  -o "$RAW_ECFR/title49_part_830.xml"

echo "=== [3/3] Fetching FAA Aeronautical Information Manual (AIM) ==="
AIM_BASE="https://www.faa.gov/air_traffic/publications/ATpubs/AIM_html/"
curl -fsSL "${AIM_BASE}index.html" -o "$RAW_AIM/index.html"

python3 - << 'PY'
import os, re, time, urllib.request
from urllib.parse import urljoin

base_url = "https://www.faa.gov/air_traffic/publications/ATpubs/AIM_html/"
out_dir = os.path.expanduser("~/webcognita-faraim/raw_ssot/aim")

with open(os.path.join(out_dir, "index.html"), "r", encoding="utf-8", errors="ignore") as f:
    html = f.read()

links = sorted(set(re.findall(r'href=["\'](chap\d+[^"\']*\.html)["\']', html, re.I)))
print(f"  -> Found {len(links)} AIM section pages. Downloading locally...")

for idx, link in enumerate(links, 1):
    target = os.path.join(out_dir, os.path.basename(link))
    if not os.path.exists(target):
        req = urllib.request.Request(urljoin(base_url, link), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as resp, open(target, "wb") as out_f:
            out_f.write(resp.read())
        time.sleep(0.12)
    if idx % 25 == 0 or idx == len(links):
        print(f"     Cached {idx}/{len(links)} AIM pages")
PY

echo "=== Pre-flight SSoT staging complete ==="
du -sh "$RAW_ECFR" "$RAW_AIM"

date -u +"%Y-%m-%dT%H:%M:%SZ" > "$RAW_AIM/.last_aim_sync_utc"
