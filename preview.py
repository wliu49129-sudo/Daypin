import tempfile, os

preview_dir = tempfile.TemporaryDirectory()
os.environ["DAYPIN_DATA"] = preview_dir.name
import daypin as ui
from PyQt5.QtTest import QTest
from datetime import datetime, timedelta

app = ui.create_app()
w = ui.Widget()
w.set_language("zh")
w.tasks = []
w.render()
w.entry.clearFocus()
w.show()


def snap(name):
    QTest.qWait(100)
    w.grab().save(str(os.path.join(os.environ.get("PREVIEW_DIR", "."), name + ".png")))


snap("empty")
t = ui.db.task
w.tasks = [
    t("整理项目汇报材料", datetime.now().strftime("%Y-%m-%d 16:30")),
    t("给绿植浇水"),
    t("预约图书馆自习室", (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 09:00")),
    t("取快递"),
    t("晨跑 3 公里"),
]
w.tasks[0]["star"] = True
for i, r in enumerate(w.tasks[-2:]):
    ui.db.toggle_done(r, datetime.now().replace(hour=11 - i * 4, minute=25))
w.render()
w.entry.clearFocus()
snap("light")
w.theme()
snap("dark")
w.fold()
snap("fold")
w.fold()
w.theme()
for i in [1, 3, 6, 7, 9, 11, 12, 13, 17, 21, 23, 27]:
    item = t("阅读与整理笔记")
    ui.db.toggle_done(item, datetime.now().replace(hour=10, minute=20) - timedelta(days=i))
    w.archive.append(item)
w.switch_review()
w.review.select(datetime.now().date())
snap("calendar")
w.theme()
w.review.select()
snap("calendar-dark")

w.set_language("en")
for item, text in zip(
    w.tasks,
    [
        "Prepare project slides",
        "Water the plants",
        "Book a study room",
        "Pick up a package",
        "Morning run",
    ],
):
    item["text"] = text
for item in w.archive:
    item["text"] = "Read and take notes"
w.review.select(datetime.now().date())
snap("history-en-dark")
w.theme()
snap("history-en")
w.switch_review()
w.entry.clearFocus()
snap("tasks-en")
w.fold()
snap("fold-en")
w.fold()
w.resize(348, 558)
snap("narrow-en")
w.switch_review()
snap("narrow-history-en")
