@echo off
setlocal EnableExtensions
title gbps Fastpad - Installer

rem ============================ SETTINGS ============================
set "APP_NAME=gbps Fastpad"
set "APP_FILE=fastpad.pyw"
set "ICON_FILE=gbpsfastpad.ico"
set "APPDIR=%ProgramFiles%\%APP_NAME%"
rem Used only if winget is not available on this PC.
set "PY_URL=https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe"
rem ==================================================================

echo ============================================================
echo   %APP_NAME% - Installer
echo ============================================================
echo.

rem ---------- Run as administrator (keep installer console visible) ----------
net session >nul 2>&1
if %errorlevel% equ 0 goto :main
if /i "%~1"=="--elevated" goto :fail_admin

:elevate
echo Requesting administrator rights...
set "FP_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$q=[char]34; try { Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c ' + $q + $q + $env:FP_SELF + $q + ' --elevated' + $q) -Verb RunAs -WindowStyle Normal -ErrorAction Stop } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 goto :fail_admin
exit /b 0

:main
cd /d "%~dp0"

rem ---------- Step 1: Python ----------
echo [1/5] Checking for Python...
call :find_python
if not defined PYEXE goto :need_python
"%PYEXE%" -c "import tkinter" >nul 2>&1
if errorlevel 1 goto :need_python_tk
echo       Found Python: %PYEXE%
echo       Python and Tkinter are present - skipping Python install.
goto :python_ok

:need_python_tk
echo       Python was found but it has no Tkinter, which Fastpad needs.
:need_python
echo       Installing Python 3.12. This can take a few minutes...
call :install_python
call :find_python
if not defined PYEXE goto :fail_python
"%PYEXE%" -c "import tkinter" >nul 2>&1
if errorlevel 1 goto :fail_python
echo       Python installed: %PYEXE%
:python_ok
echo.

rem ---------- Step 2: Environment ----------
echo [2/5] Checking minimum Python environment...
"%PYEXE%" -c "import ctypes, datetime, json, os, pathlib, socket, subprocess, sys, tempfile, threading, tkinter, uuid, webbrowser" >nul 2>&1
if errorlevel 1 goto :fail_env
echo       Environment ready (standard library only - no extra packages required).
echo.

rem ---------- Step 3: App files ----------
echo [3/5] Installing app files to:
echo       %APPDIR%
if not exist "%APPDIR%" mkdir "%APPDIR%"
if errorlevel 1 goto :fail_mkdir
set "FP_SELF=%~f0"
set "FP_OUT=%APPDIR%\%APP_FILE%"
set "FP_ICO=%APPDIR%\%ICON_FILE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $t=[IO.File]::ReadAllText($env:FP_SELF); $a='###B64-'+'START###'; $z='###B64-'+'END###'; $i=$t.IndexOf($a); if($i -lt 0){throw 'Missing app payload start marker.'}; $i+=$a.Length; $j=$t.IndexOf($z,$i); if($j -lt 0){throw 'Missing app payload end marker.'}; $b=[Convert]::FromBase64String(($t.Substring($i,$j-$i) -replace '\s','')); [IO.File]::WriteAllBytes($env:FP_OUT,$b) } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 goto :fail_files
if not exist "%APPDIR%\%APP_FILE%" goto :fail_files
"%PYEXE%" -c "import ast,os; ast.parse(open(os.environ['FP_OUT'],'rb').read())" 
if errorlevel 1 goto :fail_files
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $t=[IO.File]::ReadAllText($env:FP_SELF); $a='###ICO-'+'START###'; $z='###ICO-'+'END###'; $i=$t.IndexOf($a); if($i -lt 0){throw 'Missing icon payload start marker.'}; $i+=$a.Length; $j=$t.IndexOf($z,$i); if($j -lt 0){throw 'Missing icon payload end marker.'}; $b=[Convert]::FromBase64String(($t.Substring($i,$j-$i) -replace '\s','')); [IO.File]::WriteAllBytes($env:FP_ICO,$b) } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 echo       Warning: could not extract custom icon; continuing with default icon.
echo       Done.
echo.

rem ---------- Step 4: Shortcuts ----------
echo [4/5] Creating shortcuts (app launches silently with no console window)...
set "PYW="
for %%F in ("%PYEXE%") do if exist "%%~dpFpythonw.exe" set "PYW=%%~dpFpythonw.exe"
if not defined PYW for /f "delims=" %%I in ('where pyw 2^>nul') do if not defined PYW set "PYW=%%I"
if not defined PYW set "PYW=%PYEXE%"
set "ICONLOC=%PYW%,0"
if exist "%APPDIR%\%ICON_FILE%" set "ICONLOC=%APPDIR%\%ICON_FILE%,0"
call :mkshortcut "%PUBLIC%\Desktop\Fastpad.lnk"
call :mkshortcut "%ProgramData%\Microsoft\Windows\Start Menu\Programs\%APP_NAME%.lnk"
if exist "%PUBLIC%\Desktop\Fastpad.lnk" (echo       Desktop shortcut created.) else (echo       Could not create the desktop shortcut.)
if exist "%ProgramData%\Microsoft\Windows\Start Menu\Programs\%APP_NAME%.lnk" (echo       Start menu shortcut created.) else (echo       Could not create the Start menu shortcut.)
ie4uinit.exe -show >nul 2>&1
echo       Target: "%PYW%" "%APPDIR%\%APP_FILE%"
echo.

rem ---------- Step 5: Finish ----------
echo [5/5] All done!
echo.
echo   Open "Fastpad" from your Desktop or Start menu.
echo   It stays half-hidden as a rounded pill on the top-right edge.
echo   Your notes and tasks live locally in: %%APPDATA%%\gbps\Fastpad\data.json
echo   To uninstall: delete the shortcuts and remove:
echo   %APPDIR%
echo.
set "AUTOSTART=N"
set /p "AUTOSTART=Start Fastpad automatically with Windows? [y/N]: "
if /i "%AUTOSTART%"=="Y" goto :enable_autostart
if /i "%AUTOSTART%"=="YES" goto :enable_autostart
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "%APP_NAME%" /f >nul 2>&1
echo       Startup with Windows: disabled.
goto :after_autostart
:enable_autostart
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "%APP_NAME%" /t REG_SZ /d "\"%PYW%\" \"%APPDIR%\%APP_FILE%\"" /f >nul 2>&1
if errorlevel 1 (
    echo       Warning: could not add Windows startup entry.
) else (
    echo       Startup with Windows: enabled.
)
:after_autostart
echo.
set "LAUNCH=Y"
set /p "LAUNCH=Launch Fastpad now? [Y/n]: "
if /i "%LAUNCH%"=="N" goto :done
if /i "%LAUNCH%"=="NO" goto :done
start "" "%PYW%" "%APPDIR%\%APP_FILE%"
echo       Fastpad launched on the top-right corner of your desktop.

:done
echo.
pause
exit /b 0

rem ======================== SUBROUTINES ========================

