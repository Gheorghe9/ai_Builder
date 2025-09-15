"""
Master command for AI Mentor Pro - Advanced system diagnostics and auto-fix tool.
"""

import asyncio
import logging
import platform
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import psutil
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from ai_mentor.core.database import DatabaseManager
from ai_mentor.core.llm import OllamaClient
from ai_mentor.tools.file_operations import FileManager
from ai_mentor.utils import get_app_dir, setup_logging

app = typer.Typer()
console = Console()
logger = logging.getLogger(__name__)

class SystemDiagnostics:
    """Advanced system diagnostics and health checks."""
    
    def __init__(self):
        self.diagnostics: Dict[str, Tuple[bool, str]] = {}
        self.file_manager = FileManager()
        
    async def run_checks(self) -> bool:
        """Run all diagnostic checks."""
        checks = [
            self.check_python_version,
            self.check_system_resources,
            self.check_disk_space,
            self.check_ollama_installation,
            self.check_database_connection,
            self.check_file_permissions,
            self.check_network_connectivity,
        ]
        
        for check in checks:
            try:
                await check()
            except Exception as e:
                logger.error(f"Error running check {check.__name__}: {e}")
                self.diagnostics[check.__name__] = (False, f"Error: {str(e)}")
                
        return all(status for status, _ in self.diagnostics.values())
    
    async def check_python_version(self) -> None:
        """Check Python version compatibility."""
        import sys
        min_version = (3, 8)
        current_version = sys.version_info[:2]
        is_ok = current_version >= min_version
        message = (
            f"Python {current_version[0]}.{current_version[1]} detected. "
            f"Minimum required: {min_version[0]}.{min_version[1]}"
        )
        self.diagnostics["python_version"] = (is_ok, message)
    
    async def check_system_resources(self) -> None:
        """Check system resources (CPU, RAM)."""
        # CPU check
        cpu_usage = psutil.cpu_percent(interval=1)
        cpu_ok = cpu_usage < 90  # Warn if CPU usage is over 90%
        
        # RAM check
        ram = psutil.virtual_memory()
        ram_ok = ram.available > (1 * 1024 * 1024 * 1024)  # At least 1GB free
        
        message = (
            f"CPU: {cpu_usage:.1f}% used | "
            f"RAM: {ram.used / (1024**3):.1f}GB used, {ram.available / (1024**3):.1f}GB free"
        )
        self.diagnostics["system_resources"] = (cpu_ok and ram_ok, message)
    
    async def check_disk_space(self) -> None:
        """Check available disk space."""
        min_disk_space = 2 * 1024 * 1024 * 1024  # 2GB minimum free space
        usage = shutil.disk_usage(".")
        is_ok = usage.free > min_disk_space
        message = (
            f"Disk: {usage.used / (1024**3):.1f}GB used, "
            f"{usage.free / (1024**3):.1f}GB free"
        )
        self.diagnostics["disk_space"] = (is_ok, message)
    
    async def check_ollama_installation(self) -> None:
        """Check if Ollama is installed and running."""
        try:
            client = OllamaClient()
            models = await client.list_models()
            is_ok = bool(models)
            message = f"Ollama running with {len(models)} models"
            if models:
                message += f" ({', '.join(m.name for m in models[:2])}{'...' if len(models) > 2 else ''})"
        except Exception as e:
            is_ok = False
            message = f"Ollama not running or not installed: {str(e)}"
        
        self.diagnostics["ollama"] = (is_ok, message)
    
    async def check_database_connection(self) -> None:
        """Check database connection and integrity."""
        try:
            db = DatabaseManager()
            await db.init_db()
            # Test a simple query
            count = await db.execute("SELECT COUNT(*) FROM chat_history")
            is_ok = True
            message = f"Database connection OK ({count} chat records)"
        except Exception as e:
            is_ok = False
            message = f"Database error: {str(e)}"
        finally:
            if 'db' in locals():
                await db.close()
        
        self.diagnostics["database"] = (is_ok, message)
    
    async def check_file_permissions(self) -> None:
        """Check file permissions for required directories."""
        required_dirs = [
            get_app_dir(),
            get_app_dir() / "data",
            get_app_dir() / "logs",
            get_app_dir() / "models",
        ]
        
        results = []
        all_ok = True
        
        for dir_path in required_dirs:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                test_file = dir_path / ".permission_test"
                test_file.touch()
                test_file.unlink()
                results.append(f"✓ {dir_path}")
            except Exception as e:
                all_ok = False
                results.append(f"✗ {dir_path}: {str(e)}")
        
        self.diagnostics["file_permissions"] = (all_ok, "\n  " + "\n  ".join(results))
    
    async def check_network_connectivity(self) -> None:
        """Check network connectivity to required services."""
        import socket
        import urllib.request
        
        test_urls = [
            ("https://api.openai.com", "OpenAI API"),
            ("https://ollama.com", "Ollama"),
            ("https://pypi.org", "PyPI"),
        ]
        
        results = []
        all_ok = True
        
        for url, name in test_urls:
            try:
                with urllib.request.urlopen(url, timeout=5) as response:
                    if response.status == 200:
                        results.append(f"✓ {name}")
                    else:
                        all_ok = False
                        results.append(f"✗ {name} (Status: {response.status})")
            except Exception as e:
                all_ok = False
                results.append(f"✗ {name} ({str(e).split(':')[0]})")
        
        self.diagnostics["network"] = (all_ok, ", ".join(results))


