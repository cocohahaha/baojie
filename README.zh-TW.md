# 保潔 baojie：給 AI agent 用的整理檔案 skill

[English](README.md) · [简体中文](README.zh-CN.md) · 繁體中文 · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md)

在 Claude Code 或 OpenCode 裡輸入 `/保潔`，或直接說「整理一下檔案」，桌面、下載和文件夾裡的東西就會歸位、編號、標版本，舊的收進歸檔。

整理前：

```
2026-12-16 使用說明.pdf
2026-12-17 使用說明.pdf
2026-12-22 使用說明.pdf
2026-11-25 舊調研.html
```

整理後：

```
02 使用說明 v3 2026-12-22.pdf
99 歸檔/
  01 舊調研 v1 2026-11-25.html
  02 使用說明 v1 2026-12-16.pdf
  02 使用說明 v2 2026-12-17.pdf
```

判斷由模型做：這是什麼、該放哪、是不是同一份東西的新版。編號、版本號、歸檔、搬移和復原由腳本做，所以每次結果一致。腳本不刪除、不覆蓋檔案，每次整理都能整批復原；程式正在用或設定裡寫著的路徑不動；檔案搬走後，說明檔和網頁裡的連結一起改。

安裝（macOS，只需要系統內建的 Python 3）：

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

你用什麼語言說話，agent 就用什麼語言回覆。資料夾名稱依你指定的語言，沒指定就依電腦的系統語言，定下後不再改變。內建 English、简体中文、繁體中文、日本語、한국어、Français、Deutsch、Español。安裝時想指定，執行 `./install.sh zh-Hant`。其他語言可以在設定裡寫自己的資料夾名稱。

設定在 `~/.config/baojie/config.json`，範例見 `config.example.json`。在一台電腦上第一次執行時，會先確認語言、給你看預覽，同意後才動檔案。測試：`python3 tests/test_baojie.py`。
