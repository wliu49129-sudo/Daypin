#!/usr/bin/env python3
"""Daypin | 山间待办"""

from pathlib import Path
import re
import sys
from datetime import datetime, date, timedelta
from math import ceil
from PyQt5.QtCore import Qt, QSize, QPoint, QRectF, QTimer, QDateTime, QLockFile, QUrl
from PyQt5.QtGui import (
    QPainter,
    QPainterPath,
    QFont,
    QFontDatabase,
    QIcon,
    QColor,
    QDesktopServices,
    QKeySequence,
)
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QToolButton,
    QPushButton,
    QScrollArea,
    QMenu,
    QDialog,
    QCheckBox,
    QDateTimeEdit,
    QMessageBox,
    QSizePolicy,
    QShortcut,
    QSystemTrayIcon,
)
import storage as db
from review import Review
from language import Text
from wechat import WeChat
from quotes import QUOTES, quote_for
from art import LIGHT, DARK, BLUE, logo, landscape, symbol

APP = "山间待办"
FORMAT = "%Y-%m-%d %H:%M"


def layout(widget, vertical=False, margins=(0, 0, 0, 0), gap=0):
    box = (QVBoxLayout if vertical else QHBoxLayout)(widget)
    box.setContentsMargins(*margins)
    box.setSpacing(gap)
    return box


def label(text, color, size=14, bold=False):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setStyleSheet("color:" + color + ";background:transparent;")
    font = QFont(QApplication.font())
    font.setPixelSize(size)
    font.setBold(bold)
    item.setFont(font)
    return item


def button(icon, color, tip, func, size=19, box=30):
    b = QToolButton()
    b.setIcon(symbol(icon, color, size))
    b.setIconSize(QSize(size, size))
    b.setToolTip(tip)
    b.setAccessibleName(tip)
    b.setFixedSize(box, box)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda checked=False: func())
    return b


