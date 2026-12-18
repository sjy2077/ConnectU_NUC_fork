@echo off
REM 在 Windows 上构建 onefile .exe。
REM 注意：PyInstaller 不支持交叉编译，本脚本必须在 Windows 机器上运行，
REM 不能在 Linux 上直接产出 .exe。
setlocal
set ROOT=%~dp0..
cd /d %ROOT%

pyinstaller --noconfirm --clean --onefile ^
  --paths src ^
  --name nuc-executor ^
  --distpath dist\windows ^
  --workpath build\work-windows ^
  --specpath build\spec-windows ^
  src\run.py

echo 构建完成：dist\windows\nuc-executor.exe
endlocal
