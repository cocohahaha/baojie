# 保洁 baojie

给 AI agent 用的整理文件 skill。在 Claude Code 或 OpenCode 里输入 `/保洁`，桌面、下载和文稿里的东西就会归位、编号、标版本，旧的收进归档。

整理前：

```
2026-12-16 使用说明.pdf
2026-12-17 使用说明.pdf
2026-12-22 使用说明.pdf
2026-11-25 旧调研.html
```

整理后：

```
02 使用说明 v3 2026-12-22.pdf
99 归档/
  01 旧调研 v1 2026-11-25.html
  02 使用说明 v1 2026-12-16.pdf
  02 使用说明 v2 2026-12-17.pdf
```

判断由模型做：这是什么、该放哪、是不是同一份东西的新版。编号、版本号、归档、搬动和撤销由脚本做，所以每次结果一致。脚本不删除、不覆盖文件，每次整理都能整批撤销；程序正在用或配置里写着的路径不动；文件搬走后，说明文件和网页里的链接一起改。

安装（macOS，只需要系统自带的 Python 3）：

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

设置写在 `~/.config/baojie/config.json`，样子见 `config.example.json`。测试：`python3 tests/test_baojie.py`。
