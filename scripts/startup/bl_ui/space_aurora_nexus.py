# SPDX-License-Identifier: GPL-2.0-or-later
"""Native Nexus product and user-facing identity."""
import json
import os
import subprocess
import sys
from pathlib import Path
import bpy
from bpy.props import StringProperty, BoolProperty
from bpy.types import Operator
from . import aurora_nexus_identity as brand
from . import aurora_alice_credentials as credentials


def info():
    def decode(value):
        return value.decode(errors="replace") if isinstance(value, bytes) else str(value)
    return "\n".join((
        brand.PRODUCT + " " + brand.VERSION,
        brand.DESCRIPTION, brand.TAGLINE,
        "Developed by " + brand.PUBLISHER,
        "Integrated assistant: " + brand.ASSISTANT,
        "Based on Blender " + bpy.app.version_string,
        "Underlying build hash: " + decode(bpy.app.build_hash),
        "Build date: " + decode(bpy.app.build_date),
        "Build platform: " + decode(bpy.app.build_platform),
        "AI: ChatGPT plan OAuth (preferred) or explicitly authorized separate API key",
        "OpenSim: native static, rigged and fitted COLLADA export",
        "Independent fork; not endorsed by Blender Foundation, Autodesk or OpenAI.",
        "Upstream and third-party notices retained. GNU GPL applies.",
        brand.SOURCE,
    ))


def _profile_path():
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "alice-profile.json"


def local_profile():
    try:
        data = json.loads(_profile_path().read_text(encoding="utf-8"))
        return {"display_name": str(data.get("display_name", ""))[:80],
                "greetings": bool(data.get("greetings", False))}
    except (OSError, ValueError, AttributeError):
        return {"display_name": "", "greetings": False}


class WM_OT_nexus_about(Operator):
    bl_idname = "wm.nexus_about"
    bl_label = "About Aurora Nexus"

    def invoke(self, context, _event):
        return context.window_manager.invoke_props_dialog(self, width=560)

    def draw(self, _context):
        for line in info().splitlines():
            self.layout.label(text=line)
        self.layout.operator("wm.nexus_copy_info", text="Copy System Information")
        self.layout.operator("wm.url_open", text="Source and Releases").url = brand.SOURCE + "/releases"
        self.layout.operator("wm.splash_about", text="Upstream Credits and Licenses")

    def execute(self, _context):
        return {'FINISHED'}


class WM_OT_nexus_copy_info(Operator):
    bl_idname = "wm.nexus_copy_info"
    bl_label = "Copy Nexus Information"

    def execute(self, context):
        context.window_manager.clipboard = info()
        return {'FINISHED'}


class WM_OT_nexus_alice_settings(Operator):
    bl_idname = "wm.nexus_alice_settings"
    bl_label = "Alice Settings"
    display_name: StringProperty(name="Display Name", maxlen=80, options={'SKIP_SAVE'})
    greetings: BoolProperty(name="Show Personal Greeting in Alice Panel", default=False, options={'SKIP_SAVE'})

    def invoke(self, context, _event):
        profile = local_profile()
        self.display_name, self.greetings = profile["display_name"], profile["greetings"]
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, _context):
        self.layout.prop(self, "display_name")
        self.layout.prop(self, "greetings")
        self.layout.label(text="Local only. Your name is not automatically sent to OpenAI.")
        self.layout.label(text="API key configured" if credentials.api_key() else "No API key configured")
        self.layout.operator("view3d.aurora_chatgpt", text="Continue with ChatGPT").command="LOGIN"
        self.layout.operator("wm.nexus_alice_credentials", text="Optional: Configure / Remove API Key")

    def execute(self, _context):
        path = _profile_path()
        temporary = path.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps({"display_name": self.display_name.strip(), "greetings": self.greetings}), encoding="utf-8")
            os.replace(temporary, path)
        except OSError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            temporary.unlink(missing_ok=True)
        return {'FINISHED'}


class WM_OT_nexus_alice_credentials(Operator):
    bl_idname = "wm.nexus_alice_credentials"
    bl_label = "Configure Alice API Key"
    bl_description = "Open the secure Windows credential dialog; no key is passed as a command argument"

    def execute(self, _context):
        launcher = Path(bpy.app.binary_path).parent / brand.EXECUTABLE
        if sys.platform != "win32" or not launcher.is_file():
            self.report({'ERROR'}, "Secure setup requires the Nexus Windows launcher.")
            return {'CANCELLED'}
        try:
            subprocess.Popen([str(launcher), "--configure-alice"], cwd=str(launcher.parent))
        except OSError:
            self.report({'ERROR'}, "Could not open Alice credential settings.")
            return {'CANCELLED'}
        return {'FINISHED'}


classes = (WM_OT_nexus_about, WM_OT_nexus_copy_info, WM_OT_nexus_alice_settings, WM_OT_nexus_alice_credentials)
