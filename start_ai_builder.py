#!/usr/bin/env python3
"""
AI Builder Startup Script
=========================

Easy startup script for the AI Builder with system checks and initialization.
"""

import asyncio
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

console = Console()

def check_python_version() -> bool:
    """Check if Python version is compatible."""
    min_version = (3, 8)
    current = sys.version_info[:2]
    
    if current >= min_version:
        console.print(f"[green]✓[/green] Python {current[0]}.{current[1]} (minimum {min_version[0]}.{min_version[1]} required)")
        return True
    else:
        console.print(f"[red]✗[/red] Python {current[0]}.{current[1]} (minimum {min_version[0]}.{min_version[1]} required)")
        return False

def check_dependencies() -> bool:
    """Check if required dependencies are installed."""
    required_packages = [
        'typer', 'rich', 'psutil', 'aiohttp', 'watchdog', 
        'pydantic', 'sqlalchemy', 'backoff'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            console.print(f"[green]✓[/green] {package}")
        except ImportError:
            console.print(f"[red]✗[/red] {package}")
            missing.append(package)
    
    return len(missing) == 0

def install_dependencies() -> bool:
    """Install missing dependencies."""
    console.print("[yellow]Installing dependencies...[/yellow]")
    
    try:
        # Install from pyproject.toml
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", "-e", "."
        ], capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode == 0:
            console.print("[green]✓ Dependencies installed successfully[/green]")
            return True
        else:
            console.print(f"[red]✗ Failed to install dependencies: {result.stderr}[/red]")
            return False
    except Exception as e:
        console.print(f"[red]✗ Error installing dependencies: {e}[/red]")
        return False

