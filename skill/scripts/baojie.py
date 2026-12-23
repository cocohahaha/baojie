#!/usr/bin/env python3
"""保洁：编号、版本号、归档、搬动、撤销。只用标准库，不删除、不覆盖任何文件。

  baojie.py scan [文件夹 ...] [--out 计划.tsv]   盘点，写出计划，不动文件
  baojie.py apply 计划.tsv [--go]              预览；加 --go 才执行
  baojie.py undo [记录文件夹]                   撤销最近一次（或指定的一次）
  baojie.py check [文件夹 ...]                  只报还有几处不合规矩
  baojie.py find 关键词                         以前叫这个名字的东西现在在哪
  baojie.py new 文件夹 主题 [--ext html] [--go]  给新文件取名；--go 同时把旧版收进归档
  baojie.py keep 路径                           这一份一直留在外面，不按时间归档
"""
import argparse, collections, datetime as dt, glob, hashlib, html, json, os, plistlib, re, subprocess, sys
import unicodedata, urllib.parse
from pathlib import Path

HOME = Path(os.environ.get("BAOJIE_HOME") or Path.home())
CONF = HOME / ".config/baojie/config.json"
DEFAULT = {
    "root": "~/Documents",                      # 柜子：里面的东西编号、分版本
    "desk": ["~/Desktop", "~/Downloads", "~"],  # 台面：只收散件，不在这里存东西
    "inbox": "~/Documents/00 收件箱",
    "installers": "~/Documents/90 归档/安装包",
    "log": "~/Documents/_整理记录/保洁",
    "days": 14,                                 # 报告类多少天没动过就归档
    "hands_off": [],                            # 应用自己的目录，完全不进去
    "shelves_only": [],                         # 程序写死了路径的项目，只整理里面的报告和截图
    "guides": [],                               # 写着路径的说明文件，搬动后跟着改
    "keep": [],                                 # 不按时间归档的东西
}
ARCHIVE = "99 归档"
SHELF = {"报告", "_截图", "原型", "reports"}
FIXED = {"agents.md", "claude.md", "gemini.md", "progress.md", "readme.md", "skill.md", "handoff.md", "context.md",
         "license", "index.html", "changelog.md", "_index.md", "文件夹索引.md", "索引.md", "icon\r"} | SHELF
ARCH_RX = re.compile(r"^(\d\d[ _])?(归档|旧版|旧版本|作废|作废版|archived?|archives|old)$", re.I)
MARKS = {".git", "package.json", "pyproject.toml", "cargo.toml", "go.mod", "skill.md", "manifest.json", "wrangler.toml",
         "requirements.txt", "makefile", "package.swift"}
CODE_DIRS = {"src", "assets", "css", "js", "public", "functions", "scripts", "lib", "dist", "node_modules", "web",
             "static", "vendor", "harness", "build", "site"}
CODE_EXT = {".py", ".sh", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".swift", ".toml", ".json", ".jsonl", ".yaml", ".yml",
            ".plist", ".rs", ".go", ".css"}
BUNDLE = {".app", ".key", ".pages", ".numbers", ".xcodeproj", ".photoslibrary", ".sparsebundle", ".rtfd", ".band",
          ".fcpbundle", ".imovielibrary", ".bundle", ".framework", ".pvt"}
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".heic", ".tif", ".tiff", ".svg", ".m4a", ".mp3", ".wav", ".mov", ".mp4",
         ".ttf", ".otf", ".woff", ".woff2"}
PARTIAL = {".crdownload", ".download", ".part", ".partial", ".tmp"}
INSTALL = {".dmg", ".pkg", ".exe", ".msi", ".apk", ".ipa"}
PERIODIC = re.compile(r"(纪要|周报|月报|季报|日报|日页|日记|会议|工资单|账单|发票|收据|minutes|weekly|daily|monthly|recap|invoice|receipt)$", re.I)
SKIP_WALK = {"node_modules", ".git", ".venv", "venv", "__pycache__", "vendor", "dist", "site-packages"}
STATUS = ("自动", "归档", "留着", "不动", "待定")
COLS = ["状态", "原路径", "放到", "主题", "版本", "日期", "说明"]

nfc = lambda s: unicodedata.normalize("NFC", s)
full = lambda s: Path(os.path.expanduser(str(s).replace("~", str(HOME), 1) if str(s).startswith("~") else str(s)))
short = lambda p: nfc(str(p)).replace(nfc(str(HOME)), "~", 1)
today = lambda: dt.date.fromisoformat(os.environ["BAOJIE_TODAY"]) if os.environ.get("BAOJIE_TODAY") else dt.date.today()


def config():
    c = dict(DEFAULT)
    if CONF.is_file():
        c.update(json.loads(CONF.read_text(encoding="utf-8")))
    c["_root"], c["_inbox"], c["_log"] = full(c["root"]), full(c["inbox"]), full(c["log"])
    c["_off"] = {nfc(str(full(p))) for p in c["hands_off"]} | {nfc(str(c["_log"].parent)), nfc(str(c["_log"]))}
    c["_shelves"] = {nfc(str(full(p))) for p in c["shelves_only"]}
    c["_keep"] = {nfc(str(full(p))) for p in c["keep"]}
    return c


# ---------- 读名字 ----------

EXT = re.compile(r"((?:\.(?:src|tar|min|bilingual|original|zh-CN|zh|en))?\.(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{1,10})$")
NUM2, NUM3 = re.compile(r"^(\d\d(?= \S|[_\-、.]\D)|\d(?=[.、]\D))[ _\-、.]\s*"), re.compile(r"^(1\d\d) (?=\D)")
_D = r"(20\d\d)([-_./年]?)(0[1-9]|1[0-2])[-_./月]?(0[1-9]|[12]\d|3[01])日?"
DATE_TAIL = re.compile(r"[\s_\-·（(\[]*(?<!\d)" + _D + r"[）)\]]?$")
DATE_HEAD = re.compile(r"^" + _D + r"(?!\d)[\s_\-·]+")
VER_TAIL = re.compile(r"(?:^|[\s_\-·（(.])[vV](\d+(?:\.\d+)*)[）)]?$")
COPY_TAIL = re.compile(r"(?:\s*[（(]\d{1,2}[）)]|[\s_\-]*(?:副本|拷贝|的副本)(?:\s*\d+)?|\s+copy(?:\s*\d+)?)$", re.I)
FINAL_TAIL = re.compile(r"[\s_\-·（(]*(?:最终版|终版|定稿|最新版|新版|修改版|final)[）)]?$", re.I)
DATE_ONLY = re.compile(r"^20\d\d([-_.]?\d\d){0,2}$")


