"""ساخت پیام‌های مرتب تلگرام: هر بخش در پیام جدا، با عنوان شماره‌دار، درشت و رنگی."""
import html

from analysis import fa_num

LIMIT = 3800  # سقف تلگرام ۴۰۹۶ کاراکتر است
SEP = "\n┄┄┄┄┄┄┄┄┄┄┄┄┄┄\n"


def e(s):
    return html.escape(str(s or ""), quote=False)


def n_fa(i):
    return str(i).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def arrow(v):
    if v is None:
        return "—"
    return f"{'🟢▲' if v > 0 else '🔴▼' if v < 0 else '⚪'} {fa_num(abs(v), 2)}٪"


def row(label, value):
    return f"▫️ {label}: {value}"


def sub(title):
    return f"▶️ <b><u>{title}</u></b>"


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


class Section:
    def __init__(self, key, color, icon, title, parts, note=""):
        self.key, self.color, self.icon, self.title = key, color, icon, title
        self.parts, self.note = parts, note


def render(sec, num, total):
    """یک بخش را به یک یا چند پیام تبدیل می‌کند؛ هر پیام عنوان کامل بخش را دارد."""
    bar = sec.color * 9

    def header(cont):
        t = f"{bar}\n{sec.icon} <b><u>بخش {n_fa(num)} از {n_fa(total)}: {sec.title}</u></b>"
        if cont:
            t += "  <i>(ادامه)</i>"
        t += f"\n{bar}"
        if sec.note and not cont:
            t += f"\n<i>{sec.note}</i>"
        return t + "\n\n"

    footer = f"\n\n{sec.color} <i>پایان بخش {sec.title}</i>"
    msgs, cur, cont = [], header(False), False
    for i, p in enumerate(sec.parts):
        piece = (SEP if i and not cur.endswith("\n\n") else "") + p
        if len(cur) + len(piece) + len(footer) > LIMIT and cur.strip() != header(cont).strip():
            msgs.append(cur.rstrip())
            cont = True
            cur = header(True)
            piece = p
        cur += piece
    msgs.append(cur.rstrip() + footer)
    return msgs


