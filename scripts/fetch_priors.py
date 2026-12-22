"""Share of the API price a task costs inside a subscription, as measured by Priors (mypriors.com).

Writes _site/data/priors.json: {"updated", "source", "shares": {key: {"name", "date", "preliminary",
"basic"/"top"/"t200"/"t500": [share, plan, monthly fee], "plans": {plan: share}}}, "tasks": {"family|effort": {"time", "tokens"}},
"knowledge": {"family|effort": {"omni", "acc", "hall"}}}.
build.py puts the shares over the hand-written figures in src/plans.json, which stay as the fallback,
and uses the tasks (Artificial Analysis' seconds and output tokens per Intelligence Index task, as
Priors republishes them) for the models the free Artificial Analysis API returns no time for, and the knowledge figures
(AA-Omniscience, which that API does not return at all) for the knowledge reliability tab. If Priors cannot be read, the file published
yesterday is kept; if that is gone too, nothing is written and the build uses plans.json alone.
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timezone

API = "https://mypriors.com/api/snapshot"
PUBLISHED = "https://eyacademy.github.io/ai-guide/data/priors.json"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site", "data", "priors.json")
BENCH = "subscription-token-price"
# Our price tiers ($20, $100, $200, $500 a month): the plan Priors measures -> the name the site shows.
# A maker with no plan at that price is shown at its dearest plan below it.
PLANS = {
    "basic": {"Claude Pro": "Claude Pro", "ChatGPT Plus": "ChatGPT Plus", "Google AI Pro": "Google AI Pro", "X Premium": "X Premium",
              "Kimi Plus": "Kimi Plus"},
    "top": {"Claude Max 5x": "Claude Max", "ChatGPT Pro 10x": "ChatGPT Pro 100", "Google AI Ultra 5x": "Google AI Ultra 100", "X Super": "X Super",
            "Kimi Max": "Kimi Max"},
    "t200": {"Claude Ultra": "Claude Ultra", "ChatGPT Pro 20x": "ChatGPT Pro 200", "Google AI Ultra 20x": "Google AI Ultra 200", "X Ultra": "X Ultra",
             "Kimi Ultra": "Kimi Ultra"},
    "t500": {"Claude Ultra": "Claude Ultra", "ChatGPT Pro 500": "ChatGPT Pro 500", "Google AI Ultra 20x": "Google AI Ultra 200", "X Ultra": "X Ultra",
             "Kimi Ultra": "Kimi Ultra"},
}
# Every plan of the "usage" and "limits" tables: the plan Priors measures -> its name in src/plans.json.
TABLE = {"Claude Pro": "Claude Pro", "Claude Max 5x": "Claude Max", "Claude Ultra": "Claude Ultra", "ChatGPT Plus": "ChatGPT Plus",
         "ChatGPT Pro 10x": "ChatGPT Pro 100", "ChatGPT Pro 20x": "ChatGPT Pro 200", "ChatGPT Pro 500": "ChatGPT Pro 500",
         "Google AI Pro": "Google AI Pro", "Google AI Ultra 5x": "Google AI Ultra 100", "Google AI Ultra 20x": "Google AI Ultra 200"}
MIN_MODELS = 10   # fewer than this means the format changed, not that the plans vanished


def key(name):
    """One spelling for a model line on both sites: "Claude Sonnet 5.5" and "Sonnet 5.5"."""
    return re.sub(r"[\s\-]+", "", re.sub(r"\bclaude\b", "", name.lower()))


def get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "ai-guide"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def blended(mix, price):
    """Priors' price of a million tokens at API rates for its usual mix of cached, fresh and output tokens."""
    inp = price["input"]
    cached = price.get("cached") if price.get("cached") is not None else 0.1 * inp
    write = price.get("cacheWrite") if price.get("cacheWrite") is not None else 1.25 * inp
    return (mix.get("cache", 0) * cached + mix.get("input", 0) * inp
            + mix.get("cacheWrite", 0) * write + mix.get("output", 0) * price["output"])


