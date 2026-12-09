"""برنامهٔ اصلی: داده‌ها را جمع می‌کند، تحلیل می‌سازد و فایل‌های سایت را به‌روز می‌کند.

اجرا:  python scripts/run.py
"""
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))

import analysis as an  # noqa: E402
import config as cfg  # noqa: E402
import fetchers as fx  # noqa: E402
from translate import to_fa  # noqa: E402
from telegram_fmt import build as build_telegram  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
ARCHIVE = DATA / "archive"


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def slot_name(local):
    h = local.hour + local.minute / 60
    if h < 11:
        return "۹ صبح"
    if h < 15:
        return "۱ ظهر"
    if h < 19.5:
        return "۵ عصر"
    return "۱۰ شب"


# ---------------------------------------------------------------- اخبار
CATEGORIES = [
    ("ایران و منطقه", ["iran", "tehran", "hormuz", "israel", "gaza", "saudi", "houthi", "iraq", "gulf",
                       "ایران", "تهران"]),
    ("نفت و انرژی", ["oil", "brent", "opec", "crude", "gas", "energy", "نفت"]),
    ("اقتصاد جهانی", ["gold", "fed", "rate", "inflation", "cpi", "dollar", "yield", "bank", "economy",
                      "gdp", "jobs", "market", "stocks", "tariff", "طلا", "دلار", "ارز", "سکه", "تورم"]),
    ("سیاست جهانی", []),
]

GOLD_UP = ["rate cut", "dovish", "weaker dollar", "dollar falls", "dollar slips", "safe haven",
           "safe-haven", "tension", "attack", "escalat", "war", "missile", "central bank buying",
           "recession", "slowdown", "yields fall", "yields drop"]
GOLD_DOWN = ["rate hike", "hawkish", "stronger dollar", "dollar rises", "dollar gains", "yields rise",
             "yields climb", "hot inflation", "ceasefire", "peace deal", "outflows", "risk appetite"]


def categorize(text):
    t = text.lower()
    for name, kws in CATEGORIES:
        if any(k in t for k in kws):
            return name
    return "سیاست جهانی"


def impact(text):
    t = text.lower()
    up = sum(k in t for k in GOLD_UP)
    down = sum(k in t for k in GOLD_DOWN)
    notes = []
    if up > down:
        notes.append("طلا: احتمالاً مثبت ▲")
    elif down > up:
        notes.append("طلا: احتمالاً منفی ▼")
    if any(k in t for k in ["iran", "sanction", "hormuz", "ایران", "تحریم"]):
        notes.append("تومان: حساس به این خبر (تنش بیشتر ← فشار بر تومان)")
    return " | ".join(notes) or "اثر مستقیم مشخصی ندارد"


def kw_score(item):
    t = (item["title"] + " " + item["summary"]).lower()
    return sum(w for k, w in cfg.KEYWORDS.items() if k in t)


def score(item, now):
    s = kw_score(item)
    age_h = (now - datetime.fromisoformat(item["published"])).total_seconds() / 3600
    s += max(0, 6 - age_h / 4)  # تازه‌تر = مهم‌تر
    return s


def norm_title(t):
    return re.sub(r"[^a-z0-9آ-ی]+", "", t.lower())[:60]


def collect_news(now):
    items = []
    for name, url, lang in cfg.NEWS_FEEDS:
        items += fx.fetch_feed(name, url, lang)
    cutoff = now - timedelta(hours=26)
    seen, fresh = set(), []
    for it in items:
        if not it["title"] or datetime.fromisoformat(it["published"]) < cutoff:
            continue
        k = norm_title(it["title"])
        if k in seen:
            continue
        seen.add(k)
        it["_score"] = score(it, now)
        fresh.append(it)
    fresh.sort(key=lambda x: x["_score"], reverse=True)
    fa_items = [x for x in fresh if x["lang"] == "fa"][:3]
    en_items = [x for x in fresh if x["lang"] == "en" and kw_score(x) >= 3][: cfg.MAX_NEWS - len(fa_items)]
    picked = en_items + fa_items
    for it in picked:
        text = it["title"] + " " + it["summary"]
        it["category"] = categorize(text)
        it["impact"] = impact(text)
        if it["lang"] == "en":
            it["title_fa"] = to_fa(it["title"])
            it["summary_fa"] = to_fa(it["summary"]) if it["summary"] else ""
        else:
            it["title_fa"], it["summary_fa"] = it["title"], it["summary"]
        it.pop("_score", None)
    order = [c for c, _ in CATEGORIES]
    picked.sort(key=lambda x: order.index(x["category"]))
    return picked


