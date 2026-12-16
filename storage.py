import json
import os
import sys
import tempfile
from pathlib import Path
from datetime import date, datetime

WINDOWS = sys.platform == "win32"
HOME = Path.home()
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or HOME / ".config")
DEFAULT_DATA = (
    Path(os.getenv("LOCALAPPDATA") or HOME / "AppData" / "Local") / "Daypin"
    if WINDOWS
    else Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share") / "daypin"
)
DATA = Path(os.getenv("DAYPIN_DATA") or DEFAULT_DATA)
FILE = DATA / "tasks.json"
DEFAULT = dict(
    language="zh",
    daily_quote=True,
    quote_offset=0,
    wechat_seen=[],
    dark=False,
    pin=True,
    expanded=True,
    opacity=100,
    width=400,
    height=558,
    x=None,
    y=None,
)


READ_ERRORS = {
    "无法锁定数据文件夹",
    "清单格式错误",
    "归档格式错误",
    "待办格式错误",
    "归档中含有未完成事项",
}


def initial_language():
    from PyQt5.QtCore import QLocale

    return "en" if QLocale.system().language() == QLocale.English else "zh"


def saved_language():
    try:
        code = json.loads(FILE.read_text(encoding="utf-8")).get("settings", {}).get("language")
    except (OSError, ValueError, AttributeError):
        return initial_language()
    return code if code in ("en", "zh") else "zh"


def read():
    if not FILE.exists():
        return dict(DEFAULT, language=initial_language()), [], []
    data = json.loads(FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise ValueError("清单格式错误")
    settings = DEFAULT.copy()
    for k, v in data.get("settings", {}).items():
        if k in settings and (type(v) is type(settings[k]) or (k in ("x", "y") and type(v) is int)):
            settings[k] = v
    if settings["language"] not in ("zh", "en"):
        settings["language"] = "zh"
    settings["wechat_seen"] = [
        key for key in settings["wechat_seen"][-1024:] if isinstance(key, str) and len(key) == 64
    ]
    archive = data.get("archive", [])
    if not isinstance(archive, list):
        raise ValueError("归档格式错误")
    for task in data["tasks"] + archive:
        if not isinstance(task, dict) or not isinstance(task.get("text"), str):
            raise ValueError("待办格式错误")
        for field in ["star", "done", "notified"]:
            task.setdefault(field, False)
        if task.setdefault("due", None):
            datetime.strptime(task["due"], "%Y-%m-%d %H:%M")
        if task.setdefault("completed_at", None) is not None:
            datetime.strptime(task["completed_at"], "%Y-%m-%d %H:%M:%S")
        if "created_on" in task:
            datetime.strptime(task["created_on"], "%Y-%m-%d")
    if any(not t["done"] for t in archive):
        raise ValueError("归档中含有未完成事项")
    return settings, data["tasks"], archive


def save(settings, tasks, archive):
    DATA.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=DATA, delete=False) as temp:
        path = Path(temp.name)
        try:
            json.dump(
                dict(settings=settings, tasks=tasks, archive=archive),
                temp,
                ensure_ascii=False,
                indent=2,
            )
            temp.flush()
            os.fsync(temp.fileno())
        except Exception:
            temp.close()
            path.unlink(missing_ok=True)
            raise
    try:
        os.replace(path, FILE)
    finally:
        path.unlink(missing_ok=True)


def task(text, due=None, *, created_on=None):
    return dict(
        text=text,
        created_on=(created_on or date.today()).isoformat(),
        done=False,
        completed_at=None,
        star=False,
        due=due,
        notified=False,
    )


def toggle_done(task, now=None):
    task["done"] = not task["done"]
    task["completed_at"] = (
        (now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S") if task["done"] else None
    )


def archive_before(tasks, archive, today):
    """Keep only open items and today's or later completions on the checklist."""
    cutoff = today.isoformat()
    keep, past = [], []
    for item in tasks:
        # Legacy completions without a timestamp remain under "日期未知" in Review.
        if item["done"] and (item["completed_at"] or "")[:10] < cutoff:
            past.append(item)
        else:
            keep.append(item)
    if not past:
        return False
    archive.extend(past)
    tasks[:] = keep
    return True


def by_day(tasks, archive):
    result = {}
    for item in tasks + archive:
        if item["done"]:
            key = (item["completed_at"] or "")[:10]
            result.setdefault(key, []).append(item)
    for group in result.values():
        group.sort(key=lambda t: t["completed_at"] or "", reverse=True)
    return result


def order(tasks):
    return sorted(tasks, key=lambda t: (t["done"], not t["star"], t["due"] or "9999-99"))


def startup(enabled=None):
    script = Path(sys.argv[0]).resolve()
    if WINDOWS:
        import winreg

        exe = script.parent.parent / "Daypin.exe"
        command = (
            f'"{exe}"'
            if exe.exists()
            else f'"{Path(sys.executable).with_name("pythonw.exe")}" "{script}"'
        )
        key = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
            if enabled is True:
                winreg.SetValueEx(handle, "Daypin", 0, winreg.REG_SZ, command)
            elif enabled is False:
                try:
                    winreg.DeleteValue(handle, "Daypin")
                except FileNotFoundError:
                    pass
            try:
                return winreg.QueryValueEx(handle, "Daypin")[0] == command
            except FileNotFoundError:
                return False
    target = CONFIG / "autostart/daypin.desktop"
    if enabled is True:
        target.parent.mkdir(parents=True, exist_ok=True)

        def quote(s):
            return (
                '"'
                + "".join(("\\" if ch in '"`$\\' else "") + ch for ch in str(s)).replace("%", "%%")
                + '"'
            )

        target.write_text(
            "[Desktop Entry]\nType=Application\nName=Daypin\nExec="
            + quote(sys.executable)
            + " "
            + quote(script)
            + "\nTerminal=false\n",
            encoding="utf-8",
        )
    elif enabled is False:
        target.unlink(missing_ok=True)
    return target.exists()
