# AI Builder Deployment Script
# ============================

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Cyan
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

Write-Info "Starting AI Builder deployment..."
Write-Info "=================================="

# Check Python version
Write-Info "Checking Python version..."
try {
    $pythonVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Python not found. Please install Python 3.8 or higher."
        exit 1
    }
    
    $majorVersion = [int]($pythonVersion.Split('.')[0])
    $minorVersion = [int]($pythonVersion.Split('.')[1])
    
    if ($majorVersion -lt 3 -or ($majorVersion -eq 3 -and $minorVersion -lt 8)) {
        Write-Error "Python $pythonVersion detected. Minimum Python 3.8 required."
        exit 1
    } else {
        Write-Success "Python $pythonVersion detected (✓ meets minimum requirement 3.8)"
    }
} catch {
    Write-Error "Failed to check Python version: $_"
    exit 1
}

# Check system resources
Write-Info "Checking system resources..."
try {
    $totalMemory = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
    $cpuCores = (Get-CimInstance Win32_ComputerSystem).NumberOfProcessors
    Write-Info "System Memory: $totalMemory GB"
    Write-Info "CPU Cores: $cpuCores"
    
    if ($totalMemory -lt 4) {
        Write-Warning "Low memory detected ($totalMemory GB). Consider using low-resource mode."
    } else {
        Write-Success "Memory check passed ($totalMemory GB available)"
    }
} catch {
    Write-Warning "Could not check system resources: $_"
}

# Check if pip is available
Write-Info "Checking pip availability..."
try {
    & pip --version 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pip not found. Please install pip."
        exit 1
    }
    Write-Success "pip is available"
} catch {
    Write-Error "Failed to check pip: $_"
    exit 1
}

# Install dependencies
Write-Info "Installing dependencies..."
try {
    # First, upgrade pip
    Write-Info "Upgrading pip..."
    & pip install --upgrade pip
    
    # Install core dependencies
    Write-Info "Installing core dependencies..."
    $dependencies = @(
        "pydantic>=2.0.0",
        "pydantic-settings>=2.0.0",
        "fastapi>=0.95.0",
        "uvicorn[standard]>=0.21.0",
        "python-dotenv>=1.0.0",
        "watchdog>=3.0.0",
        "sqlalchemy>=2.0.0",
        "psutil>=5.9.0",
        "typer>=0.9.0",
        "rich>=13.0.0",
        "aiohttp>=3.8.0",
        "aiosqlite>=0.19.0",
        "httpx>=0.24.0",
        "tqdm>=4.65.0",
        "backoff>=2.2.0"
    )
    
    foreach ($dep in $dependencies) {
        Write-Info "Installing $dep..."
        & pip install $dep
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Failed to install $dep"
            exit 1
        }
    }
    
    Write-Success "All dependencies installed successfully"
} catch {
    Write-Error "Failed to install dependencies: $_"
    exit 1
}

# Test imports
Write-Info "Testing imports..."
try {
    Write-Info "Testing database imports..."
    & python -c "
try:
    from sqlalchemy import Column, Integer, String, create_engine
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import declarative_base
    print('✓ SQLAlchemy imports successful')
    
    from fastapi import FastAPI
    print('✓ FastAPI imports successful')
    
    from pydantic import BaseModel
    from pydantic_settings import BaseSettings
    print('✓ Pydantic imports successful')
    
    import psutil
    print('✓ psutil import successful')
    
    from rich.console import Console
    import typer
    print('✓ Rich and Typer imports successful')
    
    print('🎉 All critical imports successful!')
except ImportError as e:
    print(f'❌ Import error: {e}')
    exit(1)
except Exception as e:
    print(f'❌ Unexpected error: {e}')
    exit(1)
"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Import test failed"
        exit 1
    }
    
    Write-Success "Import test passed"
} catch {
    Write-Error "Failed to test imports: $_"
    exit 1
}

# Test database module specifically
Write-Info "Testing database module..."
try {
    & python -c "
import sys
sys.path.insert(0, '.')
try:
    import database
    print('✓ database.py imports successfully')
except ImportError as e:
    print(f'❌ database.py import error: {e}')
    exit(1)
except Exception as e:
    print(f'❌ database.py unexpected error: {e}')
    exit(1)
"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Database module test failed"
        exit 1
    }
    
    Write-Success "Database module test passed"
} catch {
    Write-Error "Failed to test database module: $_"
    exit 1
}

# Test AI Builder module
Write-Info "Testing AI Builder module..."
try {
    & python -c "
import sys
sys.path.insert(0, '.')
try:
    from ai_builder import AIBuilder, ScanMode
    print('✓ ai_builder.py imports successfully')
except ImportError as e:
    print(f'❌ ai_builder.py import error: {e}')
    exit(1)
except Exception as e:
    print(f'❌ ai_builder.py unexpected error: {e}')
    exit(1)
"
    
    if ($LASTEXITCODE -ne 0) {
        Write-Error "AI Builder module test failed"
        exit 1
    }
    
    Write-Success "AI Builder module test passed"
} catch {
    Write-Error "Failed to test AI Builder module: $_"
    exit 1
}

# Create startup script
Write-Info "Creating startup script..."
$startupScript = @"
@echo off
echo Starting AI Builder...
python ai_builder.py %*
pause
"@

$startupScript | Out-File -FilePath "ai_builder.bat" -Encoding ASCII
Write-Success "Startup script created: ai_builder.bat"

# Final success message
Write-Success "=================================="
Write-Success "AI Builder deployment completed successfully!"
Write-Success "=================================="
Write-Info ""
Write-Info "Next steps:"
Write-Info "1. Run 'python ai_builder.py --help' to see available commands"
Write-Info "2. Run 'python test_ai_builder.py' to test the installation"
Write-Info "3. Use 'ai_builder.bat' for easy Windows execution"
Write-Info ""
Write-Info "Example usage:"
Write-Info "  python ai_builder.py scan --path . --mode normal"
Write-Info "  python ai_builder.py fix --path . --auto"
Write-Info ""