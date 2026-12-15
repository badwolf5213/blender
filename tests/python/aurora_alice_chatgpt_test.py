# SPDX-License-Identifier: GPL-2.0-or-later
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from bl_ui import aurora_alice_chatgpt as auth, aurora_alice_memory as memory, space_aurora_ai as ai

def stream(*items):
    return io.BytesIO(b"".join(b"data: "+json.dumps(i).encode()+b"\n\n" for i in items))
assert auth._stream(stream({"type":"response.output_text.delta","delta":"ok"},{"type":"response.completed"}))=="ok"
for bad in (stream({"type":"response.output_text.delta","delta":"partial"}),stream({"type":"response.failed"})):
    try:auth._stream(bad)
    except auth.AuthError:pass
    else:raise AssertionError("Incomplete stream accepted")
with patch.object(auth,"request",side_effect=auth.AuthError("blocked")),patch.object(ai.credentials,"api_key",side_effect=AssertionError("API fallback attempted")):
    try:ai._request([{"role":"user","content":"test"}],"")
    except auth.AuthError:pass
    else:raise AssertionError("OAuth failure was not reported")
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder); project=str(root/"hut.blend")
    memory.write(root,project,"account-a",{"notes":"High-poly detail","history":[]})
    memory.append(root,project,"account-a","Make hut","Proposal")
    assert memory.read(root,project,"account-a")["notes"]=="High-poly detail"
    assert len(memory.read(root,project,"account-a")["history"])==2
    assert memory.read(root,project,"account-b")["history"]==[]
    assert memory.read(root,str(root/"other.blend"),"account-a")["notes"]==""
    memory.clear(root,project,"account-a")
    assert memory.read(root,project,"account-a")["notes"]==""
    if auth.sys.platform=="win32":
        secret=b"fixture-not-a-real-token"
        encrypted=auth._dpapi(secret)
        assert encrypted!=secret and auth._dpapi(encrypted,True)==secret
        with auth._locked(root):
            db=auth._load(root);auth._save(root,db)
            assert auth._load(root)["host"]==db["host"]
print("PASS: Alice OAuth stream completion, no paid fallback, project memory isolation, Windows DPAPI where supported")
