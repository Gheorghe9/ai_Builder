# 🚀 AI Builder Installation & Usage Guide

## Quick Start (Windows)

### 1. Automated Installation

```powershell
# Run the deployment script
.\deploy_ai_builder.ps1

# For low-spec systems (ThinkPads)
.\deploy_ai_builder.ps1 -LowResource

# For high-performance systems
.\deploy_ai_builder.ps1 -Mode aggressive
```

### 2. Manual Installation

```bash
# Ensure Python 3.8+ is installed
python --version

# Install dependencies
python -m pip install -e .

# Run setup script
python start_ai_builder.py
```

### 3. Verify Installation

```powershell
# Test the installation
python test_ai_builder.py

# Run a quick scan
python -m ai_mentor scan --help
```

## Basic Usage

### Project Health Scan

```bash
# Full project scan
python -m ai_mentor scan

# Scan with auto-fix
python -m ai_mentor scan --fix

# Low resource mode (recommended for ThinkPads)
python -m ai_mentor scan --mode low --threads 2
```

### Auto-Fix Issues

```bash
# Fix detected issues
python -m ai_mentor fix-issues

# Fix with specific mode
python -m ai_mentor fix-issues --mode low
```

### Health Reports

```bash
# View health report (table format)
python -m ai_mentor health-report

# JSON format
python -m ai_mentor health-report --format json

# Markdown format
python -m ai_mentor health-report --format markdown
```

## Advanced Configuration

### Environment Variables

```bash
# Resource limits
set AI_BUILDER_MAX_THREADS=4
set AI_BUILDER_MAX_MEMORY_MB=1024
set AI_BUILDER_CPU_THRESHOLD=70

# Low resource mode
set AI_BUILDER_LOW_RESOURCE_MODE=true
set AI_BUILDER_CPU_THRESHOLD=50
set AI_BUILDER_MAX_THREADS=2

# AI features
set AI_BUILDER_ENABLE_AI_FIXES=true
set AI_BUILDER_LLM_MODEL=llama3.1:8b
set AI_BUILDER_LLM_BASE_URL=http://localhost:11434

# Logging
set AI_BUILDER_LOG_LEVEL=INFO
set AI_BUILDER_LOG_FILE=ai_builder.log
```

### Configuration File

Create `ai_builder_config.json`:

```json
{
  "project_root": "C:\\Users\\LENOVO\\Desktop\\Prjc",
  "log_level": "INFO",
  "resources": {
    "max_threads": 4,
    "max_memory_mb": 1024,
    "cpu_threshold": 70.0,
    "enable_throttling": true,
    "low_resource_mode": false
  },
  "scanning": {
    "max_depth": 10,
    "max_file_size_mb": 10,
    "include_hidden_files": false,
    "ignore_patterns": [
      ".git", "__pycache__", "node_modules", ".venv", "venv",
      "build", "dist", ".pytest_cache", ".mypy_cache", ".tox"
    ]
  },
  "fixing": {
    "create_backups": true,
    "backup_retention_days": 7,
    "max_fixes_per_run": 100,
    "enable_ai_fixes": true
  },
  "reporting": {
    "output_format": "markdown",
    "include_performance_metrics": true,
    "retention_days": 30
  }
}
```

## Performance Optimization

### For ThinkPads and Low-Spec Systems

```bash
# Use low resource mode
python -m ai_mentor scan --mode low

# Limit resources explicitly
python -m ai_mentor scan --threads 2 --max-mem 512

# Set environment variables
set AI_BUILDER_LOW_RESOURCE_MODE=true
set AI_BUILDER_CPU_THRESHOLD=50
set AI_BUILDER_MAX_THREADS=2
set AI_BUILDER_MAX_MEMORY_MB=512

# Use incremental scanning
python -m ai_mentor scan --incremental
```

### For High-Performance Systems

```bash
# Use aggressive mode
python -m ai_mentor scan --mode aggressive

# Maximize resources
python -m ai_mentor scan --threads 8 --max-mem 2048

# Set environment variables
set AI_BUILDER_CPU_THRESHOLD=90
set AI_BUILDER_MAX_THREADS=8
set AI_BUILDER_MAX_MEMORY_MB=2048
```

## CLI Commands Reference

### `scan` Command

```bash
python -m ai_mentor scan [OPTIONS] [PATH]

Options:
  --mode [normal|low|aggressive]  Scan mode (default: normal)
  --fix                          Auto-fix issues after scan
  --incremental                  Only scan changed files
  --threads INTEGER              Number of threads to use
  --max-mem INTEGER              Maximum memory in MB
  --report/--no-report           Generate report (default: true)
  --help                         Show help message
```