class Item:
    def __init__(s, path, wide=False):
        s.path, s.name = Path(path), nfc(Path(path).name)
        s.isdir = s.path.is_dir() and not s.path.is_symlink() and s.path.suffix.lower() not in BUNDLE
        m = None if s.isdir else EXT.search(s.name)
        s.ext = m.group(1) if m and m.start() else ""
        s.stem = s.name[: len(s.name) - len(s.ext)] if s.ext else s.name
        s.num = s.ver = s.date = None
        s.copy = s.final = False
        t = s.stem
        m = NUM2.match(t) or (NUM3.match(t) if wide else None)
        if m:
            s.num, t = int(m.group(1)), t[m.end():]
        m = DATE_HEAD.match(t)
        if m and t[m.end():].strip():
            s.date, t = "-".join((m.group(1), m.group(3), m.group(4))), t[m.end():]
        plain = None
        while True:
            for rx, what in ((DATE_TAIL, "date"), (VER_TAIL, "ver"), (COPY_TAIL, "copy"), (FINAL_TAIL, "final")):
                m = rx.search(t)
                if m and t[: m.start()].strip(" _-·."):
                    if what == "date":
                        s.date = s.date or "-".join((m.group(1), m.group(3), m.group(4)))
                    elif what == "ver":
                        s.ver = s.ver or m.group(1)
                    elif what == "final":
                        s.final, plain = True, plain or t
                    else:
                        s.copy = True
                    t = t[: m.start()]
                    break
            else:
                break
        s.theme = clean(t)
        s.said = clean(plain) if plain and not s.ver else s.theme   # 只有一份时保留「终版」这类原话
        if DATE_ONLY.match(s.stem):
            s.theme = s.said = ""
        if s.date and s.ver is None and (s.num is not None or PERIODIC.search(s.theme)):
            s.ver = "-"                               # 日期是它的身份，不是第几版
        st = s.path.lstat()
        s.mtime, s.size = st.st_mtime, st.st_size
        s.born = getattr(st, "st_birthtime", st.st_mtime)
        s.status, s.note, s.incoming, s.locked = "自动", "", False, ""

    @property
    def when(s):
        return s.date or dt.date.fromtimestamp(s.born if s.isdir else s.mtime).isoformat()

    @property
    def tidy(s):
        return s.num is not None


def clean(t):
    t = re.sub(r"[/:\\\t\n\r]", " ", nfc(t))
    return re.sub(r"\s+", " ", t).strip(" _-·.,，、")


def vt(v):
    return tuple(int(x) for x in v.split("."))


# ---------- 认地方 ----------

def entries(d):
    try:
        return sorted((p for p in Path(d).iterdir()), key=lambda p: nfc(p.name))
    except OSError:
        return []


def is_machine(d):
    """代码、网页、脚本数据：里面的名字被程序认着，不碰。"""
    for p in entries(d):
        n = p.name.lower()
        if n in MARKS or (n in CODE_DIRS and p.is_dir()) or (p.suffix.lower() in CODE_EXT and p.is_file()):
            return True
    return False


def is_set(d):
    """成套素材（连续帧、批量截图、录音）：文件夹编号，里面不逐个改。"""
    fs = [p.suffix.lower() for p in entries(d) if p.is_file() and not p.name.startswith(".")]
    if nfc(Path(d).parent.name) == "_截图" and fs:
        return True
    media = sum(x in MEDIA for x in fs)
    return (len(fs) >= 12 and media >= 0.8 * len(fs)) or (len(fs) > 30 and collections.Counter(fs).most_common(1)[0][1] >= 0.8 * len(fs))


def tool_named(d, c):
    """项目里全小写英文、没有空格的文件夹（logs、output、shots）是程序起的名字，不碰。"""
    try:
        parts = Path(d).relative_to(c["_root"]).parts
    except ValueError:
        return False
    return len(parts) > 3 and bool(re.match(r"^[a-z0-9][a-z0-9._-]*$", parts[-1])) and not DATE_ONLY.match(parts[-1]) and parts[-1] not in SHELF


def serial(kids):
    """sheet-1、sheet-2 这种自带连号的，不再加编号。"""
    by = collections.defaultdict(list)
    for p in kids:
        stem = nfc(p.stem)
        m = re.match(r"^(.*?)[ _\-]?(?<!\d)(\d{1,3})$", stem)
        if m and p.is_file() and not VER_TAIL.search(stem) and not DATE_TAIL.search(stem):
            by[(m.group(1), p.suffix.lower())].append(p)
    return {p for v in by.values() if len(v) > 1 for p in v}


def members(d, c):
    """这个文件夹里归保洁管的东西。"""
    kids = [p for p in entries(d) if not p.name.startswith(".") and nfc(p.name).lower() not in FIXED
            and not re.match(r"^[A-Z0-9_\-]+\.md$", p.name)
            and not p.name.startswith("_") and not p.is_symlink() and nfc(str(p)) not in c["_off"] | c["_shelves"]
            and p.suffix.lower() not in PARTIAL and not (p.is_dir() and tool_named(p, c)) and not (p.is_dir() and (ARCH_RX.match(nfc(p.name)) or DATE_ONLY.match(p.name)))]
    wide, own = sum(bool(NUM2.match(nfc(p.name))) for p in kids) >= 80, serial(kids)
    return [Item(p, wide) for p in kids if p not in own]


def archive_of(d):
    for p in entries(d):
        if p.is_dir() and ARCH_RX.match(nfc(p.name)):
            return p
    return Path(d) / ARCHIVE


def is_shelf(d, c):
    return nfc(Path(d).name) in SHELF or bool(re.match(r"^(\d\d )?报告$", nfc(Path(d).name)))


def folders(d, c, inside_shelf=False):
    """依次给出要整理的文件夹。"""
    d = Path(d)
    if nfc(str(d)) in c["_off"] or d.is_symlink():
        return
    machine, fixed = is_machine(d), nfc(str(d)) in c["_shelves"]
    if not machine and not fixed and not is_set(d):
        yield d
    for p in entries(d):
        n = nfc(p.name)
        if not p.is_dir() or p.is_symlink() or n.startswith(".") or p.suffix.lower() in BUNDLE or nfc(str(p)) in c["_off"]:
            continue
        if ARCH_RX.match(n) or n in SKIP_WALK:
            continue
        if n in SHELF:
            yield from folders(p, c, True)
        elif not n.startswith("_") and not machine and not fixed and not tool_named(p, c):
            yield from folders(p, c)


# ---------- 软链 ----------

def soft_links(c):
    """文稿、台面和工具目录里现在还通着的软链。node_modules 只看第一层（npm link 放在那里）。"""
    roots = [c["_root"], *map(full, [d for d in c["desk"] if d != "~"]),
             *map(full, ["~/.claude", "~/.codex", "~/.agents", "~/.config", "~/.local/bin", "~/bin", "~/.hermes", "~/.openclaw"])]
    out = set()
    for root in roots:
        for dp, dns, fns in os.walk(root):
            out.update(q for q in (os.path.join(dp, n) for n in dns + fns) if os.path.islink(q) and os.path.exists(q))
            me, up = os.path.basename(dp), os.path.basename(os.path.dirname(dp))
            if me == "node_modules":
                dns[:] = [x for x in dns if x.startswith("@")]
            elif up == "node_modules" and me.startswith("@"):
                dns[:] = []
            else:
                dns[:] = [x for x in dns if x == "node_modules" or x not in SKIP_WALK]
    return sorted(out)


def fold(p):
    return nfc(str(p)).casefold()


