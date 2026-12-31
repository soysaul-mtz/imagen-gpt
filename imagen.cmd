@echo off
rem imagen-gpt - el comando en Windows (PowerShell o cmd):  .\imagen "prompt" -o salida.png   El trabajo lo hace imagen.py.
set PYTHONUTF8=1
"%~dp0.venv\Scripts\python.exe" "%~dp0imagen.py" %*
