import os

from PIL import Image
from PIL.ExifTags import TAGS

GENERATOR_HINTS = [
    "stable diffusion", "midjourney", "dall-e", "dalle", "comfyui",
    "automatic1111", "invokeai", "novelai", "firefly", "imagen",
    "flux", "sdxl", "parameters", "prompt", "negative prompt",
    "steps:", "sampler", "cfg scale", "seed:",
]
CAMERA_HINTS = ["make", "model", "datetimeoriginal", "exposuretime",
                "fnumber", "isospeedratings", "focallength", "lensmodel"]


def check_image(path):
    notes = []
    points = 0
    try:
        img = Image.open(path)
        img.load()
    except Exception:
        return {"ok": False, "score": 0, "verdict": "تعذر قراءة الصورة",
                "indicators": [("الملف ليس صورة صالحة أو تالف", 0)],
                "recommendation": "جرّب ملفًا آخر بصيغة JPG أو PNG."}

    fmt = img.format or "?"
    w, h = img.size
    size_kb = os.path.getsize(path) / 1024

    text_chunks = {}
    if hasattr(img, "text"):
        try:
            text_chunks = dict(img.text)
        except Exception:
            text_chunks = {}
    for k, v in (img.info or {}).items():
        if isinstance(v, (str, bytes)):
            text_chunks.setdefault(k, v if isinstance(v, str) else v.decode("utf-8", "ignore"))

    blob = " ".join(f"{k} {v}" for k, v in text_chunks.items()).lower()
    found = [hint for hint in GENERATOR_HINTS if hint in blob]
    if found:
        points += 45
        notes.append((f"بيانات وصفية تشير إلى أدوات توليد صور ({', '.join(found[:3])})", 45))

    exif = {}
    try:
        raw = img.getexif()
        for tag_id, value in raw.items():
            exif[TAGS.get(tag_id, str(tag_id)).lower()] = value
    except Exception:
        exif = {}
    camera = [k for k in CAMERA_HINTS if k in exif]
    if camera:
        points -= 20
        notes.append(("توجد بيانات كاميرا في الصورة (طراز/إعدادات تصوير)", -20))
    elif fmt in ("JPEG", "JPG"):
        points += 15
        notes.append(("صورة JPEG بلا أي بيانات كاميرا، وهو أمر غير معتاد لصورة ملتقطة مباشرة", 15))

    software = str(text_chunks.get("Software", "") or exif.get("software", "")).strip()
    if software:
        notes.append((f"حقل البرنامج المستخدم: {software[:60]}", 5))
        points += 5

    if w == h and w in (512, 768, 1024, 2048):
        points += 10
        notes.append((f"أبعاد مربعة قياسية شائعة في الصور المولّدة ({w}×{h})", 10))
    if size_kb < 40 and w * h > 700_000:
        points += 8
        notes.append(("حجم ملف صغير جدًا مقارنة بالأبعاد", 8))
    if not notes:
        notes.append(("لا مؤشرات واضحة في البيانات الوصفية", 0))

    score = max(0, min(100, points + 10))
    if score >= 55:
        verdict = "مؤشرات قوية على التوليد"
        rec = "تعامل معها على أنها مولّدة غالبًا، وتحقق من المصدر قبل النشر أو الاعتماد عليها."
    elif score >= 30:
        verdict = "مؤشرات محتملة"
        rec = "لا دليل قاطع هنا. راجع المصدر الأصلي واطلب الصورة الخام إن كان الأمر مهمًا."
    else:
        verdict = "لا مؤشرات توليد واضحة"
        rec = "البيانات الوصفية لا تثير الشك، لكن هذا وحده لا يثبت أنها حقيقية."

    return {"ok": True, "score": score, "verdict": verdict,
            "indicators": notes, "tactics": [],
            "recommendation": rec,
            "meta": f"{fmt} — {w}×{h} — {size_kb:.0f} KB"}
