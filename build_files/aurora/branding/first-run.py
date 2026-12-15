# SPDX-License-Identifier: GPL-2.0-or-later
import bpy
from pathlib import Path
if not bpy.app.background:
    theme = Path(__file__).with_name("Aurora_Midnight.xml")
    if bpy.ops.script.execute_preset.poll():
        bpy.ops.script.execute_preset(filepath=str(theme), menu_idname="USERPREF_MT_interface_theme_presets")
        bpy.ops.wm.save_userpref()