def trace(link):
    """按软链里写的路径走一遍。返回 (途中按名字进过的地方, 相对写法用 .. 退到的最高处)。"""
    t = os.readlink(link)
    cur = os.sep if os.path.isabs(t) else os.path.dirname(link)
    named, top = set(), None if os.path.isabs(t) else cur
    for part in t.split(os.sep):
        if part in ("", "."):
            continue
        if part == "..":
            cur = os.path.dirname(cur)
            if top is not None and len(cur) < len(top):
                top = cur
        else:
            cur = os.path.join(cur, part)
            named.add(fold(cur))
    return named, top if top is None else fold(top)


# ---------- 谁在用 ----------

class Users:
    """程序配置、软链、开着的文件、虚拟环境、git：改名会弄坏的东西，一律不动。"""
    CONFS = ["~/.claude/settings*.json", "~/Library/Application Support/Claude/claude_desktop_config.json",
             "~/.config/opencode/*.json*", "~/.hermes/config.yaml", "~/.cursor/mcp.json", "~/Library/LaunchAgents/*.plist",
             "~/.zshrc", "~/.zprofile", "~/.zshenv", "~/.bash_profile", "~/.gemini/*.json", "~/.openclaw/*.json"]
    TREES = ["~/.claude/skills", "~/.claude/commands", "~/.claude/hooks", "~/.claude/agents", "~/.config/opencode",
             "~/.codex/skills", "~/.agents/skills", "~/.hermes/skills", "~/.local/bin"]

    def __init__(s, c):
        s.c, buf, s.links = c, [], []
        names = [f for p in s.CONFS for f in glob.glob(str(full(p)))]
        for t in s.TREES:
            for dp, dns, fns in os.walk(full(t)):
                for n in list(dns) + fns:
                    q = os.path.join(dp, n)
                    if os.path.islink(q):
                        s.links.append(nfc(os.path.realpath(q)))
                dns[:] = [x for x in dns if x not in SKIP_WALK and x not in ("baojie", "references", "evals") and not x.startswith(".")]
                names += [os.path.join(dp, f) for f in fns]
        for f in names:
            try:
                if os.path.getsize(f) < 4_000_000:
                    raw = open(f, "rb").read()
                    if raw[:6] == b"bplist":
                        raw = json.dumps(plistlib.loads(raw), ensure_ascii=False, default=str).encode()
                    buf.append(raw.decode("utf-8", "ignore"))
            except Exception:
                continue
        cj = full("~/.claude.json")
        if cj.is_file():
            try:
                j = json.loads(cj.read_text(encoding="utf-8"))
                buf.append(json.dumps([j.get("mcpServers"), [p.get("mcpServers") for p in j.get("projects", {}).values()]], ensure_ascii=False, indent=0))
            except Exception:
                pass
        ct = full("~/.codex/config.toml")
        if ct.is_file():
            buf.append("\n".join(l for l in ct.read_text(encoding="utf-8", errors="ignore").splitlines() if not l.startswith("[projects.")))
        try:
            buf.append(subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=10).stdout)
        except Exception:
            pass
        lines = []
        for t in buf:
            for l in t.splitlines():
                l = l.replace("\\ ", " ").replace("$HOME", "~").replace("${HOME}", "~")
                if "%" in l:
                    l += "\n" + urllib.parse.unquote(l)
                if re.search(r"Documents|Desktop|Downloads", l):
                    lines.append(nfc(l).replace(nfc(str(HOME)), "~"))
        s.text = "\n".join(lines)
        s.open, s._git, s._code, s._why = set(), {}, {}, {}
        s.named, s.relative = set(), []
        for l in soft_links(c):
            named, top = trace(l)
            s.named |= named
            if top is not None:
                s.relative.append((fold(l), top))
        try:
            out = subprocess.run(["lsof", "-nP", "-Fn"], capture_output=True, timeout=60).stdout
        except Exception:
            out = b""
        base = str(HOME).encode()
        for line in out.split(b"\n"):
            if line.startswith(b"n" + base):
                raw = re.sub(rb"\\x([0-9a-f]{2})", lambda m: bytes([int(m.group(1), 16)]), line[1:])
                s.open.add(nfc(raw.decode("utf-8", "replace")))

    @staticmethod
    def said(text, needle):
        i = text.find(needle)
        while i >= 0:
            j = i + len(needle)
            if j >= len(text) or text[j] in "/\"'`\\ \n\r\t,;:)]}<>|*，。；、）":
                return True
            i = text.find(needle, i + 1)
        return False

    def project(s, p):
        try:
            parts = Path(p).relative_to(s.c["_root"]).parts
        except ValueError:
            return None
        depth = 3 if len(parts) > 2 and re.match(r"^\d\d ", parts[0]) and re.match(r"^\d\d ", parts[1]) and not re.match(r"^\d\d 报告$", parts[0]) else 2
        return s.c["_root"].joinpath(*parts[:depth]) if len(parts) > depth else None

    def code(s, root):
        if root not in s._code:
            buf, n = [], 0
            for dp, dns, fns in os.walk(root):
                dns[:] = [x for x in dns if x not in SKIP_WALK]
                for f in fns:
                    e = os.path.splitext(f)[1].lower()
                    if e in CODE_EXT and e != ".jsonl" and n < 4000:
                        q = os.path.join(dp, f)
                        try:
                            if os.path.getsize(q) < (20_000 if e == ".json" else 400_000):
                                buf.append(open(q, encoding="utf-8", errors="ignore").read()); n += 1
                        except OSError:
                            pass
            s._code[root] = nfc("\n".join(buf))
        return s._code[root]

    def tracked(s, d):
        if d not in s._git:
            names = set()
            if any((q / ".git").exists() for q in [d, *d.parents]):
                r = subprocess.run(["git", "-C", str(d), "ls-files", "-z"], capture_output=True)
                names = {nfc(x.decode("utf-8", "ignore").split("/")[0]) for x in r.stdout.split(b"\0") if x}
            s._git[d] = names
        return s._git[d]

    def why(s, it, shelf, dest=None):
        """返回不能动的理由；能动返回空。dest 是打算搬到的路径，不知道时按换文件夹算。"""
        leaving = dest is None or dest.parent != it.path.parent
        k = (it.path, shelf, leaving)
        if k not in s._why:
            s._why[k] = s._look(it, shelf, leaving)
        return s._why[k]

    def _look(s, it, shelf, leaving):
        p, me = it.path, nfc(str(it.path))
        if s.said(s.text, short(p)) or any(l == me or l.startswith(me + "/") for l in s.links):
            return "程序配置里写着这个路径"
        here, inside = fold(p), fold(p) + "/"
        if here in s.named:
            return "有软链指着它，改名会断"
        if leaving and any(l.startswith(inside) and not (top + "/").startswith(inside) for l, top in s.relative):
            return "里面的软链指向外面，换文件夹会断"
        if any(o == me or o.startswith(me + "/") for o in s.open):
            return "正在被打开"
        if not shelf and it.name in s.tracked(p.parent):
            return "在 git 仓库里"
        if it.isdir:
            now = dt.datetime.now().timestamp()
            for q in [x for k in entries(p) for x in ([k] if k.is_file() else entries(k) if k.is_dir() and not k.is_symlink() else [])]:
                if q.is_file() and not q.name.startswith(".") and 0 <= now - q.stat().st_mtime < 1800:
                    return "半小时内还在改"
            for dp, dns, fns in os.walk(p):
                if "pyvenv.cfg" in fns:
                    return "里面有 Python 环境，改名会失效"
                g = os.path.join(dp, ".git")
                if os.path.isfile(g) or os.path.isdir(os.path.join(g, "worktrees")):
                    return "里面有 git 工作树，改名会失效"
                dns[:] = [x for x in dns if x not in ("node_modules", ".git", "__pycache__")] if dp.count(os.sep) - me.count(os.sep) < 4 else []
        root = s.project(p)
        if root and not shelf and s.said(s.code(root), it.name):
            return "项目里的脚本写着这个名字"
        return ""