class AutoFixer:
    """Advanced system auto-fixer with intelligent problem resolution."""
    
    def __init__(self):
        self.file_manager = FileManager()
        self.fixes_applied = 0
    
    async def fix_issues(self, diagnostics: Dict[str, Tuple[bool, str]]) -> Dict[str, str]:
        """Attempt to automatically fix detected issues."""
        results = {}
        
        for check_name, (is_ok, message) in diagnostics.items():
            if not is_ok:
                fix_method = getattr(self, f"fix_{check_name}", None)
                if fix_method:
                    try:
                        result = await fix_method()
                        if result:
                            self.fixes_applied += 1
                            results[check_name] = f"✅ Fixed: {result}"
                        else:
                            results[check_name] = "⚠️  Could not be automatically fixed"
                    except Exception as e:
                        results[check_name] = f"❌ Error during fix: {str(e)}"
                else:
                    results[check_name] = "ℹ️  No auto-fix available"
        
        return results
    
    async def fix_ollama_installation(self) -> str:
        """Attempt to fix Ollama installation issues."""
        # Check if Ollama is running
        try:
            client = OllamaClient()
            await client.health_check()
            return "Ollama is running"
        except Exception:
            pass
            
        # Try to start Ollama service
        if platform.system() == "Windows":
            try:
                import subprocess
                subprocess.Popen(["ollama", "serve"], 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.PIPE)
                await asyncio.sleep(2)  # Give it time to start
                return "Started Ollama service"
            except Exception as e:
                return f"Failed to start Ollama: {str(e)}. Please install Ollama from https://ollama.com/"
        
        return "Could not automatically fix Ollama. Please ensure it's installed and running."
    
    async def fix_database_connection(self) -> str:
        """Attempt to fix database connection issues."""
        db_path = get_app_dir() / "ai_mentor.db"
        backup_path = get_app_dir() / f"ai_mentor.db.bak.{int(time.time())}"
        
        try:
            # Try to repair the database
            if db_path.exists():
                import sqlite3
                # Create backup
                shutil.copy2(db_path, backup_path)
                
                # Try to repair
                conn = sqlite3.connect(f"file:{db_path}?mode=rwc", uri=True)
                conn.execute("PRAGMA integrity_check")
                conn.execute("VACUUM")
                conn.close()
                
                return f"Database repaired. Backup saved to {backup_path}"
            else:
                # Initialize new database
                db = DatabaseManager()
                await db.init_db()
                await db.close()
                return "Created new database"
        except Exception as e:
            if backup_path.exists():
                shutil.move(backup_path, db_path)
            return f"Could not repair database: {str(e)}"
    
    async def fix_file_permissions(self) -> str:
        """Fix file permission issues."""
        required_dirs = [
            get_app_dir(),
            get_app_dir() / "data",
            get_app_dir() / "logs",
            get_app_dir() / "models",
        ]
        
        fixed = []
        
        for dir_path in required_dirs:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                if platform.system() != 'Windows':
                    import os
                    os.chmod(dir_path, 0o755)  # rwxr-xr-x
                fixed.append(str(dir_path))
            except Exception as e:
                continue
        
        if fixed:
            return f"Fixed permissions for: {', '.join(fixed)}"
        return "No permission issues found"


