; AutoCAD Plant 3D 参数化构件设计与发布工具集 (P3dPyPad) 插件安装配置脚本
; 仅构建 plugin 一站式安装包 (/DPACKAGE_TYPE=plugin):
;   P3dPyPad-Plugin-Setup-v1.9.4.exe（Plant 3D 2019-2027 双框架插件 + 内置 pyscripts + 元件库/等级库）
; 注：已停发 P3dPyPad-Setup-vX.Y.Z.exe 与 Portable-x64.zip，独立工作台仅产出 Portable-x64.7z。
;
; 可选代码签名宏（默认关闭）：
;   ISCC /DENABLE_SIGNING=1 /Ssigntool="signtool.exe sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a $f" P3dPyPad.iss

#ifndef PACKAGE_TYPE
  #define PACKAGE_TYPE "plugin"
#endif

#ifndef MyAppVersion
  #define MyAppVersion "1.9.4"
#endif

#define MyAppPublisher "zly258 (zhangly1403)"
#define MyAppURL "https://github.com/zly258/P3dPyPad"
#define ReleaseDir "..\build\bin\Release"
#define SrcDir "..\src\P3dPyPad"
#define PyScriptsSrcDir "..\pyscripts"
#define CanonicalBundleDir "{commonpf64}\Autodesk\ApplicationPlugins\P3dPyPad.bundle"

#if PACKAGE_TYPE == "plugin"
  #define MyAppName "AutoCAD Plant 3D 参数化构件插件 (P3dPyPad Plugin)"
  #define MyAppId "{{B6E2A1C4-8F0D-4C3A-9E21-7A5D4C2B10E8}"
  #define MyOutputBaseFilename "P3dPyPad-Plugin-Setup-v" + MyAppVersion
  #define MyDefaultDirName CanonicalBundleDir
#else
  #error "未知或已废弃 PACKAGE_TYPE: 仅支持 plugin（不再构建 P3dPyPad-Setup-vX.Y.Z.exe）"
