# SPDX-License-Identifier: GPL-2.0-or-later
"""Small persistent registry for optional Aurora Nexus interface modules."""
import json
import os
from pathlib import Path

import bpy
from bpy.props import BoolProperty, EnumProperty
from bpy.types import Operator, Panel

MODULES = {
    "modeling": {"label": "Modeling and OpenSim Studio", "version": "1.1.0", "dependencies": ()},
    "alice": {"label": "Alice Assistant", "version": "1.0.5", "dependencies": ()},
    "github": {"label": "GitHub Workspace", "version": "1.0.5", "dependencies": ()},
    "recovery": {"label": "Project Version and Recovery", "version": "0.1.0", "dependencies": ()},
    "assets": {"label": "Integrated Asset Library", "version": "0.1.0", "dependencies": ()},
    "lsl": {"label": "LSL Script Studio", "version": "0.1.0", "dependencies": ()},
    "texture": {"label": "Texture Studio", "version": "0.1.0", "dependencies": ()},
    "performance": {"label": "Performance Analyzer", "version": "0.1.0", "dependencies": ()},
    "archive": {"label": "OAR / IAR Archive Manager", "version": "0.1.0", "dependencies": ()},
    "architecture": {"label": "Architectural Building Tools", "version": "0.1.0", "dependencies": ()},
    "rain_ai": {"label": "Local AI Provider", "version": "0.1.0", "dependencies": ()},
    "migration": {"label": "3ds Max Migration Assistant", "version": "0.1.0", "dependencies": ()},
    "updates": {"label": "Update Manager", "version": "0.1.0", "dependencies": ()},
    "protection": {"label": "Component Protection", "version": "0.1.0", "dependencies": ("alice",)},
}
DEFAULTS = {"modeling": True, "alice": True, "github": True, "recovery": True, "assets": True, "lsl": True, "texture": True, "performance": True, "archive": True, "architecture": True, "rain_ai": True, "migration": True, "updates": True, "protection": True}


def _path():
    return Path(bpy.utils.user_resource('CONFIG', create=True)) / "aurora-modules.json"


def settings():
    try:
        values = json.loads(_path().read_text(encoding="utf-8"))
        if not isinstance(values, dict):
            values = {}
    except (OSError, ValueError):
        values = {}
    return {key: bool(values.get(key, default)) for key, default in DEFAULTS.items()}


def enabled(module):
    return settings().get(module, False)


def set_enabled(module, value):
    if module not in MODULES:
        raise ValueError("Unknown Aurora Nexus module.")
    values = settings()
    values[module] = bool(value)
    if module == "modeling" and not value:
        values["github"] = False
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_text(json.dumps(values, sort_keys=True, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def reset(module):
    if module not in MODULES:
        raise ValueError("Unknown Aurora Nexus module.")
    values = settings()
    values[module] = DEFAULTS[module]
    set_enabled(module, values[module])


class VIEW3D_OT_aurora_module_toggle(Operator):
    bl_idname = "view3d.aurora_module_toggle"
    bl_label = "Set Aurora Module"
    module: EnumProperty(items=[(key, info["label"], "") for key, info in MODULES.items()])
    enabled: BoolProperty()

    def execute(self, context):
        try:
            set_enabled(self.module, self.enabled)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
        return {'FINISHED'}


class VIEW3D_OT_aurora_module_reset(Operator):
    bl_idname = "view3d.aurora_module_reset"
    bl_label = "Restore Module Defaults"
    module: EnumProperty(items=[(key, info["label"], "") for key, info in MODULES.items()])

    def execute(self, context):
        try:
            reset(self.module)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
        return {'FINISHED'}


class VIEW3D_PT_aurora_modules(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_label = "Aurora Module Manager"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        current = settings()
        for key, info in MODULES.items():
            box = layout.box()
            row = box.row(align=True)
            row.label(text=info["label"])
            op = row.operator("view3d.aurora_module_toggle", text="Enabled" if current[key] else "Disabled",
                              depress=current[key])
            op.module, op.enabled = key, not current[key]
            box.label(text="Version " + info["version"])
            box.label(text="Dependencies: " + (", ".join(info["dependencies"]) or "None"))
            op = box.operator("view3d.aurora_module_reset", text="Restore Defaults")
            op.module = key


classes = (VIEW3D_OT_aurora_module_toggle, VIEW3D_OT_aurora_module_reset, VIEW3D_PT_aurora_modules)
