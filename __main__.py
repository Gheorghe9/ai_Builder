"""
AI Mentor Pro - Command Line Interface

This module provides the main entry point for the AI Mentor Pro command-line interface.
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.logging import RichHandler

from . import __version__
from .core.database import DatabaseManager
from .core.llm import OllamaClient
from .tools.file_operations import FileManager

# Initialize Typer app
app = typer.Typer(
    name="ai-mentor",
    help="AI Mentor Pro - Your personal AI assistant for development and beyond",
    add_completion=False,
)

# Initialize console
console = Console()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[
        RichHandler(
            console=console,
            rich_tracebacks=True,
            tracebacks_show_locals=True,
        )
    ],
)
logger = logging.getLogger("ai_mentor")

# Global instances
db: Optional[DatabaseManager] = None
llm_client: Optional[OllamaClient] = None
file_manager: Optional[FileManager] = None


def version_callback(value: bool):
    """Print version and exit."""
    if value:
        console.print(f"[bold blue]AI Mentor Pro[/bold blue] v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        help="Show version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
    debug: bool = typer.Option(
        False, "--debug", "-d", help="Enable debug logging."
    ),
):
    """AI Mentor Pro - Your personal AI assistant for development and beyond."""
    if debug:
        logger.setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled.")


async def init_services():
    """Initialize global services."""
    global db, llm_client, file_manager
    
    # Initialize file manager
    file_manager = FileManager()
    
    # Initialize database
    db = DatabaseManager()
    await db.init_db()
    
    # Initialize LLM client
    llm_client = OllamaClient()
    
    logger.info("Services initialized successfully.")


async def close_services():
    """Close all services and release resources."""
    global db, llm_client
    
    if llm_client:
        await llm_client.close()
    
    if db:
        await db.close()
    
    logger.info("Services shut down successfully.")


@app.command()
async def chat(
    message: str = typer.Argument(..., help="Your message to the AI mentor"),
    model: str = typer.Option(
        None, "--model", "-m", help="Model to use for generation"
    ),
    temperature: float = typer.Option(
        0.7, "--temperature", "-t", help="Controls randomness (0-2)"
    ),
):
    """Chat with the AI mentor."""
    try:
        await init_services()
        
        if not llm_client:
            raise RuntimeError("LLM client not initialized")
        
        # Prepare messages
        messages = [
            {"role": "system", "content": "You are a helpful AI mentor."},
            {"role": "user", "content": message}
        ]
        
        # Generate response
        response = await llm_client.generate(
            messages=messages,
            model=model,
            temperature=temperature,
        )
        
        # Display response
        console.print(f"\n[bold green]AI Mentor:[/bold green] {response}\n")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        raise typer.Exit(1)
    finally:
        await close_services()


@app.command()
async def init(
    force: bool = typer.Option(
        False, "--force", "-f", help="Force reinitialization"
    ),
):
    """Initialize the AI Mentor Pro environment."""
    try:
        await init_services()
        console.print("[green]✓[/green] AI Mentor Pro initialized successfully!")
    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        raise typer.Exit(1)
    finally:
        await close_services()


@app.command()
async def list_models():
    """List available language models."""
    try:
        await init_services()
        
        if not llm_client:
            raise RuntimeError("LLM client not initialized")
        
        models = await llm_client.list_models()
        
        if not models:
            console.print("[yellow]No models found.[/yellow]")
            return
        
        console.print("\n[bold]Available Models:[/bold]\n")
        
        for model in models:
            console.print(f"[bold]{model.name}[/bold]")
            console.print(f"  ID: {model.id}")
            console.print(f"  Context Size: {model.context_size} tokens")
            console.print(f"  Local: {'Yes' if model.is_local else 'No'}")
            if model.description:
                console.print(f"  Description: {model.description}")
            console.print()
            
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise typer.Exit(1)
    finally:
        await close_services()


@app.command()
async def scan(
    path: str = typer.Argument(".", help="Project path to scan"),
    mode: str = typer.Option("normal", help="Scan mode (normal/low/aggressive)"),
    fix: bool = typer.Option(False, "--fix", "-f", help="Auto-fix issues"),
    incremental: bool = typer.Option(False, "--incremental", "-i", help="Incremental scan"),
    threads: Optional[int] = typer.Option(None, "--threads", "-t", help="Number of threads"),
    max_mem: Optional[int] = typer.Option(None, "--max-mem", help="Max memory in MB"),
    report: bool = typer.Option(True, "--report/--no-report", help="Generate report"),
):
    """Run deep system scan with AI Builder."""
    from ai_builder import AIBuilder, ScanMode
    
    try:
        # Validate mode
        scan_mode = ScanMode(mode.lower())
    except ValueError:
        console.print(f"[red]Invalid mode: {mode}. Use: normal, low, or aggressive[/red]")
        raise typer.Exit(1)
    
    project_path = Path(path).resolve()
    
    if not project_path.exists():
        console.print(f"[red]Error: Path {project_path} does not exist[/red]")
        raise typer.Exit(1)
    
    try:
        # Initialize AI Builder
        builder = AIBuilder(project_path, scan_mode)
        
        # Override resource settings if provided
        if threads:
            builder.scanner.resource_manager.max_threads = threads
        if max_mem:
            builder.scanner.resource_manager.max_memory_mb = max_mem
        
        # Run analysis
        scan_result, fix_results, report_path = await builder.run_full_analysis(
            auto_fix=fix,
            incremental=incremental
        )
        
        console.print(f"\n[green]✓[/green] Analysis completed successfully!")
        console.print(f"[dim]Report saved to: {report_path}[/dim]")
        
        # Exit with appropriate code
        if scan_result.critical_issues:
            console.print(f"[red]⚠️  {len(scan_result.critical_issues)} critical issues found[/red]")
            raise typer.Exit(2)
        elif scan_result.health_score < 70:
            console.print(f"[yellow]⚠️  Health score below threshold: {scan_result.health_score:.1f}/100[/yellow]")
            raise typer.Exit(1)
        else:
            console.print(f"[green]✓[/green] Project health is good: {scan_result.health_score:.1f}/100")
            
    except Exception as e:
        console.print(f"[red]Error during analysis: {e}[/red]")
        logger.exception("Analysis failed")
        raise typer.Exit(1)


@app.command()
async def fix_issues(
    path: str = typer.Argument(".", help="Project path"),
    mode: str = typer.Option("normal", help="Processing mode (normal/low/aggressive)"),
):
    """Auto-fix detected issues in the project."""
    from ai_builder import AIBuilder, ScanMode
    
    try:
        scan_mode = ScanMode(mode.lower())
    except ValueError:
        console.print(f"[red]Invalid mode: {mode}. Use: normal, low, or aggressive[/red]")
        raise typer.Exit(1)
    
    project_path = Path(path).resolve()
    
    if not project_path.exists():
        console.print(f"[red]Error: Path {project_path} does not exist[/red]")
        raise typer.Exit(1)
    
    try:
        builder = AIBuilder(project_path, scan_mode)
        
        # First scan to find issues
        console.print("[blue]Scanning for issues...[/blue]")
        scan_result = await builder.scanner.scan_project()
        
        if not scan_result.issues:
            console.print("[green]✓ No issues found to fix![/green]")
            return
        
        fixable_issues = [i for i in scan_result.issues if i.auto_fixable]
        console.print(f"[yellow]Found {len(scan_result.issues)} issues, {len(fixable_issues)} auto-fixable[/yellow]")
        
        if not fixable_issues:
            console.print("[yellow]No auto-fixable issues found[/yellow]")
            return
        
        # Apply fixes
        fix_results = await builder.fixer.fix_issues(scan_result.issues)
        
        # Generate report
        report_path = builder.reporter.generate_report(scan_result, fix_results)
        
        fixes_applied = len([r for r in fix_results.values() if "✅" in r])
        console.print(f"[green]✓ Applied {fixes_applied} fixes[/green]")
        console.print(f"[dim]Report saved to: {report_path}[/dim]")
        
    except Exception as e:
        console.print(f"[red]Error during fix: {e}[/red]")
        logger.exception("Fix failed")
        raise typer.Exit(1)


@app.command()
def health_report(
    path: str = typer.Argument(".", help="Project path"),
    format: str = typer.Option("table", help="Report format (table/json/markdown)"),
):
    """Display project health report from last scan."""
    project_path = Path(path).resolve()
    reports_dir = project_path / ".ai_builder_reports"
    
    if not reports_dir.exists():
        console.print("[red]No reports found. Run 'ai-mentor scan' first.[/red]")
        raise typer.Exit(1)
    
    # Find latest JSON report
    json_files = list(reports_dir.glob("diagnostic_report_*.json"))
    if not json_files:
        console.print("[red]No reports found. Run 'ai-mentor scan' first.[/red]")
        raise typer.Exit(1)
    
    latest_report = max(json_files, key=lambda p: p.stat().st_mtime)
    
    try:
        with open(latest_report, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if format == "json":
            console.print_json(data=data)
        elif format == "markdown":
            # Find corresponding markdown file
            md_file = latest_report.with_suffix('.md')
            if md_file.exists():
                with open(md_file, 'r', encoding='utf-8') as f:
                    console.print(f.read())
            else:
                console.print("[red]Markdown report not found[/red]")
        else:  # table format
            from rich.table import Table
            
            # Summary table
            summary = data['scan_summary']
            table = Table(title="Project Health Summary", show_header=True, header_style="bold magenta")
            table.add_column("Metric", style="dim", width=20)
            table.add_column("Value", justify="right")
            
            table.add_row("Health Score", f"{summary['health_score']:.1f}/100")
            table.add_row("Files Scanned", f"{summary['files_scanned']}/{summary['total_files']}")
            table.add_row("Scan Mode", summary['mode'])
            table.add_row("Last Scan", summary['timestamp'][:19])
            
            # Count issues by severity
            issues = data['issues']
            critical = len([i for i in issues if i['severity'] == 'critical'])
            high = len([i for i in issues if i['severity'] == 'high'])
            medium = len([i for i in issues if i['severity'] == 'medium'])
            low = len([i for i in issues if i['severity'] == 'low'])
            
            table.add_row("Critical Issues", str(critical))
            table.add_row("High Issues", str(high))
            table.add_row("Medium Issues", str(medium))
            table.add_row("Low Issues", str(low))
            
            console.print(table)
            
            # Health status
            health_score = summary['health_score']
            if health_score >= 90:
                status = "[bold green]Excellent[/bold green] 🎉"
            elif health_score >= 70:
                status = "[bold yellow]Good[/bold yellow] 👍"
            elif health_score >= 50:
                status = "[bold orange]Needs Attention[/bold orange] ⚠️"
            else:
                status = "[bold red]Critical[/bold red] 🚨"
            
            console.print(f"\n[bold]Overall Health:[/bold] {status}")
            
            if data.get('recommendations'):
                console.print(f"\n[bold]Recommendations:[/bold]")
                console.print(data['recommendations'])
    
    except Exception as e:
        console.print(f"[red]Error reading report: {e}[/red]")
        raise typer.Exit(1)


if __name__ == "__main__":
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[red]Operation cancelled by user.[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        sys.exit(1)
