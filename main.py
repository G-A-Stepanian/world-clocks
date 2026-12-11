import math
import sys
import zoneinfo
from datetime import datetime
from zoneinfo import ZoneInfo

from PyQt6.QtCore import QPointF, QSettings, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMenu, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

REGIONS = {"Africa", "America", "Antarctica", "Asia", "Atlantic",
           "Australia", "Europe", "Indian", "Pacific"}
DEFAULT_ZONES = ["Europe/Moscow", "Europe/Podgorica", "Asia/Tokyo"]
BG = "#1c1c1e"
SCALE = 0.65
TEXT_SCALE = 1.2  # подписи на 20% крупнее


def all_zone_keys():
    keys = [k for k in zoneinfo.available_timezones()
            if "/" in k and k.split("/")[0] in REGIONS]
    keys.append("UTC")
    return sorted(keys)


def city_name(key):
    return key.split("/")[-1].replace("_", " ")


def fmt_offset(dt):
    minutes = int(dt.utcoffset().total_seconds() // 60)
    sign = "+" if minutes >= 0 else "-"
    h, m = divmod(abs(minutes), 60)
    return f"UTC{sign}{h}" + (f":{m:02d}" if m else "")


class ZoneDialog(QDialog):
    def __init__(self, selected, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выбор часовых поясов")
        self.resize(460, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Отметьте часовые пояса (любые в мире). Поиск по названию:"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Например: Tokyo, Europe, New York")
        self.search.textChanged.connect(self.apply_filter)
        lay.addWidget(self.search)

        self.listw = QListWidget()
        for key in all_zone_keys():
            off = fmt_offset(datetime.now(ZoneInfo(key)))
            item = QListWidgetItem(f"{key.replace('_', ' ')}   ({off})")
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in selected
                               else Qt.CheckState.Unchecked)
            self.listw.addItem(item)
        self.listw.itemChanged.connect(self.update_count)
        lay.addWidget(self.listw)

        row = QHBoxLayout()
        self.count_label = QLabel()
        row.addWidget(self.count_label)
        row.addStretch()
        clear = QPushButton("Снять все")
        clear.clicked.connect(self.clear_all)
        row.addWidget(clear)
        lay.addLayout(row)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.update_count()

    def apply_filter(self, text):
        t = text.strip().lower().replace(" ", "_")
        for i in range(self.listw.count()):
            it = self.listw.item(i)
            key = it.data(Qt.ItemDataRole.UserRole).lower()
            it.setHidden(bool(t) and t not in key)

    def clear_all(self):
        self.listw.blockSignals(True)
        for i in range(self.listw.count()):
            self.listw.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.listw.blockSignals(False)
        self.update_count()

    def checked_keys(self):
        return [self.listw.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.listw.count())
                if self.listw.item(i).checkState() == Qt.CheckState.Checked]

    def update_count(self, *_):
        n = len(self.checked_keys())
        self.count_label.setText(f"Выбрано: {n}")
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(n > 0)


