"""
AI Builder - Autonomous AI Module for Project Enhancement
========================================================

This module provides autonomous AI capabilities for deep system scanning,
error detection & resolution, completion of missing components, file restoration,
codebase optimization, and diagnostic reporting.

Designed for high performance on low-spec hardware with configurable resource management.
"""

import asyncio
import ast
import json
import logging
import os
import platform
import psutil
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
from enum import Enum

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

# Import existing modules
try:
    from .file_operations import FileManager
    from .llm import OllamaClient, Message, MessageRole
    from .database import DatabaseManager
    from .utils import get_app_dir, setup_logging
except ImportError:
    # Fallback for direct execution
    from file_operations import FileManager
    from llm import OllamaClient, Message, MessageRole
    from database import DatabaseManager
    from utils import get_app_dir, setup_logging

logger = logging.getLogger(__name__)
console = Console()

class ScanMode(str, Enum):
    """Scan modes for resource optimization."""
    NORMAL = "normal"
    LOW = "low"
    AGGRESSIVE = "aggressive"

class IssueType(str, Enum):
    """Types of issues that can be detected."""
    SYNTAX_ERROR = "syntax_error"
    RUNTIME_ERROR = "runtime_error"
    LOGICAL_ERROR = "logical_error"
    MISSING_IMPORT = "missing_import"
    MISSING_FUNCTION = "missing_function"
    MISSING_FILE = "missing_file"
    BROKEN_REFERENCE = "broken_reference"
    DEPENDENCY_CONFLICT = "dependency_conflict"
    PERFORMANCE_ISSUE = "performance_issue"
    SECURITY_ISSUE = "security_issue"
    CODE_SMELL = "code_smell"

