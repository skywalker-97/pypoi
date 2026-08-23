' 1. Ye line apne aap detect karegi ki NPM ne file kis PC aur kis folder me install ki hai
Set fso = CreateObject("Scripting.FileSystemObject")
currentDir = fso.GetParentFolderName(WScript.ScriptFullName)

' 2. Command: Pehle us exact folder mein jao, phir python chalao (Quotes ka dhyan rakha gaya hai)
cmdCommand = "/c cd /d """ & currentDir & """ && python pointer.py"

' 3. Admin rights ke sath tool ko background (0) mein silently chala do
Set objShell = CreateObject("Shell.Application")
objShell.ShellExecute "cmd.exe", cmdCommand, "", "runas", 0