import re
from urllib.parse import urlparse

from model import get_model

TACTICS = {
    "الاستعجال": [
        "فورًا", "فورا", "الآن", "عاجل", "خلال ساعة", "خلال 24 ساعة",
        "قبل انتهاء", "آخر فرصة", "ينتهي اليوم", "urgent", "immediately",
        "act now", "within 24 hours", "expires today", "last chance",
        "hemen", "acil", "son şans", "bugün bitiyor", "24 saat içinde",
    ],
    "التخويف": [
        "سيتم إغلاق", "سيُغلق", "حسابك مهدد", "نشاط مشبوه", "سيتم حظر",
        "إجراء قانوني", "غرامة", "account will be closed", "suspended",
        "suspicious activity", "legal action", "hesabınız kapatılacak",
        "şüpheli işlem", "yasal işlem", "ceza",
    ],
    "ادعاء السلطة": [
        "البنك المركزي", "إدارة البنك", "قسم الأمن", "الدعم الفني",
        "وزارة", "الشرطة", "security department", "bank team",
        "official notice", "güvenlik birimi", "banka yönetimi", "resmi bildirim",
    ],
    "الطمع والإغراء": [
        "ربحت", "جائزة", "مبروك", "هدية مجانية", "اربح", "مبلغ مجاني",
        "you won", "prize", "free gift", "congratulations", "kazandınız",
        "ödül", "ücretsiz hediye", "tebrikler",
    ],
    "إثارة الفضول": [
        "لن تصدق", "شاهد ماذا حدث", "سرّي", "تم اختيارك",
        "you won't believe", "secret", "you were selected",
        "inanamayacaksınız", "gizli", "seçildiniz",
    ],
}

CREDENTIAL_WORDS = [
    "كلمة السر", "كلمة المرور", "رمز التحقق", "رمز التأكيد", "رقم البطاقة",
    "الرقم السري", "password", "verification code", "otp", "pin code",
    "card number", "cvv", "şifre", "doğrulama kodu", "kart numarası",
]
PAYMENT_WORDS = [
    "ادفع", "رسوم", "حوّل المبلغ", "بطاقة هدية", "pay now", "payment fee",
    "gift card", "wire transfer", "ödeme yapın", "ücret", "hediye kartı",
]
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "rb.gy", "cutt.ly",
              "shorturl.at", "is.gd", "ow.ly", "rebrand.ly"}
RISKY_TLD = {".xyz", ".top", ".click", ".buzz", ".work", ".loan", ".win",
             ".gq", ".ml", ".cf", ".tk", ".zip", ".mov", ".icu"}
BRANDS = ["paypal", "amazon", "apple", "microsoft", "google", "netflix",
          "facebook", "instagram", "whatsapp", "binance", "dhl", "fedex",
          "ziraat", "garanti", "akbank", "shamcash", "syriatel", "mtn"]


def find_urls(text):
    return re.findall(r"(?:https?://|www\.)[^\s<>()\"']+", text, re.I)


def url_indicators(url):
    out = []
    raw = url if "://" in url else "http://" + url
    try:
        p = urlparse(raw)
    except Exception:
        return [("رابط بصيغة غير سليمة", 10)]
    host = (p.hostname or "").lower()
    if not host:
        return out
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        out.append(("الرابط يستخدم عنوان IP بدل اسم نطاق", 22))
    if host.startswith("xn--") or ".xn--" in host:
        out.append(("نطاق بصيغة Punycode قد يخفي حروفًا مشابهة", 16))
    if host in SHORTENERS:
        out.append(("رابط مختصر يخفي الوجهة الحقيقية", 14))
    for tld in RISKY_TLD:
        if host.endswith(tld):
            out.append((f"امتداد نطاق يكثر استعماله في الاحتيال ({tld})", 10))
            break
    if "@" in url.split("://", 1)[-1].split("/")[0]:
        out.append(("وجود @ في الرابط قد يخفي النطاق الحقيقي", 20))
    parts = host.split(".")
    if len(parts) >= 4:
        out.append(("نطاقات فرعية كثيرة توحي بموقع رسمي", 10))
    if p.scheme == "http" and "://" in url:
        out.append(("رابط غير مشفر (http)", 6))
    core = parts[-2] if len(parts) >= 2 else host
    for brand in BRANDS:
        if brand in host and core != brand:
            out.append((f"اسم علامة معروفة ({brand}) داخل نطاق لا يعود لها", 22))
            break
        if core != brand and brand in core.replace("-", "") and len(core) > len(brand):
            out.append((f"نطاق يشبه اسم علامة معروفة ({brand})", 16))
            break
    if len(host) > 32:
        out.append(("نطاق طويل بشكل غير معتاد", 6))
    if host.count("-") >= 3:
        out.append(("شرطات كثيرة في اسم النطاق", 6))
    return out