def build(report, site_url=""):
    m, im, go = report["market"], report.get("iran"), report.get("gold_outlook")
    g = (m.get("gold") or {}).get("stats")
    title = report["title"]
    secs = []

    # ---------- طلا
    p = []
    if g:
        p.append("\n".join([row("قیمت", f"<b>{fa_num(g['last'], 1)}</b> دلار"),
                            row("روزانه", arrow(g["chg_1d"])), row("هفتگی", arrow(g["chg_1w"])),
                            row("ماهانه", arrow(g["chg_1m"])), row("از ابتدای سال", arrow(g["chg_ytd"])),
                            row("سقف / کف ۵۲ هفته", f"{fa_num(g['hi52'])} / {fa_num(g['lo52'])}")]))
    else:
        p.append("قیمت طلا در این نوبت دریافت نشد.")
    if go:
        lv = go["levels"]
        p.append(sub("جهت کوتاه‌مدت") + f"\n<b>{go['bias']}</b>  (امتیاز {fa_num(go['score'], 1)} از -۵ تا +۵)\n"
                 + "\n".join(f"• {e(r)}" for r in go["reasons"]))
        p.append(sub("سطح‌های کلیدی") + "\n" + row("مقاومت", f"{fa_num(lv['res1'])}  ،  {fa_num(lv['res2'])}")
                 + "\n" + row("حمایت", f"{fa_num(lv['sup1'])}  ،  {fa_num(lv['sup2'])}"))
        icons = {"پایه": "⚪", "صعودی": "🟢", "نزولی": "🔴"}
        p.append(sub("سناریوها (۲ تا ۶ هفته)") + "\n" + "\n\n".join(
            f"{icons.get(sc['name'], '•')} <b>{sc['name']} — {fa_num(sc['prob'])}٪</b>\n{e(sc['text'])}"
            for sc in go["scenarios"]))
    secs.append(Section("gold", "🟨", "🟡", "طلا (اونس جهانی)", p))

    # ---------- دلار و تومان
    if im:
        lines = [row("دلار آزاد", f"<b>{fa_num(im['usd'])}</b> تومان"),
                 row("نسبت به نوبت قبل", arrow(im.get("chg_prev"))), row("یک هفته", arrow(im.get("chg_1w")))]
        if im.get("eur"):
            lines.append(row("یورو", f"{fa_num(im['eur'])} تومان"))
        p = ["\n".join(lines), f"<i>منبع: {e(im.get('source'))}</i>"]
    else:
        p = ["نرخ بازار آزاد در این نوبت دریافت نشد."]
    secs.append(Section("toman", "🟩", "💵", "دلار و تومان", p, "بازار آزاد"))

    # ---------- سکه و طلای داخلی
    if im and (im.get("coin") or im.get("gold18")):
        lines = []
        if im.get("coin"):
            lines.append(row("سکه امامی", f"<b>{fa_num(im['coin'])}</b> تومان"))
            if im.get("coin_intrinsic"):
                lines.append(row("ارزش ذاتی سکه", f"{fa_num(im['coin_intrinsic'])} تومان"))
            if im.get("coin_bubble") is not None:
                lines.append(row("حباب سکه", f"<b>{fa_num(im['coin_bubble'], 1)}٪</b>"))
        if im.get("gold18"):
            lines.append(row("طلای ۱۸ عیار (گرم)", f"<b>{fa_num(im['gold18'])}</b> تومان"))
            if im.get("gold18_bubble") is not None:
                lines.append(row("حباب طلای ۱۸", f"{fa_num(im['gold18_bubble'], 1)}٪"))
        p = ["\n".join(lines), "💡 قیمت طلا و سکه در ایران ≈ اونس جهانی × دلار آزاد + حباب. "
                               "افت اونس می‌تواند با گران شدن دلار خنثی شود."]
    else:
        p = ["قیمت سکه و طلای داخلی در این نوبت دریافت نشد."]
    secs.append(Section("coin", "🟧", "🪙", "سکه و طلای داخلی", p))

    # ---------- بازارهای جهانی
    lines = []
    for k in ("dxy", "us10y", "brent", "silver", "sp500"):
        st = (m.get(k) or {}).get("stats")
        if st:
            unit = "٪" if m[k]["unit"] == "%" else ""
            lines.append(f"▫️ <b>{e(m[k]['name'])}</b>: {fa_num(st['last'], 2 if k == 'us10y' else 1)}{unit}\n"
                         f"      روز {arrow(st['chg_1d'])} · هفته {arrow(st['chg_1w'])}")
    secs.append(Section("world", "🟦", "🌍", "بازارهای جهانی", ["\n".join(lines) or "داده‌ای دریافت نشد."]))

    # ---------- سیاست و جنگ
    p, last, i = [], None, 0
    for n in report.get("politics", []):
        i += 1
        head = ""
        if n["kind"] != last:
            last = n["kind"]
            head = sub("⚔️ جنگ و درگیری" if last == "war" else "🏛 سیاست و دیپلماسی") + "\n\n"
        p.append(head + news_item(i, n))
    secs.append(Section("politics", "🟥", "⚔️", "اخبار سیاسی و جنگ", p or ["در این نوبت خبر تازه‌ای پیدا نشد."],
                        "BBC، رویترز، AP، الجزیره، نیویورک‌تایمز، گاردین، وال‌استریت ژورنال، فرانس۲۴، NPR، بلومبرگ، ایران اینترنشنال"))

    # ---------- اخبار اقتصادی و بازار
    p, groups = [], {}
    for n in report.get("news", []):
        groups.setdefault(n["category"], []).append(n)
    icons = {"ایران و منطقه": "🇮🇷", "اقتصاد جهانی": "💹", "نفت و انرژی": "🛢", "سیاست جهانی": "🌐"}
    i = 0
    for cat, items in groups.items():
        for j, n in enumerate(items):
            i += 1
            p.append((sub(f"{icons.get(cat, '📰')} {e(cat)}") + "\n\n" if j == 0 else "") + news_item(i, n))
    secs.append(Section("news", "⬜", "📰", "اخبار اقتصادی و بازار", p or ["در این نوبت خبری دریافت نشد."]))

    # ---------- CNN
    p = [news_item(i, n) for i, n in enumerate(report.get("cnn", []), 1)]
    secs.append(Section("cnn", "🟪", "📺", "اخبار CNN", p or ["در این نوبت خبر تازه‌ای از CNN دریافت نشد."]))

    # ---------- تحلیلگران
    p, who = [], {}
    for a in report.get("analysts", []):
        who.setdefault(a["analyst"], []).append(a)
    for name, lst in who.items():
        t = f"👤 <b><u>{e(name)}</u></b>"
        for a in lst:
            t += (f"\n• {e(a['title_fa'])}\n<blockquote>{e(a['title'])}</blockquote>"
                  f'<a href="{e(a["link"])}">{e(a["source"])}</a> · {e(a["published"][:10])}')
        p.append(t)
    secs.append(Section("analysts", "🟫", "🧠", "دیدگاه تحلیلگران", p or ["موردی پیدا نشد."],
                        "۷ روز اخیر — پیش‌بینی بانک‌ها در ۲۰۲۶ بارها اصلاح شد؛ جهت کلی را ببین، نه عدد دقیق را."))

    # ---------- تحلیل هوشمند (اختیاری)
    if report.get("ai_analysis"):
        txt = e(report["ai_analysis"]).replace("### ", "▶️ ").replace("## ", "▶️ ").replace("**", "")
        secs.append(Section("ai", "⬛", "🤖", "تحلیل هوشمند", [x for x in txt.split("\n\n") if x.strip()]))

    total = len(secs)
    rendered = {s.key: render(s, k, total) for k, s in enumerate(secs, 1)}

    # ---------- جلد / خلاصه
    c = [f"📊 <b><u>{e(title)}</u></b>", "━━━━━━━━━━━━━━"]
    if g:
        c.append(f"🟡 طلا: <b>{fa_num(g['last'], 1)}</b> دلار  {arrow(g['chg_1d'])}")
    if im:
        c.append(f"💵 دلار آزاد: <b>{fa_num(im['usd'])}</b> تومان")
        if im.get("coin"):
            c.append(f"🪙 سکه امامی: <b>{fa_num(im['coin'])}</b> تومان")
    else:
        c.append("💵 دلار آزاد: در این نوبت دریافت نشد")
    if go:
        c.append(f"📈 جهت کوتاه‌مدت طلا: <b>{go['bias']}</b>")
    top = (report.get("politics") or [])[:2] + (report.get("news") or [])[:2]
    if top:
        c += ["", "📌 <b>مهم‌ترین خبرها:</b>"] + [f"• {e(n.get('title_fa') or n['title'])}" for n in top]
    c += ["", "📑 <b><u>فهرست بخش‌ها</u></b>"]
    c += [f"{s.color} {n_fa(k)}. {s.title}" for k, s in enumerate(secs, 1)]
    if site_url:
        c.append(f'\n🌐 <a href="{e(site_url)}">نسخهٔ کامل با نمودار در سایت</a>')
    summary = "\n".join(c)

    end = f"━━━━━━━━━━━━━━\n✅ <b>پایان گزارش {e(title.split('—')[-1].strip())}</b>\n<i>{e(report['disclaimer'])}</i>"

    sequence = [summary]
    for s in secs:
        sequence += rendered[s.key]
    sequence.append(end)

    r = rendered
    return {"summary": summary, "gold": r["gold"][0], "toman": r["toman"][0], "coin": r["coin"][0],
            "iran": r["toman"][0] + "\n\n" + r["coin"][0], "world": r["world"][0],
            "politics": r["politics"], "news": r["news"], "cnn": r["cnn"], "analysts": r["analysts"],
            "analysis": r["gold"] + r.get("ai", []) + [end], "sequence": sequence}
