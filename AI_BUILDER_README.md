# 🤖 AI Builder - Autonomous Project Enhancement Module

## Overview

AI Builder is an autonomous AI module integrated into the AI Mentor Pro desktop application. It provides comprehensive project analysis, error detection & resolution, code completion, file restoration, and optimization capabilities - all designed to work efficiently on low-spec hardware like ThinkPads.

## 🌟 Key Features

### 🔍 Deep System Scanning
- **Recursive Project Analysis**: Scans entire project directory with configurable depth
- **Multi-language Support**: Python, JavaScript, TypeScript, Java, C/C++, Go, Rust, and more
- **Incremental Scanning**: Only processes changed files for faster subsequent scans
- **Smart File Detection**: Automatically identifies code, config, and documentation files

### 🛠️ Error Detection & Resolution
- **Syntax Error Detection**: Identifies and reports syntax errors across multiple languages
- **Missing Import Detection**: Finds and suggests missing import statements
- **Broken Reference Detection**: Identifies broken file paths and module references
- **Security Issue Detection**: Flags potential security vulnerabilities
- **Performance Issue Detection**: Identifies common performance anti-patterns

### 🔧 Autonomous Fixing
- **Auto-Import Addition**: Automatically adds missing import statements
- **Code Completion**: Uses AI to complete missing function implementations
- **Performance Optimization**: Fixes common performance issues (e.g., range(len()) → enumerate())
- **Code Style Fixes**: Addresses line length, spacing, and formatting issues
- **Backup Creation**: Creates automatic backups before making changes

### 📊 Diagnostic Reporting
- **Health Score Calculation**: Provides 0-100 project health score
- **Detailed Issue Reports**: Comprehensive markdown and JSON reports
- **Performance Metrics**: Tracks scan duration, memory usage, and throughput
- **Trend Analysis**: Compares health scores over time

### ⚡ Performance Optimization
- **Resource Management**: Intelligent CPU and memory usage control
- **Multi-threading**: Configurable thread pools for concurrent processing
- **Low-Resource Mode**: Optimized for systems with limited resources
- **Throttling**: Automatic throttling when system resources are constrained

## 🚀 Quick Start

### 1. Installation & Setup

```bash
# Run the deployment script (Windows)
.\deploy_ai_builder.ps1

# Or use the Python startup script
python start_ai_builder.py

# Or install manually
pip install -e .
```

### 2. Basic Usage

```bash
# Full project scan
python -m ai_mentor scan

# Scan with auto-fix
python -m ai_mentor scan --fix

# Low resource mode (for ThinkPads)
python -m ai_mentor scan --mode low --threads 2

# Fix existing issues
python -m ai_mentor fix-issues

# View health report
python -m ai_mentor health-report
```

### 3. Advanced Usage

```bash
# Custom resource limits
python -m ai_mentor scan --threads 4 --max-mem 1024

# Incremental scan (faster)
python -m ai_mentor scan --incremental

# Aggressive mode (high-performance systems)
python -m ai_mentor scan --mode aggressive

# Generate JSON report
python -m ai_mentor health-report --format json
```

## 🔧 Configuration

### Environment Variables

```bash
# Resource management
export AI_BUILDER_MAX_THREADS=4
export AI_BUILDER_MAX_MEMORY_MB=1024
export AI_BUILDER_CPU_THRESHOLD=70
export AI_BUILDER_LOW_RESOURCE_MODE=false

# Scanning options
export AI_BUILDER_MAX_DEPTH=10
export AI_BUILDER_MAX_FILE_SIZE_MB=10
export AI_BUILDER_INCLUDE_HIDDEN=false

# AI features
export AI_BUILDER_ENABLE_AI_FIXES=true
export AI_BUILDER_LLM_MODEL=llama3.1:8b
export AI_BUILDER_LLM_BASE_URL=http://localhost:11434

# Logging
export AI_BUILDER_LOG_LEVEL=INFO
export AI_BUILDER_LOG_FILE=ai_builder.log
```

### Configuration File

Create `ai_builder_config.json`:

```json
{
  "project_root": "/path/to/project",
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
      ".git", "__pycache__", "node_modules", ".venv"
    ]
  },
  "fixing": {
    "create_backups": true,
    "backup_retention_days": 7,
    "max_fixes_per_run": 100,
    "enable_ai_fixes": true
  }
}
```

## 🎯 Performance Modes

### Normal Mode (Default)
- **CPU Usage**: Up to 70%
- **Memory**: Up to 1GB
- **Threads**: Half of available CPU cores
- **Best for**: Most desktop systems

### Low Resource Mode
- **CPU Usage**: Up to 50%
- **Memory**: Up to 512MB
- **Threads**: 1-2 threads
- **Best for**: ThinkPads, older laptops, shared systems

### Aggressive Mode
- **CPU Usage**: Up to 90%
- **Memory**: Up to 2GB
- **Threads**: All available CPU cores
- **Best for**: High-performance workstations, dedicated build servers

## 📈 Health Score Calculation

The health score (0-100) is calculated based on:

- **Critical Issues**: -10 points each
- **High Issues**: -5 points each
- **Medium Issues**: -2 points each
- **Low Issues**: -1 point each
- **Info Issues**: -0.5 points each

### Health Ratings
- **90-100**: Excellent 🎉
- **70-89**: Good 👍
- **50-69**: Needs Attention ⚠️
- **0-49**: Critical 🚨

## 🔍 Issue Types Detected

### Syntax Errors
- Python syntax errors
- JavaScript/TypeScript syntax errors
- JSON/YAML parsing errors

