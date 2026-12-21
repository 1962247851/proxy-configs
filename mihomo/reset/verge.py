"""Clash Verge Rev: reset current profile selections or the live loopback controller."""
import argparse
import getpass
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

try:
    import yaml
except ImportError:
    sys.exit("Install PyYAML first. See mihomo/reset/README.md")

ROOT = Path(__file__).resolve().parent.parent
APP = "io.github.clash-verge-rev.clash-verge-rev"
URL = "https://raw.githubusercontent.com/1962247851/proxy-configs/main/mihomo/defaults.yaml"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def scoped(defaults, scope):
    def section(k):
        if k.startswith("🔗 住宅中转专用"):
            return "relay"
        if k.startswith(("🚀 ", "📦 下载出口", "🛡️ ")):
            return "base"
        return "apps"
    return {k: v for k, v in defaults.items() if scope == "all" or section(k) == scope}


def policy(local):
    ref = yaml.safe_load((ROOT / "defaults.yaml").read_bytes())["defaults"]
    if local:
        return ref
    with urllib.request.urlopen(URL, timeout=12) as response:
        data = response.read(65537)
    require(len(data) <= 65536, "策略文件过大")
    doc = yaml.safe_load(data)
    require(doc["version"] == 1 and doc["defaults"].keys() == ref.keys(),
            "策略结构变化，请重新下载完整工具")
    return doc["defaults"]


def home():
    base = Path(os.environ["APPDATA"]) if os.name == "nt" else Path.home() / "Library/Application Support"
    return base / APP


def check_closed():
    if os.name == "nt":
        out = subprocess.check_output(["tasklist", "/FO", "CSV", "/NH"]).lower()
        running = b'"clash-verge.exe"' in out or b'"clash verge.exe"' in out
    else:
        out = subprocess.check_output(["ps", "-A", "-o", "comm="]).lower()
        running = any(line.split(b"/")[-1] in (b"clash-verge", b"clash verge") for line in out.splitlines())
    require(not running, "请先从托盘或菜单栏完全退出 Clash Verge，或使用 --live")


def parse(text):
    # Keep scalars as strings. Never reserialize other profiles, URLs or settings.
    obj = yaml.load(text, Loader=yaml.BaseLoader)
    matches = [i for i, item in enumerate(obj["items"]) if item.get("uid") == obj["current"]]
    require(obj["current"] and len(matches) == 1, "请先选择 OR-Mihomo 订阅")
    return obj, matches[0]


def field(node, key):
    return next((v for k, v in node.value if k.value == key), None)


def replace_selected(text, values):
    obj, i = parse(text)
    item = obj["items"][i]
    entries = item.get("selected")
    if entries in (None, "", "null", "~"):
        entries = []
    require(isinstance(entries, list), "不支持的 selected 格式")
    result = [dict(x, now=values[x["name"]]) if x["name"] in values else x
              for x in entries if x["name"] not in values or values[x["name"]]]
    result += [{"name": k, "now": v} for k, v in values.items()
               if v and not any(x["name"] == k for x in entries)]
    node = field(yaml.compose(text, Loader=yaml.BaseLoader), "items").value[i]
    old = field(node, "selected")
    encoded = json.dumps(result, ensure_ascii=False)
    if old is None:
        require(not node.flow_style, "不支持该订阅格式")
        pos = node.start_mark.index
        sep = "\r\n" if "\r\n" in text else "\n"
        new = text[:pos] + "selected: " + encoded + sep + " " * node.start_mark.column + text[pos:]
    else:
        start, end = old.start_mark.index, old.end_mark.index
        new = text[:start] + " " + encoded + text[start:end][len(text[start:end].rstrip()):] + text[end:]
    item["selected"] = result
    require(parse(new)[0] == obj, "配置保护检查失败，未写入")
    return new


class Profile:
    def __init__(self, root):
        self.path = root / "profiles.yaml"
        require(not self.path.is_symlink(), "不修改符号链接")
        self.raw = self.path.read_bytes()
        self.text = self.raw.decode("utf-8")
        obj, i = parse(self.text)
        item = obj["items"][i]
        self.identity = "profile:" + item["uid"]
        name = item["file"]
        require(Path(name).name == name, "订阅文件路径异常")
        self.source = root / "profiles" / name
        self.content = self.source.read_bytes()
        config = (json.loads(self.content) if self.content.lstrip().startswith(b"{")
                  else yaml.load(self.content, Loader=yaml.BaseLoader))
        self.groups = {g["name"]: g for g in config["proxy-groups"]}
        self.providers = config.get("proxy-providers", {})
        entries = item.get("selected")
        self.now = {}
        if entries not in (None, "", "null", "~"):
            for x in entries:
                require(x["name"] not in self.now, "存在重复的选择记录")
                self.now[x["name"]] = x.get("now")

    def snapshot(self, targets):
        for k, v in targets.items():
            g = self.groups.get(k, {})
            available = v is None or v in g.get("proxies", [])
            if not available:
                providers = self.providers
                available = any(v == node.get("name") for name in g.get("use", [])
                                for node in providers.get(name, {}).get("payload", []))
            require(g.get("type") == "select" and available,
                    f"订阅不兼容或选项不存在，请先更新 OR-Mihomo：{k}")
        return {k: self.now.get(k) for k in targets}

    def apply(self, changes, before):
        new = replace_selected(self.text, changes).encode()
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(new)
        try:
            check_closed()
            require(self.path.read_bytes() == self.raw and self.source.read_bytes() == self.content,
                    "订阅已变化，请重试")
            os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)


