"""تنظیمات برنامه — هر چیزی که بخواهی عوض کنی اینجاست."""
import os

# منطقهٔ زمانی نمایش گزارش (پیش‌فرض UTC+3). برای تهران بنویس: Asia/Tehran
TZ_NAME = os.environ.get("TZ_NAME", "Etc/GMT-3")

# کلیدهای اختیاری (در GitHub → Settings → Secrets تعریف می‌شوند)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()      # تحلیل هوشمند رایگان گوگل (اختیاری)
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()  # ارسال به تلگرام (اختیاری)
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()  # چند شناسه را با کاما جدا کن؛ کانال: @channelname
TELEGRAM_MODE = os.environ.get("TELEGRAM_MODE", "full").strip()  # full = همهٔ بخش‌ها، short = فقط خلاصه
SITE_URL = os.environ.get("SITE_URL", "").strip()

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# نمادهای Yahoo Finance
MARKET_SYMBOLS = {
    "gold":   {"symbol": "GC=F",     "name": "طلا (اونس)",        "unit": "$"},
    "silver": {"symbol": "SI=F",     "name": "نقره (اونس)",       "unit": "$"},
    "dxy":    {"symbol": "DX-Y.NYB", "name": "شاخص دلار (DXY)",   "unit": ""},
    "us10y":  {"symbol": "^TNX",     "name": "بازده اوراق ۱۰ ساله آمریکا", "unit": "%"},
    "brent":  {"symbol": "BZ=F",     "name": "نفت برنت",          "unit": "$"},
    "sp500":  {"symbol": "^GSPC",    "name": "شاخص S&P 500",      "unit": ""},
}

# خوراک‌های خبری (RSS) — رایگان و عمومی
NEWS_FEEDS = [
    ("BBC Business",     "https://feeds.bbci.co.uk/news/business/rss.xml", "en"),
    ("BBC World",        "https://feeds.bbci.co.uk/news/world/rss.xml", "en"),
    ("Al Jazeera",       "https://www.aljazeera.com/xml/rss/all.xml", "en"),
    ("CNBC Economy",     "https://www.cnbc.com/id/20910258/device/rss/rss.html", "en"),
    ("CNBC World",       "https://www.cnbc.com/id/100727362/device/rss/rss.html", "en"),
    ("MarketWatch",      "https://feeds.content.dowjones.io/public/rss/mw_topstories", "en"),
    ("WSJ Markets",      "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", "en"),
    ("WSJ World",        "https://feeds.content.dowjones.io/public/rss/RSSWorldNews", "en"),
    ("Financial Times",  "https://www.ft.com/rss/home", "en"),
    ("The Economist",    "https://www.economist.com/finance-and-economics/rss.xml", "en"),
    ("FXStreet",         "https://www.fxstreet.com/rss/news", "en"),
    # رویترز و بلومبرگ خوراک عمومی ندارند؛ از طریق Google News:
    ("Reuters",          "https://news.google.com/rss/search?q=site:reuters.com+(gold+OR+Fed+OR+oil+OR+Iran+OR+dollar)+when:1d&hl=en-US&gl=US&ceid=US:en", "en"),
    ("Bloomberg",        "https://news.google.com/rss/search?q=site:bloomberg.com+(gold+OR+Fed+OR+oil+OR+Iran)+when:1d&hl=en-US&gl=US&ceid=US:en", "en"),
    ("Gold news",        "https://news.google.com/rss/search?q=gold+price+when:1d&hl=en-US&gl=US&ceid=US:en", "en"),
    # فارسی
    ("BBC فارسی",        "https://feeds.bbci.co.uk/persian/rss.xml", "fa"),
    ("اخبار ارز (فارسی)", "https://news.google.com/rss/search?q=%D8%AF%D9%84%D8%A7%D8%B1+%D8%A2%D8%B2%D8%A7%D8%AF+when:1d&hl=fa&gl=IR&ceid=IR:fa", "fa"),
]

# کلمات کلیدی برای امتیازدهی اهمیت خبر
KEYWORDS = {
    "gold": 5, "bullion": 5, "fed ": 4, "federal reserve": 5, "powell": 4, "rate hike": 4,
    "rate cut": 4, "interest rate": 3, "inflation": 3, "cpi": 3, "treasury": 2, "yield": 2,
    "dollar": 3, "iran": 5, "hormuz": 5, "oil": 3, "brent": 3, "opec": 3, "sanction": 4,
    "central bank": 3, "ecb": 2, "china": 2, "tariff": 2, "recession": 3, "gdp": 2,
    "jobs": 2, "payrolls": 3, "war": 3, "israel": 3, "ceasefire": 3, "debt": 2,
    "طلا": 5, "دلار": 5, "سکه": 4, "ارز": 4, "تورم": 3, "تحریم": 4, "بانک مرکزی": 3,
    "نفت": 3, "مذاکره": 3, "بورس": 2, "اقتصاد": 2,
}

# تحلیلگرانی که دنبال می‌شوند (جستجو در Google News، ۷ روز اخیر)
ANALYSTS = [
    ("Goldman Sachs",       '"Goldman Sachs" gold forecast'),
    ("J.P. Morgan",         '"JPMorgan" gold forecast'),
    ("UBS",                 'UBS gold forecast'),
    ("Morgan Stanley",      '"Morgan Stanley" gold'),
    ("Citi",                'Citi gold forecast'),
    ("Bank of America",     '"Bank of America" gold'),
    ("World Gold Council",  '"World Gold Council"'),
    ("Saxo – Ole Hansen",   '"Ole Hansen" gold'),
    ("Ray Dalio",           '"Ray Dalio"'),
    ("Mohamed El-Erian",    '"El-Erian"'),
    ("Nouriel Roubini",     '"Roubini"'),
    ("Kenneth Rogoff",      '"Rogoff"'),
    ("Larry Summers",       '"Larry Summers"'),
]

MAX_NEWS = 14
MAX_ANALYST_ITEMS = 2

# اخبار CNN (بخش جداگانه)
CNN_FEEDS = [
    ("CNN World", "http://rss.cnn.com/rss/edition_world.rss"),
    ("CNN Business", "http://rss.cnn.com/rss/money_news_international.rss"),
    ("CNN Middle East", "http://rss.cnn.com/rss/edition_meast.rss"),
    ("CNN", "https://news.google.com/rss/search?q=site:cnn.com+when:1d&hl=en-US&gl=US&ceid=US:en"),
    ("CNN", "https://news.google.com/rss/search?q=site:cnn.com+(economy+OR+markets+OR+gold+OR+oil+OR+Fed)+when:1d&hl=en-US&gl=US&ceid=US:en"),
    ("CNN", "https://news.google.com/rss/search?q=site:cnn.com+(Iran+OR+Israel+OR+%22Middle+East%22)+when:1d&hl=en-US&gl=US&ceid=US:en"),
]
MAX_CNN = 8