def check_ollama() -> bool:
    """Check if Ollama is available."""
    try:
        result = subprocess.run(['ollama', 'list'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            console.print("[green]✓[/green] Ollama is available")
            return True
        else:
            console.print("[yellow]⚠[/yellow] Ollama not responding")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        console.print("[yellow]⚠[/yellow] Ollama not found (AI features will be limited)")
        return False

def check_system_resources() -> dict:
    """Check system resources."""
    try:
        import psutil
        
        # CPU info
        cpu_count = os.cpu_count() or 1
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # Memory info
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        memory_available_gb = memory.available / (1024**3)
        
        # Disk info
        disk = psutil.disk_usage('.')
        disk_free_gb = disk.free / (1024**3)
        
        resources = {
            'cpu_count': cpu_count,
            'cpu_usage': cpu_usage,
            'memory_total_gb': memory_gb,
            'memory_available_gb': memory_available_gb,
            'disk_free_gb': disk_free_gb
        }
        
        # Display resource info
        table = Table(title="System Resources", show_header=True, header_style="bold blue")
        table.add_column("Resource", style="dim")
        table.add_column("Value", justify="right")
        
        table.add_row("CPU Cores", str(cpu_count))
        table.add_row("CPU Usage", f"{cpu_usage:.1f}%")
        table.add_row("Total Memory", f"{memory_gb:.1f} GB")
        table.add_row("Available Memory", f"{memory_available_gb:.1f} GB")
        table.add_row("Free Disk Space", f"{disk_free_gb:.1f} GB")
        
        console.print(table)
        
        # Check if resources are adequate
        adequate = (
            memory_available_gb >= 1.0 and  # At least 1GB free RAM
            disk_free_gb >= 2.0 and        # At least 2GB free disk
            cpu_usage < 90                  # CPU not overloaded
        )
        
        if adequate:
            console.print("[green]✓ System resources are adequate[/green]")
        else:
            console.print("[yellow]⚠ System resources may be limited[/yellow]")
        
        return resources
        
    except ImportError:
        console.print("[red]✗ Cannot check system resources (psutil not available)[/red]")
        return {}

def suggest_mode(resources: dict) -> str:
    """Suggest optimal scan mode based on system resources."""
    if not resources:
        return "normal"
    
    memory_gb = resources.get('memory_available_gb', 4)
    cpu_count = resources.get('cpu_count', 2)
    cpu_usage = resources.get('cpu_usage', 50)
    
    if memory_gb < 2 or cpu_count < 2 or cpu_usage > 80:
        return "low"
    elif memory_gb >= 8 and cpu_count >= 4 and cpu_usage < 50:
        return "aggressive"
    else:
        return "normal"

def create_sample_config():
    """Create a sample configuration file."""
    config_path = Path("ai_builder_config.json")
    
    if config_path.exists():
        console.print(f"[yellow]Configuration file already exists: {config_path}[/yellow]")
        return
    
    sample_config = {
        "project_root": str(Path.cwd()),
        "log_level": "INFO",
        "resources": {
            "max_threads": None,
            "max_memory_mb": None,
            "cpu_threshold": 70.0,
            "enable_throttling": True,
            "low_resource_mode": False
        },
        "scanning": {
            "max_depth": 10,
            "max_file_size_mb": 10,
            "include_hidden_files": False,
            "ignore_patterns": [
                ".git", "__pycache__", "node_modules", ".venv", "venv",
                "build", "dist", ".pytest_cache", ".mypy_cache", ".tox"
            ]
        },
        "fixing": {
            "create_backups": True,
            "backup_retention_days": 7,
            "max_fixes_per_run": 100,
            "enable_ai_fixes": True
        },
        "reporting": {
            "output_format": "markdown",
            "include_performance_metrics": True,
            "retention_days": 30
        }
    }
    
    try:
        import json
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(sample_config, f, indent=2)
        console.print(f"[green]✓ Created sample configuration: {config_path}[/green]")
    except Exception as e:
        console.print(f"[red]✗ Failed to create config file: {e}[/red]")

async def run_quick_scan(project_path: Path, mode: str = "normal"):
    """Run a quick scan to test the system."""
    try:
        from ai_builder import AIBuilder, ScanMode
        
        console.print(f"[blue]Running quick scan in {mode} mode...[/blue]")
        
        scan_mode = ScanMode(mode)
        builder = AIBuilder(project_path, scan_mode)
        
        # Run a limited scan (max 10 files for testing)
        builder.scanner.max_depth = 2  # Limit depth for quick scan
        
        scan_result = await builder.scanner.scan_project()
        
        console.print(f"[green]✓ Quick scan completed[/green]")
        console.print(f"  Files scanned: {scan_result.scanned_files}")
        console.print(f"  Issues found: {len(scan_result.issues)}")
        console.print(f"  Health score: {scan_result.health_score:.1f}/100")
        
        return True
        
    except Exception as e:
        console.print(f"[red]✗ Quick scan failed: {e}[/red]")
        return False

def main():
    """Main startup function."""
    console.print(Panel.fit(
        "[bold blue]AI Builder - Autonomous Project Enhancement[/bold blue]\n"
        "System Initialization and Health Check",
        border_style="blue"
    ))
    
    # System checks
    console.print("\n[bold]System Checks:[/bold]")
    
    checks_passed = 0
    total_checks = 4
    
    # Check Python version
    if check_python_version():
        checks_passed += 1
    
    # Check dependencies
    console.print("\n[bold]Checking dependencies:[/bold]")
    if check_dependencies():
        checks_passed += 1
    else:
        console.print("\n[yellow]Some dependencies are missing. Install them? [y/N][/yellow]", end=" ")
        if input().lower().startswith('y'):
            if install_dependencies():
                checks_passed += 1
    
    # Check Ollama
    if check_ollama():
        checks_passed += 1
    
    # Check system resources
    console.print("\n[bold]System Resources:[/bold]")
    resources = check_system_resources()
    if resources:
        checks_passed += 1
    
    # Summary
    console.print(f"\n[bold]System Check Summary:[/bold] {checks_passed}/{total_checks} passed")
    
    if checks_passed < 2:
        console.print("[red]⚠ System not ready. Please address the issues above.[/red]")
        return
    
    # Suggest optimal mode
    suggested_mode = suggest_mode(resources)
    console.print(f"\n[bold]Recommended scan mode:[/bold] [cyan]{suggested_mode}[/cyan]")
    
    # Create sample config
    console.print("\n[bold]Configuration:[/bold]")
    create_sample_config()
    
    # Offer to run quick test
    console.print(f"\n[yellow]Run a quick test scan? [Y/n][/yellow]", end=" ")
    if not input().lower().startswith('n'):
        project_path = Path.cwd()
        success = asyncio.run(run_quick_scan(project_path, suggested_mode))
        
        if success:
            console.print("\n[green]🎉 AI Builder is ready to use![/green]")
            console.print("\n[bold]Usage examples:[/bold]")
            console.print("  [cyan]python -m ai_mentor scan[/cyan]                    # Full project scan")
            console.print("  [cyan]python -m ai_mentor scan --fix[/cyan]             # Scan and auto-fix")
            console.print("  [cyan]python -m ai_mentor scan --mode low[/cyan]        # Low resource mode")
            console.print("  [cyan]python -m ai_mentor fix-issues[/cyan]             # Fix existing issues")
            console.print("  [cyan]python -m ai_mentor health-report[/cyan]          # View health report")
        else:
            console.print("\n[red]⚠ Quick test failed. Check the logs for details.[/red]")
    
    console.print(f"\n[dim]AI Builder initialized in: {Path.cwd()}[/dim]")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[red]Setup cancelled by user.[/red]")
    except Exception as e:
        console.print(f"\n[red]Setup failed: {e}[/red]")
        sys.exit(1)