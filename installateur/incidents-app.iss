; Installateur Windows d'incidents-app (Inno Setup 6).
; Compile par build_installateur.ps1, qui passe /DVersion=x.y.z et prepare build\app.

#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
; Identifiant fixe : une nouvelle version remplace l'ancienne au lieu de s'installer a cote
AppId={{6F2C8E41-3B7A-4D59-9E10-5A8C2D7B4F63}
AppName=incidents-app
AppVersion={#Version}
AppVerName=incidents-app {#Version}
AppPublisher=Lamzouri Ishak et Amrani Ismail (module de A. Larhlimi)
DefaultDirName={localappdata}\Programs\incidents-app
DefaultGroupName=incidents-app
DisableProgramGroupPage=yes
; Pour l'utilisateur courant : aucun droit administrateur
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=incidents-app-{#Version}-setup
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
UninstallDisplayName=incidents-app {#Version}
WizardStyle=modern
InfoAfterFile=LISEZMOI.txt

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "chemin"; Description: "Ajouter la commande incidents au PATH de l'utilisateur"; Flags: checkedonce

[Files]
Source: "build\app\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LISEZMOI.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Qualifier un ticket"; Filename: "{cmd}"; Parameters: "/k ""{app}\incidents.cmd"" --help"; WorkingDir: "{userdocs}"
Name: "{group}\Lisez-moi"; Filename: "{app}\LISEZMOI.txt"
Name: "{group}\Desinstaller incidents-app"; Filename: "{uninstallexe}"

[UninstallDelete]
; fichiers .pyc ecrits par Python apres l'installation
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\hf"
Type: dirifempty; Name: "{app}"

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; \
    ValueData: "{olddata};{app}"; Tasks: chemin; Check: CheminAbsent(ExpandConstant('{app}'))

[Code]
function CheminAbsent(Dossier: string): Boolean;
var
  Actuel: string;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Actuel) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Uppercase(Dossier) + ';', ';' + Uppercase(Actuel) + ';') = 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Actuel, Dossier: string;
  P: Integer;
begin
  if CurUninstallStep <> usPostUninstall then
    exit;
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Actuel) then
    exit;
  Dossier := ExpandConstant('{app}');
  P := Pos(';' + Uppercase(Dossier), Uppercase(Actuel));
  if P > 0 then
  begin
    Delete(Actuel, P, Length(Dossier) + 1);
    RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Actuel);
  end;
end;