def email_indicators(text):
    out = []
    low = text.lower()
    from_m = re.search(r"from:\s*(.+)", low)
    reply_m = re.search(r"reply-to:\s*(.+)", low)
    if from_m and reply_m:
        def domain(s):
            m = re.search(r"@([\w.-]+)", s)
            return m.group(1) if m else ""
        if domain(from_m.group(1)) and domain(reply_m.group(1)) and \
                domain(from_m.group(1)) != domain(reply_m.group(1)):
            out.append(("نطاق الرد Reply-To يختلف عن نطاق المرسل From", 20))
    m = re.search(r"from:\s*([^<\n]+)<([^>\n]+)>", low)
    if m:
        name, addr = m.group(1), m.group(2)
        for brand in BRANDS:
            if brand in name and brand not in addr:
                out.append((f"اسم المرسل يوحي بـ{brand} لكن عنوانه من نطاق آخر", 20))
                break
    if re.search(r"[\w.+-]+@(?:gmail|yahoo|hotmail|outlook)\.", low) and \
            any(b in low for b in BRANDS):
        out.append(("رسالة تدّعي جهة رسمية لكنها من بريد مجاني عام", 14))
    return out


def analyze(text, mode="message", sensitivity=50):
    text = (text or "").strip()
    indicators = []
    tactics = []
    low = text.lower()

    for tactic, words in TACTICS.items():
        hits = [w for w in words if w in low]
        if hits:
            tactics.append(tactic)
            indicators.append((f"أسلوب {tactic}: «{hits[0]}»", min(8 + 3 * len(hits), 16)))

    cred = [w for w in CREDENTIAL_WORDS if w in low]
    if cred:
        indicators.append((f"طلب بيانات حساسة: «{cred[0]}»", 24))
    pay = [w for w in PAYMENT_WORDS if w in low]
    if pay:
        indicators.append((f"طلب دفع أو رسوم: «{pay[0]}»", 14))

    urls = find_urls(text)
    if mode == "link" and text and not urls:
        urls = [text.split()[0]]
    for url in urls[:3]:
        indicators.extend(url_indicators(url))
    if urls and (cred or pay):
        indicators.append(("رابط مرفق مع طلب بيانات أو دفع", 12))

    if mode == "email":
        indicators.extend(email_indicators(text))

    if text.count("!") >= 3:
        indicators.append(("علامات تعجب مفرطة للضغط على القارئ", 5))
    letters = [c for c in text if c.isalpha() and c.isascii()]
    if len(letters) > 25 and sum(c.isupper() for c in letters) / len(letters) > 0.6:
        indicators.append(("نص مكتوب بأحرف كبيرة بشكل مفرط", 5))

    prob = get_model().scam_probability(text)
    rule_score = sum(p for _, p in indicators)
    if mode == "link":
        score = round(0.85 * min(rule_score, 100) + 0.15 * prob * 100)
    else:
        score = round(0.55 * min(rule_score, 100) + 0.45 * prob * 100)
    score = max(0, min(100, score))

    shift = (50 - sensitivity) // 5
    danger_at = 65 + shift
    suspect_at = 38 + shift
    if score >= danger_at:
        verdict = "خطير"
        rec = "لا تضغط أي رابط ولا ترسل أي رمز أو مبلغ. تواصل مع الجهة عبر رقمها أو موقعها الرسمي الذي تعرفه بنفسك، ثم احذف الرسالة وبلّغ عنها."
    elif score >= suspect_at:
        verdict = "مشبوه"
        rec = "توقف قبل أي خطوة. تحقق من المرسل عبر قناة رسمية مستقلة، ولا تدخل بياناتك من الرابط المرفق."
    else:
        verdict = "آمن غالبًا"
        rec = "لا مؤشرات قوية على الاحتيال، لكن يبقى الحذر واجبًا مع أي طلب لبيانات أو دفع."

    if not indicators:
        indicators.append(("لا مؤشرات احتيال واضحة في النص", 0))

    return {"score": score, "verdict": verdict, "indicators": indicators,
            "tactics": tactics, "recommendation": rec,
            "model_prob": round(prob * 100)}
