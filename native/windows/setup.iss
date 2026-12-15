; The Windows download. Compiled by tools/melee3d/player_windows_installer.py,
; which passes PackageDir, OutputDir, OutputName, ArtDir, AppVersion, AppBuild
; and HomePage. It only copies the app; the app's own setup window, which opens
; at the end, makes the game from the player's two discs.
[Setup]
AppId={{1040FA39-C886-4289-A15C-BD6C4EE8C43E}
AppName=Smash Royale
AppVersion={#AppVersion}
AppVerName=Smash Royale
AppPublisher=Smash Royale
AppPublisherURL={#HomePage}
AppSupportURL={#HomePage}/issues
AppUpdatesURL={#HomePage}/releases
VersionInfoVersion={#AppVersion}.{#AppBuild}
VersionInfoDescription=Smash Royale Setup
VersionInfoProductName=Smash Royale
DefaultDirName={localappdata}\Programs\Smash Royale
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.18362
AppMutex=Local\SmashRoyale.Running
CloseApplications=no
RestartApplications=no
UninstallDisplayIcon={app}\Smash Royale.exe
WizardStyle=modern
WizardSmallImageFile={#ArtDir}\coin-72.png,{#ArtDir}\coin-96.png,{#ArtDir}\coin-126.png,{#ArtDir}\coin-168.png
SetupIconFile={#PackageDir}\Smash Royale.ico
Compression=lzma2/max
SolidCompression=yes
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}

[Messages]
SetupAppRunningError=Smash Royale is open.%n%nClose it, then click OK to continue, or Cancel to exit.
UninstallAppRunningError=Smash Royale is open.%n%nClose it, then click OK to continue, or Cancel to exit.

[Tasks]
Name: desktopicon; Description: "Add Smash Royale to the desktop"

[InstallDelete]
; Files of an older version that the new one no longer has.
Type: filesandordirs; Name: "{app}\Setup"
Type: filesandordirs; Name: "{app}\Game\_internal"; Check: HasGame

[Files]
Source: "{#PackageDir}\Smash Royale.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\Smash Royale.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PackageDir}\Setup\*"; DestDir: "{app}\Setup"; Flags: ignoreversion recursesubdirs createallsubdirs
; Game appears once the player's discs are imported. From then on an update
; replaces it here, and the imported files stay as they are.
Source: "{#PackageDir}\Setup\*"; DestDir: "{app}\Game"; Excludes: "Smash Royale Setup.exe,setup-package.json"; Flags: ignoreversion recursesubdirs createallsubdirs; Check: HasGame
Source: "{#PackageDir}\Setup\Smash Royale Setup.exe"; DestDir: "{app}\Game"; DestName: "Smash Royale.exe"; Flags: ignoreversion; Check: HasGame

[Icons]
Name: "{autoprograms}\Smash Royale"; Filename: "{app}\Smash Royale.exe"; IconFilename: "{app}\Smash Royale.ico"; AppUserModelID: "SmashRoyale.Game"
Name: "{autoprograms}\Smash Royale Setup"; Filename: "{app}\Smash Royale.exe"; Parameters: "--setup"; IconFilename: "{app}\Smash Royale.ico"; Comment: "Choose your game discs again"
Name: "{autodesktop}\Smash Royale"; Filename: "{app}\Smash Royale.exe"; IconFilename: "{app}\Smash Royale.ico"; AppUserModelID: "SmashRoyale.Game"; Tasks: desktopicon

[Run]
Filename: "{app}\Smash Royale.exe"; Parameters: "--setup"; Flags: nowait skipifsilent; Check: not HasGame
Filename: "{app}\Smash Royale.exe"; Description: "Play Smash Royale"; Flags: nowait postinstall skipifsilent; Check: HasGame

[UninstallDelete]
Type: filesandordirs; Name: "{app}\Game"
Type: filesandordirs; Name: "{app}\Setup"
Type: filesandordirs; Name: "{app}\.Game.previous-*"
Type: filesandordirs; Name: "{app}\.smash-royale-app-*"

[Code]
function HasGame: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\Game\game-app.json'));
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  // The first time, the two-disc window follows straight away.
  Result := (PageID = wpFinished) and not HasGame;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if (CurUninstallStep <> usPostUninstall) or UninstallSilent then
    Exit;
  Data := ExpandConstant('{localappdata}\Smash Royale');
  if DirExists(Data) and (MsgBox('Also delete the game files Setup made from your discs, and your settings?' + #13#10#13#10
      + 'Choose No to keep them for a later install. Your own disc images are not touched either way.',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
    DelTree(Data, True, True, True);
end;
