"""Run with python3 test_daypin.py. All changes use a disposable directory."""

import os
import tempfile
import unittest

temp = tempfile.TemporaryDirectory()
os.environ["DAYPIN_DATA"] = temp.name
os.environ["XDG_CONFIG_HOME"] = temp.name
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import daypin as ui
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QToolButton, QPushButton, QMessageBox, QLineEdit, QCheckBox

app = ui.create_app()
db = ui.db


class Tests(unittest.TestCase):
    def setUp(self):
        db.FILE.unlink(missing_ok=True)
        self.w = ui.Widget()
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
            return [l.text() for l in w.scroll.widget().findChildren(ui.QLabel)]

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

    def test_undated(self):
        db.FILE.write_text(
            '{"tasks":[{"done":true,"text":"以前的记录","due":"2023-01-01 00:00"}]}',
            encoding="utf-8",
        )
        w2 = ui.Widget()
        w2.switch_review()
        self.assertIn("完成 0 项", w2.review.summary)
        btn = next(
            b for b in w2.scroll.widget().findChildren(QToolButton) if "日期未知" in b.text()
        )
        btn.click()
        self.assertIn("以前的记录", [l.text() for l in w2.scroll.widget().findChildren(ui.QLabel)])
        w2.save()
        self.assertIsNone(db.read()[1][0]["completed_at"])
        w2.deleteLater()

    def test_corrupt(self):
        db.FILE.write_text("!", encoding="utf-8")
        with self.assertRaises(ValueError):
            db.read()
        self.assertEqual(db.FILE.read_text(), "!")


if __name__ == "__main__":
    unittest.main()