class IssueSeverity(str, Enum):
    """Severity levels for detected issues."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

@dataclass
class DetectedIssue:
    """Represents a detected issue in the codebase."""
    issue_type: IssueType
    severity: IssueSeverity
    file_path: Path
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    message: str = ""
    suggestion: str = ""
    auto_fixable: bool = False
    context: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ScanResult:
    """Results from a system scan."""
    scan_id: str
    timestamp: datetime
    scan_mode: ScanMode
    total_files: int
    scanned_files: int
    issues: List[DetectedIssue]
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def critical_issues(self) -> List[DetectedIssue]:
        return [i for i in self.issues if i.severity == IssueSeverity.CRITICAL]
    
    @property
    def high_issues(self) -> List[DetectedIssue]:
        return [i for i in self.issues if i.severity == IssueSeverity.HIGH]
    
    @property
    def health_score(self) -> float:
        """Calculate project health score (0-100)."""
        if not self.issues:
            return 100.0
        
        # Weight issues by severity
        weights = {
            IssueSeverity.CRITICAL: 10,
            IssueSeverity.HIGH: 5,
            IssueSeverity.MEDIUM: 2,
            IssueSeverity.LOW: 1,
            IssueSeverity.INFO: 0.5
        }
        
        total_weight = sum(weights[issue.severity] for issue in self.issues)
        max_possible = self.scanned_files * 2  # Assume max 2 points per file
        
        score = max(0, 100 - (total_weight / max_possible * 100))
        return min(100.0, score)

class ResourceManager:
    """Manages system resources and performance optimization."""
    
    def __init__(self, mode: ScanMode = ScanMode.NORMAL):
        self.mode = mode
        self.max_threads = self._calculate_max_threads()
        self.max_memory_mb = self._calculate_max_memory()
        self.cpu_threshold = self._get_cpu_threshold()
        
    def _calculate_max_threads(self) -> int:
        """Calculate optimal thread count based on system and mode."""
        cpu_count = os.cpu_count() or 1
        
        if self.mode == ScanMode.LOW:
            return max(1, cpu_count // 4)
        elif self.mode == ScanMode.NORMAL:
            return max(2, cpu_count // 2)
        else:  # AGGRESSIVE
            return cpu_count
    
    def _calculate_max_memory(self) -> int:
        """Calculate maximum memory usage in MB."""
        total_memory = psutil.virtual_memory().total
        total_mb = total_memory // (1024 * 1024)
        
        if self.mode == ScanMode.LOW:
            return min(512, total_mb // 8)
        elif self.mode == ScanMode.NORMAL:
            return min(1024, total_mb // 4)
        else:  # AGGRESSIVE
            return min(2048, total_mb // 2)
    
    def _get_cpu_threshold(self) -> float:
        """Get CPU usage threshold for throttling."""
        if self.mode == ScanMode.LOW:
            return 50.0
        elif self.mode == ScanMode.NORMAL:
            return 70.0
        else:  # AGGRESSIVE
            return 90.0
    
    def should_throttle(self) -> bool:
        """Check if processing should be throttled."""
        cpu_usage = psutil.cpu_percent(interval=0.1)
        memory_usage = psutil.virtual_memory().percent
        
        return (cpu_usage > self.cpu_threshold or 
                memory_usage > 85.0)
    
    def wait_for_resources(self, max_wait: float = 5.0):
        """Wait for system resources to become available."""
        start_time = time.time()
        while self.should_throttle() and (time.time() - start_time) < max_wait:
            time.sleep(0.5)

class DeepScanner:
    """Deep system scanner for comprehensive codebase analysis."""
    
    def __init__(self, 
                 project_root: Path,
                 mode: ScanMode = ScanMode.NORMAL,
                 max_depth: int = 10):
        self.project_root = Path(project_root).resolve()
        self.mode = mode
        self.max_depth = max_depth
        self.resource_manager = ResourceManager(mode)
        self.file_manager = FileManager(project_root)
        
        # File patterns to scan
        self.code_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cpp', '.h', '.hpp', '.cs', '.go', '.rs', '.rb', '.php'}
        self.config_extensions = {'.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.env'}
        self.ignore_patterns = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', 'build', 'dist', '.pytest_cache'}
        
        # Issue detectors
        self.detectors = [
            self._detect_syntax_errors,
            self._detect_missing_imports,
            self._detect_missing_functions,
            self._detect_broken_references,
            self._detect_dependency_conflicts,
            self._detect_security_issues,
            self._detect_performance_issues,
            self._detect_code_smells
        ]
    
    async def scan_project(self, 
                          incremental: bool = False,
                          file_patterns: Optional[List[str]] = None) -> ScanResult:
        """Perform comprehensive project scan."""
        scan_id = f"scan_{int(time.time())}"
        start_time = time.time()
        
        console.print(f"[bold blue]Starting deep scan in {self.mode.value} mode...[/bold blue]")
        
        # Discover files to scan
        files_to_scan = await self._discover_files(file_patterns, incremental)
        
        issues = []
        scanned_count = 0
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
            transient=False
        ) as progress:
            
            scan_task = progress.add_task(
                f"Scanning {len(files_to_scan)} files...", 
                total=len(files_to_scan)
            )
            
            # Process files in batches to manage memory
            batch_size = min(self.resource_manager.max_threads * 2, 20)
            
            for i in range(0, len(files_to_scan), batch_size):
                batch = files_to_scan[i:i + batch_size]
                
                # Wait for resources if needed
                self.resource_manager.wait_for_resources()
                
                # Process batch
                batch_issues = await self._scan_file_batch(batch)
                issues.extend(batch_issues)
                scanned_count += len(batch)
                
                progress.update(scan_task, completed=scanned_count)
        
        end_time = time.time()
        
        result = ScanResult(
            scan_id=scan_id,
            timestamp=datetime.now(),
            scan_mode=self.mode,
            total_files=len(files_to_scan),
            scanned_files=scanned_count,
            issues=issues,
            performance_metrics={
                'scan_duration': end_time - start_time,
                'files_per_second': scanned_count / (end_time - start_time) if end_time > start_time else 0,
                'memory_peak_mb': psutil.Process().memory_info().rss // (1024 * 1024)
            }
        )
        
        console.print(f"[green]✓[/green] Scan completed: {len(issues)} issues found")
        console.print(f"[dim]Health Score: {result.health_score:.1f}/100[/dim]")
        
        return result
    
    async def _discover_files(self, 
                             file_patterns: Optional[List[str]] = None,
                             incremental: bool = False) -> List[Path]:
        """Discover files to scan."""
        files = []
        
        def should_scan_file(file_path: Path) -> bool:
            # Check if file should be ignored
            for ignore in self.ignore_patterns:
                if ignore in str(file_path):
                    return False
            
            # Check extension
            if file_path.suffix.lower() in (self.code_extensions | self.config_extensions):
                return True
            
            # Check patterns if provided
            if file_patterns:
                for pattern in file_patterns:
                    if file_path.match(pattern):
                        return True
            
            return False
        
        # Walk directory tree
        for root, dirs, filenames in os.walk(self.project_root):
            # Filter out ignored directories
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns]
            
            # Check depth
            depth = len(Path(root).relative_to(self.project_root).parts)
            if depth > self.max_depth:
                continue
            
            for filename in filenames:
                file_path = Path(root) / filename
                if should_scan_file(file_path):
                    files.append(file_path)
        
        return files
    
    async def _scan_file_batch(self, files: List[Path]) -> List[DetectedIssue]:
        """Scan a batch of files concurrently."""
        issues = []
        
        with ThreadPoolExecutor(max_workers=self.resource_manager.max_threads) as executor:
            # Submit all file scans
            future_to_file = {
                executor.submit(self._scan_single_file, file_path): file_path
                for file_path in files
            }
            
            # Collect results
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    file_issues = future.result()
                    issues.extend(file_issues)
                except Exception as e:
                    logger.error(f"Error scanning {file_path}: {e}")
                    issues.append(DetectedIssue(
                        issue_type=IssueType.RUNTIME_ERROR,
                        severity=IssueSeverity.HIGH,
                        file_path=file_path,
                        message=f"Failed to scan file: {str(e)}",
                        auto_fixable=False
                    ))
        
        return issues
    
    def _scan_single_file(self, file_path: Path) -> List[DetectedIssue]:
        """Scan a single file for issues."""
        issues = []
        
        try:
            # Read file content
            content = self.file_manager.read_file(file_path)
            
            # Run all detectors
            for detector in self.detectors:
                try:
                    detector_issues = detector(file_path, content)
                    issues.extend(detector_issues)
                except Exception as e:
                    logger.warning(f"Detector {detector.__name__} failed on {file_path}: {e}")
        
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            issues.append(DetectedIssue(
                issue_type=IssueType.RUNTIME_ERROR,
                severity=IssueSeverity.HIGH,
                file_path=file_path,
                message=f"Cannot read file: {str(e)}",
                auto_fixable=False
            ))
        
        return issues
    
    def _detect_syntax_errors(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect syntax errors in code files."""
        issues = []
        
        if file_path.suffix == '.py':
            try:
                ast.parse(content)
            except SyntaxError as e:
                issues.append(DetectedIssue(
                    issue_type=IssueType.SYNTAX_ERROR,
                    severity=IssueSeverity.CRITICAL,
                    file_path=file_path,
                    line_number=e.lineno,
                    column_number=e.offset,
                    message=f"Syntax error: {e.msg}",
                    auto_fixable=False
                ))
        
        return issues
    
    def _detect_missing_imports(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect missing import statements."""
        issues = []
        
        if file_path.suffix == '.py':
            # Find undefined names that might be missing imports
            try:
                tree = ast.parse(content)
                
                # Collect defined names
                defined_names = set()
                imported_names = set()
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        defined_names.add(node.name)
                    elif isinstance(node, ast.ClassDef):
                        defined_names.add(node.name)
                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            imported_names.add(alias.name)
                    elif isinstance(node, ast.ImportFrom):
                        for alias in node.names:
                            imported_names.add(alias.name)
                
                # Check for common missing imports
                common_imports = {
                    'os': ['os'],
                    'sys': ['sys'],
                    'json': ['json'],
                    'Path': ['pathlib'],
                    'datetime': ['datetime'],
                    'asyncio': ['asyncio'],
                    'logging': ['logging']
                }
                
                for name, modules in common_imports.items():
                    if name in content and name not in imported_names and name not in defined_names:
                        issues.append(DetectedIssue(
                            issue_type=IssueType.MISSING_IMPORT,
                            severity=IssueSeverity.HIGH,
                            file_path=file_path,
                            message=f"Possible missing import: {name}",
                            suggestion=f"Add: from {modules[0]} import {name}",
                            auto_fixable=True,
                            context={'import_statement': f"from {modules[0]} import {name}"}
                        ))
                        
            except SyntaxError:
                pass  # Already handled by syntax error detector
        
        return issues
    
    def _detect_missing_functions(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect missing or incomplete functions."""
        issues = []
        
        # Look for TODO, FIXME, or placeholder comments
        todo_patterns = [
            r'#\s*TODO:?\s*(.+)',
            r'#\s*FIXME:?\s*(.+)',
            r'#\s*HACK:?\s*(.+)',
            r'pass\s*#.*implement',
            r'raise\s+NotImplementedError',
            r'def\s+\w+\([^)]*\):\s*pass\s*$'
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern in todo_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append(DetectedIssue(
                        issue_type=IssueType.MISSING_FUNCTION,
                        severity=IssueSeverity.MEDIUM,
                        file_path=file_path,
                        line_number=i,
                        message=f"Incomplete implementation: {line.strip()}",
                        auto_fixable=True,
                        context={'line_content': line.strip()}
                    ))
        
        return issues
    
    def _detect_broken_references(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect broken file references and imports."""
        issues = []
        
        # Check for file references
        file_patterns = [
            r'open\s*\(\s*["\']([^"\']+)["\']',
            r'Path\s*\(\s*["\']([^"\']+)["\']',
            r'import\s+(\w+)',
            r'from\s+(\w+)\s+import'
        ]
        
        for pattern in file_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                ref = match.group(1)
                
                # Check if it's a relative file path
                if '/' in ref or '\\' in ref or ref.endswith(('.py', '.json', '.yaml', '.yml')):
                    ref_path = file_path.parent / ref
                    if not ref_path.exists():
                        issues.append(DetectedIssue(
                            issue_type=IssueType.BROKEN_REFERENCE,
                            severity=IssueSeverity.HIGH,
                            file_path=file_path,
                            message=f"Broken file reference: {ref}",
                            auto_fixable=False,
                            context={'reference': ref}
                        ))
        
        return issues
    
    def _detect_dependency_conflicts(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect dependency conflicts."""
        issues = []
        
        # Check requirements files
        if file_path.name in ('requirements.txt', 'pyproject.toml', 'package.json'):
            # This would need more sophisticated parsing
            # For now, just flag files that might have conflicts
            if 'conflict' in content.lower() or 'incompatible' in content.lower():
                issues.append(DetectedIssue(
                    issue_type=IssueType.DEPENDENCY_CONFLICT,
                    severity=IssueSeverity.HIGH,
                    file_path=file_path,
                    message="Potential dependency conflict detected",
                    auto_fixable=False
                ))
        
        return issues
    
    def _detect_security_issues(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect potential security issues."""
        issues = []
        
        security_patterns = [
            (r'password\s*=\s*["\'][^"\']+["\']', "Hardcoded password"),
            (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key"),
            (r'secret\s*=\s*["\'][^"\']+["\']', "Hardcoded secret"),
            (r'eval\s*\(', "Use of eval() function"),
            (r'exec\s*\(', "Use of exec() function"),
            (r'shell=True', "Shell injection risk"),
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in security_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    issues.append(DetectedIssue(
                        issue_type=IssueType.SECURITY_ISSUE,
                        severity=IssueSeverity.HIGH,
                        file_path=file_path,
                        line_number=i,
                        message=message,
                        auto_fixable=False,
                        context={'line_content': line.strip()}
                    ))
        
        return issues
    
    def _detect_performance_issues(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect potential performance issues."""
        issues = []
        
        performance_patterns = [
            (r'for\s+\w+\s+in\s+range\s*\(\s*len\s*\(', "Use enumerate() instead of range(len())"),
            (r'\+\s*=.*\[\]', "Inefficient list concatenation"),
            (r'\.append\s*\(.*\)\s*$', "Consider list comprehension"),
        ]
        
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, message in performance_patterns:
                if re.search(pattern, line):
                    issues.append(DetectedIssue(
                        issue_type=IssueType.PERFORMANCE_ISSUE,
                        severity=IssueSeverity.LOW,
                        file_path=file_path,
                        line_number=i,
                        message=message,
                        auto_fixable=True,
                        context={'line_content': line.strip()}
                    ))
        
        return issues
    
    def _detect_code_smells(self, file_path: Path, content: str) -> List[DetectedIssue]:
        """Detect code smells and style issues."""
        issues = []
        
        lines = content.split('\n')
        
        # Check for long lines
        for i, line in enumerate(lines, 1):
            if len(line) > 120:
                issues.append(DetectedIssue(
                    issue_type=IssueType.CODE_SMELL,
                    severity=IssueSeverity.LOW,
                    file_path=file_path,
                    line_number=i,
                    message=f"Line too long ({len(line)} characters)",
                    auto_fixable=True,
                    context={'line_length': len(line)}
                ))
        
        # Check for too many blank lines
        blank_count = 0
        for i, line in enumerate(lines, 1):
            if not line.strip():
                blank_count += 1
                if blank_count > 3:
                    issues.append(DetectedIssue(
                        issue_type=IssueType.CODE_SMELL,
                        severity=IssueSeverity.LOW,
                        file_path=file_path,
                        line_number=i,
                        message="Too many consecutive blank lines",
                        auto_fixable=True
                    ))
            else:
                blank_count = 0
        
        return issues

class AutoFixer:
    """Autonomous system for fixing detected issues."""
    
    def __init__(self, project_root: Path, llm_client: Optional[OllamaClient] = None):
        self.project_root = Path(project_root).resolve()
        self.file_manager = FileManager(project_root)
        self.llm_client = llm_client
        self.fixes_applied = 0
        self.backup_dir = self.project_root / ".ai_builder_backups"
        self.backup_dir.mkdir(exist_ok=True)
    
    async def fix_issues(self, issues: List[DetectedIssue]) -> Dict[str, str]:
        """Attempt to automatically fix detected issues."""
        results = {}
        fixable_issues = [issue for issue in issues if issue.auto_fixable]
        
        if not fixable_issues:
            return {"message": "No auto-fixable issues found"}
        
        console.print(f"[yellow]Attempting to fix {len(fixable_issues)} issues...[/yellow]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            fix_task = progress.add_task(
                f"Fixing issues...", 
                total=len(fixable_issues)
            )
            
            for i, issue in enumerate(fixable_issues):
                try:
                    result = await self._fix_single_issue(issue)
                    if result:
                        self.fixes_applied += 1
                        results[f"{issue.file_path}:{issue.line_number}"] = f"✅ {result}"
                    else:
                        results[f"{issue.file_path}:{issue.line_number}"] = "⚠️ Could not fix automatically"
                except Exception as e:
                    results[f"{issue.file_path}:{issue.line_number}"] = f"❌ Error: {str(e)}"
                
                progress.update(fix_task, completed=i + 1)
        
        return results
    
    async def _fix_single_issue(self, issue: DetectedIssue) -> Optional[str]:
        """Fix a single issue."""
        # Create backup first
        backup_path = self._create_backup(issue.file_path)
        
        try:
            if issue.issue_type == IssueType.MISSING_IMPORT:
                return await self._fix_missing_import(issue)
            elif issue.issue_type == IssueType.MISSING_FUNCTION:
                return await self._fix_missing_function(issue)
            elif issue.issue_type == IssueType.PERFORMANCE_ISSUE:
                return await self._fix_performance_issue(issue)
            elif issue.issue_type == IssueType.CODE_SMELL:
                return await self._fix_code_smell(issue)
            else:
                return None
        except Exception as e:
            # Restore backup on error
            if backup_path.exists():
                shutil.copy2(backup_path, issue.file_path)
            raise e
    
    def _create_backup(self, file_path: Path) -> Path:
        """Create a backup of the file before modification."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{file_path.name}.{timestamp}.bak"
        backup_path = self.backup_dir / backup_name
        
        shutil.copy2(file_path, backup_path)
        return backup_path
    
    async def _fix_missing_import(self, issue: DetectedIssue) -> str:
        """Fix missing import statements."""
        content = self.file_manager.read_file(issue.file_path)
        lines = content.split('\n')
        
        import_statement = issue.context.get('import_statement', '')
        if not import_statement:
            return None
        
        # Find the right place to insert the import
        insert_line = 0
        for i, line in enumerate(lines):
            if line.startswith('import ') or line.startswith('from '):
                insert_line = i + 1
            elif line.strip() and not line.startswith('#'):
                break
        
        # Insert the import
        lines.insert(insert_line, import_statement)
        
        # Write back to file
        new_content = '\n'.join(lines)
        self.file_manager.write_file(issue.file_path, new_content)
        
        return f"Added import: {import_statement}"
    
    async def _fix_missing_function(self, issue: DetectedIssue) -> str:
        """Fix missing or incomplete functions using AI."""
        if not self.llm_client:
            return None
        
        content = self.file_manager.read_file(issue.file_path)
        lines = content.split('\n')
        
        # Get context around the issue
        start_line = max(0, issue.line_number - 5)
        end_line = min(len(lines), issue.line_number + 5)
        context_lines = lines[start_line:end_line]
        context = '\n'.join(context_lines)
        
        # Generate implementation using AI
        messages = [
            Message(MessageRole.SYSTEM, 
                   "You are a code completion assistant. Complete the missing implementation based on the context."),
            Message(MessageRole.USER, 
                   f"Complete this code:\n\n{context}\n\nProvide only the implementation code, no explanations.")
        ]
        
        try:
            implementation = await self.llm_client.generate(messages, temperature=0.3)
            
            # Replace the placeholder line
            if issue.line_number and issue.line_number <= len(lines):
                lines[issue.line_number - 1] = implementation.strip()
                
                new_content = '\n'.join(lines)
                self.file_manager.write_file(issue.file_path, new_content)
                
                return f"Generated implementation for line {issue.line_number}"
        except Exception as e:
            logger.error(f"AI implementation failed: {e}")
            return None
    
    async def _fix_performance_issue(self, issue: DetectedIssue) -> str:
        """Fix performance issues."""
        content = self.file_manager.read_file(issue.file_path)
        lines = content.split('\n')
        
        if issue.line_number and issue.line_number <= len(lines):
            line = lines[issue.line_number - 1]
            
            # Apply specific performance fixes
            if "range(len(" in line:
                # Replace range(len()) with enumerate()
                new_line = re.sub(
                    r'for\s+(\w+)\s+in\s+range\s*\(\s*len\s*\((\w+)\)\s*\):',
                    r'for \1, item in enumerate(\2):',
                    line
                )
                lines[issue.line_number - 1] = new_line
                
                new_content = '\n'.join(lines)
                self.file_manager.write_file(issue.file_path, new_content)
                
                return "Replaced range(len()) with enumerate()"
        
        return None
    
    async def _fix_code_smell(self, issue: DetectedIssue) -> str:
        """Fix code smell issues."""
        content = self.file_manager.read_file(issue.file_path)
        lines = content.split('\n')
        
        if "Line too long" in issue.message and issue.line_number:
            # Simple line breaking (basic implementation)
            line = lines[issue.line_number - 1]
            if len(line) > 120:
                # Try to break at logical points
                if ',' in line:
                    parts = line.split(',')
                    if len(parts) > 1:
                        indent = len(line) - len(line.lstrip())
                        new_lines = []
                        current_line = parts[0] + ','
                        
                        for part in parts[1:]:
                            if len(current_line + part) > 120:
                                new_lines.append(current_line)
                                current_line = ' ' * (indent + 4) + part.strip()
                            else:
                                current_line += part
                        
                        new_lines.append(current_line)
                        
                        # Replace the long line with broken lines
                        lines[issue.line_number - 1:issue.line_number] = new_lines
                        
                        new_content = '\n'.join(lines)
                        self.file_manager.write_file(issue.file_path, new_content)
                        
                        return f"Broke long line into {len(new_lines)} lines"
        
        elif "Too many consecutive blank lines" in issue.message:
            # Remove excessive blank lines
            new_lines = []
            blank_count = 0
            
            for line in lines:
                if not line.strip():
                    blank_count += 1
                    if blank_count <= 2:  # Keep max 2 blank lines
                        new_lines.append(line)
                else:
                    blank_count = 0
                    new_lines.append(line)
            
            new_content = '\n'.join(new_lines)
            self.file_manager.write_file(issue.file_path, new_content)
            
            return "Removed excessive blank lines"
        
        return None

class DiagnosticReporter:
    """Generates comprehensive diagnostic reports."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root).resolve()
        self.reports_dir = self.project_root / ".ai_builder_reports"
        self.reports_dir.mkdir(exist_ok=True)
    
    def generate_report(self, 
                       scan_result: ScanResult,
                       fix_results: Optional[Dict[str, str]] = None) -> Path:
        """Generate a comprehensive diagnostic report."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = self.reports_dir / f"diagnostic_report_{timestamp}.md"
        
        # Generate report content
        report_content = self._generate_markdown_report(scan_result, fix_results)
        
        # Write report
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        # Also generate JSON report for programmatic access
        json_path = self.reports_dir / f"diagnostic_report_{timestamp}.json"
        json_data = self._generate_json_report(scan_result, fix_results)
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, default=str)
        
        return report_path
    
    def _generate_markdown_report(self, 
                                 scan_result: ScanResult,
                                 fix_results: Optional[Dict[str, str]] = None) -> str:
        """Generate markdown report content."""
        content = f"""# AI Builder Diagnostic Report

## Scan Summary
- **Scan ID**: {scan_result.scan_id}
- **Timestamp**: {scan_result.timestamp}
- **Mode**: {scan_result.scan_mode.value}
- **Files Scanned**: {scan_result.scanned_files}/{scan_result.total_files}
- **Health Score**: {scan_result.health_score:.1f}/100

## Performance Metrics
- **Scan Duration**: {scan_result.performance_metrics.get('scan_duration', 0):.2f} seconds
- **Files per Second**: {scan_result.performance_metrics.get('files_per_second', 0):.2f}
- **Peak Memory Usage**: {scan_result.performance_metrics.get('memory_peak_mb', 0)} MB

## Issues Summary
- **Critical**: {len(scan_result.critical_issues)}
- **High**: {len(scan_result.high_issues)}
- **Medium**: {len([i for i in scan_result.issues if i.severity == IssueSeverity.MEDIUM])}
- **Low**: {len([i for i in scan_result.issues if i.severity == IssueSeverity.LOW])}
- **Info**: {len([i for i in scan_result.issues if i.severity == IssueSeverity.INFO])}

## Detailed Issues

"""
        
        # Group issues by severity
        for severity in [IssueSeverity.CRITICAL, IssueSeverity.HIGH, IssueSeverity.MEDIUM, IssueSeverity.LOW]:
            severity_issues = [i for i in scan_result.issues if i.severity == severity]
            if severity_issues:
                content += f"### {severity.value.title()} Issues ({len(severity_issues)})\n\n"
                
                for issue in severity_issues:
                    content += f"#### {issue.file_path.name}\n"
                    content += f"- **Type**: {issue.issue_type.value}\n"
                    content += f"- **Location**: Line {issue.line_number or 'N/A'}\n"
                    content += f"- **Message**: {issue.message}\n"
                    if issue.suggestion:
                        content += f"- **Suggestion**: {issue.suggestion}\n"
                    content += f"- **Auto-fixable**: {'Yes' if issue.auto_fixable else 'No'}\n\n"
        
        # Add fix results if available
        if fix_results:
            content += "## Auto-Fix Results\n\n"
            for location, result in fix_results.items():
                content += f"- **{location}**: {result}\n"
        
        content += f"""
## Recommendations

### Immediate Actions Required
{self._generate_recommendations(scan_result)}

### Next Steps
1. Review and address critical issues first
2. Run the scan again after fixes to verify improvements
3. Consider implementing automated testing to prevent regressions
4. Set up regular health checks using AI Builder

---
*Report generated by AI Builder v1.0*
"""
        
        return content
    
    def _generate_json_report(self, 
                             scan_result: ScanResult,
                             fix_results: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Generate JSON report data."""
        return {
            "scan_summary": {
                "scan_id": scan_result.scan_id,
                "timestamp": scan_result.timestamp.isoformat(),
                "mode": scan_result.scan_mode.value,
                "files_scanned": scan_result.scanned_files,
                "total_files": scan_result.total_files,
                "health_score": scan_result.health_score
            },
            "performance_metrics": scan_result.performance_metrics,
            "issues": [
                {
                    "type": issue.issue_type.value,
                    "severity": issue.severity.value,
                    "file_path": str(issue.file_path),
                    "line_number": issue.line_number,
                    "column_number": issue.column_number,
                    "message": issue.message,
                    "suggestion": issue.suggestion,
                    "auto_fixable": issue.auto_fixable,
                    "context": issue.context
                }
                for issue in scan_result.issues
            ],
            "fix_results": fix_results or {},
            "recommendations": self._generate_recommendations(scan_result)
        }
    
    def _generate_recommendations(self, scan_result: ScanResult) -> str:
        """Generate recommendations based on scan results."""
        recommendations = []
        
        if scan_result.critical_issues:
            recommendations.append(f"🚨 Address {len(scan_result.critical_issues)} critical issues immediately")
        
        if scan_result.health_score < 70:
            recommendations.append("📊 Project health is below acceptable threshold (70)")
        
        if len(scan_result.issues) > 50:
            recommendations.append("🔧 Consider running auto-fix to address simple issues")
        
        security_issues = [i for i in scan_result.issues if i.issue_type == IssueType.SECURITY_ISSUE]
        if security_issues:
            recommendations.append(f"🔒 Review {len(security_issues)} security issues")
        
        if not recommendations:
            recommendations.append("✅ Project is in good health!")
        
        return "\n".join(f"- {rec}" for rec in recommendations)

class AIBuilder:
    """Main AI Builder class that orchestrates all components."""
    
    def __init__(self, project_root: Path, mode: ScanMode = ScanMode.NORMAL):
        self.project_root = Path(project_root).resolve()
        self.mode = mode
        
        # Initialize components
        self.scanner = DeepScanner(project_root, mode)
        self.fixer = AutoFixer(project_root)
        self.reporter = DiagnosticReporter(project_root)
        
        # Initialize LLM client if available
        try:
            self.llm_client = OllamaClient()
            self.fixer.llm_client = self.llm_client
        except Exception as e:
            logger.warning(f"LLM client not available: {e}")
            self.llm_client = None
    
    async def run_full_analysis(self, 
                               auto_fix: bool = False,
                               incremental: bool = False) -> Tuple[ScanResult, Optional[Dict[str, str]], Path]:
        """Run complete analysis with optional auto-fix."""
        console.print(Panel.fit(
            "[bold blue]AI Builder - Autonomous Project Enhancement[/bold blue]\n"
            f"Mode: {self.mode.value} | Auto-fix: {auto_fix} | Incremental: {incremental}",
            border_style="blue"
        ))
        
        # Step 1: Deep scan
        scan_result = await self.scanner.scan_project(incremental=incremental)
        
        # Step 2: Auto-fix if requested
        fix_results = None
        if auto_fix and scan_result.issues:
            fix_results = await self.fixer.fix_issues(scan_result.issues)
        
        # Step 3: Generate report
        report_path = self.reporter.generate_report(scan_result, fix_results)
        
        # Step 4: Display summary
        self._display_summary(scan_result, fix_results, report_path)
        
        return scan_result, fix_results, report_path
    
    def _display_summary(self, 
                        scan_result: ScanResult,
                        fix_results: Optional[Dict[str, str]],
                        report_path: Path):
        """Display analysis summary."""
        # Create summary table
        table = Table(title="Analysis Summary", show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="dim", width=20)
        table.add_column("Value", justify="right")
        
        table.add_row("Files Scanned", f"{scan_result.scanned_files}/{scan_result.total_files}")
        table.add_row("Health Score", f"{scan_result.health_score:.1f}/100")
        table.add_row("Critical Issues", str(len(scan_result.critical_issues)))
        table.add_row("High Issues", str(len(scan_result.high_issues)))
        table.add_row("Total Issues", str(len(scan_result.issues)))
        
        if fix_results:
            fixes_applied = len([r for r in fix_results.values() if "✅" in r])
            table.add_row("Fixes Applied", str(fixes_applied))
        
        table.add_row("Report Location", str(report_path.name))
        
        console.print(table)
        
        # Health status
        if scan_result.health_score >= 90:
            status = "[bold green]Excellent[/bold green] 🎉"
        elif scan_result.health_score >= 70:
            status = "[bold yellow]Good[/bold yellow] 👍"
        elif scan_result.health_score >= 50:
            status = "[bold orange]Needs Attention[/bold orange] ⚠️"
        else:
            status = "[bold red]Critical[/bold red] 🚨"
        
        console.print(f"\n[bold]Project Health:[/bold] {status}")
        console.print(f"[dim]Full report saved to: {report_path}[/dim]")

# CLI Interface
app = typer.Typer(name="ai-builder", help="AI Builder - Autonomous Project Enhancement Tool")

@app.command()
async def scan(
    path: str = typer.Argument(".", help="Project path to scan"),
    mode: ScanMode = typer.Option(ScanMode.NORMAL, help="Scan mode"),
    fix: bool = typer.Option(False, "--fix", "-f", help="Auto-fix issues"),
    incremental: bool = typer.Option(False, "--incremental", "-i", help="Incremental scan"),
    threads: Optional[int] = typer.Option(None, "--threads", "-t", help="Number of threads"),
    max_mem: Optional[int] = typer.Option(None, "--max-mem", help="Max memory in MB"),
    report: bool = typer.Option(True, "--report/--no-report", help="Generate report"),
):
    """Run deep system scan with optional auto-fix."""
    project_path = Path(path).resolve()
    
    if not project_path.exists():
        console.print(f"[red]Error: Path {project_path} does not exist[/red]")
        raise typer.Exit(1)
    
    # Initialize AI Builder
    builder = AIBuilder(project_path, mode)
    
    # Override resource settings if provided
    if threads:
        builder.scanner.resource_manager.max_threads = threads
    if max_mem:
        builder.scanner.resource_manager.max_memory_mb = max_mem
    
    try:
        # Run analysis
        scan_result, fix_results, report_path = await builder.run_full_analysis(
            auto_fix=fix,
            incremental=incremental
        )
        
        # Exit with appropriate code
        if scan_result.critical_issues:
            raise typer.Exit(2)  # Critical issues found
        elif scan_result.health_score < 70:
            raise typer.Exit(1)  # Health below threshold
        else:
            raise typer.Exit(0)  # All good
            
    except Exception as e:
        console.print(f"[red]Error during analysis: {e}[/red]")
        logger.exception("Analysis failed")
        raise typer.Exit(1)

@app.command()
async def fix(
    path: str = typer.Argument(".", help="Project path"),
    mode: ScanMode = typer.Option(ScanMode.NORMAL, help="Processing mode"),
):
    """Fix issues in the project."""
    project_path = Path(path).resolve()
    
    builder = AIBuilder(project_path, mode)
    
    # First scan to find issues
    console.print("[blue]Scanning for issues...[/blue]")
    scan_result = await builder.scanner.scan_project()
    
    if not scan_result.issues:
        console.print("[green]No issues found to fix![/green]")
        return
    
    # Apply fixes
    fix_results = await builder.fixer.fix_issues(scan_result.issues)
    
    # Generate report
    report_path = builder.reporter.generate_report(scan_result, fix_results)
    
    console.print(f"[green]Fix completed. Report saved to: {report_path}[/green]")

@app.command()
def report(
    path: str = typer.Argument(".", help="Project path"),
    format: str = typer.Option("markdown", help="Report format (markdown/json)"),
):
    """Generate diagnostic report from last scan."""
    project_path = Path(path).resolve()
    reports_dir = project_path / ".ai_builder_reports"
    
    if not reports_dir.exists():
        console.print("[red]No reports found. Run a scan first.[/red]")
        raise typer.Exit(1)
    
    # Find latest report
    report_files = list(reports_dir.glob(f"diagnostic_report_*.{format[:2]}*"))
    if not report_files:
        console.print(f"[red]No {format} reports found.[/red]")
        raise typer.Exit(1)
    
    latest_report = max(report_files, key=lambda p: p.stat().st_mtime)
    
    # Display report
    with open(latest_report, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if format == "json":
        data = json.loads(content)
        console.print_json(data=data)
    else:
        console.print(content)

if __name__ == "__main__":
    app()