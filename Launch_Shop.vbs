Option Explicit

Dim objShell, fso, strPath, strBatchFile, strProcess
Set objShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' 1. SETUP PATHS
' Gets the folder where this VBS script is saved
strPath = fso.GetParentFolderName(WScript.ScriptFullName)
objShell.CurrentDirectory = strPath
strBatchFile = "Run_Shop.bat"

' 2. CHECK IF FILES EXIST
' Prevents "Silent Failure" if the batch file was accidentally moved/deleted
If Not fso.FileExists(strBatchFile) Then
    MsgBox "CRITICAL ERROR: " & strBatchFile & " not found in: " & vbCrLf & strPath, 16, "Shop POS System"
    WScript.Quit
End If

' 3. PREVENT MULTIPLE INSTANCES
' Checks if the POS is already running to avoid messy database locks
strProcess = "pythonw.exe"
If IsProcessRunning(strProcess) Then
    Dim ans
    ans = MsgBox("Shop POS appears to be already running." & vbCrLf & "Do you want to launch another window?", 36, "System Alert")
    If ans = 7 Then WScript.Quit ' 7 = No
End If

' 4. LAUNCH SILENTLY
' 0 = Hide window, False = Don't wait for it to finish
On Error Resume Next
objShell.Run "cmd /c " & strBatchFile, 0, False

If Err.Number <> 0 Then
    MsgBox "Failed to launch the system. Error: " & Err.Description, 48, "Launcher Error"
End If

' --- Helper Function ---
Function IsProcessRunning(exeName)
    Dim objWMIService, colProcess
    Set objWMIService = GetObject("winmgmts:{impersonationLevel=impersonate}!\\.\root\cimv2")
    Set colProcess = objWMIService.ExecQuery("Select * from Win32_Process Where Name = '" & exeName & "'")
    IsProcessRunning = colProcess.Count > 0
End Function