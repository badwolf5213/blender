# SPDX-License-Identifier: GPL-2.0-or-later
"""Load the fork's native modules into a disposable upstream Blender runtime."""
import importlib
import os
import runpy
import sys
from pathlib import Path
from unittest.mock import patch
import json

import bpy
import bl_ui

root = Path(os.environ["AURORA_TEST_ROOT"])
bl_ui.__path__.insert(0, str(root / "scripts/startup/bl_ui"))
modules = [importlib.import_module("bl_ui." + name) for name in
           ("io_aurora_opensim", "space_aurora_ai")]
for module in modules:
    for cls in module.classes:
        bpy.utils.register_class(cls)

try:
    exporter, ai = modules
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

    with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
        try:
            ai._request([], "fixture-model")
        except RuntimeError as exc:
            assert "OPENAI_API_KEY" in str(exc)
        else:
            raise AssertionError("Missing API key accepted")
    with patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-not-a-real-key"}):
        with patch.object(ai.urllib.request, "build_opener", return_value=Opener()):
            assert ai._request([{"role": "user", "content": "test"}], "fixture-model") == "Fixture response"
    print("PASS: mocked OpenAI response, payload, missing credential; no network or API charges")

    for test in ("aurora_opensim_export_test.py", "aurora_opensim_rig_test.py"):
        runpy.run_path(str(root / "tests/python" / test), run_name="__main__")
        print("PASS:", test)

finally:
    for module in reversed(modules):
        for cls in reversed(module.classes):
            bpy.utils.unregister_class(cls)
print("PASS: operator unregistration")
