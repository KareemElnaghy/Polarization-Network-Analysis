# Josh 2026-12-02: clean stop of everything on Windows/WSL before a PC restart. Run ONLY when the user says go.
# Ends with "SAFE TO RESTART" or says what failed. Does not restart the PC itself.
$repo='C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis'; Set-Location $repo
$ops="$repo\results\ops"
Set-Content "$ops\RESTART_PENDING" (Get-Date -f s)
Set-Content "$repo\results\labelling_v3\STOP_B_full" "stop for PC restart"
New-Item -ItemType File -Force D:\analysis_v3\rq124_5pct\watch\STOP_INC | Out-Null
Set-Content D:\sentiment_B_e298552ea126\STOP "stop for PC restart"
function Left { Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ? { $_.CommandLine -match 'incwatch\.py|run_chain\.py|final_overnight|spawn_main' } }
function BLeft { wsl -d Ubuntu-24.04 -- sh -c "pgrep -f '[r]un_b_full|[w]atch_b_full|[c]hain_b_full'" }
$end=(Get-Date).AddMinutes(12)
while ((Get-Date) -lt $end -and ((Left) -or (BLeft))) { Start-Sleep 15 }
if (BLeft) { "B labeller still running after 12 min: NOT safe"; exit 1 }
$l=Left
if ($l) { "stopping leftover resumable Python jobs: $($l.ProcessId -join ',')"; $l | % { Stop-Process -Id $_.ProcessId -Force -Confirm:$false -ErrorAction SilentlyContinue } }
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | ? { $_.CommandLine -match 'watchdog_win\.py' } | % { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }
# store check inside WSL (same-OS locking), then stop vLLM and WSL cleanly
$chk = wsl -d Ubuntu-24.04 -- python3 /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/ops/store_check.py full
"B store check: $chk"
wsl -d Ubuntu-24.04 -- pkill -f "[v]llm serve"
Start-Sleep 20
wsl --shutdown
if ("$chk" -notmatch 'quick_check=ok') { "B store check FAILED: tell Josh before restarting"; exit 1 }
"SAFE TO RESTART (the 4080 keeps running; do not log group01 out)"
