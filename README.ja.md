# Baojie（保洁）：AI エージェント用のファイル整理 skill

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · 日本語 · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md)

Claude Code や OpenCode で `/baojie` と入力するか、「ファイルを整理して」と頼むと、デスクトップ、ダウンロード、書類フォルダの中身が所定の場所に移り、番号と版が付き、古いものはアーカイブされます。

整理前：

```
2026-12-16 操作ガイド.pdf
2026-12-17 操作ガイド.pdf
2026-12-22 操作ガイド.pdf
2026-11-25 旧調査.html
```

整理後：

```
02 操作ガイド v3 2026-12-22.pdf
99 アーカイブ/
  01 旧調査 v1 2026-11-25.html
  02 操作ガイド v1 2026-12-16.pdf
  02 操作ガイド v2 2026-12-17.pdf
```

判断はモデルが行います。それが何か、どこに置くか、同じものの新しい版かどうかです。番号付け、版管理、アーカイブ、移動、取り消しはスクリプトが行うため、結果は毎回そろいます。削除や上書きはせず、実行ごとにまとめて元に戻せます。プログラムが使っているパスは動かさず、ファイルを移すとメモや Web ページのリンクも書き換えます。

インストール（macOS。標準の Python 3 だけで動きます）：

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

エージェントはあなたが話しかけた言語で返事をします。フォルダ名は指定した言語、指定がなければシステムの言語になり、その後は変わりません。English、简体中文、繁體中文、日本語、한국어、Français、Deutsch、Español を内蔵しています。インストール時に指定するには `./install.sh ja` を実行します。そのほかの言語は設定でフォルダ名を指定できます。

設定は `~/.config/baojie/config.json` に書きます。例は `config.example.json` です。初回は言語を確認し、プレビューを見せてから移動します。テスト：`python3 tests/test_baojie.py`。