class QuoteLabel(QLabel):
    # Some Qt styles keep the single-line minimum when changing text in place.
    def fit_lines(self):
        if self.width() >= 200:
            self.setMinimumHeight(0)
            self.setMinimumHeight(self.heightForWidth(self.width()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if event.size().width() != event.oldSize().width():
            self.fit_lines()


class QuoteBar(QFrame):
    def __init__(self, window):
        super().__init__()
        self.w = window
        self.setObjectName("quoteBar")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        box = layout(self, margins=(11, 7, 8, 6), gap=7)
        self.mark = QLabel()
        self.mark.setFixedSize(17, 21)
        box.addWidget(self.mark, 0, Qt.AlignTop)
        lines = layout(None, True, gap=2)
        box.addLayout(lines, 1)
        self.text = QuoteLabel()
        self.text.setTextFormat(Qt.PlainText)
        self.text.setWordWrap(True)
        self.text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lines.addWidget(self.text)
        row = layout(None, gap=3)
        lines.addLayout(row)
        self.source = QToolButton()
        self.source.setObjectName("quoteSource")
        self.source.setCursor(Qt.PointingHandCursor)
        self.source.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.source.setLayoutDirection(Qt.RightToLeft)
        self.source.setIconSize(QSize(12, 12))
        self.source.clicked.connect(self.open_source)
        row.addWidget(self.source)
        row.addStretch()
        self.next_button = QToolButton()
        self.next_button.setObjectName("quoteNext")
        self.next_button.setText("换一句")
        self.next_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.next_button.setIconSize(QSize(13, 13))
        self.next_button.setCursor(Qt.PointingHandCursor)
        self.next_button.setToolTip("换一句，明天自动更新")
        self.next_button.clicked.connect(self.advance)
        row.addWidget(self.next_button)
        self.refresh_style()

    def refresh_style(self):
        w = self.w
        self.setStyleSheet(f"""
            QFrame#quoteBar {{background:{w.soft};border-radius:12px;}}
            QLabel {{font-size:14px;color:{w.ink};}}
            QToolButton {{font-size:12px; padding:2px 4px;border-radius:6px;}}
            QToolButton#quoteSource {{color:{w.muted};}}
            QToolButton#quoteNext {{color:{w.accent};}}
            QToolButton:hover {{background:{w.tint};}}
        """)
        self.mark.setPixmap(symbol("quote", w.accent, 17).pixmap(17, 17))
        self.source.setIcon(symbol("external", w.muted, 12))
        self.next_button.setIcon(symbol("refresh", w.accent, 13))

    def refresh(self):
        self.setVisible(not self.w.t.english and not self.w.reviewing and self.w.cfg["daily_quote"])
        self.current = quote_for(date.today(), self.w.cfg["quote_offset"])
        self.text.setStyleSheet("font-size:13px" if len(self.current.text) > 22 else "")
        self.text.setText(self.current.text)
        self.text.fit_lines()
        self.w.update_banner_height()
        self.source.setText("人民日报 · " + self.current.published.replace("-", "."))
        title = "查看《人民日报》原文 · " + self.current.title
        self.source.setToolTip(title)
        self.source.setAccessibleName(title)

    def open_source(self):
        url = QUrl(self.current.url)
        if not QDesktopServices.openUrl(url):
            QMessageBox.information(self.w, "原文链接", self.current.title + "\n" + url.toString())

    def advance(self):
        self.w.cfg["quote_offset"] = (self.w.cfg["quote_offset"] + 1) % len(QUOTES)
        self.refresh()
        self.w.save()


class Banner(QWidget):
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.drag = None
        self.setFixedHeight(144)
        self.mode = QToolButton(self)
        self.mode.setCursor(Qt.PointingHandCursor)
        self.mode.clicked.connect(w.switch_review)
        self.tools = QWidget(self)
        self.bar = layout(self.tools, gap=1)
        self.tools.setFixedSize(125, 32)
        self.tools.setToolTip("")
        self.buttons()

    def buttons(self):
        w = self.w
        self.setToolTip(w.t("拖动可移动挂件，双击可折叠"))
        while self.bar.count():
            self.bar.takeAt(0).widget().deleteLater()
        self.mode.setVisible(not w.small)
        self.mode.setText(w.t("‹  返回待办") if w.reviewing else w.t("总结 ›"))
        self.mode.setToolTip(w.t("切换完成日历（Ctrl+H）"))
        if w.reviewing:
            self.mode.setGeometry(18, 14, 85 if w.t.english else 90, 27)
        elif w.t.english:
            self.mode.setGeometry(128, 14, 68, 27)
        else:
            self.mode.setGeometry(141, 14, 51, 27)
        self.mode.setStyleSheet(
            f"QToolButton {{color:{w.accent};background:rgba(255,255,255,{28 if w.cfg['dark'] else 176});font-size:13px;font-weight:bold;border-radius:9px;}} QToolButton:hover {{background:{w.tint};}}"
        )
        pin = w.cfg["pin"]
        self.bar.addWidget(
            button(
                "pinned" if pin else "pin",
                w.accent if pin else w.muted,
                w.t("取消置顶") if pin else w.t("始终置顶"),
                w.pin,
            )
        )
        self.bar.addWidget(
            button(
                "down" if w.small else "up",
                w.muted,
                w.t("展开") if w.small else w.t("折叠"),
                w.fold,
                17,
            )
        )
        self.bar.addWidget(button("dots", w.muted, w.t("更多设置"), w.menu, 18))
        self.bar.addWidget(button("close", w.muted, w.t("退出挂件"), w.close, 16))
        self.update()

    def resizeEvent(self, e):
        self.tools.move(self.width() - 137, 12)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            handle = self.w.windowHandle()
            if handle and hasattr(handle, "startSystemMove") and handle.startSystemMove():
                return
            self.drag = e.globalPos() - self.w.pos()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton and self.drag is not None:
            self.w.move(e.globalPos() - self.drag)

    def mouseReleaseEvent(self, e):
        self.drag = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.w.fold()

    def paintEvent(self, e):
        w = self.w
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(
            QRectF(0, 0, self.width(), self.height() + (0 if w.small else 22)), 18, 18
        )
        p.setClipPath(clip)
        if w.small:
            p.fillRect(self.rect(), QColor("#243957" if w.cfg["dark"] else "#e1efff"))
        else:
            p.save()
            p.scale(1, self.height() / 144)
            landscape(p, self.width(), w.cfg["dark"])
            p.restore()
        dt = datetime.now()
        n = len(w.tasks)
        done = sum(t["done"] for t in w.tasks)

        def draw(x, y, s, size, color, bold=False):
            font = QFont(self.font())
            font.setBold(bold)
            font.setPixelSize(size)
            p.setFont(font)
            p.setPen(QColor(color))
            p.drawText(x, y, s)

        if w.small:
            draw(18, 34, w.t("我的待办"), 16 if w.t.english else 17, w.ink, True)
            draw(
                103,
                34,
                w.t("{count} 项待办", count=n - done)
                if done < n
                else w.t("全部完成")
                if n
                else w.t("暂无待办"),
                13,
                w.accent,
            )
            return
        if w.reviewing:
            draw(22, 70, w.t("完成日历"), 24, w.ink, True)
            draw(23, 95, w.review.summary, 13, w.accent)
            return
        symbol("calendar", w.muted, 16).paint(p, 23, 20, 16, 16)
        draw(43, 33, w.t.day(dt, "banner"), 13, w.muted)
        if self.height() < 100:
            draw(22, 68, w.t("我的待办"), 21, w.ink, True)
            if n:
                draw(122, 67, f"{done} / {n}", 13, w.accent)
            return
        draw(22, 76, w.t("我的待办"), 27, w.ink, True)
        draw(
            24,
            104,
            w.t("已完成  {done} / {total}", done=done, total=n) if n else w.t("今天想做点什么？"),
            13,
            w.accent,
        )
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#c9ddf4" if not w.cfg["dark"] else "#546888"))
        p.drawRoundedRect(QRectF(24, 116, 126, 5), 2.5, 2.5)
        if done:
            p.setBrush(QColor(w.accent))
            p.drawRoundedRect(QRectF(24, 116, max(5, 126 * done / n), 5), 2.5, 2.5)


class Grip(QWidget):
    def __init__(self, w):
        super().__init__(w)
        self.setCursor(Qt.SizeFDiagCursor)
        self.setFixedSize(20, 20)
        self.w = w

    def paintEvent(self, e):
        p = QPainter(self)
        symbol("grip", self.w.dim, 15).paint(p, 0, 0, 15, 15)

    def mousePressEvent(self, e):
        self.origin = e.globalPos()
        self.start = self.w.size()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            delta = e.globalPos() - self.origin
            self.w.resize(self.start + QSize(delta.x(), delta.y()))


class TaskLabel(QLabel):
    def __init__(self, w, t):
        super().__init__()
        self.setTextFormat(Qt.PlainText)
        self.setText(re.sub(r"(\S{12})(?=\S)", r"\1" + chr(8203), t["text"]))
        self.setWordWrap(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setToolTip(w.t("双击编辑"))
        self.setStyleSheet("color:" + (w.dim if t["done"] else w.ink) + ";")
        font = QFont(w.font())
        font.setPixelSize(15)
        font.setStrikeOut(t["done"])
        self.setFont(font)
        self.edit = lambda: w.edit(t)

    def mouseDoubleClickEvent(self, e):
        self.edit()


class Widget(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg, self.tasks, self.archive = db.read()
        self.t = Text(self.cfg["language"])
        self.setLocale(self.t.locale)
        self.reviewing = False
        self.review = Review(self)
        self.list_position = 0
        self.setWindowFlags(
            Qt.Window
            | Qt.FramelessWindowHint
            | (Qt.WindowStaysOnTopHint if self.cfg["pin"] else Qt.Widget)
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(348, 344)
        self.small = False
        self.undo = None
        self.minute = None
        self.saving = False
        self.setWindowOpacity(max(0.5, min(1, self.cfg["opacity"] / 100)))
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.timeout.connect(self.save)
        self.style_ui()
        outer = layout(self, True, (7, 7, 7, 7))
        self.banner = Banner(self)
        outer.addWidget(self.banner)
        self.body = QWidget()
        outer.addWidget(self.body, 1)
        body = layout(self.body, True, (15, 15, 15, 10), 7)
        self.composer = QFrame()
        self.composer.setObjectName("composer")
        self.composer.setFixedHeight(46)
        add = layout(self.composer, margins=(14, 0, 7, 0), gap=3)
        self.entry = QLineEdit()
        self.entry.setMaxLength(500)
        self.entry.setAttribute(Qt.WA_InputMethodEnabled)
        self.entry.returnPressed.connect(self.add)
        add.addWidget(self.entry, 1)
        self.schedule = button(
            "calendar", self.muted, self.t("添加带提醒的待办"), lambda: self.edit(None), 18
        )
        add.addWidget(self.schedule)
        self.plus = button("plus", "white", self.t("添加（Enter）"), self.add, 20, 32)
        self.plus.setObjectName("add")
        add.addWidget(self.plus)
        body.addWidget(self.composer)
        self.carry_notice = QLabel()
        self.carry_notice.setObjectName("carryNotice")
        self.carry_notice.setWordWrap(True)
        body.addWidget(self.carry_notice)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        body.addWidget(self.scroll, 1)
        self.notice = QPushButton()
        self.notice.setCursor(Qt.PointingHandCursor)
        self.notice.clicked.connect(self.undo_delete)
        self.notice.hide()
        body.addWidget(self.notice)
        self.quote = QuoteBar(self)
        body.addWidget(self.quote)
        self.quote.refresh()
        self.grip = Grip(self)
        self.grip.raise_()
        self.render()
        self.resize(max(348, min(self.cfg["width"], 1200)), max(344, min(self.cfg["height"], 1600)))
        self.reposition()
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        traymenu = QMenu(self)
        self.show_action = traymenu.addAction("", self.reveal)
        self.quit_action = traymenu.addAction("", self.close)
        self.translate_controls()
        self.tray.setContextMenu(traymenu)
        self.tray.activated.connect(
            lambda reason: self.reveal()
            if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick)
            else None
        )
        self.tray.messageClicked.connect(self.reveal)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.wechat = WeChat(self)
        self.midnight = QTimer(self)
        self.midnight.setSingleShot(True)
        self.midnight.setTimerType(Qt.PreciseTimer)
        self.midnight.timeout.connect(self.tick)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(3000)
        QTimer.singleShot(0, self.tick)
        self.entry.setFocus()
        for seq, fn in [
            ("Ctrl+N", self.focus_add),
            ("Ctrl+H", self.switch_review),
            ("Esc", lambda: self.switch_review() if self.reviewing else None),
            ("Ctrl+P", self.pin),
            ("Ctrl+Q", self.close),
            ("Ctrl+Shift+Z", self.undo_delete),
        ]:
            QShortcut(QKeySequence(seq), self, activated=fn)

    def translate_notice(self):
        if self.undo:
            text = (
                "已归档 {count} 项    ·    撤销"
                if self.undo_archive
                else "已删除 {count} 项    ·    撤销"
            )
            self.notice.setText(self.t(text, count=len(self.undo)))

    def translate_controls(self):
        name = self.t(APP)
        self.setWindowTitle(name)
        QApplication.setApplicationDisplayName(name)
        self.entry.setPlaceholderText(self.t("添加待办…"))
        self.entry.setAccessibleName(self.t("新待办"))
        self.grip.setToolTip(self.t("拖动调整大小"))
        for control, text in [(self.schedule, "添加带提醒的待办"), (self.plus, "添加（Enter）")]:
            control.setToolTip(self.t(text))
            control.setAccessibleName(self.t(text))
        self.tray.setToolTip(name)
        self.show_action.setText(self.t("显示待办"))
        self.quit_action.setText(self.t("退出"))
        self.translate_notice()

    def set_language(self, code):
        if code not in ("en", "zh") or code == self.cfg["language"]:
            return
        self.cfg["language"] = code
        self.t = Text(code)
        self.setLocale(self.t.locale)
        self.translate_controls()
        self.quote.refresh()
        self.banner.buttons()
        self.changed()

    def reposition(self):
        x, y = self.cfg["x"], self.cfg["y"]
        screen = QApplication.screenAt(QPoint(x, y)) if None not in (x, y) else None
        rect = (screen or QApplication.primaryScreen()).availableGeometry()
        self.resize(min(self.width(), rect.width()), min(self.height(), rect.height()))
        if not screen:
            x, y = rect.right() - self.width() - 24, rect.top() + 38
        self.move(
            max(rect.left(), min(x, rect.right() - self.width() + 1)),
            max(rect.top(), min(y, rect.bottom() - self.height() + 1)),
        )

    def style_ui(self):
        (
            self.bg,
            self.ink,
            self.muted,
            self.dim,
            self.line,
            self.soft,
            self.accent,
            self.tint,
            self.warn,
        ) = DARK if self.cfg["dark"] else LIGHT
        self.setStyleSheet(f"""
        QWidget {{color:{self.ink};background:transparent;}}
        QFrame#composer {{background:{self.soft};border:1px solid {self.line};border-radius:12px;}}
        QLabel#carryNotice {{color:{self.accent};background:{self.soft};
            border-radius:8px;padding:5px 9px;font-size:13px;}}
        QCheckBox::indicator {{width:14px;height:14px;border:1px solid {self.dim};border-radius:4px;background:{self.soft};}}
        QCheckBox::indicator:checked {{background:{BLUE};border:3px solid {self.tint};width:10px;height:10px;}}
        QLineEdit {{border:none;selection-background-color:{BLUE};selection-color:white;}}
        QToolButton {{border:0;border-radius:8px;}}
        QToolButton:hover {{background:{self.tint};}}
        QToolButton#add,QPushButton#ok {{background:{BLUE};color:white;}}
        QToolButton#add:hover,QPushButton#ok:hover {{background:#205ccf;}}
        QFrame#row {{border-bottom:1px solid {self.line};}}
        QPushButton,QDateTimeEdit,QDialog QLineEdit {{background:{self.soft};border:1px solid {self.line};
            border-radius:7px;padding:6px 10px;}}
        QPushButton:hover {{background:{self.tint};}}
        QPushButton#fold {{background:transparent;border:0;text-align:left;padding:4px;color:{self.muted};}}
        QDialog,QMenu,QCalendarWidget QWidget,QCalendarWidget QAbstractItemView,QToolTip {{
            background:{self.bg};color:{self.ink};}}
        QMenu,QToolTip {{border:1px solid {self.line};padding:5px;}}
        QMenu::item {{padding:7px 24px;border-radius:5px;}}
        QMenu::item:selected {{background:{self.tint};}}
        QMenu::separator {{height:1px;background:{self.line};margin:4px;}}
        QScrollBar:vertical {{width:5px;background:transparent;}}
        QScrollBar::handle:vertical {{background:{self.dim};border-radius:2px;min-height:24px;}}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
        """)
        if hasattr(self, "banner"):
            self.quote.refresh_style()
            self.banner.buttons()
            self.schedule.setIcon(symbol("calendar", self.muted, 18))
            self.render()
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for i in range(7, 0, -1):
            p.setBrush(QColor(11, 30, 60, 3 + (7 - i) * 2))
            p.drawRoundedRect(
                QRectF(7 - i, 8 - i, self.width() - 14 + 2 * i, self.height() - 15 + 2 * i),
                18 + i,
                18 + i,
            )
        p.setBrush(QColor(self.bg))
        p.drawRoundedRect(QRectF(self.rect().adjusted(7, 7, -7, -7)), 18, 18)

    def update_banner_height(self):
        if self.small:
            height = 56
        elif self.reviewing:
            height = 110
        elif not self.quote.isHidden() and self.height() < 420:
            height = 84
        else:
            height = 144
        if self.banner.height() != height:
            self.banner.setFixedHeight(height)

    def resizeEvent(self, e):
        self.update_banner_height()
        self.grip.move(self.width() - 28, self.height() - 28)
        self.debounce.start(400)

    def moveEvent(self, e):
        self.debounce.start(400)

    def save(self):
        if self.saving:
            return False
        self.saving = True
        try:
            if not self.isMinimized():
                self.cfg.update(x=self.x(), y=self.y(), width=self.width())
            if not self.small:
                self.cfg["height"] = self.height()
            db.save(self.cfg, self.tasks, self.archive)
            return True
        except OSError as error:
            QMessageBox.critical(
                self,
                self.windowTitle(),
                self.t("本次修改未保存，请检查磁盘及权限。") + "\n" + str(error),
            )
            return False
        finally:
            self.saving = False

    def closeEvent(self, e):
        if self.save():
            self.wechat.stop()
            self.tray.hide()
            e.accept()
            QApplication.quit()
        else:
            e.ignore()

    def reveal(self):
        if self.small:
            self.fold()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def focus_add(self):
        self.reveal()
        if self.reviewing:
            self.switch_review()
        self.entry.setFocus()

    def switch_review(self):
        if self.small:
            self.fold()
        self.reviewing = not self.reviewing
        self.composer.setVisible(not self.reviewing)
        self.quote.refresh()
        self.banner.buttons()
        if self.reviewing:
            self.list_position = self.scroll.verticalScrollBar().value()
            self.review.month = date.today().replace(day=1)
            self.review.select()
        else:
            self.render()
            self.scroll.verticalScrollBar().setValue(self.list_position)
            self.entry.setFocus()

    def pin(self):
        self.cfg["pin"] = not self.cfg["pin"]
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.cfg["pin"])
        self.show()
        self.banner.buttons()
        self.save()

    def fold(self):
        if self.small:
            self.small = False
            self.setMaximumHeight(16777215)
            self.setMinimumHeight(344)
            self.body.show()
            self.grip.show()
            self.resize(self.width(), self.cfg["height"])
            self.cfg.update(x=self.x(), y=self.y())
            self.reposition()
        else:
            self.cfg["height"] = self.height()
            self.small = True
            self.body.hide()
            self.grip.hide()
            self.banner.setFixedHeight(56)
            self.setFixedHeight(70)
        self.banner.buttons()

    def row(self, t, *, carried=False):
        row = QFrame()
        row.setObjectName("row")
        box = layout(row, margins=(0, 10, 0, 10), gap=4)
        done = t["done"]
        box.addWidget(
            button(
                "check" if done else "circle",
                self.accent if done else self.dim,
                self.t("恢复待办") if done else self.t("标记完成"),
                lambda: self.toggle(t, "done"),
                21,
                32,
            )
        )
        info = layout(None, True, gap=3)
        title = layout(None, gap=6)
        title.addWidget(TaskLabel(self, t), 1)
        if carried:
            title.addWidget(label(self.t("已顺延"), self.accent, 12), 0, Qt.AlignVCenter)
        info.addLayout(title)
        if t["due"] and not done:
            late = t["due"] <= datetime.now().strftime(FORMAT)
            color = self.warn if late else self.accent
            text = (self.t("已到期  ") if late else "") + self.t.due(t["due"])
            due = QPushButton(" " + text)
            due.setIcon(symbol("clock", color, 13))
            due.setIconSize(QSize(13, 13))
            due.setStyleSheet(
                f"border:0;background:transparent;padding:0;color:{color};font-size:12px"
            )
            due.setCursor(Qt.PointingHandCursor)
            due.clicked.connect(lambda: self.edit(t))
            info.addWidget(due, 0, Qt.AlignLeft)
        box.addLayout(info, 1)
        if not done:
            box.addWidget(
                button(
                    "favorite" if t["star"] else "star",
                    "#f5ad32" if t["star"] else self.dim,
                    self.t("取消星标") if t["star"] else self.t("星标置前"),
                    lambda: self.toggle(t, "star"),
                    18,
                    27,
                )
            )
        more = button("dots", self.dim, self.t("编辑或删除"), lambda: self.actions(t, more), 16, 26)
        box.addWidget(more)
        return row

    def render(self):
        self.banner.update()
        before = self.scroll.verticalScrollBar().value()
        if self.reviewing:
            self.carry_notice.hide()
            self.replace_content(self.review.build(), before)
            return
        content = QWidget()
        box = layout(content, True)
        ordered = db.order(self.tasks)
        todo = [t for t in ordered if not t["done"]]
        done = [t for t in ordered if t["done"]]
        today = date.today().isoformat()
        carried_count = 0
        self.rows = {}
        for t in todo:
            carried = t.get("created_on", today) < today
            carried_count += carried
            self.rows[id(t)] = self.row(t, carried=carried)
            box.addWidget(self.rows[id(t)])
        self.carry_notice.setText(self.t("已顺延 {count} 项未完成待办", count=carried_count))
        self.carry_notice.setVisible(carried_count > 0)
        if not todo:
            box.addStretch()
            pic = QLabel()
            pic.setPixmap(symbol("check" if done else "calendar", self.accent, 38).pixmap(38, 38))
            box.addWidget(pic, 0, Qt.AlignHCenter)
            box.addSpacing(10)
            box.addWidget(
                label(self.t("全部完成啦") if done else self.t("还没有待办"), self.ink, 16, True),
                0,
                Qt.AlignHCenter,
            )
            box.addSpacing(5)
            box.addWidget(
                label(
                    self.t("休息一下吧") if done else self.t("在上方输入内容，按回车添加"),
                    self.muted,
                    13,
                ),
                0,
                Qt.AlignHCenter,
            )
            box.addSpacing(10)
        if done:
            box.addSpacing(9)
            fold = QPushButton("  " + self.t("已完成") + "  " + str(len(done)))
            fold.setObjectName("fold")
            fold.setIcon(symbol("down" if self.cfg["expanded"] else "right", self.muted, 14))
            fold.setCursor(Qt.PointingHandCursor)
            fold.clicked.connect(lambda: self.toggle(self.cfg, "expanded"))
            box.addWidget(fold)
            if self.cfg["expanded"]:
                for t in done:
                    box.addWidget(self.row(t))
        box.addStretch()
        self.replace_content(content, before)

    def replace_content(self, content, before):
        old = self.scroll.takeWidget()
        if old:
            old.deleteLater()
        self.scroll.setWidget(content)
        self.scroll.verticalScrollBar().setValue(before)

    def changed(self):
        self.render()
        self.save()

    def toggle(self, obj, key):
        if key == "done":
            db.toggle_done(obj)
        else:
            obj[key] = not obj[key]
        self.changed()

    def add(self):
        text = self.entry.text().strip()
        if text:
            new = db.task(text)
            self.tasks.insert(0, new)
            self.entry.clear()
            self.changed()
            self.scroll.ensureWidgetVisible(self.rows[id(new)], 0, 8)
        self.entry.setFocus()

    def actions(self, t, b):
        menu = QMenu(self)
        edit = menu.addAction(self.t("编辑 / 提醒"))
        delete = menu.addAction(self.t("删除并移出总结") if t["done"] else self.t("删除"))
        action = menu.exec_(b.mapToGlobal(QPoint(0, b.height())))
        menu.deleteLater()
        if action == edit:
            self.edit(t)
        elif action == delete:
            self.remove([t])

    def remove(self, items, archive=False):
        ids = {id(t) for t in items}
        # A menu may have stayed open while midnight moved its items into history.
        removed = [(i, t) for i, t in enumerate(self.tasks) if id(t) in ids]
        if not removed:
            return
        self.undo = removed
        self.tasks = [t for t in self.tasks if id(t) not in ids]
        if archive:
            self.archive.extend(t for _, t in removed)
        self.undo_archive = archive
        self.translate_notice()
        self.notice.show()
        QTimer.singleShot(
            7000, lambda current=self.undo: self.notice.hide() if self.undo is current else None
        )
        self.changed()

    def undo_delete(self):
        if self.undo:
            ids = {id(t) for _, t in self.undo}
            self.archive = [t for t in self.archive if id(t) not in ids]
            for i, t in self.undo:
                self.tasks.insert(i, t)
            db.archive_before(self.tasks, self.archive, date.today())
            self.undo = None
            self.notice.hide()
            self.changed()

    def edit(self, t):
        d = QDialog(self)
        d.setWindowTitle(self.t("编辑待办") if t else self.t("添加待办"))
        d.setMinimumWidth(334)
        v = layout(d, True, (18, 18, 18, 18), 12)
        text = QLineEdit(t["text"] if t else self.entry.text())
        text.setMaxLength(500)
        text.setPlaceholderText(self.t("待办内容"))
        v.addWidget(text)
        enabled = QCheckBox(self.t("定时提醒"))
        enabled.setChecked(not t or bool(t["due"]))
        v.addWidget(enabled)
        when = QDateTimeEdit()
        when.setLocale(self.t.locale)
        when.setDisplayFormat("MMM d, yyyy   HH:mm" if self.t.english else "yyyy-MM-dd   HH:mm")
        when.setCalendarPopup(True)
        when.calendarWidget().setLocale(self.t.locale)
        when.calendarWidget().setFirstDayOfWeek(Qt.Monday)
        when.setDateTime(
            QDateTime.fromString(t["due"], "yyyy-MM-dd HH:mm")
            if t and t["due"]
            else QDateTime.currentDateTime().addSecs(3600)
        )
        when.setEnabled(enabled.isChecked())
        enabled.toggled.connect(when.setEnabled)
        v.addWidget(when)
        hint = label(self.t("挂件运行时提醒，退出后下次启动时补提醒。"), self.muted, 12)
        hint.setWordWrap(True)
        v.addWidget(hint)
        star = QCheckBox(self.t("星标置前"))
        star.setChecked(bool(t and t["star"]))
        v.addWidget(star)
        bottom = layout(None, gap=8)
        bottom.addStretch()
        cancel = QPushButton(self.t("取消"))
        cancel.clicked.connect(d.reject)
        ok = QPushButton(self.t("保存"))
        ok.setObjectName("ok")
        ok.setDefault(True)
        ok.setEnabled(bool(text.text().strip()))
        text.textChanged.connect(lambda s: ok.setEnabled(bool(s.strip())))
        ok.clicked.connect(d.accept)
        bottom.addWidget(cancel)
        bottom.addWidget(ok)
        v.addLayout(bottom)
        if d.exec_() == QDialog.Accepted:
            due = when.dateTime().toString("yyyy-MM-dd HH:mm") if enabled.isChecked() else None
            if not t:
                t = db.task("")
                self.entry.clear()
                self.tasks.insert(0, t)
            if due != t["due"]:
                t["notified"] = False
            t.update(text=text.text().strip(), due=due, star=star.isChecked())
            self.changed()
        d.deleteLater()

    def settings_menu(self):
        m = QMenu(self)

        def check(menu, name, value, fn):
            a = menu.addAction(name)
            a.setCheckable(True)
            a.setChecked(value)
            a.triggered.connect(fn)
            return a

        m.addAction(
            self.t("返回待办") if self.reviewing else self.t("总结 · 完成日历"), self.switch_review
        )
        m.addSeparator()
        check(m, self.t("始终置顶"), self.cfg["pin"], self.pin)
        check(m, self.t("深色模式"), self.cfg["dark"], self.theme)
        if not self.t.english:
            check(m, "显示每日金句", self.cfg["daily_quote"], self.show_daily_quote)
        wxname = "WeChat" if self.t.english else "微信"
        wxstatus = {
            "connected": ("已连接", "Connected"),
            "expired": ("请重新绑定", "Reconnect"),
            "disk": ("保存失败", "Save failed"),
            "retry": ("重连中", "Reconnecting"),
            "invalid": ("请检查凭据", "Check login"),
        }.get(self.wechat.kind, ("绑定", "Connect"))
        m.addAction(wxname + " · " + wxstatus[self.t.english], self.wechat.open_dialog)
        language = m.addMenu("Language" if self.t.english else "语言 / Language")
        for code, name in (("zh", "简体中文"), ("en", "English")):
            check(
                language,
                name,
                self.cfg["language"] == code,
                lambda _, code=code: self.set_language(code),
            )
        opacity = m.addMenu(self.t("不透明度"))
        for n in [100, 90, 80, 70, 60]:
            check(opacity, str(n) + "%", self.cfg["opacity"] == n, lambda _, n=n: self.opacity(n))
        try:
            check(m, self.t("登录时启动"), db.startup(), self.startup)
        except OSError:
            m.addAction(self.t("自启设置不可用")).setEnabled(False)
        m.addSeparator()
        m.addAction(
            self.t("打开数据文件夹"),
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(db.DATA))),
        )
        done = [t for t in self.tasks if t["done"]]
        m.addAction(
            self.t("归档已完成（保留总结）"), lambda: self.remove(done, archive=True)
        ).setEnabled(bool(done))
        m.addSeparator()
        m.addAction(self.t("最小化"), self.showMinimized)
        m.addAction(self.t("退出挂件"), self.close)
        return m

    def menu(self):
        m = self.settings_menu()
        m.exec_(
            self.banner.mapToGlobal(QPoint(self.banner.width() - m.sizeHint().width() - 10, 44))
        )
        m.deleteLater()

    def startup(self, enabled):
        try:
            db.startup(enabled)
        except OSError as e:
            QMessageBox.warning(self, self.windowTitle(), str(e))

    def show_daily_quote(self, enabled):
        self.cfg["daily_quote"] = enabled
        self.quote.refresh()
        self.save()

    def theme(self):
        self.cfg["dark"] = not self.cfg["dark"]
        self.style_ui()
        self.save()

    def opacity(self, n):
        self.cfg["opacity"] = n
        self.setWindowOpacity(n / 100)
        self.save()

    def tick(self):
        bind = db.DATA / "activate-wechat"
        if bind.exists():
            try:
                bind.unlink()
                self.reveal()
                QTimer.singleShot(0, self.wechat.open_dialog)
            except OSError:
                pass
        wake = db.DATA / "activate"
        if wake.exists():
            try:
                wake.unlink()
                self.reveal()
            except OSError:
                pass
        clock = datetime.now()
        now = clock.strftime(FORMAT)
        # Recalculate against local wall time after sleep, clock or timezone changes.
        if now != self.minute or not self.midnight.isActive():
            tomorrow = (clock + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            self.midnight.start(max(1, ceil((tomorrow.timestamp() - clock.timestamp()) * 1000)))
        if now != self.minute:
            new_day = self.minute is None or self.minute[:10] != now[:10]
            self.minute = now
            if new_day:
                today = clock.date()
                archived = db.archive_before(self.tasks, self.archive, today)
                undated = [t for t in self.tasks if "created_on" not in t]
                for t in undated:
                    # Start tracking legacy tasks from the first day this version sees them.
                    t["created_on"] = today.isoformat()
                if archived or undated:
                    self.save()
                self.quote.refresh()
                self.render()
            elif not self.reviewing and any(t["due"] and not t["done"] for t in self.tasks):
                self.render()
            else:
                self.banner.update()
        due = [
            t
            for t in self.tasks
            if not t["done"] and t["due"] and t["due"] <= now and not t["notified"]
        ]
        if due:
            for t in due:
                t["notified"] = True
            self.save()
            msg = "\n".join(t["text"] for t in due)
            if self.tray.isVisible() and self.tray.supportsMessages():
                self.tray.showMessage(self.t("待办提醒"), msg, QSystemTrayIcon.Information, 10000)
            else:
                self.reveal()
                alert = QMessageBox(self)
                alert.setTextFormat(Qt.PlainText)
                alert.setWindowTitle(self.t("待办提醒"))
                alert.setText(msg)
                alert.setAttribute(Qt.WA_DeleteOnClose)
                alert.open()


def create_app():
    if db.WINDOWS:
        # Use the Unicode path directly, including on non-Chinese systems.
        plugins = Path(sys.executable).parent / "PyQt5" / "Qt5" / "plugins"
        if plugins.is_dir():
            QApplication.setLibraryPaths([str(plugins)])
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("Daypin")
    app.setApplicationDisplayName(APP)
    app.setWindowIcon(QIcon(logo()))
    families = QFontDatabase().families()
    font = QFont(
        next(
            (
                f
                for f in [
                    "Microsoft YaHei UI",
                    "Noto Sans CJK SC",
                    "Microsoft YaHei",
                    "WenQuanYi Micro Hei",
                ]
                if f in families
            ),
            "Sans Serif",
        )
    )
    font.setPixelSize(14)
    app.setFont(font)
    return app


def main():
    app = create_app()
    try:
        db.DATA.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(db.DATA / "daypin.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            if lock.error() == QLockFile.LockFailedError:
                request = "activate-wechat" if "--wechat" in sys.argv[1:] else "activate"
                (db.DATA / request).touch()
                return 0
            raise OSError("无法锁定数据文件夹")
        w = Widget()
    except (OSError, ValueError, TypeError, AttributeError) as error:
        t = Text(db.saved_language())
        detail = t(str(error)) if str(error) in db.READ_ERRORS else str(error)
        QMessageBox.critical(
            None, t(APP), t("读取待办失败，已保留原文件。") + "\n" + str(db.FILE) + "\n" + detail
        )
        return 1
    w.show()
    if "--wechat" in sys.argv[1:]:
        QTimer.singleShot(0, w.wechat.open_dialog)
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
