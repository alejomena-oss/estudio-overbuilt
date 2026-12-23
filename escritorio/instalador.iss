; Instalador de Windows. Se instala para el usuario, sin administrador.
[Setup]
AppId={{7B1F0C52-6E0B-4B0E-9B0D-0B7E5B1D0E16}
AppName=Estudio Overbuilt
AppVersion={#NumVer}
AppPublisher=Overbuilt
DefaultDirName={localappdata}\Programs\Estudio Overbuilt
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=yes
DisableReadyPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputBaseFilename=Estudio-Overbuilt-Windows
SetupIconFile={#Origen}\icono.ico
UninstallDisplayIcon={app}\icono.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=no

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}"

[Files]
Source: "{#Origen}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Estudio Overbuilt"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\arranca.py"""; IconFilename: "{app}\icono.ico"; WorkingDir: "{app}"
Name: "{autodesktop}\Estudio Overbuilt"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\arranca.py"""; IconFilename: "{app}\icono.ico"; WorkingDir: "{app}"

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\arranca.py"""; WorkingDir: "{app}"; Description: "Abrir Estudio Overbuilt"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
procedure Cierra;
var r: Integer;
begin
  Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -Command "Get-Process | Where-Object { $_.Path -and ($_.Path.StartsWith(''' + ExpandConstant('{localappdata}') + '\Programs\Estudio Overbuilt\'') -or $_.Path.StartsWith(''' + ExpandConstant('{localappdata}') + '\EstudioOverbuiltApp\'')) } | Stop-Process -Force"', '', SW_HIDE, ewWaitUntilTerminated, r);
  Sleep(800);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Cierra; Result := '';
end;

procedure CurUninstallStepChanged(s: TUninstallStep);
begin
  if s = usUninstall then Cierra;
  if s = usPostUninstall then begin
    if UninstallSilent or (MsgBox('¿Borrar también tus escenas, modelos y renders?' + #13#10 + 'Si dices que no, seguirán ahí si lo vuelves a instalar.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
      DelTree(ExpandConstant('{localappdata}\EstudioOverbuiltApp'), True, True, True)
    else
      DelTree(ExpandConstant('{localappdata}\EstudioOverbuiltApp\blender-4.5.18'), True, True, True);
  end;
end;
