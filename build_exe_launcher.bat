@echo off
setlocal

echo ==================================================
echo I.M.P-Node EXE Builder
echo ==================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo Python was not found on PATH.
    pause
    exit /b 1
)

echo Installing build requirements...
python -m pip install --upgrade pip
python -m pip install pyinstaller customtkinter requests llama-cpp-python

if errorlevel 1 (
    echo Failed to install one or more build dependencies.
    echo You can still edit this file and remove llama-cpp-python if you want to build without native GGUF support.
    pause
    exit /b 1
)

if exist build rd /s /q build
if exist dist rd /s /q dist
if exist IMP-Node.spec del /q IMP-Node.spec

echo Building EXE...
pyinstaller ^
  --noconfirm ^
  --clean ^
  --windowed ^
  --name IMP-Node ^
  --add-data "assets;assets" ^
  --add-data "characters;characters" ^
  --add-data "core_dialogue_repository;core_dialogue_repository" ^
  --add-data "models;models" ^
  --add-data "repos;repos" ^
  --add-data "save_slots;save_slots" ^
  --add-data "systems;systems" ^
  --collect-all customtkinter ^
  run_imp_node.py

if errorlevel 1 (
    echo EXE build failed.
    pause
    exit /b 1
)

echo.
echo Build complete.
echo EXE location: dist\IMP-Node\IMP-Node.exe
echo.
pause
endlocal
