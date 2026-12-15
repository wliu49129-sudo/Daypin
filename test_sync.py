"""Run python3 test_sync.py with Node.js available. No credentials or network required."""

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
os.environ["DAYPIN_DATA"] = tmp.name
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import clouds  # noqa: E402
import daypin  # noqa: E402

app = daypin.create_app()


class TestSync(unittest.TestCase):
    def test_merge(self):
        t = dict(
            id="a" * 32,
            text="work",
            star=False,
            due=None,
            done=False,
            completed_at=None,
            archived=False,
        )
        edit = dict(t, text="edit")
        star = dict(t, star=True)
        self.assertEqual(clouds.merge([t], [edit], [star]), [dict(edit, star=True)])
        self.assertEqual(clouds.merge([t], [t], []), [])
        self.assertEqual(clouds.merge([t], [], [edit]), [edit])
        self.assertEqual(len(clouds.merge([t], [edit], [dict(t, text="other")])), 2)
        for bad in [
            "http://example.com/api",
            "https://x@y.com/z",
            "file:///tmp/f",
            "https://t.com/a?q=1",
        ]:
            with self.assertRaises(ValueError):
                clouds.endpoint(bad)

    def test_bridge(self):
        proc = subprocess.Popen(
            ["node", str(Path(__file__).parent / "weapp/tests/bridge.js")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf8",
        )

        def call(side, q):
            proc.stdin.write(json.dumps([side, q]) + "\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())

        def phone(**q):
            return call("phone", q)

        original = clouds.api
        clouds.api = lambda url, q: call("desktop", q)
        w = daypin.Widget()
        c = w.cloud

        def sync():
            limit = time.monotonic() + 5
            for _ in range(5):
                c.timer.stop()
                if not c.pending:
                    c.poll()
                while c.pending and time.monotonic() < limit:
                    app.processEvents()
                    time.sleep(0.01)
                if not c.pending and c.state in ("online", "auth"):
                    c.timer.stop()
                    return
            raise AssertionError(c.state)

        try:
            self.assertIsNone(c.session)
            w.entry.setText("desktop")
            w.add()
            w.entry.setText("unsubmitted")
            c.pair("https://example.com/daypin", phone(op="ticket")["code"])
            sync()
            snap = phone(op="read")
            self.assertEqual(snap["items"][0]["text"], "desktop")
            item = snap["items"][0]
            extra = dict(item, text="phone", id="b" * 32)
            phone(op="write", rev=snap["rev"], items=[extra, dict(item, text="changed")])
            w.toggle(w.tasks[0], "star")
            sync()
            self.assertEqual(w.tasks[0]["text"], "phone")
            self.assertEqual(w.tasks[1]["text"], "changed")
            self.assertTrue(phone(op="read")["items"][1]["star"])
            self.assertEqual(w.entry.text(), "unsubmitted")
            w.toggle(w.tasks[0], "done")
            w.remove([w.tasks[0]], archive=True)
            sync()
            self.assertTrue(phone(op="read")["items"][1]["archived"])
            self.assertNotIn(c.session["token"], daypin.db.FILE.read_text())
            c.stop()
            w2 = daypin.Widget()
            c = w2.cloud
            self.assertIsNotNone(c.session)
            sync()
            phone(op="revoke")
            sync()
            self.assertEqual(c.state, "auth")
            self.assertFalse(clouds.file().exists())
            self.assertEqual(len(w2.archive), 1)
            w2.deleteLater()
        finally:
            c.stop()
            w.deleteLater()
            clouds.api = original
            proc.stdin.close()
            proc.wait(timeout=3)
            proc.stdout.close()


if __name__ == "__main__":
    unittest.main()
