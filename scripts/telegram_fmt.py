"""ساخت پیام‌های مرتب و بخش‌بندی‌شدهٔ تلگرام از گزارش (HTML تلگرام)."""
import html

from analysis import fa_num

LIMIT = 3800  # سقف تلگرام ۴۰۹۶ کاراکتر است
LINE = "━━━━━━━━━━━━━━"
NUMS = "۰۱۲۳۴۵۶۷۸۹"


def e(s):
    return html.escape(str(s or ""), quote=False)


def n_fa(i):
    return str(i).translate(str.maketrans("0123456789", NUMS))


def arrow(v):
    if v is None:
        return "—"
    return f"{'🟢▲' if v > 0 else '🔴▼' if v < 0 else '⚪'} {fa_num(abs(v), 2)}٪"


def head(icon, title, sub=""):
    return f"{LINE}\n{icon} <b>{title}</b>{f'  <i>{e(sub)}</i>' if sub else ''}\n{LINE}"


def row(label, value):
    return f"▫️ {label}: {value}"


def chunk(parts, header=""):
    """تکه‌ها را طوری کنار هم می‌گذارد که هر پیام از سقف تلگرام بیشتر نشود."""
    out, cur = [], (header + "\n\n") if header else ""
    for p in parts:
        if len(cur) + len(p) + 2 > LIMIT and cur.strip():
            out.append(cur.strip())
            cur = ""
        cur += p + "\n\n"
    if cur.strip():
        out.append(cur.strip())
    return out


def news_item(i, n):
    t = f"<b>{n_fa(i)}. {e(n.get('title_fa') or n['title'])}</b>\n"
    if n.get("lang") == "en":
        if n.get("summary_fa"):
            t += f"{e(n['summary_fa'])}\n"
        en = f"<b>{e(n['title'])}</b>"
        if n.get("summary"):
            en += f"\n“{e(n['summary'])}”"
        t += f"<blockquote>{en}</blockquote>\n"
    elif n.get("summary"):
        t += f"{e(n['summary'])}\n"
    t += f"🔎 {e(n['impact'])}\n"
    t += f'🗞 {e(n["source"])} · <a href="{e(n["link"])}">خبر اصلی، عکس و متن کامل</a>'
    return t


