; FRReact_front 1.0 Windows per-user installer (Inno Setup 6.7.3+)
; The AppId is intentionally fixed for the lifetime of this product.

#ifndef BundleDir
  #define BundleDir "..\..\build\windows\bundle"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\build\windows\dist"
#endif
#ifndef BuildId
  #define BuildId "local-build"
#endif
#ifndef AppVersion
  #define AppVersion "1.0"
#endif

[Setup]
AppId={{8E4D2F1A-6C3B-4E7F-9A2D-3F5B7C9D1E20}
AppName=FRReact_front
AppVersion={#AppVersion}
AppVerName=FRReact_front {#AppVersion}
AppPublisher=FRReact project
AppPublisherURL=https://github.com/FisPrObXu/FRReact_front
AppSupportURL=https://github.com/FisPrObXu/FRReact_front
AppUpdatesURL=https://github.com/FisPrObXu/FRReact_front/releases
AppCopyright=Copyright (c) 2026 FRReact project contributors
DefaultDirName={localappdata}\Programs\FRReact_front
DefaultGroupName=FRReact_front
DisableProgramGroupPage=yes
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=FRReact_front-{#AppVersion}-Windows-x64-Setup
SetupIconFile=frreact_front.ico
UninstallDisplayIcon={app}\FRReact_front.exe
UninstallDisplayName=FRReact_front {#AppVersion}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ChangesAssociations=no
UsePreviousAppDir=yes
UsePreviousTasks=yes
UsePreviousGroup=yes
DirExistsWarning=no
SetupLogging=yes
VersionInfoVersion=1.0.0.0
VersionInfoProductVersion=1.0.0.0
VersionInfoTextVersion={#AppVersion}
VersionInfoProductTextVersion={#AppVersion}
VersionInfoDescription=FRReact_front {#AppVersion} Windows x64 Installer
VersionInfoProductName=FRReact_front
VersionInfoCompany=FRReact project

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked
Name: "dragonfly"; Description: "Install optional FRReact Native Bridge plugin into an existing &Dragonfly profile"; GroupDescription: "Optional integration:"; Flags: unchecked

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\FRReact_front"; Filename: "{app}\FRReact_front.exe"; WorkingDir: "{app}"
Name: "{group}\Open Example 1"; Filename: "{app}\FRReact_front.exe"; Parameters: "--example example1"; WorkingDir: "{app}"
Name: "{group}\Open Example 2 (55R)"; Filename: "{app}\FRReact_front.exe"; Parameters: "--example example2"; WorkingDir: "{app}"
Name: "{group}\FRReact_front User Guide"; Filename: "{app}\docs\user-guide.pdf"
Name: "{group}\Uninstall FRReact_front"; Filename: "{uninstallexe}"
Name: "{autodesktop}\FRReact_front"; Filename: "{app}\FRReact_front.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\FRReact_front.exe"; Parameters: "--init-install --install-root ""{app}"""; Flags: runhidden waituntilterminated; StatusMsg: "Initializing FRReact_front application data..."
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\tools\install_frreact_plugin.ps1"" -PackageRoot ""{app}"" -BridgeRoot ""{localappdata}\FRReact\FRReact_front\bridge\dragonfly_bridge"""; Flags: runhidden waituntilterminated; Tasks: dragonfly; Check: DragonflyProfileExists; StatusMsg: "Installing optional Dragonfly bridge..."
Filename: "{app}\FRReact_front.exe"; Description: "Launch FRReact_front"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\FRReact_front.exe"; Parameters: "--uninstall-cleanup --install-root ""{app}"" --report ""{localappdata}\Temp\FRReact_front_uninstall_report.json"""; Flags: runhidden waituntilterminated; RunOnceId: "FRReactFrontAppDataCleanup"

[Code]
function DragonflyProfileExists(): Boolean;
var
  CometRoot: String;
  FindRec: TFindRec;
begin
  Result := False;
  CometRoot := ExpandConstant('{localappdata}\Comet');
  if FindFirst(CometRoot + '\Dragonfly*', FindRec) then
  begin
    Result := (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0;
    FindClose(FindRec);
  end;
end;

function OldManifestTempPath(): String;
begin
  Result := ExpandConstant('{tmp}\FRReact_old_install_manifest.json');
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  OldManifest: String;
  NewManifest: String;
  ResultCode: Integer;
begin
  if CurStep = ssInstall then
  begin
    OldManifest := ExpandConstant('{app}\install_manifest.json');
    if FileExists(OldManifest) then
      CopyFile(OldManifest, OldManifestTempPath(), False);
  end
  else if CurStep = ssPostInstall then
  begin
    OldManifest := OldManifestTempPath();
    NewManifest := ExpandConstant('{app}\install_manifest.json');
    if FileExists(OldManifest) and FileExists(NewManifest) then
    begin
      Exec(ExpandConstant('{app}\FRReact_front.exe'),
           '--prune-old-files "' + OldManifest + '" "' + NewManifest + '"',
           '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;
