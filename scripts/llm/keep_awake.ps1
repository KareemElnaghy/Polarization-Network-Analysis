# Keep Windows from sleeping while the overnight labelling chain runs (no admin, no power-plan change): SetThreadExecutionState with
# ES_CONTINUOUS | ES_SYSTEM_REQUIRED holds the system awake for as long as this process lives (the display may still turn off).
# Exits when logs_llm/chow_chain.log says "chain finished", when logs_llm/STOP_CHAIN exists, or after 7 days.
# usage: Start-Process -WindowStyle Hidden powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','scripts\llm\keep_awake.ps1'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Add-Type -Namespace W -Name P -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
$log = Join-Path $root "logs_llm\keep_awake.log"
"$(Get-Date -Format s) keep-awake start (pid $PID)" | Out-File -Append -Encoding utf8 $log
$deadline = (Get-Date).AddDays(7)
while ((Get-Date) -lt $deadline) {
    [void][W.P]::SetThreadExecutionState([uint32]"0x80000001")   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    $chain = Join-Path $root "logs_llm\chow_chain.log"
    if ((Test-Path (Join-Path $root "logs_llm\STOP_CHAIN")) -or ((Test-Path $chain) -and (Select-String -Path $chain -Pattern "chain finished" -Quiet))) { break }
    Start-Sleep -Seconds 60
}
[void][W.P]::SetThreadExecutionState([uint32]"0x80000000")       # release
"$(Get-Date -Format s) keep-awake end" | Out-File -Append -Encoding utf8 $log
