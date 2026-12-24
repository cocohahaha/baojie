# Baojie (保洁) : ranger ses fichiers avec un agent IA

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · Français · [Deutsch](README.de.md) · [Español](README.es.md)

Un skill qui met votre ordinateur en ordre. Tapez `/baojie` dans Claude Code ou OpenCode, ou dites simplement « range mes fichiers » : ce qui traîne sur le Bureau, dans Téléchargements et Documents est classé, numéroté et versionné, et les anciennes versions sont archivées.

Avant:

```
2026-12-16 mode d'emploi.pdf
2026-12-17 mode d'emploi.pdf
2026-12-22 mode d'emploi.pdf
2026-11-25 ancienne étude.html
```

Après:

```
02 mode d'emploi v3 2026-12-22.pdf
99 Archives/
  01 ancienne étude v1 2026-11-25.html
  02 mode d'emploi v1 2026-12-16.pdf
  02 mode d'emploi v2 2026-12-17.pdf
```

Le modèle juge : ce qu'est chaque élément, où il va, si deux fichiers sont des versions d'un même document. Le script numérote, versionne, archive, déplace et annule, d'où des résultats constants. Il ne supprime ni n'écrase rien, chaque passage peut être annulé en bloc, les chemins utilisés par des programmes ne bougent pas, et les liens dans les notes et pages web suivent les fichiers déplacés.

Installation (macOS ; le Python 3 du système suffit) :

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

L'agent répond dans la langue où vous lui écrivez. Les noms de dossiers suivent votre choix, à défaut la langue du système, puis ne changent plus. Langues intégrées : English, 简体中文, 繁體中文, 日本語, 한국어, Français, Deutsch, Español. Pour choisir à l'installation : `./install.sh fr`. Pour les autres langues, indiquez vos noms de dossiers dans les réglages.

Les réglages sont dans `~/.config/baojie/config.json` ; voir `config.example.json`. Au premier passage sur un ordinateur, la langue est confirmée et un aperçu est montré avant tout déplacement. Tests : `python3 tests/test_baojie.py`.
