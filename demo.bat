@echo off
REM FlexShop Demo Script for Windows
REM One-command demonstration of the intelligent job shop scheduler

echo.
echo ================================================
echo   FlexShop - Intelligent Job Shop Scheduler
echo   Based on PhD thesis by Salah Ben Hedi Bousbia
echo ================================================
echo.

REM Check if Docker is available
docker --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Docker detected - using containerized demo
    echo.
    docker-compose -f docker-compose.demo.yml up --build
) else (
    echo [!] Docker not found - using local Python
    echo.

    REM Check Python
    python --version >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        echo Error: Python is required
        exit /b 1
    )

    echo [OK] Python detected

    REM Navigate to backend
    cd /d "%~dp0backend"

    REM Create virtual environment if not exists
    if not exist "venv" (
        echo Creating virtual environment...
        python -m venv venv
    )

    REM Activate virtual environment
    call venv\Scripts\activate.bat

    REM Install dependencies
    echo Installing dependencies...
    pip install -q -e .

    REM Run demo
    echo.
    echo Starting FlexShop Demo...
    echo.

    cd ..
    python -m flexshop.cli demo --config configs\demo.yaml
)
