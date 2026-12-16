"""Daypin UI translations. Task text and stored timestamps never go through this module."""

from datetime import date, datetime
from PyQt5.QtCore import QLocale, QDate

EN = {
    "山间待办": "Daypin",
    "拖动可移动挂件，双击可折叠": "Drag to move. Double-click to collapse or expand.",
    "‹  返回待办": "‹  Tasks",
    "总结 ›": "Review ›",
    "切换完成日历（Ctrl+H）": "Toggle history (Ctrl+H)",
    "取消置顶": "Unpin window",
    "始终置顶": "Always on top",
    "展开": "Expand",
    "折叠": "Collapse",
    "更多设置": "Settings",
    "退出挂件": "Quit Daypin",
    "我的待办": "My Tasks",
    "{count} 项待办": "{count} left",
    "全部完成": "All done",
    "暂无待办": "No tasks",
    "完成日历": "History",
    "已完成  {done} / {total}": "{done} of {total} done",
    "今天想做点什么？": "What’s on your list?",
    "拖动调整大小": "Drag to resize",
    "双击编辑": "Double-click to edit",
    "添加待办…": "Add a task…",
    "新待办": "New task",
    "已顺延 {count} 项未完成待办": "{count} carried over from earlier days",
    "已顺延": "Carried over",
    "添加带提醒的待办": "Add a task with a reminder",
    "添加（Enter）": "Add (Enter)",
    "显示待办": "Show Daypin",
    "退出": "Quit",
    "本次修改未保存，请检查磁盘及权限。": "Could not save changes. Check disk space and permissions.",
    "恢复待办": "Mark incomplete",
    "标记完成": "Mark complete",
    "已到期  ": "Overdue · ",
    "取消星标": "Remove star",
    "星标置前": "Star and move to top",
    "编辑或删除": "Edit or delete",
    "全部完成啦": "All done!",
    "还没有待办": "No tasks yet",
    "休息一下吧": "Time for a break.",
    "在上方输入内容，按回车添加": "Type above and press Enter to add a task.",
    "已完成": "Completed",
    "编辑 / 提醒": "Edit task or reminder",
    "删除并移出总结": "Delete task and history entry",
    "删除": "Delete",
    "已归档 {count} 项    ·    撤销": "Archived {count}    ·    Undo",
    "已删除 {count} 项    ·    撤销": "Deleted {count}    ·    Undo",
    "编辑待办": "Edit task",
    "添加待办": "Add task",
    "待办内容": "Task name",
    "定时提醒": "Set a reminder",
    "挂件运行时提醒，退出后下次启动时补提醒。": "Keep Daypin open for reminders. Missed reminders appear the next time you open it.",
    "取消": "Cancel",
    "保存": "Save",
    "返回待办": "Back to tasks",
    "总结 · 完成日历": "History calendar",
    "深色模式": "Dark mode",
    "不透明度": "Opacity",
    "登录时启动": "Start at login",
    "自启设置不可用": "Start at login unavailable",
    "打开数据文件夹": "Open data folder",
    "归档已完成（保留总结）": "Archive completed tasks",
    "最小化": "Minimize",
    "待办提醒": "Task reminder",
    "上个月": "Previous month",
    "下个月": "Next month",
    "整月": "Month",
    "今天": "Today",
    "明天": "Tomorrow",
    "昨天": "Yesterday",
    "日期未知 · {count} 项": "Undated · {count}",
    "这个月还没有完成记录": "No tasks completed this month",
    "在待办清单勾选完成后，会自动记录在这里": "Tasks appear here when you check them off.",
    "旧版未记录完成日期": "Completion date unknown",
    "完成 {count} 项": "{count} done",
    "当天没有完成记录": "No tasks completed on this day",
    "读取待办失败，已保留原文件。": "Could not load your tasks. The original file was preserved.",
    "无法锁定数据文件夹": "Could not lock the data folder",
    "清单格式错误": "Invalid task list",
    "归档格式错误": "Invalid archive",
    "待办格式错误": "Invalid task",
    "归档中含有未完成事项": "The archive contains incomplete tasks",
}


class Text:
    def __init__(self, language):
        self.english = language == "en"
        self.locale = QLocale("en_US" if self.english else "zh_CN")

    def __call__(self, source, **values):
        template = EN[source] if self.english else source
        return template.format(**values) if values else template

    def day(self, d, style):
        formats = {
            "banner": ("M月d日  周", "ddd, MMM d"),
            "history": ("M月d日  星期", "dddd, MMM d"),
            "month": ("yyyy年M月", "MMM yyyy"),
            "short": ("M月d日", "MMM d"),
            "year": ("yyyy年M月d日", "MMM d, yyyy"),
        }
        fmt = formats[style][self.english]
        if not self.english and style in ("banner", "history"):
            fmt += "一二三四五六日"[d.weekday()]
        return self.locale.toString(QDate(d.year, d.month, d.day), fmt)

    def due(self, stamp):
        d = datetime.strptime(stamp, "%Y-%m-%d %H:%M").date()
        today = date.today()
        relative = {0: "今天", 1: "明天", -1: "昨天"}.get((d - today).days)
        name = (
            self(relative) if relative else self.day(d, "short" if d.year == today.year else "year")
        )
        return name + " " + stamp[-5:]

    def weekdays(self):
        if not self.english:
            return "一二三四五六日"
        return [self.locale.dayName(i, QLocale.ShortFormat) for i in range(1, 8)]

    def summary(self, month, count, days):
        if not self.english:
            return f"{month.month}月完成 {count} 项  ·  共 {days} 天"
        return f"{count} done  ·  {days} active {'day' if days == 1 else 'days'}"
