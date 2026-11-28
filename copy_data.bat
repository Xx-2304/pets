@echo off
rem Copy current settings/state/ledger into the packaged build (run after build_exe.bat).
cd /d "%~dp0"
if not exist dist\PenguinPet mkdir dist\PenguinPet
if not exist dist\PenguinPet\data mkdir dist\PenguinPet\data
copy /y data\*.json dist\PenguinPet\data\ >nul
echo Data copied to dist\PenguinPet\data
