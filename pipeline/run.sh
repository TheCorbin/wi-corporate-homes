#!/usr/bin/env bash
# Rebuild site/points.json and site/summary.json from the latest statewide parcel file.
set -euo pipefail
cd "$(dirname "$0")/.."
URL="${PARCELS_URL:-}"; URL="${URL:-https://web.s3.wisc.edu/parcels/v12_parcels/V12.0.0_Wisconsin_Parcels_2026_10.3_Uncompressed.zip}"
WORK="${WORK:-$(mktemp -d)}"
curl -sSfL -o "$WORK/parcels.zip" "$URL"
unzip -q "$WORK/parcels.zip" -d "$WORK/ex"
GDB="$(find "$WORK/ex" -maxdepth 3 -name '*.gdb' | head -1)"
python -I pipeline/extract.py "$GDB" "$WORK/parcels.parquet"
python -I pipeline/classify.py "$WORK/parcels.parquet" "$WORK/homes.parquet"
python -I pipeline/build_site_data.py "$WORK/homes.parquet" pipeline/wi_counties_source.json site
