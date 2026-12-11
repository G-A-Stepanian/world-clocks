import math
import sys
from datetime import datetime, timedelta, timezone

from PyQt6.QtCore import QPointF, QSettings, Qt, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QMenu, QWidget

ALL_OFFSETS = list(range(3, 15))  # UTC+3 ... UTC+14

CITIES = {
    3: "Москва, Минск",
    4: "Дубай, Баку",
    5: "Ташкент, Карачи",
    6: "Дакка, Бишкек",
    7: "Бангкок, Джакарта",
    8: "Пекин, Сингапур",
    9: "Токио, Сеул",
    10: "Владивосток, Брисбен",
    11: "Магадан, Нумеа",
    12: "Сува, Камчатка",
    13: "Нукуалофа, Токелау",
    14: "Киритимати",
}

SCALE = 0.65  # размер уменьшен на 35%


def now_at(offset_hours):
    return datetime.now(timezone.utc) + timedelta(hours=offset_hours)


class AnalogClock(QWidget):
    LABEL_H = 46

    def __init__(self, offset, parent=None):
        super().__init__(parent)
        self.offset = offset
        self.setMinimumSize(int(150 * SCALE), int(131 * SCALE) + 10 + self.LABEL_H)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = now_at(self.offset)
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

        sec = t.second + t.microsecond / 1e6
        minute = t.minute + sec / 60
        hour = (t.hour % 12) + minute / 60
        hand(hour * 30, 0.5, 3, "#222")
        hand(minute * 6, 0.75, 2, "#222")
        hand(t.second * 6, 0.85, 1, "#d33")
        p.setBrush(QColor("#d33"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 2.5, 2.5)

        top = int(2 * r + 10)
        fm = self.fontMetrics()
        p.setPen(QColor("#111"))
        f = QFont(self.font())
        f.setPointSize(10)
        f.setBold(True)
        p.setFont(f)
        p.drawText(0, top, self.width(), 14, Qt.AlignmentFlag.AlignCenter, f"UTC+{self.offset}")

        f.setBold(False)
        f.setPointSize(8)
        p.setFont(f)
        cities = CITIES.get(self.offset, "")
        cities = p.fontMetrics().elidedText(cities, Qt.TextElideMode.ElideRight, self.width() - 4)
        p.setPen(QColor("#555"))
        p.drawText(0, top + 14, self.width(), 14, Qt.AlignmentFlag.AlignCenter, cities)

        p.setPen(QColor("#111"))
        p.drawText(0, top + 28, self.width(), 14, Qt.AlignmentFlag.AlignCenter,
                   t.strftime("%H:%M:%S"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("World Clocks")
        self.settings = QSettings("world-clocks", "world-clocks")
        self.selected = self.load_selected()
        self.clocks = []

        central = QWidget()
        self.row = QHBoxLayout(central)
        self.row.setContentsMargins(6, 6, 6, 6)
        self.row.setSpacing(4)
        self.setCentralWidget(central)

        self.top_action = QAction("Поверх всех окон", self, checkable=True)
        self.top_action.setShortcut("Ctrl+T")
        self.top_action.toggled.connect(self.set_on_top)
        self.addAction(self.top_action)
        view_menu = self.menuBar().addMenu("Вид")
        view_menu.addAction(self.top_action)

        zones_menu = self.menuBar().addMenu("Часовые пояса")
        count_menu = zones_menu.addMenu("Количество")
        self.count_group = QActionGroup(self)
        self.count_group.setExclusive(True)
        self.count_actions = {}
        for n in range(1, len(ALL_OFFSETS) + 1):
            a = QAction(str(n), self, checkable=True)
            a.triggered.connect(lambda _=False, n=n: self.set_count(n))
            self.count_group.addAction(a)
            count_menu.addAction(a)
            self.count_actions[n] = a
        zones_menu.addSeparator()
        self.zone_actions = {}
        for off in ALL_OFFSETS:
            a = QAction(f"UTC+{off}  {CITIES[off]}", self, checkable=True)
            a.toggled.connect(lambda checked, off=off: self.toggle_zone(off, checked))
            zones_menu.addAction(a)
            self.zone_actions[off] = a

        self.refresh()

        self.top_action.setChecked(self.settings.value("on_top", True, type=bool))
        self.set_on_top(self.top_action.isChecked())

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)

    def load_selected(self):
        raw = self.settings.value("zones", "", type=str)
        try:
            vals = sorted({int(x) for x in raw.split(",") if x} & set(ALL_OFFSETS))
        except ValueError:
            vals = []
        return vals or list(ALL_OFFSETS)

    def refresh(self):
        while self.row.count():
            item = self.row.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
                item.widget().deleteLater()
        self.clocks = []
        for off in self.selected:
            c = AnalogClock(off)
            self.clocks.append(c)
            self.row.addWidget(c)

        for off, a in self.zone_actions.items():
            a.blockSignals(True)
            a.setChecked(off in self.selected)
            a.blockSignals(False)
        n = len(self.selected)
        self.count_actions[n].setChecked(True)

        self.settings.setValue("zones", ",".join(map(str, self.selected)))
        self.row.activate()
        self.adjustSize()

    def set_count(self, n):
        sel = list(self.selected)
        if n < len(sel):
            sel = sel[:n]
        else:
            for off in ALL_OFFSETS:
                if len(sel) >= n:
                    break
                if off not in sel:
                    sel.append(off)
        self.selected = sorted(sel)
        self.refresh()

    def toggle_zone(self, off, checked):
        sel = set(self.selected)
        if checked:
            sel.add(off)
        else:
            sel.discard(off)
        if not sel:
            sel = {off}
        self.selected = sorted(sel)
        self.refresh()

    def set_on_top(self, on):
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on)
        self.show()
        self.settings.setValue("on_top", on)

    def tick(self):
        for c in self.clocks:
            c.update()

    def contextMenuEvent(self, e):
        m = QMenu(self)
        m.addAction(self.top_action)
        m.exec(e.globalPos())


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
