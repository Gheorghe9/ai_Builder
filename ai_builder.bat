@echo off
REM AI Builder - Quick Launch Script for Windows
REM ============================================

setlocal enabledelayedexpansion

REM Set the project directory
set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.8 or later.
    pause
    exit /b 1
)

REM Parse command line arguments
set COMMAND=%1
set MODE=normal
set THREADS=
set MEMORY=
set EXTRA_ARGS=

:parse_args
if "%1"=="" goto end_parse
if "%1"=="--mode" (
    set MODE=%2
    shift
    shift
    goto parse_args
)
if "%1"=="--threads" (
    set THREADS=--threads %2
    shift
    shift
    goto parse_args
)
if "%1"=="--max-mem" (
    set MEMORY=--max-mem %2
    shift
    shift
    goto parse_args
)
if "%1"=="--low" (
    set MODE=low
    set THREADS=--threads 2
    set MEMORY=--max-mem 512
    shift
    goto parse_args
)
if "%1"=="--help" (
    goto show_help
)
set EXTRA_ARGS=%EXTRA_ARGS% %1
shift
goto parse_args

:end_parse

REM Set default command if none provided
if "%COMMAND%"=="" set COMMAND=scan

REM Execute the command
echo AI Builder - Autonomous Project Enhancement
echo ==========================================
echo.
echo Project: %PROJECT_DIR%
echo Mode: %MODE%
echo Command: %COMMAND%
echo.

if "%COMMAND%"=="scan" (
    echo Running project scan...
    python -m ai_mentor scan --mode %MODE% %THREADS% %MEMORY% %EXTRA_ARGS%
) else if "%COMMAND%"=="fix" (
    echo Running auto-fix...
    python -m ai_mentor fix-issues --mode %MODE% %EXTRA_ARGS%
) else if "%COMMAND%"=="report" (
    echo Generating health report...
    python -m ai_mentor health-report %EXTRA_ARGS%
) else if "%COMMAND%"=="test" (
    echo Running test suite...
    python test_ai_builder.py
) else if "%COMMAND%"=="setup" (
    echo Running setup...
    python start_ai_builder.py
) else if "%COMMAND%"=="deploy" (
    echo Running deployment...
    powershell -ExecutionPolicy Bypass -File deploy_ai_builder.ps1 %EXTRA_ARGS%
) else (
    echo Unknown command: %COMMAND%
    goto show_help
)

echo.
echo Command completed with exit code: %errorlevel%
if %errorlevel% equ 0 (
    echo Status: Success
) else if %errorlevel% equ 1 (
    echo Status: Issues found - check the report
) else if %errorlevel% equ 2 (
    echo Status: Critical issues found - immediate attention required
) else (
    echo Status: Error occurred
)

goto end

:show_help
echo.
echo AI Builder - Quick Launch Script
echo.
echo Usage: ai_builder.bat [COMMAND] [OPTIONS]
echo.
echo Commands:
echo   scan      Run project scan (default)
echo   fix       Run auto-fix for detected issues
echo   report    Generate health report
echo   test      Run test suite
echo   setup     Run initial setup
echo   deploy    Run deployment script
echo.
echo Options:
echo   --mode [normal^|low^|aggressive]  Set scan mode
echo   --threads N                      Set number of threads
echo   --max-mem N                      Set max memory in MB
echo   --low                           Quick low-resource mode
echo   --help                          Show this help
echo.
echo Examples:
echo   ai_builder.bat                   # Default scan
echo   ai_builder.bat scan --low        # Low resource scan
echo   ai_builder.bat fix               # Auto-fix issues
echo   ai_builder.bat report            # View health report
echo   ai_builder.bat test              # Run tests
echo   ai_builder.bat setup             # Initial setup
echo.
echo For ThinkPads and low-spec systems:
echo   ai_builder.bat scan --mode low --threads 2 --max-mem 512
echo.

:end
if not "%1"=="--no-pause" pause
endlocal