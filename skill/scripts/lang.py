"""语言：硬盘上的文件夹名、整理记录的文件名、斜杠指令。内置一种新语言只改这个文件，再加一份 README。"""
import os, re, subprocess, sys

FIELDS = ("inbox", "review", "archive", "area", "installers", "log", "reports", "screenshots", "prototypes", "duplicate")
NAMES = {code: dict(zip(FIELDS, row)) for code, row in {
    "en": ("00 Inbox", "To review", "99 Archive", "90 Archive", "Installers", "_Tidy log/baojie",
           "Reports", "_Screenshots", "Prototypes", "duplicate"),
    "zh-Hans": ("00 收件箱", "待确认", "99 归档", "90 归档", "安装包", "_整理记录/保洁",
                "报告", "_截图", "原型", "重复"),
    "zh-Hant": ("00 收件匣", "待確認", "99 歸檔", "90 歸檔", "安裝檔", "_整理紀錄/保潔",
                "報告", "_截圖", "原型", "重複"),
    "ja": ("00 受信箱", "要確認", "99 アーカイブ", "90 アーカイブ", "インストーラー", "_整理記録/baojie",
           "レポート", "_スクリーンショット", "プロトタイプ", "重複"),
    "ko": ("00 받은함", "확인 필요", "99 보관", "90 보관", "설치 파일", "_정리 기록/baojie",
           "보고서", "_스크린샷", "프로토타입", "중복"),
    "fr": ("00 Boîte de réception", "À vérifier", "99 Archives", "90 Archives", "Installateurs", "_Journal de rangement/baojie",
           "Rapports", "_Captures", "Prototypes", "doublon"),
    "de": ("00 Eingang", "Zu prüfen", "99 Archiv", "90 Archiv", "Installationsprogramme", "_Aufräumprotokoll/baojie",
           "Berichte", "_Bildschirmfotos", "Prototypen", "Duplikat"),
    "es": ("00 Bandeja de entrada", "Por revisar", "99 Archivo", "90 Archivo", "Instaladores", "_Registro de orden/baojie",
           "Informes", "_Capturas", "Prototipos", "duplicado"),
}.items()}

# 各种语言的归档夹都认：换了语言，以前建的照样算归档
ARCHIVE_WORDS = "归档|旧版|旧版本|作废|作废版|歸檔|舊版|封存|アーカイブ|보관|아카이브|archived?|archives|archiv|archivo|archivio|arquivo|old"

RECORDS = {  # 整理记录里的文件名
    "zh-Hans": {"plan": "计划.tsv", "preview": "预览.txt", "record": "记录.json", "before": "改前", "undone": "已撤销"},
    "zh-Hant": {"plan": "計畫.tsv", "preview": "預覽.txt", "record": "紀錄.json", "before": "改前", "undone": "已撤銷"},
    "en": {"plan": "plan.tsv", "preview": "preview.txt", "record": "record.json", "before": "before", "undone": "undone"},
}

COMMANDS = {  # 斜杠指令：名字、菜单里的说明、发给 agent 的话
    "en": ("baojie", "Tidy my files: /baojie for everything, or /baojie downloads, preview, undo, find <name>", "Tidy my files with the baojie skill $ARGUMENTS"),
    "zh-Hans": ("保洁", "保洁：/保洁 全部整理，也可以 /保洁 下载、看看、撤销、找 文件名", "用 baojie 技能做保洁 $ARGUMENTS"),
    "zh-Hant": ("保潔", "保潔：/保潔 全部整理，也可以 /保潔 下載、看看、復原、找 檔名", "用 baojie 技能做保潔 $ARGUMENTS"),
    "ja": ("baojie", "ファイル整理：/baojie ですべて、/baojie ダウンロード・確認・元に戻す・検索 <名前>", "baojie スキルでファイルを整理して $ARGUMENTS"),
    "ko": ("baojie", "파일 정리: /baojie 전체, 또는 /baojie 다운로드, 미리보기, 되돌리기, 찾기 <이름>", "baojie 스킬로 파일을 정리해 줘 $ARGUMENTS"),
    "fr": ("baojie", "Ranger mes fichiers : /baojie pour tout, ou /baojie téléchargements, aperçu, annuler, chercher <nom>", "Range mes fichiers avec le skill baojie $ARGUMENTS"),
    "de": ("baojie", "Dateien aufräumen: /baojie für alles, oder /baojie Downloads, Vorschau, rückgängig, suchen <Name>", "Räume meine Dateien mit dem Skill baojie auf $ARGUMENTS"),
    "es": ("baojie", "Ordenar mis archivos: /baojie para todo, o /baojie descargas, vista previa, deshacer, buscar <nombre>", "Ordena mis archivos con la skill baojie $ARGUMENTS"),
}


def code(tag):
    """'zh_CN.UTF-8'、'zh-Hant-TW'、'ja-JP' → 'zh-Hans'、'zh-Hant'、'ja'；认不出返回 None。"""
    t = str(tag or "").split(".")[0].split("@")[0].replace("_", "-").strip().lower()
    parts = t.split("-")
    if parts[0] == "zh":
        return "zh-Hant" if "hant" in parts or ("hans" not in parts and {"tw", "hk", "mo"} & set(parts)) else "zh-Hans"
    return parts[0] if re.match(r"^[a-z]{2,3}$", parts[0]) else None


def system():
    """电脑现在的语言：macOS 看系统偏好，别处看环境变量。"""
    if sys.platform == "darwin":
        r = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True)
        m = re.search(r'\(\s*"?([A-Za-z][A-Za-z0-9_\-]*)', r.stdout)
        if m and code(m.group(1)):
            return code(m.group(1))
    for k in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if code(os.environ.get(k)):
            return code(os.environ[k])
    return "en"


def command(c):
    """斜杠指令文件的 (名字, 内容)。"""
    name, description, prompt = COMMANDS.get(c, COMMANDS["en"])
    return name, f"---\ndescription: {description if ': ' not in description else chr(34) + description + chr(34)}\n---\n{prompt}\n"