def shares(snap):
    models = {m["id"]: m for m in snap["models"]}
    variants = {v["id"]: v for v in snap["variants"]}
    obs, prices = {}, {}
    for v in snap["variants"]:   # API prices, for entries that do not carry their own
        md = (v.get("sourceModel") or {}).get("metadata") or {}
        if md.get("price1mInputTokens") and md.get("price1mOutputTokens") and v["modelId"] not in prices:
            prices[v["modelId"]] = {"input": md["price1mInputTokens"], "output": md["price1mOutputTokens"], "cached": md.get("cacheHitPrice")}
    for o in snap["observations"]:
        v = variants.get(o.get("variantId"))
        if o.get("benchmarkId") == BENCH and v:
            obs.setdefault(v["modelId"], o["details"] or {})

    def details(mid, depth=0):
        """The paid-plan entry for a model, following "free tier" and "same as another model" notes."""
        d = obs.get(mid)
        if d and d.get("free"):
            d = d.get("paid")
        if d and not d.get("plans") and d.get("sameAs") and depth < 3:
            return details(d["sameAs"], depth + 1)
        return (d, mid) if d else (None, mid)

    out = {}
    for mid in obs:
        d, src = details(mid)
        if not d or mid not in models:
            continue
        price, mix = d.get("listPrice") or prices.get(src), d.get("mix")
        row = {}
        for p in d.get("plans") or []:
            if p.get("ratio") is not None:
                r = p["ratio"]
            elif p.get("usdPerMtok") is not None and price and mix and blended(mix, price) > 0:
                r = p["usdPerMtok"] / blended(mix, price)
            else:
                continue
            for tier, names in PLANS.items():
                if p.get("plan") in names and 0 < r <= 1.2:
                    row[tier] = [round(r, 4), names[p["plan"]], round(p.get("feeUsd") or 0) or None]
            if p.get("plan") in TABLE and 0 < r <= 1.2:
                row.setdefault("plans", {})[TABLE[p["plan"]]] = round(r, 5)
        if row:
            row.update(name=models[mid]["name"], date=d.get("dataDate"), preliminary=bool(d.get("preliminary")))
            out[key(models[mid]["name"])] = row
    # Priors and Artificial Analysis may name a line differently ("Gemini 4 Helium" and "Gemini Helium"): list both.
    for v in snap["variants"]:
        row, k = out.get(key((models.get(v["modelId"]) or {}).get("name") or "")), aa_key(v)
        if row and k:
            out.setdefault(key(k.split("|")[0]), row)
    return out


def tasks(snap):
    """Seconds and output tokens per Intelligence Index task, keyed like the variants in aa-index.json."""
    variants = {v["id"]: v for v in snap["variants"]}
    ver = lambda b: tuple(int(x) for x in re.findall(r"\d+", b))
    best = {}
    for o in snap["observations"]:
        b, d = o.get("benchmarkId") or "", o.get("details") or {}
        if not b.startswith("aa-intelligence-index-v") or o.get("variantId") not in variants:
            continue
        v = variants[o["variantId"]]
        k = aa_key(v)
        sec, tok = d.get("estimatedDecodeSecondsPerTask"), (d.get("outputTokensPerTask") or {}).get("output")
        row = {"time": round(sec) if isinstance(sec, (int, float)) and 0 < sec < 86400 else None,
               "tokens": round(tok) if isinstance(tok, (int, float)) and tok > 0 else None}
        if not k or not (row["time"] or row["tokens"]):
            continue
        if k not in best or ver(b) > best[k][0]:
            best[k] = (ver(b), row)
    return {k: row for k, (_, row) in sorted(best.items())}


KNOW = {"aa-omniscience-v1-1": "omni", "aa-omniscience-v1-1-accuracy": "acc", "aa-omniscience-v1-1-non-hallucination": "nonhall"}


def aa_key(v):
    """A Priors variant as "family|effort", the way scripts/fetch_aa.py splits an Artificial Analysis name."""
    full = next((sm.get("name") for sm in [v.get("sourceModel") or {}] + (v.get("sourceModels") or [])
                 if "artificialanalysis.ai" in (sm.get("url") or "") and sm.get("name")), None)
    if not full:
        return None
    name = re.sub(r"\s*\([^)]*\)\s*$", "", full).strip()
    return (name + "|" + full[len(name):].strip(" ()").lower().split(",")[0].strip()).lower()


def knowledge(snap):
    """AA-Omniscience per variant: overall score (-100..100), accuracy % and hallucination rate %."""
    variants = {v["id"]: v for v in snap["variants"]}
    out = {}
    for o in snap["observations"]:
        f, v = KNOW.get(o.get("benchmarkId")), variants.get(o.get("variantId"))
        k = aa_key(v) if f and v else None
        if k and isinstance(o.get("value"), (int, float)) and -100 <= o["value"] <= 100:
            out.setdefault(k, {})[f] = o["value"]
    rows = {}
    for k, r in sorted(out.items()):
        if len(r) == 3:
            rows[k] = {"omni": round(r["omni"], 1), "acc": round(r["acc"], 1), "hall": round(100 - r["nonhall"], 1)}
    return rows


def main():
    try:
        old = get(PUBLISHED, 30)
    except Exception:
        old = None
    try:
        snap = get(API, 180)["snapshot"]
        new = shares(snap)
        if len(new) < MIN_MODELS:
            raise ValueError(f"only {len(new)} models with plan shares")
        data = {"updated": datetime.now(timezone.utc).isoformat(), "source": "https://mypriors.com", "shares": new,
                "tasks": tasks(snap), "knowledge": knowledge(snap)}
    except Exception as e:
        print(f"Priors not read ({e}); keeping {'the published shares' if old else 'plans.json'}", file=sys.stderr)
        data = old
    if not data:
        return
    was = (old or {}).get("shares") or {}
    for k, row in sorted(data["shares"].items()):
        for tier in PLANS:
            a, b = (was.get(k) or {}).get(tier), row.get(tier)
            if old and a != b:
                print(f"{row['name']} {tier}: {a} -> {b}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Priors: {len(data['shares'])} models with plan shares, {len(data.get('tasks') or {})} with time per task, "
          f"{len(data.get('knowledge') or {})} with knowledge scores")


if __name__ == "__main__":
    main()