# ---------- 排版本、排号、定去处 ----------

def last_used(paths):
    if not paths or not os.path.exists("/usr/bin/mdls"):
        return 0
    r = subprocess.run(["/usr/bin/mdls", "-raw", "-name", "kMDItemLastUsedDate", *map(str, paths)], capture_output=True, text=True)
    best = 0
    for x in r.stdout.split("\0"):
        try:
            best = max(best, dt.datetime.strptime(x.strip(), "%Y-%m-%d %H:%M:%S %z").timestamp())
        except ValueError:
            pass
    return best


def idle_days(it):
    """距离最后一次改动或打开多少天。"""
    if it.isdir:
        fs = [x for p in entries(it.path) for x in ([p] if p.is_file() else entries(p) if p.is_dir() and not p.is_symlink() else [])
              if x.is_file() and not x.name.startswith(".") and x.name.lower() not in FIXED]
        t = max([p.lstat().st_mtime for p in fs] or [0])
        fs = [p for p in fs if p.parent == it.path][:40]
    else:
        t, fs = it.mtime, [it.path]
    if it.date:
        t = max(t, dt.datetime.fromisoformat(it.date).timestamp())
    t = max(t or it.mtime, last_used(fs) if fs else 0)
    return (today() - dt.date.fromtimestamp(t)).days


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def key(it):
    k = it.theme.casefold()
    return (k, it.when) if it.ver == "-" else (k, f"#{it.num}" if getattr(it, "alone", False) else "")


def layout(folder, items, c, planned=None):
    """给一个文件夹里的东西定编号、版本和去处。返回 [(item, 目标路径, 说明)]。"""
    shelf, arch = is_shelf(folder, c), archive_of(folder)
    shots = nfc(Path(folder).name) == "_截图"
    # 计划之外、还没编过号的东西不参与，但占着位置
    live = [i for i in items if i.status not in ("不动", "待定") and not i.locked and i.theme and (planned is None or i.path in planned or i.tidy)]
    old = [Item(p) for p in entries(arch) if not p.name.startswith(".")] if arch.is_dir() else []
    seen = collections.defaultdict(set)
    for i in live:
        if i.num is not None and not i.incoming and i.ver is None:
            seen[i.theme.casefold()].add(i.num)
    for i in live:                                       # 01_清单、02_清单：编号不同就是不同的东西，不是版本
        i.alone = i.num is not None and not i.incoming and i.ver is None and len(seen[i.theme.casefold()]) > 1
    nums, owner = {}, {}
    for i in items:
        if i not in live and i.num is not None:
            owner.setdefault(i.num, None)
    for i in sorted((x for x in live if x.num is not None and not x.incoming), key=lambda x: x.when, reverse=True) + [o for o in old if o.num is not None]:
        k = key(i)
        if k not in nums and i.num not in owner:
            nums[k], owner[i.num] = i.num, k
    groups = collections.defaultdict(list)
    for i in live:
        groups[key(i)].append(i)
    n = max([x for x in owner if x < 90 or x > 99] or [0])
    for k in sorted((k for k in groups if k not in nums), key=lambda k: (min(i.when for i in groups[k]), k)):
        n += 1
        if n == 90:
            n = 100
        nums[k] = n
    out = []
    for k, g in groups.items():
        # 同名不同格式、或同一天不同格式，算同一版
        vers = []
        for i in sorted(g, key=lambda x: (x.when, x.mtime)):
            for v in vers:
                same = i.ver == v[0].ver if i.ver and v[0].ver else i.stem == v[0].stem or (
                    i.date and i.date == v[0].date and i.ext and all(x.ext and x.ext != i.ext for x in v))
                if same and not any(x.stem != i.stem and x.ext == i.ext and x.isdir == i.isdir for x in v):
                    v.append(i); break
            else:
                vers.append([i])
        exp = lambda v: next((i.ver for i in v if i.ver and i.ver != "-"), None)
        if all(exp(v) for v in vers):
            vers.sort(key=lambda v: vt(exp(v)))
        kept = [vt(o.ver) for o in old if o.ver and o.ver != "-" and key(o) == k]
        last = max(kept) if kept else (0,)
        show = (shelf and not shots) or len(vers) > 1 or bool(kept) or any(exp(v) for v in vers)
        twins = {}
        for v in vers:                                   # 内容完全相同的多余副本
            for i in v:
                if not i.isdir and i.size and sum(j.size == i.size and not j.isdir for w in vers for j in w) > 1:
                    twins.setdefault((i.size, sha(i.path)), []).append(i)
        dup = {j for t in twins.values() if len(t) > 1 for j in sorted(t, key=lambda x: (x.copy, x.num is None, x.when))[1:]}
        real = [v for v in vers if any(i not in dup for i in v)]
        names = {}
        for idx, v in enumerate(real):
            e = exp(v)
            if v[0].ver == "-":
                names[idx] = None; continue
            if not e:
                nxt = min([vt(exp(w)) for w in real[idx + 1:] if exp(w)] or [(10 ** 9,)])
                e = str(last[0] + 1)
                if vt(e) >= nxt:
                    e = f"{last[0]}.{(last[1] if len(last) > 1 else 0) + 1}"
            names[idx], last = (e if show and (len(real) > 1 or (shelf and not shots) or kept or exp(v)) else None), max(last, vt(e))
        lead = next((i for i in reversed(g) if i.num is not None and not i.incoming), g[-1])
        theme = lead.said if len({i.stem for i in g}) == 1 and not shelf else lead.theme
        for idx, v in enumerate(real):
            newest = idx == len(real) - 1
            idle = min(idle_days(i) for i in v) if shelf and newest or v[0].ver == "-" and shelf else 0
            for i in v:
                if i in dup:
                    continue
                date = i.when if shelf and i.ver != "-" else i.date
                why, dest = "", folder
                if i.status == "归档":
                    dest, why = arch, "归档"
                elif i.status == "留着" or nfc(str(i.path)) in c["_keep"]:
                    why = "留在外面"
                elif not newest and i.ver != "-":
                    dest, why = arch, f"旧版，已有 v{names[len(real) - 1]}"
                elif shelf and not i.incoming and idle > c["days"]:
                    dest, why = arch, f"{idle} 天没动过"
                if i.num == nums[k] and i.ver == names[idx] or (i.num == nums[k] and i.ver == "-"):
                    name = i.name if i.date == date and theme in (i.theme, i.said) else None
                else:
                    name = None
                name = name or " ".join(x for x in (f"{nums[k]:02d}", theme, f"v{names[idx]}" if names[idx] else "", date or "") if x) + i.ext
                out.append((i, dest / name, why))
        for i in dup:
            first = next(t for t in twins.values() if i in t)
            first = sorted(first, key=lambda x: (x.copy, x.num is None, x.when))[0]
            out.append((i, arch / (" ".join(x for x in (f"{nums[k]:02d}", theme, i.date or "", "重复") if x) + i.ext), f"和「{first.name}」内容相同"))
    # 同名时加尾号，不覆盖
    taken = {nfc(p.name).casefold() for p in entries(arch)}
    final = []
    for i, d, why in out:
        if d.parent == arch and d != i.path:
            base, m = d, 2
            while d.name.casefold() in taken:
                it = Item.__new__(Item); s = EXT.search(base.name); e = s.group(1) if s and not i.isdir else ""
                d = arch / f"{base.name[: len(base.name) - len(e)] if e else base.name}-{m}{e}"; m += 1
            taken.add(d.name.casefold())
        final.append((i, d, why))
    return final


