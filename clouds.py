"""Daypin Mini Program pairing and three-way sync, disabled until explicit consent."""

import hashlib
import json
import re
import secrets
import threading
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from PyQt5.QtCore import QObject, QTimer, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QLineEdit,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QCheckBox,
)

import storage as db
from wechat import NoRedirect, protect, store_private

FIELDS = ("id", "text", "due", "star", "done", "completed_at", "archived")
LIMIT = 420000
POLL_MS = 30000


def file():
    return db.DATA / "private" / "miniprogram.session"


def endpoint(value):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.netloc != url.hostname
        or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]+", url.hostname)
        or not re.fullmatch(r"/[a-zA-Z0-9/_-]+", url.path)
        or url.query
        or url.fragment
        or any(c.isspace() for c in value)
    ):
        raise ValueError("Invalid HTTPS endpoint")
    return value


def api(url, payload):
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    if len(data) > LIMIT + 1024:
        return {"error": "invalid"}
    req = Request(
        endpoint(url),
        data=data,
        headers={"Content-Type": "application/json", "Cache-Control": "no-store"},
    )
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        raw = response.read(1000001)
    if len(raw) > 1000000:
        raise ValueError()
    return json.loads(raw)


def validate(items):
    if not isinstance(items, list):
        raise ValueError()
    ids = set()
    for t in items:
        if (
            not isinstance(t, dict)
            or set(t) != set(FIELDS)
            or not re.fullmatch("[a-f0-9]{32}", t["id"])
            or t["id"] in ids
            or not isinstance(t["text"], str)
            or not t["text"].strip()
            or len(t["text"]) > 500
            or any(type(t[k]) is not bool for k in ("done", "archived", "star"))
            or not t["done"]
            and (t["archived"] or t["completed_at"] is not None)
        ):
            raise ValueError()
        t["text"].encode()
        ids.add(t["id"])
        for k, fmt in (("due", "%Y-%m-%d %H:%M"), ("completed_at", "%Y-%m-%d %H:%M:%S")):
            if t[k] is not None:
                datetime.strptime(t[k], fmt)
    return items


def collect(w):
    result = []
    ids = set()
    assigned = False
    for group, archived in [(w.tasks, False), (w.archive, True)]:
        for t in group:
            if not re.fullmatch("[a-f0-9]{32}", str(t.get("id"))) or t["id"] in ids:
                t["id"] = secrets.token_hex(16)
                assigned = True
            ids.add(t["id"])
            result.append({k: (archived if k == "archived" else t[k]) for k in FIELDS})
    if assigned:
        db.save(w.cfg, w.tasks, w.archive)
    return validate(result)


def merge(base, local, remote):
    """Merge only changed fields. Keep concurrent edits over deletes and preserve conflicting copies."""
    before, left, right = ({t["id"]: t for t in rows} for rows in (base, local, remote))
    # New local tasks first, then cloud order. Reapplying the same snapshot is idempotent.
    order = list(dict.fromkeys([k for k in left if k not in right] + list(right)))
    result = {}
    for k in order:
        original, desktop, cloud = before.get(k), left.get(k), right.get(k)
        if desktop == cloud or cloud == original:
            t = desktop
        elif desktop == original:
            t = cloud
        elif not desktop or not cloud:
            t = desktop or cloud
        else:
            t = dict(cloud)
            conflict = False
            for group in [("text",), ("star",), ("due",), ("done", "completed_at", "archived")]:
                a = tuple(desktop[f] for f in group)
                c = tuple(cloud[f] for f in group)
                old = tuple(original[f] for f in group) if original else None
                if a == old or a == c:
                    continue
                if c == old:
                    t.update({f: desktop[f] for f in group})
                elif group[0] == "done" and desktop["done"] == cloud["done"]:
                    t.update(
                        completed_at=max(desktop["completed_at"] or "", cloud["completed_at"] or "")
                        or None,
                        archived=desktop["archived"] or cloud["archived"],
                    )
                else:
                    conflict = True
            if conflict:
                alt = hashlib.sha256(json.dumps(desktop, sort_keys=True).encode()).hexdigest()[:32]
                result[alt] = dict(desktop, id=alt)
        if t:
            result[k] = t
    return list(result.values())


def apply(w, rows):
    previous = {t["id"]: t for t in w.tasks + w.archive}
    tasks, archive = [], []
    for row in rows:
        t = {k: v for k, v in row.items() if k != "archived"}
        old = previous.get(t["id"], {})
        t["notified"] = old.get("notified", False) if old.get("due") == t["due"] else False
        (archive if row["archived"] else tasks).append(t)
    db.save(w.cfg, tasks, archive)
    w.tasks, w.archive = tasks, archive
    w.undo = None
    w.notice.hide()
    w.render()


