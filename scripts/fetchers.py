"""دریافت داده: قیمت‌های بازار جهانی، نرخ تومان و خوراک‌های خبری."""
import email.utils
import html
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import requests

from config import USER_AGENT

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9,fa;q=0.8"})


def get(url, timeout=20, **kw):
    for attempt in range(2):
        try:
            r = SESSION.get(url, timeout=timeout, **kw)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5)
    raise last


# ---------------------------------------------------------------- بازار جهانی
def yahoo_history(symbol, rng="1y"):
    """[(date_iso, close), ...] روزانه از Yahoo Finance."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(symbol)}"
    data = get(url, params={"range": rng, "interval": "1d"}).json()
    res = data["chart"]["result"][0]
    ts = res.get("timestamp") or []
    closes = res["indicators"]["quote"][0].get("close") or []
    out = []
    for t, c in zip(ts, closes):
        if c is None:
            continue
        out.append((datetime.fromtimestamp(t, timezone.utc).date().isoformat(), round(float(c), 4)))
    last = res.get("meta", {}).get("regularMarketPrice")
    if last and out:
        out[-1] = (out[-1][0], round(float(last), 4))
    return out


def stooq_history(symbol):
    """پشتیبان: داده‌های روزانه از stooq (مثلاً xauusd)."""
    txt = get(f"https://stooq.com/q/d/l/?s={symbol}&i=d").text.strip().splitlines()
    out = []
    for line in txt[1:]:
        p = line.split(",")
        if len(p) >= 5:
            try:
                out.append((p[0], float(p[4])))
            except ValueError:
                pass
    return out[-260:]


def market_series(key, symbol):
    try:
        s = yahoo_history(symbol)
        if s:
            return s, "Yahoo Finance"
    except Exception as e:  # noqa: BLE001
        print(f"[market] yahoo failed for {symbol}: {e}")
    if key == "gold":
        try:
            return stooq_history("xauusd"), "Stooq"
        except Exception as e:  # noqa: BLE001
            print(f"[market] stooq failed: {e}")
    return [], None


# ---------------------------------------------------------------- تومان
def _num(s):
    s = str(s).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    s = re.sub(r"[^\d.]", "", s)
    return float(s) if s else None


def toman_rates():
    """نرخ بازار آزاد. خروجی: {'usd': تومان, 'eur':..., 'coin': سکه امامی, 'gold18': گرم ۱۸, 'source':...}"""
    # ۱) tgju — مقادیر به ریال هستند
    try:
        j = get("https://call1.tgju.org/ajax.json").json()
        cur = j.get("current", {})

        def val(k):
            v = cur.get(k, {}).get("p")
            n = _num(v) if v is not None else None
            return round(n / 10) if n else None
        out = {"usd": val("price_dollar_rl"), "eur": val("price_eur"),
               "coin": val("sekee"), "gold18": val("geram18"), "source": "tgju.org"}
        if out["usd"]:
            return out
    except Exception as e:  # noqa: BLE001
        print(f"[toman] tgju failed: {e}")
    # ۲) alanchand — صفحهٔ دلار
    try:
        t = get("https://alanchand.com/currencies-price/usd").text
        m = re.search(r'"price"\s*:\s*"?([\d,]+)', t) or re.search(r'(\d{2,3},\d{3})\s*تومان', t)
        if m:
            return {"usd": _num(m.group(1)), "eur": None, "coin": None, "gold18": None,
                    "source": "alanchand.com"}
    except Exception as e:  # noqa: BLE001
        print(f"[toman] alanchand failed: {e}")
    # ۳) bonbast
    try:
        t = get("https://www.bonbast.com/").text
        m = re.search(r'id="usd1"[^>]*>\s*([\d,]+)', t)
        if m:
            return {"usd": _num(m.group(1)), "eur": None, "coin": None, "gold18": None,
                    "source": "bonbast.com"}
    except Exception as e:  # noqa: BLE001
        print(f"[toman] bonbast failed: {e}")
    return None


# ---------------------------------------------------------------- RSS
TAG_RE = re.compile(r"<[^>]+>")


def clean(s, limit=None):
    s = html.unescape(TAG_RE.sub(" ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + "…"
    return s


def _parse_date(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:  # noqa: BLE001
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def parse_feed(xml_text, source, lang):
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    items = []
    ns_atom = "{http://www.w3.org/2005/Atom}"
    nodes = root.findall(".//item") or root.findall(f".//{ns_atom}entry")
    for it in nodes:
        def txt(tag):
            n = it.find(tag)
            if n is None:
                n = it.find(ns_atom + tag)
            return (n.text or "") if n is not None else ""
        link = txt("link")
        if not link:
            ln = it.find(ns_atom + "link")
            link = ln.get("href") if ln is not None else ""
        title = clean(txt("title"))
        src = source
        src_node = it.find("source")
        if src_node is not None and src_node.text and "news.google" in link:  # Google News
            src = clean(src_node.text)
            title = re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", title)
        desc = clean(txt("description") or txt("summary"))
        if source in ("Reuters", "Bloomberg", "Gold news") or "news.google" in link:
            desc = ""  # توضیحات Google News فقط تکرار تیتر است
        pub = _parse_date(txt("pubDate") or txt("published") or txt("updated"))
        if pub is None:
            continue  # خبر بدون تاریخ (معمولاً قدیمی) کنار گذاشته می‌شود
        items.append({
            "title": title, "summary": clean(desc, 220), "link": link.strip(),
            "source": src, "lang": lang,
            "published": pub.isoformat(),
        })
    return items


def fetch_feed(name, url, lang):
    try:
        return parse_feed(get(url).text, name, lang)
    except Exception as e:  # noqa: BLE001
        print(f"[rss] {name} failed: {e}")
        return []


def google_news(query, days=7, lang="en"):
    q = requests.utils.quote(f"{query} when:{days}d")
    url = f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
    return fetch_feed("Google News", url, lang)
