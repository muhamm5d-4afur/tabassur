import html
from datetime import datetime

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QFont, QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter

import config


def build_html(result, source_text, mode_name):
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td>"
        f"<td align='center'>{('+' if pts > 0 else '')}{pts}</td></tr>"
        for name, pts in result.get("indicators", []))
    tactics = "، ".join(result.get("tactics") or []) or "لا أساليب ضغط نفسية واضحة"
    color = "#b91c1c" if result["score"] >= 65 else \
        "#b45309" if result["score"] >= 38 else "#15803d"
    excerpt = html.escape((source_text or "")[:600])
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""
    <html dir="rtl"><head><meta charset="utf-8"><style>
    body {{ font-family: Cairo, 'Segoe UI', sans-serif; color:#1e293b; }}
    h1 {{ color:#2e1065; font-size:22pt; margin-bottom:2px; }}
    h2 {{ color:#2e1065; font-size:14pt; margin-top:22px; }}
    .sub {{ color:#64748b; font-size:10pt; }}
    .verdict {{ font-size:17pt; font-weight:bold; color:{color}; }}
    table {{ width:98%; border-collapse:collapse; margin-top:8px; }}
    td, th {{ border-bottom:1px solid #e2e8f0; padding:7px 10px; font-size:11pt; }}
    th {{ background:#ede9fe; text-align:right; }}
    .box {{ background:#f5f3ff; border:1px solid #ddd6fe; border-radius:8px;
            padding:12px 16px; font-size:11pt; }}
    .src {{ background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px;
            padding:12px 16px; font-size:10pt; white-space:pre-wrap; }}
    .foot {{ margin-top:28px; color:#94a3b8; font-size:9pt;
             border-top:1px solid #e2e8f0; padding-top:8px; }}
    </style></head><body>
    <h1>{config.APP_NAME} — تقرير فحص</h1>
    <div class="sub">نوع الفحص: {html.escape(mode_name)} &nbsp;|&nbsp; التاريخ: {now}</div>
    <h2>النتيجة</h2>
    <div class="verdict">{html.escape(result['verdict'])} — درجة الخطورة {result['score']}/100</div>
    <h2>الأساليب النفسية المكتشفة</h2>
    <div class="box">{html.escape(tactics)}</div>
    <h2>المؤشرات</h2>
    <table><tr><th>المؤشر</th><th>النقاط</th></tr>{rows}</table>
    <h2>التوصية</h2>
    <div class="box">{html.escape(result.get('recommendation', ''))}</div>
    <h2>النص المفحوص</h2>
    <div class="src">{excerpt}</div>
    <div class="foot">{config.APP_NAME} {config.VERSION} — {config.AUTHOR}
    &nbsp;|&nbsp; النتيجة تقديرية ولا تغني عن التحقق من المصدر الرسمي.</div>
    </body></html>"""


def export_pdf(result, source_text, mode_name, path):
    doc = QTextDocument()
    doc.setDefaultFont(QFont("Cairo", 11))
    doc.setHtml(build_html(result, source_text, mode_name))
    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(path)
    printer.setPageSize(QPageSize(QPageSize.A4))
    printer.setPageMargins(QMarginsF(16, 16, 16, 16), QPageLayout.Millimeter)
    doc.print_(printer)
    return path