class Live:
    def __init__(self, root, port):
        if port:
            self.secret = getpass.getpass("Controller secret: ")
        else:
            config = yaml.load((root / "clash-verge.yaml").read_bytes(), Loader=yaml.BaseLoader)
            port = int(config.get("external-controller", "").split(":")[-1] or 0)
            self.secret = config.get("secret", "")
        require(0 < port < 65536, "未开启本机控制器，请使用退出后恢复模式")
        self.port = port
        self.identity = "live:" + str(port)

    def request(self, k=None, v=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=8)
        headers = {"Content-Type": "application/json"}
        if self.secret:
            headers["Authorization"] = "Bearer " + self.secret
        try:
            if k is None:
                conn.request("GET", "/proxies", headers=headers)
            else:
                conn.request("PUT", "/proxies/" + urllib.parse.quote(k, safe=""),
                             json.dumps({"name": v}), headers)
            r = conn.getresponse()
            require(r.status in (200, 204), f"控制器返回 HTTP {r.status}")
            if k is None:
                return json.load(r)["proxies"]
        finally:
            conn.close()

    def snapshot(self, targets):
        groups = self.request()
        for k, v in targets.items():
            g = groups.get(k, {})
            require(g.get("type") == "Selector" and v in g.get("all", []) and g.get("now"),
                    f"当前组不可用：{k}")
        return {k: groups[k]["now"] for k in targets}

    def apply(self, changes, before):
        require(self.snapshot(changes) == before, "当前选择已变化，请重试")
        sent = []
        try:
            for k, v in changes.items():
                sent.append(k)
                self.request(k, v)
            require(self.snapshot(changes) == changes, "回读不匹配")
        except (Exception, KeyboardInterrupt):
            for k in reversed(sent):
                try:
                    self.request(k, before[k])
                except Exception:
                    print("回退请求失败", k)
            require(self.snapshot(before) == before, "回退不完整，请用备份恢复")
            raise ValueError("切换失败，已回退") from None


def run(args):
    os.umask(0o077)
    root = args.directory or home()
    backend = Live(root, args.port) if args.live else Profile(root)
    defaults = policy(args.local or args.restore)
    target = scoped(defaults, args.scope)
    if args.restore:
        data = json.loads(args.restore.read_bytes())
        require(data["identity"] == backend.identity, "备份对应的订阅或控制器不同")
        target = data["before"]
        require(target and target.keys() <= defaults.keys(), "备份范围错误")
    require(target and all((v is None and args.restore and not args.live) or
                           (isinstance(v, str) and v) for v in target.values()), "无效的目标")
    now = backend.snapshot(target)
    changes = {k: v for k, v in target.items() if now[k] != v}
    print(f"检查 {len(target)} 组，差异 {len(changes)} 组")
    for k, v in changes.items():
        print(k, now[k] or "(无记录)", "→", v or "(无记录)")
    if not changes or not args.apply:
        return
    if not args.live:
        check_closed()
    before = {k: now[k] for k in changes}
    folder = root / "or-reset-backups"
    folder.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, suffix=".json", delete=False) as f:
        json.dump(dict(identity=backend.identity, before=before), f, ensure_ascii=False)
    print("备份", f.name)
    backend.apply(changes, before)
    print("当前内核已更新，重新激活订阅可能恢复旧记录" if args.live else "已保存，请重新打开 Clash Verge")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--port", type=int)
    parser.add_argument("--scope", choices=["all", "relay", "apps"], default="all")
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if args.apply and args.preview:
        parser.error("choose --preview or --apply")
    if args.port and not args.live or args.restore and args.scope != "all":
        parser.error("--port needs --live; --restore cannot combine with --scope")
    try:
        run(args)
    except (Exception, KeyboardInterrupt) as e:
        # YAML diagnostics can contain subscription credentials.
        sys.exit(str(e) if type(e) is ValueError and not str(e).isascii() else
                 f"{type(e).__name__}: 检查配置目录、控制器或网络。离线可用 --local")
