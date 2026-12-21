"""Find service cards that may be out of date.

    python3 scripts/check_cards.py            # compare every card's page with the last accepted state
    python3 scripts/check_cards.py --accept   # the same, then store what was seen as the new state

Reads the built page (_site/index.html, so run scripts/build.py first), opens the page behind every
card and compares its address, title and description with src/cards-state.json. A product that is
renamed, merged into another one or closed almost always changes one of the three. Also lists the
leaders of the media ratings and new model makers the guide does not mention.

It only reports: whether a card's text must change is for a person (or Claude) to decide. Sites that
refuse automatic visits are listed apart, they have to be opened in a browser. Standard library only.
"""
import html, json, os, re, sys, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "_site", "index.html")
DATA = os.path.join(ROOT, "_site", "data", "aa-index.json")
STATE = os.path.join(ROOT, "src", "cards-state.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"
REFUSED = {202, 401, 403, 405, 429, 503}


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def cards(page):
    """{address: [card names]} for every card on the page."""
    out = {}
    for url, body in re.findall(r'<a class="card" href="([^"]+)".*?>(.*?)</a>', page, re.S):
        url = re.sub(r"[?&]utm_source=[^&#]*", "", html.unescape(url))
        name = re.sub(r'<span class="tag.*?</span>', "", (re.search(r"<b>(.*?)</b>", body, re.S) or [0, ""])[1])
        out.setdefault(url, []).append(clean(name))
    return out


def address(u):
    """An address without what changes from visit to visit."""
    return re.sub(r"^https?://(www\.)?", "", u.split("?")[0].split("#")[0]).rstrip("/").lower()


def steady(s):
    """Counters such as "149,858 servers" change daily and mean nothing; version numbers stay."""
    return re.sub(r"\d+(?:[,\u00a0 ]\d{3})+", "#", s)


def meta(page, name):
    for tag in re.findall(r"<meta\b[^>]*>", page, re.I):
        if re.search(rf'(?:name|property)=["\']{name}["\']', tag, re.I):
            m = re.search(r'content="([^"]*)"', tag) or re.search(r"content='([^']*)'", tag)
            return clean(m[1]) if m else ""
    return ""


def visit(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            if r.status in REFUSED:
                return {"refused": f"HTTP {r.status}"}
            t = r.read(1_500_000).decode("utf-8", "replace")
            title = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
            return {"to": address(r.geturl()), "title": clean(title[1]) if title else "",
                    "about": meta(t, "description") or meta(t, "og:description")}
    except urllib.error.HTTPError as e:
        return {"refused": f"HTTP {e.code}"} if e.code in REFUSED else {"dead": f"HTTP {e.code}"}
    except Exception as e:   # no answer in time says nothing about the product
        return {"refused": type(e).__name__}


def unmentioned(text):
    """Leaders of the ratings the page never names."""
    if not os.path.exists(DATA):
        return []
    d, low, out = json.load(open(DATA, encoding="utf-8")), text.lower(), []
    for kind, names in (d.get("media") or {}).items():
        for i, n in enumerate(names[:5], 1):
            line = re.split(r"\s+v?\d", n, flags=re.I)[0].strip().lower()   # "Kling 4.5 Preview" -> "kling"
            if line and line not in low:
                out.append(f"{kind}: {n} (место {i})")
    return out


def main():
    page = open(PAGE, encoding="utf-8").read()
    found = cards(page)
    if len(found) < 50:
        sys.exit(f"only {len(found)} cards found: the page layout changed, fix cards()")
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    old = state.get("cards") or {}
    with ThreadPoolExecutor(20) as pool:
        seen = dict(zip(found, pool.map(visit, found)))
    dead, moved, changed, refused, new = [], [], [], [], []
    for url, now in seen.items():
        who, was = f"{', '.join(found[url])} — {url}", old.get(url)
        if "dead" in now:
            dead.append(f"{who}: {now['dead']}")
        elif "refused" in now:
            refused.append(f"{who}: {now['refused']}")
        elif not was:
            new.append(f"{who}: «{now['title']}»")
        else:
            if now["to"] != was["to"]:
                moved.append(f"{who}: {was['to']} → {now['to']}")
            for k, label in (("title", "заголовок"), ("about", "описание")):
                if now[k] and was[k] and steady(now[k]) != steady(was[k]):
                    changed.append(f"{who}: {label} «{was[k][:160]}» → «{now[k][:160]}»")
    text = clean(re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S))
    print(f"Карточек: {sum(map(len, found.values()))}, страниц: {len(found)}. Прошлая проверка: {state.get('checked') or 'не было'}")
    for title, rows in (("Не открываются", dead), ("Переехали", moved), ("Изменились", changed),
                        ("Новые, ещё без записи", new), ("Лидеры рейтингов, которых нет в гиде", unmentioned(text)),
                        ("Не пускают автоматическую проверку, открыть в браузере", refused)):
        if rows:
            print(f"\n## {title}: {len(rows)}\n" + "\n".join("- " + r for r in rows))
    if "--accept" in sys.argv:
        keep = {u: ({k: n[k] for k in ("to", "title", "about")} if "to" in n else old.get(u)) for u, n in seen.items()}
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump({"checked": date.today().isoformat(), "cards": {u: v for u, v in sorted(keep.items()) if v}}, f, ensure_ascii=False, indent=1)
        print(f"\nЗаписано в src/cards-state.json: {sum(1 for v in keep.values() if v)} страниц")


if __name__ == "__main__":
    main()
