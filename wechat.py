"""Opt-in, receive-only WeChat ClawBot integration.

Protocol: https://github.com/Tencent/openclaw-weixin/blob/main/docs/protocol.md
Only the QR and getupdates operations are used. No task content goes upstream.
"""

import base64
import ctypes
import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
import time
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from PyQt5.QtCore import Qt, QObject, QTimer, pyqtSignal
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QCheckBox,
)
import storage as db

ORIGIN = "https://ilinkai.weixin.qq.com"
VERSION = "3.0.1/daypin-1.3.0"
MAX_BYTES = 2 * 1024 * 1024


def origin(url):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if (
        parsed.scheme != "https"
        or parsed.netloc != host
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or not re.fullmatch(r"[a-z0-9.-]+\.(weixin\.qq\.com|wechat\.com)", host)
    ):
        raise ValueError("Invalid WeChat endpoint")
    return "https://" + host


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(op, base, params):
    headers = {"iLink-App-Id": "bot", "iLink-App-ClientVersion": str(0x030001)}
    data = None
    if op == "status":
        path = "get_qrcode_status?" + urlencode(params)
    else:
        headers.update(
            {
                "Content-Type": "application/json",
                "AuthorizationType": "ilink_bot_token",
                "X-WECHAT-UIN": base64.b64encode(str(secrets.randbits(32)).encode()).decode(),
            }
        )
        if op == "qr":
            path = "get_bot_qrcode?bot_type=3"
            payload = {"local_token_list": []}
        elif op == "updates":
            path = "getupdates"
            headers["Authorization"] = "Bearer " + params["token"]
            payload = {
                "get_updates_buf": params["cursor"],
                "base_info": {"channel_version": VERSION, "bot_agent": "Daypin/1.3.0"},
            }
        else:
            raise ValueError("Unknown operation")
        data = json.dumps(payload, separators=(",", ":")).encode()
    req = Request(origin(base) + "/ilink/bot/" + path, data=data, headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=18 if op == "qr" else 45) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Oversize")
    reply = json.loads(raw)
    if not isinstance(reply, dict):
        raise ValueError("Invalid response")
    return reply


