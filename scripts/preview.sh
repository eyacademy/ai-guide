#!/bin/sh
# Build the guide on this computer with the data that is live now, plus two test pages that load
# everything from http://localhost:8777: /_preview.html (Russian) and /_preview_en.html (English).
set -e
cd "$(dirname "$0")/.."
LIVE=https://eyacademy.github.io/ai-guide
mkdir -p _site/data
curl -sf -m 60 "$LIVE/data/aa-index.json" -o _site/data/aa-index.json
python3 scripts/fetch_priors.py | tail -1
rm -f _site/missing-en.json
python3 scripts/build.py | tail -2
if [ -f _site/missing-en.json ]; then echo "Нет перевода:"; cat _site/missing-en.json; echo; fi
cd _site
sed "s#$LIVE/#http://localhost:8777/#g" script.js > _script.js
for f in index:_preview en/index:_preview_en; do
  sed "s#$LIVE/script.js#http://localhost:8777/_script.js#g; s#$LIVE/#http://localhost:8777/#g" "${f%%:*}.html" > "${f##*:}.html"
done
echo "Готово: http://localhost:8777/_preview.html и /_preview_en.html"
