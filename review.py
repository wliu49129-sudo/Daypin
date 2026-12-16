"""Completion calendar and daily history."""

import calendar
import re
from datetime import date
from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import QColor, QPainter, QFont
from PyQt5.QtWidgets import (
    QWidget,
    QToolButton,
    QGridLayout,
    QSizePolicy,
    QAbstractButton,
    QFrame,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
)
from art import BLUE, symbol, pen
from storage import by_day


def caption(text, color, size=14, bold=False):
    lab = QLabel(text)
    lab.setTextFormat(Qt.PlainText)
    lab.setStyleSheet(
        f"color:{color};font-size:{size}px;font-weight:{'bold' if bold else 'normal'}"
    )
    return lab


class DayCell(QAbstractButton):
    def __init__(self, w, day, count, selected):
        super().__init__()
        self.w = w
        self.day = day
        self.count = count
        self.selected = selected
        self.setObjectName(day.isoformat())
        self.setFixedHeight(33)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(w.t.day(day, "short") + " · " + w.t("完成 {count} 项", count=count))
        self.setToolTip(self.accessibleName())
        self.clicked.connect(lambda: w.review.select(day))
        self.setFocusPolicy(Qt.StrongFocus)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.w
        today = self.day == date.today()
        bg = (
            BLUE
            if self.selected
            else w.tint
            if self.count or self.underMouse() or self.hasFocus()
            else "transparent"
        )
        fg = "white" if self.selected else w.accent if self.count or today else w.ink
        rect = QRectF((self.width() - 34) / 2, 0.75, 34, 31.5)
        p.setPen(
            pen(w.accent, 1.25) if (today or self.hasFocus()) and not self.selected else Qt.NoPen
        )
        p.setBrush(QColor(bg))
        p.drawRoundedRect(rect, 9, 9)
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setBold(self.selected or self.count > 0 or today)
        p.setFont(f)
        p.setPen(QColor(fg))
        p.drawText(rect.translated(0, -2 if self.count else 0), Qt.AlignCenter, str(self.day.day))
        if self.count:
            p.setBrush(QColor(fg))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(rect.center().x(), 27), 1.8, 1.8)

    def enterEvent(self, e):
        self.update()

    def leaveEvent(self, e):
        self.update()


