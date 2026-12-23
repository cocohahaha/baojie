#!/bin/sh
# 装到本机各个 agent，并逐字节核对。只覆盖自己装过的。
set -eu
cd "$(dirname "$0")"
fail=0
for d in .claude .config/opencode .codex .agents .hermes .gemini/config .cursor .codebuddy .openclaw; do
  [ -d "$HOME/$d" ] || continue
  t="$HOME/$d/skills/baojie"
  if [ -e "$t" ] && ! grep -q '^name: baojie$' "$t/SKILL.md" 2>/dev/null; then
    echo "跳过 $t（同名但不是这里装的）"; fail=1; continue
  fi
  mkdir -p "$t"
  rsync -a --delete --exclude .DS_Store --exclude __pycache__ skill/ "$t/"
  if diff -r -x .DS_Store -x __pycache__ skill "$t" >/dev/null; then echo "装好 $t"; else echo "不一致 $t"; fail=1; fi
done
for d in .claude/commands .config/opencode/command; do
  [ -d "$HOME/${d%/*}" ] || continue
  mkdir -p "$HOME/$d"; cp commands/保洁.md "$HOME/$d/保洁.md"; echo "装好 ~/$d/保洁.md"
done
if [ ! -f "$HOME/.config/baojie/config.json" ]; then
  echo "还没有设置，用默认规则。需要时参考 config.example.json 写 ~/.config/baojie/config.json"
fi
exit $fail
