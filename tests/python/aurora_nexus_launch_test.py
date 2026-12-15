# SPDX-License-Identifier: GPL-2.0-or-later
"""Check launched preview configuration, theme and blend file compatibility."""
import os
import tempfile
from pathlib import Path
import bpy
from bl_ui import aurora_nexus_identity as brand

assert brand.VERSION == "1.0.3"
from bl_ui import aurora_alice_credentials as creds
assert creds._read(creds.TARGET + "/nonexistent-test") == ""
from bl_ui import aurora_alice_chatgpt as oauth
jwt,rsa=oauth._jwt_library()
import time
from unittest.mock import patch
key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
from jwt.algorithms import RSAAlgorithm
import json
jwk=json.loads(RSAAlgorithm.to_jwk(key.public_key()));jwk["kid"]="fixture"
claims={"iss":oauth.ISSUER,"aud":"fixture-client","sub":"fixture-subject","nonce":"fixture-nonce","exp":time.time()+300}
token=jwt.encode(claims,key,algorithm="RS256",headers={"kid":"fixture"})
with patch.object(oauth,"_discovery",return_value={"jwks_uri":oauth.ISSUER+"/fixture-jwks"}),patch.object(oauth,"_json",return_value={"keys":[jwk]}):
    assert oauth._identity(token,"fixture-client","fixture-nonce")["subject"]=="fixture-subject"
    for client,nonce in (("wrong-client","fixture-nonce"),("fixture-client","wrong-nonce")):
        try: oauth._identity(token,client,nonce)
        except oauth.AuthError: pass
        else: raise AssertionError("Invalid ID token accepted")
print("PASS: bundled JWT cryptography, signed ID-token validation, audience and nonce rejection")
assert os.environ.get("AURORA_NEXUS_LAUNCHER") == "1"
user_root = Path(os.environ["BLENDER_USER_RESOURCES"]).resolve()
config = Path(bpy.utils.user_resource('CONFIG', create=True)).resolve()
print("Nexus user resource root:", user_root, "Actual config:", config, flush=True)
assert config.is_relative_to(user_root), (config, user_root)
assert "Aurora Nexus" in str(user_root)
art = Path(os.environ["BLENDER_CUSTOM_SPLASH"]).parent
assert (art / "splash.png").is_file()
assert (art / "AuroraNexus.ico").is_file()
theme = art / "Aurora_Midnight.xml"
assert theme.is_file()
if bpy.ops.script.execute_preset.poll():
    result = bpy.ops.script.execute_preset(filepath=str(theme), menu_idname="USERPREF_MT_interface_theme_presets")
    assert result == {'FINISHED'}, result
    c = bpy.context.preferences.themes[0].user_interface.wcol_regular.inner
    print("Theme regular inner:", tuple(c), flush=True)
    assert abs(c[0] - 32/255) < 0.03, tuple(c)
    print("PASS: Aurora Midnight theme loads")
else:
    raise AssertionError("Theme preset operator unavailable")
with tempfile.TemporaryDirectory() as folder:
    path = str(Path(folder) / "nexus-compatibility.blend")
    bpy.ops.mesh.primitive_cube_add()
    name = bpy.context.object.name
    assert bpy.ops.wm.save_as_mainfile(filepath=path) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=path) == {'FINISHED'}
    assert bpy.data.objects.get(name) is not None
print("PASS: separate Nexus configuration, bundled artwork and .blend save/reopen")