def collect_analysts():
    out = []
    for name, query in cfg.ANALYSTS:
        res = fx.google_news(query, days=7)
        res.sort(key=lambda x: x["published"], reverse=True)
        for it in res[: cfg.MAX_ANALYST_ITEMS]:
            out.append({"analyst": name, "title": it["title"], "title_fa": to_fa(it["title"]),
                        "source": it["source"], "link": it["link"], "published": it["published"]})
    return out

def collect_cnn(now):
    items = []
    for name, url in cfg.CNN_FEEDS:
        items += fx.fetch_feed(name, url, "en")
    cutoff = now - timedelta(hours=30)
    seen, fresh = set(), []
    for it in items:
        if not it["title"] or datetime.fromisoformat(it["published"]) < cutoff:
            continue
        k = norm_title(it["title"])
        if k in seen:
            continue
        seen.add(k)
        it["_score"] = score(it, now)
        fresh.append(it)
    fresh.sort(key=lambda x: x["_score"], reverse=True)
    picked = fresh[: cfg.MAX_CNN]
    for it in picked:
        text = it["title"] + " " + it["summary"]
        it["category"] = categorize(text)
        it["impact"] = impact(text)
        it["title_fa"] = to_fa(it["title"])
        it["summary_fa"] = to_fa(it["summary"]) if it["summary"] else ""
        it.pop("_score", None)
    return picked

def has_word(kw, text):
    """تطبیق کلمهٔ کامل انگلیسی (war با toward یا award اشتباه نشود)."""
    if kw.isascii():
        return re.search(r"\b" + re.escape(kw) + r"(s|es|ed|ing)?\b", text) is not None
    return kw in text


def collect_politics(now, exclude):
    """اخبار سیاسی و جنگ از منابع معتبر؛ حداکثر ۳ خبر از هر منبع تا تنوع حفظ شود."""
    skip = {norm_title(x["title"]) for x in exclude}
    items = []
    for name, url, lang in cfg.POLITICS_FEEDS:
        items += fx.fetch_feed(name, url, lang)
    cutoff = now - timedelta(hours=24)
    seen, fresh = set(skip), []
    for it in items:
        if not it["title"] or datetime.fromisoformat(it["published"]) < cutoff:
            continue
        k = norm_title(it["title"])
        if k in seen:
            continue
        t = (it["title"] + " " + it["summary"]).lower()
        pscore = sum(w for kw, w in cfg.POL_KEYWORDS.items() if has_word(kw, t))
        if pscore < 4:
            continue
        seen.add(k)
        age_h = (now - datetime.fromisoformat(it["published"])).total_seconds() / 3600
        it["_score"] = pscore + max(0, 8 - age_h / 3)
        it["kind"] = "war" if any(has_word(w, t) for w in cfg.WAR_WORDS) else "politics"
        fresh.append(it)
    fresh.sort(key=lambda x: x["_score"], reverse=True)
    # تعادل: تا ۸ خبر جنگ و تا ۴ خبر سیاسی؛ اگر یکی کم بود، بقیه با دیگری پر می‌شود
    picked, per, kinds, caps = [], {}, {"war": 0, "politics": 0}, {"war": 8, "politics": 4}
    for rnd in (0, 1):
        for it in fresh:
            if len(picked) >= cfg.MAX_POLITICS:
                break
            if any(it is p for p in picked) or per.get(it["source"], 0) >= cfg.MAX_PER_SOURCE:
                continue
            if rnd == 0 and kinds[it["kind"]] >= caps[it["kind"]]:
                continue
            per[it["source"]] = per.get(it["source"], 0) + 1
            kinds[it["kind"]] += 1
            picked.append(it)
    for it in picked:
        text = it["title"] + " " + it["summary"]
        it["category"] = "جنگ و درگیری" if it["kind"] == "war" else "سیاست و دیپلماسی"
        it["impact"] = impact(text)
        if it["lang"] == "en":
            it["title_fa"] = to_fa(it["title"])
            it["summary_fa"] = to_fa(it["summary"]) if it["summary"] else ""
        else:
            it["title_fa"], it["summary_fa"] = it["title"], it["summary"]
        it.pop("_score", None)
    picked.sort(key=lambda x: 0 if x["kind"] == "war" else 1)
    return picked


