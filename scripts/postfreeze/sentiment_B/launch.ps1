# Sentiment-B chain launcher (post-freeze, exploratory). Starts run_chain.py fully detached (WMI Win32_Process.Create: no console,
# not tied to any chat/terminal job), BELOW_NORMAL priority. Resumable: rerunning skips finished outputs.
# Usage (PowerShell):  & "C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\results\sentiment_B_e298552ea126\launch.ps1"
$alive = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'sentiment_B_e298552ea126\\code\\run_chain.py' }
if ($alive) { "already running: pid $($alive.ProcessId -join ',')"; exit 0 }
Remove-Item D:\sentiment_B_e298552ea126\STOP -ErrorAction SilentlyContinue
$cmd = '"D:\analysis_v3\.venv\Scripts\pythonw.exe" "C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis\results\sentiment_B_e298552ea126\code\run_chain.py"'
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine = $cmd; CurrentDirectory = 'D:\sentiment_B_e298552ea126'}
"started pid $($r.ProcessId) rc $($r.ReturnValue)"
