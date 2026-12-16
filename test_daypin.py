"""Run with python3 test_daypin.py. All changes use a disposable directory."""

import os
import tempfile
import unittest

from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QToolButton, QPushButton, QMessageBox, QLineEdit, QCheckBox

temp = tempfile.TemporaryDirectory()
os.environ["DAYPIN_DATA"] = temp.name
os.environ["XDG_CONFIG_HOME"] = temp.name
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import daypin as ui  # noqa: E402 - set a disposable data path before importing storage

app = ui.create_app()
db = ui.db


class Tests(unittest.TestCase):
    def setUp(self):
        db.FILE.unlink(missing_ok=True)
        self.w = ui.Widget()
        self.w.set_language("zh")
        self.w.show()
        QTest.qWait(20)

    def tearDown(self):
        self.w.hide()
        self.w.deleteLater()
        QTest.qWait(10)

    def add(self, text):
        self.w.entry.setText(text)
        QTest.keyClick(self.w.entry, Qt.Key_Return)
        QTest.qWait(5)

    def test_list(self):
        w = self.w
        self.add("   ")
        self.assertFalse(w.tasks)
        self.add("  读书  ")
        self.add("游泳")
        a, b = w.tasks

        def click(t, tip):
            bt = next(b for b in w.rows[id(t)].findChildren(QToolButton) if b.toolTip() == tip)
            QTest.mouseClick(bt, Qt.LeftButton)
            QTest.qWait(10)

        click(b, "星标置前")
        self.assertEqual(db.order(w.tasks)[0]["text"], "读书")
        click(b, "标记完成")
        self.assertTrue(b["done"])
        w.remove([a])
        self.assertEqual(len(w.tasks), 1)
        w.notice.click()
        self.assertEqual(w.tasks, [a, b])
        w.remove([b])
        self.assertEqual(w.tasks, [a])
        w.undo_delete()
        self.assertEqual(db.read()[1], w.tasks)

    def test_edit(self):
        def accept():
            d = app.activeModalWidget()
            d.findChild(QLineEdit).setText("测试提醒")
            d.findChildren(QCheckBox)[1].setChecked(True)
            next(b for b in d.findChildren(QPushButton) if b.text() == "保存").click()

        QTimer.singleShot(10, accept)
        self.w.schedule.click()
        a = self.w.tasks[0]
        self.assertEqual(a["text"], "测试提醒")
        self.assertTrue(a["due"] and a["star"])
        a["due"] = "2020-01-01 00:00"
        self.w.tray.hide()
        self.w.tick()
        self.assertTrue(db.read()[1][0]["notified"])
        for d in self.w.findChildren(QMessageBox):
            d.accept()
        self.w.tick()

    def test_layout(self):
        w = self.w
        w.pin()
        w.theme()
        w.opacity(80)
        w.resize(437, 583)
        w.move(40, 10)
        w.fold()
        self.assertEqual(w.height(), 70)
        w.fold()
        self.assertEqual(w.height(), 583)
        w.save()
        cfg, _, _ = db.read()
        self.assertEqual(
            (cfg["pin"], cfg["dark"], cfg["opacity"], cfg["width"], cfg["height"]),
            (False, True, 80, 437, 583),
        )
        self.assertEqual((cfg["x"], cfg["y"]), (40, 10))
        if not db.WINDOWS:
            self.assertTrue(db.startup(True))
            self.assertFalse(db.startup(False))

    def test_duplicate(self):
        self.add("hello")
        self.add("hello")
        self.w.remove([self.w.tasks[1]])
        self.assertEqual(len(self.w.tasks), 1)
        self.w.undo_delete()
        self.assertEqual(len(self.w.tasks), 2)

    def test_load(self):
        self.add("汉字与 emoji 🍊")
        self.w.theme()
        w2 = ui.Widget()
        self.assertEqual(w2.tasks, self.w.tasks)
        self.assertTrue(w2.cfg["dark"])
        w2.deleteLater()

    def test_review(self):
        from datetime import datetime, date
        from review import DayCell

        w = self.w
        self.add("二月小结")
        self.add("跨年")
        self.add("第二项")
        self.add("次日")
        for t, d in zip(
            w.tasks,
            ["2024-03-01 00:01", "2024-02-29 18:00", "2023-12-31 12:00", "2024-02-29 09:00"],
        ):
            db.toggle_done(t, datetime.fromisoformat(d))
        w.entry.setText("未提交的草稿")
        w.banner.mode.click()
        w.review.month = date(2024, 1, 1)
        w.review.shift(-1)
        self.assertEqual(w.review.month, date(2023, 12, 1))
        w.review.shift(2)
        self.assertEqual(w.review.summary, "2月完成 2 项  ·  共 1 天")

        def cell(day):
            return w.scroll.widget().findChild(DayCell, day)

        self.assertEqual(cell("2024-02-29").count, 2)
        QTest.mouseClick(cell("2024-02-29"), Qt.LeftButton)
        self.assertEqual(w.review.selected, date(2024, 2, 29))

        def labels():
            return [label.text() for label in w.scroll.widget().findChildren(ui.QLabel)]

        self.assertLess(labels().index("第二项"), labels().index("二月小结"))
        self.assertNotIn("次日", labels())
        self.assertIn("18:00", labels())
        cell("2024-02-27").click()
        self.assertIn("当天没有完成记录", labels())
        w.review.shift(1)
        self.assertIn("次日", labels())
        w.theme()
        w.fold()
        w.fold()
        self.assertEqual(w.banner.height(), 110)
        w.banner.mode.click()
        self.assertFalse(w.reviewing)
        self.assertEqual(w.entry.text(), "未提交的草稿")

    def test_archive(self):
        w = self.w
        self.add("同名")
        self.add("同名")
        a, b = w.tasks
        w.toggle(a, "done")
        self.assertIsNotNone(a["completed_at"])
        w.toggle(a, "done")
        self.assertIsNone(a["completed_at"])
        self.assertEqual(db.by_day(w.tasks, w.archive), {})
        w.toggle(a, "done")
        w.toggle(b, "done")
        w.remove([a, b], archive=True)
        self.assertEqual(len(w.archive), 2)
        self.assertFalse(w.tasks)
        w.switch_review()
        self.assertIn("完成 2 项", w.review.summary)
        w.undo_delete()
        self.assertFalse(w.archive)
        self.assertEqual(len(w.tasks), 2)
        self.assertIn("完成 2 项", w.review.summary)
        w.remove([a])
        self.assertIn("完成 1 项", w.review.summary)
        w.remove([b], archive=True)
        w2 = ui.Widget()
        self.assertEqual(w2.archive, [b])
        self.assertFalse(w2.tasks)
        w2.switch_review()
        self.assertIn("完成 1 项", w2.review.summary)
        w2.deleteLater()

    def test_midnight(self):
        from datetime import datetime
        from unittest.mock import patch

        w = self.w
        last = datetime(2026, 12, 31, 23, 59, 59, 750000)
        first = datetime(2027, 1, 1)
        old, fresh = db.task("同名"), db.task("同名")
        db.toggle_done(old, last)
        pending = db.task("保留提醒", "2027-01-01 07:00", created_on=last.date())
        pending["star"] = True
        w.tasks = [old, pending]
        w.entry.setText("未提交的草稿")
        with patch.object(ui, "datetime") as clock, patch.object(ui, "date") as day:
            clock.now.return_value = last
            day.today.return_value = last.date()
            w.minute = None
            w.tick()
            self.assertEqual(w.midnight.interval(), 250)
            self.assertTrue(w.midnight.isActive())
            self.assertEqual(w.tasks, [old, pending])
            self.assertTrue(w.carry_notice.isHidden())
            menu = w.settings_menu()
            clock.now.return_value = first
            day.today.return_value = first.date()
            db.toggle_done(fresh, first)
            w.tasks.append(fresh)
            w.midnight.timeout.emit()
            self.assertEqual(w.tasks, [pending, fresh])
            self.assertTrue(pending["star"])
            self.assertFalse(pending["notified"])
            self.assertFalse(w.carry_notice.isHidden())
            self.assertEqual(w.carry_notice.text(), "已顺延 1 项未完成待办")
            self.assertIn(
                "已顺延", [label.text() for label in w.rows[id(pending)].findChildren(ui.QLabel)]
            )
            self.assertEqual(w.entry.text(), "未提交的草稿")
            self.assertEqual(w.quote.current, ui.quote_for(first.date()))
            next(a for a in menu.actions() if "归档已完成" in a.text()).trigger()
            menu.deleteLater()
            w.tick()
            self.assertEqual(w.archive, [old])
            self.assertEqual(db.read()[1:], ([pending, fresh], [old]))
            self.assertEqual(
                db.by_day(w.tasks, w.archive), {"2026-12-31": [old], "2027-01-01": [fresh]}
            )

    def test_legacy_carry_over_after_restart(self):
        from datetime import datetime, timedelta
        from unittest.mock import patch

        now = datetime.now()
        later = now + timedelta(days=3)
        legacy = db.task("旧版待办")
        del legacy["created_on"]
        db.save(self.w.cfg, [legacy], [])
        w = ui.Widget()
        w.tick()
        self.assertTrue(w.carry_notice.isHidden())
        self.assertEqual(db.read()[1][0]["created_on"], now.date().isoformat())
        w.deleteLater()
        with patch.object(ui, "datetime") as clock, patch.object(ui, "date") as day:
            clock.now.return_value = later
            day.today.return_value = later.date()
            w = ui.Widget()
            w.tick()
            w.set_language("en")
            self.assertEqual(w.carry_notice.text(), "1 carried over from earlier days")
            w.switch_review()
            self.assertTrue(w.carry_notice.isHidden())
            w.switch_review()
            self.assertFalse(w.carry_notice.isHidden())
            item = w.tasks[0]
            w.toggle(item, "done")
            self.assertTrue(w.carry_notice.isHidden())
            w.toggle(item, "done")
            self.assertFalse(w.carry_notice.isHidden())
            w.deleteLater()

    def test_restart_and_wake(self):
        from datetime import datetime, timedelta
        from unittest.mock import patch

        now = datetime.now()
        past = [db.task(str(n)) for n in range(3)]
        for item in past:
            db.toggle_done(item, now - timedelta(days=1))
        db.save(self.w.cfg, past, [])
        w = ui.Widget()
        w.show()
        QTest.qWait(20)
        self.assertEqual(db.read()[1:], ([], past))
        self.assertIn(
            "还没有待办", [label.text() for label in w.scroll.widget().findChildren(ui.QLabel)]
        )
        fresh = db.task("今天完成")
        db.toggle_done(fresh, now)
        w.tasks.append(fresh)
        w.switch_review()
        w.review.select(now.date())
        later = now + timedelta(days=35)
        with patch.object(ui, "datetime") as clock, patch("review.date", wraps=ui.date) as day:
            clock.now.return_value = later
            day.today.return_value = later.date()
            w.tick()
            self.assertEqual(w.review.selected, later.date())
            self.assertEqual(w.review.month, later.date().replace(day=1))
            self.assertEqual(db.read()[1:], ([], past + [fresh]))
        w.deleteLater()

    def test_undo_across_midnight(self):
        from datetime import datetime, timedelta

        w = self.w
        old = db.task("昨天完成")
        db.toggle_done(old, datetime.now() - timedelta(days=1))
        w.tasks = [old]
        w.remove([old])
        w.undo_delete()
        self.assertEqual(db.read()[1:], ([], [old]))

    def test_undated(self):
        db.FILE.write_text(
            '{"tasks":[{"done":true,"text":"以前的记录","due":"2023-01-01 00:00"}]}',
            encoding="utf-8",
        )
        w2 = ui.Widget()
        w2.tick()
        w2.switch_review()
        self.assertIn("完成 0 项", w2.review.summary)
        btn = next(
            b for b in w2.scroll.widget().findChildren(QToolButton) if "日期未知" in b.text()
        )
        btn.click()
        self.assertIn(
            "以前的记录", [label.text() for label in w2.scroll.widget().findChildren(ui.QLabel)]
        )
        w2.save()
        self.assertFalse(db.read()[1])
        self.assertIsNone(db.read()[2][0]["completed_at"])
        w2.deleteLater()

    def test_language_menu_and_persistence(self):
        from copy import deepcopy

        w = self.w
        self.add("完成日历")
        self.add("Use English 和中文")
        w.toggle(w.tasks[0], "done")
        w.remove([w.tasks[0]], archive=True)
        w.entry.setText("草稿 draft")
        before = deepcopy((w.tasks, w.archive))
        menu = w.settings_menu()
        languages = next(a.menu() for a in menu.actions() if a.text() == "语言 / Language")
        next(a for a in languages.actions() if a.text() == "English").trigger()
        self.assertEqual(w.windowTitle(), "Daypin")
        self.assertEqual(w.show_action.text(), "Show Daypin")
        self.assertEqual(w.entry.placeholderText(), "Add a task…")
        self.assertEqual(w.entry.text(), "草稿 draft")
        self.assertIn("Undo", w.notice.text())
        self.assertEqual((w.tasks, w.archive), before)
        self.assertEqual(db.read()[0]["language"], "en")
        w2 = ui.Widget()
        self.assertEqual(w2.entry.placeholderText(), "Add a task…")
        self.assertEqual((w2.tasks, w2.archive), before)
        w2.deleteLater()
        w.switch_review()
        w.review.select(ui.date.today())
        self.assertIn("1 done", w.review.summary)
        self.assertIn("1 active day", w.review.summary)
        self.assertIn(
            "Use English 和中文",
            [label.text() for label in w.scroll.widget().findChildren(ui.QLabel)],
        )
        w.set_language("zh")
        self.assertEqual(w.review.selected, ui.date.today())
        self.assertIn("完成 1 项", w.review.summary)
        w.focus_add()
        self.assertEqual(w.entry.text(), "草稿 draft")
        w.undo_delete()
        self.assertEqual(len(w.tasks), 2)
        self.assertFalse(w.archive)

    def test_english_dates_and_dialog(self):
        from datetime import date, timedelta

        w = self.w
        w.set_language("en")
        self.assertEqual(w.t.day(date(2024, 2, 29), "history"), "Thursday, Feb 29")
        self.assertEqual(w.t.day(date(2024, 2, 29), "month"), "Feb 2024")
        self.assertEqual(list(w.t.weekdays()), "Mon Tue Wed Thu Fri Sat Sun".split())
        for offset, word in [(-1, "Yesterday"), (0, "Today"), (1, "Tomorrow")]:
            self.assertEqual(
                w.t.due((date.today() + timedelta(days=offset)).isoformat() + " 17:30"),
                word + " 17:30",
            )
        info = []

        def inspect_editor():
            d = app.activeModalWidget()
            when = d.findChild(ui.QDateTimeEdit)
            info.extend(
                [
                    d.windowTitle(),
                    when.calendarWidget().locale().name(),
                    [b.text() for b in d.findChildren(QPushButton)],
                ]
            )
            d.reject()

        QTimer.singleShot(20, inspect_editor)
        w.edit(None)
        self.assertEqual(info[:2], ["Add task", "en_US"])
        self.assertIn("Save", info[2])
        w.tasks = [db.task("提醒", "2024-02-29 15:04")]
        w.tray.hide()
        w.tick()
        alert = w.findChild(QMessageBox)
        self.assertEqual(alert.windowTitle(), "Task reminder")
        self.assertEqual(alert.text(), "提醒")
        alert.accept()

    def test_legacy_language(self):
        db.FILE.write_text('{"settings":{"dark":true},"tasks":[]}', encoding="utf-8")
        cfg, _, _ = db.read()
        self.assertEqual(cfg["language"], "zh")
        self.assertTrue(cfg["dark"])
        w = self.w
        w.fold()
        w.set_language("en")
        w.fold()
        self.assertEqual(w.banner.mode.text(), "Review ›")
        w.set_language("zh")
        self.assertEqual(w.banner.mode.text(), "总结 ›")

    def test_wechat_import(self):
        import wechat as wx
        from datetime import datetime
        from unittest.mock import patch

        c = self.w.wechat
        c.account = dict(bot="bot", owner="owner", token="TEST-ONLY", cursor="", base=wx.ORIGIN)

        def msg(**kw):
            m = dict(
                message_type=1,
                message_id=9876543210123456789,
                from_user_id="owner",
                to_user_id="bot",
                create_time_ms=int(datetime(2026, 12, 31, 23, 30).timestamp() * 1000),
                item_list=[{"type": 1, "text_item": {"text": "！明天 09:00 年度计划"}}],
            )
            return dict(m, **kw)

        self.w.entry.setText("draft")
        payload = {
            "ret": 0,
            "msgs": [
                msg(),
                msg(),
                msg(message_id=2, group_id="bad"),
                msg(message_id=3, from_user_id="other"),
                msg(message_id=4, message_type=2),
                msg(message_id=5, to_user_id="another"),
                msg(message_id=6, item_list=[{"type": 2}]),
            ],
            "get_updates_buf": "next",
        }
        with patch.object(db, "save", side_effect=OSError()):
            c.handle_updates(payload)
            self.assertFalse(self.w.tasks)
            self.assertEqual(c.account["cursor"], "")
        c.handle_updates(payload)
        self.assertEqual(c.account["cursor"], "next")
        c.handle_updates(payload)
        self.assertEqual(self.w.entry.text(), "draft")
        self.assertEqual(len(self.w.tasks), 1)
        t = self.w.tasks[0]
        self.assertEqual((t["text"], t["star"], t["due"]), ("年度计划", True, "2027-01-01 09:00"))
        self.assertNotIn("TEST-ONLY", db.FILE.read_text())
        self.w.toggle(t, "done")
        self.w.remove([t], archive=True)
        w2 = ui.Widget()
        w2.wechat.account = c.account.copy()
        w2.wechat.handle_updates(payload)
        self.assertEqual(w2.tasks, [])
        self.assertEqual(len(w2.archive), 1)
        w2.wechat.stop()
        w2.deleteLater()
        c.handle_updates({"errcode": -14})
        self.assertIsNone(c.account)
        self.assertEqual(c.kind, "expired")

    def test_wechat_login(self):
        import wechat as wx
        from unittest.mock import Mock

        c = self.w.wechat
        c.fetch = Mock()
        dialog = wx.LinkDialog(c)
        c.dialog = dialog
        c.start(True)
        self.assertEqual(c.kind, "loading")
        c.receive(c.epoch, "qr", dict(qrcode="test", qrcode_img_content="https://example.org/test"))
        self.assertEqual(c.kind, "scan")
        self.assertFalse(dialog.picture.pixmap().isNull())
        c.receive(c.epoch, "status", dict(status="need_verifycode"))
        self.assertEqual(c.kind, "pin")
        dialog.pin.setText("1234")
        dialog.handle()
        c.fetch.assert_called_with("status", wx.ORIGIN, dict(qrcode="test", verify_code="1234"))
        c.receive(
            c.epoch,
            "status",
            dict(
                status="confirmed",
                bot_token="TEST",
                ilink_bot_id="bot",
                ilink_user_id="me",
                baseurl=wx.ORIGIN,
            ),
        )
        c.timer.stop()
        try:
            self.assertEqual(wx.load_session(), c.account)
            self.assertEqual(c.kind, "connected")
            if not db.WINDOWS:
                self.assertEqual(wx.session_file().stat().st_mode & 0o777, 0o600)
        finally:
            c.disconnect_local()
        self.assertFalse(wx.session_file().exists())
        old = c.epoch
        c.start(False)
        c.stop()
        c.receive(
            old + 1,
            "status",
            dict(status="confirmed", bot_token="TEST", ilink_bot_id="bot", ilink_user_id="me"),
        )
        self.assertIsNone(c.account)
        c.dialog = None
        dialog.deleteLater()

    def test_wechat_input_and_origin(self):
        import wechat as wx

        now = ui.datetime(2026, 12, 15, 18, 30)
        for url in [
            "http://ilinkai.weixin.qq.com",
            "https://evil.com",
            "https://ilinkai.weixin.qq.com.evil.com",
            "https://user@ilinkai.weixin.qq.com",
            "https://ilinkai.weixin.qq.com/a",
        ]:
            with self.assertRaises(ValueError):
                wx.origin(url)
        self.assertEqual(
            wx.parse_task("Run errands", now), db.task("Run errands", created_on=now.date())
        )
        self.assertEqual(
            wx.parse_task("tomorrow 9:30 Morning walk", now)["due"], "2026-12-16 09:30"
        )
        self.assertEqual(wx.parse_task("明天 29:00 无效", now)["text"], "明天 29:00 无效")
        self.assertIsNone(wx.parse_task("   ", now))
        self.assertEqual(wx.parse_task("删除所有待办", now)["text"], "删除所有待办")
        self.assertFalse(self.w.wechat.timer.isActive())
        self.assertIsNone(self.w.wechat.account)

    def test_quote_cycle(self):
        from datetime import date, datetime, timedelta
        from unittest.mock import patch
        from urllib.parse import urlsplit

        w = self.w
        q = w.quote
        self.assertTrue(q.isVisible())
        self.assertEqual(len(set(t.text for t in ui.QUOTES)), len(ui.QUOTES))
        for t in ui.QUOTES:
            self.assertEqual(urlsplit(t.url).hostname, "paper.people.com.cn")
            self.assertTrue(t.url.startswith("https://"))
            date.fromisoformat(t.published)
        today = date.today()
        self.assertEqual(q.current, ui.quote_for(today))
        self.assertEqual(q.current, ui.quote_for(today + timedelta(days=len(ui.QUOTES))))
        self.add("保存清单")
        w.entry.setText("未提交的草稿")
        w.entry.setFocus()
        QTest.mouseClick(q.next_button, Qt.LeftButton)
        self.assertEqual(q.current, ui.quote_for(today, 1))
        self.assertEqual(w.entry.text(), "未提交的草稿")
        self.assertEqual([t["text"] for t in w.tasks], ["保存清单"])
        with patch.object(ui.QDesktopServices, "openUrl", return_value=True) as launch:
            q.source.click()
            launch.assert_called_once_with(ui.QUrl(q.current.url))
        restored = ui.Widget()
        self.assertEqual(q.current, restored.quote.current)
        restored.deleteLater()
        w.minute = "2028-02-28 23:59"
        with patch.object(ui, "date") as fake_day, patch.object(ui, "datetime") as fake_time:
            fake_day.today.return_value = date(2028, 2, 29)
            fake_time.now.return_value = datetime(2028, 2, 29, 0, 0)
            w.tick()
            self.assertEqual(q.current, ui.quote_for(date(2028, 2, 29), 1))
            q.next_button.click()
            w.tick()
            self.assertEqual(q.current, ui.quote_for(date(2028, 2, 29), 2))
        w.tick()
        self.assertEqual(q.current, ui.quote_for(today, 2))
        self.assertEqual(w.entry.text(), "未提交的草稿")

    def test_quote_visibility(self):
        w = self.w
        quote = w.quote
        w.resize(348, 344)
        QTest.qWait(10)
        for _ in ui.QUOTES:
            quote.next_button.click()
            QTest.qWait(3)
            label = quote.text
            self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
            self.assertGreater(w.scroll.height(), 65)
        w.theme()
        w.fold()
        self.assertFalse(quote.isVisible())
        w.fold()
        self.assertTrue(quote.isVisible())
        self.assertEqual(w.banner.height(), 84)
        w.switch_review()
        self.assertFalse(quote.isVisible())
        self.assertEqual(w.banner.height(), 110)
        w.switch_review()
        self.assertTrue(quote.isVisible())
        w.set_language("en")
        self.assertFalse(quote.isVisible())
        self.assertEqual(w.banner.height(), 144)
        self.assertFalse(any(a.text() == "显示每日金句" for a in w.settings_menu().actions()))
        w.set_language("zh")
        menu = w.settings_menu()
        action = next(a for a in menu.actions() if a.text() == "显示每日金句")
        action.trigger()
        self.assertFalse(quote.isVisible())
        self.assertFalse(db.read()[0]["daily_quote"])
        action.trigger()
        self.assertTrue(quote.isVisible())
        w.resize(400, 558)
        self.assertEqual(w.banner.height(), 144)

    def test_corrupt(self):
        db.FILE.write_text("!", encoding="utf-8")
        with self.assertRaises(ValueError):
            db.read()
        self.assertEqual(db.FILE.read_text(), "!")


if __name__ == "__main__":
    unittest.main()