# ---------- 盘点 ----------

def targets(args, c):
    if not args:
        return None
    out = []
    for a in args:
        p = full(a)
        if not p.is_dir():
            hits = [q for q in glob.glob(str(c["_root"] / "**" / f"*{glob.escape(a)}*"), recursive=True) if os.path.isdir(q)] if "/" not in a else []
            sys.exit(f"没有这个文件夹: {a}" + ("\n是不是：\n" + "\n".join(short(h) for h in hits[:10]) if hits else ""))
        out.append(p)
    return out


def loose(c, only):
    """台面、收件箱和文稿根目录里的散件。"""
    out = []
    for d in map(full, c["desk"]):
        if only and d not in only:
            continue
        for p in entries(d):
            if p.name.startswith(".") or p.is_symlink() or p.suffix.lower() in PARTIAL | {".app"} or p.name.lower() in FIXED:
                continue
            if d == HOME and not p.is_file():
                continue
            out.append(p)
    root = c["_root"]
    if not only or root in only:
        out += [p for p in entries(root) if not p.name.startswith((".", "_")) and nfc(p.name).lower() not in FIXED and not p.is_symlink()
                and nfc(str(p)) not in c["_off"] and not NUM2.match(nfc(p.name)) and not (p.is_dir() and nfc(p.name) in SHELF)]
    if (not only or c["_inbox"] in only or root in only) and c["_inbox"].is_dir():
        for p in entries(c["_inbox"]):
            if p.name.startswith(".") or nfc(p.name) == "待确认":
                continue
            out += [q for q in entries(p) if not q.name.startswith(".")] if p.is_dir() and DATE_ONLY.match(p.name) else [p]
    return out


def source_of(p):
    r = subprocess.run(["/usr/bin/mdls", "-raw", "-name", "kMDItemWhereFroms", str(p)], capture_output=True, text=True).stdout if os.path.exists("/usr/bin/mdls") else ""
    m = re.search(r'https?://([^/"]+)', r)
    return m.group(1) if m else ""


def survey(c, only=None):
    """返回 (要改的行, 不能动的行, 散件行)。"""
    users, change, held, desk = Users(c), [], [], []
    for p in loose(c, only):
        i = Item(p)
        w = users.why(i, True)
        size = f"{i.size / 1e6:.1f} MB" if not i.isdir else "文件夹"
        note = " · ".join(x for x in (size, dt.date.fromtimestamp(i.mtime).isoformat(), source_of(p)) if x)
        if w:
            held.append((i, w)); continue
        if p.suffix.lower() in INSTALL:
            desk.append([("自动", short(p), c["installers"], i.said, "", "", f"安装包 · {note}")])
        else:
            desk.append([("待定", short(p), "", i.said, "", i.date or "", note)])
    skip = {nfc(str(c["_inbox"]))}
    roots = only or [c["_root"]]
    seen, going = set(), set()
    for r in roots:
        try:
            r.relative_to(c["_root"])
        except ValueError:
            continue
        for d in folders(r, c):
            if any(x == d or x in d.parents for x in going):
                continue
            if d == c["_root"] or nfc(str(d)) in skip or nfc(str(d)).startswith(nfc(str(c["_inbox"])) + "/") or d in seen:
                continue
            seen.add(d)
            items = members(d, c)
            for _ in range(6):
                plan = [(i, q, w) for i, q, w in layout(d, items, c) if q != i.path]
                bad = [(i, w) for i, q, _ in plan for w in [users.why(i, is_shelf(d, c), q)] if w]
                if not bad:
                    break
                lock(items, bad)
            held += [(i, i.locked) for i in items if i.locked]
            going |= {i.path for i, q, _ in plan if i.isdir and q.parent != d}
            for i, q, w in plan:
                change.append((("自动", short(i.path), "", i.theme if q.parent != d or i.said == i.theme else i.said, i.ver or "", i.date or "",
                                "→ " + (f"{q.parent.name}/" if q.parent != d else "") + q.name + (f"（{w}）" if w else ""))))
    return change, held, [r[0] for r in desk]


def lock(items, bad):
    """不能改名的，连同它的同名文件（报告.html 和 报告.md）一起不动。"""
    new = []
    for i, w in bad:
        for j in items:
            if not j.locked and (j is i or j.stem == i.stem):
                j.locked = w if j is i else f"和「{i.name}」是一对，那个不能改名"
                new.append(j)
    return new


def cmd_scan(a, c):
    only = targets(a.path, c)
    change, held, desk = survey(c, only)
    out = Path(a.out) if a.out else c["_log"] / "计划.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("# 状态: 自动 归档 留着 不动 待定。同一个文件夹里主题相同就是同一份东西的不同版本；版本写 - 表示日期是身份、不分版本。\n")
        f.write("#" + "\t".join(COLS) + "\n")
        for r in desk + change:
            f.write("\t".join(str(x).replace("\t", " ") for x in r) + "\n")
        for i, w in held:
            f.write(f"#不动\t{short(i.path)}\t\t\t\t\t{w}\n")
    arch = sum(f"→ {ARCHIVE}" in r[6] or "归档/" in r[6] for r in change)
    print(f"散件 {len(desk)}，要改名 {len(change) - arch}，要归档 {arch}，不能动 {len(held)}")
    for w, n in collections.Counter(w for _, w in held).most_common():
        print(f"  不能动 · {w}: {n}")
    for d, n in collections.Counter(str(Path(r[1]).parent) for r in change).most_common(25):
        print(f"  {n:4d}  {d}")
    print(f"计划: {out}")


# ---------- 执行 ----------

def read_plan(path):
    rows = []
    for n, l in enumerate(open(path, encoding="utf-8"), 1):
        l = l.rstrip("\n")
        if not l.strip() or l.startswith("#"):
            continue
        f = (l.split("\t") + [""] * 7)[:7]
        if f[0] not in STATUS:
            sys.exit(f"第 {n} 行状态写错了: {f[0]}")
        if f[4] and f[4] != "-" and not re.match(r"^v?\d+(\.\d+)*$", f[4], re.I):
            sys.exit(f"第 {n} 行版本写错了: {f[4]}")
        if f[5] and not re.match(r"^20\d\d-\d\d-\d\d$", f[5]):
            sys.exit(f"第 {n} 行日期写错了: {f[5]}")
        rows.append(f)
    return rows


