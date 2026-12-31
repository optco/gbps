@echo off
setlocal EnableExtensions
title Fastsort - Portable File Sorter

rem ===========================================================================
rem  Fastsort (gbps File Sorter) - batch version, no Python needed
rem
rem  Save this file in any folder, for example your Desktop, and double-click it.
rem  It sorts the files sitting next to it into category folders
rem  such as Images, Documents and Videos.
rem
rem  - Only files in the same folder as this file are touched, not subfolders.
rem  - Shortcuts (.lnk, .url) and desktop.ini are left alone.
rem  - It shows a preview and asks before moving anything.
rem  - If a file with the same name already exists in the target folder,
rem    the moved file is renamed name (1).ext, name (2).ext and so on.
rem    Nothing is ever overwritten.
rem ===========================================================================

rem ---- Settings ----
rem Set to 0 to skip the question and move files straight away.
set "ASK_FOR_CONFIRMATION=1"
rem Folder for file types that are not listed below.
set "OTHER_FOLDER=Other"

set "SELF=%~nx0"
cd /d "%~dp0"

rem ---- File types for each category (edit these lists to customise) ----
for %%E in (jpg jpeg png gif bmp webp svg tiff ico heic raw psd) do set "X_%%E=Images"
for %%E in (mp4 mkv avi mov wmv flv webm m4v mpeg mpg) do set "X_%%E=Videos"
for %%E in (mp3 wav flac aac ogg m4a wma) do set "X_%%E=Audio"
for %%E in (pdf doc docx txt rtf odt md epub) do set "X_%%E=Documents"
for %%E in (xls xlsx csv ods) do set "X_%%E=Spreadsheets"
for %%E in (ppt pptx odp key) do set "X_%%E=Presentations"
for %%E in (zip rar 7z tar gz bz2 iso) do set "X_%%E=Archives"
for %%E in (exe msi bat cmd apk) do set "X_%%E=Programs"
for %%E in (py js ts html css json xml java c cpp cs php sql sh ps1) do set "X_%%E=Code"
for %%E in (ttf otf woff woff2) do set "X_%%E=Fonts"
rem Never moved:
set "X_lnk=@skip"
set "X_url=@skip"

echo ============================================================
echo   Fastsort - Portable File Sorter
echo ============================================================
echo.
echo Folder: "%CD%"
echo.

rem ---- Pass 1: count what would be moved ----
set "MODE=scan"
set /a TOTAL=0
for %%F in (*) do (
    set "FILE=%%F"
    call :handle
)

if %TOTAL% gtr 0 goto :preview
echo No files to sort.
goto :end

:preview
echo Found %TOTAL% file(s) to sort:
for %%C in (Images Videos Audio Documents Spreadsheets Presentations Archives Programs Code Fonts %OTHER_FOLDER%) do (
    if defined N_%%C call :showcount %%C
)

if not "%ASK_FOR_CONFIRMATION%"=="1" goto :go
echo.
set "ANS="
set /p "ANS=Move these files now? (y/n): "
if /i "%ANS%"=="y" goto :go
if /i "%ANS%"=="yes" goto :go
echo Cancelled. Nothing was moved.
goto :end

rem ---- Pass 2: move the files ----
:go
echo.
set "MODE=move"
set /a MOVED=0
set /a FAILED=0
for %%F in (*) do (
    set "FILE=%%F"
    call :handle
)
echo.
if %FAILED% gtr 0 goto :donefail
echo Done. Moved %MOVED% file(s).
goto :end
:donefail
echo Done. Moved %MOVED% file(s), %FAILED% failed.

:end
echo.
set "DUMMY="
set /p "DUMMY=Press Enter to close..."
exit /b 0


rem ===========================================================================
rem  Subroutines
rem ===========================================================================

:showcount
set "PAD=%~1              "
call set "CNT=%%N_%~1%%"
echo   %PAD:~0,14% %CNT%
goto :eof

:handle
rem Works on the file named in the FILE variable.
if /i "%FILE%"=="%SELF%" goto :eof
if /i "%FILE%"=="desktop.ini" goto :eof
if /i "%FILE%"=="thumbs.db" goto :eof
call :classify
if "%CAT%"=="@skip" goto :eof
if "%MODE%"=="scan" goto :count

rem --- move mode ---
if not exist "%CAT%\" mkdir "%CAT%" 2>nul
set "DEST=%CAT%\%FILE%"
set /a SEQ=0
:uniq
if not exist "%DEST%" goto :moveit
set /a SEQ+=1
for %%A in ("%FILE%") do set "DEST=%CAT%\%%~nA (%SEQ%)%%~xA"
goto :uniq
:moveit
move /y "%FILE%" "%DEST%" >nul 2>&1
if errorlevel 1 goto :movefail
set /a MOVED+=1
echo   "%FILE%"  -^>  "%DEST%"
goto :eof
:movefail
set /a FAILED+=1
echo   FAILED: "%FILE%" - it may be open in another program
goto :eof

:count
set /a TOTAL+=1
set /a "N_%CAT%+=1"
goto :eof

:classify
rem Sets CAT from the extension of FILE.
set "CAT=%OTHER_FOLDER%"
set "FEXT="
for %%A in ("%FILE%") do set "FEXT=%%~xA"
if not defined FEXT goto :eof
set "FEXT=%FEXT:~1%"
rem Only plain letters and digits are looked up (keeps odd file names harmless).
set FEXT| findstr /r /c:"^FEXT=[0-9A-Za-z][0-9A-Za-z]*$" >nul
if errorlevel 1 goto :eof
if defined X_%FEXT% call set "CAT=%%X_%FEXT%%%"
goto :eof
