# Josh 2026-12-02: wait for the running B week to finish, then do the clean stop. Does NOT restart the PC.
# Cancel: create results\ops\CANCEL_STOP_WAIT
param([string]$Week='2016-09-12')
$repo='C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis'; Set-Location $repo
$m="$repo\results\labelling_v3\markers\${Week}__B__full.json"
while (-not (Test-Path $m)) {
  if (Test-Path "$repo\results\ops\CANCEL_STOP_WAIT") { exit 0 }
  Start-Sleep 5
}
& "$repo\scripts\ops\stop_for_restart.ps1" *>&1 | Out-File -Encoding utf8 "$repo\results\ops\stop_for_restart.log"
$last = Get-Content "$repo\results\ops\stop_for_restart.log" -Tail 1
msg * /time:36000 "SNA: week $Week finished. Stop result: $last"
