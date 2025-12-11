"""
Utility functions for Voice Git Assistant
"""

import logging
import sys
from pathlib import Path
from typing import Optional, Any

try:
    from .config import CONFIG, get_log_file_path
except ImportError:
    # Fallback for direct execution
    from config import CONFIG, get_log_file_path

def setup_logging():
    """Setup logging configuration"""
    if not CONFIG['enable_logging']:
        return

    log_level = getattr(logging, CONFIG['log_level'].upper(), logging.INFO)
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # Create logger
    logger = logging.getLogger('voice_git_assistant')
    logger.setLevel(log_level)

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler (if log file is specified)
    if CONFIG['log_file']:
        try:
            file_handler = logging.FileHandler(get_log_file_path())
            file_handler.setLevel(log_level)
            file_formatter = logging.Formatter(log_format)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except (OSError, IOError) as e:
            print(f"Warning: Could not create log file: {e}")

    return logger

def get_logger(name: str = 'voice_git_assistant'):
    """Get a logger instance"""
    return logging.getLogger(name)

def format_success_message(message: str) -> str:
    """Format a success message"""
    return f"✅ {message}"

def format_error_message(message: str) -> str:
    """Format an error message"""
    return f"❌ {message}"

def format_info_message(message: str) -> str:
    """Format an info message"""
    return f"ℹ️  {message}"

def format_warning_message(message: str) -> str:
    """Format a warning message"""
    return f"⚠️  {message}"

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def is_git_repository(path: Optional[Path] = None) -> bool:
    """Check if the given path is a Git repository"""
    if path is None:
        path = Path.cwd()

    git_dir = path / '.git'
    return git_dir.exists() and git_dir.is_dir()

def get_current_branch() -> Optional[str]:
    """Get the current Git branch name"""
    try:
        import subprocess
        result = subprocess.run(
            ['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
            capture_output=True,
            text=True,
            cwd=Path.cwd()
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return None

def safe_string_conversion(value: Any, default: str = "") -> str:
    """Safely convert a value to string"""
    try:
        return str(value)
    except Exception:
        return default

def strip_ansi_codes(text: str) -> str:
    """Strip ANSI escape codes from text"""
    import re
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    return ansi_escape.sub('', text)

def print_colored(text: str, color: str = 'white', style: str = 'normal'):
    """Print colored text (fallback implementation)"""
    # Basic color support for Windows CMD/PowerShell
    colors = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'magenta': '\033[95m',
        'cyan': '\033[96m',
        'white': '\033[97m',
        'reset': '\033[0m'
    }

    color_code = colors.get(color.lower(), colors['white'])
    reset_code = colors['reset']

    if CONFIG['debug_mode']:
        # In debug mode, don't use colors to avoid terminal issues
        print(text)
    else:
        print(f"{color_code}{text}{reset_code}")

# Initialize logging when module is imported
logger = setup_logging()
