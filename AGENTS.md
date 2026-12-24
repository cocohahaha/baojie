# baojie - 保洁 skill 的源头

`skill/` 是 skill 本体，`tests/` 是测试。只改这里，改完跑 `python3 tests/test_baojie.py` 和 `./install.sh`，再提交推送。不直接改各 agent 目录里的副本。

语言相关的文件夹名和斜杠指令在 `skill/scripts/lang.py`，脚本里给人看的句子用 `L(中文, 英文)` 写。`SKILL.md` 只有英文一份。功能有变化时，八份 README 一起改。

仓库里不写任何真实的项目名、客户名和个人路径，那些放在 `~/.config/baojie/config.json`。称呼用「用户」，不写人名。
