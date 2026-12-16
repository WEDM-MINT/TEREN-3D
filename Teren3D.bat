@echo off
rem Teren 3D na Windows. Paczka z GitHuba ma własnego Pythona w folderze python, bo zwykły Windows go nie ma (#5, 2026-12-16).
chcp 65001 >nul
cd /d "%~dp0"
set PY="%~dp0python\python.exe"
if exist %PY% goto start
set PY=py -3
where py >nul 2>nul && goto start
echo Brak Pythona. Pobierz paczkę Teren3D-Windows.zip z działu Releases albo zainstaluj Python z python.org.
pause
exit /b 1
:start
%PY% teren3d_pc.py %*
if errorlevel 1 pause
