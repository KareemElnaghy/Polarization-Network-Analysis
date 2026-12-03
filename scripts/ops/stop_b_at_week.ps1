# Josh 2026-12-04, approved by Yasmina: stop B labelling cleanly once B full week -Week completes; do not start the next week. Then stop the model server and verify.
param([string]$Week = '2016-01-04')
$repo = 'C:\Users\admin\Desktop\SNA\Polarization-Network-Analysis'; Set-Location $repo
$ops = "$repo\results\ops"; $log = "$ops\stop_b.log"; $lab = "$repo\results\labelling_v3"
function Log($m) { Add-Content -Encoding utf8 $log "$(Get-Date -f 'yyyy-MM-dd HH:mm:ss') $m" }
function BProcs { wsl -d Ubuntu-24.04 -- sh -c "pgrep -f '[r]un_b_full|[w]atch_b_full|[c]hain_b_full'" }
$marker = "$lab\markers\${Week}__B__full.json"
Log "armed: waiting for week $Week to finish"
while (-not (Test-Path $marker)) { if (Test-Path "$ops\CANCEL_B_STOP") { Log "cancelled"; exit 0 }; Start-Sleep 2 }
Set-Content "$lab\STOP_B_full" "approved early stop after week $Week (Yasmina 4 Dec)"
Log "marker seen; STOP_B_full written"
$end = (Get-Date).AddMinutes(10)
while ((Get-Date) -lt $end -and (BProcs)) { Start-Sleep 5 }
Log "B procs after wait: $(@(BProcs).Count)"
$chk = wsl -d Ubuntu-24.04 -- python3 /mnt/c/Users/admin/Desktop/SNA/Polarization-Network-Analysis/scripts/ops/store_check.py full
Log "B store check: $chk"
wsl -d Ubuntu-24.04 -- pkill -f "[v]llm serve"; Start-Sleep 30
if (wsl -d Ubuntu-24.04 -- pgrep -f "[V]LLM::") { wsl -d Ubuntu-24.04 -- pkill -f "[V]LLM::"; Start-Sleep 20 }
$g = nvidia-smi --query-gpu=memory.used,power.draw,utilization.gpu --format=csv,noheader
$v = @(wsl -d Ubuntu-24.04 -- sh -c "pgrep -f '[v]llm serve'").Count
Log "vllm procs: $v; gpu: $g"
@{ finished = (Get-Date -f s); week = $Week; b_procs = @(BProcs).Count; store_check = "$chk"; vllm_procs = $v; gpu = "$g" } | ConvertTo-Json | Set-Content -Encoding utf8 "$ops\b_stop_done.json"
Log "B stopped cleanly"
