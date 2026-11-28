"""Nhận con lăn dọc trên Windows khi đang dẫn pet."""
import ctypes as C
from ctypes import wintypes as W

from PyQt5 import QtCore


class RawDevice(C.Structure):
    _fields_ = [("page", W.USHORT), ("usage", W.USHORT), ("flags", W.DWORD), ("target", W.HWND)]


class RawHeader(C.Structure):
    _fields_ = [("kind", W.DWORD), ("size", W.DWORD), ("device", W.HANDLE), ("param", W.WPARAM)]


class RawMouse(C.Structure):
    _fields_ = [("header", RawHeader), ("flags", W.USHORT), ("button_flags", W.DWORD),
                ("raw_buttons", W.DWORD), ("x", W.LONG), ("y", W.LONG), ("extra", W.ULONG)]


_register = C.windll.user32.RegisterRawInputDevices
_register.argtypes = [C.POINTER(RawDevice), W.UINT, W.UINT]
_read = C.windll.user32.GetRawInputData
_read.argtypes = [W.HANDLE, W.UINT, C.c_void_p, C.POINTER(W.UINT), W.UINT]
_read.restype = W.UINT
WM_INPUT, RID_INPUT = 0x00FF, 0x10000003
RIDEV_INPUTSINK, RIDEV_REMOVE, RI_MOUSE_WHEEL = 0x100, 1, 0x0400


class MouseWheel(QtCore.QAbstractNativeEventFilter):
    def __init__(self, dispatch):
        super().__init__()
        self.dispatch = dispatch
        self.target = None
        self.packet = RawMouse()
        self.size = W.UINT()

    def start(self, hwnd):
        device = RawDevice(1, 2, RIDEV_INPUTSINK, hwnd)
        if _register(C.byref(device), 1, C.sizeof(device)):
            self.target = hwnd
            QtCore.QCoreApplication.instance().installNativeEventFilter(self)

    def stop(self):
        if self.target is not None:
            self.target = None
            QtCore.QCoreApplication.instance().removeNativeEventFilter(self)
            device = RawDevice(1, 2, RIDEV_REMOVE, None)
            _register(C.byref(device), 1, C.sizeof(device))

    def nativeEventFilter(self, event_type, message):
        if self.target is not None and event_type == b"windows_generic_MSG":
            msg = W.MSG.from_address(int(message))
            if msg.message == WM_INPUT and msg.hWnd == self.target:
                self.size.value = C.sizeof(self.packet)
                read = _read(msg.lParam, RID_INPUT, C.byref(self.packet), C.byref(self.size), C.sizeof(RawHeader))
                if read == C.sizeof(self.packet) and self.packet.header.kind == 0:
                    buttons = self.packet.button_flags
                    if buttons & RI_MOUSE_WHEEL:
                        self.dispatch(C.c_short(buttons >> 16).value)
        return False, 0
