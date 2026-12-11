
@echo off
setlocal

cd /d C:\GreenhouseETL

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set "STAMP=%%i"

set "LOG=C:\GreenhouseETL\logs\etl_%STAMP%.log"

echo ======================================== > "%LOG%"
echo GREENHOUSE ETL STARTED: %DATE% %TIME% >> "%LOG%"
echo ======================================== >> "%LOG%"

"C:\Users\dkipyegon\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe" -u "C:\GreenhouseETL\main.py" >> "%LOG%" 2>&1

set "EXITCODE=%ERRORLEVEL%"

echo. >> "%LOG%"
echo ======================================== >> "%LOG%"
echo ETL FINISHED: %DATE% %TIME% >> "%LOG%"
echo EXIT CODE: %EXITCODE% >> "%LOG%"
echo ======================================== >> "%LOG%"

exit /b %EXITCODE%