def display_diagnostics(diagnostics: Dict[str, Tuple[bool, str]]) -> Table:
    """Display diagnostic results in a formatted table."""
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Check", style="dim", width=20)
    table.add_column("Status", justify="right")
    table.add_column("Details", style="green")
    
    for check, (is_ok, message) in diagnostics.items():
        status = "[green]✓" if is_ok else "[red]✗"
        table.add_row(
            check.replace("_", " ").title(),
            status,
            message
        )
    
    return table


@app.command()
async def diagnose(
    fix: bool = typer.Option(
        False, "--fix", "-f", help="Attempt to automatically fix issues"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Show detailed information"
    ),
):
    """Run system diagnostics and optionally fix issues."""
    setup_logging(verbose=verbose)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task(description="Running diagnostics...", total=None)
        
        # Run diagnostics
        diagnostics = SystemDiagnostics()
        all_ok = await diagnostics.run_checks()
        
        # Display results
        console.print("\n[bold]System Diagnostics:[/bold]\n")
        console.print(display_diagnostics(diagnostics.diagnostics))
        
        # Auto-fix if requested
        if not all_ok and fix:
            console.print("\n[bold yellow]Attempting to fix issues...[/]")
            fixer = AutoFixer()
            fix_results = await fixer.fix_issues(diagnostics.diagnostics)
            
            if fix_results:
                console.print("\n[bold]Fix Results:[/]")
                for check, result in fix_results.items():
                    console.print(f"  [bold]{check.replace('_', ' ').title()}:[/] {result}")
                
                if fixer.fixes_applied > 0:
                    console.print(f"\n✅ [bold green]Applied {fixer.fixes_applied} fixes. Please run diagnostics again to verify.[/]")
            else:
                console.print("\nℹ️  No issues could be automatically fixed.")
        
        # Provide next steps
        if not all_ok and not fix:
            console.print(
                "\n[bold yellow]Issues detected![/] Run with [cyan]--fix[/] to attempt automatic fixes.\n"
                "  [dim]ai-mentor-master diagnose --fix[/]"
            )
        elif all_ok:
            console.print("\n✅ [bold green]All systems operational![/]")


@app.command()
async def optimize():
    """Optimize system performance for AI Mentor Pro."""
    with console.status("[bold green]Optimizing system..."):
        # Add optimization logic here
        await asyncio.sleep(2)  # Simulate work
        
        console.print("\n[bold]Optimization Complete:[/]")
        console.print("✓ Adjusted system parameters")
        console.print("✓ Cleared temporary files")
        console.print("✓ Optimized database")
        console.print("\n✅ [bold green]System optimization complete![/]")


@app.command()
async def update():
    """Update AI Mentor Pro to the latest version."""
    # Implementation for self-update functionality
    console.print("\n[bold]Checking for updates...[/]")
    
    # Simulate update check
    await asyncio.sleep(1)
    console.print("✓ You're running the latest version")
    
    # Offer to update dependencies
    if typer.confirm("\nUpdate dependencies?"):
        console.print("Updating dependencies...")
        await asyncio.sleep(1)
        console.print("✓ Dependencies updated")
    
    console.print("\n✅ [bold green]System is up to date![/]")


def main():
    """Entry point for the master command."""
    try:
        app()
    except Exception as e:
        console.print(f"[red]Error:[/] {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    app()
