"""
AI Builder Configuration
========================

Configuration management for the AI Builder module.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

class LogLevel(str, Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

@dataclass
class ResourceConfig:
    """Resource management configuration."""
    max_threads: Optional[int] = None
    max_memory_mb: Optional[int] = None
    cpu_threshold: float = 70.0
    enable_throttling: bool = True
    low_resource_mode: bool = False

@dataclass
class ScanConfig:
    """Scanning configuration."""
    max_depth: int = 10
    max_file_size_mb: int = 10
    include_hidden_files: bool = False
    ignore_patterns: list = field(default_factory=lambda: [
        '.git', '__pycache__', 'node_modules', '.venv', 'venv', 
        'build', 'dist', '.pytest_cache', '.mypy_cache', '.tox'
    ])
    code_extensions: list = field(default_factory=lambda: [
        '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.c', '.cpp', 
        '.h', '.hpp', '.cs', '.go', '.rs', '.rb', '.php'
    ])
    config_extensions: list = field(default_factory=lambda: [
        '.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.env'
    ])

@dataclass
class FixerConfig:
    """Auto-fixer configuration."""
    create_backups: bool = True
    backup_retention_days: int = 7
    max_fixes_per_run: int = 100
    enable_ai_fixes: bool = True
    ai_temperature: float = 0.3
    ai_max_tokens: int = 500

@dataclass
class ReportConfig:
    """Reporting configuration."""
    output_format: str = "markdown"  # markdown, json, html
    include_performance_metrics: bool = True
    include_fix_suggestions: bool = True
    retention_days: int = 30
    compress_old_reports: bool = True

@dataclass
class AIBuilderConfig:
    """Main AI Builder configuration."""
    # General settings
    project_root: Path = field(default_factory=lambda: Path.cwd())
    log_level: LogLevel = LogLevel.INFO
    log_file: Optional[Path] = None
    
    # Component configurations
    resources: ResourceConfig = field(default_factory=ResourceConfig)
    scanning: ScanConfig = field(default_factory=ScanConfig)
    fixing: FixerConfig = field(default_factory=FixerConfig)
    reporting: ReportConfig = field(default_factory=ReportConfig)
    
    # LLM settings
    llm_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.1:8b"
    llm_timeout: int = 300
    
    # Performance settings
    batch_size: int = 20
    progress_update_interval: float = 0.5
    
    @classmethod
    def from_env(cls) -> 'AIBuilderConfig':
        """Create configuration from environment variables."""
        config = cls()
        
        # General settings
        if project_root := os.getenv('AI_BUILDER_PROJECT_ROOT'):
            config.project_root = Path(project_root)
        
        if log_level := os.getenv('AI_BUILDER_LOG_LEVEL'):
            try:
                config.log_level = LogLevel(log_level.upper())
            except ValueError:
                pass
        
        if log_file := os.getenv('AI_BUILDER_LOG_FILE'):
            config.log_file = Path(log_file)
        
        # Resource settings
        if max_threads := os.getenv('AI_BUILDER_MAX_THREADS'):
            try:
                config.resources.max_threads = int(max_threads)
            except ValueError:
                pass
        
        if max_memory := os.getenv('AI_BUILDER_MAX_MEMORY_MB'):
            try:
                config.resources.max_memory_mb = int(max_memory)
            except ValueError:
                pass
        
        if cpu_threshold := os.getenv('AI_BUILDER_CPU_THRESHOLD'):
            try:
                config.resources.cpu_threshold = float(cpu_threshold)
            except ValueError:
                pass
        
        if throttling := os.getenv('AI_BUILDER_ENABLE_THROTTLING'):
            config.resources.enable_throttling = throttling.lower() in ('true', '1', 'yes')
        
        if low_resource := os.getenv('AI_BUILDER_LOW_RESOURCE_MODE'):
            config.resources.low_resource_mode = low_resource.lower() in ('true', '1', 'yes')
        
        # Scan settings
        if max_depth := os.getenv('AI_BUILDER_MAX_DEPTH'):
            try:
                config.scanning.max_depth = int(max_depth)
            except ValueError:
                pass
        
        if max_file_size := os.getenv('AI_BUILDER_MAX_FILE_SIZE_MB'):
            try:
                config.scanning.max_file_size_mb = int(max_file_size)
            except ValueError:
                pass
        
        if include_hidden := os.getenv('AI_BUILDER_INCLUDE_HIDDEN'):
            config.scanning.include_hidden_files = include_hidden.lower() in ('true', '1', 'yes')
        
        # Fixer settings
        if create_backups := os.getenv('AI_BUILDER_CREATE_BACKUPS'):
            config.fixing.create_backups = create_backups.lower() in ('true', '1', 'yes')
        
        if backup_retention := os.getenv('AI_BUILDER_BACKUP_RETENTION_DAYS'):
            try:
                config.fixing.backup_retention_days = int(backup_retention)
            except ValueError:
                pass
        
        if max_fixes := os.getenv('AI_BUILDER_MAX_FIXES_PER_RUN'):
            try:
                config.fixing.max_fixes_per_run = int(max_fixes)
            except ValueError:
                pass
        
        if enable_ai_fixes := os.getenv('AI_BUILDER_ENABLE_AI_FIXES'):
            config.fixing.enable_ai_fixes = enable_ai_fixes.lower() in ('true', '1', 'yes')
        
        # LLM settings
        if llm_url := os.getenv('AI_BUILDER_LLM_BASE_URL'):
            config.llm_base_url = llm_url
        
        if llm_model := os.getenv('AI_BUILDER_LLM_MODEL'):
            config.llm_model = llm_model
        
        if llm_timeout := os.getenv('AI_BUILDER_LLM_TIMEOUT'):
            try:
                config.llm_timeout = int(llm_timeout)
            except ValueError:
                pass
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            'project_root': str(self.project_root),
            'log_level': self.log_level.value,
            'log_file': str(self.log_file) if self.log_file else None,
            'resources': {
                'max_threads': self.resources.max_threads,
                'max_memory_mb': self.resources.max_memory_mb,
                'cpu_threshold': self.resources.cpu_threshold,
                'enable_throttling': self.resources.enable_throttling,
                'low_resource_mode': self.resources.low_resource_mode,
            },
            'scanning': {
                'max_depth': self.scanning.max_depth,
                'max_file_size_mb': self.scanning.max_file_size_mb,
                'include_hidden_files': self.scanning.include_hidden_files,
                'ignore_patterns': self.scanning.ignore_patterns,
                'code_extensions': self.scanning.code_extensions,
                'config_extensions': self.scanning.config_extensions,
            },
            'fixing': {
                'create_backups': self.fixing.create_backups,
                'backup_retention_days': self.fixing.backup_retention_days,
                'max_fixes_per_run': self.fixing.max_fixes_per_run,
                'enable_ai_fixes': self.fixing.enable_ai_fixes,
                'ai_temperature': self.fixing.ai_temperature,
                'ai_max_tokens': self.fixing.ai_max_tokens,
            },
            'reporting': {
                'output_format': self.reporting.output_format,
                'include_performance_metrics': self.reporting.include_performance_metrics,
                'include_fix_suggestions': self.reporting.include_fix_suggestions,
                'retention_days': self.reporting.retention_days,
                'compress_old_reports': self.reporting.compress_old_reports,
            },
            'llm_base_url': self.llm_base_url,
            'llm_model': self.llm_model,
            'llm_timeout': self.llm_timeout,
            'batch_size': self.batch_size,
            'progress_update_interval': self.progress_update_interval,
        }
    
    def save_to_file(self, path: Path):
        """Save configuration to file."""
        import json
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_from_file(cls, path: Path) -> 'AIBuilderConfig':
        """Load configuration from file."""
        import json
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        config = cls()
        
        # Update configuration from loaded data
        if 'project_root' in data:
            config.project_root = Path(data['project_root'])
        
        if 'log_level' in data:
            try:
                config.log_level = LogLevel(data['log_level'])
            except ValueError:
                pass
        
        if 'log_file' in data and data['log_file']:
            config.log_file = Path(data['log_file'])
        
        # Update nested configurations
        if 'resources' in data:
            res_data = data['resources']
            config.resources.max_threads = res_data.get('max_threads')
            config.resources.max_memory_mb = res_data.get('max_memory_mb')
            config.resources.cpu_threshold = res_data.get('cpu_threshold', 70.0)
            config.resources.enable_throttling = res_data.get('enable_throttling', True)
            config.resources.low_resource_mode = res_data.get('low_resource_mode', False)
        
        if 'scanning' in data:
            scan_data = data['scanning']
            config.scanning.max_depth = scan_data.get('max_depth', 10)
            config.scanning.max_file_size_mb = scan_data.get('max_file_size_mb', 10)
            config.scanning.include_hidden_files = scan_data.get('include_hidden_files', False)
            if 'ignore_patterns' in scan_data:
                config.scanning.ignore_patterns = scan_data['ignore_patterns']
            if 'code_extensions' in scan_data:
                config.scanning.code_extensions = scan_data['code_extensions']
            if 'config_extensions' in scan_data:
                config.scanning.config_extensions = scan_data['config_extensions']
        
        if 'fixing' in data:
            fix_data = data['fixing']
            config.fixing.create_backups = fix_data.get('create_backups', True)
            config.fixing.backup_retention_days = fix_data.get('backup_retention_days', 7)
            config.fixing.max_fixes_per_run = fix_data.get('max_fixes_per_run', 100)
            config.fixing.enable_ai_fixes = fix_data.get('enable_ai_fixes', True)
            config.fixing.ai_temperature = fix_data.get('ai_temperature', 0.3)
            config.fixing.ai_max_tokens = fix_data.get('ai_max_tokens', 500)
        
        if 'reporting' in data:
            rep_data = data['reporting']
            config.reporting.output_format = rep_data.get('output_format', 'markdown')
            config.reporting.include_performance_metrics = rep_data.get('include_performance_metrics', True)
            config.reporting.include_fix_suggestions = rep_data.get('include_fix_suggestions', True)
            config.reporting.retention_days = rep_data.get('retention_days', 30)
            config.reporting.compress_old_reports = rep_data.get('compress_old_reports', True)
        
        # Update other settings
        config.llm_base_url = data.get('llm_base_url', 'http://localhost:11434')
        config.llm_model = data.get('llm_model', 'llama3.1:8b')
        config.llm_timeout = data.get('llm_timeout', 300)
        config.batch_size = data.get('batch_size', 20)
        config.progress_update_interval = data.get('progress_update_interval', 0.5)
        
        return config

# Global configuration instance
_config: Optional[AIBuilderConfig] = None

def get_config() -> AIBuilderConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = AIBuilderConfig.from_env()
    return _config

def set_config(config: AIBuilderConfig):
    """Set the global configuration instance."""
    global _config
    _config = config

def load_config_file(path: Path) -> AIBuilderConfig:
    """Load configuration from file and set as global."""
    config = AIBuilderConfig.load_from_file(path)
    set_config(config)
    return config