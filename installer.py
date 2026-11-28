"""Bộ cài đặt "Pet và các bạn" (PenguinPetSetup.exe).
Giải nén chương trình vào %LOCALAPPDATA%\\Programs\\PenguinPet, tạo lối tắt (Desktop + Start Menu, phím Ctrl+Alt+B),
đăng ký gỡ cài đặt và mở chương trình. Chỉ dùng thư viện chuẩn của Python.

Tuỳ chọn dòng lệnh (để thử / cài hàng loạt):
  --silent        không hỏi, không hiện thông báo
  --target DIR    cài vào thư mục khác
  --no-shortcuts  không tạo lối tắt / không ghi mục gỡ cài đặt
  --no-launch     cài xong không mở chương trình
"""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
import winreg
import zipfile
from pathlib import Path

APP = "PenguinPet"
TITLE = "Pets"
EXE = "PenguinPet.exe"
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PenguinPet"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NO_WINDOW = 0x08000000


def resource(name):
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return Path(base) / name


def box(text, flags=0x40, silent=False):
    """Hộp thoại thông báo. flags: 0x40 info, 0x10 lỗi, 0x24 hỏi Yes/No. Trả về 6 nếu bấm Yes."""
    if silent:
        return 6
    return ctypes.windll.user32.MessageBoxW(0, text, TITLE, flags)


def ps(script):
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                          capture_output=True, text=True, creationflags=NO_WINDOW)


def stop_running(target):
    """Tắt bản đang chạy (bản đã cài hoặc bản chạy từ mã nguồn) để ghi đè được file."""
    subprocess.run(["taskkill", "/f", "/im", EXE], capture_output=True, creationflags=NO_WINDOW)
    ps("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*pet.py*' -and $_.Name -like 'python*' } | "
       "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    time.sleep(1.0)


def shortcut(path, target, workdir, hotkey=None, desc=TITLE):
    hk = f"$s.Hotkey = '{hotkey}';" if hotkey else ""
    ps(f"$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('{path}'); $s.TargetPath = '{target}'; "
       f"$s.WorkingDirectory = '{workdir}'; $s.IconLocation = '{target}'; $s.Description = '{desc}'; {hk} $s.Save()")


def special_folder(name):
    out = ps(f"[Environment]::GetFolderPath('{name}')").stdout.strip()
    return Path(out) if out else None


def write_uninstaller(target):
    """Uninstall.cmd + uninstall.ps1 nằm cạnh chương trình (không phải nhân đôi cả bộ cài)."""
    (target / "uninstall.ps1").write_text(
        r'''Add-Type -AssemblyName System.Windows.Forms
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$keep = [System.Windows.Forms.MessageBox]::Show("Giữ lại dữ liệu của bạn (cài đặt, sổ chi tiêu, nhắc việc)?", "Gỡ cài đặt Pets", "YesNoCancel")
if ($keep -eq "Cancel") { exit }
taskkill /f /im PenguinPet.exe 2>$null | Out-Null
Start-Sleep 1
$desk = [Environment]::GetFolderPath('Desktop'); $start = [Environment]::GetFolderPath('Programs')
Remove-Item "$desk\Pets.lnk" -ErrorAction SilentlyContinue
Remove-Item "$start\Pets.lnk" -ErrorAction SilentlyContinue
Remove-Item "$desk\Penguin Pet.lnk" -ErrorAction SilentlyContinue
Remove-Item "$start\Penguin Pet.lnk" -ErrorAction SilentlyContinue
Remove-ItemProperty -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name PenguinPet -ErrorAction SilentlyContinue
Remove-Item -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\PenguinPet" -Recurse -ErrorAction SilentlyContinue
Get-ChildItem $dir -Force | Where-Object { -not ($keep -eq "Yes" -and $_.Name -eq "data") -and $_.Name -notlike "uninstall.*" } |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
if ($keep -eq "Yes") { Start-Process cmd -ArgumentList "/c timeout /t 2 >nul & del /q `"$dir\uninstall.*`"" -WindowStyle Hidden }
else { Start-Process cmd -ArgumentList "/c timeout /t 2 >nul & rmdir /s /q `"$dir`"" -WindowStyle Hidden }
''', encoding="utf-8-sig")
    (target / "Uninstall.cmd").write_text('@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"\r\n',
                                          encoding="ascii")


def register_uninstall(target):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, TITLE)
        winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, str(target / EXE))
        winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, str(target))
        winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ, str(target / "Uninstall.cmd"))
        winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, TITLE)
        winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, "1.0")
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)


def install(target, shortcuts=True, launch=True, silent=False):
    payload = resource("PenguinPet.zip")
    if not payload.exists():
        box("Không tìm thấy dữ liệu cài đặt (PenguinPet.zip) bên trong bộ cài.", 0x10, silent)
        return 1
    target = Path(target)
    stop_running(target)
    keep_data = None
    if (target / "data").exists():                              # nâng cấp: giữ dữ liệu của người dùng
        keep_data = Path(tempfile.mkdtemp()) / "data"
        shutil.copytree(target / "data", keep_data)
    if target.exists():
        for item in target.iterdir():
            try:
                shutil.rmtree(item) if item.is_dir() else item.unlink()
            except OSError:
                pass
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(payload) as z:
        z.extractall(target)
    if keep_data is not None:                                   # khôi phục dữ liệu cũ đè lên bản mẫu trong bộ cài
        shutil.copytree(keep_data, target / "data", dirs_exist_ok=True)
    write_uninstaller(target)
    exe = target / EXE
    if shortcuts:
        desk, start = special_folder("Desktop"), special_folder("Programs")
        if desk:
            shortcut(desk / "Pets.lnk", exe, target, hotkey="CTRL+ALT+B")
        if start:
            shortcut(start / "Pets.lnk", exe, target)
        register_uninstall(target)
    if launch:
        subprocess.Popen([str(exe)], cwd=str(target), creationflags=NO_WINDOW)
    return 0


def main():
    args = sys.argv[1:]
    silent = "--silent" in args
    target = Path(os.environ["LOCALAPPDATA"]) / "Programs" / APP
    if "--target" in args:
        target = Path(args[args.index("--target") + 1])
    if not silent:
        ask = f"Cài đặt \"{TITLE}\" vào:\n{target}\n\nChương trình sẽ tạo lối tắt trên Desktop và Start Menu. Tiếp tục?"
        if box(ask, 0x24, silent) != 6:
            return 0
    code = install(target, shortcuts="--no-shortcuts" not in args, launch="--no-launch" not in args, silent=silent)
    if code == 0 and not silent:
        box("Đã cài xong!\n\nMở chương trình bằng lối tắt \"Pets\" trên Desktop (phím Ctrl+Alt+B), "
            "hoặc bấm vào biểu tượng ở khay hệ thống để mở Bảng điều khiển.\n\nGỡ cài đặt: Settings → Apps → \"Pet và các bạn\".")
    return code


if __name__ == "__main__":
    sys.exit(main())
