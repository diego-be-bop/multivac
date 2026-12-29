"""Le poche cose che dipendono da Windows: istanza unica, barra del titolo, niente processi orfani."""
import ctypes
import os
from ctypes import wintypes as wt

TITLE = "Gold"
APP_ID = "multivac.gold"      # la barra delle applicazioni mostra Gold, non Python
_keep = []      # handle che devono restare aperti finché vive l'app


def already_open() -> bool:
    """Vero se l'app è già aperta: in quel caso porta avanti la sua finestra."""
    if os.name != "nt":
        return False
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    k32, u32 = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32")
    k32.CreateMutexW.restype = wt.HANDLE
    _keep.append(k32.CreateMutexW(None, False, "multivac-gold-app"))
    if ctypes.get_last_error() != 183:              # ERROR_ALREADY_EXISTS
        return False
    u32.FindWindowW.restype = wt.HWND
    hwnd = u32.FindWindowW(None, TITLE)
    if hwnd:
        u32.ShowWindow(wt.HWND(hwnd), 9)            # SW_RESTORE
        u32.SetForegroundWindow(wt.HWND(hwnd))
    return True


def kill_children_on_exit():
    """Mette l'app in un Job Object con KILL_ON_JOB_CLOSE: se si blocca o viene terminata, Windows
    chiude anche llama-server, che altrimenti resterebbe in RAM con ~2.8 GB."""
    if os.name != "nt":
        return False

    class LIMITS(ctypes.Structure):                 # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("times", ctypes.c_longlong * 2), ("flags", wt.DWORD), ("min_ws", ctypes.c_size_t),
                    ("max_ws", ctypes.c_size_t), ("active", wt.DWORD), ("affinity", ctypes.c_size_t),
                    ("priority", wt.DWORD), ("sched", wt.DWORD), ("io", ctypes.c_ulonglong * 6),
                    ("memory", ctypes.c_size_t * 4)]
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = k32.GetCurrentProcess.restype = wt.HANDLE
    job, info = k32.CreateJobObjectW(None, None), LIMITS()
    info.flags = 0x2000                             # KILL_ON_JOB_CLOSE
    ok = k32.SetInformationJobObject(wt.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info)) \
        and k32.AssignProcessToJobObject(wt.HANDLE(job), wt.HANDLE(k32.GetCurrentProcess()))
    _keep.append(job)
    return bool(ok)


def fit(width: int, height: int) -> tuple:
    """Larghezza, altezza e posizione: la misura voluta, ridotta se non entra nello schermo senza la
    barra delle applicazioni, e centrata."""
    if os.name != "nt":
        return width, height, None, None
    u32, area = ctypes.WinDLL("user32"), wt.RECT()
    u32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)       # SPI_GETWORKAREA
    # senza DPI awareness i valori sono già logici; con, vanno divisi per la scala
    scale = u32.GetDpiForSystem() / 96 if hasattr(u32, "GetDpiForSystem") else 1
    w, h = (area.right - area.left) / scale, (area.bottom - area.top) / scale
    width, height = int(min(width, w * .94)), int(min(height, h * .94))
    return width, height, int(area.left / scale + (w - width) / 2), int(area.top / scale + (h - height) / 2)


def dark_title_bar(window):
    """Barra del titolo dello stesso nero della pagina (Windows 11; altrove non fa niente)."""
    try:
        hwnd = wt.HWND(window.native.Handle.ToInt64())
        dwm = ctypes.WinDLL("dwmapi")
        for attr, value in ((20, 1), (35, 0x060607), (36, 0x6D8A9C)):   # scuro, sfondo, testo (0xBBGGRR)
            v = ctypes.c_int(value)
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)
    except Exception:
        pass
