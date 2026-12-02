# Josh 2026-12-02: bring the Windows/WSL jobs back after a restart. Acts only if stop_for_restart.ps1 armed it (RESTART_PENDING).
$repo='C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis'; Set-Location $repo
$ops="$repo\results\ops"
if (-not (Test-Path "$ops\RESTART_PENDING")) { "not armed (no RESTART_PENDING): nothing done"; exit 0 }
function Log($m) { Add-Content "$ops\start_after_restart.log" "$(Get-Date -f s) $m" }
Log "start"
if ((Get-Date) -lt (Get-Date '2026-12-04 04:57')) {
  Remove-Item "$repo\results\labelling_v3\STOP_B_full" -ErrorAction SilentlyContinue
  wsl -d Ubuntu-24.04 -- sh -c "cd /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis && setsid nohup sh scripts/labelling_v3/chain_b_full.sh >/dev/null 2>&1 < /dev/null & sleep 20"
  Log "B chain started"
  & "$repo\results\sentiment_B_e298552ea126\launch.ps1" | % { Log "sentiment: $_" }
} else { Log "after cutoff: B and sentiment-B not restarted" }
Remove-Item D:\analysis_v3\rq124_5pct\watch\STOP_INC -ErrorAction SilentlyContinue
Start-Process -WindowStyle Hidden -WorkingDirectory D:\analysis_v3\rq124_5pct -FilePath D:\analysis_v3\.venv\Scripts\pythonw.exe -ArgumentList D:\analysis_v3\rq124_5pct\watch\incwatch.py
Log "incwatch started"
Start-Process -WindowStyle Hidden -FilePath C:\Users\admin\AppData\Local\Programs\Python\Python311\pythonw.exe -ArgumentList D:\SNA_final\_jobs\watchdog_win.py
Log "watchdog started"
Remove-Item "$ops\RESTART_PENDING"
Add-Content D:\SNA_final\reports\SCHEDULER_LOG.md "- $(Get-Date -f 'MM-dd HH:mm') start_after_restart: B chain, sentiment-B, incwatch, watchdog started; throughput check due within 15 min"
Log "done"

