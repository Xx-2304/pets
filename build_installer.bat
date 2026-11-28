@echo off
rem Build a single installer: dist\PenguinPetSetup.exe (embeds the program + your current data).
rem Steps: build the program, copy current data into it, zip it, wrap the zip in the installer.
cd /d "%~dp0"
call "%~dp0build_exe.bat"
if errorlevel 1 goto fail
call "%~dp0copy_data.bat"
if not exist installer_payload mkdir installer_payload
if exist installer_payload\PenguinPet.zip del /q installer_payload\PenguinPet.zip
powershell -NoProfile -Command "Compress-Archive -Path 'dist\PenguinPet\*' -DestinationPath 'installer_payload\PenguinPet.zip' -CompressionLevel Optimal"
if errorlevel 1 goto fail
.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed --name PenguinPetSetup --icon assets\app.ico --add-data "installer_payload\PenguinPet.zip;." --distpath dist --workpath build_setup installer.py
if errorlevel 1 goto fail
rmdir /s /q build_setup 2>nul
echo.
echo DONE: dist\PenguinPetSetup.exe
exit /b 0
:fail
echo.
echo INSTALLER BUILD FAILED
exit /b 1

