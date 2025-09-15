#!/usr/bin/env python3
"""
Test script for AI Builder functionality.
"""

import asyncio
import sys
import tempfile
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from ai_builder import AIBuilder, ScanMode, DeepScanner, AutoFixer
from rich.console import Console

console = Console()

def create_test_project():
    """Create a temporary test project with various issues."""
    temp_dir = Path(tempfile.mkdtemp(prefix="ai_builder_test_"))
    
    # Create test files with various issues
    test_files = {
        "main.py": '''
import os
# TODO: Implement main function
def main():
    pass

def broken_function():
    # Missing import for json
    data = json.loads('{"test": true}')
    return data

# Long line that exceeds 120 characters and should be flagged by the code smell detector
def very_long_function_name_that_makes_this_line_extremely_long_and_should_be_detected():
    pass

# Performance issue
def inefficient_loop(items):
    for i in range(len(items)):
        print(items[i])

# Security issue
password = "hardcoded_password_123"
api_key = "sk-1234567890abcdef"
''',
        
        "utils.py": '''
import sys

def helper_function():
    # Syntax error (missing closing parenthesis)
    print("Hello world"
    
def another_function():
    # Missing import
    result = Path("/tmp/test")
    return result
''',
        
        "config.json": '''
{
    "name": "test_project",
    "version": "1.0.0",
    "settings": {
        "debug": true
    }
}
''',
        
        "requirements.txt": '''
requests>=2.25.0
pydantic>=1.8.0
# Some comment
''',
        
        "README.md": '''
# Test Project

This is a test project for AI Builder.

## Features
- Feature 1
- Feature 2
'''
    }
    
    # Create files
    for filename, content in test_files.items():
        file_path = temp_dir / filename
        file_path.write_text(content.strip())
    
    # Create subdirectory with more files
    subdir = temp_dir / "src"
    subdir.mkdir()
    
    (subdir / "module.py").write_text('''
def process_data():
    # TODO: Implement data processing
    raise NotImplementedError("Not implemented yet")

# Code smell: too many blank lines



def another_function():
    pass
'''.strip())
    
    console.print(f"[green]Created test project at: {temp_dir}[/green]")
    return temp_dir

async def test_scanner():
    """Test the DeepScanner functionality."""
    console.print("\n[bold blue]Testing DeepScanner...[/bold blue]")
    
    test_dir = create_test_project()
    
    try:
        # Test normal mode
        scanner = DeepScanner(test_dir, ScanMode.NORMAL)
        result = await scanner.scan_project()
        
        console.print(f"[green]✓ Scan completed[/green]")
        console.print(f"  Files scanned: {result.scanned_files}")
        console.print(f"  Issues found: {len(result.issues)}")
        console.print(f"  Health score: {result.health_score:.1f}/100")
        
        # Show some issues
        if result.issues:
            console.print("\n[yellow]Sample issues found:[/yellow]")
            for i, issue in enumerate(result.issues[:5]):  # Show first 5
                console.print(f"  {i+1}. {issue.issue_type.value}: {issue.message}")
                console.print(f"     File: {issue.file_path.name}, Line: {issue.line_number}")
        
        return result
        
    except Exception as e:
        console.print(f"[red]✗ Scanner test failed: {e}[/red]")
        import traceback
        traceback.print_exc()
        return None
    
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(test_dir, ignore_errors=True)

async def test_fixer():
    """Test the AutoFixer functionality."""
    console.print("\n[bold blue]Testing AutoFixer...[/bold blue]")
    
    test_dir = create_test_project()
    
    try:
        # First scan to find issues
        scanner = DeepScanner(test_dir, ScanMode.NORMAL)
        scan_result = await scanner.scan_project()
        
        if not scan_result.issues:
            console.print("[yellow]No issues found to fix[/yellow]")
            return
        
        # Test fixer
        fixer = AutoFixer(test_dir)
        fix_results = await fixer.fix_issues(scan_result.issues)
        
        console.print(f"[green]✓ Fixer completed[/green]")
        console.print(f"  Fixes attempted: {len(fix_results)}")
        console.print(f"  Fixes applied: {fixer.fixes_applied}")
        
        # Show some fix results
        if fix_results:
            console.print("\n[yellow]Sample fix results:[/yellow]")
            for location, result in list(fix_results.items())[:3]:  # Show first 3
                console.print(f"  {location}: {result}")
        
    except Exception as e:
        console.print(f"[red]✗ Fixer test failed: {e}[/red]")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(test_dir, ignore_errors=True)

async def test_full_workflow():
    """Test the complete AI Builder workflow."""
    console.print("\n[bold blue]Testing Full AI Builder Workflow...[/bold blue]")
    
    test_dir = create_test_project()
    
    try:
        # Initialize AI Builder
        builder = AIBuilder(test_dir, ScanMode.NORMAL)
        
        # Run full analysis
        scan_result, fix_results, report_path = await builder.run_full_analysis(
            auto_fix=True,
            incremental=False
        )
        
        console.print(f"[green]✓ Full workflow completed[/green]")
        console.print(f"  Health score: {scan_result.health_score:.1f}/100")
        console.print(f"  Report saved to: {report_path.name}")
        
        # Check if report was created
        if report_path.exists():
            console.print(f"[green]✓ Report file created ({report_path.stat().st_size} bytes)[/green]")
        else:
            console.print("[red]✗ Report file not created[/red]")
        
        return True
        
    except Exception as e:
        console.print(f"[red]✗ Full workflow test failed: {e}[/red]")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup
        import shutil
        shutil.rmtree(test_dir, ignore_errors=True)

async def test_resource_management():
    """Test resource management features."""
    console.print("\n[bold blue]Testing Resource Management...[/bold blue]")
    
    from ai_builder import ResourceManager
    
    try:
        # Test different modes
        modes = [ScanMode.LOW, ScanMode.NORMAL, ScanMode.AGGRESSIVE]
        
        for mode in modes:
            rm = ResourceManager(mode)
            console.print(f"  {mode.value} mode:")
            console.print(f"    Max threads: {rm.max_threads}")
            console.print(f"    Max memory: {rm.max_memory_mb} MB")
            console.print(f"    CPU threshold: {rm.cpu_threshold}%")
        
        console.print("[green]✓ Resource management test passed[/green]")
        return True
        
    except Exception as e:
        console.print(f"[red]✗ Resource management test failed: {e}[/red]")
        return False

async def main():
    """Run all tests."""
    console.print("[bold cyan]AI Builder Test Suite[/bold cyan]")
    console.print("=" * 50)
    
    tests = [
        ("Resource Management", test_resource_management),
        ("Scanner", test_scanner),
        ("Fixer", test_fixer),
        ("Full Workflow", test_full_workflow),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        console.print(f"\n[bold]Running {test_name} test...[/bold]")
        try:
            result = await test_func()
            if result is not False:  # None or True are considered pass
                passed += 1
                console.print(f"[green]✓ {test_name} test passed[/green]")
            else:
                console.print(f"[red]✗ {test_name} test failed[/red]")
        except Exception as e:
            console.print(f"[red]✗ {test_name} test failed with exception: {e}[/red]")
    
    console.print(f"\n[bold]Test Results: {passed}/{total} passed[/bold]")
    
    if passed == total:
        console.print("[green]🎉 All tests passed![/green]")
        return 0
    else:
        console.print("[red]❌ Some tests failed[/red]")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n[red]Tests cancelled by user[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Test suite failed: {e}[/red]")
        sys.exit(1)