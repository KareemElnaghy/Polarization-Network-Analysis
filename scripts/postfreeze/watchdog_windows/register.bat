@echo off
rem usage: register.bat <name> <pid>   registers a post-freeze job so the Windows watchdog may suspend/resume it
if "%~2"=="" (echo usage: register.bat name pid & exit /b 1)
echo %2> D:\SNA_final\_jobs\%1.pid
