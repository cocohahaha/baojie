#!/bin/sh
# 装到本机各个 agent，并逐字节核对。只覆盖自己装过的。
# Installs into every agent on this machine and verifies the copies.
# Usage: ./install.sh [language, e.g. en ja zh-Hans]
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
[ $# -eq 0 ] || python3 skill/scripts/baojie.py lang "$1" >/dev/null
code=$(python3 skill/scripts/baojie.py lang --code)
case $code in
  zh-Hans) name=保洁 ;;
  zh-Hant) name=保潔 ;;
  *) name=baojie ;;
esac
say() { case $code in zh*) echo "$1" ;; *) echo "$2" ;; esac; }

fail=0
for d in .claude .config/opencode .codex .agents .hermes .gemini/config .cursor .codebuddy .openclaw; do
  [ -d "$HOME/$d" ] || continue
  t="$HOME/$d/skills/baojie"
  if [ -e "$t" ] && ! grep -q '^name: baojie$' "$t/SKILL.md" 2>/dev/null; then
    say "跳过 $t（同名但不是这里装的）" "skipped $t (same name, not installed by us)"; fail=1; continue
  fi
  mkdir -p "$t"
  rsync -a --delete --exclude .DS_Store --exclude __pycache__ skill/ "$t/"
  if diff -r -x .DS_Store -x __pycache__ skill "$t" >/dev/null; then say "装好 $t" "installed $t"
  else say "不一致 $t" "mismatch $t"; fail=1; fi
done

# Claude Code 里 skill 本身就是 /baojie，只有中文名才需要另写指令
dirs=.config/opencode/command
[ "$name" = baojie ] || dirs=".claude/commands $dirs"
for d in $dirs; do
  [ -d "$HOME/${d%/*}" ] || continue
  t="$HOME/$d/$name.md"
  if [ -e "$t" ] && ! grep -q baojie "$t"; then say "跳过 $t（同名但不是这里装的）" "skipped $t (same name, not installed by us)"; fail=1; continue; fi
  mkdir -p "$HOME/$d"
  python3 skill/scripts/baojie.py lang --command > "$t"
  say "装好 ~/$d/$name.md" "installed ~/$d/$name.md"
done
if [ ! -f "$HOME/.config/baojie/config.json" ]; then
  say "还没有设置，第一次整理时会先问语言、给预览。" "No settings yet: the first run confirms the language and shows a preview."
fi
exit $fail
