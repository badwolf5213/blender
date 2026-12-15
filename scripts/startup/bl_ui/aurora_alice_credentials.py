# SPDX-License-Identifier: GPL-2.0-or-later
"""Read Alice's per-user Windows generic credential; never log or persist plaintext."""
import os
import sys
import ctypes
from ctypes import wintypes

TARGET = "Aurora Systems/Aurora Nexus/Alice/OpenAI"

class _Credential(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR),
    ]

def _read(target=TARGET):
    if sys.platform != "win32":
        return ""
    lib = ctypes.WinDLL("advapi32", use_last_error=True)
    ptr = ctypes.POINTER(_Credential)()
    lib.CredReadW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(_Credential)))
    lib.CredReadW.restype = wintypes.BOOL
    lib.CredFree.argtypes = (ctypes.c_void_p,)
    lib.CredFree.restype = None
    if not lib.CredReadW(target, 1, 0, ctypes.byref(ptr)):
        return ""
    try:
        item = ptr.contents
        if not 0 < item.CredentialBlobSize <= 2048:
            return ""
        return ctypes.string_at(item.CredentialBlob, item.CredentialBlobSize).decode("utf-8").strip()
    except (UnicodeError, ValueError):
        return ""
    finally:
        lib.CredFree(ptr)

def api_key():
    return _read() or os.environ.get("OPENAI_API_KEY", "").strip()
