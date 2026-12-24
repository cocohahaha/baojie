"""在临时目录里造一台乱电脑，跑完整流程。用法: python3 tests/test_baojie.py"""
import datetime as dt, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "skill/scripts/baojie.py"
TODAY = "2026-12-23"
sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOL.parent))
import lang


class Case(unittest.TestCase):
    LANG = "zh-Hans"

    def setUp(s):
        s.tmp = tempfile.TemporaryDirectory()
        s.home = Path(os.path.realpath(s.tmp.name))
        s.doc = s.home / "Documents"
        for d in ("Desktop", "Downloads", "Documents/01 进行中/01 客户/01 甲项目/报告", "Documents/07 报告", "Documents/90 归档"):
            (s.home / d).mkdir(parents=True)
        s.rep = s.doc / "01 进行中/01 客户/01 甲项目/报告"

    def tearDown(s):
        s.tmp.cleanup()

    def put(s, p, text=None, day="2026-12-20"):
        p = p if isinstance(p, Path) else s.home / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text if text is not None else str(p), encoding="utf-8")
        t = dt.datetime.fromisoformat(day + "T12:00:00").timestamp()
        os.utime(p, (t, t))
        return p

    def run_(s, *a, code=0):
        env = {**os.environ, "BAOJIE_HOME": str(s.home), "BAOJIE_TODAY": TODAY, "BAOJIE_LANG": s.LANG, "PYTHONDONTWRITEBYTECODE": "1"}
        r = subprocess.run([sys.executable, str(TOOL), *map(str, a)], capture_output=True, text=True, env=env)
        if code is not None:
            s.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def plan(s, *path):
        s.run_("scan", *path)
        return s.doc / "_整理记录/保洁/计划.tsv"

    def tidy(s, *path):
        return s.run_("apply", s.plan(*path), "--go")

    def names(s, d):
        return sorted(p.name for p in d.iterdir() if not p.name.startswith("."))

    def snap(s):
        out = {}
        for p in s.home.rglob("*"):
            r = p.relative_to(s.home).as_posix()
            if "_整理记录" not in r and ".config" not in r:
                out[r] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir"
        return out

    def test_versions(s):
        for day in ("2026-12-16", "2026-12-17", "2026-12-22"):
            for e in ("pdf", "png"):
                s.put(s.rep / f"{day} 使用说明.{e}", day=day)
        s.put(s.rep / "2026-12-21 接入核对.md", day="2026-12-21")
        s.tidy()
        s.assertEqual(s.names(s.rep), ["01 使用说明 v3 2026-12-22.pdf", "01 使用说明 v3 2026-12-22.png", "02 接入核对 v1 2026-12-21.md", "99 归档"])
        s.assertEqual(s.names(s.rep / "99 归档"), [f"01 使用说明 v{v} {d}.{e}" for v, d in ((1, "2026-12-16"), (2, "2026-12-17")) for e in ("pdf", "png")])

    def test_next_version_continues(s):
        s.test_versions()
        s.put(s.rep / "使用说明.pdf", "new", "2026-12-23")
        s.tidy()
        s.assertIn("01 使用说明 v4 2026-12-23.pdf", s.names(s.rep))
        s.assertIn("01 使用说明 v3 2026-12-22.pdf", s.names(s.rep / "99 归档"))

    def test_old_report_archived_recent_stays(s):
        s.put(s.rep / "2026-12-01 旧调研.html", day="2026-12-01")
        s.put(s.rep / "2026-12-15 新调研.html", day="2026-12-15")
        s.put(s.doc / "07 报告/2026-11-25 某调研/某调研.html", day="2026-11-25")
        s.tidy()
        s.assertEqual(s.names(s.rep), ["02 新调研 v1 2026-12-15.html", "99 归档"])
        s.assertEqual(s.names(s.doc / "07 报告/99 归档"), ["01 某调研 v1 2026-11-25"])

    def test_old_name_but_recent_edit_stays(s):
        s.put(s.rep / "2026-11-08 需求文档.html", day="2026-12-22")
        s.tidy()
        s.assertEqual(s.names(s.rep), ["01 需求文档 v1 2026-11-08.html"])

    def test_keep(s):
        p = s.put(s.rep / "2026-11-01 常用手册.pdf", day="2026-11-01")
        s.run_("keep", p)
        s.tidy()
        s.assertEqual(s.names(s.rep), ["01 常用手册 v1 2026-11-01.pdf"])
        s.assertEqual(s.run_("check"), "散件 0，没编号或没版本号 0，该归档 0，不能动 0\n")

    def test_second_run_changes_nothing(s):
        s.test_versions()
        s.put(s.doc / "05 资料/01 证件/护照.pdf")
        s.put(s.doc / "05 资料/01 证件/01_已有编号.pdf")
        s.put(s.doc / "05 资料/书/一本书-终版.pdf")
        s.tidy()
        before = s.snap()
        s.assertIn("要改名 0，要归档 0", s.run_("scan"))
        s.tidy()
        s.assertEqual(before, s.snap())
        s.assertIn("05 资料/02 书/01 一本书-终版.pdf", "\n".join(before))

    def test_undo_restores_everything(s):
        s.put(s.rep / "2026-12-16 说明.html", '<a href="2026-12-22%20%E8%AF%B4%E6%98%8E.html">新</a><img src="图 1.png">', "2026-12-16")
        s.put(s.rep / "2026-12-22 说明.html", "x", "2026-12-22")
        s.put(s.rep / "图 1.png")
        s.put(s.rep.parent / "AGENTS.md", "看 [说明](报告/2026-12-22 说明.html)，或 `报告/2026-12-16 说明.html`，项目在 ~/Documents/01 进行中/01 客户/01 甲项目/报告")
        before = s.snap()
        s.tidy()
        s.assertNotEqual(before, s.snap())
        s.run_("undo")
        s.assertEqual(before, s.snap())

    def test_links_follow(s):
        s.put(s.rep / "2026-12-16 说明.html", '<a href="2026-12-22%20%E8%AF%B4%E6%98%8E.html#a">新</a>', "2026-12-16")
        s.put(s.rep / "2026-12-22 说明.html", '<img src="图.png">', "2026-12-22")
        s.put(s.rep / "图.png")
        card = s.put(s.rep.parent / "AGENTS.md", "[说明](<报告/2026-12-22 说明.html>)\n`报告/2026-12-16 说明.html`\n~/Documents/01 进行中/01 客户/01 甲项目/报告/2026-12-22 说明.html\n")
        out = s.tidy()
        s.assertIn("断链 0", out)
        card = s.doc / "01 进行中/01 客户/01 甲项目/AGENTS.md"
        t = card.read_text(encoding="utf-8")
        s.assertIn("](<报告/01 说明 v2 2026-12-22.html>)", t)
        s.assertIn("`报告/99 归档/01 说明 v1 2026-12-16.html`", t)
        s.assertIn("~/Documents/01 进行中/01 客户/01 甲项目/报告/01 说明 v2 2026-12-22.html", t)
        old = (card.parent / "报告/99 归档/01 说明 v1 2026-12-16.html").read_text(encoding="utf-8")
        s.assertIn("../01%20%E8%AF%B4%E6%98%8E%20v2%202026-12-22.html#a", old)

    def test_used_by_program_is_untouched(s):
        p = s.put(s.doc / "04 实验/01 工具/抓取器/数据表.xlsx")
        s.put(s.home / ".claude/settings.json", json.dumps({"cmd": f"python3 {s.doc}/04 实验/01 工具/抓取器/run"}, ensure_ascii=False))
        s.tidy()
        s.assertTrue((s.doc / "04 实验/01 工具/抓取器/01 数据表.xlsx").exists())
        s.assertFalse(p.exists())
        s.assertIn("程序配置里写着这个路径", s.plan().read_text(encoding="utf-8"))

    def test_code_untouched_but_its_reports_tidied(s):
        d = s.doc / "04 实验/01 工具/小程序"
        s.put(d / "package.json", "{}"); s.put(d / "说明 图.png"); s.put(d / "src/a.js"); s.put(d / "报告/2026-12-20 评审.md")
        s.tidy()
        n = s.doc / "04 实验/01 工具/01 小程序"
        s.assertEqual(s.names(n), ["package.json", "src", "报告", "说明 图.png"])
        s.assertEqual(s.names(n / "报告"), ["01 评审 v1 2026-12-20.md"])

    def test_script_mentions_name(s):
        d = s.doc / "01 进行中/01 客户/01 甲项目"
        s.put(d / "原始数据.xlsx"); s.put(d / "_work/build.py", 'open("../原始数据.xlsx")')
        s.tidy()
        s.assertIn("原始数据.xlsx", s.names(s.doc / "01 进行中/01 客户/01 甲项目"))

    def test_duplicates_and_browser_copies(s):
        d = s.doc / "05 资料/01 证件"
        s.put(d / "合同.pdf", "same"); s.put(d / "合同 (1).pdf", "same"); s.put(d / "方案.pdf", "a", "2026-12-01"); s.put(d / "方案 (1).pdf", "b", "2026-12-10")
        s.tidy()
        s.assertEqual(s.names(d), ["01 方案 v2.pdf", "02 合同.pdf", "99 归档"])
        s.assertEqual(s.names(d / "99 归档"), ["01 方案 v1.pdf", "02 合同 重复.pdf"])

    def test_periodic_not_versions(s):
        for day in ("2026-12-14", "2026-12-21"):
            s.put(s.rep / f"{day} 周报.html", day=day)
        s.tidy()
        s.assertEqual(s.names(s.rep), ["01 周报 2026-12-14.html", "02 周报 2026-12-21.html"])

    def test_product_version_inside_name(s):
        d = s.doc / "05 资料/01 产品"
        s.put(d / "产品-v7-关系图.html"); s.put(d / "样片_v7.1.mp4")
        s.tidy()
        s.assertEqual(s.names(d), ["01 产品-v7-关系图.html", "02 样片 v7.1.mp4"])

    def test_loose_needs_a_decision(s):
        s.put("Desktop/ScreenShot_1.png"); s.put("Downloads/合同(3).pdf"); s.put("Downloads/App.dmg"); s.put("Downloads/x.pdf.crdownload"); s.put("notes.txt")
        plan = s.plan()
        rows = [l.split("\t") for l in plan.read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
        s.assertEqual(sorted((r[0], Path(r[1]).name) for r in rows if "进行中" not in r[1]), [("待定", "ScreenShot_1.png"), ("待定", "notes.txt"), ("待定", "合同(3).pdf"), ("自动", "App.dmg")])
        s.run_("apply", plan, "--go")
        s.assertEqual(s.names(s.home / "Desktop"), ["ScreenShot_1.png"])
        s.assertTrue((s.doc / "90 归档/01 安装包/01 App.dmg").exists())
        out = [["自动", "~/Desktop/ScreenShot_1.png", "~/Documents/01 进行中/01 客户/01 甲项目/_截图/登录页", "登录页报错", "", "", ""],
               ["自动", "~/Downloads/合同(3).pdf", "~/Documents/05 资料/合同", "甲方合同", "", "", ""]]
        plan.write_text("\n".join("\t".join(r) for r in out), encoding="utf-8")
        s.run_("apply", plan, "--go")
        s.assertTrue((s.doc / "01 进行中/01 客户/01 甲项目/_截图/01 登录页/01 登录页报错.png").exists())
        s.assertEqual(s.names(s.home / "Downloads"), ["x.pdf.crdownload"])
        s.assertTrue(list(s.doc.glob("05 资料/01 合同/01 甲方合同.pdf")) or list(s.doc.glob("*/01 合同/01 甲方合同.pdf")))

    def test_model_merges_two_names(s):
        s.put(s.rep / "2026-12-14 扫码说明.pdf", day="2026-12-14"); s.put(s.rep / "2026-12-22 使用说明.pdf", day="2026-12-22")
        plan = s.plan()
        plan.write_text(plan.read_text(encoding="utf-8").replace("\t扫码说明\t", "\t使用说明\t"), encoding="utf-8")
        s.run_("apply", plan, "--go")
        rep = s.doc / "01 进行中/01 客户/01 甲项目/报告"
        s.assertEqual(s.names(rep), ["01 使用说明 v2 2026-12-22.pdf", "99 归档"])

    def test_preview_moves_nothing(s):
        s.put(s.rep / "2026-12-01 调研.html", day="2026-12-01")
        before = s.snap()
        s.assertIn("没有动文件", s.run_("apply", s.plan()))
        s.assertEqual(before, s.snap())

    def test_special_folders(s):
        s.put(s.doc / "应用数据/config.txt"); s.put(s.doc / "_私有/a.txt"); s.put(s.doc / "90 归档/老项目/a.pdf")
        for n in range(40):
            s.put(s.doc / f"05 资料/01 图/帧/f_{n}.png", str(n))
        s.put(s.home / ".config/baojie/config.json", json.dumps({"hands_off": ["~/Documents/应用数据"]}))
        s.tidy()
        s.assertTrue((s.doc / "应用数据/config.txt").exists() and (s.doc / "_私有/a.txt").exists() and (s.doc / "90 归档/老项目/a.pdf").exists())
        s.assertTrue((s.doc / "05 资料/01 图/01 帧/f_7.png").exists())

    def test_find_and_new(s):
        s.test_versions()
        s.assertIn("99 归档/01 使用说明 v1 2026-12-16.pdf", s.run_("find", "2026-12-16 使用"))
        p = s.run_("new", s.doc / "01 进行中/01 客户/01 甲项目/报告" if s.rep.exists() else s.rep, "使用说明", "--ext", "html", "--go").strip()
        s.assertTrue(p.endswith("/01 使用说明 v4 2026-12-23.html"), p)
        s.assertNotIn("01 使用说明 v3 2026-12-22.pdf", s.names(Path(p).parent))
        s.assertTrue(s.run_("new", Path(p).parent, "另一件事").strip().endswith("/03 另一件事 v1 2026-12-23"))

    def test_never_overwrites(s):
        a = s.put(s.rep / "2026-12-16 说明.html", "旧", "2026-12-16"); s.put(s.rep / "2026-12-22 说明.html", "新", "2026-12-22")
        s.put(s.rep / "99 归档/01 说明 v1 2026-12-16.html", "原来就在", "2026-12-16")
        n = sum(v != "dir" for v in s.snap().values())
        s.tidy()
        snap = s.snap()
        s.assertEqual(n, sum(v != "dir" for v in snap.values()))


    def test_tool_folders_and_screenshots(s):
        d = s.doc / "01 进行中/01 客户/01 甲项目"
        s.put(d / "logs/跑分 一.txt"); s.put(d / "品牌手册/Logo Guide.pdf"); s.put(d / "_截图/登录页/ScreenShot_1.png")
        s.tidy()
        s.assertTrue((d / "logs/跑分 一.txt").exists() and (d / "01 品牌手册/01 Logo Guide.pdf").exists())
        s.assertTrue((d / "_截图/01 登录页 v1 2026-12-23/ScreenShot_1.png").exists() or list(d.glob("_截图/01 登录页*/ScreenShot_1.png")))


    def test_names_from_a_real_mess(s):
        d = s.doc / "05 资料/01 杂"
        for n in ("sheet-1.png", "sheet-2.png", "01_清单.png", "02_清单.png", "SPEC.md", "index.html", "7月_v1_FINAL.pdf", "指引-Final.pdf", "指引-Final.md", "0. 账号.docx"):
            s.put(d / n)
        s.put(s.rep / "2026-12-20 会议技能审查.html"); s.put(s.rep.parent / "_截图/登录页/a.png")
        s.tidy()
        s.assertEqual(s.names(d), ["0. 账号.docx", "01_清单.png", "02_清单.png", "03 7月 v1.pdf", "04 指引-Final.md", "04 指引-Final.pdf", "SPEC.md", "index.html", "sheet-1.png", "sheet-2.png"])
        s.assertEqual(s.names(s.rep), ["01 会议技能审查 v1 2026-12-20.html"])
        s.assertRegex(s.names(s.rep.parent / "_截图")[0], r"^01 登录页 20\d\d-\d\d-\d\d$")
        s.assertIn("要改名 0，要归档 0", s.run_("scan"))

    def test_archived_folder_left_as_is(s):
        s.put(s.doc / "07 报告/2026-11-01 旧/正文.html", '<img src="../_assets/a.png"><img src="_截图/图 一.png">', "2026-11-01")
        s.put(s.doc / "07 报告/2026-11-01 旧/_截图/图 一.png", day="2026-11-01"); s.put(s.doc / "07 报告/_assets/a.png")
        s.assertIn("断链 0", s.tidy())
        n = s.doc / "07 报告/99 归档/01 旧 v1 2026-11-01"
        s.assertEqual(s.names(n), ["_截图", "正文.html"])
        s.assertIn('src="../../_assets/a.png"', (n / "正文.html").read_text(encoding="utf-8"))


    def test_protected_project_and_config_follow(s):
        s.put(s.doc / "01 进行中/01 客户/文案-copy/客户资料/甲.docx"); s.put(s.doc / "01 进行中/01 客户/文案-copy/报告/2026-12-20 评审.md")
        s.put(s.doc / "01 进行中/01 客户/乙/资料/x.docx"); k = s.put(s.doc / "01 进行中/01 客户/乙/报告/2026-10-01 手册.pdf", day="2026-10-01")
        conf = s.put(s.home / ".config/baojie/config.json", json.dumps({"shelves_only": ["~/Documents/01 进行中/01 客户/文案-copy"], "keep": ["~/Documents/01 进行中/01 客户/乙/报告/2026-10-01 手册.pdf"]}))
        s.tidy()
        s.assertEqual(s.names(s.doc / "01 进行中/01 客户/文案-copy"), ["客户资料", "报告"])
        s.assertEqual(s.names(s.doc / "01 进行中/01 客户/文案-copy/报告"), ["01 评审 v1 2026-12-20.md"])
        s.assertEqual(json.loads(conf.read_text())["keep"], ["~/Documents/01 进行中/01 客户/02 乙/报告/01 手册 v1 2026-10-01.pdf"])
        s.assertIn("要改名 0，要归档 0", s.run_("scan"))
        s.run_("undo")
        s.assertTrue(k.exists())
        s.assertEqual(json.loads(conf.read_text())["keep"], ["~/Documents/01 进行中/01 客户/乙/报告/2026-10-01 手册.pdf"])


    def test_old_folder_still_worked_on_stays(s):
        s.put(s.doc / "07 报告/2026-10-01 长线研究/正文.html", day="2026-10-01"); s.put(s.doc / "07 报告/2026-10-01 长线研究/_work/数据.csv", day="2026-12-20")
        s.tidy()
        s.assertEqual(s.names(s.doc / "07 报告"), ["01 长线研究 v1 2026-10-01"])

    def test_absolute_paths_in_scripts_follow(s):
        d = s.doc / "01 进行中/01 客户/乙项目"
        a = s.put(d / "_work/build.py", f'A = "{d}/资料"\nB = "~/Documents/01 进行中/01 客户/乙项目/资料"\nC = DOC / "01 进行中/01 客户/乙项目"\nD = "01 进行中/01 客户/乙项目二"\n')
        s.put(d / "资料/x.docx"); before = s.snap()
        s.tidy()
        n = s.doc / "01 进行中/01 客户/02 乙项目"
        t = (n / "_work/build.py").read_text(encoding="utf-8")
        s.assertIn(f'A = "{n}/资料"', t); s.assertIn('B = "~/Documents/01 进行中/01 客户/02 乙项目/资料"', t)
        s.assertIn('C = DOC / "01 进行中/01 客户/02 乙项目"', t); s.assertIn('D = "01 进行中/01 客户/乙项目二"', t)
        s.run_("undo"); s.assertEqual(before, s.snap())

    def test_pair_stays_together(s):
        d = s.doc / "01 进行中/01 客户/01 甲项目"
        s.put(d / "年框.html"); s.put(d / "年框.md"); s.put(d / "_work/build.py", 'open("年框.html", "w")')
        s.tidy()
        s.assertTrue((d / "年框.html").exists() and (d / "年框.md").exists())

    def empty(s):
        """去掉 setUp 里造的中文文件夹，只留空的文稿。"""
        shutil.rmtree(s.doc)
        s.doc.mkdir()

    def test_report_folder_of_another_language(s):
        s.LANG = "en"
        s.put(s.rep / "2026-12-01 旧调研.html", day="2026-12-01")
        s.run_("scan")
        s.run_("apply", s.doc / "_Tidy log/baojie/plan.tsv", "--go")
        s.assertEqual(s.names(s.rep), ["99 Archive"])

    def conf(s):
        return json.loads((s.home / ".config/baojie/config.json").read_text(encoding="utf-8"))

    def test_english(s):
        s.LANG = "en"; s.empty()
        rep = s.doc / "01 Work/01 Client/Reports"
        for day in ("2026-12-16", "2026-12-22"):
            s.put(rep / f"{day} user guide.pdf", day=day)
        s.put(rep / "2026-12-01 old study.html", day="2026-12-01")
        s.put("Desktop/notes.txt"); s.put("Downloads/App.dmg")
        before = s.snap()
        s.assertIn("to archive 2", s.run_("scan"))
        plan = s.doc / "_Tidy log/baojie/plan.tsv"
        text = plan.read_text(encoding="utf-8")
        s.assertIn("pending\t~/Desktop/notes.txt", text)
        s.assertNotRegex(text, "[\u4e00-\u9fff]")
        s.assertIn("broken links 0", s.run_("apply", plan, "--go"))
        done = rep
        s.assertEqual(s.names(done), ["02 user guide v2 2026-12-22.pdf", "99 Archive"])
        s.assertEqual(s.names(done / "99 Archive"), ["01 old study v1 2026-12-01.html", "02 user guide v1 2026-12-16.pdf"])
        s.assertTrue((s.doc / "90 Archive/01 Installers/01 App.dmg").exists())
        s.assertEqual(s.conf()["lang"], "en")
        s.assertIn("restored", s.run_("undo"))
        s.assertEqual({k for k in before if "Tidy log" not in k}, {k for k in s.snap() if "Tidy log" not in k})

    def test_saved_language_beats_system_and_names_stay(s):
        s.LANG = "ja"; s.empty()
        s.put(s.doc / "01 仕事/01 顧客/レポート/2026-12-01 調査.html", day="2026-12-01")
        s.tidy_in("_整理記録/baojie/plan.tsv")
        s.assertTrue((s.doc / "01 仕事/01 顧客/レポート/99 アーカイブ/01 調査 v1 2026-12-01.html").exists())
        s.LANG = ""
        s.assertIn("language ja (saved)", s.run_("lang"))

    def tidy_in(s, plan):
        s.run_("scan")
        return s.run_("apply", s.doc / plan, "--go")

    def test_switching_keeps_old_places_and_undo(s):
        s.put(s.rep / "2026-12-22 说明.html")
        before = s.snap()
        s.tidy()
        s.LANG = ""
        s.run_("lang", "en")
        c = s.conf()
        s.assertEqual((c["lang"], c["log"]), ("en", "~/Documents/_整理记录/保洁"))
        s.assertIn("to rename 0, to archive 0", s.run_("scan"))
        s.assertTrue((s.rep.parent / "报告").is_dir())
        s.run_("undo")
        s.assertEqual({k for k in before if "_整理记录" not in k}, {k for k in s.snap() if "_整理记录" not in k})

    def test_earlier_records_decide_language(s):
        s.put(s.rep / "2026-12-22 说明.html")
        s.tidy()
        (s.home / ".config/baojie/config.json").unlink()
        s.LANG = ""
        s.assertIn("zh-Hans（以前的整理记录，还没保存）", s.run_("lang"))

    def test_chinese_status_accepted_in_english(s):
        s.LANG = "en"; s.empty()
        s.put(s.doc / "01 Papers/IDs/passport.pdf")
        s.put("Desktop/scan.pdf")
        s.run_("scan")
        plan = s.doc / "_Tidy log/baojie/plan.tsv"
        plan.write_text("\t".join(["自动", "~/Desktop/scan.pdf", "~/Documents/01 Papers", "lease", "", "", ""]), encoding="utf-8")
        s.run_("apply", plan, "--go")
        s.assertTrue(list(s.doc.glob("01 Papers/*lease.pdf")))

    def test_own_names_for_other_language(s):
        s.LANG = ""; s.empty()
        s.put(s.home / ".config/baojie/config.json", json.dumps({"lang": "it", "names": {"archive": "99 Vecchio", "reports": "Relazioni"}}))
        rep = s.doc / "01 Lavoro/01 Cliente/Relazioni"
        s.put(rep / "2026-12-01 studio.html", day="2026-12-01")
        s.tidy_in("_Tidy log/baojie/plan.tsv")
        s.assertEqual(s.names(rep), ["99 Vecchio"])
        s.assertIn("to rename 0, to archive 0", s.run_("scan"))

    def test_language_tables(s):
        for tag, want in (("zh-Hans-CN", "zh-Hans"), ("zh_CN.UTF-8", "zh-Hans"), ("zh-TW", "zh-Hant"), ("zh-Hant-HK", "zh-Hant"),
                          ("zh-Hans-HK", "zh-Hans"), ("ja-JP", "ja"), ("en_US.UTF-8", "en"), ("C.UTF-8", None), ("", None)):
            s.assertEqual(lang.code(tag), want, tag)
        for code, n in lang.NAMES.items():
            s.assertEqual(set(n), set(lang.FIELDS), code)
            s.assertTrue(all(n.values()), code)
            s.assertRegex(n["archive"][3:], f"^(?i:{lang.ARCHIVE_WORDS})$", code)
            s.assertIn(code, lang.COMMANDS)

    def test_every_builtin_language_round_trip(s):
        for code, n in lang.NAMES.items():
            with s.subTest(code):
                s.tearDown(); s.setUp(); s.LANG = code; s.empty()
                rep = s.doc / "01 A/01 B" / n["reports"]
                s.put(rep / "2026-12-01 x.html", day="2026-12-01"); s.put(rep / "2026-12-22 y.html", day="2026-12-22")
                plan = n["log"] + "/" + lang.RECORDS.get(code, lang.RECORDS["en"])["plan"]
                s.tidy_in(plan)
                s.assertEqual(s.names(rep), sorted(["02 y v1 2026-12-22.html", n["archive"]]))
                before = s.snap()
                s.tidy_in(plan)
                s.assertEqual({k for k in before if n["log"] not in k}, {k for k in s.snap() if n["log"] not in k})


def parallel():
    from concurrent.futures import ThreadPoolExecutor
    names = unittest.TestLoader().getTestCaseNames(Case)
    one = lambda n: (n, subprocess.run([sys.executable, __file__, f"Case.{n}"], capture_output=True, text=True))
    with ThreadPoolExecutor(6) as ex:
        bad = [(n, r.stderr) for n, r in ex.map(one, names) if r.returncode]
    for n, e in bad:
        print(f"== {n}\n" + "\n".join(e.splitlines()[-22:]))
    print(f"{len(names)} 个测试，没过 {len(bad)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    unittest.main() if len(sys.argv) > 1 else parallel()
