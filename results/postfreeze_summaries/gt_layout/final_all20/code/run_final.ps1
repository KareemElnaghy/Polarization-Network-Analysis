# One command: powershell -ExecutionPolicy Bypass -File D:\SNA_final\layout_all20\run_final.ps1 [-Out D:\SNA_final\layout_all20\final_out]
# Final GT layout with every 20% series. POST-FREEZE, EXPLORATORY. ~35-40 min, 1 CPU thread, below-normal priority, reads the sentiment chain's csv read-only (snapshot copy).
param([string]$Out = "D:\SNA_final\layout_all20\final_out")
$py = "D:\analysis_v3\.venv\Scripts\python.exe"; $R = "D:\SNA_final\layout_all20"
$env:PYTHONWARNINGS = "ignore"
& $py -I "$R\code\prep_final_inputs.py"; if ($LASTEXITCODE -ne 0) { throw "prep_final_inputs failed" }
$env:LAYOUT_EXTRA = "$R\final_inputs"; $env:LAYOUT_OUT = $Out
New-Item -ItemType Directory -Force $Out | Out-Null
& $py "$R\code\score_layout_final.py" 2>&1 | Tee-Object -FilePath "$Out\run.log"
"exit code $LASTEXITCODE" | Add-Content "$Out\run.log"