#endif

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={#MyDefaultDirName}
#if PACKAGE_TYPE == "plugin"
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline
#else
DisableDirPage=no
DisableProgramGroupPage=no
DefaultGroupName={#MyAppName}
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=commandline
#endif
DirExistsWarning=no
AppendDefaultDirName=no
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=output
OutputBaseFilename={#MyOutputBaseFilename}
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\app_icon.ico
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
#if PACKAGE_TYPE == "plugin"
CloseApplications=yes
CloseApplicationsFilter=*.dll,*.exe
RestartApplications=no
#else
CloseApplications=yes
RestartApplications=no
#endif
AlwaysRestart=no
#ifdef ENABLE_SIGNING
SignTool=signtool
SignedUninstaller=yes
#endif

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

#if PACKAGE_TYPE == "plugin"
[Components]
Name: "plugin"; Description: "AutoCAD Plant 3D 插件 (2019-2027 双框架自动适配)"; Types: full compact custom; Flags: fixed
Name: "scripts"; Description: "内置通用扩展构件脚本库 pyscripts (安装后释放到 %LOCALAPPDATA%\P3dPyPad\pyscripts)"; Types: full compact custom
Name: "catalog"; Description: "通用自定义扩展元件库与等级库 (供插件【一键部署】自动导入当前项目)"; Types: full compact custom
#endif

[Files]
#if PACKAGE_TYPE == "plugin"
; 部署到 AutoCAD 2019-2027 全版本默认扫描且受 SECURELOAD 信任的 Program Files 插件目录
Source: "app_icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "PackageContents.xml"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ReleaseDir}\2019-2024\P3dPyPad.dll"; DestDir: "{app}\Contents\2019-2024"; Flags: ignoreversion
Source: "{#ReleaseDir}\2019-2024\ICSharpCode.AvalonEdit.dll"; DestDir: "{app}\Contents\2019-2024"; Flags: ignoreversion
Source: "{#ReleaseDir}\2019-2024\Resources\*"; DestDir: "{app}\Contents\2019-2024\Resources"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#ReleaseDir}\2025-2027\P3dPyPad.dll"; DestDir: "{app}\Contents\2025-2027"; Flags: ignoreversion
Source: "{#ReleaseDir}\2025-2027\P3dPyPad.deps.json"; DestDir: "{app}\Contents\2025-2027"; Flags: ignoreversion skipifsourcedoesntexist
Source: "{#ReleaseDir}\2025-2027\ICSharpCode.AvalonEdit.dll"; DestDir: "{app}\Contents\2025-2027"; Flags: ignoreversion
Source: "{#ReleaseDir}\2025-2027\Resources\*"; DestDir: "{app}\Contents\2025-2027\Resources"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#ReleaseDir}\2025-2027\Resources\*"; DestDir: "{app}\Contents\Resources"; Flags: ignoreversion recursesubdirs createallsubdirs
; 脚本库与扩展库母本先装入机级目录，安装收尾由 [Code] 同步至 %LOCALAPPDATA%\P3dPyPad\
; 注意：_libs 已单独暂存并打包到 Contents\catalog 与 Contents\specs，必须排除避免 101MB 双份重复打包
Source: "{#PyScriptsSrcDir}\*"; DestDir: "{app}\Contents\pyscripts"; Excludes: "_libs,_libs\*,system_defaults,system_defaults\*,_benchmarks,_benchmarks\*,cad_renders,cad_renders\*,__pycache__,*\__pycache__\*,*.pyc"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Components: scripts
Source: "output\catalog\*"; DestDir: "{app}\Contents\catalog"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Components: catalog
Source: "output\specs\*"; DestDir: "{app}\Contents\specs"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Components: catalog
#endif

[Registry]
#if PACKAGE_TYPE == "plugin"
Root: HKLM; Subkey: "Software\Autodesk\AutoCAD\ApplicationPlugins\P3dPyPad"; ValueType: string; ValueName: "Name"; ValueData: "{#MyAppName}"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\Autodesk\AutoCAD\ApplicationPlugins\P3dPyPad"; ValueType: string; ValueName: "Version"; ValueData: "{#MyAppVersion}"; Flags: uninsdeletekey
Root: HKLM; Subkey: "Software\Autodesk\AutoCAD\ApplicationPlugins\P3dPyPad"; ValueType: string; ValueName: "BundlePath"; ValueData: "{#CanonicalBundleDir}"; Flags: uninsdeletekey
#endif

[UninstallDelete]
#if PACKAGE_TYPE == "plugin"
Type: filesandordirs; Name: "{app}"
Type: filesandordirs; Name: "{commonappdata}\Autodesk\ApplicationPlugins\P3dPyPad.bundle"
#endif

[Code]
#if PACKAGE_TYPE == "plugin"
const
  DRIVE_FIXED  = 3;
  DRIVE_REMOTE = 4;

function GetLogicalDrives: DWORD;
  external 'GetLogicalDrives@kernel32.dll stdcall';

function GetDriveTypeW(lpRootPathName: string): UINT;
  external 'GetDriveTypeW@kernel32.dll stdcall';

// 递归复制目录并记录相对文件路径（用于在 ssPostInstall 按清单差集同步到当前用户可写目录）
procedure CopyDirectoryRecursiveWithManifest(const SrcDir, DstDir, RelPrefix: String; NewFiles: TStringList);
var
  FindRec: TFindRec;
  SrcPath, DstPath, RelPath: String;
begin
  if not DirExists(SrcDir) then Exit;
  if not DirExists(DstDir) then
    ForceDirectories(DstDir);

  if FindFirst(AddBackslash(SrcDir) + '*', FindRec) then
  begin
    try
      repeat
        if (FindRec.Name <> '.') and (FindRec.Name <> '..') then
        begin
          SrcPath := AddBackslash(SrcDir) + FindRec.Name;
          DstPath := AddBackslash(DstDir) + FindRec.Name;
          if RelPrefix = '' then
            RelPath := FindRec.Name
          else
            RelPath := RelPrefix + '\' + FindRec.Name;
          if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
            CopyDirectoryRecursiveWithManifest(SrcPath, DstPath, RelPath, NewFiles)
          else
          begin
            if FileCopy(SrcPath, DstPath, False) then
              NewFiles.Add(RelPath);
          end;
        end;
      until not FindNext(FindRec);
    finally
      FindClose(FindRec);
    end;
  end;
end;

// 向上逐级清理空目录（RemoveDir 仅删除空目录，绝不误删用户自建文件）
procedure RemoveEmptyParentDirs(const FilePath, StopRoot: String);
var
  CurDir, NormStop: String;
begin
  NormStop := RemoveBackslashUnlessRoot(StopRoot);
  CurDir := RemoveBackslashUnlessRoot(ExtractFileDir(FilePath));
  while (CurDir <> '') and (CompareText(CurDir, NormStop) <> 0) and (Length(CurDir) > Length(NormStop)) do
  begin
    if not RemoveDir(CurDir) then Break;
    CurDir := RemoveBackslashUnlessRoot(ExtractFileDir(CurDir));
  end;
end;

// 按清单差集安全同步受管目录：只删除「旧版清单有、新版清单无」的官方文件，绝不触碰用户自建文件
procedure SyncManagedDirectory(const SrcDir, DstDir, ManifestPath: String);
var
  NewFiles, OldFiles: TStringList;
  I, Idx: Integer;
  RelPath, OldFullPath: String;
begin
  if not DirExists(SrcDir) then Exit;
  NewFiles := TStringList.Create;
  OldFiles := TStringList.Create;
  try
    NewFiles.Sorted := True;
    NewFiles.Duplicates := dupIgnore;
    CopyDirectoryRecursiveWithManifest(SrcDir, DstDir, '', NewFiles);

    if FileExists(ManifestPath) then
    begin
      OldFiles.LoadFromFile(ManifestPath);
      for I := 0 to OldFiles.Count - 1 do
      begin
        RelPath := Trim(OldFiles[I]);
        if RelPath = '' then Continue;
        if not NewFiles.Find(RelPath, Idx) then
        begin
          OldFullPath := AddBackslash(DstDir) + RelPath;
          if FileExists(OldFullPath) then
          begin
            DeleteFile(OldFullPath);
            RemoveEmptyParentDirs(OldFullPath, DstDir);
          end;
        end;
      end;
    end;

    ForceDirectories(ExtractFileDir(ManifestPath));
    NewFiles.SaveToFile(ManifestPath);
  finally
    OldFiles.Free;
    NewFiles.Free;
  end;
end;

// 将内置化工脚本库同步释放到 %LOCALAPPDATA%\P3dPyPad\pyscripts，供 PYPAD 与设计师直接打开编辑
procedure SyncPyScriptsToUserWritableDir;
var
  MasterDir, CatDir, SpecDir, LocalAppDataDir, UserRoot: String;
begin
  LocalAppDataDir := Trim(GetEnv('LOCALAPPDATA'));
  if LocalAppDataDir = '' then
    LocalAppDataDir := ExpandConstant('{localappdata}');
  if LocalAppDataDir = '' then Exit;

  UserRoot := AddBackslash(LocalAppDataDir) + 'P3dPyPad';

  if WizardIsComponentSelected('scripts') then
  begin
    MasterDir := ExpandConstant('{app}\Contents\pyscripts');
    if DirExists(MasterDir) then
      SyncManagedDirectory(MasterDir, UserRoot + '\pyscripts', UserRoot + '\.manifest_pyscripts.txt');
  end;

  if WizardIsComponentSelected('catalog') then
  begin
    CatDir := ExpandConstant('{app}\Contents\catalog');
    if DirExists(CatDir) then
      SyncManagedDirectory(CatDir, UserRoot + '\catalog', UserRoot + '\.manifest_catalog.txt');
    SpecDir := ExpandConstant('{app}\Contents\specs');
    if DirExists(SpecDir) then
      SyncManagedDirectory(SpecDir, UserRoot + '\specs', UserRoot + '\.manifest_specs.txt');
  end;
end;

// 清理当前用户 AppData 下的旧版插件副本（放在 [Code] 中执行，消除 ISCC admin + per-user 警告）
procedure CleanLegacyUserBundle;
var
  AppDataDir, LegacyBundle: String;
begin
  AppDataDir := Trim(GetEnv('APPDATA'));
  if AppDataDir = '' then
    AppDataDir := ExpandConstant('{userappdata}');
  if AppDataDir = '' then Exit;

  LegacyBundle := AddBackslash(AppDataDir) + 'Autodesk\ApplicationPlugins\P3dPyPad.bundle';
  if DirExists(LegacyBundle) then
    DelTree(LegacyBundle, True, True, True);
end;

// 检测 AutoCAD 是否正在运行，提醒用户先保存图纸并关闭，防止覆盖 DLL 失败
function IsAutoCadRunning: Boolean;
var
  WbemLocator, WbemServices, Processes: Variant;
begin
  Result := False;
  try
    WbemLocator := CreateOleObject('WbemScripting.SWbemLocator');
    WbemServices := WbemLocator.ConnectServer('.', 'root\CIMV2');
    Processes := WbemServices.ExecQuery('SELECT Name FROM Win32_Process WHERE Name = "acad.exe"');
    Result := (Processes.Count > 0);
  except
    Result := False;
  end;
end;

function InitializeSetup: Boolean;
begin
  Result := True;
  if not WizardSilent then
  begin
    if MsgBox(
      '重要提示：P3dPyPad v{#MyAppVersion} 已对元件库与等级库进行了全面梳理与重构' + #13#10 +
      '（拆分/合并并调整了部分库名与结构）。' + #13#10#13#10 +
      '虽然安装与一键部署会自动备份将被覆盖的文件，但仍可能影响旧项目引用或自定义修改。' + #13#10 +
      '请务必提前自行备份现有项目、Piping.dcf、Spec Sheets 及自定义脚本后再继续。' + #13#10#13#10 +
      '说明：本项目初衷是降低参数化难度而非维护库，后续不再增加新库，将继续维护插件本身功能，精力有限，为爱发电。' + #13#10#13#10 +
      '是否已了解风险并继续安装？',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDNO then
    begin
      Result := False;
      Exit;
    end;
  end;
  if (not WizardSilent) and IsAutoCadRunning then
  begin
    if MsgBox(
      '检测到 AutoCAD / Plant 3D (acad.exe) 正在运行。' + #13#10 +
      '继续覆盖安装可能导致插件 DLL 被占用或新版本无法立即生效。' + #13#10#13#10 +
      '建议先保存图纸并完全关闭 AutoCAD Plant 3D，再点击“是”继续，或点击“否”退出安装向导。',
      mbConfirmation, MB_YESNO) = IDNO then
    begin
      Result := False;
    end;
  end;
end;

// 清理 AutoCAD 各版本注册表中的旧版 Loaded / Applications 缓存，强制下次启动重新解析最新 Bundle
procedure CleanStaleAutoCadRegistryCache;
var
  Releases, Products, LoadedKeys: TArrayOfString;
  I, J, K: Integer;
  AcadRoot, RelPath, ProdPath, LoadedPath, KeyName: String;
begin
  AcadRoot := 'Software\Autodesk\AutoCAD';
  if not RegGetSubkeyNames(HKCU, AcadRoot, Releases) then Exit;

  for I := 0 to GetArrayLength(Releases) - 1 do
  begin
    RelPath := AcadRoot + '\' + Releases[I];
    if RegGetSubkeyNames(HKCU, RelPath, Products) then
    begin
      for J := 0 to GetArrayLength(Products) - 1 do
      begin
        ProdPath := RelPath + '\' + Products[J];
        RegDeleteKeyIncludingSubkeys(HKCU, ProdPath + '\Applications\P3dPyPad');

        LoadedPath := ProdPath + '\Loaded';
        if RegGetSubkeyNames(HKCU, LoadedPath, LoadedKeys) then
        begin
          for K := 0 to GetArrayLength(LoadedKeys) - 1 do
          begin
            KeyName := Uppercase(LoadedKeys[K]);
            if Pos('P3DPYPAD.BUNDLE', KeyName) > 0 then
              RegDeleteKeyIncludingSubkeys(HKCU, LoadedPath + '\' + LoadedKeys[K]);
          end;
        end;
      end;
    end;
  end;
end;

// 以无 BOM 纯 ASCII 写入 variants.map，写入前自动备份 .bak
procedure RegisterShellInMap(const ScriptsDir: String);
var
  MapPath, BackupPath: String;
  Lines: TArrayOfString;
  I, Len: Integer;
  Found: Boolean;
begin
  if not DirExists(ScriptsDir) then Exit;
  MapPath := ScriptsDir + '\variants.map';
  BackupPath := ScriptsDir + '\variants.map.bak';
  Found := False;
  if FileExists(MapPath) and LoadStringsFromFile(MapPath, Lines) then
  begin
    if not FileExists(BackupPath) then
      FileCopy(MapPath, BackupPath, False);
    for I := 0 to GetArrayLength(Lines) - 1 do
    begin
      if Pos('DEV_PROXY=', Trim(Lines[I])) = 1 then
      begin
        Found := True;
        Break;
      end;
    end;
    if not Found then
    begin
      Len := GetArrayLength(Lines);
      SetArrayLength(Lines, Len + 1);
      Lines[Len] := 'DEV_PROXY=DEV_PROXY';
      SaveStringsToFile(MapPath, Lines, False);
    end;
  end
  else if not FileExists(MapPath) then
  begin
    SetArrayLength(Lines, 1);
    Lines[0] := 'DEV_PROXY=DEV_PROXY';
    SaveStringsToFile(MapPath, Lines, False);
  end;
end;

procedure DeployProxyToContentDir(const CPakCommon, SourceProxy: String);
var
  TargetDir, TargetProxy: String;
begin
  if not DirExists(CPakCommon) then Exit;
  TargetDir := CPakCommon + '\CustomScripts';
  if not DirExists(TargetDir) then
    ForceDirectories(TargetDir);
  if FileExists(SourceProxy) then
  begin
    TargetProxy := TargetDir + '\DEV_PROXY.py';
    FileCopy(SourceProxy, TargetProxy, True);
  end;
  RegisterShellInMap(TargetDir);
end;

// 枚举本机真实存在的本地固定盘与网络盘（不再硬编码 C~F），并优先支持 PLANT3D_CONTENT_DIR
procedure DeployProxyToAllInstalledPlant3D;
var
  Years: array of String;
  BitMask: DWORD;
  BitIndex, Y: Integer;
  DriveRoot, EnvContent, CPakCommon, SourceProxy: String;
  DriveType: UINT;
begin
  Years := ['2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019'];
  SourceProxy := ExpandConstant('{#CanonicalBundleDir}\Contents\Resources\DEV_PROXY.py');
  if not FileExists(SourceProxy) then
    SourceProxy := ExpandConstant('{app}\Contents\Resources\DEV_PROXY.py');

  // 1. 优先处理环境变量 PLANT3D_CONTENT_DIR
  EnvContent := Trim(GetEnv('PLANT3D_CONTENT_DIR'));
  if (EnvContent <> '') and DirExists(EnvContent) then
    DeployProxyToContentDir(EnvContent, SourceProxy);

  // 2. 动态枚举系统真实存在的就绪驱动器
  BitMask := GetLogicalDrives;
  for BitIndex := 0 to 25 do
  begin
    if (BitMask and (1 shl BitIndex)) <> 0 then
    begin
      DriveRoot := Chr(Ord('A') + BitIndex) + ':\';
      DriveType := GetDriveTypeW(DriveRoot);
      if (DriveType = DRIVE_FIXED) or (DriveType = DRIVE_REMOTE) then
      begin
        for Y := 0 to GetArrayLength(Years) - 1 do
        begin
          CPakCommon := DriveRoot + 'AutoCAD Plant 3D ' + Years[Y] + ' Content\CPak Common';
          if DirExists(CPakCommon) then
            DeployProxyToContentDir(CPakCommon, SourceProxy);
        end;
      end;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    CleanLegacyUserBundle;
    CleanStaleAutoCadRegistryCache;
  end
  else if CurStep = ssPostInstall then
  begin
    DeployProxyToAllInstalledPlant3D;
    SyncPyScriptsToUserWritableDir;
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then
  begin
    WizardForm.FinishedLabel.Caption :=
      WizardForm.FinishedLabel.Caption + #13#10#13#10 +
      '重要提示：请完全退出并重新启动 AutoCAD Plant 3D，使热更新代理 (variants.map) 与插件生效。' + #13#10 +
      '1) 在 Plant 3D 中点击顶部「参数化构件」->「脚本测试」(或输入 PYPAD) 即可开始使用；' + #13#10 +
      '2) 内置化工脚本库已释放到 %LOCALAPPDATA%\P3dPyPad\pyscripts，可直接打开选用；' + #13#10 +
      '3) 升级用户请在打开工程项目后重新执行一次「一键部署」(PYDEPLOY)，再完全退出并重启 AutoCAD Plant 3D 以更新库文件。';
  end;
end;

// 从单个 CustomScripts 目录移除热更新代理并还原 variants.map（优先使用安装前备份 variants.map.bak）
procedure RestoreProxyInContentDir(const CPakCommon: String);
var
  ScriptsDir, MapPath, BackupPath, LineText: String;
  Lines, Kept: TArrayOfString;
  I, KeptCount: Integer;
begin
  if not DirExists(CPakCommon) then Exit;
  ScriptsDir := CPakCommon + '\CustomScripts';
  if not DirExists(ScriptsDir) then Exit;

  if FileExists(ScriptsDir + '\DEV_PROXY.py') then DeleteFile(ScriptsDir + '\DEV_PROXY.py');
  if FileExists(ScriptsDir + '\DEV_PROXY.pyc') then DeleteFile(ScriptsDir + '\DEV_PROXY.pyc');
  if FileExists(ScriptsDir + '\dev_reload.txt') then DeleteFile(ScriptsDir + '\dev_reload.txt');
  if FileExists(ScriptsDir + '\dev_rev.txt') then DeleteFile(ScriptsDir + '\dev_rev.txt');

  MapPath := ScriptsDir + '\variants.map';
  BackupPath := ScriptsDir + '\variants.map.bak';
  if FileExists(BackupPath) then
  begin
    if FileCopy(BackupPath, MapPath, False) then
      DeleteFile(BackupPath);
    Exit;
  end;

  if FileExists(MapPath) and LoadStringsFromFile(MapPath, Lines) then
  begin
    KeptCount := 0;
    SetArrayLength(Kept, GetArrayLength(Lines));
    for I := 0 to GetArrayLength(Lines) - 1 do
    begin
      LineText := Trim(Lines[I]);
      if Pos('DEV_PROXY=', LineText) <> 1 then
      begin
        Kept[KeptCount] := Lines[I];
        KeptCount := KeptCount + 1;
      end;
    end;
    SetArrayLength(Kept, KeptCount);
    if KeptCount = 0 then
      DeleteFile(MapPath)
    else
      SaveStringsToFile(MapPath, Kept, False);
  end;
end;

// 枚举本机所有已安装的 Plant 3D 内容目录并还原 DEV_PROXY 与 variants.map
procedure RestoreProxyInAllInstalledPlant3D;
var
  Years: array of String;
  BitMask: DWORD;
  BitIndex, Y: Integer;
  DriveRoot, EnvContent, CPakCommon: String;
  DriveType: UINT;
begin
  Years := ['2027', '2026', '2025', '2024', '2023', '2022', '2021', '2020', '2019'];

  EnvContent := Trim(GetEnv('PLANT3D_CONTENT_DIR'));
  if (EnvContent <> '') and DirExists(EnvContent) then
    RestoreProxyInContentDir(EnvContent);

  BitMask := GetLogicalDrives;
  for BitIndex := 0 to 25 do
  begin
    if (BitMask and (1 shl BitIndex)) <> 0 then
    begin
      DriveRoot := Chr(Ord('A') + BitIndex) + ':\';
      DriveType := GetDriveTypeW(DriveRoot);
      if (DriveType = DRIVE_FIXED) or (DriveType = DRIVE_REMOTE) then
      begin
        for Y := 0 to GetArrayLength(Years) - 1 do
        begin
          CPakCommon := DriveRoot + 'AutoCAD Plant 3D ' + Years[Y] + ' Content\CPak Common';
          if DirExists(CPakCommon) then
            RestoreProxyInContentDir(CPakCommon);
        end;
      end;
    end;
  end;
end;

// 按 PYDEPLOY 写入的部署快照（manifest.tsv）无损还原被覆盖原文件、删除新增文件与空目录
procedure RollbackDeploySnapshot;
var
  ManifestPath, Line, Kind, Rest, TargetPath, BackupPath, ParentDir: String;
  Lines, CreatedDirs: TArrayOfString;
  I, Tab1, Tab2, DirCount: Integer;
begin
  ManifestPath := ExpandConstant('{localappdata}\P3dPyPad\deploy_backup\manifest.tsv');
  if not FileExists(ManifestPath) then Exit;
  if not LoadStringsFromFile(ManifestPath, Lines) then Exit;

  DirCount := 0;
  SetArrayLength(CreatedDirs, GetArrayLength(Lines));

  for I := 0 to GetArrayLength(Lines) - 1 do
  begin
    Line := Lines[I];
    Tab1 := Pos(Chr(9), Line);
    if Tab1 <= 1 then Continue;
    Kind := Trim(Copy(Line, 1, Tab1 - 1));
    Rest := Copy(Line, Tab1 + 1, Length(Line) - Tab1);

    if Kind = 'FILE_BACKUP' then
    begin
      Tab2 := Pos(Chr(9), Rest);
      if Tab2 > 1 then
      begin
        TargetPath := Trim(Copy(Rest, 1, Tab2 - 1));
        BackupPath := Trim(Copy(Rest, Tab2 + 1, Length(Rest) - Tab2));
        if (TargetPath <> '') and FileExists(BackupPath) then
        begin
          ParentDir := ExtractFileDir(TargetPath);
          if (ParentDir <> '') and (not DirExists(ParentDir)) then
            ForceDirectories(ParentDir);
          FileCopy(BackupPath, TargetPath, False);
        end;
      end;
    end
    else if Kind = 'FILE_CREATED' then
    begin
      TargetPath := Trim(Rest);
      if (TargetPath <> '') and FileExists(TargetPath) then
        DeleteFile(TargetPath);
    end
    else if Kind = 'DIR_CREATED' then
    begin
      TargetPath := Trim(Rest);
      if TargetPath <> '' then
      begin
        CreatedDirs[DirCount] := TargetPath;
        DirCount := DirCount + 1;
      end;
    end;
  end;

  // 逆序清理新增空目录（RemoveDir 仅删除空目录，绝不误删用户自建文件）
  for I := DirCount - 1 downto 0 do
  begin
    if DirExists(CreatedDirs[I]) then
      RemoveDir(CreatedDirs[I]);
  end;
end;

// 卸载后恢复 Plant 3D 至安装前状态
procedure RestorePlant3DToPreInstallState;
var
  LocalDataDir: String;
begin
  RollbackDeploySnapshot;
  RestoreProxyInAllInstalledPlant3D;
  LocalDataDir := ExpandConstant('{localappdata}\P3dPyPad');
  if DirExists(LocalDataDir) then
    DelTree(LocalDataDir, True, True, True);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ShouldRestore: Boolean;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    ShouldRestore := UninstallSilent;
    if not ShouldRestore then
    begin
      ShouldRestore := MsgBox(
        '是否同时恢复 AutoCAD Plant 3D 至安装前状态？' + #13#10#13#10 +
        '选择“是”将按部署快照还原被修改的文件（含 variants.map）、' +
        '清理本插件释放的脚本/设备/元件库及本地缓存目录，不会影响您原有的任何文件。',
        mbConfirmation, MB_YESNO) = IDYES;
    end;
    if ShouldRestore then
      RestorePlant3DToPreInstallState;
    CleanLegacyUserBundle;
    CleanStaleAutoCadRegistryCache;
  end;
end;
#endif
