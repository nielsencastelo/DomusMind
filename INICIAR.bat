@echo off
rem Clique duas vezes. Double-click to start. Haz doble clic para iniciar.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0INICIAR.ps1" %*
if errorlevel 1 pause
