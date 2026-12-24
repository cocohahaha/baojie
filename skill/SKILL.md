---
name: baojie
description: Housekeeping for a messy computer. Files loose items from Desktop, Downloads and Documents, numbers files and folders, marks versions v1/v2/v3, moves old versions and stale reports into an archive folder. Never deletes; every run can be undone. Use when the user types /baojie or /保洁, asks to tidy, clean up or organise files, asks where a file went, wants to undo the last tidy, or needs a filename for a new report. Also 保洁、整理文件、收拾一下、桌面好乱、下载清一下、整理檔案、ファイル整理、파일 정리、ranger mes fichiers、Dateien aufräumen、ordenar mis archivos.
---

# Baojie (保洁, housekeeping)

The user says it once and you do all of it: no rules to repeat and no questions along the way, except on the first run. You make the judgments; the script numbers, versions, archives, moves and undoes. **Never move files yourself with `mv`, and never invent file names.**

The script is `scripts/baojie.py` in this skill's folder (below: `baojie.py`). Run it with `python3`.

## Language

- Talk to the user in the language they are writing in, whatever language this file or the script's output is in.
- Folder names on disk use one saved language: what the user chose, otherwise what earlier runs on this computer used, otherwise the system language. `baojie.py lang` shows it and the folder names; `baojie.py lang ja` changes it. Built in: `en`, `zh-Hans`, `zh-Hant`, `ja`, `ko`, `fr`, `de`, `es`.
- For any other language, run `baojie.py lang <code>` and put translated folder names under `names` in the settings file (keys: `inbox`, `review`, `archive`, `area`, `installers`, `log`, `reports`, `screenshots`, `prototypes`, `duplicate`).
- The theme inside a file name stays in the language of the content.

Folder names below are written in English. On disk they are the ones `baojie.py lang` prints.

## First run on a computer

When `baojie.py lang` says the language comes from the system and is not saved yet:

1. Tell the user which language the folder names will use, and change it if they want another (usually the one they are writing to you in).
2. Ask which folders belong to apps or must stay as they are, and add them to `hands_off` in the settings file.
3. Scan and preview, say in a few sentences what would change, and execute only after they agree.

Later runs ask nothing.

## Rules

1. Files and folders are numbered, in subfolders too. A number stays with its item: all formats and versions of one thing share it, and it never changes.
2. A name reads `number theme vN date`, for example `03 user guide v3 2026-12-22.pdf`. Reports always carry version and date; single-copy items such as IDs or books carry only number and theme.
3. Only the latest version stays out. Older ones go to `99 Archive/` in the same folder.
4. Reports, screenshots and prototypes not changed or opened for 14 days go to `99 Archive/`. IDs, contracts, reference books and client material are never archived by age.
5. Nothing is deleted. Installers move to the installers folder in the archive area.
6. Names that programs rely on are left alone: code, script data, paths written in settings, symlink targets, conventional names such as `Reports/`, `_Screenshots/` and `AGENTS.md`, and apps' own folders. The script skips them.

## What they say, what you do

| The user says | Do |
|---|---|
| `/baojie`, "tidy up" | Everything, following the steps below |
| `/baojie downloads`, a project name | Only that place: pass the folder path to `scan` |
| "just look", preview | Scan and preview, say what would move, do not execute |
| undo | `baojie.py undo` |
| "where did X go" | `baojie.py find X`; if nothing, search Documents |
| "keep this one here" | `baojie.py keep <path>`, so it is never archived by age |

## Steps

1. **Scan.** `baojie.py scan` writes a plan (TSV), one item per line; the last column is what the script intends to do, and it prints where the plan is. Over 200 lines, work one area at a time.
2. **Judge.** Read the plan and edit it. Columns: status, path, move-to, theme, version, date, note. Status is `auto`, `archive`, `keep`, `skip` or `pending` (Chinese setups print 自动 归档 留着 不动 待定; both are accepted).
   - `pending` loose items: look inside first (open images, read page one of a PDF, list an archive). Fill move-to and theme and set `auto`. If `~/Documents/AGENTS.md` maps the folders, follow it; otherwise group by what the files are. For a folder that does not exist yet, write its name without a number and the script numbers it.
   - A theme must be readable at a glance. Replace `ScreenShot_2026…`, `report-183723` or `untitled` with what the thing is.
   - Same thing under different names: give them the same theme so they become v1, v2. Similar names for different things: make the themes differ. Weekly or monthly issues: version `-`.
   - Before archiving an older version of an ID, contract or financial file, open both and compare; if unsure, set `keep`.
   - If you cannot tell where something belongs, put it in `To review` inside the inbox folder.
3. **Preview.** `baojie.py apply <plan>`. Check names and destinations; edit and preview again if needed.
4. **Execute.** `baojie.py apply <plan> --go`. Notes and web pages that mention moved paths are updated with them.
5. **Check.** `baojie.py check`. Handle what is left before finishing. If broken links are not 0, `undo` first and find the cause.

## Reply

Three to five sentences in the user's language: how much was tidied and where it mostly went, what kinds of things were archived, whether anything waits for their decision, and that saying "undo" reverses it. No lists, logs or talk about the script. If some items have no number, say in one sentence that a program relies on their paths. If installers total over 1 GB, mention they can be cleared.

## Naming a new report

Any agent that finishes a report gets the name before saving, so near-identical names never sit side by side:

```bash
python3 ~/.claude/skills/baojie/scripts/baojie.py new "<project>/Reports" "theme" --ext html --go
```

It prints the full path. The same theme continues the version number and archives the older one. To keep editing an archived version, move it back out first.

## Settings

`~/.config/baojie/config.json`: language (`lang`), own folder names (`names`), days before archiving (`days`), folders never entered (`hands_off`), projects where only reports and screenshots are tidied (`shelves_only`), items that always stay out (`keep`). Each run's record and backups are in the log folder that `baojie.py lang` shows.
