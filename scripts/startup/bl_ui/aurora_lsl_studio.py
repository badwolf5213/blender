# SPDX-License-Identifier: GPL-2.0-or-later
"""LSL/OSSL text editing and conservative source diagnostics; scripts are never run here."""
import re
from pathlib import Path

import bpy
from bpy.props import StringProperty
from bpy.types import Operator, Panel
from . import aurora_modules as modules


def diagnostics(source):
    """Return simple lexical checks without pretending to be a grid compiler."""
    findings = []
    stack = []
    pairs = {')': '(', '}': '{', ']': '['}
    quote = None
    escaped = False
    line = 1
    for char in source:
        if char == '\n':
            line += 1
        if quote:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ('"', "'"):
            quote = char
        elif char in '({[':
            stack.append((char, line))
        elif char in ')}]':
            if not stack or stack[-1][0] != pairs[char]:
                findings.append(f"Line {line}: unmatched {char}")
            else:
                stack.pop()
    findings.extend(f"Line {line_number}: unclosed {char}" for char, line_number in stack)
    if quote:
        findings.append("Unclosed quoted string")
    if not re.search(r'\bdefault\s*\{', source):
        findings.append("No default state found")
    if not re.search(r'\bstate_entry\s*\(', source) and not re.search(r'\b(on_rez|touch_start|listen)\s*\(', source):
        findings.append("No common event handler found")
    if re.search(r'\b(llRequestURL|llHTTPRequest|osTeleportAgent|osSetDynamicTextureData)\s*\(', source):
        findings.append("Review permissions and grid OSSL/API support for detected calls")
    return findings


def _active_text(context):
    area = context.area
    if area and area.type == 'TEXT_EDITOR':
        return area.spaces.active.text
    return bpy.data.texts.active


class TEXT_OT_aurora_lsl_new(Operator):
    bl_idname = "text.aurora_lsl_new"
    bl_label = "New LSL Script"

    def execute(self, context):
        text = bpy.data.texts.new("NewScript.lsl")
        text.write("default\n{\n    state_entry()\n    {\n        llOwnerSay(\"Hello, world!\");\n    }\n}\n")
        bpy.data.texts.active = text
        return {'FINISHED'}


class TEXT_OT_aurora_lsl_open(Operator):
    bl_idname = "text.aurora_lsl_open"
    bl_label = "Open LSL / OSSL File"
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default="*.lsl;*.osSL", options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        path = Path(bpy.path.abspath(self.filepath))
        if not path.is_file() or path.suffix.lower() not in {".lsl", ".ossl"}:
            self.report({'ERROR'}, "Choose an existing .lsl or .ossl file.")
            return {'CANCELLED'}
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        text = bpy.data.texts.get(path.name) or bpy.data.texts.new(path.name)
        text.clear()
        text.write(source)
        text.filepath = str(path)
        bpy.data.texts.active = text
        return {'FINISHED'}


class TEXT_OT_aurora_lsl_save(Operator):
    bl_idname = "text.aurora_lsl_save"
    bl_label = "Save LSL / OSSL File"
    filepath: StringProperty(subtype='FILE_PATH')

    def invoke(self, context, event):
        text = _active_text(context)
        self.filepath = text.filepath if text and text.filepath else "script.lsl"
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        text = _active_text(context)
        if not text:
            self.report({'ERROR'}, "Open or create a text datablock first.")
            return {'CANCELLED'}
        path = Path(bpy.path.abspath(self.filepath))
        if path.suffix.lower() not in {".lsl", ".ossl"}:
            self.report({'ERROR'}, "Use an .lsl or .ossl extension.")
            return {'CANCELLED'}
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text.as_string(), encoding="utf-8", newline="\n")
            text.filepath = str(path)
        except OSError as exc:
            self.report({'ERROR'}, str(exc)[:240])
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXT_OT_aurora_lsl_check(Operator):
    bl_idname = "text.aurora_lsl_check"
    bl_label = "Check LSL Structure"

    def execute(self, context):
        text = _active_text(context)
        if not text:
            self.report({'ERROR'}, "Choose an LSL text datablock.")
            return {'CANCELLED'}
        results = diagnostics(text.as_string())
        if results:
            for item in results[:8]:
                self.report({'WARNING'}, item)
        else:
            self.report({'INFO'}, "Basic structure looks balanced. Grid compiler validation is still required.")
        return {'FINISHED'}


class VIEW3D_PT_aurora_lsl(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "OpenSim Studio"
    bl_label = "LSL Script Studio"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return modules.enabled("lsl")

    def draw(self, context):
        layout = self.layout
        layout.operator("text.aurora_lsl_new")
        layout.operator("text.aurora_lsl_open")
        layout.operator("text.aurora_lsl_save")
        layout.operator("text.aurora_lsl_check")
        layout.label(text="Open a Text Editor area to edit. Scripts are not executed.")
        layout.label(text="Checks are structural, not grid compiler results.")


classes = (TEXT_OT_aurora_lsl_new, TEXT_OT_aurora_lsl_open,
           TEXT_OT_aurora_lsl_save, TEXT_OT_aurora_lsl_check, VIEW3D_PT_aurora_lsl)
