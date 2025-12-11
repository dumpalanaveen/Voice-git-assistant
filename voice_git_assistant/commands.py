"""
Command parsing and mapping for Voice Git Assistant
Maps natural language to Git commands
"""

import re
from typing import Optional, Dict, List, Tuple, Any

try:
    from .config import CONFIG
    from .utils import get_logger, safe_string_conversion
except ImportError:
    # Fallback for direct execution
    from config import CONFIG
    from utils import get_logger, safe_string_conversion

logger = get_logger(__name__)

# Comprehensive voice command dictionary
VOICE_COMMANDS = {
    # Repository commands
    "initialize repository": "git init",
    "git init": "git init",
    "start repository": "git init",
    "init repo": "git init",
    "create repo": "git init",
    "new repository": "git init",

    # Status commands
    "show status": "git status",
    "git status": "git status",
    "check status": "git status",
    "status": "git status",
    "repo status": "git status",
    "current status": "git status",
    "what is the status": "git status",
    "how is the repo": "git status",

    # Add commands
    "add all": "git add .",
    "stage all changes": "git add .",
    "git add": "git add .",
    "add everything": "git add .",
    "stage all": "git add .",
    "add files": "git add .",
    "add changes": "git add .",
    "stage changes": "git add .",

    # Commit commands (default)
    "commit default": f"git commit -m '{CONFIG['default_commit_message']}'",
    "commit changes": f"git commit -m '{CONFIG['default_commit_message']}'",
    "commit all": f"git commit -m '{CONFIG['default_commit_message']}'",
    "save changes": f"git commit -m '{CONFIG['default_commit_message']}'",
    "commit": f"git commit -m '{CONFIG['default_commit_message']}'",

    # Pull commands
    "pull latest": "git pull",
    "git pull": "git pull",
    "pull changes": "git pull",
    "pull": "git pull",
    "fetch latest": "git pull",
    "get latest": "git pull",
    "update repo": "git pull",

    # Push commands
    "push to origin": "git push",
    "git push": "git push",
    "push changes": "git push",
    "push": "git push",
    "upload changes": "git push",
    "send to remote": "git push",

    # Branch listing
    "list branches": "git branch",
    "show branches": "git branch",
    "branches": "git branch",
    "all branches": "git branch -a",
    "local branches": "git branch",

    # Log commands
    "show log": "git log --oneline -10",
    "git log": "git log --oneline -10",
    "commit history": "git log --oneline -10",
    "history": "git log --oneline -10",
    "recent commits": "git log --oneline -10",

    # Diff commands
    "show diff": "git diff",
    "git diff": "git diff",
    "changes": "git diff",
    "differences": "git diff",
    "compare changes": "git diff",

    # Exit commands
    "exit": "EXIT",
    "quit": "EXIT",
    "stop listening": "EXIT",
    "goodbye": "EXIT",
    "bye": "EXIT",
    "stop": "EXIT",
}

