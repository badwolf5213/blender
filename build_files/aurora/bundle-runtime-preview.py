# SPDX-License-Identifier: GPL-2.0-or-later
"""Bundle native Aurora Python modules into a verified upstream runtime."""
import shutil
import sys
from pathlib import Path

root, stage = map(Path, sys.argv[1:])
candidates = list(stage.glob("*/scripts/startup/bl_ui/__init__.py"))
assert len(candidates) == 1, candidates
ui = candidates[0].parent
source = root / "scripts/startup/bl_ui"
for name in ("io_aurora_opensim.py", "aurora_opensim_skin.py", "space_aurora_ai.py", "space_aurora_studio.py", "space_aurora_preflight.py", "space_aurora_nexus.py", "aurora_nexus_identity.py", "aurora_alice_actions.py", "aurora_alice_credentials.py", "aurora_alice_chatgpt.py", "aurora_alice_memory.py", "aurora_github.py", "space_aurora_github.py"):
    shutil.copyfile(source / name, ui / name)
init = ui / "__init__.py"
text = init.read_text(encoding="utf-8")
anchor = '    "space_view3d",'
assert text.count(anchor) == 1 and '"space_aurora_ai"' not in text
init.write_text(text.replace(anchor, anchor + '\n    "space_aurora_ai",\n    "io_aurora_opensim",\n    "space_aurora_studio",\n    "space_aurora_preflight",\n    "space_aurora_nexus",'), encoding="utf-8")
topbar = ui / "space_topbar.py"
text = topbar.read_text(encoding="utf-8")
start = text.index("class TOPBAR_MT_file_export(Menu):")
point = text.index("        self.layout.separator()", start)
text = text[:point] + '        self.layout.operator("wm.aurora_opensim_export", text="OpenSim COLLADA (.dae)")\n\n' + text[point:]
text = text.replace('layout.menu("TOPBAR_MT_blender", text="", icon=\'BLENDER\')', 'layout.menu("TOPBAR_MT_blender", text="Aurora Nexus")').replace('layout.menu("TOPBAR_MT_blender", text="Blender")', 'layout.menu("TOPBAR_MT_blender", text="Aurora Nexus")').replace('class TOPBAR_MT_blender(Menu):\n    bl_label = "Blender"', 'class TOPBAR_MT_blender(Menu):\n    bl_label = "Aurora Nexus"').replace('layout.operator("wm.splash_about")', 'layout.operator("wm.nexus_about")')
topbar.write_text(text, encoding="utf-8")
for path in (init, topbar, *(ui / name for name in ("io_aurora_opensim.py", "aurora_opensim_skin.py", "space_aurora_ai.py", "space_aurora_studio.py", "space_aurora_preflight.py", "space_aurora_nexus.py", "aurora_nexus_identity.py", "aurora_alice_actions.py", "aurora_alice_credentials.py", "aurora_alice_chatgpt.py", "aurora_alice_memory.py", "aurora_github.py", "space_aurora_github.py"))):
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
print("PASS: patched bundled startup and export menu")
