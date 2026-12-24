# Baojie(保洁): AI 에이전트용 파일 정리 skill

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · 한국어 · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md)

Claude Code나 OpenCode에서 `/baojie`를 입력하거나 "파일 정리해 줘"라고 말하면 데스크탑, 다운로드, 문서 폴더의 항목이 제자리로 옮겨지고 번호와 버전이 붙으며 오래된 것은 보관됩니다.

정리 전:

```
2026-12-16 사용 설명서.pdf
2026-12-17 사용 설명서.pdf
2026-12-22 사용 설명서.pdf
2026-11-25 이전 조사.html
```

정리 후:

```
02 사용 설명서 v3 2026-12-22.pdf
99 보관/
  01 이전 조사 v1 2026-11-25.html
  02 사용 설명서 v1 2026-12-16.pdf
  02 사용 설명서 v2 2026-12-17.pdf
```

판단은 모델이 합니다. 무엇인지, 어디에 둘지, 같은 문서의 새 버전인지입니다. 번호, 버전, 보관, 이동, 되돌리기는 스크립트가 처리해 결과가 일정합니다. 삭제하거나 덮어쓰지 않고, 실행할 때마다 전체를 되돌릴 수 있습니다. 프로그램이 쓰는 경로는 건드리지 않으며, 파일을 옮기면 메모와 웹 페이지의 링크도 함께 고칩니다.

설치(macOS, 기본 제공 Python 3만 필요):

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

에이전트는 사용자가 쓰는 언어로 답합니다. 폴더 이름은 지정한 언어, 지정하지 않으면 시스템 언어를 따르며 이후에는 바뀌지 않습니다. English, 简体中文, 繁體中文, 日本語, 한국어, Français, Deutsch, Español이 내장되어 있습니다. 설치할 때 지정하려면 `./install.sh ko`를 실행합니다. 다른 언어는 설정에서 폴더 이름을 직접 정할 수 있습니다.

설정 파일은 `~/.config/baojie/config.json`이며 예시는 `config.example.json`에 있습니다. 처음 실행할 때는 언어를 확인하고 미리보기를 보여 준 뒤에 파일을 옮깁니다. 테스트: `python3 tests/test_baojie.py`.