def qr_picture(content):
    # Encode on this computer. Never forward login URLs to a QR service.
    import io
    import segno

    if not isinstance(content, str) or not content or len(content) > 1800:
        raise ValueError("Invalid QR")
    code = segno.make_qr(content, error="m")
    buf = io.BytesIO()
    code.save(buf, kind="png", scale=max(1, 244 // code.symbol_size()[0]), border=4)
    pix = QPixmap()
    if not pix.loadFromData(buf.getvalue(), "PNG"):
        raise ValueError("Invalid QR")
    return pix


def protect(raw, encrypt):
    """Windows DPAPI for the current user. POSIX uses a private directory and mode 0600."""
    if not db.WINDOWS:
        return raw

    class Blob(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]

    buf = ctypes.create_string_buffer(raw)
    source = Blob(len(raw), ctypes.addressof(buf))
    target = Blob()
    api = ctypes.windll.crypt32
    fn = api.CryptProtectData if encrypt else api.CryptUnprotectData
    if not fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise OSError("Credential store unavailable")
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(target.data))


def session_file():
    return db.DATA / "private" / "wechat.session"


def store_session(account):
    store_private(session_file(), account)


def store_private(file, account):
    data = protect(json.dumps(account).encode(), True)
    file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as f:
        tmp = f.name
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            os.unlink(tmp)
            raise
    try:
        os.replace(tmp, file)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def checked(account):
    if not isinstance(account, dict) or any(
        not isinstance(account.get(k), str) or not account[k].strip()
        for k in ("token", "owner", "bot", "base")
    ):
        raise ValueError("Incomplete binding")
    account["base"] = origin(account["base"])
    if not isinstance(account.get("cursor"), str):
        raise ValueError("Invalid cursor")
    return account


def load_session():
    file = session_file()
    if not file.exists():
        return None
    if not db.WINDOWS and (file.is_symlink() or file.stat().st_mode & 0o077):
        raise OSError("Unsafe permissions")
    return checked(json.loads(protect(file.read_bytes(), False)))


def parse_task(text, when):
    """One text message is one task. Interpret only unambiguous leading shorthand."""
    text = " ".join(text.split())
    if not text or len(text) > 500 or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    star = text.startswith(("!", "！")) and len(text) > 1
    if star:
        text = text[1:].strip()
    due = None
    match = re.fullmatch(
        r"(今天|明天|后天|today|tomorrow|\d{4}-\d\d-\d\d)\s*(\d{1,2})[:：](\d\d)\s+(.+)", text, re.I
    )
    if match:
        day, h, m, body = match.groups()
        offset = {"今天": 0, "today": 0, "明天": 1, "tomorrow": 1, "后天": 2}.get(day.lower())
        try:
            day = (
                when + timedelta(days=offset)
                if offset is not None
                else datetime.strptime(day, "%Y-%m-%d")
            )
            due = day.replace(hour=int(h), minute=int(m)).strftime("%Y-%m-%d %H:%M")
            text = body
        except (ValueError, OverflowError):
            pass
    task = db.task(text, due)
    task["star"] = star
    return task


def incoming(message, account):
    if (
        not isinstance(message, dict)
        or message.get("message_type") != 1
        or message.get("group_id")
        or message.get("delete_time_ms")
    ):
        return None
    if message.get("from_user_id") != account["owner"] or message.get("to_user_id") not in (
        None,
        "",
        account["bot"],
    ):
        return None
    items = message.get("item_list")
    if not isinstance(items, list):
        return None
    parts = []
    for item in items:
        if (
            isinstance(item, dict)
            and item.get("type") == 1
            and isinstance(item.get("text_item"), dict)
        ):
            text = item["text_item"].get("text")
            if isinstance(text, str):
                parts.append(text)
    text = " ".join(parts)
    stamp = message.get("create_time_ms")
    try:
        when = datetime.fromtimestamp(int(stamp) / 1000) if stamp else datetime.now()
    except (OSError, ValueError, OverflowError, TypeError):
        return None
    ident = message.get("message_id") or message.get("client_id") or message.get("seq")
    if not ident and not stamp:
        return None
    key = json.dumps([account["bot"], account["owner"], str(ident) if ident else [stamp, text]])
    item = parse_task(text, when)
    if not item:
        return None
    return hashlib.sha256(key.encode()).hexdigest(), item


class WeChat(QObject):
    result = pyqtSignal(int, str, object)
    status_changed = pyqtSignal()

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.account = None
        self.dialog = None
        self.kind = "off"
        self.remember = False
        self.epoch = 0
        self.retry = 0
        self.qr = ""
        self.last_added = None
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.poll)
        self.result.connect(self.receive, Qt.QueuedConnection)
        try:
            self.account = load_session()
        except (OSError, ValueError, TypeError):
            self.kind = "invalid"
        if self.account:
            self.remember = True
            self.kind = "connected"
            self.timer.start(100)

    def set_status(self, kind):
        self.kind = kind
        self.status_changed.emit()

    def stop(self):
        self.epoch += 1
        self.timer.stop()
        self.qr = ""

    def disconnect_local(self):
        self.stop()
        self.account = None
        self.last_added = None
        try:
            session_file().unlink(missing_ok=True)
        except OSError:
            self.set_status("invalid")
            return
        self.set_status("off")

    def start(self, remember):
        if self.account or self.kind == "invalid":
            return
        self.stop()
        self.remember = remember
        self.base = ORIGIN
        self.deadline = time.monotonic() + 300
        self.set_status("loading")
        self.fetch("qr", self.base, {})

    def fetch(self, op, base, params):
        epoch = self.epoch

        def work():
            try:
                data = request(op, base, params)
            except Exception:
                # Network exceptions can contain the QR code or a PIN. Do not log them.
                data = None
            try:
                self.result.emit(epoch, op, data)
            except RuntimeError:
                pass  # Window already closed.

        threading.Thread(target=work, daemon=True).start()

    def poll(self, pin=""):
        if self.account:
            self.fetch("updates", self.account["base"], dict(self.account))
        elif self.qr:
            if time.monotonic() > self.deadline:
                self.fail_login()
                return
            params = {"qrcode": self.qr}
            if pin:
                params["verify_code"] = pin
            self.fetch("status", self.base, params)

    def fail_login(self):
        self.stop()
        self.set_status("failed")

    def receive(self, epoch, op, data):
        if epoch != self.epoch:
            return
        if op == "updates":
            if self.account:
                self.handle_updates(data)
            return
        if self.dialog is None:
            return
        if time.monotonic() > self.deadline:
            self.fail_login()
            return
        if data is None and op == "status":
            self.timer.start(2500)
            return
        if not data or data.get("ret") or data.get("errcode"):
            self.fail_login()
            return
        try:
            if op == "qr":
                self.qr = data["qrcode"]
                if not isinstance(self.qr, str) or not self.qr:
                    raise ValueError()
                self.dialog.picture.setPixmap(qr_picture(data["qrcode_img_content"]))
                self.set_status("scan")
            else:
                status = data.get("status", "")
                if status == "confirmed":
                    account = checked(
                        dict(
                            base=data.get("baseurl") or self.base,
                            token=data.get("bot_token"),
                            owner=data.get("ilink_user_id"),
                            bot=data.get("ilink_bot_id"),
                            cursor="",
                        )
                    )
                    self.stop()
                    self.account = account
                    self.retry = 0
                    self.persist()
                    self.set_status("connected")
                    self.timer.start(10)
                    return
                if "need_verifycode" in status:
                    self.set_status("pin")
                    return
                if status == "scaned_but_redirect":
                    self.base = origin("https://" + data["redirect_host"])
                elif status == "scaned":
                    self.set_status("confirm")
                elif status != "wait":
                    self.fail_login()
                    return
            self.timer.start(1000)
        except (KeyError, TypeError, ValueError, AttributeError, ImportError):
            self.fail_login()

    def persist(self):
        if self.remember:
            try:
                store_session(self.account)
            except OSError:
                self.remember = False
                self.set_status("connected")

    def handle_updates(self, data):
        if data and -14 in (data.get("ret"), data.get("errcode")):
            self.disconnect_local()
            if self.kind != "invalid":
                self.set_status("expired")
            return
        if (
            not data
            or data.get("ret")
            or data.get("errcode")
            or not isinstance(data.get("msgs", []), list)
        ):
            self.retry = min(6, self.retry + 1)
            self.set_status("retry")
            self.timer.start(1000 * 2**self.retry)
            return
        self.retry = 0
        w = self.window
        previous = w.cfg["wechat_seen"]
        seen = set(previous)
        batch = []
        for message in data.get("msgs", []):
            pair = incoming(message, self.account)
            if pair and pair[0] not in seen:
                seen.add(pair[0])
                batch.append(pair)
        if batch:
            # Save receipts and tasks atomically before advancing the remote cursor.
            tasks = [item for _, item in reversed(batch)] + w.tasks
            cfg = dict(w.cfg, wechat_seen=(previous + [key for key, _ in batch])[-1024:])
            try:
                db.save(cfg, tasks, w.archive)
            except OSError:
                self.set_status("disk")
                self.timer.start(15000)
                return
            w.tasks = tasks
            w.cfg["wechat_seen"] = cfg["wechat_seen"]
            w.render()
            w.cloud.kick()
            self.last_added = datetime.now().strftime("%H:%M")
        cursor = data.get("get_updates_buf")
        if cursor and isinstance(cursor, str) and cursor != self.account["cursor"]:
            self.account["cursor"] = cursor
            self.persist()
        self.set_status("connected")
        self.timer.start(500)

    def open_dialog(self):
        if self.dialog:
            self.dialog.raise_()
            return
        dialog = LinkDialog(self)
        self.dialog = dialog
        self.status_changed.connect(dialog.refresh)
        try:
            dialog.exec_()
        finally:
            self.status_changed.disconnect(dialog.refresh)
            if not self.account and self.kind in ("loading", "scan", "pin", "confirm"):
                self.stop()
                self.set_status("off")
            self.dialog = None
            dialog.deleteLater()