class CommandParser:
    """Parses natural language commands into Git operations"""

    def __init__(self):
        """Initialize the command parser"""
        self.voice_commands = VOICE_COMMANDS
        self.command_mappings = self._build_command_mappings()

    def _build_command_mappings(self) -> Dict[str, Dict[str, Any]]:
        """Build the mapping of natural language patterns to Git commands"""
        return {
            # Status commands
            'status': {
                'patterns': [
                    r'\b(status|state|condition|situation|how.*repo|what.*changed)\b',
                    r'\b(show|check|view)\b.*\b(status|state)\b'
                ],
                'git_commands': ['git status'],
                'description': 'Show repository status'
            },

            # Add commands
            'add_all': {
                'patterns': [
                    r'\b(add|stage|include|track)\b.*\b(all|everything|files?)\b',
                    r'\b(add|stage)\b.*\b(changes?|files?)\b',
                    r'\b(stage|track)\b.*\beverything\b'
                ],
                'git_commands': ['git add .'],
                'description': 'Stage all changes'
            },

            # Commit commands
            'commit_default': {
                'patterns': [
                    r'\b(commit|save|record|checkpoint)\b.*\b(changes?|files?)\b',
                    r'\b(commit|save)\b(?!.*message)'
                ],
                'git_commands': [f'git commit -m "{CONFIG["default_commit_message"]}"'],
                'description': 'Commit changes with default message'
            },

            'commit_custom': {
                'patterns': [
                    r'\b(commit|save|record)\b.*\b(message|comment|note)\b.*[\'"]([^\'"]*)[\'"]',
                    r'\b(commit|save)\b.*\bsaying\b.*[\'"]([^\'"]*)[\'"]'
                ],
                'git_commands': [],  # Dynamic command building
                'description': 'Commit with custom message'
            },

            # Push commands
            'push_default': {
                'patterns': [
                    r'\b(push|upload|send|publish)\b(?!.*branch|to)',
                    r'\b(push|upload)\b.*\b(code|changes)\b'
                ],
                'git_commands': [f'git push origin {CONFIG["default_branch"]}'],
                'description': 'Push to default branch'
            },

            'push_branch': {
                'patterns': [
                    r'\b(push|upload|send)\b.*\b(to|branch)\b.*\b(\w+)\b',
                    r'\b(push|upload)\b.*\b(\w+)\b.*\b(branch)\b'
                ],
                'git_commands': [],  # Dynamic command building
                'description': 'Push to specific branch'
            },

            # Pull commands
            'pull_default': {
                'patterns': [
                    r'\b(pull|fetch|download|get|retrieve)\b.*\b(changes?|code|latest)\b',
                    r'\b(pull|fetch)\b(?!.*from|branch)'
                ],
                'git_commands': [f'git pull origin {CONFIG["default_branch"]}'],
                'description': 'Pull latest changes'
            },

            'pull_branch': {
                'patterns': [
                    r'\b(pull|fetch)\b.*\b(from|branch)\b.*\b(\w+)\b'
                ],
                'git_commands': [],  # Dynamic command building
                'description': 'Pull from specific branch'
            },

            # Branch commands
            'create_branch': {
                'patterns': [
                    r'\b(create|make|new)\b.*\b(branch|branch)\b.*\b([\w\-_]+)\b',
                    r'\b(branch|branch)\b.*\b([\w\-_]+)\b'
                ],
                'git_commands': [],  # Dynamic command building
                'description': 'Create new branch'
            },

            'switch_branch': {
                'patterns': [
                    r'\b(switch|change|go)\b.*\b(to|branch)\b.*\b([\w\-_]+)\b',
                    r'\b(checkout|switch)\b.*\b([\w\-_]+)\b'
                ],
                'git_commands': [],  # Dynamic command building
                'description': 'Switch to branch'
            },

            'list_branches': {
                'patterns': [
                    r'\b(list|show)\b.*\b(branch|branches)\b',
                    r'\b(branches|branch)\b.*\b(list|show)\b'
                ],
                'git_commands': ['git branch -a'],
                'description': 'List all branches'
            },

            # Log commands
            'show_log': {
                'patterns': [
                    r'\b(log|history|commits|timeline)\b',
                    r'\b(show|view)\b.*\b(history|commits)\b'
                ],
                'git_commands': ['git log --oneline -10'],
                'description': 'Show commit history'
            },

            # Diff commands
            'show_diff': {
                'patterns': [
                    r'\b(diff|difference|changes|compare)\b',
                    r'\b(show|view)\b.*\b(diff|changes)\b'
                ],
                'git_commands': ['git diff'],
                'description': 'Show changes'
            },

            # Init command
            'init_repo': {
                'patterns': [
                    r'\b(init|initialize|start|create)\b.*\b(repo|repository)\b'
                ],
                'git_commands': ['git init'],
                'description': 'Initialize new repository'
            }
        }

    def parse_command(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse natural language text into a Git command

        Args:
            text: Natural language input text

        Returns:
            Dictionary with command details or None if not recognized
        """
        if not text or not text.strip():
            return None

        # Normalize text
        text = text.lower().strip()

        logger.debug(f"Parsing command: '{text}'")

        # First, check for exit commands
        if text in ["exit", "quit", "stop listening", "goodbye", "bye", "stop"]:
            return {
                'command': 'exit',
                'description': 'Exit the voice assistant',
                'git_commands': ['EXIT'],
                'matched_text': text,
                'confidence': 1.0
            }

        # Check for dynamic commands (commit messages, branch names)
        dynamic_result = self._parse_dynamic_commands(text)
        if dynamic_result:
            return dynamic_result

        # Check the voice commands dictionary
        if text in self.voice_commands:
            git_command = self.voice_commands[text]
            if git_command == "EXIT":
                return {
                    'command': 'exit',
                    'description': 'Exit the voice assistant',
                    'git_commands': ['EXIT'],
                    'matched_text': text,
                    'confidence': 1.0
                }
            else:
                return {
                    'command': self._get_command_type(git_command),
                    'description': self._get_command_description(git_command),
                    'git_commands': [git_command],
                    'matched_text': text,
                    'confidence': 1.0
                }

        # Fallback to regex-based parsing for more complex patterns
        for command_name, command_info in self.command_mappings.items():
            result = self._match_command(text, command_name, command_info)
            if result:
                logger.info(f"Matched command via regex: {command_name}")
                return result

        logger.info(f"No command match found for: '{text}'")
        return None

    def _parse_dynamic_commands(self, text: str) -> Optional[Dict[str, Any]]:
        """Parse dynamic commands like commit messages and branch names"""

        # Commit with message
        if text.startswith("commit message ") or "commit with message" in text:
            message = self._extract_commit_message(text)
            if message:
                return {
                    'command': 'commit_custom',
                    'description': f'Commit with message: "{message}"',
                    'git_commands': [f'git commit -m "{message}"'],
                    'matched_text': text,
                    'confidence': 0.95
                }

        # Create branch
        if "create branch" in text or "new branch" in text or "make branch" in text:
            branch_name = self._extract_branch_name(text)
            if branch_name:
                return {
                    'command': 'create_branch',
                    'description': f'Create branch: {branch_name}',
                    'git_commands': [f'git checkout -b {branch_name}'],
                    'matched_text': text,
                    'confidence': 0.9
                }

        # Switch/checkout branch
        if "switch to" in text or "checkout" in text or "go to branch" in text:
            branch_name = self._extract_branch_name(text)
            if branch_name:
                return {
                    'command': 'switch_branch',
                    'description': f'Switch to branch: {branch_name}',
                    'git_commands': [f'git checkout {branch_name}'],
                    'matched_text': text,
                    'confidence': 0.9
                }

        # Push to specific branch
        if ("push to" in text or "push branch" in text) and ("branch" in text or "origin" in text):
            branch_name = self._extract_branch_name(text)
            if branch_name:
                return {
                    'command': 'push_branch',
                    'description': f'Push to branch: {branch_name}',
                    'git_commands': [f'git push origin {branch_name}'],
                    'matched_text': text,
                    'confidence': 0.85
                }

        return None

    def _extract_commit_message(self, text: str) -> Optional[str]:
        """Extract commit message from text"""
        # Handle "commit message <message>"
        if text.startswith("commit message "):
            return text[15:].strip()

        # Handle "commit with message <message>" or "commit with message "<message>""
        if "commit with message" in text:
            # Look for quoted message
            import re
            quoted_match = re.search(r'["\']([^"\']*)["\']', text)
            if quoted_match:
                return quoted_match.group(1).strip()

            # Or everything after "commit with message"
            idx = text.find("commit with message")
            if idx >= 0:
                message = text[idx + 19:].strip()
                if message:
                    return message

        return None

    def _extract_branch_name(self, text: str) -> Optional[str]:
        """Extract branch name from text"""
        # Common patterns for branch names
        patterns = [
            r'branch\s+(\w[\w\-_]*)',  # "branch name"
            r'to\s+(\w[\w\-_]*)',      # "to name"
            r'called\s+(\w[\w\-_]*)',  # "called name"
        ]

        for pattern in patterns:
            import re
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                branch_name = match.group(1).strip()
                # Validate branch name (basic)
                if len(branch_name) > 0 and len(branch_name) < 50:
                    return branch_name.lower()

        return None

    def _get_command_type(self, git_command: str) -> str:
        """Get the command type from a git command"""
        if git_command.startswith("git "):
            cmd_part = git_command[4:].split()[0]  # Get the main command
            return cmd_part
        return "custom"

    def _get_command_description(self, git_command: str) -> str:
        """Get a human-readable description for a git command"""
        descriptions = {
            "git init": "Initialize new repository",
            "git status": "Show repository status",
            "git add .": "Stage all changes",
            "git commit": "Commit changes",
            "git pull": "Pull latest changes",
            "git push": "Push changes",
            "git branch": "List branches",
            "git log": "Show commit history",
            "git diff": "Show changes"
        }

        # Check for exact matches first
        if git_command in descriptions:
            return descriptions[git_command]

        # Check for partial matches
        for key, desc in descriptions.items():
            if git_command.startswith(key):
                return desc

        return f"Execute: {git_command}"

    def _match_command(self, text: str, command_name: str,
                      command_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Match text against a specific command pattern"""

        for pattern in command_info['patterns']:
            match = re.search(pattern, text, re.IGNORECASE)

            if match:
                # Build the result
                result = {
                    'command': command_name,
                    'description': command_info['description'],
                    'git_commands': command_info['git_commands'].copy(),
                    'matched_text': match.group(0),
                    'confidence': self._calculate_confidence(text, match)
                }

                # Handle dynamic commands
                if not result['git_commands']:
                    result['git_commands'] = self._build_dynamic_commands(
                        command_name, match
                    )

                return result

        return None

    def _build_dynamic_commands(self, command_name: str, match: re.Match) -> List[str]:
        """Build dynamic Git commands based on matched groups"""

        groups = match.groups()

        if command_name == 'commit_custom' and len(groups) >= 1:
            message = safe_string_conversion(groups[0]).strip('"\'')
            if message:
                return [f'git commit -m "{message}"']

        elif command_name == 'push_branch' and len(groups) >= 1:
            branch = safe_string_conversion(groups[0]).strip()
            if branch:
                return [f'git push origin {branch}']

        elif command_name == 'pull_branch' and len(groups) >= 1:
            branch = safe_string_conversion(groups[0]).strip()
            if branch:
                return [f'git pull origin {branch}']

        elif command_name == 'create_branch' and len(groups) >= 1:
            branch = safe_string_conversion(groups[0]).strip()
            if branch:
                return [f'git checkout -b {branch}']

        elif command_name == 'switch_branch' and len(groups) >= 1:
            branch = safe_string_conversion(groups[0]).strip()
            if branch:
                return [f'git checkout {branch}']

        return []

    def _calculate_confidence(self, text: str, match: re.Match) -> float:
        """Calculate confidence score for the match"""
        # Simple confidence based on match length vs total text length
        match_length = len(match.group(0))
        total_length = len(text)

        if total_length == 0:
            return 0.0

        # Higher confidence for longer matches and exact matches
        base_confidence = min(match_length / total_length, 1.0)

        # Bonus for exact command matches
        if match.group(0).strip() == text.strip():
            base_confidence += 0.2

        return min(base_confidence, 1.0)

    def get_available_commands(self) -> List[str]:
        """Get list of available command types"""
        return list(self.command_mappings.keys())

    def get_command_description(self, command: str) -> Optional[str]:
        """Get description for a command"""
        command_info = self.command_mappings.get(command)
        if command_info:
            return command_info['description']
        return None

    def suggest_commands(self, partial_text: str, max_suggestions: int = 3) -> List[str]:
        """Suggest commands based on partial input"""
        partial_text = partial_text.lower().strip()
        suggestions = []

        # First, check exact matches in VOICE_COMMANDS
        for voice_command in self.voice_commands.keys():
            if partial_text in voice_command.lower():
                suggestions.append(voice_command)

        # Then check regex patterns as fallback
        if len(suggestions) < max_suggestions:
            for command_name, command_info in self.command_mappings.items():
                if partial_text in command_name.lower():
                    if command_name not in suggestions:
                        suggestions.append(command_name)
                    continue

                for pattern in command_info['patterns']:
                    if partial_text in pattern.lower():
                        if command_name not in suggestions:
                            suggestions.append(command_name)
                        break

        return suggestions[:max_suggestions]

    def get_all_voice_commands(self) -> Dict[str, str]:
        """Get all available voice commands"""
        return self.voice_commands.copy()

    def get_available_commands(self) -> List[str]:
        """Get list of available command types"""
        # Return unique command types from VOICE_COMMANDS values
        commands = set()
        for git_cmd in self.voice_commands.values():
            if git_cmd != "EXIT":
                cmd_type = self._get_command_type(git_cmd)
                commands.add(cmd_type)

        return sorted(list(commands))