:find_python
set "PYEXE="
for /f "delims=" %%I in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%I"
if defined PYEXE echo "%PYEXE%" | find /i "\WindowsApps\" >nul && set "PYEXE="
if defined PYEXE call :check_pyver
if defined PYEXE goto :eof
set "PYEXE="
for /f "delims=" %%I in ('python -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%I"
if defined PYEXE echo "%PYEXE%" | find /i "\WindowsApps\" >nul && set "PYEXE="
if defined PYEXE call :check_pyver
if defined PYEXE goto :eof
set "PYEXE="
for /d %%D in ("%ProgramFiles%\Python3*" "%LocalAppData%\Programs\Python\Python3*") do (
    if not defined PYEXE if exist "%%~D\python.exe" (
        set "PYEXE=%%~D\python.exe"
        call :check_pyver
    )
)
goto :eof

:check_pyver
if not exist "%PYEXE%" (set "PYEXE=" & goto :eof)
"%PYEXE%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 7) else 1)" >nul 2>&1
if errorlevel 1 set "PYEXE="
goto :eof

:install_python
where winget >nul 2>&1
if errorlevel 1 goto :ip_download
echo       Using winget...
winget install -e --id Python.Python.3.12 --scope machine --silent --accept-package-agreements --accept-source-agreements
call :find_python
if not defined PYEXE goto :ip_download
"%PYEXE%" -c "import tkinter" >nul 2>&1
if not errorlevel 1 goto :eof

:ip_download
echo       Downloading Python from python.org...
set "PYSETUP=%TEMP%\python-setup.exe"
if exist "%PYSETUP%" del "%PYSETUP%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri $env:PY_URL -OutFile $env:PYSETUP"
if not exist "%PYSETUP%" goto :eof
echo       Running the Python installer...
start /wait "" "%PYSETUP%" /quiet InstallAllUsers=1 PrependPath=1 Include_launcher=1 Include_tcltk=1 Include_pip=1
del "%PYSETUP%" >nul 2>&1
goto :eof

:mkshortcut
set "FP_LNK=%~1"
set "FP_TARGET_PY=%APPDIR%\%APP_FILE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $q=[char]34; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:FP_LNK); $s.TargetPath=$env:PYW; $s.Arguments=$q+$env:FP_TARGET_PY+$q; $s.WorkingDirectory=$env:APPDIR; $s.IconLocation=$env:ICONLOC; $s.WindowStyle=1; $s.Description=$env:APP_NAME; $s.Save() } catch { Write-Host $_.Exception.Message; exit 1 }"
goto :eof

:fail_admin
echo.
echo ERROR: Administrator permission is required to install into Program Files.
echo Please right-click "%~nx0" and choose "Run as administrator", then click Yes.
echo.
pause
exit /b 1

:fail_mkdir
echo.
echo ERROR: Could not create folder:
echo   %APPDIR%
echo Please right-click "%~nx0" and choose "Run as administrator".
echo.
pause
exit /b 1

:fail_python
echo.
echo ERROR: Python could not be installed automatically.
echo Please install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH", then run this installer again.
echo.
pause
exit /b 1

:fail_env
echo.
echo ERROR: Python is installed, but required built-in modules are missing.
echo Please repair or reinstall Python from https://www.python.org/downloads/
echo.
pause
exit /b 1

:fail_files
echo.
echo ERROR: Could not write the app files. Is this installer file complete?
echo.
pause
exit /b 1

rem Everything below this line is the app itself, packed as text. Do not edit.
exit /b

###B64-START###
IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwoiIiIKRmFzdHBhZCAtIExpZ2h0d2VpZ2h0IHRvcC1yaWdo
dCBkZXNrdG9wIE5vdGVzICYgVGFza3MgcGlsbCBmb3IgV2luZG93cwpQYXJ0IG9mIGdicHMgQXBw
cyAoaHR0cHM6Ly9nYnBzLm1lL2FwcHMpCgpTdGF5cyBkb2NrZWQgb24gdGhlIHRvcC1yaWdodCBl
ZGdlIG9mIHRoZSBkZXNrdG9wIGFzIGEgaGFsZi1oaWRkZW4gcm91bmRlZCBwaWxsLgpDbGljayB0
byBvcGVuIGludG8gTm90ZXMgLyBUYXNrcyB3aXRoIHByaW9yaXRpZXMgKEhpZ2gsIE1lZGl1bSwg
TG93KSwgY3JlYXRpb24gYW5kCmNvbXBsZXRpb24gdGltZXN0YW1wcywgY2hlY2tib3hlcyB0aGF0
IG1vdmUgY29tcGxldGVkIGl0ZW1zIHRvIHRoZSBib3R0b20sIGFuZCBhCmhvdmVyIG1pbnVzIGJ1
dHRvbiB0byBkZWxldGUgYW55IGVudHJ5LiBDbGlja2luZyBhbnl3aGVyZSBvdXRzaWRlIGNvbGxh
cHNlcyBpdApiYWNrIHRvIHRoZSBwaWxsIHVubGVzcyBwaW5uZWQuCgpVc2VzIG9ubHkgdGhlIFB5
dGhvbiAzIHN0YW5kYXJkIGxpYnJhcnkgKyBUa2ludGVyICsgY3R5cGVzIChubyBwaXAgaW5zdGFs
bHMpLgpEYXRhIGlzIHN0b3JlZCBlbnRpcmVseSBsb2NhbGx5IG9uIHlvdXIgUEMgYXQgJUFQUERB
VEElXFxnYnBzXFxGYXN0cGFkXFxkYXRhLmpzb24uCiIiIgoKZnJvbSBfX2Z1dHVyZV9fIGltcG9y
dCBhbm5vdGF0aW9ucwoKaW1wb3J0IGN0eXBlcwpmcm9tIGRhdGV0aW1lIGltcG9ydCBkYXRldGlt
ZQppbXBvcnQganNvbgppbXBvcnQgb3MKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmltcG9ydCBz
b2NrZXQKaW1wb3J0IHN1YnByb2Nlc3MKaW1wb3J0IHN5cwppbXBvcnQgdGVtcGZpbGUKaW1wb3J0
IHRocmVhZGluZwppbXBvcnQgdGtpbnRlciBhcyB0awpmcm9tIHRraW50ZXIgaW1wb3J0IGZvbnQg
YXMgdGtmb250CmZyb20gdGtpbnRlciBpbXBvcnQgbWVzc2FnZWJveAppbXBvcnQgdXVpZAppbXBv
cnQgd2ViYnJvd3NlcgoKQVBQX05BTUUgPSAiRmFzdHBhZCIKQVBQX0ZVTExfTkFNRSA9ICJnYnBz
IEZhc3RwYWQiCkFQUF9WRVJTSU9OID0gIjEuMSIKV0VCU0lURV9VUkwgPSAiaHR0cHM6Ly9nYnBz
Lm1lL2FwcHMiCklOU1RBTkNFX1BPUlQgPSA0NzkzMQoKIyBQYWxldHRlIG1hdGNoaW5nIGdicHMg
QXBwcyAoY2FsbSBuZXV0cmFsIHN1cmZhY2VzICsgZGVlcCB0ZWFsICYgYW1iZXIgYWNjZW50cykK
S0VZX0NPTE9SID0gIiMwMTAyMDMiICAjIGNocm9tYS1rZXkgYmFja2dyb3VuZCBmb3IgY3Jpc3Ag
cm91bmRlZCBlZGdlcyBvbiBXaW5kb3dzCkJHID0gIiNmNmY4ZmEiClNVUkZBQ0UgPSAiI2ZmZmZm
ZiIKU1VSRkFDRV9TVUJUTEUgPSAiI2VlZjJmNiIKRURHRSA9ICIjZDVkZGU1IgpFREdFX1NUUk9O
RyA9ICIjYjhjNGQwIgpURVhUID0gIiMxNDIxMmIiCk1VVEVEID0gIiM1YTZiNzkiCk1VVEVEX1NP
RlQgPSAiIzgzOTI5ZSIKREVFUCA9ICIjMGMzYjRhIgpERUVQX0hPVkVSID0gIiMxMjRlNjEiCkFN
QkVSID0gIiNmNWEwMmUiCkFNQkVSX1NPRlQgPSAiI2ZmZjRlMiIKREFOR0VSID0gIiNkYzI2MjYi
CkRBTkdFUl9TT0ZUID0gIiNmZWYyZjIiCgpQUklPUklUWV9PUkRFUiA9IHsiaGlnaCI6IDAsICJt
ZWRpdW0iOiAxLCAibG93IjogMn0KUFJJT1JJVFlfQ1lDTEUgPSB7ImhpZ2giOiAibWVkaXVtIiwg
Im1lZGl1bSI6ICJsb3ciLCAibG93IjogImhpZ2gifQpQUklPUklUWV9NRVRBID0gewogICAgImhp
Z2giOiB7ImxhYmVsIjogIkhpZ2giLCAiY29sb3IiOiAiI2RjMjYyNiIsICJzb2Z0IjogIiNmZWYy
ZjIiLCAidGV4dCI6ICIjOTkxYjFiIn0sCiAgICAibWVkaXVtIjogeyJsYWJlbCI6ICJNZWRpdW0i
LCAiY29sb3IiOiAiI2Q5NzcwNiIsICJzb2Z0IjogIiNmZmZiZWIiLCAidGV4dCI6ICIjOTI0MDBl
In0sCiAgICAibG93IjogeyJsYWJlbCI6ICJMb3ciLCAiY29sb3IiOiAiIzE2YTM0YSIsICJzb2Z0
IjogIiNmMGZkZjQiLCAidGV4dCI6ICIjMTY2NTM0In0sCn0KClBJTExfVyA9IDg0ClBJTExfSCA9
IDQ0ClBJTExfVFVDSyA9IDEwICAjIHJpZ2h0IGVkZ2UgdHVja2VkIHNsaWdodGx5IHBhc3Qgc2Ny
ZWVuIGVkZ2UKUEFORUxfVyA9IDM3NgpQQU5FTF9IID0gNTU2ClBBTkVMX01BUkdJTl9SSUdIVCA9
IDEyCkRFRkFVTFRfVE9QX1kgPSAyOApDT1JORVJfUiA9IDE0CgpGT05UX0ZBTUlMWSA9ICJTZWdv
ZSBVSSIgaWYgc3lzLnBsYXRmb3JtID09ICJ3aW4zMiIgZWxzZSAiRGVqYVZ1IFNhbnMiCk1PTk9f
RkFNSUxZID0gIkNvbnNvbGFzIiBpZiBzeXMucGxhdGZvcm0gPT0gIndpbjMyIiBlbHNlICJEZWph
VnUgU2FucyBNb25vIgoKCmRlZiBnZXRfc2NyaXB0X2RpcigpIC0+IFBhdGg6CiAgICBpZiBnZXRh
dHRyKHN5cywgImZyb3plbiIsIEZhbHNlKToKICAgICAgICByZXR1cm4gUGF0aChzeXMuZXhlY3V0
YWJsZSkucmVzb2x2ZSgpLnBhcmVudAogICAgcmV0dXJuIFBhdGgoX19maWxlX18pLnJlc29sdmUo
KS5wYXJlbnQKCgpkZWYgZ2V0X2RhdGFfZGlyKCkgLT4gUGF0aDoKICAgIGlmIHN5cy5wbGF0Zm9y
bSA9PSAid2luMzIiOgogICAgICAgIGJhc2UgPSBvcy5lbnZpcm9uLmdldCgiQVBQREFUQSIpIG9y
IHN0cihQYXRoLmhvbWUoKSAvICJBcHBEYXRhIiAvICJSb2FtaW5nIikKICAgICAgICByZXR1cm4g
UGF0aChiYXNlKSAvICJnYnBzIiAvICJGYXN0cGFkIgogICAgcmV0dXJuIFBhdGguaG9tZSgpIC8g
Ii5jb25maWciIC8gImdicHMiIC8gIkZhc3RwYWQiCgoKZGVmIGdldF9kYXRhX2ZpbGUoKSAtPiBQ
YXRoOgogICAgcmV0dXJuIGdldF9kYXRhX2RpcigpIC8gImRhdGEuanNvbiIKCgpkZWYgbm93X2lz
bygpIC0+IHN0cjoKICAgIHJldHVybiBkYXRldGltZS5ub3coKS5pc29mb3JtYXQodGltZXNwZWM9
InNlY29uZHMiKQoKCmRlZiBmb3JtYXRfc3RhbXAoaXNvX3N0cjogc3RyIHwgTm9uZSkgLT4gc3Ry
OgogICAgaWYgbm90IGlzb19zdHI6CiAgICAgICAgcmV0dXJuICIiCiAgICB0cnk6CiAgICAgICAg
ZHQgPSBkYXRldGltZS5mcm9taXNvZm9ybWF0KGlzb19zdHIpCiAgICAgICAgcmV0dXJuIGR0LnN0
cmZ0aW1lKCIlZCAlYiAlWSDCtyAlSDolTSIpCiAgICBleGNlcHQgVmFsdWVFcnJvcjoKICAgICAg
ICByZXR1cm4gaXNvX3N0cgoKCmRlZiBkZWZhdWx0X2RhdGEoKSAtPiBkaWN0OgogICAgdHMgPSBu
b3dfaXNvKCkKICAgIHJldHVybiB7CiAgICAgICAgInNldHRpbmdzIjogewogICAgICAgICAgICAi
dG9wX3kiOiBERUZBVUxUX1RPUF9ZLAogICAgICAgICAgICAicGlubmVkIjogRmFsc2UsCiAgICAg
ICAgICAgICJhY3RpdmVfdGFiIjogInRhc2tzIiwKICAgICAgICAgICAgImNvbXBsZXRlZF9jb2xs
YXBzZWQiOiB7Im5vdGVzIjogRmFsc2UsICJ0YXNrcyI6IEZhbHNlfSwKICAgICAgICB9LAogICAg
ICAgICJub3RlcyI6IFsKICAgICAgICAgICAgewogICAgICAgICAgICAgICAgImlkIjogdXVpZC51
dWlkNCgpLmhleFs6MTBdLAogICAgICAgICAgICAgICAgInRleHQiOiAiV2VsY29tZSB0byBGYXN0
cGFkIOKAlCBob3ZlciBhbnkgaXRlbSB0byBzZWUgdGhlIG1pbnVzICjiiJIpIGRlbGV0ZSBidXR0
b24uIiwKICAgICAgICAgICAgICAgICJwcmlvcml0eSI6ICJtZWRpdW0iLAogICAgICAgICAgICAg
ICAgImNyZWF0ZWRfYXQiOiB0cywKICAgICAgICAgICAgICAgICJjb21wbGV0ZWQiOiBGYWxzZSwK
ICAgICAgICAgICAgICAgICJjb21wbGV0ZWRfYXQiOiBOb25lLAogICAgICAgICAgICB9LAogICAg
ICAgICAgICB7CiAgICAgICAgICAgICAgICAiaWQiOiB1dWlkLnV1aWQ0KCkuaGV4WzoxMF0sCiAg
ICAgICAgICAgICAgICAidGV4dCI6ICJFdmVyeXRoaW5nIGxpdmVzIGxvY2FsbHkgb24geW91ciBQ
QyBpbnNpZGUgJUFQUERBVEElXFxnYnBzXFxGYXN0cGFkLiIsCiAgICAgICAgICAgICAgICAicHJp
b3JpdHkiOiAibG93IiwKICAgICAgICAgICAgICAgICJjcmVhdGVkX2F0IjogdHMsCiAgICAgICAg
ICAgICAgICAiY29tcGxldGVkIjogRmFsc2UsCiAgICAgICAgICAgICAgICAiY29tcGxldGVkX2F0
IjogTm9uZSwKICAgICAgICAgICAgfSwKICAgICAgICBdLAogICAgICAgICJ0YXNrcyI6IFsKICAg
ICAgICAgICAgewogICAgICAgICAgICAgICAgImlkIjogdXVpZC51dWlkNCgpLmhleFs6MTBdLAog
ICAgICAgICAgICAgICAgInRleHQiOiAiQ2xpY2sgKyB0byBhZGQgYSBuZXcgdGFzayBhbmQgY2hv
b3NlIEhpZ2gsIE1lZGl1bSwgb3IgTG93IHByaW9yaXR5LiIsCiAgICAgICAgICAgICAgICAicHJp
b3JpdHkiOiAiaGlnaCIsCiAgICAgICAgICAgICAgICAiY3JlYXRlZF9hdCI6IHRzLAogICAgICAg
ICAgICAgICAgImNvbXBsZXRlZCI6IEZhbHNlLAogICAgICAgICAgICAgICAgImNvbXBsZXRlZF9h
dCI6IE5vbmUsCiAgICAgICAgICAgIH0sCiAgICAgICAgICAgIHsKICAgICAgICAgICAgICAgICJp
ZCI6IHV1aWQudXVpZDQoKS5oZXhbOjEwXSwKICAgICAgICAgICAgICAgICJ0ZXh0IjogIkRvdWJs
ZS1jbGljayBhbnkgbm90ZSBvciB0YXNrIHRvIGVkaXQgaXQgaW5saW5lLiIsCiAgICAgICAgICAg
ICAgICAicHJpb3JpdHkiOiAibWVkaXVtIiwKICAgICAgICAgICAgICAgICJjcmVhdGVkX2F0Ijog
dHMsCiAgICAgICAgICAgICAgICAiY29tcGxldGVkIjogRmFsc2UsCiAgICAgICAgICAgICAgICAi
Y29tcGxldGVkX2F0IjogTm9uZSwKICAgICAgICAgICAgfSwKICAgICAgICAgICAgewogICAgICAg
ICAgICAgICAgImlkIjogdXVpZC51dWlkNCgpLmhleFs6MTBdLAogICAgICAgICAgICAgICAgInRl
eHQiOiAiQ2hlY2sgb2ZmIGEgdGFzayB0byBtb3ZlIGl0IHVuZGVyIENvbXBsZXRlZCB3aXRoIGEg
dGltZXN0YW1wLiIsCiAgICAgICAgICAgICAgICAicHJpb3JpdHkiOiAibG93IiwKICAgICAgICAg
ICAgICAgICJjcmVhdGVkX2F0IjogdHMsCiAgICAgICAgICAgICAgICAiY29tcGxldGVkIjogVHJ1
ZSwKICAgICAgICAgICAgICAgICJjb21wbGV0ZWRfYXQiOiB0cywKICAgICAgICAgICAgfSwKICAg
ICAgICBdLAogICAgfQoKCmRlZiBsb2FkX3N0b3JlKCkgLT4gZGljdDoKICAgIHBhdGggPSBnZXRf
ZGF0YV9maWxlKCkKICAgIGlmIG5vdCBwYXRoLmV4aXN0cygpOgogICAgICAgIGRhdGEgPSBkZWZh
dWx0X2RhdGEoKQogICAgICAgIHNhdmVfc3RvcmUoZGF0YSkKICAgICAgICByZXR1cm4gZGF0YQog
ICAgdHJ5OgogICAgICAgIHJhdyA9IGpzb24ubG9hZHMocGF0aC5yZWFkX3RleHQoZW5jb2Rpbmc9
InV0Zi04IikpCiAgICAgICAgaWYgbm90IGlzaW5zdGFuY2UocmF3LCBkaWN0KToKICAgICAgICAg
ICAgcmFpc2UgVmFsdWVFcnJvcigiSW52YWxpZCByb290IG9iamVjdCIpCiAgICAgICAgcmF3LnNl
dGRlZmF1bHQoInNldHRpbmdzIiwge30pCiAgICAgICAgcmF3WyJzZXR0aW5ncyJdLnNldGRlZmF1
bHQoInRvcF95IiwgREVGQVVMVF9UT1BfWSkKICAgICAgICByYXdbInNldHRpbmdzIl0uc2V0ZGVm
YXVsdCgicGlubmVkIiwgRmFsc2UpCiAgICAgICAgcmF3WyJzZXR0aW5ncyJdLnNldGRlZmF1bHQo
ImFjdGl2ZV90YWIiLCAidGFza3MiKQogICAgICAgIHJhd1sic2V0dGluZ3MiXS5zZXRkZWZhdWx0
KCJjb21wbGV0ZWRfY29sbGFwc2VkIiwgeyJub3RlcyI6IEZhbHNlLCAidGFza3MiOiBGYWxzZX0p
CiAgICAgICAgZm9yIGtleSBpbiAoIm5vdGVzIiwgInRhc2tzIik6CiAgICAgICAgICAgIGlmIG5v
dCBpc2luc3RhbmNlKHJhdy5nZXQoa2V5KSwgbGlzdCk6CiAgICAgICAgICAgICAgICByYXdba2V5
XSA9IFtdCiAgICAgICAgcmV0dXJuIHJhdwogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICB0
cnk6CiAgICAgICAgICAgIGJhY2t1cCA9IHBhdGgud2l0aF9zdWZmaXgoZiIuYmFja3VwLXtkYXRl
dGltZS5ub3coKS5zdHJmdGltZSgnJVklbSVkJUglTSVTJyl9Lmpzb24iKQogICAgICAgICAgICBw
YXRoLnJlbmFtZShiYWNrdXApCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAg
cGFzcwogICAgICAgIGRhdGEgPSBkZWZhdWx0X2RhdGEoKQogICAgICAgIHNhdmVfc3RvcmUoZGF0
YSkKICAgICAgICByZXR1cm4gZGF0YQoKCmRlZiBzYXZlX3N0b3JlKGRhdGE6IGRpY3QpIC0+IE5v
bmU6CiAgICBmb2xkZXIgPSBnZXRfZGF0YV9kaXIoKQogICAgZm9sZGVyLm1rZGlyKHBhcmVudHM9
VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSkKICAgIHRhcmdldCA9IGdldF9kYXRhX2ZpbGUoKQogICAgZmQs
IHRtcF9uYW1lID0gdGVtcGZpbGUubWtzdGVtcChwcmVmaXg9ImZhc3RwYWRfIiwgc3VmZml4PSIu
dG1wIiwgZGlyPXN0cihmb2xkZXIpKQogICAgdHJ5OgogICAgICAgIHdpdGggb3MuZmRvcGVuKGZk
LCAidyIsIGVuY29kaW5nPSJ1dGYtOCIpIGFzIGZoOgogICAgICAgICAgICBqc29uLmR1bXAoZGF0
YSwgZmgsIGluZGVudD0yLCBlbnN1cmVfYXNjaWk9RmFsc2UpCiAgICAgICAgb3MucmVwbGFjZSh0
bXBfbmFtZSwgdGFyZ2V0KQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICB0cnk6CiAgICAg
ICAgICAgIG9zLnVubGluayh0bXBfbmFtZSkKICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAg
ICAgICAgICBwYXNzCgoKZGVmIF9oZXhfdG9fY29sb3JyZWYoaGV4X2NvbG9yOiBzdHIpIC0+IGlu
dDoKICAgIGggPSBoZXhfY29sb3IubHN0cmlwKCIjIikKICAgIHIgPSBpbnQoaFswOjJdLCAxNikK
ICAgIGcgPSBpbnQoaFsyOjRdLCAxNikKICAgIGIgPSBpbnQoaFs0OjZdLCAxNikKICAgIHJldHVy
biAoYiA8PCAxNikgfCAoZyA8PCA4KSB8IHIKCgpkZWYgZW5hYmxlX3dpbmRvd3NfZHBpX2F3YXJl
bmVzcygpIC0+IE5vbmU6CiAgICBpZiBzeXMucGxhdGZvcm0gIT0gIndpbjMyIjoKICAgICAgICBy
ZXR1cm4KICAgIHRyeToKICAgICAgICBjdHlwZXMud2luZGxsLnNoY29yZS5TZXRQcm9jZXNzRHBp
QXdhcmVuZXNzKDEpCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHRyeToKICAgICAgICAg
ICAgY3R5cGVzLndpbmRsbC51c2VyMzIuU2V0UHJvY2Vzc0RQSUF3YXJlKCkKICAgICAgICBleGNl
cHQgRXhjZXB0aW9uOgogICAgICAgICAgICBwYXNzCgoKZGVmIF9nZXRfaHduZCh3aW46IHRrLk1p
c2MpIC0+IGludDoKICAgIHJldHVybiBjdHlwZXMud2luZGxsLnVzZXIzMi5HZXRQYXJlbnQod2lu
LndpbmZvX2lkKCkpIG9yIHdpbi53aW5mb19pZCgpCgoKZGVmIGhpZGVfZnJvbV90YXNrYmFyKHdp
bjogdGsuTWlzYykgLT4gTm9uZToKICAgICIiIkFwcGx5IFdTX0VYX1RPT0xXSU5ET1cgYW5kIGNs
ZWFyIFdTX0VYX0FQUFdJTkRPVyBzbyBubyB0YXNrYmFyIGJ1dHRvbiBhcHBlYXJzLiIiIgogICAg
aWYgc3lzLnBsYXRmb3JtICE9ICJ3aW4zMiI6CiAgICAgICAgcmV0dXJuCiAgICB0cnk6CiAgICAg
ICAgd2luLnVwZGF0ZV9pZGxldGFza3MoKQogICAgICAgIHVzZXIzMiA9IGN0eXBlcy53aW5kbGwu
dXNlcjMyCiAgICAgICAgaHduZCA9IF9nZXRfaHduZCh3aW4pCiAgICAgICAgR1dMX0VYU1RZTEUg
PSAtMjAKICAgICAgICBXU19FWF9UT09MV0lORE9XID0gMHgwMDAwMDA4MAogICAgICAgIFdTX0VY
X0FQUFdJTkRPVyA9IDB4MDAwNDAwMDAKICAgICAgICBTV1BfTk9NT1ZFID0gMHgwMDAyCiAgICAg
ICAgU1dQX05PU0laRSA9IDB4MDAwMQogICAgICAgIFNXUF9OT1pPUkRFUiA9IDB4MDAwNAogICAg
ICAgIFNXUF9GUkFNRUNIQU5HRUQgPSAweDAwMjAKICAgICAgICBTV1BfTk9BQ1RJVkFURSA9IDB4
MDAxMAoKICAgICAgICBpc182NCA9IGN0eXBlcy5zaXplb2YoY3R5cGVzLmNfdm9pZF9wKSA9PSA4
CiAgICAgICAgZ2V0X2xvbmcgPSB1c2VyMzIuR2V0V2luZG93TG9uZ1B0clcgaWYgaXNfNjQgZWxz
ZSB1c2VyMzIuR2V0V2luZG93TG9uZ1cKICAgICAgICBzZXRfbG9uZyA9IHVzZXIzMi5TZXRXaW5k
b3dMb25nUHRyVyBpZiBpc182NCBlbHNlIHVzZXIzMi5TZXRXaW5kb3dMb25nVwoKICAgICAgICBz
dHlsZSA9IGdldF9sb25nKGh3bmQsIEdXTF9FWFNUWUxFKQogICAgICAgIG5ld19zdHlsZSA9IChz
dHlsZSB8IFdTX0VYX1RPT0xXSU5ET1cpICYgfldTX0VYX0FQUFdJTkRPVwogICAgICAgIGlmIG5l
d19zdHlsZSAhPSBzdHlsZToKICAgICAgICAgICAgc2V0X2xvbmcoaHduZCwgR1dMX0VYU1RZTEUs
IG5ld19zdHlsZSkKICAgICAgICAgICAgdXNlcjMyLlNldFdpbmRvd1BvcygKICAgICAgICAgICAg
ICAgIGh3bmQsIDAsIDAsIDAsIDAsIDAsCiAgICAgICAgICAgICAgICBTV1BfTk9NT1ZFIHwgU1dQ
X05PU0laRSB8IFNXUF9OT1pPUkRFUiB8IFNXUF9GUkFNRUNIQU5HRUQgfCBTV1BfTk9BQ1RJVkFU
RSwKICAgICAgICAgICAgKQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCgoKZGVm
IHRyeV9hcHBseV9kd21fcm91bmRlZF9ib3JkZXIod2luOiB0ay5NaXNjLCBib3JkZXJfaGV4OiBz
dHIpIC0+IGJvb2w6CiAgICAiIiJVc2UgbmF0aXZlIFdpbmRvd3MgMTEgRFdNIHJvdW5kZWQgY29y
bmVycyArIGNyaXNwIDFweCBib3JkZXIgd2hlbiBzdXBwb3J0ZWQuIiIiCiAgICBpZiBzeXMucGxh
dGZvcm0gIT0gIndpbjMyIjoKICAgICAgICByZXR1cm4gRmFsc2UKICAgIHRyeToKICAgICAgICB3
aW4udXBkYXRlX2lkbGV0YXNrcygpCiAgICAgICAgaHduZCA9IF9nZXRfaHduZCh3aW4pCiAgICAg
ICAgZHdtYXBpID0gY3R5cGVzLndpbmRsbC5kd21hcGkKICAgICAgICAjIERXTVdBX1dJTkRPV19D
T1JORVJfUFJFRkVSRU5DRSA9IDMzLCBEV01XQ1BfUk9VTkQgPSAyCiAgICAgICAgcHJlZiA9IGN0
eXBlcy5jX2ludCgyKQogICAgICAgIGhyX2Nvcm5lciA9IGR3bWFwaS5Ed21TZXRXaW5kb3dBdHRy
aWJ1dGUoaHduZCwgMzMsIGN0eXBlcy5ieXJlZihwcmVmKSwgY3R5cGVzLnNpemVvZihwcmVmKSkK
ICAgICAgICAjIERXTVdBX0JPUkRFUl9DT0xPUiA9IDM0IChDT0xPUlJFRiAweDAwQkJHR1JSKQog
ICAgICAgIGNvbG9yID0gY3R5cGVzLmNfaW50KF9oZXhfdG9fY29sb3JyZWYoYm9yZGVyX2hleCkp
CiAgICAgICAgaHJfYm9yZGVyID0gZHdtYXBpLkR3bVNldFdpbmRvd0F0dHJpYnV0ZShod25kLCAz
NCwgY3R5cGVzLmJ5cmVmKGNvbG9yKSwgY3R5cGVzLnNpemVvZihjb2xvcikpCiAgICAgICAgcmV0
dXJuIGhyX2Nvcm5lciA9PSAwIGFuZCBocl9ib3JkZXIgPT0gMAogICAgZXhjZXB0IEV4Y2VwdGlv
bjoKICAgICAgICByZXR1cm4gRmFsc2UKCgpkZWYgY2xlYXJfd2luZG93X3JlZ2lvbih3aW46IHRr
Lk1pc2MpIC0+IE5vbmU6CiAgICBpZiBzeXMucGxhdGZvcm0gIT0gIndpbjMyIjoKICAgICAgICBy
ZXR1cm4KICAgIHRyeToKICAgICAgICBjdHlwZXMud2luZGxsLnVzZXIzMi5TZXRXaW5kb3dSZ24o
X2dldF9od25kKHdpbiksIDAsIFRydWUpCiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHBh
c3MKCgpkZWYgYXBwbHlfcm91bmRlZF93aW5kb3dfcmVnaW9uKHdpbjogdGsuTWlzYywgd2lkdGg6
IGludCwgaGVpZ2h0OiBpbnQsIHJhZGl1czogaW50KSAtPiBOb25lOgogICAgaWYgc3lzLnBsYXRm
b3JtICE9ICJ3aW4zMiI6CiAgICAgICAgcmV0dXJuCiAgICB0cnk6CiAgICAgICAgd2luLnVwZGF0
ZV9pZGxldGFza3MoKQogICAgICAgIGh3bmQgPSBfZ2V0X2h3bmQod2luKQogICAgICAgIHJnbiA9
IGN0eXBlcy53aW5kbGwuZ2RpMzIuQ3JlYXRlUm91bmRSZWN0UmduKDAsIDAsIHdpZHRoICsgMSwg
aGVpZ2h0ICsgMSwgcmFkaXVzICogMiwgcmFkaXVzICogMikKICAgICAgICBpZiByZ246CiAgICAg
ICAgICAgIGN0eXBlcy53aW5kbGwudXNlcjMyLlNldFdpbmRvd1Jnbihod25kLCByZ24sIFRydWUp
CiAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgIHBhc3MKCgpkZWYgZHJhd19yb3VuZGVkX291
dGxpbmUoCiAgICBjYW52YXM6IHRrLkNhbnZhcywKICAgIHgxOiBpbnQsCiAgICB5MTogaW50LAog
ICAgeDI6IGludCwKICAgIHkyOiBpbnQsCiAgICByOiBpbnQsCiAgICBvdXRsaW5lOiBzdHIsCiAg
ICBmaWxsOiBzdHIsCiAgICB3aWR0aDogaW50ID0gMSwKICAgIHRhZ3M6IHN0ciA9ICIiLAopIC0+
IE5vbmU6CiAgICAiIiJEcmF3IGFuIGV4YWN0IGdlb21ldHJpYyByb3VuZGVkIHJlY3RhbmdsZSB3
aXRoIHVuYnJva2VuIGJvcmRlciBhcm91bmQgYWxsIDQgY29ybmVycy4iIiIKICAgIGQgPSByICog
MgogICAgaWYgZmlsbDoKICAgICAgICBjYW52YXMuY3JlYXRlX3JlY3RhbmdsZSh4MSArIHIsIHkx
LCB4MiAtIHIsIHkyLCBmaWxsPWZpbGwsIG91dGxpbmU9IiIsIHRhZ3M9dGFncykKICAgICAgICBj
YW52YXMuY3JlYXRlX3JlY3RhbmdsZSh4MSwgeTEgKyByLCB4MiwgeTIgLSByLCBmaWxsPWZpbGws
IG91dGxpbmU9IiIsIHRhZ3M9dGFncykKICAgICAgICBjYW52YXMuY3JlYXRlX292YWwoeDEsIHkx
LCB4MSArIGQsIHkxICsgZCwgZmlsbD1maWxsLCBvdXRsaW5lPSIiLCB0YWdzPXRhZ3MpCiAgICAg
ICAgY2FudmFzLmNyZWF0ZV9vdmFsKHgyIC0gZCwgeTEsIHgyLCB5MSArIGQsIGZpbGw9ZmlsbCwg
b3V0bGluZT0iIiwgdGFncz10YWdzKQogICAgICAgIGNhbnZhcy5jcmVhdGVfb3ZhbCh4MSwgeTIg
LSBkLCB4MSArIGQsIHkyLCBmaWxsPWZpbGwsIG91dGxpbmU9IiIsIHRhZ3M9dGFncykKICAgICAg
ICBjYW52YXMuY3JlYXRlX292YWwoeDIgLSBkLCB5MiAtIGQsIHgyLCB5MiwgZmlsbD1maWxsLCBv
dXRsaW5lPSIiLCB0YWdzPXRhZ3MpCiAgICBpZiBvdXRsaW5lOgogICAgICAgIGNhbnZhcy5jcmVh
dGVfYXJjKHgxLCB5MSwgeDEgKyBkLCB5MSArIGQsIHN0YXJ0PTkwLCBleHRlbnQ9OTAsIHN0eWxl
PSJhcmMiLCBvdXRsaW5lPW91dGxpbmUsIHdpZHRoPXdpZHRoLCB0YWdzPXRhZ3MpCiAgICAgICAg
Y2FudmFzLmNyZWF0ZV9hcmMoeDIgLSBkLCB5MSwgeDIsIHkxICsgZCwgc3RhcnQ9MCwgZXh0ZW50
PTkwLCBzdHlsZT0iYXJjIiwgb3V0bGluZT1vdXRsaW5lLCB3aWR0aD13aWR0aCwgdGFncz10YWdz
KQogICAgICAgIGNhbnZhcy5jcmVhdGVfYXJjKHgyIC0gZCwgeTIgLSBkLCB4MiwgeTIsIHN0YXJ0
PTI3MCwgZXh0ZW50PTkwLCBzdHlsZT0iYXJjIiwgb3V0bGluZT1vdXRsaW5lLCB3aWR0aD13aWR0
aCwgdGFncz10YWdzKQogICAgICAgIGNhbnZhcy5jcmVhdGVfYXJjKHgxLCB5MiAtIGQsIHgxICsg
ZCwgeTIsIHN0YXJ0PTE4MCwgZXh0ZW50PTkwLCBzdHlsZT0iYXJjIiwgb3V0bGluZT1vdXRsaW5l
LCB3aWR0aD13aWR0aCwgdGFncz10YWdzKQogICAgICAgIGNhbnZhcy5jcmVhdGVfbGluZSh4MSAr
IHIsIHkxLCB4MiAtIHIsIHkxLCBmaWxsPW91dGxpbmUsIHdpZHRoPXdpZHRoLCB0YWdzPXRhZ3Mp
CiAgICAgICAgY2FudmFzLmNyZWF0ZV9saW5lKHgxICsgciwgeTIsIHgyIC0gciwgeTIsIGZpbGw9
b3V0bGluZSwgd2lkdGg9d2lkdGgsIHRhZ3M9dGFncykKICAgICAgICBjYW52YXMuY3JlYXRlX2xp
bmUoeDEsIHkxICsgciwgeDEsIHkyIC0gciwgZmlsbD1vdXRsaW5lLCB3aWR0aD13aWR0aCwgdGFn
cz10YWdzKQogICAgICAgIGNhbnZhcy5jcmVhdGVfbGluZSh4MiwgeTEgKyByLCB4MiwgeTIgLSBy
LCBmaWxsPW91dGxpbmUsIHdpZHRoPXdpZHRoLCB0YWdzPXRhZ3MpCgoKZGVmIG9wZW5fZm9sZGVy
KGZvbGRlcjogUGF0aCkgLT4gTm9uZToKICAgIGZvbGRlci5ta2RpcihwYXJlbnRzPVRydWUsIGV4
aXN0X29rPVRydWUpCiAgICB0cnk6CiAgICAgICAgaWYgc3lzLnBsYXRmb3JtID09ICJ3aW4zMiI6
CiAgICAgICAgICAgIG9zLnN0YXJ0ZmlsZShzdHIoZm9sZGVyKSkgICMgdHlwZTogaWdub3JlW2F0
dHItZGVmaW5lZF0KICAgICAgICBlbGlmIHN5cy5wbGF0Zm9ybSA9PSAiZGFyd2luIjoKICAgICAg
ICAgICAgc3VicHJvY2Vzcy5Qb3BlbihbIm9wZW4iLCBzdHIoZm9sZGVyKV0pCiAgICAgICAgZWxz
ZToKICAgICAgICAgICAgc3VicHJvY2Vzcy5Qb3BlbihbInhkZy1vcGVuIiwgc3RyKGZvbGRlcild
KQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBwYXNzCgoKZGVmIGlzX2F1dG9zdGFydF9l
bmFibGVkKCkgLT4gYm9vbDoKICAgIGlmIHN5cy5wbGF0Zm9ybSAhPSAid2luMzIiOgogICAgICAg
IHJldHVybiBGYWxzZQogICAgdHJ5OgogICAgICAgIGltcG9ydCB3aW5yZWcKCiAgICAgICAgd2l0
aCB3aW5yZWcuT3BlbktleSgKICAgICAgICAgICAgd2lucmVnLkhLRVlfQ1VSUkVOVF9VU0VSLAog
ICAgICAgICAgICByIlNvZnR3YXJlXE1pY3Jvc29mdFxXaW5kb3dzXEN1cnJlbnRWZXJzaW9uXFJ1
biIsCiAgICAgICAgICAgIDAsCiAgICAgICAgICAgIHdpbnJlZy5LRVlfUkVBRCwKICAgICAgICAp
IGFzIGtleToKICAgICAgICAgICAgdmFsLCBfID0gd2lucmVnLlF1ZXJ5VmFsdWVFeChrZXksIEFQ
UF9GVUxMX05BTUUpCiAgICAgICAgICAgIHJldHVybiBib29sKHZhbCkKICAgIGV4Y2VwdCBFeGNl
cHRpb246CiAgICAgICAgcmV0dXJuIEZhbHNlCgoKZGVmIHNldF9hdXRvc3RhcnQoZW5hYmxlZDog
Ym9vbCkgLT4gYm9vbDoKICAgIGlmIHN5cy5wbGF0Zm9ybSAhPSAid2luMzIiOgogICAgICAgIHJl
dHVybiBGYWxzZQogICAgdHJ5OgogICAgICAgIGltcG9ydCB3aW5yZWcKCiAgICAgICAgd2l0aCB3
aW5yZWcuT3BlbktleSgKICAgICAgICAgICAgd2lucmVnLkhLRVlfQ1VSUkVOVF9VU0VSLAogICAg
ICAgICAgICByIlNvZnR3YXJlXE1pY3Jvc29mdFxXaW5kb3dzXEN1cnJlbnRWZXJzaW9uXFJ1biIs
CiAgICAgICAgICAgIDAsCiAgICAgICAgICAgIHdpbnJlZy5LRVlfU0VUX1ZBTFVFLAogICAgICAg
ICkgYXMga2V5OgogICAgICAgICAgICBpZiBlbmFibGVkOgogICAgICAgICAgICAgICAgcHlfZXhl
ID0gUGF0aChzeXMuZXhlY3V0YWJsZSkKICAgICAgICAgICAgICAgIHB5dyA9IHB5X2V4ZS53aXRo
X25hbWUoInB5dGhvbncuZXhlIikKICAgICAgICAgICAgICAgIGxhdW5jaGVyID0gc3RyKHB5dyBp
ZiBweXcuZXhpc3RzKCkgZWxzZSBweV9leGUpCiAgICAgICAgICAgICAgICBzY3JpcHQgPSBzdHIo
UGF0aChfX2ZpbGVfXykucmVzb2x2ZSgpKQogICAgICAgICAgICAgICAgd2lucmVnLlNldFZhbHVl
RXgoa2V5LCBBUFBfRlVMTF9OQU1FLCAwLCB3aW5yZWcuUkVHX1NaLCBmJyJ7bGF1bmNoZXJ9IiAi
e3NjcmlwdH0iJykKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIHRyeToKICAgICAg
ICAgICAgICAgICAgICB3aW5yZWcuRGVsZXRlVmFsdWUoa2V5LCBBUFBfRlVMTF9OQU1FKQogICAg
ICAgICAgICAgICAgZXhjZXB0IEZpbGVOb3RGb3VuZEVycm9yOgogICAgICAgICAgICAgICAgICAg
IHBhc3MKICAgICAgICByZXR1cm4gVHJ1ZQogICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICBy
ZXR1cm4gRmFsc2UKCgpjbGFzcyBGYXN0cGFkQXBwOgogICAgZGVmIF9faW5pdF9fKHNlbGYsIHJv
b3Q6IHRrLlRrKSAtPiBOb25lOgogICAgICAgIHNlbGYucm9vdCA9IHJvb3QKICAgICAgICBzZWxm
LnJvb3QudGl0bGUoQVBQX0ZVTExfTkFNRSkKICAgICAgICBzZWxmLmRhdGEgPSBsb2FkX3N0b3Jl
KCkKCiAgICAgICAgc2VsZi5zY3JlZW5fdyA9IHNlbGYucm9vdC53aW5mb19zY3JlZW53aWR0aCgp
CiAgICAgICAgc2VsZi5zY3JlZW5faCA9IHNlbGYucm9vdC53aW5mb19zY3JlZW5oZWlnaHQoKQoK
ICAgICAgICBzZXR0aW5ncyA9IHNlbGYuZGF0YVsic2V0dGluZ3MiXQogICAgICAgIHNlbGYudG9w
X3kgPSBtYXgoOCwgbWluKGludChzZXR0aW5ncy5nZXQoInRvcF95IiwgREVGQVVMVF9UT1BfWSkp
LCBzZWxmLnNjcmVlbl9oIC0gUElMTF9IIC0gNDgpKQogICAgICAgIHNlbGYucGlubmVkID0gYm9v
bChzZXR0aW5ncy5nZXQoInBpbm5lZCIsIEZhbHNlKSkKICAgICAgICBzZWxmLmFjdGl2ZV90YWIg
PSBzZXR0aW5ncy5nZXQoImFjdGl2ZV90YWIiLCAidGFza3MiKQogICAgICAgIGlmIHNlbGYuYWN0
aXZlX3RhYiBub3QgaW4gKCJub3RlcyIsICJ0YXNrcyIpOgogICAgICAgICAgICBzZWxmLmFjdGl2
ZV90YWIgPSAidGFza3MiCiAgICAgICAgc2VsZi5wcmlvcml0eV9maWx0ZXIgPSAiYWxsIgogICAg
ICAgIHNlbGYuaXNfb3BlbiA9IEZhbHNlCiAgICAgICAgc2VsZi5jb21wb3Nlcl9vcGVuID0gRmFs
c2UKICAgICAgICBzZWxmLmNvbXBvc2VyX3ByaW9yaXR5ID0gIm1lZGl1bSIKICAgICAgICBzZWxm
LmVkaXRpbmdfaWQ6IHN0ciB8IE5vbmUgPSBOb25lCiAgICAgICAgc2VsZi51bmRvX3BheWxvYWQ6
IHR1cGxlW3N0ciwgZGljdCwgaW50XSB8IE5vbmUgPSBOb25lCiAgICAgICAgc2VsZi5fdW5kb19q
b2I6IHN0ciB8IE5vbmUgPSBOb25lCiAgICAgICAgc2VsZi5fb3V0c2lkZV9wb2xsX2pvYjogc3Ry
IHwgTm9uZSA9IE5vbmUKICAgICAgICBzZWxmLl9tZW51X29wZW4gPSBGYWxzZQogICAgICAgIHNl
bGYuX3ByZXZfbW91c2VfZG93biA9IEZhbHNlCiAgICAgICAgc2VsZi5fcGlsbF9ob3ZlciA9IEZh
bHNlCiAgICAgICAgc2VsZi5fdXNlX2R3bV9ib3JkZXIgPSBGYWxzZQogICAgICAgIHNlbGYuX3Bp
bGxfeCA9IHNlbGYuc2NyZWVuX3cgLSBQSUxMX1cgKyBQSUxMX1RVQ0sKICAgICAgICBzZWxmLl9k
cmFnX3N0YXJ0X3kgPSAwCiAgICAgICAgc2VsZi5fZHJhZ19zdGFydF90b3AgPSAwCiAgICAgICAg
c2VsZi5fZHJhZ19tb3ZlZCA9IEZhbHNlCgogICAgICAgIHNlbGYuX2xvYWRfZm9udHMoKQogICAg
ICAgIHNlbGYuX2xvYWRfaWNvbigpCgogICAgICAgICMgUGlsbCB3aW5kb3cgKG9ubHkgb24gdG9w
IG9mIGFsbCB3aW5kb3dzIHdoZW4gcGlubmVkISkKICAgICAgICBzZWxmLnJvb3Qub3ZlcnJpZGVy
ZWRpcmVjdChUcnVlKQogICAgICAgIHNlbGYucm9vdC5hdHRyaWJ1dGVzKCItdG9wbW9zdCIsIHNl
bGYucGlubmVkKQogICAgICAgIHNlbGYucm9vdC5jb25maWd1cmUoYmc9S0VZX0NPTE9SIGlmIHN5
cy5wbGF0Zm9ybSA9PSAid2luMzIiIGVsc2UgREVFUCkKICAgICAgICBpZiBzeXMucGxhdGZvcm0g
PT0gIndpbjMyIjoKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgc2VsZi5yb290LmF0
dHJpYnV0ZXMoIi10cmFuc3BhcmVudGNvbG9yIiwgS0VZX0NPTE9SKQogICAgICAgICAgICBleGNl
cHQgdGsuVGNsRXJyb3I6CiAgICAgICAgICAgICAgICBwYXNzCgogICAgICAgIHNlbGYucm9vdC5n
ZW9tZXRyeShmIntQSUxMX1d9eHtQSUxMX0h9K3tzZWxmLl9waWxsX3h9K3tzZWxmLnRvcF95fSIp
CiAgICAgICAgc2VsZi5fYnVpbGRfcGlsbCgpCiAgICAgICAgc2VsZi5fYnVpbGRfcGFuZWwoKQog
ICAgICAgIHNlbGYuX2J1aWxkX2NvbnRleHRfbWVudXMoKQogICAgICAgIHNlbGYuX3N0YXJ0X3Np
bmdsZV9pbnN0YW5jZV9saXN0ZW5lcigpCgogICAgICAgIHNlbGYucm9vdC5hZnRlcig0MCwgc2Vs
Zi5fc3R5bGVfcGlsbF93aW5kb3cpCiAgICAgICAgc2VsZi5yb290LnByb3RvY29sKCJXTV9ERUxF
VEVfV0lORE9XIiwgc2VsZi5xdWl0X2FwcCkKCiAgICBkZWYgX2xvYWRfZm9udHMoc2VsZikgLT4g
Tm9uZToKICAgICAgICBzZWxmLmZfdGl0bGUgPSB0a2ZvbnQuRm9udChmYW1pbHk9Rk9OVF9GQU1J
TFksIHNpemU9MTEsIHdlaWdodD0iYm9sZCIpCiAgICAgICAgc2VsZi5mX3BpbGwgPSB0a2ZvbnQu
Rm9udChmYW1pbHk9Rk9OVF9GQU1JTFksIHNpemU9OSwgd2VpZ2h0PSJib2xkIikKICAgICAgICBz
ZWxmLmZfdGFiID0gdGtmb250LkZvbnQoZmFtaWx5PUZPTlRfRkFNSUxZLCBzaXplPTksIHdlaWdo
dD0iYm9sZCIpCiAgICAgICAgc2VsZi5mX2JvZHkgPSB0a2ZvbnQuRm9udChmYW1pbHk9Rk9OVF9G
QU1JTFksIHNpemU9OSkKICAgICAgICBzZWxmLmZfYm9keV9ib2xkID0gdGtmb250LkZvbnQoZmFt
aWx5PUZPTlRfRkFNSUxZLCBzaXplPTksIHdlaWdodD0iYm9sZCIpCiAgICAgICAgc2VsZi5mX2Rv
bmUgPSB0a2ZvbnQuRm9udChmYW1pbHk9Rk9OVF9GQU1JTFksIHNpemU9OSwgb3ZlcnN0cmlrZT1U
cnVlKQogICAgICAgIHNlbGYuZl9zbWFsbCA9IHRrZm9udC5Gb250KGZhbWlseT1GT05UX0ZBTUlM
WSwgc2l6ZT04KQogICAgICAgIHNlbGYuZl9zdGFtcCA9IHRrZm9udC5Gb250KGZhbWlseT1NT05P
X0ZBTUlMWSwgc2l6ZT03KQoKICAgIGRlZiBfbG9hZF9pY29uKHNlbGYpIC0+IE5vbmU6CiAgICAg
ICAgaWNvID0gZ2V0X3NjcmlwdF9kaXIoKSAvICJnYnBzZmFzdHBhZC5pY28iCiAgICAgICAgaWYg
aWNvLmV4aXN0cygpIGFuZCBzeXMucGxhdGZvcm0gPT0gIndpbjMyIjoKICAgICAgICAgICAgdHJ5
OgogICAgICAgICAgICAgICAgc2VsZi5yb290Lmljb25iaXRtYXAoc3RyKGljbykpCiAgICAgICAg
ICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgICAgICBwYXNzCgogICAgZGVmIF9zdHls
ZV9waWxsX3dpbmRvdyhzZWxmKSAtPiBOb25lOgogICAgICAgIGhpZGVfZnJvbV90YXNrYmFyKHNl
bGYucm9vdCkKICAgICAgICAjIE9uIFdpbmRvd3MsIC10cmFuc3BhcmVudGNvbG9yIGNsaXBzIGNv
cm5lcnMgY2xlYW5seSB3aGlsZSBrZWVwaW5nIHRoZSAxcHggZ3JleSBib3JkZXIgaW50YWN0CiAg
ICAgICAgaWYgc3lzLnBsYXRmb3JtICE9ICJ3aW4zMiI6CiAgICAgICAgICAgIGFwcGx5X3JvdW5k
ZWRfd2luZG93X3JlZ2lvbihzZWxmLnJvb3QsIFBJTExfVywgUElMTF9ILCBQSUxMX0ggLy8gMikK
CiAgICAjIC0tLS0tLS0tLS0tLS0tLS0gU2luZ2xlLWluc3RhbmNlIHNvY2tldCBsaXN0ZW5lciAt
LS0tLS0tLS0tLS0tLS0tCiAgICBkZWYgX3N0YXJ0X3NpbmdsZV9pbnN0YW5jZV9saXN0ZW5lcihz
ZWxmKSAtPiBOb25lOgogICAgICAgIGRlZiBzZXJ2ZXIoKSAtPiBOb25lOgogICAgICAgICAgICB0
cnk6CiAgICAgICAgICAgICAgICBzcnYgPSBzb2NrZXQuc29ja2V0KHNvY2tldC5BRl9JTkVULCBz
b2NrZXQuU09DS19TVFJFQU0pCiAgICAgICAgICAgICAgICBzcnYuc2V0c29ja29wdChzb2NrZXQu
U09MX1NPQ0tFVCwgc29ja2V0LlNPX1JFVVNFQUREUiwgMSkKICAgICAgICAgICAgICAgIHNydi5i
aW5kKCgiMTI3LjAuMC4xIiwgSU5TVEFOQ0VfUE9SVCkpCiAgICAgICAgICAgICAgICBzcnYubGlz
dGVuKDQpCiAgICAgICAgICAgICAgICB3aGlsZSBUcnVlOgogICAgICAgICAgICAgICAgICAgIGNv
bm4sIF8gPSBzcnYuYWNjZXB0KCkKICAgICAgICAgICAgICAgICAgICB0cnk6CiAgICAgICAgICAg
ICAgICAgICAgICAgIG1zZyA9IGNvbm4ucmVjdig2NCkuZGVjb2RlKCJ1dGYtOCIsICJpZ25vcmUi
KS5zdHJpcCgpCiAgICAgICAgICAgICAgICAgICAgICAgIGlmIG1zZyA9PSAiT1BFTiI6CiAgICAg
ICAgICAgICAgICAgICAgICAgICAgICBzZWxmLnJvb3QuYWZ0ZXIoMCwgc2VsZi5vcGVuX3BhbmVs
KQogICAgICAgICAgICAgICAgICAgIGZpbmFsbHk6CiAgICAgICAgICAgICAgICAgICAgICAgIGNv
bm4uY2xvc2UoKQogICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAgICAg
cGFzcwoKICAgICAgICB0aHJlYWRpbmcuVGhyZWFkKHRhcmdldD1zZXJ2ZXIsIGRhZW1vbj1UcnVl
KS5zdGFydCgpCgogICAgIyAtLS0tLS0tLS0tLS0tLS0tIFRvcC1yaWdodCBoYWxmLWhpZGRlbiBy
b3VuZGVkIHBpbGwgKGNsaWNrIHRvIG9wZW4pIC0tLS0tLS0tLS0tLS0tLS0KICAgIGRlZiBfYnVp
bGRfcGlsbChzZWxmKSAtPiBOb25lOgogICAgICAgIGJnX291dGVyID0gS0VZX0NPTE9SIGlmIHN5
cy5wbGF0Zm9ybSA9PSAid2luMzIiIGVsc2UgREVFUAogICAgICAgIHNlbGYucGlsbF9jYW52YXMg
PSB0ay5DYW52YXMoCiAgICAgICAgICAgIHNlbGYucm9vdCwKICAgICAgICAgICAgd2lkdGg9UElM
TF9XLAogICAgICAgICAgICBoZWlnaHQ9UElMTF9ILAogICAgICAgICAgICBiZz1iZ19vdXRlciwK
ICAgICAgICAgICAgaGlnaGxpZ2h0dGhpY2tuZXNzPTAsCiAgICAgICAgICAgIGJkPTAsCiAgICAg
ICAgICAgIGN1cnNvcj0iaGFuZDIiLAogICAgICAgICkKICAgICAgICBzZWxmLnBpbGxfY2FudmFz
LnBhY2soZmlsbD0iYm90aCIsIGV4cGFuZD1UcnVlKQogICAgICAgIHNlbGYuX2RyYXdfcGlsbCgp
CgogICAgICAgICMgU3VidGxlIGhpZ2hsaWdodCBvbmx5IOKAlCBzdGF5cyB0dWNrZWQgdW50aWwg
Y2xpY2tlZCEKICAgICAgICBzZWxmLnBpbGxfY2FudmFzLmJpbmQoIjxFbnRlcj4iLCBsYW1iZGEg
X2U6IHNlbGYuX3NldF9waWxsX2hvdmVyKFRydWUpKQogICAgICAgIHNlbGYucGlsbF9jYW52YXMu
YmluZCgiPExlYXZlPiIsIGxhbWJkYSBfZTogc2VsZi5fc2V0X3BpbGxfaG92ZXIoRmFsc2UpKQog
ICAgICAgIHNlbGYucGlsbF9jYW52YXMuYmluZCgiPEJ1dHRvblByZXNzLTE+Iiwgc2VsZi5fb25f
cGlsbF9wcmVzcykKICAgICAgICBzZWxmLnBpbGxfY2FudmFzLmJpbmQoIjxCMS1Nb3Rpb24+Iiwg
c2VsZi5fb25fcGlsbF9kcmFnKQogICAgICAgIHNlbGYucGlsbF9jYW52YXMuYmluZCgiPEJ1dHRv
blJlbGVhc2UtMT4iLCBzZWxmLl9vbl9waWxsX3JlbGVhc2UpCiAgICAgICAgc2VsZi5waWxsX2Nh
bnZhcy5iaW5kKCI8QnV0dG9uLTM+Iiwgc2VsZi5fc2hvd19waWxsX21lbnUpCgogICAgZGVmIF9z
ZXRfcGlsbF9ob3ZlcihzZWxmLCBob3ZlcmluZzogYm9vbCkgLT4gTm9uZToKICAgICAgICBpZiBz
ZWxmLl9waWxsX2hvdmVyICE9IGhvdmVyaW5nOgogICAgICAgICAgICBzZWxmLl9waWxsX2hvdmVy
ID0gaG92ZXJpbmcKICAgICAgICAgICAgc2VsZi5fZHJhd19waWxsKCkKCiAgICBkZWYgX2NvdW50
cyhzZWxmKSAtPiBkaWN0OgogICAgICAgIG9wZW5fbm90ZXMgPSBzdW0oMSBmb3IgbiBpbiBzZWxm
LmRhdGFbIm5vdGVzIl0gaWYgbm90IG4uZ2V0KCJjb21wbGV0ZWQiKSkKICAgICAgICBvcGVuX3Rh
c2tzID0gc3VtKDEgZm9yIHQgaW4gc2VsZi5kYXRhWyJ0YXNrcyJdIGlmIG5vdCB0LmdldCgiY29t
cGxldGVkIikpCiAgICAgICAgaGlnaF9jb3VudCA9IHN1bSgKICAgICAgICAgICAgMQogICAgICAg
ICAgICBmb3IgYnVja2V0IGluICgibm90ZXMiLCAidGFza3MiKQogICAgICAgICAgICBmb3IgaXRl
bSBpbiBzZWxmLmRhdGFbYnVja2V0XQogICAgICAgICAgICBpZiBub3QgaXRlbS5nZXQoImNvbXBs
ZXRlZCIpIGFuZCBpdGVtLmdldCgicHJpb3JpdHkiKSA9PSAiaGlnaCIKICAgICAgICApCiAgICAg
ICAgcmV0dXJuIHsKICAgICAgICAgICAgIm5vdGVzIjogb3Blbl9ub3RlcywKICAgICAgICAgICAg
InRhc2tzIjogb3Blbl90YXNrcywKICAgICAgICAgICAgInRvdGFsIjogb3Blbl9ub3RlcyArIG9w
ZW5fdGFza3MsCiAgICAgICAgICAgICJoaWdoIjogaGlnaF9jb3VudCwKICAgICAgICB9CgogICAg
ZGVmIF9kcmF3X3BpbGwoc2VsZikgLT4gTm9uZToKICAgICAgICBjID0gc2VsZi5waWxsX2NhbnZh
cwogICAgICAgIGMuZGVsZXRlKCJhbGwiKQogICAgICAgIGNvdW50cyA9IHNlbGYuX2NvdW50cygp
CiAgICAgICAgZmlsbCA9IERFRVBfSE9WRVIgaWYgc2VsZi5fcGlsbF9ob3ZlciBlbHNlIERFRVAK
CiAgICAgICAgIyBSb3VuZGVkIHBpbGwgZXh0ZW5kaW5nIHNsaWdodGx5IHBhc3QgcmlnaHQgZWRn
ZSwgd2l0aCBjcmlzcCBncmV5IGJvcmRlcgogICAgICAgIGRyYXdfcm91bmRlZF9vdXRsaW5lKGMs
IDEsIDEsIFBJTExfVyArIDIyLCBQSUxMX0ggLSAyLCAoUElMTF9IIC0gMykgLy8gMiwgRURHRV9T
VFJPTkcsIGZpbGwsIHdpZHRoPTEpCgogICAgICAgICMgTGVmdCBjaXJjdWxhciBhbWJlciBGYXN0
cGFkIGJhZGdlCiAgICAgICAgY3gsIGN5ID0gMjIsIFBJTExfSCAvLyAyCiAgICAgICAgYy5jcmVh
dGVfb3ZhbChjeCAtIDEyLCBjeSAtIDEyLCBjeCArIDEyLCBjeSArIDEyLCBmaWxsPUFNQkVSLCBv
dXRsaW5lPSIiKQogICAgICAgIGMuY3JlYXRlX2xpbmUoY3ggLSA1LCBjeSAtIDQsIGN4ICsgNSwg
Y3kgLSA0LCBmaWxsPSIjMmExODAwIiwgd2lkdGg9MiwgY2Fwc3R5bGU9InJvdW5kIikKICAgICAg
ICBjLmNyZWF0ZV9saW5lKGN4IC0gNSwgY3ksIGN4ICsgNSwgY3ksIGZpbGw9IiMyYTE4MDAiLCB3
aWR0aD0yLCBjYXBzdHlsZT0icm91bmQiKQogICAgICAgIGMuY3JlYXRlX2xpbmUoY3ggLSA1LCBj
eSArIDQsIGN4ICsgMSwgY3kgKyA0LCBmaWxsPSIjMmExODAwIiwgd2lkdGg9MiwgY2Fwc3R5bGU9
InJvdW5kIikKCiAgICAgICAgIyBQcmlvcml0eSBkb3QgKyBvcGVuIGNvdW50IHBlZWtpbmcgaW5z
aWRlIHZpc2libGUgcm91bmRlZCBwaWxsCiAgICAgICAgZG90X2NvbG9yID0gIiNlZjQ0NDQiIGlm
IGNvdW50c1siaGlnaCJdID4gMCBlbHNlICIjMzRkMzk5IgogICAgICAgIGMuY3JlYXRlX292YWwo
NDAsIGN5IC0gNCwgNDgsIGN5ICsgNCwgZmlsbD1kb3RfY29sb3IsIG91dGxpbmU9ZmlsbCwgd2lk
dGg9MSkKICAgICAgICBjLmNyZWF0ZV90ZXh0KAogICAgICAgICAgICA1MywKICAgICAgICAgICAg
Y3ksCiAgICAgICAgICAgIHRleHQ9c3RyKGNvdW50c1sidG90YWwiXSksCiAgICAgICAgICAgIGZp
bGw9IiNmZmZmZmYiLAogICAgICAgICAgICBmb250PXNlbGYuZl9waWxsLAogICAgICAgICAgICBh
bmNob3I9InciLAogICAgICAgICkKCiAgICBkZWYgX29uX3BpbGxfcHJlc3Moc2VsZiwgZXZlbnQp
IC0+IE5vbmU6CiAgICAgICAgc2VsZi5fZHJhZ19zdGFydF95ID0gZXZlbnQueV9yb290CiAgICAg
ICAgc2VsZi5fZHJhZ19zdGFydF90b3AgPSBzZWxmLnRvcF95CiAgICAgICAgc2VsZi5fZHJhZ19t
b3ZlZCA9IEZhbHNlCgogICAgZGVmIF9vbl9waWxsX2RyYWcoc2VsZiwgZXZlbnQpIC0+IE5vbmU6
CiAgICAgICAgZHkgPSBldmVudC55X3Jvb3QgLSBzZWxmLl9kcmFnX3N0YXJ0X3kKICAgICAgICBp
ZiBhYnMoZHkpID4gNDoKICAgICAgICAgICAgc2VsZi5fZHJhZ19tb3ZlZCA9IFRydWUKICAgICAg
ICAgICAgc2VsZi50b3BfeSA9IG1heCg4LCBtaW4oc2VsZi5fZHJhZ19zdGFydF90b3AgKyBkeSwg
c2VsZi5zY3JlZW5faCAtIFBJTExfSCAtIDQ4KSkKICAgICAgICAgICAgc2VsZi5yb290Lmdlb21l
dHJ5KGYie1BJTExfV314e1BJTExfSH0re3NlbGYuX3BpbGxfeH0re3NlbGYudG9wX3l9IikKCiAg
ICBkZWYgX29uX3BpbGxfcmVsZWFzZShzZWxmLCBfZXZlbnQpIC0+IE5vbmU6CiAgICAgICAgaWYg
c2VsZi5fZHJhZ19tb3ZlZDoKICAgICAgICAgICAgc2VsZi5kYXRhWyJzZXR0aW5ncyJdWyJ0b3Bf
eSJdID0gc2VsZi50b3BfeQogICAgICAgICAgICBzYXZlX3N0b3JlKHNlbGYuZGF0YSkKICAgICAg
ICAgICAgcmV0dXJuCiAgICAgICAgc2VsZi5vcGVuX3BhbmVsKCkKCiAgICAjIC0tLS0tLS0tLS0t
LS0tLS0gQ29udGV4dCBtZW51cyAoc2VwYXJhdGUgcGlsbCBtZW51IHZzIGluLWFwcCBtZW51KSAt
LS0tLS0tLS0tLS0tLS0tCiAgICBkZWYgX2J1aWxkX2NvbnRleHRfbWVudXMoc2VsZikgLT4gTm9u
ZToKICAgICAgICBtZW51X29wdHMgPSBkaWN0KAogICAgICAgICAgICB0ZWFyb2ZmPTAsCiAgICAg
ICAgICAgIGJnPVNVUkZBQ0UsCiAgICAgICAgICAgIGZnPVRFWFQsCiAgICAgICAgICAgIGFjdGl2
ZWJhY2tncm91bmQ9U1VSRkFDRV9TVUJUTEUsCiAgICAgICAgICAgIGFjdGl2ZWZvcmVncm91bmQ9
REVFUCwKICAgICAgICApCiAgICAgICAgc2VsZi5fYXV0b3N0YXJ0X3ZhciA9IHRrLkJvb2xlYW5W
YXIodmFsdWU9aXNfYXV0b3N0YXJ0X2VuYWJsZWQoKSkKCiAgICAgICAgIyBDb2xsYXBzZWQgcGls
bCByaWdodC1jbGljayBtZW51IChpbmNsdWRlcyBPcGVuIEZhc3RwYWQpCiAgICAgICAgc2VsZi5w
aWxsX21lbnUgPSB0ay5NZW51KHNlbGYucm9vdCwgKiptZW51X29wdHMpCiAgICAgICAgc2VsZi5w
aWxsX21lbnUuYWRkX2NvbW1hbmQobGFiZWw9Ik9wZW4gRmFzdHBhZCIsIGNvbW1hbmQ9c2VsZi5v
cGVuX3BhbmVsKQogICAgICAgIHNlbGYucGlsbF9tZW51LmFkZF9jb21tYW5kKGxhYmVsPSJOZXcg
Tm90ZSIsIGNvbW1hbmQ9bGFtYmRhOiBzZWxmLl9xdWlja19uZXcoIm5vdGVzIikpCiAgICAgICAg
c2VsZi5waWxsX21lbnUuYWRkX2NvbW1hbmQobGFiZWw9Ik5ldyBUYXNrIiwgY29tbWFuZD1sYW1i
ZGE6IHNlbGYuX3F1aWNrX25ldygidGFza3MiKSkKICAgICAgICBzZWxmLnBpbGxfbWVudS5hZGRf
c2VwYXJhdG9yKCkKICAgICAgICBpZiBzeXMucGxhdGZvcm0gPT0gIndpbjMyIjoKICAgICAgICAg
ICAgc2VsZi5waWxsX21lbnUuYWRkX2NoZWNrYnV0dG9uKAogICAgICAgICAgICAgICAgbGFiZWw9
IlN0YXJ0IHdpdGggV2luZG93cyIsCiAgICAgICAgICAgICAgICB2YXJpYWJsZT1zZWxmLl9hdXRv
c3RhcnRfdmFyLAogICAgICAgICAgICAgICAgY29tbWFuZD1zZWxmLl90b2dnbGVfYXV0b3N0YXJ0
LAogICAgICAgICAgICApCiAgICAgICAgc2VsZi5waWxsX21lbnUuYWRkX2NvbW1hbmQobGFiZWw9
Ik9wZW4gRGF0YSBGb2xkZXIiLCBjb21tYW5kPWxhbWJkYTogb3Blbl9mb2xkZXIoZ2V0X2RhdGFf
ZGlyKCkpKQogICAgICAgIHNlbGYucGlsbF9tZW51LmFkZF9jb21tYW5kKGxhYmVsPSJnYnBzIEFw
cHMiLCBjb21tYW5kPWxhbWJkYTogd2ViYnJvd3Nlci5vcGVuKFdFQlNJVEVfVVJMKSkKICAgICAg
ICBzZWxmLnBpbGxfbWVudS5hZGRfc2VwYXJhdG9yKCkKICAgICAgICBzZWxmLnBpbGxfbWVudS5h
ZGRfY29tbWFuZChsYWJlbD0iUXVpdCBGYXN0cGFkIiwgY29tbWFuZD1zZWxmLnF1aXRfYXBwKQoK
ICAgICAgICAjIEluLWFwcCDii68gbWVudSAoTk8gcmVkdW5kYW50ICJPcGVuIEZhc3RwYWQiIG9w
dGlvbikKICAgICAgICBzZWxmLmFwcF9tZW51ID0gdGsuTWVudShzZWxmLnBhbmVsLCAqKm1lbnVf
b3B0cykKICAgICAgICBzZWxmLmFwcF9tZW51LmFkZF9jb21tYW5kKGxhYmVsPSJOZXcgTm90ZSIs
IGNvbW1hbmQ9bGFtYmRhOiBzZWxmLl9xdWlja19uZXcoIm5vdGVzIikpCiAgICAgICAgc2VsZi5h
cHBfbWVudS5hZGRfY29tbWFuZChsYWJlbD0iTmV3IFRhc2siLCBjb21tYW5kPWxhbWJkYTogc2Vs
Zi5fcXVpY2tfbmV3KCJ0YXNrcyIpKQogICAgICAgIHNlbGYuYXBwX21lbnUuYWRkX3NlcGFyYXRv
cigpCiAgICAgICAgaWYgc3lzLnBsYXRmb3JtID09ICJ3aW4zMiI6CiAgICAgICAgICAgIHNlbGYu
YXBwX21lbnUuYWRkX2NoZWNrYnV0dG9uKAogICAgICAgICAgICAgICAgbGFiZWw9IlN0YXJ0IHdp
dGggV2luZG93cyIsCiAgICAgICAgICAgICAgICB2YXJpYWJsZT1zZWxmLl9hdXRvc3RhcnRfdmFy
LAogICAgICAgICAgICAgICAgY29tbWFuZD1zZWxmLl90b2dnbGVfYXV0b3N0YXJ0LAogICAgICAg
ICAgICApCiAgICAgICAgc2VsZi5hcHBfbWVudS5hZGRfY29tbWFuZChsYWJlbD0iT3BlbiBEYXRh
IEZvbGRlciIsIGNvbW1hbmQ9bGFtYmRhOiBvcGVuX2ZvbGRlcihnZXRfZGF0YV9kaXIoKSkpCiAg
ICAgICAgc2VsZi5hcHBfbWVudS5hZGRfY29tbWFuZChsYWJlbD0iZ2JwcyBBcHBzIiwgY29tbWFu
ZD1sYW1iZGE6IHdlYmJyb3dzZXIub3BlbihXRUJTSVRFX1VSTCkpCiAgICAgICAgc2VsZi5hcHBf
bWVudS5hZGRfc2VwYXJhdG9yKCkKICAgICAgICBzZWxmLmFwcF9tZW51LmFkZF9jb21tYW5kKGxh
YmVsPSJRdWl0IEZhc3RwYWQiLCBjb21tYW5kPXNlbGYucXVpdF9hcHApCgogICAgZGVmIF9wb3B1
cF9tZW51KHNlbGYsIG1lbnU6IHRrLk1lbnUsIHg6IGludCwgeTogaW50KSAtPiBOb25lOgogICAg
ICAgIGlmIHN5cy5wbGF0Zm9ybSA9PSAid2luMzIiOgogICAgICAgICAgICBzZWxmLl9hdXRvc3Rh
cnRfdmFyLnNldChpc19hdXRvc3RhcnRfZW5hYmxlZCgpKQogICAgICAgIHNlbGYuX21lbnVfb3Bl
biA9IFRydWUKICAgICAgICB0cnk6CiAgICAgICAgICAgIG1lbnUudGtfcG9wdXAoeCwgeSkKICAg
ICAgICBmaW5hbGx5OgogICAgICAgICAgICBtZW51LmdyYWJfcmVsZWFzZSgpCiAgICAgICAgICAg
IHNlbGYucm9vdC5hZnRlcigxODAsIHNlbGYuX2NsZWFyX21lbnVfZmxhZykKCiAgICBkZWYgX2Ns
ZWFyX21lbnVfZmxhZyhzZWxmKSAtPiBOb25lOgogICAgICAgIHNlbGYuX21lbnVfb3BlbiA9IEZh
bHNlCgogICAgZGVmIF9zaG93X3BpbGxfbWVudShzZWxmLCBldmVudCkgLT4gTm9uZToKICAgICAg
ICBzZWxmLl9wb3B1cF9tZW51KHNlbGYucGlsbF9tZW51LCBldmVudC54X3Jvb3QsIGV2ZW50Lnlf
cm9vdCkKCiAgICBkZWYgX3Nob3dfYXBwX21lbnUoc2VsZiwgZXZlbnQpIC0+IE5vbmU6CiAgICAg
ICAgc2VsZi5fcG9wdXBfbWVudShzZWxmLmFwcF9tZW51LCBldmVudC54X3Jvb3QsIGV2ZW50Lnlf
cm9vdCkKCiAgICBkZWYgX3RvZ2dsZV9hdXRvc3RhcnQoc2VsZikgLT4gTm9uZToKICAgICAgICBk
ZXNpcmVkID0gc2VsZi5fYXV0b3N0YXJ0X3Zhci5nZXQoKQogICAgICAgIGlmIG5vdCBzZXRfYXV0
b3N0YXJ0KGRlc2lyZWQpOgogICAgICAgICAgICBzZWxmLl9hdXRvc3RhcnRfdmFyLnNldChub3Qg
ZGVzaXJlZCkKICAgICAgICAgICAgbWVzc2FnZWJveC5zaG93d2FybmluZyhBUFBfRlVMTF9OQU1F
LCAiQ291bGQgbm90IHVwZGF0ZSBXaW5kb3dzIHN0YXJ0dXAgc2V0dGluZy4iKQoKICAgIGRlZiBf
cXVpY2tfbmV3KHNlbGYsIHRhYjogc3RyKSAtPiBOb25lOgogICAgICAgIHNlbGYuYWN0aXZlX3Rh
YiA9IHRhYgogICAgICAgIGlmIG5vdCBzZWxmLmlzX29wZW46CiAgICAgICAgICAgIHNlbGYub3Bl
bl9wYW5lbCgpCiAgICAgICAgc2VsZi5fcmVuZGVyX2FsbCgpCiAgICAgICAgc2VsZi5zaG93X2Nv
bXBvc2VyKCkKCiAgICAjIC0tLS0tLS0tLS0tLS0tLS0gRXhwYW5kYWJsZSB0b3AtcmlnaHQgZHJh
d2VyIHBhbmVsIC0tLS0tLS0tLS0tLS0tLS0KICAgIGRlZiBfYnVpbGRfcGFuZWwoc2VsZikgLT4g
Tm9uZToKICAgICAgICBzZWxmLnBhbmVsID0gdGsuVG9wbGV2ZWwoc2VsZi5yb290KQogICAgICAg
IHNlbGYucGFuZWwud2l0aGRyYXcoKQogICAgICAgIHNlbGYucGFuZWwub3ZlcnJpZGVyZWRpcmVj
dChUcnVlKQogICAgICAgIHNlbGYucGFuZWwuYXR0cmlidXRlcygiLXRvcG1vc3QiLCBzZWxmLnBp
bm5lZCkKICAgICAgICBzZWxmLnBhbmVsLmNvbmZpZ3VyZShiZz1LRVlfQ09MT1IgaWYgc3lzLnBs
YXRmb3JtID09ICJ3aW4zMiIgZWxzZSBCRykKICAgICAgICBpZiBzeXMucGxhdGZvcm0gPT0gIndp
bjMyIjoKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgc2VsZi5wYW5lbC5hdHRyaWJ1
dGVzKCItdHJhbnNwYXJlbnRjb2xvciIsIEtFWV9DT0xPUikKICAgICAgICAgICAgZXhjZXB0IHRr
LlRjbEVycm9yOgogICAgICAgICAgICAgICAgcGFzcwoKICAgICAgICBzZWxmLnBhbmVsLmJpbmQo
IjxFc2NhcGU+IiwgbGFtYmRhIF9lOiBzZWxmLl9vbl9lc2NhcGUoKSkKICAgICAgICBzZWxmLnBh
bmVsLmJpbmQoIjxDb250cm9sLW4+IiwgbGFtYmRhIF9lOiBzZWxmLnNob3dfY29tcG9zZXIoKSkK
ICAgICAgICBzZWxmLnBhbmVsLmJpbmQoIjxDb250cm9sLU4+IiwgbGFtYmRhIF9lOiBzZWxmLnNo
b3dfY29tcG9zZXIoKSkKICAgICAgICBzZWxmLnBhbmVsLmJpbmQoIjxGb2N1c091dD4iLCBzZWxm
Ll9vbl9wYW5lbF9mb2N1c19vdXQpCgogICAgICAgICMgT3V0ZXIgY2FudmFzIHBhaW50cyBhbiB1
bmJyb2tlbiBncmV5IHJvdW5kZWQgYm9yZGVyIG9uIFdpbmRvd3MgMTAgLyBmYWxsYmFjawogICAg
ICAgIHNlbGYuc2hlbGxfY2FudmFzID0gdGsuQ2FudmFzKAogICAgICAgICAgICBzZWxmLnBhbmVs
LAogICAgICAgICAgICB3aWR0aD1QQU5FTF9XLAogICAgICAgICAgICBoZWlnaHQ9UEFORUxfSCwK
ICAgICAgICAgICAgYmc9S0VZX0NPTE9SIGlmIHN5cy5wbGF0Zm9ybSA9PSAid2luMzIiIGVsc2Ug
QkcsCiAgICAgICAgICAgIGhpZ2hsaWdodHRoaWNrbmVzcz0wLAogICAgICAgICAgICBiZD0wLAog
ICAgICAgICkKICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5wYWNrKGZpbGw9ImJvdGgiLCBleHBh
bmQ9VHJ1ZSkKCiAgICAgICAgIyBJbm5lciBjb250ZW50IGNhcmQgc2l0cyBuZWF0bHkgaW5zaWRl
IHRoZSByb3VuZGVkIGZyYW1lCiAgICAgICAgc2VsZi5jYXJkID0gdGsuRnJhbWUoc2VsZi5zaGVs
bF9jYW52YXMsIGJnPUJHLCBiZD0wLCBoaWdobGlnaHR0aGlja25lc3M9MCkKICAgICAgICBzZWxm
Ll9jYXJkX3dpbl9pZCA9IHNlbGYuc2hlbGxfY2FudmFzLmNyZWF0ZV93aW5kb3coMSwgMSwgd2lu
ZG93PXNlbGYuY2FyZCwgYW5jaG9yPSJudyIpCgogICAgICAgICMgLS0tLSBIZWFkZXIgKGF1dG8g
aGVpZ2h0IOKAlCBubyBjbGlwcGluZyBhdCBhbnkgRFBJISkgLS0tLQogICAgICAgIGhkciA9IHRr
LkZyYW1lKHNlbGYuY2FyZCwgYmc9REVFUCkKICAgICAgICBoZHIucGFjayhmaWxsPSJ4IikKCiAg
ICAgICAgYnJhbmRfd3JhcCA9IHRrLkZyYW1lKGhkciwgYmc9REVFUCkKICAgICAgICBicmFuZF93
cmFwLnBhY2soc2lkZT0ibGVmdCIsIHBhZHg9KDE0LCA4KSwgcGFkeT0xMCkKCiAgICAgICAgYmFk
Z2UgPSB0ay5DYW52YXMoYnJhbmRfd3JhcCwgd2lkdGg9MjYsIGhlaWdodD0yNiwgYmc9REVFUCwg
aGlnaGxpZ2h0dGhpY2tuZXNzPTAsIGJkPTApCiAgICAgICAgYmFkZ2UucGFjayhzaWRlPSJsZWZ0
IiwgcGFkeD0oMCwgOSksIGFuY2hvcj0iY2VudGVyIikKICAgICAgICBiYWRnZS5jcmVhdGVfb3Zh
bCgxLCAxLCAyNSwgMjUsIGZpbGw9QU1CRVIsIG91dGxpbmU9IiIpCiAgICAgICAgYmFkZ2UuY3Jl
YXRlX2xpbmUoOCwgOSwgMTgsIDksIGZpbGw9IiMyYTE4MDAiLCB3aWR0aD0yLCBjYXBzdHlsZT0i
cm91bmQiKQogICAgICAgIGJhZGdlLmNyZWF0ZV9saW5lKDgsIDEzLCAxOCwgMTMsIGZpbGw9IiMy
YTE4MDAiLCB3aWR0aD0yLCBjYXBzdHlsZT0icm91bmQiKQogICAgICAgIGJhZGdlLmNyZWF0ZV9s
aW5lKDgsIDE3LCAxNCwgMTcsIGZpbGw9IiMyYTE4MDAiLCB3aWR0aD0yLCBjYXBzdHlsZT0icm91
bmQiKQoKICAgICAgICB0aXRsZV9zdGFjayA9IHRrLkZyYW1lKGJyYW5kX3dyYXAsIGJnPURFRVAp
CiAgICAgICAgdGl0bGVfc3RhY2sucGFjayhzaWRlPSJsZWZ0IiwgYW5jaG9yPSJjZW50ZXIiKQog
ICAgICAgIHRrLkxhYmVsKHRpdGxlX3N0YWNrLCB0ZXh0PSJGYXN0cGFkIiwgYmc9REVFUCwgZmc9
IiNmZmZmZmYiLCBmb250PXNlbGYuZl90aXRsZSwgYmQ9MCwgcGFkeT0wKS5wYWNrKGFuY2hvcj0i
dyIpCiAgICAgICAgdGsuTGFiZWwodGl0bGVfc3RhY2ssIHRleHQ9ImdicHMgYXBwcyDCtyBsb2Nh
bCBvbmx5IiwgYmc9REVFUCwgZmc9IiNhOWM3ZDEiLCBmb250PXNlbGYuZl9zdGFtcCwgYmQ9MCwg
cGFkeT0wKS5wYWNrKAogICAgICAgICAgICBhbmNob3I9InciLCBwYWR5PSgxLCAwKQogICAgICAg
ICkKCiAgICAgICAgIyBIZWFkZXIgY29udHJvbHMKICAgICAgICBoZHJfYnRucyA9IHRrLkZyYW1l
KGhkciwgYmc9REVFUCkKICAgICAgICBoZHJfYnRucy5wYWNrKHNpZGU9InJpZ2h0IiwgcGFkeD0o
NCwgMTApLCBwYWR5PTgpCgogICAgICAgIHNlbGYucGluX2J0biA9IHRrLkxhYmVsKAogICAgICAg
ICAgICBoZHJfYnRucywKICAgICAgICAgICAgdGV4dD0iUGlubmVkIiBpZiBzZWxmLnBpbm5lZCBl
bHNlICJQaW4iLAogICAgICAgICAgICBiZz0iIzE1NTM2NyIgaWYgc2VsZi5waW5uZWQgZWxzZSBE
RUVQLAogICAgICAgICAgICBmZz0iI2ZmZDA4OSIgaWYgc2VsZi5waW5uZWQgZWxzZSAiI2NiZTBl
NiIsCiAgICAgICAgICAgIGZvbnQ9c2VsZi5mX3NtYWxsLAogICAgICAgICAgICBwYWR4PTgsCiAg
ICAgICAgICAgIHBhZHk9MywKICAgICAgICAgICAgY3Vyc29yPSJoYW5kMiIsCiAgICAgICAgKQog
ICAgICAgIHNlbGYucGluX2J0bi5wYWNrKHNpZGU9ImxlZnQiLCBwYWR4PSgwLCA0KSkKICAgICAg
ICBzZWxmLnBpbl9idG4uYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBfZTogc2VsZi50b2dnbGVf
cGluKCkpCgogICAgICAgIG1lbnVfYnRuID0gdGsuTGFiZWwoCiAgICAgICAgICAgIGhkcl9idG5z
LAogICAgICAgICAgICB0ZXh0PSLii68iLAogICAgICAgICAgICBiZz1ERUVQLAogICAgICAgICAg
ICBmZz0iI2NiZTBlNiIsCiAgICAgICAgICAgIGZvbnQ9c2VsZi5mX3RpdGxlLAogICAgICAgICAg
ICBwYWR4PTYsCiAgICAgICAgICAgIHBhZHk9MSwKICAgICAgICAgICAgY3Vyc29yPSJoYW5kMiIs
CiAgICAgICAgKQogICAgICAgIG1lbnVfYnRuLnBhY2soc2lkZT0ibGVmdCIsIHBhZHg9KDAsIDIp
KQogICAgICAgIG1lbnVfYnRuLmJpbmQoIjxCdXR0b24tMT4iLCBzZWxmLl9zaG93X2FwcF9tZW51
KQogICAgICAgIG1lbnVfYnRuLmJpbmQoIjxFbnRlcj4iLCBsYW1iZGEgX2U6IG1lbnVfYnRuLmNv
bmZpZ3VyZShmZz0iI2ZmZmZmZiIsIGJnPURFRVBfSE9WRVIpKQogICAgICAgIG1lbnVfYnRuLmJp
bmQoIjxMZWF2ZT4iLCBsYW1iZGEgX2U6IG1lbnVfYnRuLmNvbmZpZ3VyZShmZz0iI2NiZTBlNiIs
IGJnPURFRVApKQoKICAgICAgICBoaWRlX2J0biA9IHRrLkxhYmVsKAogICAgICAgICAgICBoZHJf
YnRucywKICAgICAgICAgICAgdGV4dD0i4oC6IiwKICAgICAgICAgICAgYmc9REVFUCwKICAgICAg
ICAgICAgZmc9IiNjYmUwZTYiLAogICAgICAgICAgICBmb250PXRrZm9udC5Gb250KGZhbWlseT1G
T05UX0ZBTUlMWSwgc2l6ZT0xNiwgd2VpZ2h0PSJib2xkIiksCiAgICAgICAgICAgIHBhZHg9OCwK
ICAgICAgICAgICAgcGFkeT0wLAogICAgICAgICAgICBjdXJzb3I9ImhhbmQyIiwKICAgICAgICAp
CiAgICAgICAgaGlkZV9idG4ucGFjayhzaWRlPSJsZWZ0IikKICAgICAgICBoaWRlX2J0bi5iaW5k
KCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lOiBzZWxmLmNsb3NlX3BhbmVsKCkpCiAgICAgICAgaGlk
ZV9idG4uYmluZCgiPEVudGVyPiIsIGxhbWJkYSBfZTogaGlkZV9idG4uY29uZmlndXJlKGZnPSIj
ZmZmZmZmIiwgYmc9REVFUF9IT1ZFUikpCiAgICAgICAgaGlkZV9idG4uYmluZCgiPExlYXZlPiIs
IGxhbWJkYSBfZTogaGlkZV9idG4uY29uZmlndXJlKGZnPSIjY2JlMGU2IiwgYmc9REVFUCkpCgog
ICAgICAgICMgLS0tLSBUYWJzIHJvdyArIFBsdXMgYnV0dG9uIC0tLS0KICAgICAgICB0YWJzX2Jh
ciA9IHRrLkZyYW1lKHNlbGYuY2FyZCwgYmc9U1VSRkFDRSwgaGlnaGxpZ2h0dGhpY2tuZXNzPTAp
CiAgICAgICAgdGFic19iYXIucGFjayhmaWxsPSJ4IikKCiAgICAgICAgdGFic19pbm5lciA9IHRr
LkZyYW1lKHRhYnNfYmFyLCBiZz1TVVJGQUNFKQogICAgICAgIHRhYnNfaW5uZXIucGFjayhmaWxs
PSJ4IiwgcGFkeD0xMiwgcGFkeT0oMTAsIDgpKQoKICAgICAgICBzZWcgPSB0ay5GcmFtZSh0YWJz
X2lubmVyLCBiZz1TVVJGQUNFX1NVQlRMRSwgcGFkeD0zLCBwYWR5PTMpCiAgICAgICAgc2VnLnBh
Y2soc2lkZT0ibGVmdCIsIGZpbGw9IngiLCBleHBhbmQ9VHJ1ZSkKCiAgICAgICAgc2VsZi50YWJf
bm90ZXNfYnRuID0gdGsuTGFiZWwoc2VnLCB0ZXh0PSJOb3RlcyIsIGZvbnQ9c2VsZi5mX3RhYiwg
cGFkeT02LCBjdXJzb3I9ImhhbmQyIiwgYW5jaG9yPSJjZW50ZXIiKQogICAgICAgIHNlbGYudGFi
X25vdGVzX2J0bi5wYWNrKHNpZGU9ImxlZnQiLCBmaWxsPSJ4IiwgZXhwYW5kPVRydWUpCiAgICAg
ICAgc2VsZi50YWJfbm90ZXNfYnRuLmJpbmQoIjxCdXR0b24tMT4iLCBsYW1iZGEgX2U6IHNlbGYu
c3dpdGNoX3RhYigibm90ZXMiKSkKCiAgICAgICAgc2VsZi50YWJfdGFza3NfYnRuID0gdGsuTGFi
ZWwoc2VnLCB0ZXh0PSJUYXNrcyIsIGZvbnQ9c2VsZi5mX3RhYiwgcGFkeT02LCBjdXJzb3I9Imhh
bmQyIiwgYW5jaG9yPSJjZW50ZXIiKQogICAgICAgIHNlbGYudGFiX3Rhc2tzX2J0bi5wYWNrKHNp
ZGU9ImxlZnQiLCBmaWxsPSJ4IiwgZXhwYW5kPVRydWUsIHBhZHg9KDIsIDApKQogICAgICAgIHNl
bGYudGFiX3Rhc2tzX2J0bi5iaW5kKCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lOiBzZWxmLnN3aXRj
aF90YWIoInRhc2tzIikpCgogICAgICAgIHNlbGYuYWRkX2J0biA9IHRrLkxhYmVsKAogICAgICAg
ICAgICB0YWJzX2lubmVyLAogICAgICAgICAgICB0ZXh0PSIrIiwKICAgICAgICAgICAgYmc9QU1C
RVIsCiAgICAgICAgICAgIGZnPSIjMmExODAwIiwKICAgICAgICAgICAgZm9udD10a2ZvbnQuRm9u
dChmYW1pbHk9Rk9OVF9GQU1JTFksIHNpemU9MTQsIHdlaWdodD0iYm9sZCIpLAogICAgICAgICAg
ICB3aWR0aD0zLAogICAgICAgICAgICBwYWR5PTIsCiAgICAgICAgICAgIGN1cnNvcj0iaGFuZDIi
LAogICAgICAgICkKICAgICAgICBzZWxmLmFkZF9idG4ucGFjayhzaWRlPSJyaWdodCIsIHBhZHg9
KDEwLCAwKSkKICAgICAgICBzZWxmLmFkZF9idG4uYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBf
ZTogc2VsZi50b2dnbGVfY29tcG9zZXIoKSkKICAgICAgICBzZWxmLmFkZF9idG4uYmluZCgiPEVu
dGVyPiIsIGxhbWJkYSBfZTogc2VsZi5hZGRfYnRuLmNvbmZpZ3VyZShiZz0iI2ZmYjU0ZCIpKQog
ICAgICAgIHNlbGYuYWRkX2J0bi5iaW5kKCI8TGVhdmU+IiwgbGFtYmRhIF9lOiBzZWxmLmFkZF9i
dG4uY29uZmlndXJlKGJnPUFNQkVSKSkKCiAgICAgICAgIyAtLS0tIFByaW9yaXR5IGZpbHRlciBy
b3cgLS0tLQogICAgICAgIGZpbHRlcl9yb3cgPSB0ay5GcmFtZSh0YWJzX2JhciwgYmc9U1VSRkFD
RSkKICAgICAgICBmaWx0ZXJfcm93LnBhY2soZmlsbD0ieCIsIHBhZHg9MTIsIHBhZHk9KDAsIDgp
KQoKICAgICAgICBzZWxmLmZpbHRlcl9idG5zOiBkaWN0W3N0ciwgdGsuTGFiZWxdID0ge30KICAg
ICAgICBmb3Iga2V5LCBsYWJlbCBpbiAoKCJhbGwiLCAiQWxsIiksICgiaGlnaCIsICJIaWdoIiks
ICgibWVkaXVtIiwgIk1lZGl1bSIpLCAoImxvdyIsICJMb3ciKSk6CiAgICAgICAgICAgIGJ0biA9
IHRrLkxhYmVsKAogICAgICAgICAgICAgICAgZmlsdGVyX3JvdywKICAgICAgICAgICAgICAgIHRl
eHQ9bGFiZWwsCiAgICAgICAgICAgICAgICBmb250PXNlbGYuZl9zbWFsbCwKICAgICAgICAgICAg
ICAgIHBhZHg9OCwKICAgICAgICAgICAgICAgIHBhZHk9MiwKICAgICAgICAgICAgICAgIGN1cnNv
cj0iaGFuZDIiLAogICAgICAgICAgICApCiAgICAgICAgICAgIGJ0bi5wYWNrKHNpZGU9ImxlZnQi
LCBwYWR4PSgwLCA0KSkKICAgICAgICAgICAgYnRuLmJpbmQoIjxCdXR0b24tMT4iLCBsYW1iZGEg
X2UsIGs9a2V5OiBzZWxmLnNldF9maWx0ZXIoaykpCiAgICAgICAgICAgIHNlbGYuZmlsdGVyX2J0
bnNba2V5XSA9IGJ0bgoKICAgICAgICBzZWxmLnN1bW1hcnlfbGJsID0gdGsuTGFiZWwoZmlsdGVy
X3JvdywgdGV4dD0iIiwgYmc9U1VSRkFDRSwgZmc9TVVURURfU09GVCwgZm9udD1zZWxmLmZfc3Rh
bXApCiAgICAgICAgc2VsZi5zdW1tYXJ5X2xibC5wYWNrKHNpZGU9InJpZ2h0IikKCiAgICAgICAg
dGsuRnJhbWUoc2VsZi5jYXJkLCBiZz1FREdFLCBoZWlnaHQ9MSkucGFjayhmaWxsPSJ4IikKCiAg
ICAgICAgIyAtLS0tIElubGluZSBjb21wb3NlciAodG9nZ2xlZCB2aWEgKyBidXR0b24pIC0tLS0K
ICAgICAgICBzZWxmLmNvbXBvc2VyX2ZyYW1lID0gdGsuRnJhbWUoc2VsZi5jYXJkLCBiZz1BTUJF
Ul9TT0ZULCBwYWR4PTEyLCBwYWR5PTEwKQogICAgICAgIHNlbGYuX2J1aWxkX2NvbXBvc2VyKCkK
CiAgICAgICAgIyAtLS0tIFNjcm9sbGFibGUgbGlzdCB2aWV3cG9ydCAtLS0tCiAgICAgICAgc2Vs
Zi5saXN0X3dyYXAgPSB0ay5GcmFtZShzZWxmLmNhcmQsIGJnPUJHKQogICAgICAgIHNlbGYubGlz
dF93cmFwLnBhY2soZmlsbD0iYm90aCIsIGV4cGFuZD1UcnVlKQoKICAgICAgICBzZWxmLmxpc3Rf
Y2FudmFzID0gdGsuQ2FudmFzKHNlbGYubGlzdF93cmFwLCBiZz1CRywgaGlnaGxpZ2h0dGhpY2tu
ZXNzPTAsIGJkPTApCiAgICAgICAgc2VsZi5zY3JvbGxiYXIgPSB0ay5TY3JvbGxiYXIoc2VsZi5s
aXN0X3dyYXAsIG9yaWVudD0idmVydGljYWwiLCBjb21tYW5kPXNlbGYubGlzdF9jYW52YXMueXZp
ZXcsIHdpZHRoPTgpCiAgICAgICAgc2VsZi5saXN0X2NhbnZhcy5jb25maWd1cmUoeXNjcm9sbGNv
bW1hbmQ9c2VsZi5zY3JvbGxiYXIuc2V0KQoKICAgICAgICBzZWxmLml0ZW1zX2ZyYW1lID0gdGsu
RnJhbWUoc2VsZi5saXN0X2NhbnZhcywgYmc9QkcpCiAgICAgICAgc2VsZi5pdGVtc193aW5kb3cg
PSBzZWxmLmxpc3RfY2FudmFzLmNyZWF0ZV93aW5kb3coKDAsIDApLCB3aW5kb3c9c2VsZi5pdGVt
c19mcmFtZSwgYW5jaG9yPSJudyIpCgogICAgICAgIHNlbGYuaXRlbXNfZnJhbWUuYmluZCgiPENv
bmZpZ3VyZT4iLCBzZWxmLl9vbl9pdGVtc19jb25maWd1cmUpCiAgICAgICAgc2VsZi5saXN0X2Nh
bnZhcy5iaW5kKCI8Q29uZmlndXJlPiIsIHNlbGYuX29uX2NhbnZhc19jb25maWd1cmUpCiAgICAg
ICAgc2VsZi5saXN0X2NhbnZhcy5wYWNrKHNpZGU9ImxlZnQiLCBmaWxsPSJib3RoIiwgZXhwYW5k
PVRydWUpCiAgICAgICAgc2VsZi5zY3JvbGxiYXIucGFjayhzaWRlPSJyaWdodCIsIGZpbGw9Inki
KQoKICAgICAgICBzZWxmLnBhbmVsLmJpbmQoIjxNb3VzZVdoZWVsPiIsIHNlbGYuX29uX21vdXNl
d2hlZWwpCiAgICAgICAgc2VsZi5wYW5lbC5iaW5kKCI8QnV0dG9uLTQ+IiwgbGFtYmRhIF9lOiBz
ZWxmLmxpc3RfY2FudmFzLnl2aWV3X3Njcm9sbCgtMiwgInVuaXRzIikpCiAgICAgICAgc2VsZi5w
YW5lbC5iaW5kKCI8QnV0dG9uLTU+IiwgbGFtYmRhIF9lOiBzZWxmLmxpc3RfY2FudmFzLnl2aWV3
X3Njcm9sbCgyLCAidW5pdHMiKSkKCiAgICAgICAgIyAtLS0tIFVuZG8gdG9hc3QgKGhpZGRlbiB1
bmxlc3MgaXRlbSBkZWxldGVkKSAtLS0tCiAgICAgICAgc2VsZi51bmRvX2JhciA9IHRrLkZyYW1l
KHNlbGYuY2FyZCwgYmc9REVFUCwgcGFkeD0xMiwgcGFkeT03KQogICAgICAgIHNlbGYudW5kb19t
c2cgPSB0ay5MYWJlbChzZWxmLnVuZG9fYmFyLCB0ZXh0PSJEZWxldGVkIGl0ZW0iLCBiZz1ERUVQ
LCBmZz0iI2U4ZjNmNiIsIGZvbnQ9c2VsZi5mX3NtYWxsKQogICAgICAgIHNlbGYudW5kb19tc2cu
cGFjayhzaWRlPSJsZWZ0IikKICAgICAgICB1bmRvX2J0biA9IHRrLkxhYmVsKHNlbGYudW5kb19i
YXIsIHRleHQ9IlVuZG8iLCBiZz1ERUVQLCBmZz0iI2ZmZDA4OSIsIGZvbnQ9c2VsZi5mX3RhYiwg
Y3Vyc29yPSJoYW5kMiIsIHBhZHg9NikKICAgICAgICB1bmRvX2J0bi5wYWNrKHNpZGU9InJpZ2h0
IikKICAgICAgICB1bmRvX2J0bi5iaW5kKCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lOiBzZWxmLnVu
ZG9fZGVsZXRlKCkpCgogICAgICAgICMgLS0tLSBTdWJ0bGUgZm9vdGVyIC0tLS0KICAgICAgICBz
ZWxmLmZvb3Rfc2VwID0gdGsuRnJhbWUoc2VsZi5jYXJkLCBiZz1FREdFLCBoZWlnaHQ9MSkKICAg
ICAgICBzZWxmLmZvb3Rfc2VwLnBhY2soZmlsbD0ieCIpCiAgICAgICAgZm9vdCA9IHRrLkZyYW1l
KHNlbGYuY2FyZCwgYmc9U1VSRkFDRSkKICAgICAgICBmb290LnBhY2soZmlsbD0ieCIpCiAgICAg
ICAgdGsuTGFiZWwoZm9vdCwgdGV4dD0iU2F2ZWQgbG9jYWxseSDCtyAlQVBQREFUQSVcXGdicHNc
XEZhc3RwYWQiLCBiZz1TVVJGQUNFLCBmZz1NVVRFRF9TT0ZULCBmb250PXNlbGYuZl9zdGFtcCku
cGFjaygKICAgICAgICAgICAgc2lkZT0ibGVmdCIsIHBhZHg9MTIsIHBhZHk9NgogICAgICAgICkK
ICAgICAgICBmb2xkZXJfbGluayA9IHRrLkxhYmVsKGZvb3QsIHRleHQ9IkZvbGRlciIsIGJnPVNV
UkZBQ0UsIGZnPURFRVAsIGZvbnQ9c2VsZi5mX3N0YW1wLCBjdXJzb3I9ImhhbmQyIikKICAgICAg
ICBmb2xkZXJfbGluay5wYWNrKHNpZGU9InJpZ2h0IiwgcGFkeD0xMiwgcGFkeT02KQogICAgICAg
IGZvbGRlcl9saW5rLmJpbmQoIjxCdXR0b24tMT4iLCBsYW1iZGEgX2U6IG9wZW5fZm9sZGVyKGdl
dF9kYXRhX2RpcigpKSkKCiAgICAgICAgc2VsZi5fcmVuZGVyX2FsbCgpCgogICAgZGVmIF9sYXlv
dXRfcGFuZWxfY2hyb21lKHNlbGYsIHBoOiBpbnQpIC0+IE5vbmU6CiAgICAgICAgIiIiQXBwbHkg
cm91bmRlZCBjb3JuZXJzIHdpdGggYSBjb250aW51b3VzIDFweCBncmV5IGJvcmRlciBvbiBXaW4x
MSBhbmQgV2luMTAuIiIiCiAgICAgICAgc2VsZi5zaGVsbF9jYW52YXMuZGVsZXRlKCJmcmFtZSIp
CiAgICAgICAgc2VsZi5zaGVsbF9jYW52YXMuY29uZmlndXJlKHdpZHRoPVBBTkVMX1csIGhlaWdo
dD1waCkKCiAgICAgICAgaWYgc2VsZi5fdXNlX2R3bV9ib3JkZXI6CiAgICAgICAgICAgICMgV2lu
ZG93cyAxMSBEV00gaGFuZGxlcyBoYXJkd2FyZS1hbnRpYWxpYXNlZCByb3VuZGVkIGNvcm5lcnMg
KyAxcHggZ3JleSBib3JkZXIKICAgICAgICAgICAgY2xlYXJfd2luZG93X3JlZ2lvbihzZWxmLnBh
bmVsKQogICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5jb25maWd1cmUoYmc9QkcpCiAgICAg
ICAgICAgIHNlbGYuc2hlbGxfY2FudmFzLmNvb3JkcyhzZWxmLl9jYXJkX3dpbl9pZCwgMCwgMCkK
ICAgICAgICAgICAgc2VsZi5zaGVsbF9jYW52YXMuaXRlbWNvbmZpZ3VyZShzZWxmLl9jYXJkX3dp
bl9pZCwgd2lkdGg9UEFORUxfVywgaGVpZ2h0PXBoKQogICAgICAgIGVsc2U6CiAgICAgICAgICAg
ICMgRHJhdyBleGFjdCB1bmJyb2tlbiByb3VuZGVkIGdyZXkgYm9yZGVyICsgaW5uZXIgcm91bmRl
ZCBiYWNrZ3JvdW5kCiAgICAgICAgICAgIHIgPSBDT1JORVJfUgogICAgICAgICAgICBkID0gciAq
IDIKICAgICAgICAgICAgc2VsZi5zaGVsbF9jYW52YXMuY29uZmlndXJlKGJnPUtFWV9DT0xPUiBp
ZiBzeXMucGxhdGZvcm0gPT0gIndpbjMyIiBlbHNlIEJHKQogICAgICAgICAgICBzZWxmLnNoZWxs
X2NhbnZhcy5jcmVhdGVfcmVjdGFuZ2xlKAogICAgICAgICAgICAgICAgMCwgMCwgUEFORUxfVywg
cGgsCiAgICAgICAgICAgICAgICBmaWxsPUtFWV9DT0xPUiBpZiBzeXMucGxhdGZvcm0gPT0gIndp
bjMyIiBlbHNlIEJHLAogICAgICAgICAgICAgICAgb3V0bGluZT0iIiwKICAgICAgICAgICAgICAg
IHRhZ3M9ImZyYW1lIiwKICAgICAgICAgICAgKQogICAgICAgICAgICAjIEZpbGwgd2hvbGUgcm91
bmRlZCBib2R5IHdpdGggQkcgZmlyc3QKICAgICAgICAgICAgZHJhd19yb3VuZGVkX291dGxpbmUo
c2VsZi5zaGVsbF9jYW52YXMsIDAsIDAsIFBBTkVMX1cgLSAxLCBwaCAtIDEsIHIsICIiLCBCRywg
d2lkdGg9MSwgdGFncz0iZnJhbWUiKQoKICAgICAgICAgICAgIyBNYXRjaCB0b3Agcm91bmRlZCBj
YXAgdG8gREVFUCBoZWFkZXIgKHN0cmljdGx5IGluc2lkZSB0aGUgcm91bmRlZCBjb250b3VyKQog
ICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5jcmVhdGVfcmVjdGFuZ2xlKHIsIDEsIFBBTkVM
X1cgLSAxIC0gciwgciwgZmlsbD1ERUVQLCBvdXRsaW5lPSIiLCB0YWdzPSJmcmFtZSIpCiAgICAg
ICAgICAgIHNlbGYuc2hlbGxfY2FudmFzLmNyZWF0ZV9yZWN0YW5nbGUoMSwgciwgUEFORUxfVyAt
IDIsIHIgKyA4LCBmaWxsPURFRVAsIG91dGxpbmU9IiIsIHRhZ3M9ImZyYW1lIikKICAgICAgICAg
ICAgc2VsZi5zaGVsbF9jYW52YXMuY3JlYXRlX292YWwoMSwgMSwgZCwgZCwgZmlsbD1ERUVQLCBv
dXRsaW5lPSIiLCB0YWdzPSJmcmFtZSIpCiAgICAgICAgICAgIHNlbGYuc2hlbGxfY2FudmFzLmNy
ZWF0ZV9vdmFsKFBBTkVMX1cgLSAxIC0gZCwgMSwgUEFORUxfVyAtIDIsIGQsIGZpbGw9REVFUCwg
b3V0bGluZT0iIiwgdGFncz0iZnJhbWUiKQoKICAgICAgICAgICAgIyBNYXRjaCBib3R0b20gcm91
bmRlZCBjYXAgdG8gU1VSRkFDRSBmb290ZXIgKHN0cmljdGx5IGluc2lkZSB0aGUgcm91bmRlZCBj
b250b3VyKQogICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5jcmVhdGVfcmVjdGFuZ2xlKDEs
IHBoIC0gciAtIDgsIFBBTkVMX1cgLSAyLCBwaCAtIDEgLSByLCBmaWxsPVNVUkZBQ0UsIG91dGxp
bmU9IiIsIHRhZ3M9ImZyYW1lIikKICAgICAgICAgICAgc2VsZi5zaGVsbF9jYW52YXMuY3JlYXRl
X3JlY3RhbmdsZShyLCBwaCAtIDEgLSByLCBQQU5FTF9XIC0gMSAtIHIsIHBoIC0gMiwgZmlsbD1T
VVJGQUNFLCBvdXRsaW5lPSIiLCB0YWdzPSJmcmFtZSIpCiAgICAgICAgICAgIHNlbGYuc2hlbGxf
Y2FudmFzLmNyZWF0ZV9vdmFsKDEsIHBoIC0gMSAtIGQsIGQsIHBoIC0gMiwgZmlsbD1TVVJGQUNF
LCBvdXRsaW5lPSIiLCB0YWdzPSJmcmFtZSIpCiAgICAgICAgICAgIHNlbGYuc2hlbGxfY2FudmFz
LmNyZWF0ZV9vdmFsKFBBTkVMX1cgLSAxIC0gZCwgcGggLSAxIC0gZCwgUEFORUxfVyAtIDIsIHBo
IC0gMiwgZmlsbD1TVVJGQUNFLCBvdXRsaW5lPSIiLCB0YWdzPSJmcmFtZSIpCgogICAgICAgICAg
ICAjIEtlZXAgaW5uZXIgVGsgZnJhbWUgc3RyaWN0bHkgaW5zaWRlIHRoZSByb3VuZGVkIGFyY3Mg
b24gYWxsIDQgY29ybmVycwogICAgICAgICAgICBwYWRfeSA9IG1heCgxLCByIC0gaW50KCgyICog
ciAtIDEpICoqIDAuNSkgKyAxKQogICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5jb29yZHMo
c2VsZi5fY2FyZF93aW5faWQsIDEsIHBhZF95KQogICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZh
cy5pdGVtY29uZmlndXJlKHNlbGYuX2NhcmRfd2luX2lkLCB3aWR0aD1QQU5FTF9XIC0gMiwgaGVp
Z2h0PXBoIC0gcGFkX3kgKiAyKQoKICAgICAgICAgICAgIyBTdHJva2UgY29udGludW91cyBvdXRl
ciAxcHggZ3JleSBib3JkZXIgb24gYWxsIDQgY29ybmVycyBhbmQgYWxsIDQgc2lkZXMKICAgICAg
ICAgICAgZHJhd19yb3VuZGVkX291dGxpbmUoc2VsZi5zaGVsbF9jYW52YXMsIDAsIDAsIFBBTkVM
X1cgLSAxLCBwaCAtIDEsIHIsIEVER0VfU1RST05HLCAiIiwgd2lkdGg9MSwgdGFncz0iZnJhbWUi
KQogICAgICAgICAgICBzZWxmLnNoZWxsX2NhbnZhcy5pdGVtY29uZmlndXJlKCJmcmFtZSIsIHN0
YXRlPSJub3JtYWwiKQogICAgICAgICAgICBjbGVhcl93aW5kb3dfcmVnaW9uKHNlbGYucGFuZWwp
CgogICAgZGVmIF9idWlsZF9jb21wb3NlcihzZWxmKSAtPiBOb25lOgogICAgICAgIHNlbGYuY29t
cG9zZXJfdGl0bGUgPSB0ay5MYWJlbCgKICAgICAgICAgICAgc2VsZi5jb21wb3Nlcl9mcmFtZSwK
ICAgICAgICAgICAgdGV4dD0iTmV3IHRhc2siLAogICAgICAgICAgICBiZz1BTUJFUl9TT0ZULAog
ICAgICAgICAgICBmZz1ERUVQLAogICAgICAgICAgICBmb250PXNlbGYuZl90YWIsCiAgICAgICAg
KQogICAgICAgIHNlbGYuY29tcG9zZXJfdGl0bGUucGFjayhhbmNob3I9InciLCBwYWR5PSgwLCA1
KSkKCiAgICAgICAgaW5wdXRfYm9yZGVyID0gdGsuRnJhbWUoc2VsZi5jb21wb3Nlcl9mcmFtZSwg
Ymc9RURHRV9TVFJPTkcsIHBhZHg9MSwgcGFkeT0xKQogICAgICAgIGlucHV0X2JvcmRlci5wYWNr
KGZpbGw9IngiKQoKICAgICAgICBzZWxmLmNvbXBvc2VyX3RleHQgPSB0ay5UZXh0KAogICAgICAg
ICAgICBpbnB1dF9ib3JkZXIsCiAgICAgICAgICAgIGhlaWdodD0yLAogICAgICAgICAgICB3cmFw
PSJ3b3JkIiwKICAgICAgICAgICAgZm9udD1zZWxmLmZfYm9keSwKICAgICAgICAgICAgYmc9U1VS
RkFDRSwKICAgICAgICAgICAgZmc9VEVYVCwKICAgICAgICAgICAgcmVsaWVmPSJmbGF0IiwKICAg
ICAgICAgICAgYmQ9MCwKICAgICAgICAgICAgcGFkeD04LAogICAgICAgICAgICBwYWR5PTYsCiAg
ICAgICAgICAgIGluc2VydGJhY2tncm91bmQ9REVFUCwKICAgICAgICApCiAgICAgICAgc2VsZi5j
b21wb3Nlcl90ZXh0LnBhY2soZmlsbD0ieCIpCiAgICAgICAgc2VsZi5jb21wb3Nlcl90ZXh0LmJp
bmQoIjxSZXR1cm4+Iiwgc2VsZi5fb25fY29tcG9zZXJfcmV0dXJuKQogICAgICAgIHNlbGYuY29t
cG9zZXJfdGV4dC5iaW5kKCI8RXNjYXBlPiIsIGxhbWJkYSBfZTogc2VsZi5oaWRlX2NvbXBvc2Vy
KCkpCgogICAgICAgIGJvdHRvbSA9IHRrLkZyYW1lKHNlbGYuY29tcG9zZXJfZnJhbWUsIGJnPUFN
QkVSX1NPRlQpCiAgICAgICAgYm90dG9tLnBhY2soZmlsbD0ieCIsIHBhZHk9KDgsIDApKQoKICAg
ICAgICBzZWxmLnByaW9fcGlja2VyX2J0bnM6IGRpY3Rbc3RyLCB0ay5MYWJlbF0gPSB7fQogICAg
ICAgIGZvciBrZXkgaW4gKCJoaWdoIiwgIm1lZGl1bSIsICJsb3ciKToKICAgICAgICAgICAgbWV0
YSA9IFBSSU9SSVRZX01FVEFba2V5XQogICAgICAgICAgICBsYmwgPSB0ay5MYWJlbCgKICAgICAg
ICAgICAgICAgIGJvdHRvbSwKICAgICAgICAgICAgICAgIHRleHQ9ZiLil48ge21ldGFbJ2xhYmVs
J119IiwKICAgICAgICAgICAgICAgIGZvbnQ9c2VsZi5mX3NtYWxsLAogICAgICAgICAgICAgICAg
cGFkeD03LAogICAgICAgICAgICAgICAgcGFkeT0zLAogICAgICAgICAgICAgICAgY3Vyc29yPSJo
YW5kMiIsCiAgICAgICAgICAgICkKICAgICAgICAgICAgbGJsLnBhY2soc2lkZT0ibGVmdCIsIHBh
ZHg9KDAsIDQpKQogICAgICAgICAgICBsYmwuYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBfZSwg
az1rZXk6IHNlbGYuX3NldF9jb21wb3Nlcl9wcmlvcml0eShrKSkKICAgICAgICAgICAgc2VsZi5w
cmlvX3BpY2tlcl9idG5zW2tleV0gPSBsYmwKCiAgICAgICAgc2F2ZV9idG4gPSB0ay5MYWJlbCgK
ICAgICAgICAgICAgYm90dG9tLAogICAgICAgICAgICB0ZXh0PSJBZGQiLAogICAgICAgICAgICBi
Zz1ERUVQLAogICAgICAgICAgICBmZz0iI2ZmZmZmZiIsCiAgICAgICAgICAgIGZvbnQ9c2VsZi5m
X3RhYiwKICAgICAgICAgICAgcGFkeD0xMiwKICAgICAgICAgICAgcGFkeT0zLAogICAgICAgICAg
ICBjdXJzb3I9ImhhbmQyIiwKICAgICAgICApCiAgICAgICAgc2F2ZV9idG4ucGFjayhzaWRlPSJy
aWdodCIpCiAgICAgICAgc2F2ZV9idG4uYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBfZTogc2Vs
Zi5jb21taXRfY29tcG9zZXIoKSkKICAgICAgICBzYXZlX2J0bi5iaW5kKCI8RW50ZXI+IiwgbGFt
YmRhIF9lOiBzYXZlX2J0bi5jb25maWd1cmUoYmc9REVFUF9IT1ZFUikpCiAgICAgICAgc2F2ZV9i
dG4uYmluZCgiPExlYXZlPiIsIGxhbWJkYSBfZTogc2F2ZV9idG4uY29uZmlndXJlKGJnPURFRVAp
KQoKICAgICAgICBjYW5jZWxfYnRuID0gdGsuTGFiZWwoCiAgICAgICAgICAgIGJvdHRvbSwKICAg
ICAgICAgICAgdGV4dD0iQ2FuY2VsIiwKICAgICAgICAgICAgYmc9QU1CRVJfU09GVCwKICAgICAg
ICAgICAgZmc9TVVURUQsCiAgICAgICAgICAgIGZvbnQ9c2VsZi5mX3NtYWxsLAogICAgICAgICAg
ICBwYWR4PTgsCiAgICAgICAgICAgIHBhZHk9MywKICAgICAgICAgICAgY3Vyc29yPSJoYW5kMiIs
CiAgICAgICAgKQogICAgICAgIGNhbmNlbF9idG4ucGFjayhzaWRlPSJyaWdodCIsIHBhZHg9KDAs
IDQpKQogICAgICAgIGNhbmNlbF9idG4uYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBfZTogc2Vs
Zi5oaWRlX2NvbXBvc2VyKCkpCgogICAgICAgIHNlbGYuX3JlZnJlc2hfY29tcG9zZXJfcHJpb3Jp
dHkoKQoKICAgIGRlZiBfb25faXRlbXNfY29uZmlndXJlKHNlbGYsIF9lPU5vbmUpIC0+IE5vbmU6
CiAgICAgICAgc2VsZi5saXN0X2NhbnZhcy5jb25maWd1cmUoc2Nyb2xscmVnaW9uPXNlbGYubGlz
dF9jYW52YXMuYmJveCgiYWxsIikpCgogICAgZGVmIF9vbl9jYW52YXNfY29uZmlndXJlKHNlbGYs
IGV2ZW50KSAtPiBOb25lOgogICAgICAgIHNlbGYubGlzdF9jYW52YXMuaXRlbWNvbmZpZ3VyZShz
ZWxmLml0ZW1zX3dpbmRvdywgd2lkdGg9ZXZlbnQud2lkdGgpCgogICAgZGVmIF9vbl9tb3VzZXdo
ZWVsKHNlbGYsIGV2ZW50KSAtPiBOb25lOgogICAgICAgIGlmIGV2ZW50LmRlbHRhOgogICAgICAg
ICAgICBzZWxmLmxpc3RfY2FudmFzLnl2aWV3X3Njcm9sbChpbnQoLTEgKiAoZXZlbnQuZGVsdGEg
LyAxMjApKSwgInVuaXRzIikKCiAgICAjIC0tLS0tLS0tLS0tLS0tLS0gQXV0by1jb2xsYXBzZSB3
aGVuIGNsaWNraW5nIGFueXdoZXJlIG91dHNpZGUgLS0tLS0tLS0tLS0tLS0tLQogICAgZGVmIF9v
bl9wYW5lbF9mb2N1c19vdXQoc2VsZiwgX2U9Tm9uZSkgLT4gTm9uZToKICAgICAgICBpZiBub3Qg
c2VsZi5pc19vcGVuIG9yIHNlbGYucGlubmVkIG9yIHNlbGYuX21lbnVfb3BlbjoKICAgICAgICAg
ICAgcmV0dXJuCiAgICAgICAgc2VsZi5yb290LmFmdGVyKDE0MCwgc2VsZi5fY2hlY2tfZm9jdXNf
bGVmdCkKCiAgICBkZWYgX2NoZWNrX2ZvY3VzX2xlZnQoc2VsZikgLT4gTm9uZToKICAgICAgICBp
ZiBub3Qgc2VsZi5pc19vcGVuIG9yIHNlbGYucGlubmVkIG9yIHNlbGYuX21lbnVfb3BlbjoKICAg
ICAgICAgICAgcmV0dXJuCiAgICAgICAgdHJ5OgogICAgICAgICAgICBmb2N1c2VkID0gc2VsZi5w
YW5lbC5mb2N1c19kaXNwbGF5b2YoKQogICAgICAgICAgICBpZiBmb2N1c2VkIGlzIG5vdCBOb25l
IGFuZCBzdHIoZm9jdXNlZCkuc3RhcnRzd2l0aChzdHIoc2VsZi5wYW5lbCkpOgogICAgICAgICAg
ICAgICAgcmV0dXJuCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAgcGFzcwog
ICAgICAgIGlmIHN5cy5wbGF0Zm9ybSA9PSAid2luMzIiOgogICAgICAgICAgICB0cnk6CiAgICAg
ICAgICAgICAgICBmZyA9IGN0eXBlcy53aW5kbGwudXNlcjMyLkdldEZvcmVncm91bmRXaW5kb3co
KQogICAgICAgICAgICAgICAgaWYgZmcgPT0gX2dldF9od25kKHNlbGYucGFuZWwpOgogICAgICAg
ICAgICAgICAgICAgIHJldHVybgogICAgICAgICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAg
ICAgICAgICAgcGFzcwogICAgICAgIHNlbGYuY2xvc2VfcGFuZWwoKQoKICAgIGRlZiBfc3RhcnRf
b3V0c2lkZV9jbGlja193YXRjaGVyKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgc2VsZi5fc3RvcF9v
dXRzaWRlX2NsaWNrX3dhdGNoZXIoKQogICAgICAgIHNlbGYuX3ByZXZfbW91c2VfZG93biA9IEZh
bHNlCiAgICAgICAgaWYgc3lzLnBsYXRmb3JtICE9ICJ3aW4zMiI6CiAgICAgICAgICAgIHJldHVy
bgoKICAgICAgICBkZWYgcG9sbCgpIC0+IE5vbmU6CiAgICAgICAgICAgIGlmIG5vdCBzZWxmLmlz
X29wZW46CiAgICAgICAgICAgICAgICBzZWxmLl9vdXRzaWRlX3BvbGxfam9iID0gTm9uZQogICAg
ICAgICAgICAgICAgcmV0dXJuCiAgICAgICAgICAgIGlmIG5vdCBzZWxmLnBpbm5lZCBhbmQgbm90
IHNlbGYuX21lbnVfb3BlbjoKICAgICAgICAgICAgICAgIHRyeToKICAgICAgICAgICAgICAgICAg
ICB1c2VyMzIgPSBjdHlwZXMud2luZGxsLnVzZXIzMgogICAgICAgICAgICAgICAgICAgIGxfZG93
biA9IGJvb2wodXNlcjMyLkdldEFzeW5jS2V5U3RhdGUoMHgwMSkgJiAweDgwMDApCiAgICAgICAg
ICAgICAgICAgICAgcl9kb3duID0gYm9vbCh1c2VyMzIuR2V0QXN5bmNLZXlTdGF0ZSgweDAyKSAm
IDB4ODAwMCkKICAgICAgICAgICAgICAgICAgICBpc19kb3duID0gbF9kb3duIG9yIHJfZG93bgog
ICAgICAgICAgICAgICAgICAgIGlmIGlzX2Rvd24gYW5kIG5vdCBzZWxmLl9wcmV2X21vdXNlX2Rv
d246CiAgICAgICAgICAgICAgICAgICAgICAgIHB4LCBweSA9IHNlbGYucGFuZWwud2luZm9fcG9p
bnRlcnh5KCkKICAgICAgICAgICAgICAgICAgICAgICAgeDEgPSBzZWxmLnBhbmVsLndpbmZvX3Jv
b3R4KCkKICAgICAgICAgICAgICAgICAgICAgICAgeTEgPSBzZWxmLnBhbmVsLndpbmZvX3Jvb3R5
KCkKICAgICAgICAgICAgICAgICAgICAgICAgeDIgPSB4MSArIHNlbGYucGFuZWwud2luZm9fd2lk
dGgoKQogICAgICAgICAgICAgICAgICAgICAgICB5MiA9IHkxICsgc2VsZi5wYW5lbC53aW5mb19o
ZWlnaHQoKQogICAgICAgICAgICAgICAgICAgICAgICBpZiBub3QgKHgxIDw9IHB4IDw9IHgyIGFu
ZCB5MSA8PSBweSA8PSB5Mik6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzZWxmLl9wcmV2
X21vdXNlX2Rvd24gPSBpc19kb3duCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBzZWxmLmNs
b3NlX3BhbmVsKCkKICAgICAgICAgICAgICAgICAgICAgICAgICAgIHJldHVybgogICAgICAgICAg
ICAgICAgICAgIHNlbGYuX3ByZXZfbW91c2VfZG93biA9IGlzX2Rvd24KICAgICAgICAgICAgICAg
IGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgICAgICAgICAgcGFzcwogICAgICAgICAgICBz
ZWxmLl9vdXRzaWRlX3BvbGxfam9iID0gc2VsZi5yb290LmFmdGVyKDY1LCBwb2xsKQoKICAgICAg
ICBzZWxmLl9vdXRzaWRlX3BvbGxfam9iID0gc2VsZi5yb290LmFmdGVyKDEyMCwgcG9sbCkKCiAg
ICBkZWYgX3N0b3Bfb3V0c2lkZV9jbGlja193YXRjaGVyKHNlbGYpIC0+IE5vbmU6CiAgICAgICAg
aWYgc2VsZi5fb3V0c2lkZV9wb2xsX2pvYjoKICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAg
ICAgc2VsZi5yb290LmFmdGVyX2NhbmNlbChzZWxmLl9vdXRzaWRlX3BvbGxfam9iKQogICAgICAg
ICAgICBleGNlcHQgRXhjZXB0aW9uOgogICAgICAgICAgICAgICAgcGFzcwogICAgICAgICAgICBz
ZWxmLl9vdXRzaWRlX3BvbGxfam9iID0gTm9uZQoKICAgICMgLS0tLS0tLS0tLS0tLS0tLSBQYW5l
bCBvcGVuIC8gY2xvc2UgLS0tLS0tLS0tLS0tLS0tLQogICAgZGVmIG9wZW5fcGFuZWwoc2VsZikg
LT4gTm9uZToKICAgICAgICBzZWxmLmlzX29wZW4gPSBUcnVlCiAgICAgICAgc2VsZi5fcGlsbF9o
b3ZlciA9IEZhbHNlCiAgICAgICAgc2VsZi5yb290LndpdGhkcmF3KCkKCiAgICAgICAgcGggPSBt
aW4oUEFORUxfSCwgc2VsZi5zY3JlZW5faCAtIDY0KQogICAgICAgIHB4ID0gc2VsZi5zY3JlZW5f
dyAtIFBBTkVMX1cgLSBQQU5FTF9NQVJHSU5fUklHSFQKICAgICAgICBweSA9IG1heCgxMiwgbWlu
KHNlbGYudG9wX3ksIHNlbGYuc2NyZWVuX2ggLSBwaCAtIDQ4KSkKCiAgICAgICAgc2VsZi5wYW5l
bC5nZW9tZXRyeShmIntQQU5FTF9XfXh7cGh9K3tweH0re3B5fSIpCiAgICAgICAgc2VsZi5wYW5l
bC5hdHRyaWJ1dGVzKCItdG9wbW9zdCIsIHNlbGYucGlubmVkKQogICAgICAgIHNlbGYucGFuZWwu
ZGVpY29uaWZ5KCkKICAgICAgICBzZWxmLnBhbmVsLmxpZnQoKQogICAgICAgIHNlbGYucGFuZWwu
Zm9jdXNfZm9yY2UoKQoKICAgICAgICBoaWRlX2Zyb21fdGFza2JhcihzZWxmLnBhbmVsKQogICAg
ICAgIHNlbGYuX3VzZV9kd21fYm9yZGVyID0gdHJ5X2FwcGx5X2R3bV9yb3VuZGVkX2JvcmRlcihz
ZWxmLnBhbmVsLCBFREdFX1NUUk9ORykKICAgICAgICBzZWxmLl9sYXlvdXRfcGFuZWxfY2hyb21l
KHBoKQogICAgICAgIHNlbGYuX3JlbmRlcl9hbGwoKQogICAgICAgIHNlbGYuX3N0YXJ0X291dHNp
ZGVfY2xpY2tfd2F0Y2hlcigpCgogICAgZGVmIGNsb3NlX3BhbmVsKHNlbGYpIC0+IE5vbmU6CiAg
ICAgICAgc2VsZi5fc3RvcF9vdXRzaWRlX2NsaWNrX3dhdGNoZXIoKQogICAgICAgIHNlbGYuZWRp
dGluZ19pZCA9IE5vbmUKICAgICAgICBzZWxmLmhpZGVfY29tcG9zZXIoKQogICAgICAgIHNlbGYu
aXNfb3BlbiA9IEZhbHNlCiAgICAgICAgc2VsZi5wYW5lbC53aXRoZHJhdygpCiAgICAgICAgc2Vs
Zi5fcGlsbF94ID0gc2VsZi5zY3JlZW5fdyAtIFBJTExfVyArIFBJTExfVFVDSwogICAgICAgIHNl
bGYucm9vdC5nZW9tZXRyeShmIntQSUxMX1d9eHtQSUxMX0h9K3tzZWxmLl9waWxsX3h9K3tzZWxm
LnRvcF95fSIpCiAgICAgICAgc2VsZi5yb290LmF0dHJpYnV0ZXMoIi10b3Btb3N0Iiwgc2VsZi5w
aW5uZWQpCiAgICAgICAgc2VsZi5yb290LmRlaWNvbmlmeSgpCiAgICAgICAgc2VsZi5fZHJhd19w
aWxsKCkKICAgICAgICBzZWxmLnJvb3QuYWZ0ZXIoMjAsIHNlbGYuX3N0eWxlX3BpbGxfd2luZG93
KQoKICAgIGRlZiBfb25fZXNjYXBlKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgaWYgc2VsZi5lZGl0
aW5nX2lkIGlzIG5vdCBOb25lOgogICAgICAgICAgICBzZWxmLmVkaXRpbmdfaWQgPSBOb25lCiAg
ICAgICAgICAgIHNlbGYuX3JlbmRlcl9pdGVtcygpCiAgICAgICAgZWxpZiBzZWxmLmNvbXBvc2Vy
X29wZW46CiAgICAgICAgICAgIHNlbGYuaGlkZV9jb21wb3NlcigpCiAgICAgICAgZWxpZiBub3Qg
c2VsZi5waW5uZWQ6CiAgICAgICAgICAgIHNlbGYuY2xvc2VfcGFuZWwoKQoKICAgIGRlZiB0b2dn
bGVfcGluKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgc2VsZi5waW5uZWQgPSBub3Qgc2VsZi5waW5u
ZWQKICAgICAgICBzZWxmLmRhdGFbInNldHRpbmdzIl1bInBpbm5lZCJdID0gc2VsZi5waW5uZWQK
ICAgICAgICBzYXZlX3N0b3JlKHNlbGYuZGF0YSkKICAgICAgICBzZWxmLnBhbmVsLmF0dHJpYnV0
ZXMoIi10b3Btb3N0Iiwgc2VsZi5waW5uZWQpCiAgICAgICAgc2VsZi5yb290LmF0dHJpYnV0ZXMo
Ii10b3Btb3N0Iiwgc2VsZi5waW5uZWQpCiAgICAgICAgc2VsZi5waW5fYnRuLmNvbmZpZ3VyZSgK
ICAgICAgICAgICAgdGV4dD0iUGlubmVkIiBpZiBzZWxmLnBpbm5lZCBlbHNlICJQaW4iLAogICAg
ICAgICAgICBiZz0iIzE1NTM2NyIgaWYgc2VsZi5waW5uZWQgZWxzZSBERUVQLAogICAgICAgICAg
ICBmZz0iI2ZmZDA4OSIgaWYgc2VsZi5waW5uZWQgZWxzZSAiI2NiZTBlNiIsCiAgICAgICAgKQoK
ICAgICMgLS0tLS0tLS0tLS0tLS0tLSBUYWJzLCBmaWx0ZXIgJiBjb21wb3NlciAtLS0tLS0tLS0t
LS0tLS0tCiAgICBkZWYgc3dpdGNoX3RhYihzZWxmLCB0YWI6IHN0cikgLT4gTm9uZToKICAgICAg
ICBpZiB0YWIgbm90IGluICgibm90ZXMiLCAidGFza3MiKToKICAgICAgICAgICAgcmV0dXJuCiAg
ICAgICAgc2VsZi5hY3RpdmVfdGFiID0gdGFiCiAgICAgICAgc2VsZi5lZGl0aW5nX2lkID0gTm9u
ZQogICAgICAgIHNlbGYuZGF0YVsic2V0dGluZ3MiXVsiYWN0aXZlX3RhYiJdID0gdGFiCiAgICAg
ICAgc2F2ZV9zdG9yZShzZWxmLmRhdGEpCiAgICAgICAgc2VsZi5jb21wb3Nlcl90aXRsZS5jb25m
aWd1cmUodGV4dD0iTmV3IG5vdGUiIGlmIHRhYiA9PSAibm90ZXMiIGVsc2UgIk5ldyB0YXNrIikK
ICAgICAgICBzZWxmLl9yZW5kZXJfYWxsKCkKICAgICAgICBzZWxmLmxpc3RfY2FudmFzLnl2aWV3
X21vdmV0bygwKQoKICAgIGRlZiBzZXRfZmlsdGVyKHNlbGYsIGtleTogc3RyKSAtPiBOb25lOgog
ICAgICAgIHNlbGYucHJpb3JpdHlfZmlsdGVyID0ga2V5CiAgICAgICAgc2VsZi5fcmVuZGVyX2Fs
bCgpCgogICAgZGVmIHRvZ2dsZV9jb21wb3NlcihzZWxmKSAtPiBOb25lOgogICAgICAgIGlmIHNl
bGYuY29tcG9zZXJfb3BlbjoKICAgICAgICAgICAgc2VsZi5oaWRlX2NvbXBvc2VyKCkKICAgICAg
ICBlbHNlOgogICAgICAgICAgICBzZWxmLnNob3dfY29tcG9zZXIoKQoKICAgIGRlZiBzaG93X2Nv
bXBvc2VyKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgc2VsZi5jb21wb3Nlcl90aXRsZS5jb25maWd1
cmUodGV4dD0iTmV3IG5vdGUiIGlmIHNlbGYuYWN0aXZlX3RhYiA9PSAibm90ZXMiIGVsc2UgIk5l
dyB0YXNrIikKICAgICAgICBpZiBub3Qgc2VsZi5jb21wb3Nlcl9vcGVuOgogICAgICAgICAgICBz
ZWxmLmNvbXBvc2VyX29wZW4gPSBUcnVlCiAgICAgICAgICAgIHNlbGYuY29tcG9zZXJfZnJhbWUu
cGFjayhmaWxsPSJ4IiwgYmVmb3JlPXNlbGYubGlzdF93cmFwKQogICAgICAgIHNlbGYuY29tcG9z
ZXJfdGV4dC5mb2N1c19zZXQoKQoKICAgIGRlZiBoaWRlX2NvbXBvc2VyKHNlbGYpIC0+IE5vbmU6
CiAgICAgICAgaWYgc2VsZi5jb21wb3Nlcl9vcGVuOgogICAgICAgICAgICBzZWxmLmNvbXBvc2Vy
X29wZW4gPSBGYWxzZQogICAgICAgICAgICBzZWxmLmNvbXBvc2VyX2ZyYW1lLnBhY2tfZm9yZ2V0
KCkKICAgICAgICBzZWxmLmNvbXBvc2VyX3RleHQuZGVsZXRlKCIxLjAiLCAiZW5kIikKCiAgICBk
ZWYgX3NldF9jb21wb3Nlcl9wcmlvcml0eShzZWxmLCBrZXk6IHN0cikgLT4gTm9uZToKICAgICAg
ICBzZWxmLmNvbXBvc2VyX3ByaW9yaXR5ID0ga2V5CiAgICAgICAgc2VsZi5fcmVmcmVzaF9jb21w
b3Nlcl9wcmlvcml0eSgpCgogICAgZGVmIF9yZWZyZXNoX2NvbXBvc2VyX3ByaW9yaXR5KHNlbGYp
IC0+IE5vbmU6CiAgICAgICAgZm9yIGtleSwgbGJsIGluIHNlbGYucHJpb19waWNrZXJfYnRucy5p
dGVtcygpOgogICAgICAgICAgICBtZXRhID0gUFJJT1JJVFlfTUVUQVtrZXldCiAgICAgICAgICAg
IGlmIGtleSA9PSBzZWxmLmNvbXBvc2VyX3ByaW9yaXR5OgogICAgICAgICAgICAgICAgbGJsLmNv
bmZpZ3VyZShiZz1tZXRhWyJjb2xvciJdLCBmZz0iI2ZmZmZmZiIpCiAgICAgICAgICAgIGVsc2U6
CiAgICAgICAgICAgICAgICBsYmwuY29uZmlndXJlKGJnPVNVUkZBQ0UsIGZnPW1ldGFbInRleHQi
XSkKCiAgICBkZWYgX29uX2NvbXBvc2VyX3JldHVybihzZWxmLCBldmVudCkgLT4gc3RyIHwgTm9u
ZToKICAgICAgICBpZiBldmVudC5zdGF0ZSAmIDB4MDAwMToKICAgICAgICAgICAgcmV0dXJuIE5v
bmUKICAgICAgICBzZWxmLmNvbW1pdF9jb21wb3NlcigpCiAgICAgICAgcmV0dXJuICJicmVhayIK
CiAgICBkZWYgY29tbWl0X2NvbXBvc2VyKHNlbGYpIC0+IE5vbmU6CiAgICAgICAgdGV4dCA9IHNl
bGYuY29tcG9zZXJfdGV4dC5nZXQoIjEuMCIsICJlbmQiKS5zdHJpcCgpCiAgICAgICAgaWYgbm90
IHRleHQ6CiAgICAgICAgICAgIHNlbGYuY29tcG9zZXJfdGV4dC5mb2N1c19zZXQoKQogICAgICAg
ICAgICByZXR1cm4KICAgICAgICBpdGVtID0gewogICAgICAgICAgICAiaWQiOiB1dWlkLnV1aWQ0
KCkuaGV4WzoxMF0sCiAgICAgICAgICAgICJ0ZXh0IjogdGV4dCwKICAgICAgICAgICAgInByaW9y
aXR5Ijogc2VsZi5jb21wb3Nlcl9wcmlvcml0eSwKICAgICAgICAgICAgImNyZWF0ZWRfYXQiOiBu
b3dfaXNvKCksCiAgICAgICAgICAgICJjb21wbGV0ZWQiOiBGYWxzZSwKICAgICAgICAgICAgImNv
bXBsZXRlZF9hdCI6IE5vbmUsCiAgICAgICAgfQogICAgICAgIHNlbGYuZGF0YVtzZWxmLmFjdGl2
ZV90YWJdLmluc2VydCgwLCBpdGVtKQogICAgICAgIHNhdmVfc3RvcmUoc2VsZi5kYXRhKQogICAg
ICAgIHNlbGYuaGlkZV9jb21wb3NlcigpCiAgICAgICAgc2VsZi5fcmVuZGVyX2FsbCgpCiAgICAg
ICAgc2VsZi5saXN0X2NhbnZhcy55dmlld19tb3ZldG8oMCkKCiAgICAjIC0tLS0tLS0tLS0tLS0t
LS0gSXRlbSBtdXRhdGlvbnMgLS0tLS0tLS0tLS0tLS0tLQogICAgZGVmIHRvZ2dsZV9jb21wbGV0
ZShzZWxmLCBpdGVtX2lkOiBzdHIpIC0+IE5vbmU6CiAgICAgICAgYnVja2V0ID0gc2VsZi5kYXRh
W3NlbGYuYWN0aXZlX3RhYl0KICAgICAgICBmb3IgaXRlbSBpbiBidWNrZXQ6CiAgICAgICAgICAg
IGlmIGl0ZW1bImlkIl0gPT0gaXRlbV9pZDoKICAgICAgICAgICAgICAgIG5ld19zdGF0ZSA9IG5v
dCBib29sKGl0ZW0uZ2V0KCJjb21wbGV0ZWQiKSkKICAgICAgICAgICAgICAgIGl0ZW1bImNvbXBs
ZXRlZCJdID0gbmV3X3N0YXRlCiAgICAgICAgICAgICAgICBpdGVtWyJjb21wbGV0ZWRfYXQiXSA9
IG5vd19pc28oKSBpZiBuZXdfc3RhdGUgZWxzZSBOb25lCiAgICAgICAgICAgICAgICBzYXZlX3N0
b3JlKHNlbGYuZGF0YSkKICAgICAgICAgICAgICAgIHNlbGYuX3JlbmRlcl9hbGwoKQogICAgICAg
ICAgICAgICAgcmV0dXJuCgogICAgZGVmIGN5Y2xlX3ByaW9yaXR5KHNlbGYsIGl0ZW1faWQ6IHN0
cikgLT4gTm9uZToKICAgICAgICBidWNrZXQgPSBzZWxmLmRhdGFbc2VsZi5hY3RpdmVfdGFiXQog
ICAgICAgIGZvciBpdGVtIGluIGJ1Y2tldDoKICAgICAgICAgICAgaWYgaXRlbVsiaWQiXSA9PSBp
dGVtX2lkOgogICAgICAgICAgICAgICAgY3VyID0gaXRlbS5nZXQoInByaW9yaXR5IiwgIm1lZGl1
bSIpCiAgICAgICAgICAgICAgICBpdGVtWyJwcmlvcml0eSJdID0gUFJJT1JJVFlfQ1lDTEUuZ2V0
KGN1ciwgIm1lZGl1bSIpCiAgICAgICAgICAgICAgICBzYXZlX3N0b3JlKHNlbGYuZGF0YSkKICAg
ICAgICAgICAgICAgIHNlbGYuX3JlbmRlcl9hbGwoKQogICAgICAgICAgICAgICAgcmV0dXJuCgog
ICAgZGVmIGRlbGV0ZV9pdGVtKHNlbGYsIGl0ZW1faWQ6IHN0cikgLT4gTm9uZToKICAgICAgICBi
dWNrZXQgPSBzZWxmLmRhdGFbc2VsZi5hY3RpdmVfdGFiXQogICAgICAgIGZvciBpZHgsIGl0ZW0g
aW4gZW51bWVyYXRlKGJ1Y2tldCk6CiAgICAgICAgICAgIGlmIGl0ZW1bImlkIl0gPT0gaXRlbV9p
ZDoKICAgICAgICAgICAgICAgIHJlbW92ZWQgPSBidWNrZXQucG9wKGlkeCkKICAgICAgICAgICAg
ICAgIHNhdmVfc3RvcmUoc2VsZi5kYXRhKQogICAgICAgICAgICAgICAgc2VsZi51bmRvX3BheWxv
YWQgPSAoc2VsZi5hY3RpdmVfdGFiLCByZW1vdmVkLCBpZHgpCiAgICAgICAgICAgICAgICBzZWxm
Ll9zaG93X3VuZG9fdG9hc3QoKQogICAgICAgICAgICAgICAgc2VsZi5fcmVuZGVyX2FsbCgpCiAg
ICAgICAgICAgICAgICByZXR1cm4KCiAgICBkZWYgX3Nob3dfdW5kb190b2FzdChzZWxmKSAtPiBO
b25lOgogICAgICAgIGlmIHNlbGYuX3VuZG9fam9iOgogICAgICAgICAgICBzZWxmLnJvb3QuYWZ0
ZXJfY2FuY2VsKHNlbGYuX3VuZG9fam9iKQogICAgICAgIGxhYmVsID0gIk5vdGUgZGVsZXRlZCIg
aWYgc2VsZi5hY3RpdmVfdGFiID09ICJub3RlcyIgZWxzZSAiVGFzayBkZWxldGVkIgogICAgICAg
IHNlbGYudW5kb19tc2cuY29uZmlndXJlKHRleHQ9bGFiZWwpCiAgICAgICAgc2VsZi51bmRvX2Jh
ci5wYWNrKGZpbGw9IngiLCBiZWZvcmU9c2VsZi5mb290X3NlcCkKICAgICAgICBzZWxmLl91bmRv
X2pvYiA9IHNlbGYucm9vdC5hZnRlcig0NTAwLCBzZWxmLl9oaWRlX3VuZG9fdG9hc3QpCgogICAg
ZGVmIF9oaWRlX3VuZG9fdG9hc3Qoc2VsZikgLT4gTm9uZToKICAgICAgICBzZWxmLl91bmRvX2pv
YiA9IE5vbmUKICAgICAgICBzZWxmLnVuZG9fcGF5bG9hZCA9IE5vbmUKICAgICAgICBzZWxmLnVu
ZG9fYmFyLnBhY2tfZm9yZ2V0KCkKCiAgICBkZWYgdW5kb19kZWxldGUoc2VsZikgLT4gTm9uZToK
ICAgICAgICBpZiBub3Qgc2VsZi51bmRvX3BheWxvYWQ6CiAgICAgICAgICAgIHJldHVybgogICAg
ICAgIHRhYiwgaXRlbSwgaWR4ID0gc2VsZi51bmRvX3BheWxvYWQKICAgICAgICBidWNrZXQgPSBz
ZWxmLmRhdGFbdGFiXQogICAgICAgIGJ1Y2tldC5pbnNlcnQobWluKGlkeCwgbGVuKGJ1Y2tldCkp
LCBpdGVtKQogICAgICAgIHNhdmVfc3RvcmUoc2VsZi5kYXRhKQogICAgICAgIHNlbGYuX2hpZGVf
dW5kb190b2FzdCgpCiAgICAgICAgc2VsZi5hY3RpdmVfdGFiID0gdGFiCiAgICAgICAgc2VsZi5f
cmVuZGVyX2FsbCgpCgogICAgZGVmIGNsZWFyX2NvbXBsZXRlZChzZWxmKSAtPiBOb25lOgogICAg
ICAgIGJ1Y2tldCA9IHNlbGYuZGF0YVtzZWxmLmFjdGl2ZV90YWJdCiAgICAgICAgcmVtYWluaW5n
ID0gW2kgZm9yIGkgaW4gYnVja2V0IGlmIG5vdCBpLmdldCgiY29tcGxldGVkIildCiAgICAgICAg
aWYgbGVuKHJlbWFpbmluZykgPT0gbGVuKGJ1Y2tldCk6CiAgICAgICAgICAgIHJldHVybgogICAg
ICAgIHNlbGYuZGF0YVtzZWxmLmFjdGl2ZV90YWJdID0gcmVtYWluaW5nCiAgICAgICAgc2F2ZV9z
dG9yZShzZWxmLmRhdGEpCiAgICAgICAgc2VsZi5fcmVuZGVyX2FsbCgpCgogICAgZGVmIHRvZ2ds
ZV9jb21wbGV0ZWRfc2VjdGlvbihzZWxmKSAtPiBOb25lOgogICAgICAgIGNvbGxhcHNlZCA9IHNl
bGYuZGF0YVsic2V0dGluZ3MiXS5zZXRkZWZhdWx0KCJjb21wbGV0ZWRfY29sbGFwc2VkIiwgeyJu
b3RlcyI6IEZhbHNlLCAidGFza3MiOiBGYWxzZX0pCiAgICAgICAgY29sbGFwc2VkW3NlbGYuYWN0
aXZlX3RhYl0gPSBub3QgYm9vbChjb2xsYXBzZWQuZ2V0KHNlbGYuYWN0aXZlX3RhYiwgRmFsc2Up
KQogICAgICAgIHNhdmVfc3RvcmUoc2VsZi5kYXRhKQogICAgICAgIHNlbGYuX3JlbmRlcl9pdGVt
cygpCgogICAgZGVmIHNhdmVfZWRpdChzZWxmLCBpdGVtX2lkOiBzdHIsIG5ld190ZXh0OiBzdHIp
IC0+IE5vbmU6CiAgICAgICAgdGV4dCA9IG5ld190ZXh0LnN0cmlwKCkKICAgICAgICBzZWxmLmVk
aXRpbmdfaWQgPSBOb25lCiAgICAgICAgaWYgdGV4dDoKICAgICAgICAgICAgZm9yIGl0ZW0gaW4g
c2VsZi5kYXRhW3NlbGYuYWN0aXZlX3RhYl06CiAgICAgICAgICAgICAgICBpZiBpdGVtWyJpZCJd
ID09IGl0ZW1faWQ6CiAgICAgICAgICAgICAgICAgICAgaXRlbVsidGV4dCJdID0gdGV4dAogICAg
ICAgICAgICAgICAgICAgIHNhdmVfc3RvcmUoc2VsZi5kYXRhKQogICAgICAgICAgICAgICAgICAg
IGJyZWFrCiAgICAgICAgc2VsZi5fcmVuZGVyX2l0ZW1zKCkKCiAgICAjIC0tLS0tLS0tLS0tLS0t
LS0gUmVuZGVyaW5nIC0tLS0tLS0tLS0tLS0tLS0KICAgIGRlZiBfcmVuZGVyX2FsbChzZWxmKSAt
PiBOb25lOgogICAgICAgIGNvdW50cyA9IHNlbGYuX2NvdW50cygpCiAgICAgICAgc2VsZi5fZHJh
d19waWxsKCkKCiAgICAgICAgc2VsZi50YWJfbm90ZXNfYnRuLmNvbmZpZ3VyZSgKICAgICAgICAg
ICAgdGV4dD1mIk5vdGVzICh7Y291bnRzWydub3RlcyddfSkiLAogICAgICAgICAgICBiZz1TVVJG
QUNFIGlmIHNlbGYuYWN0aXZlX3RhYiA9PSAibm90ZXMiIGVsc2UgU1VSRkFDRV9TVUJUTEUsCiAg
ICAgICAgICAgIGZnPURFRVAgaWYgc2VsZi5hY3RpdmVfdGFiID09ICJub3RlcyIgZWxzZSBNVVRF
RCwKICAgICAgICApCiAgICAgICAgc2VsZi50YWJfdGFza3NfYnRuLmNvbmZpZ3VyZSgKICAgICAg
ICAgICAgdGV4dD1mIlRhc2tzICh7Y291bnRzWyd0YXNrcyddfSkiLAogICAgICAgICAgICBiZz1T
VVJGQUNFIGlmIHNlbGYuYWN0aXZlX3RhYiA9PSAidGFza3MiIGVsc2UgU1VSRkFDRV9TVUJUTEUs
CiAgICAgICAgICAgIGZnPURFRVAgaWYgc2VsZi5hY3RpdmVfdGFiID09ICJ0YXNrcyIgZWxzZSBN
VVRFRCwKICAgICAgICApCgogICAgICAgIGZvciBrZXksIGJ0biBpbiBzZWxmLmZpbHRlcl9idG5z
Lml0ZW1zKCk6CiAgICAgICAgICAgIGlmIGtleSA9PSBzZWxmLnByaW9yaXR5X2ZpbHRlcjoKICAg
ICAgICAgICAgICAgIGJnID0gREVFUCBpZiBrZXkgPT0gImFsbCIgZWxzZSBQUklPUklUWV9NRVRB
W2tleV1bImNvbG9yIl0KICAgICAgICAgICAgICAgIGJ0bi5jb25maWd1cmUoYmc9YmcsIGZnPSIj
ZmZmZmZmIikKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIGZnID0gTVVURUQgaWYg
a2V5ID09ICJhbGwiIGVsc2UgUFJJT1JJVFlfTUVUQVtrZXldWyJ0ZXh0Il0KICAgICAgICAgICAg
ICAgIGJ0bi5jb25maWd1cmUoYmc9U1VSRkFDRV9TVUJUTEUsIGZnPWZnKQoKICAgICAgICBzZWxm
Ll9yZW5kZXJfaXRlbXMoKQoKICAgIGRlZiBfcmVuZGVyX2l0ZW1zKHNlbGYpIC0+IE5vbmU6CiAg
ICAgICAgZm9yIGNoaWxkIGluIHNlbGYuaXRlbXNfZnJhbWUud2luZm9fY2hpbGRyZW4oKToKICAg
ICAgICAgICAgY2hpbGQuZGVzdHJveSgpCgogICAgICAgIGJ1Y2tldCA9IHNlbGYuZGF0YVtzZWxm
LmFjdGl2ZV90YWJdCiAgICAgICAgaWYgc2VsZi5wcmlvcml0eV9maWx0ZXIgIT0gImFsbCI6CiAg
ICAgICAgICAgIGZpbHRlcmVkID0gW2kgZm9yIGkgaW4gYnVja2V0IGlmIGkuZ2V0KCJwcmlvcml0
eSIsICJtZWRpdW0iKSA9PSBzZWxmLnByaW9yaXR5X2ZpbHRlcl0KICAgICAgICBlbHNlOgogICAg
ICAgICAgICBmaWx0ZXJlZCA9IGxpc3QoYnVja2V0KQoKICAgICAgICBhY3RpdmUgPSBbaSBmb3Ig
aSBpbiBmaWx0ZXJlZCBpZiBub3QgaS5nZXQoImNvbXBsZXRlZCIpXQogICAgICAgIGNvbXBsZXRl
ZCA9IFtpIGZvciBpIGluIGZpbHRlcmVkIGlmIGkuZ2V0KCJjb21wbGV0ZWQiKV0KCiAgICAgICAg
YWN0aXZlLnNvcnQoCiAgICAgICAgICAgIGtleT1sYW1iZGEgeDogKAogICAgICAgICAgICAgICAg
UFJJT1JJVFlfT1JERVIuZ2V0KHguZ2V0KCJwcmlvcml0eSIsICJtZWRpdW0iKSwgMSksCiAgICAg
ICAgICAgICAgICAtKGRhdGV0aW1lLmZyb21pc29mb3JtYXQoeFsiY3JlYXRlZF9hdCJdKS50aW1l
c3RhbXAoKSBpZiB4LmdldCgiY3JlYXRlZF9hdCIpIGVsc2UgMCksCiAgICAgICAgICAgICkKICAg
ICAgICApCiAgICAgICAgY29tcGxldGVkLnNvcnQoCiAgICAgICAgICAgIGtleT1sYW1iZGEgeDog
LShkYXRldGltZS5mcm9taXNvZm9ybWF0KHhbImNvbXBsZXRlZF9hdCJdKS50aW1lc3RhbXAoKSBp
ZiB4LmdldCgiY29tcGxldGVkX2F0IikgZWxzZSAwKQogICAgICAgICkKCiAgICAgICAgc2VsZi5z
dW1tYXJ5X2xibC5jb25maWd1cmUodGV4dD1mIntsZW4oYWN0aXZlKX0gb3BlbiDCtyB7bGVuKGNv
bXBsZXRlZCl9IGRvbmUiKQoKICAgICAgICBwYWQgPSB0ay5GcmFtZShzZWxmLml0ZW1zX2ZyYW1l
LCBiZz1CRykKICAgICAgICBwYWQucGFjayhmaWxsPSJ4IiwgcGFkeD0xMiwgcGFkeT0oMTAsIDEy
KSkKCiAgICAgICAgaWYgbm90IGFjdGl2ZSBhbmQgbm90IGNvbXBsZXRlZDoKICAgICAgICAgICAg
ZW1wdHkgPSB0ay5GcmFtZShwYWQsIGJnPVNVUkZBQ0UsIGhpZ2hsaWdodGJhY2tncm91bmQ9RURH
RSwgaGlnaGxpZ2h0dGhpY2tuZXNzPTEsIHBhZHg9MTYsIHBhZHk9MjQpCiAgICAgICAgICAgIGVt
cHR5LnBhY2soZmlsbD0ieCIsIHBhZHk9KDYsIDApKQogICAgICAgICAgICBub3VuID0gIm5vdGVz
IiBpZiBzZWxmLmFjdGl2ZV90YWIgPT0gIm5vdGVzIiBlbHNlICJ0YXNrcyIKICAgICAgICAgICAg
bXNnID0gZiJObyB7bm91bn0geWV0LiIgaWYgc2VsZi5wcmlvcml0eV9maWx0ZXIgPT0gImFsbCIg
ZWxzZSBmIk5vIHtzZWxmLnByaW9yaXR5X2ZpbHRlcn0tcHJpb3JpdHkge25vdW59LiIKICAgICAg
ICAgICAgdGsuTGFiZWwoZW1wdHksIHRleHQ9bXNnLCBiZz1TVVJGQUNFLCBmZz1URVhULCBmb250
PXNlbGYuZl9ib2R5X2JvbGQpLnBhY2soKQogICAgICAgICAgICB0ay5MYWJlbCgKICAgICAgICAg
ICAgICAgIGVtcHR5LAogICAgICAgICAgICAgICAgdGV4dD0iQ2xpY2sgKyBhYm92ZSB0byBhZGQg
b25lIHdpdGggYSB0aW1lc3RhbXAgYW5kIHByaW9yaXR5LiIsCiAgICAgICAgICAgICAgICBiZz1T
VVJGQUNFLAogICAgICAgICAgICAgICAgZmc9TVVURUQsCiAgICAgICAgICAgICAgICBmb250PXNl
bGYuZl9zbWFsbCwKICAgICAgICAgICAgKS5wYWNrKHBhZHk9KDQsIDApKQogICAgICAgICAgICBy
ZXR1cm4KCiAgICAgICAgZm9yIGl0ZW0gaW4gYWN0aXZlOgogICAgICAgICAgICBzZWxmLl9idWls
ZF9pdGVtX3JvdyhwYWQsIGl0ZW0sIGlzX2RvbmU9RmFsc2UpCgogICAgICAgIGlmIGNvbXBsZXRl
ZDoKICAgICAgICAgICAgY29sbGFwc2VkID0gYm9vbChzZWxmLmRhdGFbInNldHRpbmdzIl0uZ2V0
KCJjb21wbGV0ZWRfY29sbGFwc2VkIiwge30pLmdldChzZWxmLmFjdGl2ZV90YWIsIEZhbHNlKSkK
ICAgICAgICAgICAgY29tcF9oZHIgPSB0ay5GcmFtZShwYWQsIGJnPUJHKQogICAgICAgICAgICBj
b21wX2hkci5wYWNrKGZpbGw9IngiLCBwYWR5PSgxMiwgNikpCgogICAgICAgICAgICBhcnJvdyA9
ICLilrgiIGlmIGNvbGxhcHNlZCBlbHNlICLilr4iCiAgICAgICAgICAgIHRvZ2dsZV9sYmwgPSB0
ay5MYWJlbCgKICAgICAgICAgICAgICAgIGNvbXBfaGRyLAogICAgICAgICAgICAgICAgdGV4dD1m
InthcnJvd30gIENvbXBsZXRlZCAoe2xlbihjb21wbGV0ZWQpfSkiLAogICAgICAgICAgICAgICAg
Ymc9QkcsCiAgICAgICAgICAgICAgICBmZz1NVVRFRCwKICAgICAgICAgICAgICAgIGZvbnQ9c2Vs
Zi5mX3RhYiwKICAgICAgICAgICAgICAgIGN1cnNvcj0iaGFuZDIiLAogICAgICAgICAgICApCiAg
ICAgICAgICAgIHRvZ2dsZV9sYmwucGFjayhzaWRlPSJsZWZ0IikKICAgICAgICAgICAgdG9nZ2xl
X2xibC5iaW5kKCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lOiBzZWxmLnRvZ2dsZV9jb21wbGV0ZWRf
c2VjdGlvbigpKQoKICAgICAgICAgICAgY2xlYXJfbGJsID0gdGsuTGFiZWwoCiAgICAgICAgICAg
ICAgICBjb21wX2hkciwKICAgICAgICAgICAgICAgIHRleHQ9IkNsZWFyIiwKICAgICAgICAgICAg
ICAgIGJnPUJHLAogICAgICAgICAgICAgICAgZmc9TVVURURfU09GVCwKICAgICAgICAgICAgICAg
IGZvbnQ9c2VsZi5mX3NtYWxsLAogICAgICAgICAgICAgICAgY3Vyc29yPSJoYW5kMiIsCiAgICAg
ICAgICAgICkKICAgICAgICAgICAgY2xlYXJfbGJsLnBhY2soc2lkZT0icmlnaHQiKQogICAgICAg
ICAgICBjbGVhcl9sYmwuYmluZCgiPEJ1dHRvbi0xPiIsIGxhbWJkYSBfZTogc2VsZi5jbGVhcl9j
b21wbGV0ZWQoKSkKICAgICAgICAgICAgY2xlYXJfbGJsLmJpbmQoIjxFbnRlcj4iLCBsYW1iZGEg
X2U6IGNsZWFyX2xibC5jb25maWd1cmUoZmc9REFOR0VSKSkKICAgICAgICAgICAgY2xlYXJfbGJs
LmJpbmQoIjxMZWF2ZT4iLCBsYW1iZGEgX2U6IGNsZWFyX2xibC5jb25maWd1cmUoZmc9TVVURURf
U09GVCkpCgogICAgICAgICAgICBpZiBub3QgY29sbGFwc2VkOgogICAgICAgICAgICAgICAgZm9y
IGl0ZW0gaW4gY29tcGxldGVkOgogICAgICAgICAgICAgICAgICAgIHNlbGYuX2J1aWxkX2l0ZW1f
cm93KHBhZCwgaXRlbSwgaXNfZG9uZT1UcnVlKQoKICAgIGRlZiBfYnVpbGRfaXRlbV9yb3coc2Vs
ZiwgcGFyZW50OiB0ay5GcmFtZSwgaXRlbTogZGljdCwgaXNfZG9uZTogYm9vbCkgLT4gTm9uZToK
ICAgICAgICBpdGVtX2lkID0gaXRlbVsiaWQiXQogICAgICAgIHByaW9fa2V5ID0gaXRlbS5nZXQo
InByaW9yaXR5IiwgIm1lZGl1bSIpCiAgICAgICAgaWYgcHJpb19rZXkgbm90IGluIFBSSU9SSVRZ
X01FVEE6CiAgICAgICAgICAgIHByaW9fa2V5ID0gIm1lZGl1bSIKICAgICAgICBtZXRhID0gUFJJ
T1JJVFlfTUVUQVtwcmlvX2tleV0KCiAgICAgICAgcm93X2JnID0gIiNmOWZhZmIiIGlmIGlzX2Rv
bmUgZWxzZSBTVVJGQUNFCiAgICAgICAgaG92ZXJfYmcgPSAiI2YxZjVmOSIgaWYgaXNfZG9uZSBl
bHNlICIjZmJmZGZlIgoKICAgICAgICByb3cgPSB0ay5GcmFtZSgKICAgICAgICAgICAgcGFyZW50
LAogICAgICAgICAgICBiZz1yb3dfYmcsCiAgICAgICAgICAgIGhpZ2hsaWdodGJhY2tncm91bmQ9
RURHRSwKICAgICAgICAgICAgaGlnaGxpZ2h0dGhpY2tuZXNzPTEsCiAgICAgICAgICAgIHBhZHg9
MTAsCiAgICAgICAgICAgIHBhZHk9OCwKICAgICAgICApCiAgICAgICAgcm93LnBhY2soZmlsbD0i
eCIsIHBhZHk9KDAsIDYpKQoKICAgICAgICBjYiA9IHRrLkNhbnZhcyhyb3csIHdpZHRoPTE4LCBo
ZWlnaHQ9MTgsIGJnPXJvd19iZywgaGlnaGxpZ2h0dGhpY2tuZXNzPTAsIGJkPTAsIGN1cnNvcj0i
aGFuZDIiKQogICAgICAgIGNiLnBhY2soc2lkZT0ibGVmdCIsIGFuY2hvcj0ibiIsIHBhZHg9KDAs
IDkpLCBwYWR5PSgxLCAwKSkKICAgICAgICBpZiBpc19kb25lOgogICAgICAgICAgICBjYi5jcmVh
dGVfcmVjdGFuZ2xlKDIsIDIsIDE2LCAxNiwgZmlsbD1ERUVQLCBvdXRsaW5lPURFRVAsIHdpZHRo
PTEpCiAgICAgICAgICAgIGNiLmNyZWF0ZV9saW5lKDUsIDksIDgsIDEyLCAxMywgNiwgZmlsbD0i
I2ZmZmZmZiIsIHdpZHRoPTIsIGNhcHN0eWxlPSJyb3VuZCIsIGpvaW5zdHlsZT0icm91bmQiKQog
ICAgICAgIGVsc2U6CiAgICAgICAgICAgIGNiLmNyZWF0ZV9yZWN0YW5nbGUoMiwgMiwgMTYsIDE2
LCBmaWxsPVNVUkZBQ0UsIG91dGxpbmU9RURHRV9TVFJPTkcsIHdpZHRoPTEuNSkKICAgICAgICBj
Yi5iaW5kKCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lLCBpPWl0ZW1faWQ6IHNlbGYudG9nZ2xlX2Nv
bXBsZXRlKGkpKQoKICAgICAgICBtaWQgPSB0ay5GcmFtZShyb3csIGJnPXJvd19iZykKICAgICAg
ICBtaWQucGFjayhzaWRlPSJsZWZ0IiwgZmlsbD0ieCIsIGV4cGFuZD1UcnVlKQoKICAgICAgICBp
ZiBzZWxmLmVkaXRpbmdfaWQgPT0gaXRlbV9pZDoKICAgICAgICAgICAgZWRpdF92YXIgPSB0ay5T
dHJpbmdWYXIodmFsdWU9aXRlbVsidGV4dCJdKQogICAgICAgICAgICBlbnRyeSA9IHRrLkVudHJ5
KAogICAgICAgICAgICAgICAgbWlkLAogICAgICAgICAgICAgICAgdGV4dHZhcmlhYmxlPWVkaXRf
dmFyLAogICAgICAgICAgICAgICAgZm9udD1zZWxmLmZfYm9keSwKICAgICAgICAgICAgICAgIGJn
PVNVUkZBQ0UsCiAgICAgICAgICAgICAgICBmZz1URVhULAogICAgICAgICAgICAgICAgcmVsaWVm
PSJzb2xpZCIsCiAgICAgICAgICAgICAgICBiZD0xLAogICAgICAgICAgICAgICAgaW5zZXJ0YmFj
a2dyb3VuZD1ERUVQLAogICAgICAgICAgICApCiAgICAgICAgICAgIGVudHJ5LnBhY2soZmlsbD0i
eCIpCiAgICAgICAgICAgIGVudHJ5LmZvY3VzX3NldCgpCiAgICAgICAgICAgIGVudHJ5LmljdXJz
b3IoImVuZCIpCiAgICAgICAgICAgIGVudHJ5LmJpbmQoIjxSZXR1cm4+IiwgbGFtYmRhIF9lLCBp
PWl0ZW1faWQsIHY9ZWRpdF92YXI6IHNlbGYuc2F2ZV9lZGl0KGksIHYuZ2V0KCkpKQogICAgICAg
ICAgICBlbnRyeS5iaW5kKCI8RXNjYXBlPiIsIGxhbWJkYSBfZTogc2VsZi5zYXZlX2VkaXQoaXRl
bV9pZCwgaXRlbVsidGV4dCJdKSkKICAgICAgICAgICAgZW50cnkuYmluZCgiPEZvY3VzT3V0PiIs
IGxhbWJkYSBfZSwgaT1pdGVtX2lkLCB2PWVkaXRfdmFyOiBzZWxmLnNhdmVfZWRpdChpLCB2Lmdl
dCgpKSkKICAgICAgICBlbHNlOgogICAgICAgICAgICB0eHRfbGJsID0gdGsuTGFiZWwoCiAgICAg
ICAgICAgICAgICBtaWQsCiAgICAgICAgICAgICAgICB0ZXh0PWl0ZW1bInRleHQiXSwKICAgICAg
ICAgICAgICAgIGJnPXJvd19iZywKICAgICAgICAgICAgICAgIGZnPU1VVEVEIGlmIGlzX2RvbmUg
ZWxzZSBURVhULAogICAgICAgICAgICAgICAgZm9udD1zZWxmLmZfZG9uZSBpZiBpc19kb25lIGVs
c2Ugc2VsZi5mX2JvZHksCiAgICAgICAgICAgICAgICB3cmFwbGVuZ3RoPTI0MiwKICAgICAgICAg
ICAgICAgIGp1c3RpZnk9ImxlZnQiLAogICAgICAgICAgICAgICAgYW5jaG9yPSJ3IiwKICAgICAg
ICAgICAgKQogICAgICAgICAgICB0eHRfbGJsLnBhY2soZmlsbD0ieCIsIGFuY2hvcj0idyIpCiAg
ICAgICAgICAgIHR4dF9sYmwuYmluZCgiPERvdWJsZS1CdXR0b24tMT4iLCBsYW1iZGEgX2UsIGk9
aXRlbV9pZDogc2VsZi5fc3RhcnRfZWRpdChpKSkKCiAgICAgICAgbWV0YV9yb3cgPSB0ay5GcmFt
ZShtaWQsIGJnPXJvd19iZykKICAgICAgICBtZXRhX3Jvdy5wYWNrKGZpbGw9IngiLCBhbmNob3I9
InciLCBwYWR5PSg0LCAwKSkKCiAgICAgICAgcHJpb19sYmwgPSB0ay5MYWJlbCgKICAgICAgICAg
ICAgbWV0YV9yb3csCiAgICAgICAgICAgIHRleHQ9ZiLil48ge21ldGFbJ2xhYmVsJ119IiwKICAg
ICAgICAgICAgYmc9cm93X2JnLAogICAgICAgICAgICBmZz1NVVRFRF9TT0ZUIGlmIGlzX2RvbmUg
ZWxzZSBtZXRhWyJjb2xvciJdLAogICAgICAgICAgICBmb250PXNlbGYuZl9zdGFtcCwKICAgICAg
ICAgICAgY3Vyc29yPSJoYW5kMiIsCiAgICAgICAgKQogICAgICAgIHByaW9fbGJsLnBhY2soc2lk
ZT0ibGVmdCIsIHBhZHg9KDAsIDYpKQogICAgICAgIHByaW9fbGJsLmJpbmQoIjxCdXR0b24tMT4i
LCBsYW1iZGEgX2UsIGk9aXRlbV9pZDogc2VsZi5jeWNsZV9wcmlvcml0eShpKSkKCiAgICAgICAg
Y3JlYXRlZF90eHQgPSBmb3JtYXRfc3RhbXAoaXRlbS5nZXQoImNyZWF0ZWRfYXQiKSkKICAgICAg
ICBzdGFtcF9zdHIgPSBmIsK3IHtjcmVhdGVkX3R4dH0iCiAgICAgICAgaWYgaXNfZG9uZSBhbmQg
aXRlbS5nZXQoImNvbXBsZXRlZF9hdCIpOgogICAgICAgICAgICBzdGFtcF9zdHIgPSBmIsK3IHtj
cmVhdGVkX3R4dH0gIMK3ICBEb25lIHtmb3JtYXRfc3RhbXAoaXRlbS5nZXQoJ2NvbXBsZXRlZF9h
dCcpKX0iCgogICAgICAgIHN0YW1wX2xibCA9IHRrLkxhYmVsKAogICAgICAgICAgICBtZXRhX3Jv
dywKICAgICAgICAgICAgdGV4dD1zdGFtcF9zdHIsCiAgICAgICAgICAgIGJnPXJvd19iZywKICAg
ICAgICAgICAgZmc9TVVURURfU09GVCwKICAgICAgICAgICAgZm9udD1zZWxmLmZfc3RhbXAsCiAg
ICAgICAgICAgIGFuY2hvcj0idyIsCiAgICAgICAgKQogICAgICAgIHN0YW1wX2xibC5wYWNrKHNp
ZGU9ImxlZnQiLCBmaWxsPSJ4IikKCiAgICAgICAgIyBNaW51cyAo4oiSKSBkZWxldGUgYnV0dG9u
IOKAlCBoaWRkZW4gdW50aWwgaG92ZXIgb3ZlciB0aGlzIHJvdwogICAgICAgIGRlbF9idG4gPSB0
ay5DYW52YXMocm93LCB3aWR0aD0yMiwgaGVpZ2h0PTIyLCBiZz1yb3dfYmcsIGhpZ2hsaWdodHRo
aWNrbmVzcz0wLCBiZD0wLCBjdXJzb3I9ImhhbmQyIikKICAgICAgICBkZWxfYnRuLnBhY2soc2lk
ZT0icmlnaHQiLCBhbmNob3I9Im4iLCBwYWR4PSg2LCAwKSwgcGFkeT0oMCwgMCkpCiAgICAgICAg
ZGVsX2J0bi5iaW5kKCI8QnV0dG9uLTE+IiwgbGFtYmRhIF9lLCBpPWl0ZW1faWQ6IHNlbGYuZGVs
ZXRlX2l0ZW0oaSkpCgogICAgICAgIGhvdmVyX3dpZGdldHMgPSBbcm93LCBjYiwgbWlkLCBtZXRh
X3JvdywgcHJpb19sYmwsIHN0YW1wX2xibCwgZGVsX2J0bl0KICAgICAgICBpZiBzZWxmLmVkaXRp
bmdfaWQgIT0gaXRlbV9pZDoKICAgICAgICAgICAgaG92ZXJfd2lkZ2V0cy5hcHBlbmQodHh0X2xi
bCkKCiAgICAgICAgZGVmIHBhaW50X21pbnVzKGFjdGl2ZV9ob3ZlcjogYm9vbCwgYnRuX2hvdmVy
OiBib29sID0gRmFsc2UpIC0+IE5vbmU6CiAgICAgICAgICAgIGRlbF9idG4uZGVsZXRlKCJhbGwi
KQogICAgICAgICAgICBpZiBhY3RpdmVfaG92ZXI6CiAgICAgICAgICAgICAgICBmaWxsID0gREFO
R0VSIGlmIGJ0bl9ob3ZlciBlbHNlIERBTkdFUl9TT0ZUCiAgICAgICAgICAgICAgICBmZyA9ICIj
ZmZmZmZmIiBpZiBidG5faG92ZXIgZWxzZSBEQU5HRVIKICAgICAgICAgICAgICAgIG91dGxpbmUg
PSBEQU5HRVIgaWYgYnRuX2hvdmVyIGVsc2UgIiNmZWNhY2EiCiAgICAgICAgICAgICAgICBkZWxf
YnRuLmNyZWF0ZV9vdmFsKDIsIDIsIDIwLCAyMCwgZmlsbD1maWxsLCBvdXRsaW5lPW91dGxpbmUs
IHdpZHRoPTEpCiAgICAgICAgICAgICAgICBkZWxfYnRuLmNyZWF0ZV9saW5lKDcsIDExLCAxNSwg
MTEsIGZpbGw9ZmcsIHdpZHRoPTIsIGNhcHN0eWxlPSJyb3VuZCIpCgogICAgICAgIGRlZiBzZXRf
cm93X2hvdmVyKG9uOiBib29sKSAtPiBOb25lOgogICAgICAgICAgICB0YXJnZXRfYmcgPSBob3Zl
cl9iZyBpZiBvbiBlbHNlIHJvd19iZwogICAgICAgICAgICByb3cuY29uZmlndXJlKGJnPXRhcmdl
dF9iZywgaGlnaGxpZ2h0YmFja2dyb3VuZD1FREdFX1NUUk9ORyBpZiBvbiBlbHNlIEVER0UpCiAg
ICAgICAgICAgIGZvciB3IGluIChjYiwgbWlkLCBtZXRhX3JvdywgcHJpb19sYmwsIHN0YW1wX2xi
bCwgZGVsX2J0bik6CiAgICAgICAgICAgICAgICB3LmNvbmZpZ3VyZShiZz10YXJnZXRfYmcpCiAg
ICAgICAgICAgIGlmIHNlbGYuZWRpdGluZ19pZCAhPSBpdGVtX2lkOgogICAgICAgICAgICAgICAg
dHh0X2xibC5jb25maWd1cmUoYmc9dGFyZ2V0X2JnKQogICAgICAgICAgICBwYWludF9taW51cyhv
bikKCiAgICAgICAgZGVmIG9uX2VudGVyKF9lPU5vbmUpIC0+IE5vbmU6CiAgICAgICAgICAgIHNl
dF9yb3dfaG92ZXIoVHJ1ZSkKCiAgICAgICAgZGVmIG9uX2xlYXZlKF9lPU5vbmUpIC0+IE5vbmU6
CiAgICAgICAgICAgIHB4LCBweSA9IHJvdy53aW5mb19wb2ludGVyeHkoKQogICAgICAgICAgICBy
eCA9IHJvdy53aW5mb19yb290eCgpCiAgICAgICAgICAgIHJ5ID0gcm93LndpbmZvX3Jvb3R5KCkK
ICAgICAgICAgICAgaWYgcnggPD0gcHggPD0gcnggKyByb3cud2luZm9fd2lkdGgoKSBhbmQgcnkg
PD0gcHkgPD0gcnkgKyByb3cud2luZm9faGVpZ2h0KCk6CiAgICAgICAgICAgICAgICByZXR1cm4K
ICAgICAgICAgICAgc2V0X3Jvd19ob3ZlcihGYWxzZSkKCiAgICAgICAgZm9yIHcgaW4gaG92ZXJf
d2lkZ2V0czoKICAgICAgICAgICAgdy5iaW5kKCI8RW50ZXI+Iiwgb25fZW50ZXIpCiAgICAgICAg
ICAgIHcuYmluZCgiPExlYXZlPiIsIG9uX2xlYXZlKQoKICAgICAgICBkZWxfYnRuLmJpbmQoIjxF
bnRlcj4iLCBsYW1iZGEgX2U6IChzZXRfcm93X2hvdmVyKFRydWUpLCBwYWludF9taW51cyhUcnVl
LCBUcnVlKSkpCiAgICAgICAgZGVsX2J0bi5iaW5kKCI8TGVhdmU+Iiwgb25fbGVhdmUpCgogICAg
ZGVmIF9zdGFydF9lZGl0KHNlbGYsIGl0ZW1faWQ6IHN0cikgLT4gTm9uZToKICAgICAgICBzZWxm
LmVkaXRpbmdfaWQgPSBpdGVtX2lkCiAgICAgICAgc2VsZi5fcmVuZGVyX2l0ZW1zKCkKCiAgICBk
ZWYgcXVpdF9hcHAoc2VsZikgLT4gTm9uZToKICAgICAgICBzZWxmLl9zdG9wX291dHNpZGVfY2xp
Y2tfd2F0Y2hlcigpCiAgICAgICAgdHJ5OgogICAgICAgICAgICBzZWxmLnBhbmVsLmRlc3Ryb3ko
KQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb246CiAgICAgICAgICAgIHBhc3MKICAgICAgICB0cnk6
CiAgICAgICAgICAgIHNlbGYucm9vdC5kZXN0cm95KCkKICAgICAgICBleGNlcHQgRXhjZXB0aW9u
OgogICAgICAgICAgICBwYXNzCgoKZGVmIG5vdGlmeV9leGlzdGluZ19pbnN0YW5jZSgpIC0+IGJv
b2w6CiAgICB0cnk6CiAgICAgICAgd2l0aCBzb2NrZXQuY3JlYXRlX2Nvbm5lY3Rpb24oKCIxMjcu
MC4wLjEiLCBJTlNUQU5DRV9QT1JUKSwgdGltZW91dD0wLjM1KSBhcyBzb2NrOgogICAgICAgICAg
ICBzb2NrLnNlbmRhbGwoYiJPUEVOIikKICAgICAgICByZXR1cm4gVHJ1ZQogICAgZXhjZXB0IEV4
Y2VwdGlvbjoKICAgICAgICByZXR1cm4gRmFsc2UKCgpkZWYgbWFpbigpIC0+IE5vbmU6CiAgICBp
ZiBub3RpZnlfZXhpc3RpbmdfaW5zdGFuY2UoKToKICAgICAgICByZXR1cm4KICAgIGVuYWJsZV93
aW5kb3dzX2RwaV9hd2FyZW5lc3MoKQogICAgcm9vdCA9IHRrLlRrKCkKICAgIEZhc3RwYWRBcHAo
cm9vdCkKICAgIHJvb3QubWFpbmxvb3AoKQoKCmlmIF9fbmFtZV9fID09ICJfX21haW5fXyI6CiAg
ICBtYWluKCkK
###B64-END###

###ICO-START###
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
###ICO-END###
