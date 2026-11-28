@echo off
rem Build a standalone program: dist\PenguinPet\PenguinPet.exe (no Python needed on the target PC).
rem Requires: .venv with all libraries + pyinstaller.
cd /d "%~dp0"
if exist build rmdir /s /q build
if exist dist\PenguinPet rmdir /s /q dist\PenguinPet
.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name PenguinPet --icon assets\app.ico --add-data "assets;assets" --collect-submodules winrt --collect-binaries winrt --hidden-import winrt.windows.ui.notifications --hidden-import winrt.windows.ui.notifications.management --hidden-import winrt.windows.foundation --hidden-import winrt.windows.foundation.collections --exclude-module tkinter --exclude-module matplotlib --exclude-module scipy --exclude-module pytest pet.py
if errorlevel 1 goto fail
echo.
echo DONE: dist\PenguinPet\PenguinPet.exe
echo Check: dist\PenguinPet\PenguinPet.exe --selftest   (result in dist\PenguinPet\data\selftest.txt)
exit /b 0
:fail
echo.
echo BUILD FAILED
exit /b 1