def numbered_dir(p, c, made):
    """要放进去的文件夹还不存在时，自动编号新建。"""
    p = full(p)
    if p in made:
        return made[p]
    if p.is_dir():
        return p
    root = c["_root"]
    if root not in p.parents:
        sys.exit(f"目标不在文稿里: {p}")
    parent = numbered_dir(p.parent, c, made)
    name = nfc(p.name)
    if name not in SHELF and not name.startswith("_") and not NUM2.match(name) and not DATE_ONLY.match(name):
        hit = [q for q in entries(parent) if q.is_dir() and nfc(NUM2.sub("", nfc(q.name))) == name]
        if hit:
            made[p] = hit[0]; return hit[0]
        used = [int(m.group(1)) for q in [*entries(parent), *(v for v in made.values() if v.parent == parent)] for m in [NUM2.match(nfc(q.name))] if m and int(m.group(1)) < 90]
        name = f"{max(used or [0]) + 1:02d} {name}"
    made[p] = parent / name
    return made[p]


def build(plan, c):
    users = Users(c)
    rows, skipped, by, made = read_plan(plan), [], collections.defaultdict(dict), {}
    for st, src, dst, theme, ver, date, _ in rows:
        p = full(src)
        if not os.path.lexists(p):
            skipped.append((src, "原来的位置上已经没有了")); continue
        if st in ("待定", "不动"):
            skipped.append((src, "还没定去处" if st == "待定" else "按计划不动")); continue
        d = numbered_dir(dst, c, made) if dst else p.parent
        if not dst and p.parent in [full(x) for x in c["desk"]] + [c["_root"]]:
            skipped.append((src, "没写放到哪里")); continue
        by[d][p] = (st, clean(theme), ver.lstrip("vV") if ver else None, date or None, bool(dst) and d != p.parent)
    moves = []
    for d, want in by.items():
        items = members(d, c) if d.is_dir() else []
        have = {i.path for i in items}
        items += [Item(p) for p in want if p not in have]
        for i in items:
            if i.path in want:
                st, theme, ver, date, inc = want[i.path]
                i.status, i.incoming = st, inc
                if theme:
                    i.theme = i.said = theme
                i.ver, i.date = ver, date
                if inc:
                    i.num = None
        for _ in range(6):
            plan_ = [(i, q, w) for i, q, w in layout(d, items, c, set(want)) if q != i.path]
            bad = [(i, w) for i, q, _ in plan_ for w in [users.why(i, is_shelf(d, c) or i.incoming, q)] if w]
            if not bad:
                break
            skipped += [(short(i.path), i.locked) for i in lock(items, bad)]
        moves += plan_
    ok, dests = [], set()
    for i, q, w in moves:
        same = os.path.lexists(q) and os.path.samefile(q, i.path)
        if len(q.name.encode()) > 250:
            skipped.append((short(i.path), "新名字太长")); continue
        k = nfc(str(q)).casefold()
        if (os.path.lexists(q) and not same) or k in dests or any(nfc(x.name).casefold() == q.name.casefold() and x != i.path for x in entries(q.parent)):
            skipped.append((short(i.path), f"「{q.name}」已经有了")); continue
        if str(q).startswith(str(i.path) + os.sep):
            skipped.append((short(i.path), "目标在它自己里面")); continue
        dests.add(k); ok.append((i, q, w))
    # 先跨文件夹搬，再从最里层往外改名，路径不会中途失效
    ok.sort(key=lambda m: (not m[0].incoming, -len(m[0].path.parts)))
    return ok, skipped


def remap(p, moves):
    p = str(p)
    for s, d in moves:
        if p == s or p.startswith(s + os.sep):
            p = d + p[len(s):]
    return p


LINK = re.compile(r"""(\]\(<)([^>\n]+)(>\))|(\]\()([^)<>\s][^)\n]*)(\))|((?:src|href|poster)=["'])([^"'\n]+)(["'])|(url\(["']?)([^"')\n]+)(["']?\))""", re.I)
TICK = re.compile(r"(`)([^`\n]{2,300})(`)")
GUIDE = {"agents.md", "claude.md", "progress.md", "readme.md", "handoff.md", "_index.md", "context.md", "维护说明.md"}


def docs_near(moves, c):
    """可能写着这些路径的说明文件和网页。"""
    out, roots, u = set(), set(), Users.project
    for s, _ in moves:
        p, holder = Path(s), type("h", (), {"c": c})
        r = u(holder, p) or (p if p.is_dir() else None)
        if r:
            roots.add(r)
        roots.add(p.parent) if c["_root"] in p.parents and p.parent != c["_root"] else None
    tops = [r for r in roots if not any(o != r and o in r.parents for o in roots)]
    for r in tops:
        for dp, dns, fns in os.walk(r):
            git = ".git" in dns
            dns[:] = [x for x in dns if x not in SKIP_WALK and not x.startswith(".")]
            for f in fns:
                if f.lower().endswith((".md", ".html", ".htm", ".css")) and (not git or f.lower() in GUIDE):
                    out.add(os.path.join(dp, f))
    for dp, dns, fns in os.walk(c["_root"]):
        depth = len(Path(dp).relative_to(c["_root"]).parts)
        dns[:] = [x for x in dns if not x.startswith((".", "_")) and x not in SKIP_WALK and nfc(os.path.join(dp, x)) not in c["_off"]] if depth < 4 else []
        out |= {os.path.join(dp, f) for f in fns if f.lower() in GUIDE}
    for g in c["guides"]:
        out |= set(glob.glob(str(full(g))))
    return sorted(p for p in out if os.path.isfile(p) and not os.path.islink(p) and os.path.getsize(p) < 12_000_000)


def code_files(c):
    """文稿里所有脚本和设置。里面写着的完整路径要跟着搬动改。"""
    out = []
    for dp, dns, fns in os.walk(c["_root"]):
        dns[:] = [x for x in dns if x not in SKIP_WALK and nfc(os.path.join(dp, x)) not in c["_off"]]
        out += [os.path.join(dp, f) for f in fns if os.path.splitext(f)[1].lower() in CODE_EXT - {".jsonl", ".css"}]
    return [p for p in out if not os.path.islink(p) and os.path.getsize(p) < 400_000]


def spelled(moves, c):
    """每条搬动在文字里可能的写法：完整路径、~ 开头、从文稿根目录写起。"""
    root, home, out = str(c["_root"]) + "/", str(HOME), []
    for s, _ in moves:
        d = remap(s, moves)
        if s.startswith(root) and d.startswith(root) and "/" in s[len(root):]:
            out.append((s[len(root):], d[len(root):]))
        else:
            out += [(s, d), ("~" + s[len(home):], "~" + d[len(home):])]
    return sorted(out, key=lambda x: -len(x[0]))


def respell(text, pairs):
    for x, y in pairs:
        if x in text:
            text = re.sub(r"(?<![^\s/\"'`(<|：:，,=])" + re.escape(x) + r"(?=$|[/\"'`\\\s,;:)\]}<>|*，。；、）」])", lambda _: y, text)
    return text


def links(text, md):
    for m in LINK.finditer(text):
        g = [x for x in m.groups() if x is not None]
        yield m.start() + len(g[0]), g[1], False
    if md:
        for m in TICK.finditer(text):
            yield m.start() + 1, m.group(2), True


