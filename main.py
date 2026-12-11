import math
import sys
from datetime import datetime, timedelta, timezone

from PyQt6.QtCore import QPointF, QSettings, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QGridLayout, QMainWindow, QMenu, QWidget

OFFSETS = list(range(3, 15))  # UTC+3 ... UTC+14
COLUMNS = 4


def now_at(offset_hours):
    return datetime.now(timezone.utc) + timedelta(hours=offset_hours)


class AnalogClock(QWidget):
    def __init__(self, offset, parent=None):
        super().__init__(parent)
        self.offset = offset
        self.setMinimumSize(150, 175)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = now_at(self.offset)
        label_h = 34
        side = min(self.width(), self.height() - label_h) - 10
        cx, cy = self.width() / 2, 5 + side / 2
        r = side / 2

        p.setPen(QPen(QColor("#444"), 2))
        p.setBrush(QColor("#fafafa"))
        p.drawEllipse(QPointF(cx, cy), r, r)

        for i in range(60):
            a = math.radians(i * 6)
            long_tick = i % 5 == 0
            r1 = r * (0.86 if long_tick else 0.92)
            p.setPen(QPen(QColor("#222"), 2 if long_tick else 1))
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
        hand(hour * 30, 0.5, 4, "#222")
        hand(minute * 6, 0.75, 3, "#222")
        hand(t.second * 6, 0.85, 1.5, "#d33")
        p.setBrush(QColor("#d33"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 3, 3)

        p.setPen(QColor("#111"))
        f = QFont(self.font())
        f.setPointSize(11)
        f.setBold(True)
        p.setFont(f)
        p.drawText(0, int(2 * r + 8), self.width(), 16,
                   Qt.AlignmentFlag.AlignCenter, f"UTC+{self.offset}")
        f.setBold(False)
        f.setPointSize(10)
        p.setFont(f)
        p.drawText(0, int(2 * r + 24), self.width(), 16,
                   Qt.AlignmentFlag.AlignCenter, t.strftime("%H:%M:%S  %d.%m"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("World Clocks UTC+3 ... UTC+14")
        self.settings = QSettings("world-clocks", "world-clocks")

        central = QWidget()
        grid = QGridLayout(central)
        self.clocks = []
        for i, off in enumerate(OFFSETS):
            c = AnalogClock(off)
            self.clocks.append(c)
            grid.addWidget(c, i // COLUMNS, i % COLUMNS)
        self.setCentralWidget(central)
        self.resize(760, 620)

        self.top_action = QAction("Поверх всех окон", self, checkable=True)
        self.top_action.setShortcut("Ctrl+T")
        self.top_action.toggled.connect(self.set_on_top)
        self.addAction(self.top_action)
        self.menuBar().addMenu("Вид").addAction(self.top_action)

        self.top_action.setChecked(self.settings.value("on_top", True, type=bool))
        self.set_on_top(self.top_action.isChecked())

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(200)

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
