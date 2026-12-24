# Baojie (保洁): Dateien aufräumen mit einem KI-Agenten

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · Deutsch · [Español](README.es.md)

Ein Skill, der den Rechner aufräumt. Tippen Sie `/baojie` in Claude Code oder OpenCode, oder sagen Sie einfach „räum meine Dateien auf“: Loses von Schreibtisch, Downloads und Dokumenten wird einsortiert, nummeriert und versioniert, Altes wird archiviert.

Vorher:

```
2026-12-16 Anleitung.pdf
2026-12-17 Anleitung.pdf
2026-12-22 Anleitung.pdf
2026-11-25 alte Studie.html
```

Nachher:

```
02 Anleitung v3 2026-12-22.pdf
99 Archiv/
  01 alte Studie v1 2026-11-25.html
  02 Anleitung v1 2026-12-16.pdf
  02 Anleitung v2 2026-12-17.pdf
```

Das Modell urteilt: was etwas ist, wohin es gehört, ob zwei Dateien Fassungen desselben Dokuments sind. Das Skript nummeriert, versioniert, archiviert, verschiebt und macht rückgängig, deshalb sind die Ergebnisse gleichbleibend. Es löscht und überschreibt nichts, jeder Lauf lässt sich als Ganzes zurücknehmen, von Programmen genutzte Pfade bleiben unberührt, und Verweise in Notizen und Webseiten werden beim Verschieben angepasst.

Installation (macOS; das mitgelieferte Python 3 genügt):

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

Der Agent antwortet in der Sprache, in der Sie schreiben. Die Ordnernamen folgen Ihrer Wahl, sonst der Systemsprache, und bleiben danach gleich. Eingebaut: English, 简体中文, 繁體中文, 日本語, 한국어, Français, Deutsch, Español. Bei der Installation wählen: `./install.sh de`. Für andere Sprachen lassen sich eigene Ordnernamen in den Einstellungen festlegen.

Die Einstellungen stehen in `~/.config/baojie/config.json`; Beispiel in `config.example.json`. Beim ersten Lauf auf einem Rechner wird die Sprache bestätigt und eine Vorschau gezeigt, bevor etwas verschoben wird. Tests: `python3 tests/test_baojie.py`.
