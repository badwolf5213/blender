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

from bl_ui import space_aurora_github as ui
info = dict(repo="owner/allowed", account="1", client="client", ref="main")
with patch.object(gh, "linked", return_value=info), patch.object(gh, "_load", return_value=dict(
        id="1", client="client", access_token="fixture")) as session, patch.object(ui, "online", return_value=True), \
        patch.object(gh, "branches", return_value=["main", "feature/Desk"]):
    assert bpy.ops.view3d.aurora_github_browse(branches=True, query="DESK") == {'FINISHED'}
    assert ui._visible(info) == [{"type":"branch", "path":"feature/Desk"}]
    for field in ("account", "client", "repo", "ref"):
        assert not ui._visible(dict(info, **{field:"other"}))
    session.return_value["id"] = "2"
    assert not ui._current_link()
    assert bpy.ops.view3d.aurora_github_copy_listing() == {'CANCELLED'}
    ui._listing.clear()
print("PASS: branch filtering and listing isolation")
