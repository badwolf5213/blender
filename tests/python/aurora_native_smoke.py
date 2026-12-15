# SPDX-License-Identifier: GPL-2.0-or-later
"""Load the fork's native modules into a disposable upstream Blender runtime."""
import importlib
import os
import runpy
import sys
import shutil
from pathlib import Path
from unittest.mock import patch
import json

import bpy
import bl_ui

root = Path(os.environ["AURORA_TEST_ROOT"])
bundled = os.environ.get("AURORA_TEST_BUNDLED") == "1"
if not bundled:
    bl_ui.__path__.insert(0, str(root / "scripts/startup/bl_ui"))
modules = [importlib.import_module("bl_ui." + name) for name in
           ("space_aurora_nexus", "io_aurora_opensim", "space_aurora_ai", "space_aurora_studio", "space_aurora_preflight")]
if bundled:
    for module in modules:
        expected = root / "scripts/startup/bl_ui" / (module.__name__.split(".")[-1] + ".py")
        assert Path(module.__file__).resolve() != expected.resolve(), "Source overlay used instead of installed module"
        assert Path(module.__file__).read_bytes() == expected.read_bytes(), "Installed module differs from committed source"
        for cls in module.classes:
            assert cls.is_registered, cls.__name__
    print("PASS: built-in modules registered automatically from installed application")
else:
    for module in modules:
        for cls in module.classes:
            bpy.utils.register_class(cls)

try:
    nexus, exporter, ai, studio, preflight = modules
    assert bpy.ops.wm.nexus_about.get_rna_type()
    assert ("Aurora Nexus " + nexus.brand.VERSION) in nexus.info() and bpy.app.version_string in nexus.info()
    assert ai.VIEW3D_OT_aurora_ai_ask.bl_label == "Ask Alice"
    with __import__("tempfile").TemporaryDirectory() as folder:
        with patch.object(nexus, "_profile_path", return_value=Path(folder) / "alice.json"):
            assert nexus.local_profile()["display_name"] == ""
            assert bpy.ops.wm.nexus_alice_settings(display_name="Test User", greetings=True) == {"FINISHED"}
            assert nexus.local_profile() == {"display_name": "Test User", "greetings": True}
    print("PASS: independent Nexus identity, Alice labels and local preference persistence")
    assert bpy.ops.wm.aurora_opensim_export.get_rna_type()
    assert bpy.ops.view3d.aurora_ai_ask.get_rna_type()
    modes = {item.identifier for item in bpy.ops.wm.aurora_opensim_export.get_rna_type().properties["mode"].enum_items}
    assert modes == {"STATIC", "RIGGED", "FITTED"}, modes
    print("PASS: native operator registration and three export modes")

    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self, limit):
            return json.dumps({"output": [{"type": "message", "content":
                [{"type": "output_text", "text": "Fixture response"}]}]}).encode()

    class Opener:
        def open(self, request, timeout):
            assert request.full_url == "https://api.openai.com/v1/responses"
            assert request.get_header("Authorization") == "Bearer fixture-not-a-real-key"
            payload = json.loads(request.data)
            assert payload["store"] is False
            assert payload["model"] == "fixture-model"
            assert payload["input"][0]["content"] == "test"
            return Response()

    with patch.dict(os.environ, {"OPENAI_API_KEY": ""}), patch.object(ai.credentials, "_read", return_value=""):
        try:
            ai._request([], "fixture-model", provider="API")
        except RuntimeError as exc:
            assert "OPENAI_API_KEY" in str(exc)
        else:
            raise AssertionError("Missing API key accepted")
    with patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-not-a-real-key"}), patch.object(ai.credentials, "_read", return_value=""):
        with patch.object(ai.urllib.request, "build_opener", return_value=Opener()):
            assert ai._request([{"role": "user", "content": "test"}], "fixture-model", provider="API") == "Fixture response"
    with patch.dict(os.environ, {"OPENAI_API_KEY": "fallback"}), patch.object(ai.credentials, "_read", return_value="vault-fixture"):
        assert ai.credentials.api_key() == "vault-fixture"
    print("PASS: credential vault priority, mocked OpenAI response, payload, missing credential; no network or API charges")

    original_export = exporter._export
    fixture_dir = Path(os.environ["AURORA_DAE_FIXTURES"])
    fixture_dir.mkdir(parents=True, exist_ok=True)
    fixture_count = 0

    def recording_export(context, filepath, *args, **kwargs):
        global fixture_count
        result = original_export(context, filepath, *args, **kwargs)
        fixture_count += 1
        shutil.copyfile(filepath, fixture_dir / ("%03d-%s" % (fixture_count, Path(filepath).name)))
        return result

    exporter._export = recording_export
    for test in ("aurora_opensim_export_test.py", "aurora_opensim_rig_test.py", "aurora_opensim_edge_test.py", "aurora_studio_test.py", "aurora_preflight_test.py", "aurora_alice_actions_test.py", "aurora_alice_chatgpt_test.py", "aurora_github_test.py"):
        runpy.run_path(str(root / "tests/python" / test), run_name="__main__")
        print("PASS:", test)

finally:
    if not bundled:
        for module in reversed(modules):
            for cls in reversed(module.classes):
                bpy.utils.unregister_class(cls)
        print("PASS: operator unregistration")
