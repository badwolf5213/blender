; SPDX-License-Identifier: GPL-2.0-or-later
#ifndef AppVersion
#define AppVersion "1.0.0"
#endif
[Setup]
AppId={{70EFBD7B-05CE-446C-BA85-128D4C01C5F4}
AppName=Aurora Nexus
AppVersion={#AppVersion}
AppPublisher=Aurora Systems
AppPublisherURL=https://github.com/badwolf5213/blender
DefaultDirName={autopf}\Aurora Systems\Aurora Nexus
DefaultGroupName=Aurora Systems
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputPath}
OutputBaseFilename=AuroraNexus-{#AppVersion}-Windows-x64-Setup
SetupIconFile={#StagePath}\nexus-art\AuroraNexus.ico
WizardImageFile={#StagePath}\nexus-art\installer-banner.bmp
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\AuroraNexus.exe
CloseApplications=no
RestartApplications=no
[Tasks]
Name: manualapikey; Description: "Optionally configure a separately billed OpenAI API key"; Flags: unchecked
Name: desktopicon; Description: "Create an Aurora Nexus desktop shortcut"; Flags: unchecked
[Files]
Source: "{#StagePath}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Aurora Nexus"; Filename: "{app}\AuroraNexus.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Aurora Nexus"; Filename: "{app}\AuroraNexus.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\AuroraNexus.exe"; Parameters: "--configure-alice"; StatusMsg: "Configure Alice (optional)..."; Tasks: manualapikey; Flags: runasoriginaluser waituntilterminated skipifsilent
Filename: "{app}\AuroraNexus.exe"; Description: "Launch Aurora Nexus"; Flags: nowait postinstall skipifsilent