STATUS = {
    "off": ("未连接", "Not connected"),
    "pair": ("正在配对…", "Pairing…"),
    "online": ("已同步", "Synced"),
    "sync": ("同步中…", "Syncing…"),
    "offline": ("同步失败，稍后重试", "Offline · retrying"),
    "invalid": ("检查清单大小、内容或服务配置", "Check list size, contents and service settings"),
    "auth": ("配对码无效或连接已撤销", "Invalid code or access revoked"),
    "disk": ("检查本机数据目录权限", "Check local storage permissions"),
    "url": ("请输入完整的 HTTPS 云函数地址", "Enter a full HTTPS function URL"),
    "error": ("配对失败，请检查地址和网络", "Check your endpoint and connection"),
}


class CloudSync(QObject):
    received = pyqtSignal(int, object)
    status = pyqtSignal()

    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.dialog = None
        self.state = "off"
        self.session = None
        self.pending = None
        self.epoch = 0
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.poll)
        self.received.connect(self.finish, Qt.QueuedConnection)
        try:
            f = file()
            if f.exists():
                if not db.WINDOWS and (f.is_symlink() or f.stat().st_mode & 0o077):
                    raise OSError()
                s = json.loads(protect(f.read_bytes(), False))
                endpoint(s["url"])
                if (
                    not re.fullmatch("[0-9a-f]{64}", s["token"])
                    or not re.fullmatch("[0-9a-f]{32}", s["board"])
                    or type(s["rev"]) is not int
                ):
                    raise ValueError()
                validate(s["base"])
                self.session = s
                self.state = "sync"
                self.timer.start(1500)
        except (KeyError, TypeError, OSError, ValueError):
            self.state = "disk"

    def mark(self, state):
        self.state = state
        self.status.emit()

    def stop(self):
        self.epoch += 1
        self.timer.stop()
        self.pending = None

    def unlink(self):
        self.stop()
        try:
            file().unlink(missing_ok=True)
        except OSError:
            self.mark("disk")
            return
        self.session = None
        self.mark("off")

    def pair(self, url, code):
        if self.session or self.pending:
            return
        try:
            endpoint(url)
        except ValueError:
            self.mark("url")
            return
        code = "".join(code.lower().split())
        if not re.fullmatch("[a-f0-9]{20}", code):
            self.mark("auth")
            return
        self.mark("pair")
        self.send(url, dict(op="pair", token=secrets.token_hex(32), code=code))

    def kick(self):
        if self.session and not self.pending:
            self.timer.start(700)

    def poll(self):
        if not self.session or self.pending:
            return
        s = self.session
        try:
            rows = collect(self.w)
            if rows != s["base"]:
                db.save(self.w.cfg, self.w.tasks, self.w.archive)
        except OSError:
            self.mark("disk")
            self.timer.start(POLL_MS)
            return
        except (KeyError, ValueError, TypeError):
            self.mark("invalid")
            return
        q = dict(token=s["token"], op="read", rev=s["rev"])
        if s["rev"] >= 0 and rows != s["base"]:
            q.update(op="write", items=rows)
            self.mark("sync")
        self.send(s["url"], q)

    def send(self, url, q):
        self.epoch += 1
        epoch = self.epoch
        self.pending = (url, q)

        def run():
            try:
                response = api(url, q)
            except Exception:
                response = None
            try:
                self.received.emit(epoch, response)
            except RuntimeError:
                pass

        threading.Thread(target=run, daemon=True).start()

    def finish(self, epoch, r):
        if not self.pending or epoch != self.epoch:
            return
        url, q = self.pending
        self.pending = None
        op = q["op"]
        try:
            if not isinstance(r, dict):
                raise ValueError()
            err = r.get("error")
            if err == "unauthorized":
                if self.session:
                    self.unlink()
                    if self.session:
                        return
                self.mark("auth")
                return
            if err == "conflict" and op == "write":
                self.send(url, dict(token=q["token"], op="read", rev=-1))
                return
            if err == "invalid":
                self.mark("invalid")
                return
            if err or not re.fullmatch("[a-f0-9]{32}", r["board"]):
                raise ValueError()
            if op == "pair":
                s = dict(token=q["token"], url=url, board=r["board"], rev=-1, base=[])
                store_private(file(), s)
                self.session = s
                self.mark("sync")
                self.timer.start(1)
                return
            s = self.session
            if r["board"] != s["board"] or type(r["rev"]) is not int or r["rev"] < 0:
                raise ValueError()
            if op == "write":
                if r["rev"] != q["rev"] + 1:
                    raise ValueError()
                base = q["items"]
            elif "items" in r:
                if r["rev"] < s["rev"]:
                    raise ValueError()
                base = sorted(validate(r["items"]), key=lambda t: t["archived"])
                # Don't replace objects referenced by an open edit dialog or context menu.
                if (
                    QApplication.activeModalWidget() not in (None, self.dialog)
                    or QApplication.activePopupWidget()
                    or self.w.saving
                ):
                    self.timer.start(1600)
                    return
                local = collect(self.w)
                merged = merge(s["base"], local, base)
                if merged != local:
                    apply(self.w, merged)
            elif q["rev"] == r["rev"] == s["rev"]:
                base = s["base"]
            else:
                raise ValueError()
            if s["rev"] != r["rev"]:
                newer = dict(s, base=base, rev=r["rev"])
                store_private(file(), newer)
                self.session = newer
            pending = collect(self.w) != base
            self.mark("sync" if pending else "online")
            self.timer.start(500 if pending else POLL_MS)
        except (KeyError, TypeError, OSError, ValueError, OverflowError) as exc:
            self.mark(
                "disk" if isinstance(exc, OSError) else "offline" if self.session else "error"
            )
            if self.session:
                self.timer.start(POLL_MS)

    def show(self):
        if self.dialog:
            self.dialog.raise_()
            return
        en = self.w.t.english
        d = self.dialog = QDialog(self.w)
        d.setFixedWidth(390)
        d.setWindowTitle("WeChat Mini Program" if en else "微信小程序同步")
        box = QVBoxLayout(d)
        box.setContentsMargins(22, 20, 22, 20)
        box.setSpacing(14)

        def label():
            caption = QLabel()
            caption.setWordWrap(True)
            caption.setTextFormat(Qt.PlainText)
            box.addWidget(caption)
            return caption

        title = label()
        title.setStyleSheet("font-weight:bold;font-size:18px;color:" + self.w.accent)
        info = label()
        url = QLineEdit()
        url.setPlaceholderText("https://…/daypin")
        box.addWidget(url)
        pin = QLineEdit()
        pin.setEchoMode(QLineEdit.Password)
        pin.setPlaceholderText("5-minute pairing code" if en else "小程序生成的 5 分钟配对码")
        box.addWidget(pin)
        consent = QCheckBox(
            "Merge my list and history with this cloud"
            if en
            else "同意将本机清单和完成记录与此云端合并"
        )
        box.addWidget(consent)
        action = QPushButton()
        action.setObjectName("ok")
        box.addWidget(action)
        forget = QPushButton("Disconnect locally" if en else "断开本机连接")
        forget.setAutoDefault(False)
        box.addWidget(forget)
        close = QPushButton("Close" if en else "关闭")
        close.clicked.connect(d.reject)
        box.addWidget(close)

        def refresh():
            linked = bool(self.session)
            title.setText(STATUS[self.state][en])
            for item in (url, pin, consent):
                item.setVisible(not linked)
            forget.setVisible(linked or self.state == "disk")
            action.setEnabled(not self.pending and (linked or consent.isChecked()))
            if linked:
                info.setText(
                    urlsplit(self.session["url"]).hostname
                    + "\n"
                    + (
                        "Checks every 30 seconds. Disconnecting keeps both copies. Revoke access from the Mini Program."
                        if en
                        else "每 30 秒检查更新。断开后两边保留副本。要撤销电脑授权，请在小程序的「管理电脑」中断开。"
                    )
                )
                action.setText("Sync now" if en else "立即同步")
            else:
                info.setText(
                    "Deploy your own Daypin Mini Program first. Use only your own HTTPS endpoint. In the app, tap Connect computer to get a code."
                    if en
                    else "先部署山间待办小程序和云函数。仅填写自己控制的云函数 HTTPS 地址，再在小程序中点「连接电脑」生成配对码。"
                )
                action.setText("Pair and sync" if en else "配对并同步")
            d.adjustSize()

        def start():
            if self.session:
                self.poll()
            elif consent.isChecked():
                self.pair(url.text().strip(), pin.text())
                pin.clear()
            refresh()

        action.clicked.connect(start)
        forget.clicked.connect(self.unlink)
        consent.toggled.connect(refresh)
        self.status.connect(refresh)
        refresh()
        try:
            d.exec_()
        finally:
            if self.state == "pair":
                self.stop()
                self.mark("off")
            self.status.disconnect(refresh)
            self.dialog = None
            d.deleteLater()
