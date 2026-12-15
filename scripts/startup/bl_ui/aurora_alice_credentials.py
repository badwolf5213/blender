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


def _write_secret(target, value):
    """Persist a per-user secret in Windows Credential Manager only."""
    if sys.platform != "win32":
        raise RuntimeError("Protected credential storage is currently available on Windows only.")
    if not isinstance(value, str) or len(value.encode("utf-8")) > 2048:
        raise ValueError("Credential is empty or exceeds the secure storage limit.")
    lib=ctypes.WinDLL("advapi32",use_last_error=True)
    class _WriteCredential(ctypes.Structure):
        _fields_=[("Flags",wintypes.DWORD),("Type",wintypes.DWORD),("TargetName",wintypes.LPWSTR),
                  ("Comment",wintypes.LPWSTR),("LastWritten",wintypes.FILETIME),("CredentialBlobSize",wintypes.DWORD),
                  ("CredentialBlob",ctypes.POINTER(ctypes.c_ubyte)),("Persist",wintypes.DWORD),
                  ("AttributeCount",wintypes.DWORD),("Attributes",ctypes.c_void_p),
                  ("TargetAlias",wintypes.LPWSTR),("UserName",wintypes.LPWSTR)]
    raw=value.encode("utf-8")
    buffer=(ctypes.c_ubyte*len(raw)).from_buffer_copy(raw) if raw else None
    item=_WriteCredential(0,1,target,None,wintypes.FILETIME(),len(raw),buffer,2,0,None,None,"Aurora Nexus")
    lib.CredWriteW.argtypes=(ctypes.POINTER(_WriteCredential),wintypes.DWORD)
    lib.CredWriteW.restype=wintypes.BOOL
    if not lib.CredWriteW(ctypes.byref(item),0):
        raise OSError(ctypes.get_last_error(),"Windows Credential Manager could not save the credential.")


def _delete_secret(target):
    if sys.platform != "win32":
        raise RuntimeError("Protected credential storage is currently available on Windows only.")
    lib=ctypes.WinDLL("advapi32",use_last_error=True)
    lib.CredDeleteW.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD)
    lib.CredDeleteW.restype=wintypes.BOOL
    if not lib.CredDeleteW(target,1,0) and ctypes.get_last_error()!=1168:
        raise OSError(ctypes.get_last_error(),"Windows Credential Manager could not remove the credential.")