class AnalogClock(QWidget):
    LABEL_H = 58

    def __init__(self, key, parent=None):
        super().__init__(parent)
        self.key = key
        self.tz = ZoneInfo(key)
        self.setMinimumSize(118, int(131 * SCALE) + 10 + self.LABEL_H)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(BG))
        t = datetime.now(self.tz)
        side = min(self.width(), self.height() - self.LABEL_H) - 10
        cx, cy = self.width() / 2, 5 + side / 2
        r = side / 2

        p.setPen(QPen(QColor("#444"), 1.5))
        p.setBrush(QColor("#fafafa"))
        p.drawEllipse(QPointF(cx, cy), r, r)

        for i in range(60):
            a = math.radians(i * 6)
            long_tick = i % 5 == 0
            r1 = r * (0.84 if long_tick else 0.92)
            p.setPen(QPen(QColor("#222"), 1.5 if long_tick else 0.8))
            p.drawLine(
                QPointF(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                QPointF(cx + r * 0.96 * math.sin(a), cy - r * 0.96 * math.cos(a)),
            )

        def hand(angle_deg, length, width, color):
            a = math.radians(angle_deg)
            p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(
                QPointF(cx, cy),
                QPointF(cx + r * length * math.sin(a), cy - r * length * math.cos(a)),
            )

        minute = t.minute + t.second / 60
        hour = (t.hour % 12) + minute / 60
        hand(hour * 30, 0.5, 3, "#222")
        hand(minute * 6, 0.75, 2, "#222")
        hand(t.second * 6, 0.85, 1, "#d33")
        p.setBrush(QColor("#d33"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 2.5, 2.5)

        top = int(2 * r + 10)
        line_h = 17
        p.setPen(QColor("#ffffff"))
        f = QFont(self.font())
        f.setPointSizeF(10 * TEXT_SCALE)
        f.setBold(True)
        p.setFont(f)
        p.drawText(0, top, self.width(), line_h, Qt.AlignmentFlag.AlignCenter, fmt_offset(t))

        f.setBold(False)
        f.setPointSizeF(8 * TEXT_SCALE)
        p.setFont(f)
        name = p.fontMetrics().elidedText(city_name(self.key), Qt.TextElideMode.ElideRight,
                                          self.width() - 4)
        p.drawText(0, top + line_h, self.width(), line_h, Qt.AlignmentFlag.AlignCenter, name)
        p.drawText(0, top + 2 * line_h, self.width(), line_h, Qt.AlignmentFlag.AlignCenter,
                   t.strftime("%H:%M:%S"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("World Clocks")
        self.settings = QSettings("world-clocks", "world-clocks")
        self.selected = self.load_selected()
        self.clocks = []

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(f"background-color: {BG};")
        self.inner = QWidget()
        self.row = QHBoxLayout(self.inner)
        self.row.setContentsMargins(6, 6, 6, 6)
        self.row.setSpacing(4)
        self.scroll.setWidget(self.inner)
        self.setCentralWidget(self.scroll)

        self.top_action = QAction("Поверх всех окон", self, checkable=True)
        self.top_action.setShortcut("Ctrl+T")
        self.top_action.toggled.connect(self.set_on_top)
        self.addAction(self.top_action)
        self.menuBar().addMenu("Вид").addAction(self.top_action)

        self.pick_action = QAction("Выбрать часовые пояса…", self)
        self.pick_action.setShortcut("Ctrl+L")
        self.pick_action.triggered.connect(self.choose_zones)
        self.addAction(self.pick_action)
        self.menuBar().addMenu("Часовые пояса").addAction(self.pick_action)

        self.top_action.setChecked(self.settings.value("on_top", True, type=bool))
        self.set_on_top(self.top_action.isChecked())

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)

    def load_selected(self):
        raw = self.settings.value("zones_v2", "", type=str)
        valid = set(all_zone_keys())
        keys = [k for k in raw.split("|") if k in valid]
        return keys

    def choose_zones(self):
        dlg = ZoneDialog(self.selected or DEFAULT_ZONES, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.selected = dlg.checked_keys()
            self.settings.setValue("zones_v2", "|".join(self.selected))
            self.refresh()
            return True
        return False

    def refresh(self):
        while self.row.count():
            item = self.row.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
                item.widget().deleteLater()
        now = datetime.now(ZoneInfo("UTC"))
        ordered = sorted(self.selected,
                         key=lambda k: (now.astimezone(ZoneInfo(k)).utcoffset(), k))
        self.clocks = []
        for key in ordered:
            c = AnalogClock(key)
            self.clocks.append(c)
            self.row.addWidget(c)
        self.row.activate()
        hint = self.inner.sizeHint()
        screen = self.screen().availableGeometry().width() if self.screen() else 1400
        self.resize(min(hint.width() + 4, screen), hint.height() + 24)

    def set_on_top(self, on):
        was_visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
        if was_visible:
            self.show()
        self.settings.setValue("on_top", on)

    def tick(self):
        for c in self.clocks:
            c.update()

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction(self.pick_action)
        m.addAction(self.top_action)
        m.exec(e.globalPos())


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    if not w.choose_zones() and not w.selected:
        sys.exit(0)
    if not w.clocks:
        w.refresh()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
