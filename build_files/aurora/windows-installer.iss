; SPDX-License-Identifier: GPL-2.0-or-later
; Native Windows x64 prerelease package, per-user, side-by-side installation.
#ifndef AppVersion
#define AppVersion "5.4.0"
#endif
#ifndef CommitId
#define CommitId "dev"
#endif
[Setup]
AppId=Aurora-blender-Native-Preview-{#CommitId}
AppName=Aurora Blender Preview
AppVersion={#AppVersion}
AppPublisher=Northern Lights Grid
DefaultDirName={localappdata}\Programs\Aurora\blender\{#CommitId}
DefaultGroupName=Aurora Blender Preview {#CommitId}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputPath}
OutputBaseFilename=Aurora-blender-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\blender.exe
CloseApplications=no
RestartApplications=no
[Files]
Source: "{#StagePath}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Aurora Blender Preview"; Filename: "{app}\blender.exe"; WorkingDir: "{app}"
