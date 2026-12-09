import json
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QLineEdit, QFrame, QStackedWidget, QListWidget,
    QListWidgetItem, QMessageBox, QSplitter, QScrollArea, QGridLayout,
    QDialog, QTextEdit
)

APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DATA_FILE = APP_DIR / "data" / "reference.json"
FAV_FILE = Path.home() / ".rmrp_dps_helper_favorites.json"

CATEGORIES = [
    ("Главная", "⌂"),
    ("КоАП и штрафы", "⚖"),
    ("ПДД", "▣"),
    ("УК", "§"),
    ("Устав ГИБДД", "◈"),
    ("Процедуры", "☷"),
    ("Избранное", "☆"),
]

STYLE = """
* { font-family: 'Segoe UI'; }
QMainWindow, QWidget#root { background: #10131a; color: #eef1f7; }
QFrame#sidebar { background: #171b25; border-right: 1px solid #2a3040; }
QLabel#brand { font-size: 19px; font-weight: 700; color: #f5f7fb; }
QLabel#muted { color: #9aa4b7; }
QLabel#pageTitle { font-size: 28px; font-weight: 700; }
QPushButton#nav {
    text-align: left; padding: 12px 14px; border: 0; border-radius: 10px;
    color: #cbd3e2; background: transparent; font-size: 14px;
}
QPushButton#nav:hover { background: #242b3a; }
QPushButton#nav[selected="true"] { background: #2459a8; color: white; }
QLineEdit {
    background: #1b2130; border: 1px solid #30394b; border-radius: 12px;
    padding: 13px 15px; color: #f4f6fb; font-size: 14px;
}
QLineEdit:focus { border: 1px solid #5b9cff; }
QFrame#card {
    background: #1a202d; border: 1px solid #2b3445; border-radius: 14px;
}
QPushButton#tile {
    text-align: left; padding: 18px; background: #1a202d;
    border: 1px solid #2b3445; border-radius: 14px; color: #f1f4fa;
    font-size: 15px; font-weight: 600;
}
QPushButton#tile:hover { background: #222c3e; border-color: #4b83d4; }
QPushButton#action {
    background: #2867c7; color: white; border: 0; border-radius: 9px;
    padding: 9px 14px; font-weight: 600;
}
QPushButton#action:hover { background: #3478df; }
QPushButton#secondary {
    background: #252d3c; color: #dce4f2; border: 1px solid #394457;
    border-radius: 9px; padding: 9px 14px;
}
QListWidget {
    background: #171d29; border: 1px solid #2b3445; border-radius: 12px;
    padding: 6px; outline: 0;
}
QListWidget::item { padding: 12px; border-radius: 8px; }
QListWidget::item:selected { background: #254f87; }
QTextEdit {
    background: #171d29; color: #e8edf7; border: 1px solid #30394b;
    border-radius: 10px; padding: 10px;
}
"""

def load_data():
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []

def load_favs():
    try:
        return set(json.loads(FAV_FILE.read_text(encoding="utf-8")))
    except Exception:
        return set()

def save_favs(favs):
    FAV_FILE.write_text(json.dumps(sorted(favs), ensure_ascii=False, indent=2), encoding="utf-8")

