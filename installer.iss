[Setup]
AppId={{8F3C2A10-6B7D-4E5A-9C1F-2D4B7A9E1C35}
AppName=Price Studio
AppVersion=1.0.0
DefaultDirName={autopf}\Price Studio
DefaultGroupName=Price Studio
; per-user install, no admin rights needed
PrivilegesRequired=lowest
OutputDir=installer_output
OutputBaseFilename=PriceStudio-Setup-1.0.0
SetupIconFile=build\icon.ico
UninstallDisplayIcon={app}\PriceStudio.exe
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Files]
Source: "dist\PriceStudio\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Price Studio"; Filename: "{app}\PriceStudio.exe"
Name: "{autodesktop}\Price Studio"; Filename: "{app}\PriceStudio.exe"; Tasks: desktopicon