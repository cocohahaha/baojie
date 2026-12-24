# Baojie (保洁): file housekeeping for AI agents

English · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md)

A skill that tidies your computer. Type `/baojie` in Claude Code or OpenCode, or just say "tidy up my files": loose items from Desktop, Downloads and Documents are filed, numbered and versioned, and old ones are archived.

Before:

```
2026-12-16 user guide.pdf
2026-12-17 user guide.pdf
2026-12-22 user guide.pdf
2026-11-25 old study.html
```

After:

```
02 user guide v3 2026-12-22.pdf
99 Archive/
  01 old study v1 2026-11-25.html
  02 user guide v1 2026-12-16.pdf
  02 user guide v2 2026-12-17.pdf
```

The model makes the judgments: what each thing is, where it belongs, whether two files are versions of one. The script does the numbering, versioning, archiving, moving and undoing, so results are consistent. It never deletes or overwrites, every run can be undone as a whole, paths that programs use are left alone, and links in notes and web pages are updated when files move.

Install (macOS; only the system Python 3 is needed):

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

The agent replies in the language you write in. Folder names follow your choice, or the system language if you make none, and stay the same afterwards. Built in: English, 简体中文, 繁體中文, 日本語, 한국어, Français, Deutsch, Español. To pick one at install time, run `./install.sh ja`. Other languages can set their own folder names in the settings.

Settings are in `~/.config/baojie/config.json`; see `config.example.json`. The first run on a computer asks you to confirm the language and shows a preview before moving anything. Tests: `python3 tests/test_baojie.py`.
