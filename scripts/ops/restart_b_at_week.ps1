# Josh 2026-12-02, approved by the user: restart the 16-bit model server + B labelling right after B week -Week completes (not mid-week).
# Records readings before and after, closes desktop apps first, restarts ONCE. If B is still slow afterwards it is left running.
# Cancel while waiting: create results\ops\CANCEL_B_RESTART.   -RecordOnly: write one set of readings and exit.
param([string]$Week = '2016-12-05', [switch]$RecordOnly)
$repo = 'C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis'; Set-Location $repo
$ops = "$repo\results\ops"; $log = "$ops\restart_b.log"; $lab = "$repo\results\labelling_v3"
function Log($m) { Add-Content -Encoding utf8 $log "$(Get-Date -f 'yyyy-MM-dd HH:mm:ss') $m" }
function BProcs { wsl -d Ubuntu-24.04 -- sh -c "pgrep -f '[r]un_b_full|[w]atch_b_full|[c]hain_b_full'" }
function Status { Get-Content "$lab\status_B_full.json" -Raw | ConvertFrom-Json }
function Readings($tag) {
  $g = nvidia-smi --query-gpu=memory.used,memory.total,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max,power.draw,temperature.gpu,utilization.gpu --format=csv,noheader
  Log "[$tag] gpu mem_used,mem_total,pcie_gen,gen_max,width,width_max,power,temp,util: $g"
  foreach ($c in 'Dedicated Usage', 'Shared Usage') {
    $s = (Get-Counter "\GPU Process Memory(*)\$c" -ErrorAction SilentlyContinue).CounterSamples | Where-Object { $_.CookedValue -gt 100MB } | Sort-Object CookedValue -Descending
    $t = ($s | ForEach-Object { if ($_.InstanceName -match 'pid_(\d+)') { "{0}={1:N0}MB" -f (Get-Process -Id ([int]$Matches[1]) -ErrorAction SilentlyContinue).ProcessName, ($_.CookedValue / 1MB) } }) -join ', '
    Log "[$tag] $c (processes over 100 MB): $t"
  }
  try { $b = Status; Log "[$tag] B state=$($b.state) week=$($b.current_week) left=$($b.left) calls_per_s_10min=$($b.calls_per_s_10min) updated=$($b.updated)" } catch { Log "[$tag] B status unreadable" }
  $w = @(Get-WinEvent -FilterHashtable @{LogName = 'System'; ProviderName = 'Microsoft-Windows-WHEA-Logger'; StartTime = (Get-Date).Date } -ErrorAction SilentlyContinue)
  Log "[$tag] WHEA corrected hardware errors today: $($w.Count); latest $(if ($w.Count) { $w[0].TimeCreated.ToString('HH:mm:ss') })"
  $m = wsl -d Ubuntu-24.04 -- sh /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/ops/vllm_rate.sh
  $v = "$m".Trim() -split '\s+'
  if ($v.Count -eq 4) { Log ("[$tag] vLLM over 60 s: {0:N0} prompt tokens/s, {1:N1} requests/s" -f (([double]$v[2] - [double]$v[0]) / 60), (([double]$v[3] - [double]$v[1]) / 60)) } else { Log "[$tag] vLLM metrics unavailable" }
}
if ($RecordOnly) { Readings 'slow, mid-week'; exit 0 }

$marker = "$lab\markers\${Week}__B__full.json"
Log "armed: waiting for week $Week to finish"
while (-not (Test-Path $marker)) {
  if (Test-Path "$ops\CANCEL_B_RESTART") { Log "cancelled"; exit 0 }
  if ((Get-Date) -gt (Get-Date '2026-12-03 03:00')) { Log "week not finished by 03:00 Thu: no restart"; exit 1 }
  Start-Sleep 2
}
Set-Content "$lab\STOP_B_full" "approved model server restart after week $Week"
Log "week $Week marker seen; STOP_B_full written"
$end = (Get-Date).AddMinutes(10)
while ((Get-Date) -lt $end -and (BProcs)) { Start-Sleep 10 }
if (BProcs) { Log "B processes still running after 10 min: NOT restarting; STOP file removed"; Remove-Item "$lab\STOP_B_full"; exit 1 }
$chk = wsl -d Ubuntu-24.04 -- python3 /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/ops/store_check.py full
Log "B store check: $chk"
if ("$chk" -notmatch 'quick_check=ok') { Log "store check failed: B left stopped, tell the user"; exit 1 }
Readings 'before restart, B stopped, apps open'

# ---- close desktop apps (VS Code, RustDesk, explorer and dwm are left alone)
$ad = @("C:\ProgramData\AnyDesk\ad_svc.trace", "$env:APPDATA\AnyDesk\ad.trace") | Where-Object { (Test-Path $_) -and (Get-Item $_).LastWriteTime -gt (Get-Date).AddMinutes(-30) }
$names = @('chrome', 'SystemSettings')
if ($ad) { Log "AnyDesk logged activity in the last 30 min: left open" } else { $names += 'AnyDesk'; Log "AnyDesk: no activity in 30 min, closing its window (service keeps running)" }
foreach ($n in $names) { Get-Process $n -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object { $ok = $_.CloseMainWindow(); Log "close window $n ($($_.Id)): $ok" } }
foreach ($n in 'EADesktop', 'EACefSubProcess', 'copilotapp', 'copilotapphost', 'PhoneExperienceHost') {
  $p = @(Get-Process $n -ErrorAction SilentlyContinue); if ($p.Count) { $p | Stop-Process -Force -Confirm:$false -ErrorAction SilentlyContinue; Log "stopped background app $n ($($p.Count))" }
}
Start-Sleep 30

# ---- restart the server once
wsl -d Ubuntu-24.04 -- pkill -f "[v]llm serve"
Start-Sleep 30
if (wsl -d Ubuntu-24.04 -- pgrep -f "[V]LLM::") { wsl -d Ubuntu-24.04 -- pkill -f "[V]LLM::"; Start-Sleep 20 }
Readings 'server stopped, apps closed'
Remove-Item "$lab\STOP_B_full"
wsl -d Ubuntu-24.04 -- sh -c "cd /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis && setsid nohup sh scripts/labelling_v3/chain_b_full.sh >/dev/null 2>&1 < /dev/null & sleep 20"
Log "B chain started (its watcher starts the server)"
Start-Sleep 360
$a = Status; $t0 = Get-Date
Readings 'about 7 min after restart'
Start-Sleep 420
$b = Status
$rate = if ($a.current_week -eq $b.current_week) { ($a.left - $b.left) / ((Get-Date) - $t0).TotalSeconds } else { -1 }
Readings 'about 15 min after restart'
$res = [ordered]@{ finished = (Get-Date -f s); week = $b.current_week; state = $b.state; calls_per_s_10min = $b.calls_per_s_10min; rate_over_last_8_min = [math]::Round($rate, 2); back_above_14_2 = ($b.calls_per_s_10min -ge 14.2) }
$res | ConvertTo-Json | Set-Content -Encoding utf8 "$ops\restart_b_result.json"
Log "result: $($res | ConvertTo-Json -Compress). No further restarts."