class Review:
    def __init__(self, w):
        self.w = w
        self.month = date.today().replace(day=1)
        self.selected = None
        self.unknown = False
        self.summary = ""
        self.today = date.today()

    def select(self, day=None, unknown=False):
        self.unknown = unknown
        self.selected = day
        if day:
            self.month = day.replace(day=1)
        self.w.render()
        scroll = self.w.scroll
        pos = 0
        if self.selected or unknown:
            # Keep at least the first completed item visible on compact windows.
            pos = max(0, self.line.y() + 85 - scroll.viewport().height())
        scroll.verticalScrollBar().setValue(pos)

    def shift(self, offset):
        year, index = divmod(self.month.year * 12 + self.month.month - 1 + offset, 12)
        if 1 <= year <= 9999:
            self.month = date(year, index + 1, 1)
            self.select()

    def control(self, name, fn, active=False, arrow=None):
        w = self.w
        b = QToolButton()
        b.setAccessibleName(name)
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(name)
        if arrow:
            b.setIcon(symbol(arrow, w.ink, 16))
            b.setFixedSize(26, 28)
        else:
            b.setText(name)
            b.setStyleSheet(
                f"QToolButton {{padding:4px 9px;font-size:13px;color:{w.accent if active else w.muted};background:{w.tint if active else w.soft};}} QToolButton:hover {{background:{w.tint}}}"
            )
        b.clicked.connect(lambda: fn())
        return b

    def build(self):
        w = self.w
        today = date.today()
        if today != self.today and not self.unknown:
            # Follow Today or the current month, but leave older history in view.
            if self.selected == self.today:
                self.selected = today
                self.month = today.replace(day=1)
            elif not self.selected and self.month == self.today.replace(day=1):
                self.month = today.replace(day=1)
        self.today = today
        records = by_day(w.tasks, w.archive)
        keys = sorted(
            (k for k in records if k.startswith(self.month.isoformat()[:7])), reverse=True
        )
        count = sum(len(records[k]) for k in keys)
        self.summary = w.t.summary(self.month, count, len(keys))
        base = QWidget()
        box = QVBoxLayout(base)
        box.setContentsMargins(2, 0, 2, 0)
        box.setSpacing(5)
        nav = QHBoxLayout()
        nav.setSpacing(5)
        nav.addWidget(self.control(w.t("上个月"), lambda: self.shift(-1), arrow="left"))
        nav.addWidget(caption(w.t.day(self.month, "month"), w.ink, 16, True))
        nav.addWidget(self.control(w.t("下个月"), lambda: self.shift(1), arrow="right"))
        nav.addStretch()
        nav.addWidget(
            self.control(w.t("整月"), self.select, not self.selected and not self.unknown)
        )
        nav.addWidget(
            self.control(
                w.t("今天"), lambda: self.select(date.today()), self.selected == self.today
            )
        )
        box.addLayout(nav)
        grid = QGridLayout()
        grid.setSpacing(2)
        for col, title in enumerate(w.t.weekdays()):
            grid.setColumnStretch(col, 1)
            grid.addWidget(caption(title, w.muted, 12), 0, col, Qt.AlignCenter)
        for i, week in enumerate(
            calendar.Calendar().monthdayscalendar(self.month.year, self.month.month)
        ):
            for col, d in enumerate(week):
                if d:
                    day = self.month.replace(day=d)
                    cell = DayCell(
                        w, day, len(records.get(day.isoformat(), [])), self.selected == day
                    )
                    grid.addWidget(cell, i + 1, col)
        box.addLayout(grid)
        box.addSpacing(4)
        line = self.line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background:{w.line}")
        box.addWidget(line)
        if "" in records:
            box.addWidget(
                self.control(
                    w.t("日期未知 · {count} 项", count=len(records[""])),
                    lambda: self.select(unknown=True),
                    self.unknown,
                ),
                0,
                Qt.AlignLeft,
            )
        if self.unknown:
            keys = [""]
        elif self.selected:
            keys = [self.selected.isoformat()]
        if not keys:
            box.addSpacing(18)
            box.addWidget(caption(w.t("这个月还没有完成记录"), w.muted), 0, Qt.AlignCenter)
            box.addWidget(
                caption(w.t("在待办清单勾选完成后，会自动记录在这里"), w.muted, 12),
                0,
                Qt.AlignCenter,
            )
        for key in keys:
            items = records.get(key, [])
            if key:
                d = date.fromisoformat(key)
                title = w.t.day(d, "history")
            else:
                title = w.t("旧版未记录完成日期")
            header = QHBoxLayout()
            header.addWidget(caption(title, w.ink, 14, True))
            header.addStretch()
            header.addWidget(caption(w.t("完成 {count} 项", count=len(items)), w.accent, 13))
            box.addSpacing(5)
            box.addLayout(header)
            if not items:
                box.addSpacing(14)
                box.addWidget(caption(w.t("当天没有完成记录"), w.muted, 13), 0, Qt.AlignCenter)
            for item in items:
                row = QHBoxLayout()
                row.setContentsMargins(0, 5, 2, 5)
                row.setSpacing(8)
                icon = QLabel()
                icon.setPixmap(symbol("check", w.accent, 16).pixmap(16, 16))
                row.addWidget(icon, 0, Qt.AlignTop)
                text = caption(
                    re.sub(r"(\S{12})(?=\S)", r"\1" + chr(8203), item["text"]), w.ink, 14
                )
                text.setWordWrap(True)
                text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
                row.addWidget(text, 1)
                if key:
                    row.addWidget(caption(item["completed_at"][11:16], w.muted, 13), 0, Qt.AlignTop)
                box.addLayout(row)
        box.addStretch()
        return base
