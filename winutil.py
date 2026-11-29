"""Tiện ích Windows: liệt kê cửa sổ, cửa sổ đang dùng, thời gian rảnh, autostart."""
import base64
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time

import psutil
import win32api
import win32con
import win32gui
import win32process

dwm = ctypes.windll.dwmapi
dwm.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}
MY_PID = os.getpid()
BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "opera_gx.exe", "vivaldi.exe"}
_window_snapshot = (0.0, [])
_fg_snapshot = (0.0, None)


def frame_rect(hwnd):
    """Khung cửa sổ thật (không tính bóng đổ vô hình của Windows 10/11)."""
    r = wt.RECT()
    if dwm.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) == 0:
        return r.left, r.top, r.right, r.bottom
    return win32gui.GetWindowRect(hwnd)


def _cloaked(hwnd):
    v = ctypes.c_int(0)
    dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(v), ctypes.sizeof(v))
    return v.value != 0


def visible_windows():
    """Danh sách (hwnd, l, t, r, b) từ trên xuống dưới theo thứ tự z. Bỏ cửa sổ của chính pet."""
    global _window_snapshot
    now = time.monotonic()
    if now - _window_snapshot[0] < 0.22:
        return _window_snapshot[1]
    res = []

    def cb(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
                return True
            if _cloaked(hwnd):
                return True
            ex = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            if ex & win32con.WS_EX_TOOLWINDOW and not ex & win32con.WS_EX_APPWINDOW:
                return True
            if ex & win32con.WS_EX_TRANSPARENT:
                return True
            if not win32gui.GetWindowText(hwnd):
                return True
            if win32gui.GetClassName(hwnd) in SHELL_CLASSES:
                return True
            if win32process.GetWindowThreadProcessId(hwnd)[1] == MY_PID:
                return True
            l, t, r, b = frame_rect(hwnd)
            if r - l < 120 or b - t < 50:
                return True
            res.append((hwnd, l, t, r, b))
        except Exception:
            pass
        return True

    win32gui.EnumWindows(cb, None)
    _window_snapshot = (now, res)
    return res


def foreground():
    """(hwnd, title, process_name, rect) của cửa sổ đang dùng, hoặc None."""
    global _fg_snapshot
    now = time.monotonic()
    if now - _fg_snapshot[0] < 0.22:
        return _fg_snapshot[1]
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            _fg_snapshot = (now, None)
            return None
        title = win32gui.GetWindowText(hwnd)
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        try:
            name = psutil.Process(pid).name().lower()
        except Exception:
            name = ""
        res = (hwnd, title, name, frame_rect(hwnd))
        _fg_snapshot = (now, res)
        return res
    except Exception:
        _fg_snapshot = (now, None)
        return None


def browser_address(window):
    """Chỉ đọc ô địa chỉ của cửa sổ trình duyệt được người dùng chọn để lưu trang."""
    if not window or window[2] not in BROWSERS:
        return ""
    hwnd, _, name, _ = window
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        if psutil.Process(pid).name().lower() != name:
            return ""
        script = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new()
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$root=[Windows.Automation.AutomationElement]::FromHandle([IntPtr]__HWND__)
if ($root.Current.ProcessId -ne __PID__) { exit }
$edit=[Windows.Automation.ControlType]::Edit
$condition=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ControlTypeProperty,$edit)
$walker=[Windows.Automation.TreeWalker]::ControlViewWalker
foreach ($node in $root.FindAll([Windows.Automation.TreeScope]::Descendants,$condition)) {
    $parent=$walker.GetParent($node)
    $toolbar=$false
    while ($null -ne $parent -and !$parent.Equals($root)) {
        if ($parent.Current.ControlType -eq [Windows.Automation.ControlType]::Document) { $toolbar=$false; break }
        if ($parent.Current.ControlType -eq [Windows.Automation.ControlType]::ToolBar) { $toolbar=$true }
        $parent=$walker.GetParent($parent)
    }
    if ($toolbar) {
        $info=$node.Current
        if ($info.ProcessId -ne __PID__ -or $info.IsOffscreen -or
            ($info.AutomationId -notmatch 'omnibox|urlbar|address' -and $info.Name -notmatch 'address|location|địa chỉ')) { continue }
        $value=$null
        if ($node.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$value)) {
            [Console]::Write($value.Current.Value)
            break
        }
    }
}
"""
        script = script.replace("__HWND__", str(int(hwnd))).replace("__PID__", str(int(pid)))
        encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
        powershell = os.path.join(os.environ["SystemRoot"], "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        result = subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                                capture_output=True, encoding="utf-8", errors="replace", timeout=4,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, KeyError, psutil.Error, subprocess.TimeoutExpired, win32gui.error):
        return ""


def is_fullscreen(hwnd, rect):
    try:
        if win32gui.GetClassName(hwnd) in SHELL_CLASSES:
            return False
        mon = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
        m = win32api.GetMonitorInfo(mon)["Monitor"]
        return tuple(rect) == tuple(m)
    except Exception:
        return False


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


def idle_seconds():
    info = _LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if user32.GetLastInputInfo(ctypes.byref(info)):
        return (kernel32.GetTickCount() - info.dwTime) / 1000.0
    return 0.0


def cursor_pos():
    return win32api.GetCursorPos()


# ---- biểu tượng trên desktop ----
# Desktop là một ListView (SysListView32) của explorer.exe. Muốn đọc vị trí/tên từng biểu tượng phải gửi
# thông điệp LVM_* sang tiến trình explorer và đọc kết quả từ bộ nhớ của nó (chỉ đọc, không sửa gì desktop).
LVM_GETITEMCOUNT, LVM_GETITEMRECT, LVM_GETITEMTEXTW = 0x1004, 0x100E, 0x1073
LVIR_BOUNDS, LVIR_ICON = 0, 1

_k32 = ctypes.windll.kernel32
_k32.OpenProcess.restype = wt.HANDLE
_k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
_k32.VirtualAllocEx.restype = ctypes.c_void_p
_k32.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
_k32.VirtualFreeEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD]
_k32.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                    ctypes.POINTER(ctypes.c_size_t)]
_k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                   ctypes.POINTER(ctypes.c_size_t)]
_k32.CloseHandle.argtypes = [wt.HANDLE]
user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT,
                                       ctypes.POINTER(ctypes.c_size_t)]
user32.SendMessageTimeoutW.restype = wt.LPARAM
_lv_cache = {"hwnd": 0}


def _send(hwnd, msg, wparam, lparam):
    res = ctypes.c_size_t(0)
    ok = user32.SendMessageTimeoutW(hwnd, msg, wparam, lparam, 2, 500, ctypes.byref(res))  # 2 = bỏ qua nếu treo
    return res.value if ok else 0


def _desktop_listview():
    if _lv_cache["hwnd"] and win32gui.IsWindow(_lv_cache["hwnd"]):
        return _lv_cache["hwnd"]
    found = []

    def cb(h, _):
        if win32gui.GetClassName(h) in ("Progman", "WorkerW"):
            dv = win32gui.FindWindowEx(h, 0, "SHELLDLL_DefView", None)
            if dv:
                lv = win32gui.FindWindowEx(dv, 0, "SysListView32", None)
                if lv:
                    found.append(lv)
        return True

    win32gui.EnumWindows(cb, None)
    _lv_cache["hwnd"] = found[0] if found else 0
    return _lv_cache["hwnd"]


def desktop_icons(limit=80):
    """Danh sách biểu tượng trên desktop: dict(name, ix0, iy0, ix1, iy1 [hình biểu tượng], bx0, bx1 [cả ô])
    theo toạ độ màn hình. Trả về [] nếu không đọc được."""
    try:
        lv = _desktop_listview()
        if not lv or not win32gui.IsWindowVisible(lv):
            return []
        count = _send(lv, LVM_GETITEMCOUNT, 0, 0)
        if count <= 0:
            return []
        pid = win32process.GetWindowThreadProcessId(lv)[1]
        hproc = _k32.OpenProcess(0x0008 | 0x0010 | 0x0020 | 0x0400, False, pid)   # VM_OPERATION|READ|WRITE|QUERY
        if not hproc:
            return []
        remote = _k32.VirtualAllocEx(hproc, None, 4096, 0x3000, 0x04)
        if not remote:
            _k32.CloseHandle(hproc)
            return []
        ox, oy = win32gui.ClientToScreen(lv, (0, 0))
        out = []
        try:
            def rect(i, kind):
                buf = ctypes.create_string_buffer(16)
                ctypes.memmove(buf, ctypes.byref(ctypes.c_int(kind)), 4)      # RECT.left = loại cần lấy
                _k32.WriteProcessMemory(hproc, remote, buf, 16, None)
                if not _send(lv, LVM_GETITEMRECT, i, remote):
                    return None
                _k32.ReadProcessMemory(hproc, remote, buf, 16, None)
                return ctypes.cast(buf, ctypes.POINTER(ctypes.c_int * 4)).contents[:]

            def text(i):
                item = ctypes.create_string_buffer(128)                        # LVITEMW (cấp dư cho an toàn)
                ctypes.memmove(ctypes.byref(item, 24), ctypes.byref(ctypes.c_void_p(remote + 256)), 8)   # pszText
                ctypes.memmove(ctypes.byref(item, 32), ctypes.byref(ctypes.c_int(260)), 4)               # cchTextMax
                _k32.WriteProcessMemory(hproc, remote + 64, item, 128, None)
                _send(lv, LVM_GETITEMTEXTW, i, remote + 64)
                tb = ctypes.create_string_buffer(520)
                _k32.ReadProcessMemory(hproc, remote + 256, tb, 520, None)
                return tb.raw.decode("utf-16-le", "ignore").split("\x00")[0]

            for i in range(min(count, limit)):
                ic, bd = rect(i, LVIR_ICON), rect(i, LVIR_BOUNDS)
                if not ic or not bd:
                    continue
                out.append(dict(name=text(i), ix0=ic[0] + ox, iy0=ic[1] + oy, ix1=ic[2] + ox, iy1=ic[3] + oy,
                                bx0=bd[0] + ox, bx1=bd[2] + ox))
        finally:
            _k32.VirtualFreeEx(hproc, remote, 0, 0x8000)
            _k32.CloseHandle(hproc)
        return out
    except Exception:
        return []


def window_class(hwnd):
    """Tên lớp cửa sổ (vd 'CabinetWClass' = cửa sổ File Explorer / thư mục)."""
    try:
        return win32gui.GetClassName(hwnd)
    except Exception:
        return ""


def window_label(hwnd):
    """Tên thân thiện của một cửa sổ (ưu tiên tên ứng dụng, không thì lấy tiêu đề cắt ngắn)."""
    names = {"chrome.exe": "Chrome", "msedge.exe": "Edge", "firefox.exe": "Firefox", "code.exe": "VS Code",
             "explorer.exe": "thư mục", "winword.exe": "Word", "excel.exe": "Excel", "powerpnt.exe": "PowerPoint",
             "spotify.exe": "Spotify", "zalo.exe": "Zalo", "discord.exe": "Discord", "notepad.exe": "Notepad",
             "windowsterminal.exe": "Terminal", "cmd.exe": "cmd", "powershell.exe": "PowerShell",
             "vlc.exe": "VLC", "zoom.exe": "Zoom", "telegram.exe": "Telegram", "cursor.exe": "Cursor"}
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        proc = psutil.Process(pid).name().lower()
        if proc in names:
            return names[proc]
        title = win32gui.GetWindowText(hwnd).strip()
        return (title[:26] + "…") if len(title) > 27 else (title or proc)
    except Exception:
        return "cửa sổ này"


# ---- tự khởi động cùng Windows ----
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = "PenguinPet"


def autostart_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            winreg.QueryValueEx(k, _RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(enable, script_path):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enable:
            if getattr(sys, "frozen", False):                        # đã đóng gói .exe: chạy thẳng file exe
                winreg.SetValueEx(k, _RUN_NAME, 0, winreg.REG_SZ, f'"{sys.executable}"')
            else:
                pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                winreg.SetValueEx(k, _RUN_NAME, 0, winreg.REG_SZ, f'"{pyw}" "{script_path}"')
        else:
            try:
                winreg.DeleteValue(k, _RUN_NAME)
            except OSError:
                pass
