#!/bin/sh
# 在 Linux（x86_64）上构建 onefile 可执行文件。
# 注意：PyInstaller 不支持交叉编译，Windows .exe 必须在 Windows 上用 build-windows.bat 构建。
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

pyinstaller --noconfirm --clean --onefile \
  --paths src \
  --name nuc-executor \
  --distpath dist/linux \
  --workpath build/work-linux \
  --specpath build/spec-linux \
  src/run.py

echo "构建完成：dist/linux/nuc-executor"
