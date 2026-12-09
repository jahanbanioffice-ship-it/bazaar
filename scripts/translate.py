"""ترجمهٔ رایگان انگلیسی به فارسی (بدون کلید)."""
import time

from fetchers import SESSION

_cache = {}


def _google(text):
    r = SESSION.get("https://translate.googleapis.com/translate_a/single",
                    params={"client": "gtx", "sl": "en", "tl": "fa", "dt": "t", "q": text},
                    timeout=20)
    r.raise_for_status()
    return "".join(part[0] for part in r.json()[0] if part and part[0])


def _mymemory(text):
    r = SESSION.get("https://api.mymemory.translated.net/get",
                    params={"q": text[:480], "langpair": "en|fa"}, timeout=20)
    r.raise_for_status()
    return r.json()["responseData"]["translatedText"]


def to_fa(text):
    text = (text or "").strip()
    if not text:
        return ""
    if text in _cache:
        return _cache[text]
    for fn in (_google, _mymemory):
        try:
            out = fn(text)
            if out:
                _cache[text] = out
                time.sleep(0.3)
                return out
        except Exception as e:  # noqa: BLE001
            print(f"[translate] {fn.__name__} failed: {e}")
    return ""
