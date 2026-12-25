; Inno Setup recipe. Run through tools/package.py --installer, which passes Version and Root.
#ifndef Version
  #error Run tools/package.py --installer instead of compiling this file directly
#endif

[Setup]
; Never change AppId: it is how an update finds the installed version.
AppId={{B7C5D0A4-3E63-4B52-9F2B-6B0C1B0A8E57}
AppName=Bóc Băng
AppVersion={#Version}
AppVerName=Bóc Băng {#Version}
AppPublisher=HZhalex
AppPublisherURL=https://github.com/HZhalex/bocbang
; Installs for the current user, so no administrator password is needed.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\BocBang
; One page with one button and nothing to decide. LICENSE and NOTICE are installed as files.
DisableDirPage=yes
DisableProgramGroupPage=yes
DefaultGroupName=Bóc Băng
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
SetupIconFile={#Root}\apps\desktop\packaging\bocbang.ico
UninstallDisplayIcon={app}\BocBang.exe
OutputDir={#Root}\dist
OutputBaseFilename=BocBang-Setup-{#Version}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "vi"; MessagesFile: "compiler:Default.isl"

[LangOptions]
LanguageName=Tiếng Việt
LanguageID=$042A

; Inno Setup has no Vietnamese translation. These are the messages a user can meet here.
[Messages]
SetupAppTitle=Cài đặt
SetupWindowTitle=Cài đặt %1
UninstallAppTitle=Gỡ cài đặt
UninstallAppFullTitle=Gỡ %1
InformationTitle=Thông báo
ConfirmTitle=Xác nhận
ErrorTitle=Lỗi
SetupAlreadyRunning=Cửa sổ cài đặt đang mở rồi.
OnlyOnTheseArchitectures=Bóc Băng cần Windows 64-bit nên không cài được trên máy này.
WinVersionTooLowError=Bóc Băng cần Windows 10 bản 1809 trở lên.
WizardReady=Cài Bóc Băng
ReadyLabel1=Bóc Băng sẽ được cài vào máy của bạn, không cần mật khẩu quản trị.
ReadyLabel2a=Bấm Cài đặt để bắt đầu.
ReadyLabel2b=Bấm Cài đặt để bắt đầu.
DiskSpaceWarningTitle=Ổ đĩa không đủ chỗ
DiskSpaceWarning=Cần trống %1 KB nhưng ổ đĩa chỉ còn %2 KB.%n%nBạn vẫn muốn tiếp tục?
WizardPreparing=Chuẩn bị cài đặt
PreparingDesc=Đang chuẩn bị cài [name] vào máy.
ApplicationsFound=Các chương trình sau đang dùng file cần cập nhật. Nên để trình cài đặt tự đóng chúng.
ApplicationsFound2=Các chương trình sau đang dùng file cần cập nhật. Nên để trình cài đặt tự đóng chúng, cài xong sẽ mở lại.
CloseApplications=&Tự đóng các chương trình này
DontCloseApplications=&Không đóng
ErrorCloseApplications=Chưa đóng được hết các chương trình. Hãy tự đóng Bóc Băng rồi tiếp tục.
WizardInstalling=Đang cài đặt
InstallingLabel=Chờ một chút, Bóc Băng đang được cài vào máy.
StatusClosingApplications=Đang đóng chương trình...
StatusCreateDirs=Đang tạo thư mục...
StatusExtractFiles=Đang chép file...
StatusCreateIcons=Đang tạo biểu tượng...
StatusCreateRegistryEntries=Đang ghi thông tin cài đặt...
StatusSavingUninstall=Đang ghi thông tin để gỡ sau này...
StatusRunProgram=Sắp xong...
StatusRestartingApplications=Đang mở lại chương trình...
StatusRollback=Đang trả máy về như cũ...
SetupAborted=Chưa cài xong. Hãy xử lý lỗi vừa hiện rồi cài lại.
FinishedHeadingLabel=Đã cài xong Bóc Băng
FinishedLabel=Lần sau, mở Bóc Băng từ biểu tượng trên màn hình hoặc trong Start.
FinishedLabelNoIcons=Lần sau, mở Bóc Băng từ Start.
ClickFinish=Lần mở đầu, ứng dụng tải bộ nhận giọng nói (1,4 GB) nên cần có mạng.
ButtonNext=&Tiếp
ButtonBack=&Lùi
ButtonInstall=&Cài đặt
ButtonFinish=&Xong
ButtonCancel=Huỷ
ExitSetupTitle=Dừng cài đặt
ExitSetupMessage=Bóc Băng chưa được cài xong. Bạn muốn dừng?
ConfirmUninstall=Bạn muốn gỡ %1 khỏi máy?
WizardUninstalling=Đang gỡ cài đặt
StatusUninstalling=Đang gỡ %1...
UninstallStatusLabel=Chờ một chút, %1 đang được gỡ khỏi máy.
UninstalledAll=Đã gỡ %1 khỏi máy.
UninstalledMost=Đã gỡ %1. Còn vài file không xoá được, bạn có thể tự xoá.

[InstallDelete]
; Files from an older version must not mix with the new ones.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Root}\dist\BocBang\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\Bóc Băng"; Filename: "{app}\BocBang.exe"
Name: "{autodesktop}\Bóc Băng"; Filename: "{app}\BocBang.exe"

[Run]
Filename: "{app}\BocBang.exe"; Description: "Mở Bóc Băng ngay"; Flags: nowait postinstall skipifsilent

[Code]
{ The model is 1.4 GB, so uninstalling offers to remove it. The user's text is in the same folder. }
procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and not UninstallSilent then
    if MsgBox('Xoá luôn bộ nhận giọng nói (1,4 GB) và các văn bản đã bóc?' + #13#10 +
      'Nếu định cài lại thì chọn No (Không).', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\BocBang'), True, True, True);
end;
