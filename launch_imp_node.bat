@echo off
setlocal
python run_imp_node.py
if errorlevel 1 (
    echo.
    echo Launch failed. Check Python and installed dependencies.
    pause
)
endlocal
