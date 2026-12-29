import json
import os
import sys
from datetime import datetime

from PySide6.QtCore import Qt, QStandardPaths
from PySide6.QtGui import QAction, QFont, QFontDatabase, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QSlider, QTabWidget, QVBoxLayout, QWidget,
)

import config
from analyzer import analyze
from image_check import check_image
from model import resource_path
from report import export_pdf

MODES = [("message", "رسالة"), ("email", "بريد إلكتروني"),
         ("link", "رابط"), ("image", "صورة")]
PLACEHOLDERS = {
    "message": "الصق نص الرسالة المشبوهة هنا…",
    "email": "الصق نص البريد الإلكتروني هنا، وإن توفرت الترويسات From و Reply-To ألصقها أيضًا…",
    "link": "الصق الرابط هنا…",
}


def data_dir():
    path = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    os.makedirs(path, exist_ok=True)
    return path


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{config.APP_NAME} — كاشف التصيّد والهندسة الاجتماعية")
        self.resize(1180, 830)
        self.setMinimumSize(960, 700)
        icon = resource_path(os.path.join("assets", "icon.png"))
        if os.path.exists(icon):
            self.setWindowIcon(QIcon(icon))
        self.settings = self.load_json("settings.json",
                                       {"theme": "dark", "sensitivity": 50})
        self.history = self.load_json("history.json", [])
        self.last_result = None
        self.last_source = ""
        self.last_mode_name = ""
        self.image_path = ""
        self.build_ui()
        self.apply_theme(self.settings["theme"])
        self.refresh_history()
        self.statusBar().showMessage("جاهز — يعمل محليًا دون اتصال")

    def load_json(self, name, default):
        try:
            with open(os.path.join(data_dir(), name), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def save_json(self, name, value):
        with open(os.path.join(data_dir(), name), "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=1)

    def build_ui(self):
        self.build_menus()
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 16, 22, 14)
        outer.setSpacing(14)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel(config.APP_NAME)
        title.setObjectName("appTitle")
        subtitle = QLabel("كاشف التصيّد والهندسة الاجتماعية — رسائل وبريد وروابط وصور")
        subtitle.setObjectName("muted")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        self.theme_btn = QPushButton("الوضع الفاتح")
        self.theme_btn.clicked.connect(self.toggle_theme)
        header.addWidget(self.theme_btn)
        outer.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(16)
        body.addWidget(self.build_input_panel(), 3)
        body.addWidget(self.build_result_panel(), 2)
        outer.addLayout(body, 1)
        self.setCentralWidget(root)

    def build_menus(self):
        file_menu = self.menuBar().addMenu("ملف")
        act_export = QAction("تصدير تقرير PDF", self)
        act_export.setShortcut(QKeySequence("Ctrl+E"))
        act_export.triggered.connect(self.export_report)
        file_menu.addAction(act_export)
        act_quit = QAction("خروج", self)
        act_quit.setShortcut(QKeySequence("Ctrl+Q"))
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        view_menu = self.menuBar().addMenu("عرض")
        act_theme = QAction("تبديل المظهر", self)
        act_theme.setShortcut(QKeySequence("Ctrl+T"))
        act_theme.triggered.connect(self.toggle_theme)
        view_menu.addAction(act_theme)

        help_menu = self.menuBar().addMenu("مساعدة")
        act_about = QAction("حول البرنامج", self)
        act_about.triggered.connect(self.show_about)
        help_menu.addAction(act_about)

    def build_input_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(18, 14, 18, 16)
        lay.setSpacing(12)

        self.tabs = QTabWidget()
        self.inputs = {}
        for mode, label in MODES:
            page = QWidget()
            page_lay = QVBoxLayout(page)
            page_lay.setContentsMargins(2, 10, 2, 2)
            if mode == "image":
                self.image_label = QLabel("لم تختر صورة بعد")
                self.image_label.setAlignment(Qt.AlignCenter)
                self.image_label.setObjectName("imageBox")
                self.image_label.setMinimumHeight(230)
                page_lay.addWidget(self.image_label, 1)
                pick = QPushButton("اختيار صورة…")
                pick.clicked.connect(self.pick_image)
                page_lay.addWidget(pick)
                note = QLabel("فحص مؤشرات البيانات الوصفية فقط، وليس إثباتًا قاطعًا.")
                note.setObjectName("muted")
                note.setWordWrap(True)
                page_lay.addWidget(note)
            else:
                edit = QPlainTextEdit()
                edit.setPlaceholderText(PLACEHOLDERS[mode])
                self.inputs[mode] = edit
                page_lay.addWidget(edit, 1)
            self.tabs.addTab(page, label)
        history_page = QWidget()
        h_lay = QVBoxLayout(history_page)
        h_lay.setContentsMargins(2, 10, 2, 2)
        self.history_list = QListWidget()
        h_lay.addWidget(self.history_list, 1)
        h_btns = QHBoxLayout()
        del_btn = QPushButton("حذف المحدد")
        del_btn.clicked.connect(self.delete_history_item)
        clear_btn = QPushButton("مسح السجل")
        clear_btn.clicked.connect(self.clear_history)
        h_btns.addWidget(del_btn)
        h_btns.addWidget(clear_btn)
        h_lay.addLayout(h_btns)
        self.tabs.addTab(history_page, "السجل")
        lay.addWidget(self.tabs, 1)

        ex_row = QHBoxLayout()
        ex_row.addWidget(QLabel("جرّب مثالًا:"))
        self.examples_box = QComboBox()
        self.examples = self.load_examples()
        self.examples_box.addItem("— اختر مثالًا —")
        for ex in self.examples:
            self.examples_box.addItem(ex["title"])
        self.examples_box.currentIndexChanged.connect(self.load_example)
        ex_row.addWidget(self.examples_box, 1)
        lay.addLayout(ex_row)

        sens_row = QHBoxLayout()
        sens_row.addWidget(QLabel("حساسية الكشف:"))
        self.sens_slider = QSlider(Qt.Horizontal)
        self.sens_slider.setRange(0, 100)
        self.sens_slider.setValue(self.settings["sensitivity"])
        self.sens_label = QLabel(str(self.settings["sensitivity"]))
        self.sens_slider.valueChanged.connect(self.sensitivity_changed)
        sens_row.addWidget(self.sens_slider, 1)
        sens_row.addWidget(self.sens_label)
        lay.addLayout(sens_row)

        self.analyze_btn = QPushButton("افحص الآن")
        self.analyze_btn.setObjectName("primary")
        self.analyze_btn.setShortcut(QKeySequence("Ctrl+Return"))
        self.analyze_btn.clicked.connect(self.run_analysis)
        lay.addWidget(self.analyze_btn)
        return panel

    def build_result_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(7)

        head = QLabel("نتيجة الفحص")
        head.setObjectName("sectionTitle")
        lay.addWidget(head)

        score_row = QHBoxLayout()
        self.score_label = QLabel("—")
        self.score_label.setObjectName("score")
        self.verdict_label = QLabel("بانتظار الفحص")
        self.verdict_label.setObjectName("verdict")
        score_row.addWidget(self.score_label)
        score_row.addWidget(self.verdict_label)
        score_row.addStretch()
        lay.addLayout(score_row)

        self.score_bar = QProgressBar()
        self.score_bar.setRange(0, 100)
        self.score_bar.setTextVisible(False)
        lay.addWidget(self.score_bar)

        self.model_label = QLabel("")
        self.model_label.setObjectName("muted")
        self.model_label.setWordWrap(True)
        lay.addWidget(self.model_label)

        tactics_head = QLabel("الأساليب النفسية المكتشفة")
        tactics_head.setObjectName("sectionTitle")
        lay.addWidget(tactics_head)
        self.tactics_label = QLabel("—")
        self.tactics_label.setWordWrap(True)
        lay.addWidget(self.tactics_label)

        ind_head = QLabel("المؤشرات")
        ind_head.setObjectName("sectionTitle")
        lay.addWidget(ind_head)
        self.indicators_list = QListWidget()
        self.indicators_list.setFixedHeight(105)
        lay.addWidget(self.indicators_list)
        lay.addStretch()

        rec_head = QLabel("التوصية")
        rec_head.setObjectName("sectionTitle")
        lay.addWidget(rec_head)
        self.rec_label = QLabel("الصق رسالة أو رابطًا ثم اضغط «افحص الآن».")
        self.rec_label.setWordWrap(True)
        self.rec_label.setObjectName("recBox")
        lay.addWidget(self.rec_label)

        self.export_btn = QPushButton("تصدير تقرير PDF")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.export_report)
        lay.addWidget(self.export_btn)
        return panel

    def load_examples(self):
        try:
            with open(resource_path(os.path.join("data", "examples.json")),
                      encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def load_example(self, index):
        if index <= 0 or index > len(self.examples):
            return
        ex = self.examples[index - 1]
        mode = ex.get("mode", "message")
        for i, (m, _) in enumerate(MODES):
            if m == mode:
                self.tabs.setCurrentIndex(i)
        if mode in self.inputs:
            self.inputs[mode].setPlainText(ex["text"])

    def pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختر صورة", "", "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        self.image_path = path
        pix = QPixmap(path)
        if not pix.isNull():
            self.image_label.setPixmap(pix.scaled(
                520, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.image_label.setText(os.path.basename(path))

    def current_mode(self):
        i = self.tabs.currentIndex()
        return MODES[i] if i < len(MODES) else MODES[0]

    def run_analysis(self):
        mode, mode_name = self.current_mode()
        if mode == "image":
            if not self.image_path:
                QMessageBox.information(self, config.APP_NAME, "اختر صورة أولًا.")
                return
            result = check_image(self.image_path)
            source = os.path.basename(self.image_path)
            if result.get("meta"):
                source += f"\n{result['meta']}"
        else:
            source = self.inputs[mode].toPlainText().strip()
            if not source:
                QMessageBox.information(self, config.APP_NAME, "أدخل نصًا للفحص أولًا.")
                return
            result = analyze(source, mode, self.settings["sensitivity"])
        self.last_result = result
        self.last_source = source
        self.last_mode_name = mode_name
        self.show_result(result)
        self.history.insert(0, {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "mode": mode_name, "excerpt": source[:90].replace("\n", " "),
            "score": result["score"], "verdict": result["verdict"],
        })
        self.history = self.history[:100]
        self.save_json("history.json", self.history)
        self.refresh_history()
        self.statusBar().showMessage(f"اكتمل الفحص — {result['verdict']} ({result['score']}/100)")

    def show_result(self, result):
        score = result["score"]
        self.score_label.setText(str(score))
        self.verdict_label.setText(result["verdict"])
        self.score_bar.setValue(score)
        color = "#f87171" if score >= 65 else "#fbbf24" if score >= 38 else "#4ade80"
        self.score_label.setStyleSheet(f"color:{color};")
        self.verdict_label.setStyleSheet(f"color:{color};")
        self.score_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background:{color}; border-radius:6px; }}")
        if "model_prob" in result:
            self.model_label.setText(
                f"تقدير النموذج الخفيف وحده: {result['model_prob']}٪ — "
                "النتيجة النهائية تجمعه مع مؤشرات القواعد، وهي تقديرية لا قطعية.")
        else:
            self.model_label.setText(result.get("meta", ""))
        tactics = result.get("tactics") or []
        self.tactics_label.setText(" • ".join(tactics) if tactics else "لا أساليب ضغط واضحة")
        self.indicators_list.clear()
        for name, pts in result.get("indicators", []):
            sign = f"+{pts}" if pts > 0 else str(pts)
            self.indicators_list.addItem(f"{name}  ({sign})")
        self.rec_label.setText(result.get("recommendation", ""))
        self.export_btn.setEnabled(True)

    def refresh_history(self):
        self.history_list.clear()
        for h in self.history:
            self.history_list.addItem(
                f"{h['date']} | {h['mode']} | {h['verdict']} {h['score']}/100 | {h['excerpt']}")

    def delete_history_item(self):
        row = self.history_list.currentRow()
        if 0 <= row < len(self.history):
            del self.history[row]
            self.save_json("history.json", self.history)
            self.refresh_history()

    def clear_history(self):
        self.history = []
        self.save_json("history.json", self.history)
        self.refresh_history()

    def sensitivity_changed(self, value):
        self.sens_label.setText(str(value))
        self.settings["sensitivity"] = value
        self.save_json("settings.json", self.settings)

    def export_report(self):
        if not self.last_result:
            QMessageBox.information(self, config.APP_NAME, "افحص شيئًا أولًا ثم صدّر التقرير.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ التقرير", "tabassur-report.pdf", "PDF (*.pdf)")
        if not path:
            return
        export_pdf(self.last_result, self.last_source, self.last_mode_name, path)
        self.statusBar().showMessage(f"حُفظ التقرير: {path}")

    def toggle_theme(self):
        theme = "light" if self.settings["theme"] == "dark" else "dark"
        self.settings["theme"] = theme
        self.save_json("settings.json", self.settings)
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self.theme_btn.setText("الوضع الفاتح" if theme == "dark" else "الوضع الداكن")
        if theme == "dark":
            bg, panel, text, muted = "#0d1026", "#191638", "#eceaf6", "#a7a3c7"
            field, border, accent = "#12102e", "#322b63", "#8b6fe8"
        else:
            bg, panel, text, muted = "#eef0f7", "#ffffff", "#1e1b3a", "#6b6785"
            field, border, accent = "#f7f7fc", "#d9d5ee", "#6d4fc2"
        self.setStyleSheet(f"""
        QMainWindow, QWidget {{ background:{bg}; color:{text};
            font-family:Cairo,'Segoe UI',sans-serif; font-size:14px; }}
        QLabel {{ background:transparent; }}
        #panel {{ background:{panel}; border:1px solid {border}; border-radius:14px; }}
        #appTitle {{ font-size:30px; font-weight:800; color:{text}; }}
        #muted {{ color:{muted}; font-size:12px; }}
        #sectionTitle {{ font-size:15px; font-weight:700; color:{accent}; }}
        #score {{ font-size:38px; font-weight:800; }}
        #verdict {{ font-size:20px; font-weight:700; }}
        #imageBox {{ background:{field}; border:1px dashed {border};
            border-radius:10px; color:{muted}; }}
        #recBox {{ background:{field}; border:1px solid {border};
            border-radius:10px; padding:10px; }}
        QPlainTextEdit, QListWidget, QComboBox {{ background:{field};
            border:1px solid {border}; border-radius:10px; padding:8px; }}
        QListWidget::item {{ padding:6px 4px; }}
        QPushButton {{ background:{field}; border:1px solid {border};
            border-radius:10px; padding:9px 18px; font-weight:600; }}
        QPushButton:hover {{ border-color:{accent}; }}
        QPushButton#primary {{ background:{accent}; color:white; border:none;
            padding:12px; font-size:16px; font-weight:700; }}
        QTabWidget::pane {{ border:1px solid {border}; border-radius:10px;
            background:{panel}; }}
        QTabBar::tab {{ background:transparent; color:{muted};
            padding:8px 20px; font-weight:600; }}
        QTabBar::tab:selected {{ color:{text}; border-bottom:3px solid {accent}; }}
        QProgressBar {{ background:{field}; border:1px solid {border};
            border-radius:6px; height:12px; }}
        QMenuBar, QMenu, QStatusBar {{ background:{panel}; color:{text}; }}
        QSlider::groove:horizontal {{ height:6px; background:{border};
            border-radius:3px; }}
        QSlider::handle:horizontal {{ width:16px; height:16px; margin:-5px 0;
            border-radius:8px; background:{accent}; }}
        """)

    def show_about(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"حول {config.APP_NAME}")
        dlg.setMinimumWidth(460)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(10)
        title = QLabel(f"{config.APP_NAME}  ({config.APP_NAME_EN})")
        title.setStyleSheet("font-size:24px;font-weight:800;")
        lay.addWidget(title)
        body = QLabel(
            f"الإصدار {config.VERSION}\n\n"
            "أداة سطح مكتب تساعد على كشف رسائل التصيّد والهندسة الاجتماعية "
            "في الرسائل والبريد والروابط، مع فحص مؤشرات للصور المولّدة. "
            "تعمل محليًا بالكامل دون إرسال أي بيانات إلى الخارج، "
            "ونتيجتها تقديرية تشرح أسبابها ولا تدّعي اليقين.\n\n"
            f"تطوير: {config.AUTHOR}")
        body.setWordWrap(True)
        lay.addWidget(body)
        links = QLabel(
            f"تيليغرام: <a href='{config.TELEGRAM}'>{config.TELEGRAM}</a><br>"
            f"البريد: <a href='mailto:{config.EMAIL}'>{config.EMAIL}</a><br>"
            f"إنستغرام: <a href='{config.INSTAGRAM}'>{config.INSTAGRAM}</a><br>"
            f"واتساب: <a href='{config.WHATSAPP}'>{config.WHATSAPP}</a>")
        links.setOpenExternalLinks(True)
        links.setTextInteractionFlags(Qt.TextBrowserInteraction)
        lay.addWidget(links)
        rights = QLabel(f"© 2026 {config.AUTHOR} — جميع الحقوق محفوظة")
        rights.setObjectName("muted")
        lay.addWidget(rights)
        close_btn = QPushButton("إغلاق")
        close_btn.clicked.connect(dlg.accept)
        lay.addWidget(close_btn)
        dlg.exec()


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setOrganizationName("Tabassur")
    app.setApplicationName("Tabassur")
    for name in ("Cairo.ttf",):
        path = resource_path(os.path.join("assets", name))
        if os.path.exists(path):
            QFontDatabase.addApplicationFont(path)
    app.setFont(QFont("Cairo", 11))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