def resolve(raw, base, c):
    """把链接还原成磁盘上的真实路径。返回 (路径, 写法)。"""
    t = html.unescape(raw).strip()
    if re.match(r"^(?!file:)[a-zA-Z][a-zA-Z0-9+.-]*:", t) or t.startswith(("#", "//")) or "\0" in t:
        return None
    t, frag = (t.split("#", 1) + [""])[:2] if not os.path.exists(os.path.join(base, t)) else (t, "")
    t = t.split("?", 1)[0] if "?" in t else t
    enc = "%" in t
    t = urllib.parse.unquote(t) if enc else t
    if t.startswith("file://"):
        cand, style = [t[7:]], "file"
    elif t.startswith("~/"):
        cand, style = [str(full(t))], "home"
    elif t.startswith("/"):
        cand, style = [t], "abs"
    else:
        cand, style = [os.path.join(base, t), os.path.join(c["_root"], t)], "rel"
    for n, p in enumerate(cand):
        try:
            if t and os.path.exists(p):
                return os.path.normpath(p), ("root" if n else style), enc, frag, t.endswith("/")
        except (OSError, ValueError):
            return None
    return None


CODE = ()


def gather(files, c, pairs):
    found = {}
    heads = {x.split("/")[0] for x, _ in pairs if not x.startswith(("/", "~"))} | {"Desktop", "Downloads"}
    for f in code_files(c):
        try:
            text = open(f, encoding="utf-8", newline="").read()
        except (OSError, UnicodeDecodeError):
            continue
        if any(h in text for h in heads) and respell(text, pairs) != text:
            found[f] = (text, CODE)
    for f in files:
        try:
            text = open(f, encoding="utf-8", newline="").read()
        except (OSError, UnicodeDecodeError):
            continue
        hits = [(pos, raw, tick, r) for pos, raw, tick in links(text, f.lower().endswith(".md")) for r in [resolve(raw, os.path.dirname(f), c)] if r]
        found[f] = (text, hits)
    return found


