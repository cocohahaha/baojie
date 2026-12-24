# Baojie (保洁): ordenar archivos con un agente de IA

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · Español

Un skill que pone en orden el ordenador. Escribe `/baojie` en Claude Code u OpenCode, o di simplemente «ordena mis archivos»: lo suelto en Escritorio, Descargas y Documentos se coloca, numera y versiona, y lo antiguo se archiva.

Antes:

```
2026-12-16 guía de uso.pdf
2026-12-17 guía de uso.pdf
2026-12-22 guía de uso.pdf
2026-11-25 estudio antiguo.html
```

Después:

```
02 guía de uso v3 2026-12-22.pdf
99 Archivo/
  01 estudio antiguo v1 2026-11-25.html
  02 guía de uso v1 2026-12-16.pdf
  02 guía de uso v2 2026-12-17.pdf
```

El modelo decide: qué es cada cosa, dónde va, si dos archivos son versiones del mismo documento. El script numera, versiona, archiva, mueve y deshace, así que los resultados son constantes. No borra ni sobrescribe, cada ejecución se puede deshacer entera, las rutas que usan los programas no se tocan y los enlaces en notas y páginas web se actualizan al mover archivos.

Instalación (macOS; basta con el Python 3 del sistema):

```bash
git clone https://github.com/cocohahaha/baojie.git && cd baojie && ./install.sh
```

El agente responde en el idioma en que le escribes. Los nombres de carpeta siguen tu elección o, si no eliges, el idioma del sistema, y después no cambian. Incluidos: English, 简体中文, 繁體中文, 日本語, 한국어, Français, Deutsch, Español. Para elegir al instalar: `./install.sh es`. Para otros idiomas puedes definir tus propios nombres de carpeta en los ajustes.

Los ajustes están en `~/.config/baojie/config.json`; ver `config.example.json`. La primera vez en un ordenador se confirma el idioma y se muestra una vista previa antes de mover nada. Pruebas: `python3 tests/test_baojie.py`.