# ---------------------------------------------------------------- تلگرام
def tg_send(chat_id, text):
    r = fx.SESSION.post(f"https://api.telegram.org/bot{cfg.TELEGRAM_BOT_TOKEN}/sendMessage",
                        json={"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                              "disable_web_page_preview": True}, timeout=20)
    if not r.ok:
        print(f"[telegram] {chat_id}: {r.status_code} {r.text[:200]}")


def send_telegram(tg):
    """ارسال خودکار به همهٔ شناسه‌ها (با کاما جدا). حالت full همهٔ بخش‌ها، حالت short فقط خلاصه."""
    if not (cfg.TELEGRAM_BOT_TOKEN and cfg.TELEGRAM_CHAT_ID):
        return
    msgs = tg["sequence"] if cfg.TELEGRAM_MODE == "full" else [tg["summary"]]
    for chat in [c.strip() for c in cfg.TELEGRAM_CHAT_ID.split(",") if c.strip()]:
        for m in msgs:
            try:
                tg_send(chat, m)
                time.sleep(1.1)
            except Exception as e:  # noqa: BLE001
                print(f"[telegram] failed: {e}")


# ---------------------------------------------------------------- اصلی
def main():
    now = datetime.now(timezone.utc)
    local = now.astimezone(ZoneInfo(cfg.TZ_NAME))
    history = load(DATA / "history.json", {"market": {}, "toman": []})

    # ۱) بازار جهانی
    market = {}
    for key, meta in cfg.MARKET_SYMBOLS.items():
        series, src = fx.market_series(key, meta["symbol"])
        if series:
            history["market"][key] = series[-260:]
        series = history["market"].get(key, [])
        market[key] = {**meta, "source": src or "آخرین دادهٔ ذخیره‌شده",
                       "stats": an.stats([tuple(x) for x in series])}

    # ۲) تومان
    toman = fx.toman_rates()
    if toman and toman.get("usd"):
        history["toman"].append({"date": now.isoformat(), **{k: toman.get(k) for k in
                                                            ("usd", "eur", "coin", "gold18")}})
        history["toman"] = history["toman"][-3000:]
    gold_last = (market["gold"]["stats"] or {}).get("last")
    iran = an.iran_market(gold_last, toman, history["toman"])

    # ۳) اخبار و تحلیلگران
    news = collect_news(now)
    analysts = collect_analysts()
    cnn = collect_cnn(now)
    politics = collect_politics(now, news + cnn)

    # ۴) تحلیل
    go = an.gold_outlook(market["gold"]["stats"], market["dxy"]["stats"], market["us10y"]["stats"])
    report = {
        "title": f"گزارش بازار — {local.strftime('%Y-%m-%d')} — نوبت {slot_name(local)}",
        "generated_utc": now.isoformat(), "generated_local": local.strftime("%Y-%m-%d %H:%M"),
        "tz": cfg.TZ_NAME, "market": market, "iran": iran, "iran_text": an.toman_text(iran),
        "gold_outlook": go, "news": news, "politics": politics, "cnn": cnn, "analysts": analysts,
        "disclaimer": "این تحلیل صرفاً جهت اطلاع است و توصیهٔ مالی برای خرید یا فروش نیست.",
    }
    report["ai_analysis"] = an.gemini_analysis({
        "market": {k: v["stats"] for k, v in market.items()}, "iran": iran, "technical": go,
        "news": [{"title": n["title"], "summary": n["summary"], "source": n["source"]} for n in news],
        "analysts": [{"who": a["analyst"], "headline": a["title"], "date": a["published"][:10]}
                     for a in analysts],
    })

    report["telegram"] = build_telegram(report, cfg.SITE_URL)

    # ۵) ذخیره
    save(DATA / "history.json", history)
    save(DATA / "latest.json", report)
    stamp = local.strftime("%Y-%m-%d-%H%M")
    save(ARCHIVE / f"{stamp}.json", report)
    idx = load(ARCHIVE / "index.json", [])
    idx = [x for x in idx if x["file"] != f"{stamp}.json"]
    idx.insert(0, {"file": f"{stamp}.json", "title": report["title"]})
    for old in idx[400:]:
        (ARCHIVE / old["file"]).unlink(missing_ok=True)
    save(ARCHIVE / "index.json", idx[:400])

    send_telegram(report["telegram"])
    print(f"OK: {report['title']} | news={len(news)} analysts={len(analysts)} "
          f"gold={'yes' if gold_last else 'no'} toman={'yes' if iran else 'no'} "
          f"ai={'yes' if report['ai_analysis'] else 'no'}")


if __name__ == "__main__":
    main()
