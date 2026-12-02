@echo off
chcp 65001 >nul
setlocal
if "%~1"=="" (
  echo 用法: 把 .kgm / .kgma / .vpr 文件拖到这个 bat 上
  pause
  exit /b
)
for %%F in (%*) do (
  echo ===== 处理 %%~nxF =====
  node "%~dp0decode.mjs" "%%~fF" "%%~dpnF_decoded.flac" kgm
)
echo.
echo 完成。解密后的文件与原文件同目录，文件名后缀 _decoded.flac
pause
