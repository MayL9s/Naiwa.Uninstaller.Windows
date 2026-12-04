; 奶蛙文件删除器 · Inno Setup 脚本
; 编译：ISCC.exe installer\Naiwa-Uninstaller.iss
; 产物：dist\installer\Naiwa-Uninstaller-1.3-setup-win64.exe

#define MyAppName "奶蛙文件删除器"
#define MyAppNameEn "Naiwa Uninstaller"
#define MyAppVersion "1.3"
#define MyAppExeName "奶蛙文件删除器.exe"
#define MyRepo "https://github.com/MayL9s/Naiwa.Uninstaller.Windows"

[Setup]
SourceDir=..
AppId={{4F1D9C6A-2B87-4E3D-9A15-6C0E8B72D431}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion} ({#MyAppNameEn})
AppPublisher=Naiwa
AppPublisherURL={#MyRepo}
AppSupportURL={#MyRepo}/issues
AppUpdatesURL={#MyRepo}/releases
VersionInfoVersion=1.3.0.0
VersionInfoDescription={#MyAppName} {#MyAppVersion} Setup
VersionInfoProductName={#MyAppName}
DefaultDirName={autopf}\NaiwaFileDeleter
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist\installer
OutputBaseFilename=Naiwa-Uninstaller-1.3-setup-win64
SetupIconFile=assets\naiwa.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
LicenseFile=installer\EULA.txt
InfoAfterFile=installer\AFTER-INSTALL.txt
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
AllowNoIcons=yes
AppMutex=NaiwaWinSingleInstance

[Languages]
Name: "chinese"; MessagesFile: "installer\ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "trustcert"; Description: "信任奶蛙的自签名证书（减少「未知发布者」提示，仅写入当前用户）"; GroupDescription: "可选"; Flags: checkedonce
Name: "autostart"; Description: "开机自动启动"; GroupDescription: "可选"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\{#MyAppExeName}"

[Files]
Source: "dist\奶蛙文件删除器\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\安装版\使用说明.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\安装版\LICENSES\*"; DestDir: "{app}\LICENSES"; Flags: ignoreversion
Source: "dist\分享包\naiwa-codesign.cer"; DestDir: "{tmp}"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "NaiwaFileDeleter"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im ""{#MyAppExeName}"""; Flags: runhidden; RunOnceId: "KillApp"

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
procedure ImportCert();
var
  ResultCode: Integer;
begin
  ExtractTemporaryFile('naiwa-codesign.cer');
  if not Exec(ExpandConstant('{sys}\certutil.exe'),
      '-addstore -f -user Root "' + ExpandConstant('{tmp}\naiwa-codesign.cer') + '"',
      '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    MsgBox('导入证书失败，可以稍后手动双击「信任奶蛙证书.bat」。', mbInformation, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('trustcert') then
    ImportCert();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'NaiwaFileDeleter');
    RegDeleteKeyIncludingSubkeys(HKCU, 'Software\Classes\*\shell\NaiwaFeed');
    RegDeleteKeyIncludingSubkeys(HKCU, 'Software\Classes\Directory\shell\NaiwaFeed');
    if MsgBox('同时删除设置和日志（%APPDATA%\NaiwaWin）吗？', mbConfirmation, MB_YESNO) = IDYES then
      DelTree(ExpandConstant('{userappdata}\NaiwaWin'), True, True, True);
  end;
end;