class DetailDialog(QDialog):
    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.setWindowTitle(item.get("title", "Статья"))
        self.resize(520, 390)
        lay = QVBoxLayout(self)
        title = QLabel(item.get("title", "Без названия"))
        title.setStyleSheet("font-size:22px;font-weight:700;")
        lay.addWidget(title)
        meta = QLabel(" • ".join(x for x in [item.get("category", ""), item.get("article", "")] if x))
        meta.setObjectName("muted")
        lay.addWidget(meta)
        body = QTextEdit()
        body.setReadOnly(True)
        body.setText(item.get("text", "Описание пока не добавлено."))
        lay.addWidget(body)
        if item.get("penalty"):
            p = QLabel("Санкция: " + item["penalty"])
            p.setWordWrap(True)
            p.setStyleSheet("font-size:15px;font-weight:600;color:#9fc4ff;")
            lay.addWidget(p)
        if item.get("notes"):
            note = QLabel("Важно: " + item["notes"])
            note.setWordWrap(True)
            note.setStyleSheet("color:#e7bd72;font-size:12px;")
            lay.addWidget(note)
        if item.get("source"):
            source = QLabel(f'Источник: официальный форум RMRP • редакция от {item.get("source_updated", "не указана")}\\n{item["source"]}')
            source.setWordWrap(True)
            source.setOpenExternalLinks(True)
            source.setTextInteractionFlags(Qt.TextBrowserInteraction)
            source.setStyleSheet("color:#8fbaff;font-size:11px;")
            source.setText(f'Источник: <a href="{item["source"]}">официальный КоАП RMRP</a> • обновление {item.get("source_updated", "не указано")}')
            lay.addWidget(source)
        row = QHBoxLayout()
        copy_btn = QPushButton("Копировать")
        copy_btn.setObjectName("action")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(
            f'{item.get("article","")} — {item.get("title","")}\\n{item.get("text","")}\\nСанкция: {item.get("penalty","не указана")}'
        ))
        row.addWidget(copy_btn)
        row.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.setObjectName("secondary")
        close_btn.clicked.connect(self.accept)
        row.addWidget(close_btn)
        lay.addLayout(row)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RMRP — ДПС помощник")
        icon_file = APP_DIR / "assets" / "app_icon.png"
        if icon_file.exists():
            self.setWindowIcon(QIcon(str(icon_file)))
        self.resize(1180, 760)
        self.setMinimumSize(900, 620)
        self.items = load_data()
        self.favs = load_favs()
        self.current_category = "Главная"
        self.root = QWidget()
        self.root.setObjectName("root")
        self.setCentralWidget(self.root)
        outer = QHBoxLayout(self.root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(220)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 24, 16, 18)
        brand = QLabel("RMRP")
        brand.setObjectName("brand")
        sl.addWidget(brand)
        sub = QLabel("ДПС ПОМОЩНИК  •  v1.0")
        sub.setObjectName("muted")
        sl.addWidget(sub)
        sl.addSpacing(25)
        self.nav_buttons = {}
        for name, symbol in CATEGORIES:
            b = QPushButton(f"{symbol}   {name}")
            b.setObjectName("nav")
            b.setProperty("selected", name == "Главная")
            b.clicked.connect(lambda checked=False, n=name: self.navigate(n))
            self.nav_buttons[name] = b
            sl.addWidget(b)
        sl.addStretch()
        server = QLabel("●  Сервер №4 — Тверской")
        server.setStyleSheet("color:#9fc4ff;font-size:12px;")
        sl.addWidget(server)
        outer.addWidget(side)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(30, 26, 30, 24)
        cl.setSpacing(18)
        header = QHBoxLayout()
        titles = QVBoxLayout()
        self.page_title = QLabel("ДПС помощник")
        self.page_title.setObjectName("pageTitle")
        self.page_subtitle = QLabel("Шпаргалка для сотрудников ДПС • RMRP №4 Тверской")
        self.page_subtitle.setObjectName("muted")
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_subtitle)
        header.addLayout(titles)
        header.addStretch()
        self.count_label = QLabel(f"{len(self.items)} записей")
        self.count_label.setObjectName("muted")
        header.addWidget(self.count_label, alignment=Qt.AlignTop)
        cl.addLayout(header)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по статье, нарушению или ключевому слову…")
        self.search.textChanged.connect(self.refresh_list)
        cl.addWidget(self.search)

        self.stack = QStackedWidget()
        cl.addWidget(self.stack, 1)
        self.home = QWidget()
        hl = QVBoxLayout(self.home)
        hl.setContentsMargins(0, 0, 0, 0)
        grid = QGridLayout()
        grid.setSpacing(14)
        tiles = [
            ("⚖", "КоАП и штрафы", "Статьи, составы нарушений и санкции"),
            ("▣", "ПДД", "Правила дорожного движения"),
            ("§", "УК", "Уголовные статьи"),
            ("◈", "Устав ГИБДД", "Права, обязанности и ограничения"),
            ("☷", "Процедуры", "Порядок оформления и памятки"),
            ("☆", "Избранное", "Сохранённые материалы"),
        ]
        for i, (ico, name, desc) in enumerate(tiles):
            tile = QPushButton(f"{ico}   {name}\\n\\n{desc}")
            tile.setObjectName("tile")
            tile.setMinimumHeight(125)
            tile.clicked.connect(lambda checked=False, n=name: self.navigate(n))
            grid.addWidget(tile, i // 2, i % 2)
        hl.addLayout(grid)
        hl.addStretch()
        note = QLabel("База сервера: добавляйте только проверенные документы и редакции.")
        note.setObjectName("muted")
        hl.addWidget(note)
        self.stack.addWidget(self.home)

        self.list_page = QWidget()
        ll = QVBoxLayout(self.list_page)
        ll.setContentsMargins(0, 0, 0, 0)
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.open_selected)
        ll.addWidget(self.list_widget)
        self.empty_label = QLabel("")
        self.empty_label.setObjectName("muted")
        ll.addWidget(self.empty_label)
        self.stack.addWidget(self.list_page)
        outer.addWidget(content, 1)
        self.refresh_list()
        QShortcut(QKeySequence("Ctrl+K"), self, self.search.setFocus)

    def navigate(self, name):
        self.current_category = name
        for n, b in self.nav_buttons.items():
            b.setProperty("selected", n == name)
            b.style().unpolish(b); b.style().polish(b)
        if name == "Главная":
            self.page_title.setText("ДПС помощник")
            self.page_subtitle.setText("Шпаргалка для сотрудников ДПС • RMRP №4 Тверской")
            self.stack.setCurrentWidget(self.home)
        else:
            self.page_title.setText(name)
            self.page_subtitle.setText("Проверенные материалы для сервера №4 — Тверской")
            self.stack.setCurrentWidget(self.list_page)
            self.refresh_list()

    def filtered_items(self):
        q = self.search.text().strip().lower()
        category_map = {
            "КоАП и штрафы": ["КоАП"],
            "ПДД": ["ПДД"],
            "УК": ["УК"],
            "Устав ГИБДД": ["Устав ГИБДД"],
            "Процедуры": ["Процедуры"],
        }
        result = []
        for x in self.items:
            if self.current_category == "Избранное" and x.get("id") not in self.favs:
                continue
            if self.current_category in category_map and x.get("category") not in category_map[self.current_category]:
                continue
            hay = " ".join(str(x.get(k, "")) for k in ("title", "article", "text", "category", "penalty")).lower()
            if q and q not in hay:
                continue
            result.append(x)
        return result

    def refresh_list(self):
        if not hasattr(self, "list_widget"):
            return
        self.list_widget.clear()
        if self.stack.currentWidget() == self.home:
            return
        found = self.filtered_items()
        for x in found:
            line = f'{x.get("article","")}   {x.get("title","")}'
            if x.get("penalty"):
                line += f'     ·     {x["penalty"]}'
            item = QListWidgetItem(line)
            item.setData(Qt.UserRole, x)
            self.list_widget.addItem(item)
        self.empty_label.setText(
            "Материалы пока не добавлены. Добавьте подтверждённые статьи в data/reference.json."
            if not found else f"Найдено: {len(found)}"
        )
        self.count_label.setText(f"{len(self.items)} записей")

    def open_selected(self, item):
        data = item.data(Qt.UserRole)
        if data:
            DetailDialog(data, self).exec()

def main():
    app = QApplication(sys.argv)
    icon_file = APP_DIR / "assets" / "app_icon.png"
    if icon_file.exists():
        app.setWindowIcon(QIcon(str(icon_file)))
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLE)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()