### Import Issues
- Missing import statements
- Unused imports
- Circular import dependencies

### Code Quality
- Long lines (>120 characters)
- Excessive blank lines
- Complex functions
- Code duplication

### Security Issues
- Hardcoded passwords/API keys
- Use of eval()/exec()
- Shell injection risks
- Insecure file operations

### Performance Issues
- Inefficient loops (range(len()) patterns)
- String concatenation in loops
- Unnecessary list comprehensions

## 🛡️ Safety Features

### Backup System
- Automatic backups before any modifications
- Timestamped backup files
- Configurable retention period
- Easy restoration process

### Validation
- Syntax validation after fixes
- Rollback on errors
- Dry-run mode available
- User confirmation for critical changes

### Resource Protection
- CPU usage monitoring
- Memory usage limits
- Automatic throttling
- Graceful degradation

## 📊 Reporting

### Markdown Reports
```markdown
# AI Builder Diagnostic Report

## Scan Summary
- Health Score: 85.2/100
- Files Scanned: 127/130
- Issues Found: 23

## Issues by Severity
- Critical: 0
- High: 3
- Medium: 8
- Low: 12

## Recommendations
- Fix high-priority security issues
- Consider refactoring complex functions
```

### JSON Reports
```json
{
  "scan_summary": {
    "health_score": 85.2,
    "files_scanned": 127,
    "total_files": 130
  },
  "issues": [
    {
      "type": "missing_import",
      "severity": "high",
      "file_path": "src/main.py",
      "line_number": 15,
      "message": "Missing import: os",
      "auto_fixable": true
    }
  ]
}
```

## 🔧 Integration with AI Mentor Pro

AI Builder is fully integrated with the existing AI Mentor Pro CLI:

```bash
# All AI Builder commands are available through ai-mentor
python -m ai_mentor scan
python -m ai_mentor fix-issues
python -m ai_mentor health-report

# Or use the standalone module
python -m ai_builder scan
```

## 🎛️ CLI Reference

### `scan` Command
```bash
python -m ai_mentor scan [OPTIONS] [PATH]

Options:
  --mode [normal|low|aggressive]  Scan mode
  --fix                          Auto-fix issues
  --incremental                  Incremental scan
  --threads INTEGER              Number of threads
  --max-mem INTEGER              Max memory in MB
  --report/--no-report           Generate report
```

### `fix-issues` Command
```bash
python -m ai_mentor fix-issues [OPTIONS] [PATH]

Options:
  --mode [normal|low|aggressive]  Processing mode
```

### `health-report` Command
```bash
python -m ai_mentor health-report [OPTIONS] [PATH]

Options:
  --format [table|json|markdown]  Report format
```

## 🚀 Performance Tips

### For ThinkPads and Low-Spec Systems
```bash
# Use low resource mode
python -m ai_mentor scan --mode low

# Limit threads and memory
python -m ai_mentor scan --threads 2 --max-mem 512

# Use incremental scanning
python -m ai_mentor scan --incremental

# Set environment variables
export AI_BUILDER_LOW_RESOURCE_MODE=true
export AI_BUILDER_CPU_THRESHOLD=50
```

### For High-Performance Systems
```bash
# Use aggressive mode
python -m ai_mentor scan --mode aggressive

# Maximize resources
python -m ai_mentor scan --threads 8 --max-mem 2048

# Enable all features
export AI_BUILDER_ENABLE_AI_FIXES=true
```

## 🐛 Troubleshooting

### Common Issues

**1. High Memory Usage**
```bash
# Reduce memory limit
export AI_BUILDER_MAX_MEMORY_MB=512

# Enable low resource mode
export AI_BUILDER_LOW_RESOURCE_MODE=true
```

**2. Slow Performance**
```bash
# Reduce thread count
export AI_BUILDER_MAX_THREADS=2

# Enable throttling
export AI_BUILDER_ENABLE_THROTTLING=true
```

**3. AI Features Not Working**
```bash
# Check Ollama installation
ollama list

# Verify LLM connection
export AI_BUILDER_LLM_BASE_URL=http://localhost:11434
```

### Debug Mode
```bash
# Enable debug logging
export AI_BUILDER_LOG_LEVEL=DEBUG

# Run with verbose output
python -m ai_mentor scan --verbose
```

## 📝 Development

### Architecture
```
ai_builder.py
├── DeepScanner          # Project scanning and analysis
├── AutoFixer           # Autonomous issue fixing
├── DiagnosticReporter  # Report generation
├── ResourceManager     # System resource management
└── AIBuilder          # Main orchestrator
```

### Adding New Detectors
```python
def _detect_custom_issue(self, file_path: Path, content: str) -> List[DetectedIssue]:
    """Custom issue detector."""
    issues = []
    # Detection logic here
    return issues

# Add to DeepScanner.detectors list
self.detectors.append(self._detect_custom_issue)
```

### Adding New Fixers
```python
async def _fix_custom_issue(self, issue: DetectedIssue) -> Optional[str]:
    """Custom issue fixer."""
    # Fix logic here
    return "Fix description"

# Add to AutoFixer._fix_single_issue method
if issue.issue_type == IssueType.CUSTOM_ISSUE:
    return await self._fix_custom_issue(issue)
```

## 📄 License

This module is part of AI Mentor Pro and follows the same MIT license.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📞 Support

- **Documentation**: See AI_BUILDER_README.md
- **Issues**: Create GitHub issues for bugs
- **Discussions**: Use GitHub discussions for questions
- **Email**: contact@aimentor.dev

---

*Built with ❤️ for developers who want autonomous code quality and project health monitoring.*