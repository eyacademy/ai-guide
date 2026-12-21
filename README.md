# ai-guide

https://eyacademyeurasia.com/ai-guide · https://en.eyacademyeurasia.com/ai-guide

- Ratings, prices and plan shares refresh every night (`.github/workflows/deploy.yml`). A push to `main` publishes the site.
- Card texts are written by hand in `src/content.py`; every Russian string needs its English twin in `src/en.json`.
- `sh scripts/preview.sh` builds the guide locally with live data.
- `python3 scripts/check_cards.py` lists cards whose product page moved, changed or closed since the last review; `--accept` stores the new state in `src/cards-state.json`.
