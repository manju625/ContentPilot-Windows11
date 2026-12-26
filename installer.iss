#define MyAppName "ContentPilot"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "ContentPilot"
#define MyAppExeName "ContentPilot.exe"

[Setup]
AppId={{9A83E9C7-7E12-4F7B-9F0D-6A0A9D36F1B2}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\ContentPilot
DefaultGroupName=ContentPilot
OutputDir=installer
OutputBaseFilename=ContentPilot-Setup-Windows11
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "dist\ContentPilot.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\ContentPilot"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\ContentPilot"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch ContentPilot"; Flags: postinstall nowait skipifsilent
