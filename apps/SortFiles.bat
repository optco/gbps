@echo off
rem Move to the directory where the script is running
cd /d "%~dp0"

echo gbps.me is organizing files by extension...

rem --- DOCUMENTS ---
mkdir "Documents" 2>nul
for %%e in (docx doc pdf txt xlsx xls pptx ppt csv) do (
    if exist "*.%%e" move "*.%%e" "Documents\"
)

rem --- IMAGES ---
mkdir "Images" 2>nul
for %%e in (jpg jpeg png gif bmp svg tiff ico) do (
    if exist "*.%%e" move "*.%%e" "Images\"
)

rem --- AUDIO & MUSIC ---
mkdir "Audio" 2>nul
for %%e in (mp3 wav wma flac aac ogg) do (
    if exist "*.%%e" move "*.%%e" "Audio\"
)

rem --- VIDEOS ---
mkdir "Videos" 2>nul
for %%e in (mp4 mkv avi mov wmv flv) do (
    if exist "*.%%e" move "*.%%e" "Videos\"
)

rem --- COMPRESSED ARCHIVES ---
mkdir "Archives" 2>nul
for %%e in (zip rar 7z tar gz) do (
    if exist "*.%%e" move "*.%%e" "Archives\"
)

rem --- EXECUTABLES & INSTALLERS ---
mkdir "Programs" 2>nul
for %%e in (exe msi bat) do (
    if "%%e"=="bat" (
        rem Skip moving this sorting script itself
        for %%f in (*.bat) do if not "%%f"=="%~nx0" move "%%f" "Programs\"
    ) else (
        if exist "*.%%e" move "*.%%e" "Programs\"
    )
)

echo gbps.me Completed Organization!
pause
