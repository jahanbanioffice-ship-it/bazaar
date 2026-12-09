"""ساخت متن پیام‌های تلگرام از گزارش (HTML تلگرام). هم برای ارسال خودکار و هم برای ربات استفاده می‌شود."""
import html

from analysis import fa_num

LIMIT = 3800  # سقف تلگرام ۴۰۹۶ کاراکتر است


def e(s):
    return html.escape(str(s or ""), quote=False)


def arrow(v):
    if v is None:
        return "—"
    return f"{'🟢▲' if v > 0 else '🔴▼' if v < 0 else '•'} {fa_num(abs(v), 2)}٪"


def chunk(parts, header=""):
    """تکه‌ها را طوری کنار هم می‌گذارد که هر پیام از سقف تلگرام بیشتر نشود."""
    out, cur = [], header
    for p in parts:
        if len(cur) + len(p) + 2 > LIMIT and cur.strip():
            out.append(cur.strip())
            cur = ""
        cur += p + "\n\n"
    if cur.strip():
        out.append(cur.strip())
    return out


def build(report, site_url=""):
    m, im, go = report["market"], report.get("iran"), report.get("gold_outlook")
    g = (m.get("gold") or {}).get("stats")
    link = f'\n\n🌐 <a href="{e(site_url)}">نسخهٔ کامل در سایت</a>' if site_url else ""

    # ---------- طلا و بازار جهانی
    gold = ["🟡 <b>طلا و بازار جهانی</b>"]
    if g:
        gold.append(f"طلا: <b>{fa_num(g['last'], 1)}</b> دلار در اونس\n"
                    f"روزانه {arrow(g['chg_1d'])} | هفتگی {arrow(g['chg_1w'])} | ماهانه {arrow(g['chg_1m'])}\n"
                    f"سقف ۵۲ هفته {fa_num(g['hi52'])} · کف {fa_num(g['lo52'])}")
    for k in ("silver", "dxy", "us10y", "brent", "sp500"):
        s = (m.get(k) or {}).get("stats")
        if s:
            unit = "٪" if m[k]["unit"] == "%" else ""
            gold.append(f"{e(m[k]['name'])}: <b>{fa_num(s['last'], 2 if k == 'us10y' else 1)}{unit}</b>  {arrow(s['chg_1d'])}")
    if go:
        gold.append(f"📈 جهت کوتاه‌مدت (فنی): <b>{go['bias']}</b>\n"
                    f"حمایت {fa_num(go['levels']['sup1'])} · مقاومت {fa_num(go['levels']['res1'])}")
    gold_txt = "\n".join(gold)

    # ---------- ایران
    iran = ["💵 <b>دلار، سکه و طلای داخلی</b>"]
    if im:
        iran.append(f"دلار آزاد: <b>{fa_num(im['usd'])}</b> تومان  (نوبت قبل {arrow(im.get('chg_prev'))} | هفته {arrow(im.get('chg_1w'))})")
        if im.get("eur"):
            iran.append(f"یورو: {fa_num(im['eur'])} تومان")
        if im.get("coin"):
            iran.append(f"سکه امامی: <b>{fa_num(im['coin'])}</b> تومان")
        if im.get("gold18"):
            iran.append(f"طلای ۱۸ (گرم): <b>{fa_num(im['gold18'])}</b> تومان")
    iran += [f"• {e(x)}" for x in report.get("iran_text", [])]
    iran_txt = "\n".join(iran)

    # ---------- خلاصه
    summary = [f"📊 <b>{e(report['title'])}</b>", ""]
    if g:
        summary.append(f"🟡 طلا: <b>{fa_num(g['last'], 1)}</b> $  {arrow(g['chg_1d'])}")
    if im:
        summary.append(f"💵 دلار آزاد: <b>{fa_num(im['usd'])}</b> تومان")
        if im.get("coin"):
            summary.append(f"🪙 سکه امامی: <b>{fa_num(im['coin'])}</b> تومان")
    else:
        summary.append("💵 دلار آزاد: در این نوبت دریافت نشد")
    if go:
        summary.append(f"📈 جهت کوتاه‌مدت طلا: <b>{go['bias']}</b>")
    top = report.get("news", [])[:3]
    if top:
        summary += ["", "📰 <b>مهم‌ترین خبرها:</b>"] + [f"• {e(n['title_fa'] or n['title'])}" for n in top]
    summary_txt = "\n".join(summary) + link

    # ---------- اخبار
    news_parts, cat = [], None
    for n in report.get("news", []):
        p = ""
        if n["category"] != cat:
            cat = n["category"]
            p += f"━━ <b>{e(cat)}</b> ━━\n"
        p += f"<b>{e(n['title_fa'] or n['title'])}</b>\n"
        if n.get("lang") == "en":
            if n.get("summary_fa"):
                p += f"{e(n['summary_fa'])}\n"
            en = f"<b>{e(n['title'])}</b>"
            if n.get("summary"):
                en += f"\n“{e(n['summary'])}”"
            p += f"<blockquote>{en}</blockquote>\n"
        elif n.get("summary"):
            p += f"{e(n['summary'])}\n"
        p += f"🔎 {e(n['impact'])}\n"
        p += f'🗞 {e(n["source"])} · <a href="{e(n["link"])}">خبر اصلی، عکس و متن کامل</a>'
        news_parts.append(p)
    news_msgs = chunk(news_parts, "📰 <b>اخبار مهم</b>\n\n") if news_parts else ["📰 در این نوبت خبری دریافت نشد."]

    # ---------- CNN
    cnn_parts = []
    for n in report.get("cnn", []):
        en = f"<b>{e(n['title'])}</b>" + (f"\n“{e(n['summary'])}”" if n.get("summary") else "")
        cnn_parts.append(f"<b>{e(n['title_fa'] or n['title'])}</b>\n"
                         + (f"{e(n['summary_fa'])}\n" if n.get("summary_fa") else "")
                         + f"<blockquote>{en}</blockquote>\n🔎 {e(n['impact'])}\n"
                         + f'🗞 {e(n["source"])} · <a href="{e(n["link"])}">خبر اصلی، عکس و متن کامل</a>')
    cnn_msgs = chunk(cnn_parts, "📺 <b>اخبار CNN</b>\n\n") if cnn_parts else ["📺 در این نوبت خبر تازه‌ای از CNN دریافت نشد."]

    # ---------- تحلیلگران
    an_parts, who = [], None
    for a in report.get("analysts", []):
        p = ""
        if a["analyst"] != who:
            who = a["analyst"]
            p += f"👤 <b>{e(who)}</b>\n"
        p += (f"{e(a['title_fa'])}\n<blockquote>{e(a['title'])}</blockquote>"
              f'<a href="{e(a["link"])}">{e(a["source"])}</a> · {e(a["published"][:10])}')
        an_parts.append(p)
    an_msgs = chunk(an_parts, "🧠 <b>دیدگاه تحلیلگران (۷ روز اخیر)</b>\n"
                    "<i>پیش‌بینی بانک‌ها در ۲۰۲۶ بارها اصلاح شد؛ جهت کلی را ببین، نه عدد دقیق را.</i>\n\n") \
        if an_parts else ["🧠 موردی پیدا نشد."]

    # ---------- تحلیل
    ana = []
    if go:
        t = [f"📈 <b>تحلیل فنی خودکار طلا</b> — جهت: <b>{go['bias']}</b> (امتیاز {fa_num(go['score'], 1)})"]
        t += [f"• {e(r)}" for r in go["reasons"]]
        lv = go["levels"]
        t.append(f"\nمقاومت‌ها: {fa_num(lv['res1'])} و {fa_num(lv['res2'])}\nحمایت‌ها: {fa_num(lv['sup1'])} و {fa_num(lv['sup2'])}")
        t.append("\n<b>سناریوها (۲ تا ۶ هفته):</b>")
        t += [f"• <b>{s['name']}</b> ({fa_num(s['prob'])}٪): {e(s['text'])}" for s in go["scenarios"]]
        ana.append("\n".join(t))
    ana.append(iran_txt)
    if report.get("ai_analysis"):
        txt = e(report["ai_analysis"]).replace("### ", "▪️ ").replace("## ", "▪️ ").replace("**", "")
        ana += ["🤖 <b>تحلیل هوشمند</b>"] + [x for x in txt.split("\n\n") if x.strip()]
    ana.append(f"<i>{e(report['disclaimer'])}</i>")
    ana_msgs = chunk(ana)

    return {"summary": summary_txt, "gold": gold_txt, "iran": iran_txt,
            "news": news_msgs, "cnn": cnn_msgs, "analysts": an_msgs, "analysis": ana_msgs}