### `fix-issues` Command

```bash
python -m ai_mentor fix-issues [OPTIONS] [PATH]

Options:
  --mode [normal|low|aggressive]  Processing mode (default: normal)
  --help                         Show help message
```

### `health-report` Command

```bash
python -m ai_mentor health-report [OPTIONS] [PATH]

Options:
  --format [table|json|markdown]  Report format (default: table)
  --help                         Show help message
```

## Integration Examples

### CI/CD Pipeline

```yml
# GitHub Actions example
name: Code Quality Check
on: [push, pull_request]

jobs:
  quality-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install AI Builder
        run: pip install -e .
      - name: Run Quality Scan
        run: python -m ai_mentor scan --mode low
      - name: Generate Report
        run: python -m ai_mentor health-report --format json > quality-report.json
      - name: Upload Report
        uses: actions/upload-artifact@v2
        with:
          name: quality-report
          path: quality-report.json
```

### Pre-commit Hook

```bash
#!/bin/sh
# .git/hooks/pre-commit

echo "Running AI Builder quality check..."
python -m ai_mentor scan --mode low --no-report

if [ $? -eq 2 ]; then
    echo "Critical issues found! Commit blocked."
    echo "Run 'python -m ai_mentor fix-issues' to fix issues."
    exit 1
elif [ $? -eq 1 ]; then
    echo "Quality issues found. Consider fixing before commit."
    echo "Run 'python -m ai_mentor health-report' to see details."
fi

exit 0
```

### Scheduled Health Check

```powershell
# Windows Task Scheduler script
# health_check.ps1

Set-Location "C:\Users\LENOVO\Desktop\Prjc"

# Run health scan
python -m ai_mentor scan --mode low --incremental

# Generate report
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
python -m ai_mentor health-report --format markdown > "health_reports\health_$timestamp.md"

# Send email if critical issues found
if ($LASTEXITCODE -eq 2) {
    # Send notification email
    Send-MailMessage -To "developer@company.com" -Subject "Critical Code Issues Detected" -Body "Check the latest health report."
}
```

## Troubleshooting

### Common Issues

#### 1. Import Errors

```bash
# Solution: Install in development mode
python -m pip install -e .

# Or add to Python path
set PYTHONPATH=%PYTHONPATH%;C:\Users\LENOVO\Desktop\Prjc
```

#### 2. High Memory Usage

```bash
# Solution: Use low resource mode
python -m ai_mentor scan --mode low --max-mem 512

# Or set environment variable
set AI_BUILDER_LOW_RESOURCE_MODE=true
```

#### 3. Slow Performance

```bash
# Solution: Reduce thread count
python -m ai_mentor scan --threads 2

# Or use incremental scanning
python -m ai_mentor scan --incremental
```

#### 4. AI Features Not Working

```bash
# Check Ollama installation
ollama list

# Start Ollama service
ollama serve

# Verify connection
set AI_BUILDER_LLM_BASE_URL=http://localhost:11434
```

### Debug Mode

```bash
# Enable debug logging
set AI_BUILDER_LOG_LEVEL=DEBUG

# Run with verbose output
python -m ai_mentor scan --verbose

# Check log file
type ai_builder.log
```

### System Requirements

**Minimum Requirements:**

- Python 3.8+
- 2GB RAM
- 1GB free disk space
- 2 CPU cores

**Recommended for ThinkPads:**

- Python 3.9+
- 4GB RAM
- 2GB free disk space
- Use low resource mode

**Recommended for Workstations:**

- Python 3.10+
- 8GB RAM
- 5GB free disk space
- Use normal or aggressive mode

## File Structure

After installation, your project will have:

```text
project/
├── ai_builder.py              # Main AI Builder module
├── ai_builder_config.py       # Configuration management
├── ai_builder_config.json     # Configuration file
├── start_ai_builder.py        # Startup script
├── deploy_ai_builder.ps1      # Windows deployment script
├── test_ai_builder.py         # Test suite
├── .ai_builder_backups/       # Backup files
├── .ai_builder_reports/       # Generated reports
└── AI_BUILDER_README.md       # Documentation
```

## Support

- **Documentation**: AI_BUILDER_README.md
- **Test Suite**: `python test_ai_builder.py`
- **Configuration**: ai_builder_config.json
- **Logs**: Check ai_builder.log for detailed information

For issues or questions, check the logs and run the test suite to diagnose problems.
