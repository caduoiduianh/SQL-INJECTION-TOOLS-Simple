@echo off
"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\native\powershell\pwsh.exe" -NoProfile -STA -File "%~dp0.venv\issue7\gan.ps1"
if errorlevel 1 pause
