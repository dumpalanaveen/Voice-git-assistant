"""
Configuration settings for Voice Git Assistant
"""

import os
from pathlib import Path

# Default configuration values
DEFAULT_CONFIG = {
    # Audio settings (optimized for reliability)
    'energy_threshold': 300,  # Standard sensitivity
    'pause_threshold': 0.8,   # Standard pause detection
    'phrase_timeout': 5,      # Reasonable phrase length
    'timeout': 5,             # Reasonable wait time

    # Speech recognition
    'language': 'en-US',
    'speech_backend': 'google',

    # CLI settings
    'prompt_symbol': '🎤 Git Assistant > ',
    'voice_mode_prompt': '🎤 Listening... Say your Git command',

    # Git settings
    'default_commit_message': 'Voice commit',
    'default_branch': 'main',
    'git_timeout': 30,

    # Logging
    'log_level': 'INFO',
    'log_file': 'voice_git_assistant.log',

    # Feature flags
    'enable_voice_feedback': True,
    'enable_logging': True,
    'debug_mode': False,
}

def load_config():
    """Load configuration from environment variables"""
    config = DEFAULT_CONFIG.copy()

    # Override with environment variables if they exist
    env_mappings = {
        'VOICE_GIT_ENERGY_THRESHOLD': ('energy_threshold', int),
        'VOICE_GIT_PAUSE_THRESHOLD': ('pause_threshold', float),
        'VOICE_GIT_PHRASE_TIMEOUT': ('phrase_timeout', int),
        'VOICE_GIT_TIMEOUT': ('timeout', int),
        'VOICE_GIT_LANGUAGE': ('language', str),
        'VOICE_GIT_SPEECH_BACKEND': ('speech_backend', str),
        'VOICE_GIT_DEFAULT_BRANCH': ('default_branch', str),
        'VOICE_GIT_LOG_LEVEL': ('log_level', str),
        'VOICE_GIT_ENABLE_VOICE_FEEDBACK': ('enable_voice_feedback', lambda x: x.lower() == 'true'),
        'VOICE_GIT_ENABLE_LOGGING': ('enable_logging', lambda x: x.lower() == 'true'),
        'VOICE_GIT_DEBUG_MODE': ('debug_mode', lambda x: x.lower() == 'true'),
    }

    for env_var, (config_key, converter) in env_mappings.items():
        value = os.getenv(env_var)
        if value is not None:
            try:
                config[config_key] = converter(value)
            except (ValueError, TypeError):
                # Keep default value if conversion fails
                pass

    return config

def get_project_root():
    """Get the project root directory"""
    return Path(__file__).parent

def get_log_file_path():
    """Get the log file path"""
    return get_project_root() / DEFAULT_CONFIG['log_file']

# Global configuration instance
CONFIG = load_config()
