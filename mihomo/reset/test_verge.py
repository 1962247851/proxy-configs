import json
import os
import subprocess
import threading
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

import verge


class ResetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "profiles.yaml"
        self.args = Namespace(directory=self.root, live=False, port=None, apply=False,
                              restore=None, local=True, scope="all")
        self.defaults = verge.policy(True)
        self.groups = [{"name": k, "type": "select", "proxies": ["OLD", v]}
                       for k, v in self.defaults.items()]
        (self.root / "profiles").mkdir()
        self.source = self.root / "profiles" / "test.yaml"
        self.source.write_text(json.dumps({"proxy-groups": self.groups}), encoding="utf8")
        self.file.write_bytes("""current: active
items:
- uid: active
  file: test.yaml
  selected:
  - name: 🚀 节点选择
    now: OLD
  - name: DNS-AUTO
    now: old_dns
  url: 'keep:private'
- uid: other
  selected: [{name: x, now: y}]
""".replace("\n", "\r\n").encode())

    @patch("builtins.print")
    @patch("verge.check_closed")
    def test_round_trip(self, closed, output):
        raw = self.file.read_bytes()
        verge.run(self.args)
        self.assertEqual(raw, self.file.read_bytes())
        self.args.apply = True
        verge.run(self.args)
        self.assertEqual(verge.Profile(self.root).snapshot(self.defaults), self.defaults)
        self.assertIn(raw[raw.index(b"  url:"):], self.file.read_bytes())
        verge.run(self.args)
        backup, = (self.root / "or-reset-backups").glob("*.json")
        self.assertNotIn("private", backup.read_text(encoding="utf8"))
        self.args.restore = backup
        verge.run(self.args)
        self.assertEqual(verge.parse(raw.decode()), verge.parse(self.file.read_bytes().decode()))

    def test_empty_and_missing(self):
        for entry in ["", "  selected: []\n", "  selected: null\n"]:
            text = "current: a\nitems:\n- uid: a\n" + entry + "  file: f\n"
            changed = verge.replace_selected(text, self.defaults)
            self.assertEqual(len(verge.parse(changed)[0]["items"][0]["selected"]), 27)

    def test_scope(self):
        self.assertEqual(len(verge.scoped(self.defaults, "apps")), 19)
        self.assertEqual(len(verge.scoped(self.defaults, "relay")), 4)

    def test_incompatible(self):
        self.source.write_text('{"proxy-groups":[]}', encoding="utf8")
        with self.assertRaises(ValueError):
            verge.run(self.args)

    def test_http(self):
        groups = {g["name"]: {"type": "Selector", "now": "OLD", "all": g["proxies"]}
                  for g in self.groups}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path != "/proxies" or self.headers.get("Authorization") != "Bearer test":
                    return self.send_error(403)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"proxies": groups}).encode())

            def do_PUT(self):
                key = unquote(self.path.split("/")[-1])
                groups[key]["now"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["name"]
                self.send_response(204)
                self.end_headers()

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                (self.root / "clash-verge.yaml").write_text(
                    f"external-controller: 127.0.0.1:{server.server_port}\nsecret: test\n")
                self.args.live = self.args.apply = True
                with patch("builtins.print"):
                    verge.run(self.args)
                self.assertEqual({k: v["now"] for k, v in groups.items()}, self.defaults)
            finally:
                server.shutdown()

    def test_launcher(self):
        cmd = ["cmd.exe", "/c", "Reset.cmd"] if os.name == "nt" else ["sh", "Reset.command"]
        subprocess.run(cmd + ["--directory", str(self.root), "--local", "--preview"],
                       cwd=Path(__file__).parent, check=True, stdout=subprocess.PIPE)

    def test_live_failure(self):
        live = verge.Live.__new__(verge.Live)
        before = {"A": "old", "B": "old"}
        state = dict(before)

        def request(k=None, v=None):
            if not k:
                return {key: {"type": "Selector", "now": val, "all": ["old", "new"]}
                        for key, val in state.items()}
            state[k] = v
            if k == "B" and v == "new":
                raise TimeoutError

        live.request = request
        with self.assertRaisesRegex(ValueError, "已回退"):
            live.apply({"A": "new", "B": "new"}, before)
        self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