def build(report, site_url=""):
    m, im, go = report["market"], report.get("iran"), report.get("gold_outlook")
    g = (m.get("gold") or {}).get("stats")
    title = report["title"]

    # ---------- ۱) خلاصه
    s = [f"📊 <b>{e(title)}</b>", LINE]
    if g:
        s.append(f"🟡 طلا: <b>{fa_num(g['last'], 1)}</b> دلار  {arrow(g['chg_1d'])}")
    if im:
        s.append(f"💵 دلار آزاد: <b>{fa_num(im['usd'])}</b> تومان")
        if im.get("coin"):
            s.append(f"🪙 سکه امامی: <b>{fa_num(im['coin'])}</b> تومان")
    else:
        s.append("💵 دلار آزاد: در این نوبت دریافت نشد")
    if go:
        s.append(f"📈 جهت کوتاه‌مدت طلا: <b>{go['bias']}</b>")
    top = report.get("news", [])[:3]
    if top:
        s += ["", "📰 <b>مهم‌ترین خبرها:</b>"] + [f"• {e(n.get('title_fa') or n['title'])}" for n in top]
    s += ["", "<b>بخش‌های این گزارش:</b>",
          "🟡 طلا  |  💵 دلار و تومان  |  🪙 سکه و طلای داخلی",
          "🌍 بازارهای جهانی  |  ⚔️ سیاست و جنگ  |  📰 اخبار  |  📺 CNN  |  🧠 تحلیلگران"]
    if site_url:
        s.append(f'\n🌐 <a href="{e(site_url)}">نسخهٔ کامل با نمودار در سایت</a>')
    summary = "\n".join(s)

    # ---------- ۲) طلا (قیمت + تحلیل فنی + سناریوها)
    gl = [head("🟡", "طلا (اونس جهانی)")]
    if g:
        gl += [row("قیمت", f"<b>{fa_num(g['last'], 1)}</b> دلار"),
               row("روزانه", arrow(g["chg_1d"])), row("هفتگی", arrow(g["chg_1w"])),
               row("ماهانه", arrow(g["chg_1m"])), row("از ابتدای سال", arrow(g["chg_ytd"])),
               row("سقف / کف ۵۲ هفته", f"{fa_num(g['hi52'])} / {fa_num(g['lo52'])}")]
    else:
        gl.append("قیمت طلا در این نوبت دریافت نشد.")
    if go:
        lv = go["levels"]
        gl += ["", f"📈 <b>جهت کوتاه‌مدت: {go['bias']}</b>  (امتیاز {fa_num(go['score'], 1)} از -۵ تا +۵)"]
        gl += [f"• {e(r)}" for r in go["reasons"]]
        gl += ["", "<b>سطح‌های کلیدی:</b>",
               row("مقاومت", f"{fa_num(lv['res1'])}  ،  {fa_num(lv['res2'])}"),
               row("حمایت", f"{fa_num(lv['sup1'])}  ،  {fa_num(lv['sup2'])}"),
               "", "<b>سناریوها (۲ تا ۶ هفته):</b>"]
        icons = {"پایه": "⚪", "صعودی": "🟢", "نزولی": "🔴"}
        gl += [f"{icons.get(sc['name'], '•')} <b>{sc['name']} ({fa_num(sc['prob'])}٪)</b>\n{e(sc['text'])}"
               for sc in go["scenarios"]]
    gold = "\n".join(gl)

    # ---------- ۳) دلار و تومان
    tl = [head("💵", "دلار و تومان", "بازار آزاد")]
    if im:
        tl += [row("دلار آزاد", f"<b>{fa_num(im['usd'])}</b> تومان"),
               row("نسبت به نوبت قبل", arrow(im.get("chg_prev"))),
               row("یک هفته", arrow(im.get("chg_1w")))]
        if im.get("eur"):
            tl.append(row("یورو", f"{fa_num(im['eur'])} تومان"))
        tl.append(f"\n<i>منبع: {e(im.get('source'))}</i>")
    else:
        tl.append("نرخ بازار آزاد در این نوبت دریافت نشد.")
    toman = "\n".join(tl)

    # ---------- ۴) سکه و طلای داخلی
    cl = [head("🪙", "سکه و طلای داخلی")]
    if im and (im.get("coin") or im.get("gold18")):
        if im.get("coin"):
            cl.append(row("سکه امامی", f"<b>{fa_num(im['coin'])}</b> تومان"))
            if im.get("coin_intrinsic"):
                cl.append(row("ارزش ذاتی سکه", f"{fa_num(im['coin_intrinsic'])} تومان"))
            if im.get("coin_bubble") is not None:
                cl.append(row("حباب سکه", f"<b>{fa_num(im['coin_bubble'], 1)}٪</b>"))
        if im.get("gold18"):
            cl.append(row("طلای ۱۸ عیار (گرم)", f"<b>{fa_num(im['gold18'])}</b> تومان"))
            if im.get("gold18_bubble") is not None:
                cl.append(row("حباب طلای ۱۸", f"{fa_num(im['gold18_bubble'], 1)}٪"))
        cl.append("\n💡 قیمت طلا و سکه در ایران ≈ اونس جهانی × دلار آزاد + حباب. "
                  "افت اونس می‌تواند با گران شدن دلار خنثی شود.")
    else:
        cl.append("قیمت سکه و طلای داخلی در این نوبت دریافت نشد.")
    coin = "\n".join(cl)

    # ---------- ۵) بازارهای جهانی
    wl = [head("🌍", "بازارهای جهانی")]
    for k in ("dxy", "us10y", "brent", "silver", "sp500"):
        st = (m.get(k) or {}).get("stats")
        if st:
            unit = "٪" if m[k]["unit"] == "%" else ""
            wl.append(row(e(m[k]["name"]),
                          f"<b>{fa_num(st['last'], 2 if k == 'us10y' else 1)}{unit}</b>  "
                          f"روز {arrow(st['chg_1d'])} · هفته {arrow(st['chg_1w'])}"))
    world = "\n".join(wl)

    # ---------- ۶) اخبار، هر دسته جدا
    news_msgs, groups = [], {}
    for n in report.get("news", []):
        groups.setdefault(n["category"], []).append(n)
    icons = {"ایران و منطقه": "🇮🇷", "اقتصاد جهانی": "💹", "نفت و انرژی": "🛢", "سیاست جهانی": "🌐"}
    for cat, items in groups.items():
        news_msgs += chunk([news_item(i, n) for i, n in enumerate(items, 1)],
                           head(icons.get(cat, "📰"), f"اخبار — {e(cat)}"))
    if not news_msgs:
        news_msgs = [head("📰", "اخبار") + "\nدر این نوبت خبری دریافت نشد."]

    # ---------- سیاست و جنگ
    pol = report.get("politics", [])
    pol_parts, last = [], None
    for i, n in enumerate(pol, 1):
        sub = ""
        if n["kind"] != last:
            last = n["kind"]
            sub = ("⚔️ <b>جنگ و درگیری</b>\n\n" if last == "war" else "🏛 <b>سیاست و دیپلماسی</b>\n\n")
        pol_parts.append(sub + news_item(i, n))
    pol_head = head("⚔️", "اخبار سیاسی و جنگ", "منابع معتبر") + \
        "\n<i>BBC، رویترز، AP، الجزیره، نیویورک‌تایمز، گاردین، وال‌استریت ژورنال، فرانس۲۴، NPR، بلومبرگ، ایران اینترنشنال</i>"
    pol_msgs = chunk(pol_parts, pol_head) if pol_parts else [pol_head + "\nدر این نوبت خبر تازه‌ای پیدا نشد."]

    # ---------- ۷) CNN
    cnn_items = report.get("cnn", [])
    cnn_msgs = chunk([news_item(i, n) for i, n in enumerate(cnn_items, 1)], head("📺", "اخبار CNN")) \
        if cnn_items else [head("📺", "اخبار CNN") + "\nدر این نوبت خبر تازه‌ای از CNN دریافت نشد."]

    # ---------- ۸) تحلیلگران
    an_parts, who = [], {}
    for a in report.get("analysts", []):
        who.setdefault(a["analyst"], []).append(a)
    for name, lst in who.items():
        p = f"👤 <b>{e(name)}</b>"
        for a in lst:
            p += (f"\n• {e(a['title_fa'])}\n<blockquote>{e(a['title'])}</blockquote>"
                  f'<a href="{e(a["link"])}">{e(a["source"])}</a> · {e(a["published"][:10])}')
        an_parts.append(p)
    an_head = head("🧠", "دیدگاه تحلیلگران", "۷ روز اخیر") + \
        "\n<i>پیش‌بینی بانک‌ها در ۲۰۲۶ بارها اصلاح شد؛ جهت کلی را ببین، نه عدد دقیق را.</i>"
    an_msgs = chunk(an_parts, an_head) if an_parts else [an_head + "\nموردی پیدا نشد."]

    # ---------- ۹) تحلیل هوشمند (اختیاری) + هشدار
    ana = []
    if report.get("ai_analysis"):
        txt = e(report["ai_analysis"]).replace("### ", "▪️ ").replace("## ", "▪️ ").replace("**", "")
        ana = chunk([x for x in txt.split("\n\n") if x.strip()], head("🤖", "تحلیل هوشمند"))
    end = f"{LINE}\n<i>{e(report['disclaimer'])}</i>\n✅ پایان گزارش {e(title.split('—')[-1].strip())}"
    ana.append(end)

    sequence = [summary, gold, toman, coin, world] + pol_msgs + news_msgs + cnn_msgs + an_msgs + ana
    return {"summary": summary, "gold": gold, "iran": toman + "\n\n" + coin, "toman": toman, "coin": coin,
            "world": world, "news": news_msgs, "politics": pol_msgs, "cnn": cnn_msgs, "analysts": an_msgs,
            "analysis": [gold] + ana, "sequence": sequence}
