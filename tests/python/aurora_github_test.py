# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
from pathlib import Path
from unittest.mock import patch
import base64
from bl_ui import aurora_github as gh, space_aurora_ai as ai
import bpy

assert bpy.ops.view3d.aurora_github_login.get_rna_type()
assert gh._url("owner/repo","docs/start here.md","feature/test").endswith("docs/start%20here.md?ref=feature%2Ftest")
for bad in ("../a.md",".env","private_key.txt","credentials.md","binary.zip"):
    try:gh._doc(bad)
    except gh.GitHubError:pass
    else:raise AssertionError("Unsafe context file accepted")
for bad in ("ghp_wrong",""):
    try:gh._record("fixture",{"access_token":bad})
    except gh.GitHubError:pass
    else:raise AssertionError("Unexpected token accepted")
with patch.object(gh,"_http",return_value={"type":"file","encoding":"base64","size":5,"sha":"abc","content":base64.b64encode(b"hello").decode()}):
    assert gh._read_doc("fixture","owner/repo","a"*40,"README.md")["text"]=="hello"
with patch.object(gh,"_http",return_value={"type":"file","encoding":"base64","size":30,"sha":"abc","content":base64.b64encode(b"sk-proj-fixtureNOTAREALKEY123456").decode()}):
    try:gh._read_doc("fixture","owner/repo","a"*40,"README.md")
    except gh.GitHubError:pass
    else:raise AssertionError("Credential-like text accepted")
with patch.object(gh,"_repos",return_value=[{"name":"owner/allowed"}]):
    try:gh._authorized("fixture","owner/other")
    except gh.GitHubError:pass
    else:raise AssertionError("Unauthorized repository accepted")
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    assert gh.linked(root,"project.blend")=={}
    assert gh._linkpath(root,"project.blend")!=gh._linkpath(root,"other.blend")
print("PASS: GitHub native controls, endpoint encoding, repository access checks, secret filter and project identity")
