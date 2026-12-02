# Sentiment-B status check (read-only).
$hb = Get-Content D:\sentiment_B_e298552ea126\heartbeat.json -Raw | ConvertFrom-Json
"heartbeat $($hb.time)  (now $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))  stage $($hb.stage)  paused: $($hb.paused)  budget $($hb.thread_budget)  RSS $($hb.tree_rss_gb) GB"
"progress: $($hb.progress | ConvertTo-Json -Compress)"
"B rate $($hb.B_rate) (baseline $($hb.B_baseline), week $($hb.B_week))  A rate $($hb.A_rate)  C: $($hb.C_free_gb) GB  D: $($hb.D_free_gb) GB"
$p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'sentiment_B_e298552ea126' }
"processes: $($p.Count)"
Get-Content D:\sentiment_B_e298552ea126\logs\chain.log -Tail 12