STATUS = {
    "off": ("把微信消息变成待办", "Turn WeChat messages into tasks"),
    "loading": ("正在获取二维码…", "Requesting a QR code…"),
    "scan": ("用自己的微信扫一扫", "Scan with your own WeChat account"),
    "confirm": ("请在微信中确认绑定", "Confirm the connection on your phone"),
    "pin": ("请输入手机显示的配对码", "Enter the code shown on your phone"),
    "connected": ("微信已连接", "WeChat connected"),
    "retry": ("暂时无法连接，正在重试", "Connection lost. Retrying…"),
    "expired": ("登录已过期，请重新扫码", "Session expired. Scan again to reconnect."),
    "invalid": ("无法读取或移除本机凭据", "Cannot read or remove the local credential"),
    "disk": ("保存失败，稍后自动重试", "Could not save. Retrying shortly…"),
    "failed": ("二维码失效或连接失败", "QR code expired or connection failed"),
}


class LinkDialog(QDialog):
    def __init__(self, client):
        super().__init__(client.window)
        self.client = client
        w = client.window
        self.en = w.t.english
        self.setWindowTitle("WeChat · Daypin" if self.en else "微信 · 山间待办")
        self.setFixedWidth(372)
        box = QVBoxLayout(self)
        box.setContentsMargins(21, 18, 21, 17)
        box.setSpacing(13)
        tag = QLabel("WeChat  /  ClawBot" if self.en else "微信  /  ClawBot")
        tag.setStyleSheet(f"color:{w.accent};font-size:13px;font-weight:bold")
        box.addWidget(tag)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setStyleSheet("font-size:18px;font-weight:bold")
        box.addWidget(self.title)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.setStyleSheet("background:white;border-radius:12px;padding:6px")
        box.addWidget(self.picture)
        self.pin = QLineEdit()
        self.pin.setMaxLength(12)
        self.pin.setEchoMode(QLineEdit.Password)
        self.pin.setPlaceholderText("Pairing code" if self.en else "配对码")
        box.addWidget(self.pin)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.PlainText)
        self.info.setStyleSheet(f"color:{w.muted};font-size:13px")
        box.addWidget(self.info)
        sample = QLabel(
            "Buy milk\nTomorrow 09:00  Team meeting"
            if self.en
            else "下班买牛奶\n明天 09:00  项目例会"
        )
        sample.setStyleSheet(f"background:{w.soft};border-radius:10px;padding:12px;font-size:14px")
        box.addWidget(sample)
        self.remember = QCheckBox(
            "Save login on this computer" if self.en else "在这台电脑上保存登录凭据"
        )
        self.remember.setChecked(True)
        box.addWidget(self.remember)
        row = QHBoxLayout()
        close = QPushButton("Close" if self.en else "关闭")
        close.clicked.connect(self.reject)
        row.addWidget(close)
        row.addStretch()
        self.action = QPushButton()
        self.action.setObjectName("ok")
        self.action.clicked.connect(self.handle)
        self.action.setDefault(True)
        row.addWidget(self.action)
        box.addLayout(row)
        self.refresh()

    def handle(self):
        c = self.client
        if c.account or c.kind == "invalid":
            c.disconnect_local()
        elif c.kind == "pin":
            pin = self.pin.text().strip()
            if not re.fullmatch("[0-9]{1,12}", pin):
                self.pin.setFocus()
                return
            self.pin.clear()
            c.set_status("confirm")
            c.poll(pin)
        else:
            c.start(self.remember.isChecked())

    def refresh(self):
        c = self.client
        connected = bool(c.account)
        active = c.kind in ("loading", "scan", "confirm")
        code = c.kind == "pin"
        title = STATUS[c.kind][self.en]
        self.title.setText(title)
        self.pin.setVisible(code)
        self.picture.setVisible(c.kind == "scan")
        if c.kind != "scan":
            self.picture.clear()
        self.remember.setVisible(not (active or code or connected or c.kind == "invalid"))
        self.action.setVisible(not active)
        if connected or c.kind == "invalid":
            button = ("本机解绑", "Disconnect here")
            info = (
                "给绑定的 ClawBot 私聊发文字，一条消息添加一项。需保持挂件联网运行。解绑仅移除本机凭据，微信端授权请在手机里管理。",
                "Send a text to the linked ClawBot to add one task. Keep Daypin online. Disconnecting here removes local access only. Manage WeChat permissions on your phone.",
            )
            if c.kind == "invalid":
                info = (
                    "请检查数据目录中 private 文件夹的访问权限，或移除旧凭据后重新绑定。",
                    "Check permissions on the private folder or remove the old credential and reconnect.",
                )
        elif code:
            button = ("确认配对", "Verify")
            info = (
                "只在这里输入微信显示的数字，不要发给他人。",
                "Enter the digits shown in WeChat here only. Never share them.",
            )
        else:
            button = ("获取二维码", "Get QR code")
            info = (
                "需微信 ClawBot 功能。请使用专用会话，扫码后该会话中你发送的每条文字都会新增一项。请勿分享二维码。",
                "Requires WeChat ClawBot. Use a dedicated chat. Each text you send there becomes a task. Keep the QR code private.",
            )
            if c.kind == "failed":
                info = (
                    "请确认微信支持 ClawBot，检查网络后重新获取二维码。",
                    "Check your connection and ClawBot availability, then request a new code.",
                )
        text = info[self.en]
        if connected and not c.remember:
            text += "\n" + ("This session only." if self.en else "仅本次运行有效。")
        if connected and c.last_added:
            text += "\n" + ("Last added at " if self.en else "最近添加时间  ") + c.last_added
        self.info.setText(text)
        self.action.setText(button[self.en])
        self.action.setAutoDefault(not connected)
        self.action.setDefault(not connected)
        if code:
            self.pin.setFocus()
        self.adjustSize()
        if self.isVisible() and self.windowHandle():
            bounds = self.windowHandle().screen().availableGeometry()
            frame = self.frameGeometry()
            self.move(
                max(bounds.left(), min(frame.x(), bounds.right() - frame.width())),
                max(bounds.top(), min(frame.y(), bounds.bottom() - frame.height())),
            )