def rewrite(found, moves, c, rec):
    """路径变了的地方跟着改；改前留底。"""
    edits, broken, pairs = [], [], spelled(moves, c)
    root, home = str(c["_root"]), str(HOME)
    guides = {os.path.realpath(p) for g in c["guides"] for p in glob.glob(str(full(g)))}
    for f, (text, hits) in found.items():
        now, new = remap(f, moves), text
        for pos, raw, tick, (t, style, enc, frag, slash) in sorted(hits, reverse=True, key=lambda h: h[0]):
            to = remap(t, moves)
            if style == "rel":
                a, b = os.path.relpath(t, os.path.dirname(f)), os.path.relpath(to, os.path.dirname(now))
            else:
                cut = {"root": root + "/", "home": home + "/", "file": "", "abs": ""}[style]
                a, b = t[len(cut):], to[len(cut):] if to.startswith(cut) else to
            if a == b:
                continue
            b = {"home": "~/", "file": "file://"}.get(style, "") + (urllib.parse.quote(b) if enc else b) + ("/" if slash else "") + ("#" + frag if frag else "")
            if "&amp;" in raw:
                b = b.replace("&", "&amp;")
            new = new[:pos] + b + new[pos + len(raw):]
        if hits is CODE or f.lower().endswith(".md") or os.path.realpath(f) in guides:
            new = respell(new, pairs)
        if new != text:
            st = os.stat(now)
            keep = rec / "改前" / f"{len(edits):04d}{Path(f).suffix}"
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_bytes(open(now, "rb").read())
            with open(now, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
            os.utime(now, ns=(st.st_atime_ns, st.st_mtime_ns))
            edits.append({"file": now, "before": keep.name, "after": sha(now)})
        for pos, raw, tick, (t, *_r) in hits:
            if not os.path.exists(remap(t, moves)):
                broken.append(f"{short(now)}: {raw}")
    return edits, broken


def index(c):
    f = c["_root"] / "_index.md"
    if not f.is_file():
        return
    rows = []
    for z in entries(c["_root"]):
        if not z.is_dir() or not NUM2.match(nfc(z.name)) or ARCH_RX.match(nfc(z.name)):
            continue
        for g in (x for x in entries(z) if x.is_dir() and NUM2.match(nfc(x.name))):
            for p in (x for x in entries(g) if (x / "AGENTS.md").is_file()):
                m = re.search(r"^status:\s*(.+)$", (p / "AGENTS.md").read_text(encoding="utf-8", errors="replace"), re.M)
                rows.append(f"| {nfc(z.name)} | {nfc(g.name)} | {nfc(p.name)} | {m.group(1).strip() if m else ''} |")
    f.write_text("# 现在在做什么\n\n保洁时自动生成于 " + today().isoformat() + "，不要手改。\n\n| 区 | 组 | 项目 | 状态 |\n|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")


def execute(moves, c, plan_text=""):
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H%M%S")
    rec, n = c["_log"] / stamp, 1
    while rec.exists():
        n += 1
        rec = c["_log"] / f"{stamp}-{n}"
    rec.mkdir(parents=True)
    pairs = [(str(i.path), str(q)) for i, q, _ in moves]
    found = gather(docs_near(pairs, c), c, spelled(pairs, c))
    live = soft_links(c)
    done, dirs, failed = [], [], []
    log = rec / "记录.json"
    save = lambda **k: log.write_text(json.dumps({"time": stamp, "moves": done, "dirs": dirs, **k}, ensure_ascii=False, indent=1), encoding="utf-8")
    (rec / "计划.tsv").write_text(plan_text, encoding="utf-8")
    for i, q, _ in moves:
        try:
            new = [p for p in [q.parent, *q.parent.parents] if not p.exists()]
            q.parent.mkdir(parents=True, exist_ok=True)
            dirs += [str(p) for p in new]
            if os.path.lexists(q) and not os.path.samefile(q, i.path):
                raise OSError("目标已经有了")
            ino = i.path.lstat().st_ino
            if i.path.stat().st_dev != q.parent.stat().st_dev:
                raise OSError("不在同一块磁盘")
            os.rename(i.path, q)
            if q.lstat().st_ino != ino:
                raise OSError("搬完核对不上")
            done.append([str(i.path), str(q)]); save(edits=[])
        except OSError as e:
            failed.append((short(i.path), str(e)))
    edits, broken = rewrite(found, done, c, rec)
    broken += [f"{short(n)}: {os.readlink(n)}（软链）" for n in (remap(l, done) for l in live) if not os.path.exists(n)]
    save(edits=edits)
    follow_conf(c, done)
    index(c)
    return rec, done, edits, broken, failed


def follow_conf(c, moves):
    """设置里写的路径跟着搬动走，保护名单才不会失效。"""
    if CONF.is_file():
        new = {k: [short(remap(full(p), moves)) for p in v] if isinstance(v, list) else short(remap(full(v), moves)) if isinstance(v, str) else v
               for k, v in json.loads(CONF.read_text(encoding="utf-8")).items()}
        update_conf(**new)


def update_conf(**k):
    cur = json.loads(CONF.read_text(encoding="utf-8")) if CONF.is_file() else {}
    cur.update(k)
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_apply(a, c):
    moves, skipped = build(a.plan, c)
    if not a.go:
        by, out = collections.defaultdict(list), []
        for i, q, w in moves:
            by[short(i.path.parent)].append((i, q, w))
        for d in sorted(by):
            out.append(d)
            for i, q, w in sorted(by[d], key=lambda m: m[1].name):
                where = "" if q.parent == i.path.parent else (f"{q.parent.name}/" if q.parent.parent == i.path.parent else short(q.parent) + "/")
                out.append(f"  {i.name}  →  {where}{q.name}" + (f"（{w}）" if w else ""))
        if len(out) > 160:
            f = Path(a.plan).with_name("预览.txt")
            f.write_text("\n".join(out) + "\n", encoding="utf-8")
            out = out[:60] + [f"……共 {len(out)} 行，全文在 {f}"]
        print("\n".join(out))
    for s, w in skipped:
        print(f"跳过 {s}（{w}）")
    print(f"搬动或改名 {len(moves)}，跳过 {len(skipped)}")
    if not a.go:
        print("这是预览，没有动文件。加 --go 执行。"); return
    if not moves:
        return
    rec, done, edits, broken, failed = execute(moves, c, open(a.plan, encoding="utf-8").read())
    for s, w in failed:
        print(f"没搬成 {s}（{w}）")
    for b in broken:
        print(f"断链 {b}")
    print(f"完成 {len(done)}，没搬成 {len(failed)}，跟着改了路径的文件 {len(edits)}，断链 {len(broken)}\n记录: {rec}")
    sys.exit(1 if failed or broken else 0)


def records(c):
    return [r.parent for r in sorted(c["_log"].glob("20*/记录.json"))]


def cmd_undo(a, c):
    live = [r for r in records(c) if not (r / "已撤销").exists()]
    rec = Path(a.record) if a.record else (live[-1] if live else None)
    if not rec or not (rec / "记录.json").is_file():
        sys.exit("没有可以撤销的记录")
    later = [r.name for r in live if r.name > rec.name]
    if later:
        sys.exit("这之后还有 " + "、".join(later) + "，先撤销它们")
    j, bad = json.loads((rec / "记录.json").read_text(encoding="utf-8")), 0
    for e in reversed(j["edits"]):
        if os.path.isfile(e["file"]) and sha(e["file"]) == e["after"]:
            st = os.stat(e["file"])
            Path(e["file"]).write_bytes((rec / "改前" / e["before"]).read_bytes())
            os.utime(e["file"], ns=(st.st_atime_ns, st.st_mtime_ns))
        else:
            bad += 1; print(f"后来又改过，路径没有改回去: {short(e['file'])}")
    n = 0
    for s, d in reversed(j["moves"]):
        if os.path.lexists(d) and (not os.path.lexists(s) or os.path.samefile(s, d)):
            os.makedirs(os.path.dirname(s), exist_ok=True); os.rename(d, s); n += 1
        else:
            bad += 1; print(f"没还原: {short(s)}")
    for d in sorted(j["dirs"], key=len, reverse=True):
        try:
            os.rmdir(d)
        except OSError:
            pass
    follow_conf(c, [(d, s) for s, d in reversed(j["moves"])])
    (rec / "已撤销").write_text(dt.datetime.now().isoformat(), encoding="utf-8")
    index(c)
    print(f"还原 {n}，有问题 {bad}")
    sys.exit(1 if bad else 0)


def cmd_check(a, c):
    change, held, desk = survey(c, targets(a.path, c))
    arch = sum("归档/" in r[6] for r in change)
    print(f"散件 {len(desk)}，没编号或没版本号 {len(change) - arch}，该归档 {arch}，不能动 {len(held)}")
    for r in (desk + change)[:20]:
        print(f"  {r[1]}  {r[6]}")
    sys.exit(1 if desk or change else 0)


def cmd_find(a, c):
    recs = [json.loads((r / "记录.json").read_text(encoding="utf-8"))["moves"] for r in records(c) if not (r / "已撤销").exists()]
    seen, kw = {}, nfc(a.word).casefold()
    for n, mv in enumerate(recs):
        for s, d in mv:
            if kw in nfc(os.path.basename(s)).casefold() or kw in nfc(os.path.basename(d)).casefold():
                p = remap(s, mv)
                for later in recs[n + 1:]:
                    p = remap(p, later)
                seen[p] = s
    for p, s in seen.items():
        print(f"{nfc(os.path.basename(s))}\n  → {short(p)}" + ("" if os.path.lexists(p) else "（后来又被移走了）"))
    if not seen:
        print("搬动记录里没有这个名字")


def cmd_new(a, c):
    d = full(a.folder)
    d.mkdir(parents=True, exist_ok=True)
    ext = "." + a.ext.lstrip(".") if a.ext else ""
    items, old = members(d, c), []
    arch, k = archive_of(d), clean(a.theme).casefold()
    past = [Item(p) for p in entries(arch)] if arch.is_dir() else []
    mine = [i for i in items if i.theme.casefold() == k]
    num = next((i.num for i in mine + past if i.theme.casefold() == k and i.num), None)
    if num is None:
        num = max([i.num for i in items + past if i.num and (i.num < 90 or i.num > 99)] or [0]) + 1
        num = 100 if num == 90 else num
    vs = [vt(i.ver) for i in mine + past if i.theme.casefold() == k and i.ver and i.ver != "-"]
    ver = max(vs)[0] + 1 if vs else len({i.stem for i in mine}) + 1
    if a.go and mine:
        users = Users(c)
        mv = [m for m in layout(d, items, c, {i.path for i in mine}) if m[0] in mine and not users.why(m[0], True)]
        mv = [(i, arch / q.name, w) for i, q, w in mv if not os.path.lexists(arch / q.name)]
        if mv:
            _, done, *_ = execute(mv, c)
            for s, t in done:
                print(f"旧版收好了: {short(t)}", file=sys.stderr)
    print(d / (" ".join((f"{num:02d}", clean(a.theme), f"v{ver}", today().isoformat())) + ext))


def cmd_keep(a, c):
    p = full(a.item)
    if not os.path.lexists(p):
        sys.exit(f"没有这个文件: {a.item}")
    update_conf(keep=sorted(set(c["keep"]) | {short(p)}))
    print(f"以后一直留在外面: {short(p)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan"); p.add_argument("path", nargs="*"); p.add_argument("--out"); p.set_defaults(fn=cmd_scan)
    p = sub.add_parser("apply"); p.add_argument("plan"); p.add_argument("--go", action="store_true"); p.set_defaults(fn=cmd_apply)
    p = sub.add_parser("undo"); p.add_argument("record", nargs="?"); p.set_defaults(fn=cmd_undo)
    p = sub.add_parser("check"); p.add_argument("path", nargs="*"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("find"); p.add_argument("word"); p.set_defaults(fn=cmd_find)
    p = sub.add_parser("new"); p.add_argument("folder"); p.add_argument("theme"); p.add_argument("--ext", default=""); p.add_argument("--go", action="store_true"); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("keep"); p.add_argument("item"); p.set_defaults(fn=cmd_keep)
    a = ap.parse_args()
    a.fn(a, config())


if __name__ == "__main__":
    main()
