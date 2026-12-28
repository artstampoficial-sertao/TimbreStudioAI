#ifndef MyAppVersion
  #define MyAppVersion "0.3.0"
#endif

[Setup]
AppId=TimbreStudioAI.ArtStamp
AppName=Timbre Studio AI
AppVersion={#MyAppVersion}
AppPublisher=Timbre Studio AI
DefaultDirName={localappdata}\Programs\TimbreStudioAI
DefaultGroupName=Timbre Studio AI
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=TimbreStudioAI-Setup-v{#MyAppVersion}-win64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\TimbreStudioAI.exe

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; Flags: unchecked

[Files]
Source: "..\dist\TimbreStudioAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Timbre Studio AI"; Filename: "{app}\TimbreStudioAI.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Timbre Studio AI"; Filename: "{app}\TimbreStudioAI.exe"; WorkingDir: "{app}"; Tasks: desktopicon
