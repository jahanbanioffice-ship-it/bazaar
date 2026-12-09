"""تحلیل خودکار: شاخص‌های فنی، سناریوها، حباب سکه و (اختیاری) تحلیل هوشمند Gemini."""
import json
import statistics

from config import GEMINI_API_KEY, GEMINI_MODEL
from fetchers import SESSION

OZ = 31.1035                 # گرم در هر اونس تروی
EMAMI_PURE_GOLD = 7.3197     # گرم طلای خالص در سکه امامی (۸٫۱۳۳ گرم × ۰٫۹)


def fa_num(x, digits=0):
    if x is None:
        return "—"
    s = f"{x:,.{digits}f}"
    return s.translate(str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫"))


def pct(a, b):
    return (a / b - 1) * 100 if a is not None and b else None


def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def rsi(vals, n=14):
    if len(vals) <= n:
        return None
    gains, losses = [], []
    for a, b in zip(vals[-n - 1:-1], vals[-n:]):
        d = b - a
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    ag, al = sum(gains) / n, sum(losses) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def stats(series):
    """series: [(date, close)] → دیکشنری شاخص‌ها."""
    if not series:
        return None
    v = [c for _, c in series]
    last = v[-1]

    def back(n):
        return v[-1 - n] if len(v) > n else None
    ytd_base = next((c for d, c in series if d[:4] == series[-1][0][:4]), None)
    rets = [b / a - 1 for a, b in zip(v[-21:-1], v[-20:])] if len(v) > 21 else []
    return {
        "last": last, "date": series[-1][0],
        "chg_1d": pct(last, back(1)), "chg_1w": pct(last, back(5)),
        "d_1w": (last - back(5)) if back(5) is not None else None,
        "chg_1m": pct(last, back(21)), "chg_ytd": pct(last, ytd_base),
        "sma20": sma(v, 20), "sma50": sma(v, 50), "sma200": sma(v, 200),
        "rsi14": rsi(v), "hi20": max(v[-20:]), "lo20": min(v[-20:]),
        "hi60": max(v[-60:]), "lo60": min(v[-60:]),
        "hi52": max(v[-252:]), "lo52": min(v[-252:]),
        "vol20": statistics.pstdev(rets) * (252 ** 0.5) * 100 if rets else None,
    }


def gold_outlook(g, dxy, y10):
    """امتیازدهی ساده و شفاف + سه سناریو با احتمال."""
    if not g:
        return None
    score, reasons = 0.0, []
    if g["sma50"]:
        if g["last"] > g["sma50"]:
            score += 1
            reasons.append("قیمت بالای میانگین ۵۰ روزه است (روند کوتاه‌مدت مثبت).")
        else:
            score -= 1
            reasons.append("قیمت زیر میانگین ۵۰ روزه است (روند کوتاه‌مدت منفی).")
    if g["sma50"] and g["sma200"]:
        if g["sma50"] > g["sma200"]:
            score += 1
            reasons.append("میانگین ۵۰ روزه بالای ۲۰۰ روزه است (روند میان‌مدت صعودی).")
        else:
            score -= 1
            reasons.append("میانگین ۵۰ روزه زیر ۲۰۰ روزه است (روند میان‌مدت نزولی).")
    r = g["rsi14"]
    if r is not None:
        if r >= 70:
            score -= 1
            reasons.append(f"RSI برابر {fa_num(r)} است؛ بازار اشباع خرید است و احتمال اصلاح بالاست.")
        elif r <= 30:
            score += 1
            reasons.append(f"RSI برابر {fa_num(r)} است؛ بازار اشباع فروش است و احتمال برگشت وجود دارد.")
        else:
            reasons.append(f"RSI برابر {fa_num(r)} و در محدودهٔ خنثی است.")
    if g["chg_1w"] is not None:
        score += 0.5 if g["chg_1w"] > 0 else -0.5
    if dxy and dxy["chg_1w"] is not None:
        if dxy["chg_1w"] < -0.5:
            score += 1
            reasons.append("دلار جهانی در هفتهٔ گذشته ضعیف شده که به نفع طلاست.")
        elif dxy["chg_1w"] > 0.5:
            score -= 1
            reasons.append("دلار جهانی در هفتهٔ گذشته قوی شده که به ضرر طلاست.")
    if y10 and y10.get("d_1w") is not None:
        d = y10["d_1w"]
        if d < -0.1:
            score += 1
            reasons.append("بازده اوراق ۱۰ ساله آمریکا پایین آمده؛ هزینهٔ نگهداری طلا کمتر شده.")
        elif d > 0.1:
            score -= 1
            reasons.append("بازده اوراق ۱۰ ساله آمریکا بالا رفته؛ فشار بر طلا بیشتر شده.")

    bull = max(10, min(55, round(25 + 5 * score)))
    bear = max(10, min(55, round(25 - 5 * score)))
    base = 100 - bull - bear
    last = g["last"]
    res1, sup1 = g["hi20"], g["lo20"]
    res2 = max(g["hi60"], last * 1.05)
    sup2 = min(g["lo60"], last * 0.95)
    if score >= 1.5:
        bias = "صعودی"
    elif score <= -1.5:
        bias = "نزولی"
    else:
        bias = "خنثی / نوسانی"
    return {
        "score": round(score, 1), "bias": bias, "reasons": reasons,
        "levels": {"res1": res1, "res2": res2, "sup1": sup1, "sup2": sup2},
        "scenarios": [
            {"name": "پایه", "prob": base,
             "text": f"نوسان بین {fa_num(sup1)} و {fa_num(res1)} دلار در چند هفتهٔ آینده."},
            {"name": "صعودی", "prob": bull,
             "text": f"عبور از {fa_num(res1)} و حرکت به سمت {fa_num(res2)} دلار؛ "
                     "محرک: ضعیف شدن دلار، افت بازده اوراق یا لحن ملایم فدرال رزرو."},
            {"name": "نزولی", "prob": bear,
             "text": f"شکست {fa_num(sup1)} و افت به سمت {fa_num(sup2)} دلار؛ "
                     "محرک: تورم داغ آمریکا، افزایش بیشتر نرخ بهره یا فروش صندوق‌ها."},
        ],
    }


def iran_market(gold_usd, toman, toman_hist):
    """ارزش ذاتی سکه و طلای ۱۸ و حباب، و تغییرات دلار."""
    if not toman or not toman.get("usd"):
        return None
    usd = toman["usd"]
    out = {"usd": usd, "eur": toman.get("eur"), "coin": toman.get("coin"),
           "gold18": toman.get("gold18"), "source": toman.get("source")}
    prev = [h for h in toman_hist if h.get("usd")]
    if len(prev) >= 2:
        out["chg_prev"] = pct(usd, prev[-2]["usd"])
    week = [h for h in prev if h["date"] <= _days_ago(prev[-1]["date"], 7)]
    if week:
        out["chg_1w"] = pct(usd, week[-1]["usd"])
    if gold_usd:
        coin_val = gold_usd / OZ * EMAMI_PURE_GOLD * usd
        g18_val = gold_usd / OZ * 0.75 * usd
        out["coin_intrinsic"] = coin_val
        out["gold18_intrinsic"] = g18_val
        out["coin_bubble"] = pct(toman.get("coin"), coin_val)
        out["gold18_bubble"] = pct(toman.get("gold18"), g18_val)
        out["implied_usd_from_gold18"] = (toman["gold18"] / (gold_usd / OZ * 0.75)
                                          if toman.get("gold18") else None)
    return out


def _days_ago(iso_dt, n):
    from datetime import datetime, timedelta
    return (datetime.fromisoformat(iso_dt) - timedelta(days=n)).isoformat()


def toman_text(im):
    if not im:
        return ["نرخ بازار آزاد در این نوبت دریافت نشد (احتمالاً سایت منبع از خارج ایران در دسترس نبود)."]
    t = [f"دلار بازار آزاد: {fa_num(im['usd'])} تومان (منبع: {im['source']})."]
    if im.get("chg_prev") is not None:
        t.append(f"تغییر نسبت به نوبت قبل: {fa_num(im['chg_prev'], 2)}٪.")
    if im.get("chg_1w") is not None:
        t.append(f"تغییر یک هفته: {fa_num(im['chg_1w'], 2)}٪.")
    if im.get("coin_bubble") is not None:
        b = im["coin_bubble"]
        lvl = ("بالا" if b > 15 else "متوسط" if b > 5 else "کم" if b >= 0
               else "منفی — قیمت بازار زیر ارزش ذاتی است؛ احتمالاً نرخ دلار یا قیمت سکه به‌روز نیست")
        t.append(f"ارزش ذاتی سکه امامی با اونس و دلار فعلی حدود {fa_num(im['coin_intrinsic'])} تومان است؛ "
                 f"حباب سکه {fa_num(b, 1)}٪ ({lvl}).")
    if im.get("gold18_bubble") is not None:
        t.append(f"حباب طلای ۱۸ عیار نسبت به ارزش جهانی: {fa_num(im['gold18_bubble'], 1)}٪.")
    t.append("قیمت طلا و سکه در ایران ≈ قیمت اونس × نرخ دلار آزاد + حباب. "
             "پس افت اونس می‌تواند با گران شدن دلار خنثی شود؛ هر دو را با هم ببین.")
    return t


# ---------------------------------------------------------------- Gemini (اختیاری، رایگان)
def gemini_analysis(payload):
    if not GEMINI_API_KEY:
        return None
    prompt = (
        "تو یک تحلیلگر ارشد بازار طلا و ارز هستی. بر اساس داده‌ها، اخبار و نظرات تحلیلگران زیر "
        "یک تحلیل دقیق و حرفه‌ای به زبان فارسی بنویس. ساختار: "
        "۱) جمع‌بندی در ۳ جمله ۲) عوامل اصلی طلا (بازده واقعی، دلار، تورم و نفت، فدرال رزرو، "
        "بانک‌های مرکزی، ژئوپلیتیک) ۳) سه سناریو برای ۲ تا ۶ هفتهٔ آینده با احتمال (جمع ۱۰۰٪) و محرک هر کدام "
        "۴) تحلیل دلار به تومان و اثر بر سکه و طلای داخلی ۵) رویدادهای مهم پیش رو. "
        "فقط از اطلاعات داده‌شده استفاده کن و چیزی از خودت اختراع نکن. "
        "در پایان بنویس که این توصیهٔ مالی نیست. خروجی را با تیترهای ### بنویس.\n\n"
        + json.dumps(payload, ensure_ascii=False)[:30000]
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        r = SESSION.post(url, params={"key": GEMINI_API_KEY}, timeout=120,
                         json={"contents": [{"parts": [{"text": prompt}]}]})
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip() or None
    except Exception as e:  # noqa: BLE001
        print(f"[gemini] failed: {e}")
        return None
