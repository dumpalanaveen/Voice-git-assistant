"""
Command Line Interface for Voice Git Assistant
"""

import sys
from typing import Optional

try:
    from rich.console import Console
    from rich.prompt import Prompt
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

try:
    from .audio import AudioProcessor
    from .commands import CommandParser
    from .git_ops import GitOperations
    from .config import CONFIG
    from .utils import format_info_message, format_error_message, format_success_message, get_logger
except ImportError:
    # Fallback for direct execution
    from audio import AudioProcessor
    from commands import CommandParser
    from git_ops import GitOperations
    from config import CONFIG
    from utils import format_info_message, format_error_message, format_success_message, get_logger

logger = get_logger(__name__)

class VoiceGitCLI:
    """Command Line Interface for Voice Git Assistant"""

    def __init__(self):
        """Initialize the CLI"""
        self.audio_processor = AudioProcessor()
        self.command_parser = CommandParser()
        self.git_ops = GitOperations()
        self.console = Console() if RICH_AVAILABLE else None
        self.voice_mode = False

    def run(self, voice_mode: bool = False, debug_mode: bool = False):
        """
        Run the CLI interface

        Args:
            voice_mode: Start in voice mode
            debug_mode: Enable debug output
        """
        # Update config if debug mode
        if debug_mode:
            CONFIG['debug_mode'] = True
            CONFIG['log_level'] = 'DEBUG'

        print(format_info_message("Welcome to Voice Git Assistant!"))
        print(format_info_message("Type 'help' for commands, 'voice' to switch modes, or 'quit' to exit"))
        print()

        if voice_mode:
            self.voice_mode = True
            print(format_info_message("Voice mode enabled"))

        try:
            while True:
                if self.voice_mode:
                    self._run_voice_mode()
                else:
                    self._run_text_mode()

        except KeyboardInterrupt:
            print("\n" + format_info_message("Goodbye!"))
        except Exception as e:
            print(format_error_message(f"Unexpected error: {e}"))
            if debug_mode:
                import traceback
                traceback.print_exc()

    def _run_text_mode(self):
        """Run in text input mode"""
        try:
            prompt_text = CONFIG['prompt_symbol']
            user_input = self._get_input(prompt_text).strip()

            if not user_input:
                return

            # Handle special commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                print(format_info_message("Goodbye!"))
                sys.exit(0)

            elif user_input.lower() in ['help', 'h', '?']:
                self._show_help()
                return

            elif user_input.lower() == 'voice':
                self.voice_mode = True
                print(format_info_message("Switched to voice mode"))
                return

            elif user_input.lower() == 'test':
                self._run_tests()
                return

            elif user_input.lower() == 'optimize':
                self._optimize_audio()
                return

            elif user_input.lower() == 'commands':
                self._list_voice_commands()
                return

            elif user_input.lower() == 'status':
                self._show_system_status()
                return

            # Parse and execute Git command
            self._process_command(user_input)

        except EOFError:
            print("\n" + format_info_message("Goodbye!"))
            sys.exit(0)

    def _run_voice_mode(self):
        """Run in voice input mode"""
        print(format_info_message("Listening for voice command..."))

        try:
            # Listen for voice input
            text, success = self.audio_processor.listen_for_command()

            if not success or not text:
                return

            # Process the recognized text
            if text and text.strip():
                self._process_command(text)
            else:
                print(format_error_message("No speech detected. Try speaking louder or closer to microphone."))
                print(format_info_message("Type 'text' to switch to text mode, or try again."))

        except Exception as e:
            print(format_error_message(f"Voice processing error: {e}"))
            print(format_info_message("Falling back to text mode"))
            self.voice_mode = False

    def _process_command(self, text: str):
        """Process a command (text or voice)"""
        logger.info(f"Processing command: '{text}'")

        # Parse the command
        parsed_command = self.command_parser.parse_command(text)

        if not parsed_command:
            print(format_error_message(f"Command not recognized: '{text}'"))
            self._show_command_suggestions(text)
            return

        # Execute the Git commands
        git_commands = parsed_command['git_commands']

        if not git_commands:
            print(format_error_message("No Git commands to execute"))
            return

        print(format_info_message(f"Executing: {parsed_command['description']}"))

        # Run the commands
        results = self.git_ops.run_multiple_commands(git_commands)

        # Show summary
        successful = sum(1 for r in results if r['success'])
        total = len(results)

        if successful == total:
            print(format_success_message(f"All {total} commands completed successfully"))
        else:
            print(format_error_message(f"{successful}/{total} commands succeeded"))

    def _show_help(self):
        """Show help information"""
        help_text = """
Voice Git Assistant Commands:
===========================

📋 Available Voice Commands:
• Repository: "initialize repository", "start repository", "git init"
• Status: "show status", "check status", "git status"
• Add: "add all", "stage all changes", "git add"
• Commit: "commit changes", "commit default"
• Commit Message: "commit message <your message>", "commit with message '<msg>'"
• Pull: "pull latest", "git pull", "pull changes"
• Push: "push to origin", "git push", "push changes"
• Branches: "list branches", "create branch <name>", "switch to <branch>"
• History: "show history", "git log", "commit history"
• Changes: "show changes", "git diff"

🎤 Dynamic Commands:
• "commit message fix critical bug" → git commit -m "fix critical bug"
• "create branch feature-login" → git checkout -b feature-login
• "switch to main" → git checkout main
• "push to origin dev" → git push origin dev

💻 CLI Commands:
• voice                  → Switch to voice mode
• text                   → Switch to text mode (default)
• help                   → Show this help
• status                 → Show system status
• test                   → Run system tests
• optimize               → Optimize audio recognition
• commands               → List all voice commands
• quit                   → Exit application

Examples:
• "commit message implemented user authentication"
• "create branch feature-user-login"
• "push to origin main"
• "show status"
        """

        if self.console:
            self.console.print(help_text)
        else:
            print(help_text)

    def _show_command_suggestions(self, text: str):
        """Show command suggestions for unrecognized input"""
        suggestions = self.command_parser.suggest_commands(text)

        if suggestions:
            print(format_info_message("Did you mean:"))
            for suggestion in suggestions:
                desc = self.command_parser.get_command_description(suggestion)
                if desc:
                    print(f"  • {suggestion} - {desc}")

    def _show_system_status(self):
        """Show system status"""
        print(format_info_message("System Status:"))

        # Check components
        components = {
            'Git Repository': self.git_ops.repo_path.exists() and any(
                (self.git_ops.repo_path / '.git').iterdir()) if self.git_ops.repo_path.exists() else False,
            'Audio System': self.audio_processor._is_ready(),
            'Command Parser': True,  # Always available
            'Current Branch': self.git_ops.get_current_branch() or 'Unknown'
        }

        for component, status in components.items():
            status_text = format_success_message("OK") if status else format_error_message("Not available")
            if isinstance(status, str):
                status_text = format_info_message(status)
            print(f"  {component}: {status_text}")

        # Show repository status
        repo_status = self.git_ops.get_repository_status()
        if 'error' not in repo_status:
            changes = repo_status.get('changes', {})
            staged = len(changes.get('staged', []))
            modified = len(changes.get('modified', []))
            untracked = len(changes.get('untracked', []))

            print(f"  Repository Changes: {staged} staged, {modified} modified, {untracked} untracked")

    def _run_tests(self):
        """Run basic system tests"""
        print(format_info_message("Running system tests..."))

        tests_passed = 0
        total_tests = 0

        # Test command parsing
        total_tests += 1
        test_commands = ["show status", "commit changes", "push to origin"]
        for cmd in test_commands:
            parsed = self.command_parser.parse_command(cmd)
            if parsed:
                tests_passed += 1
                break

        print(format_success_message(f"Command parsing: {'PASS' if tests_passed > 0 else 'FAIL'}"))

        # Test audio (if available)
        if self.audio_processor._is_ready():
            total_tests += 1
            # Note: We don't actually test microphone here to avoid prompting user
            print(format_success_message("Audio system: PASS (available)"))
            tests_passed += 1
        else:
            print(format_info_message("Audio system: SKIP (not available)"))

        # Test Git operations
        total_tests += 1
        git_status = self.git_ops.get_repository_status()
        if 'error' not in git_status:
            tests_passed += 1
            print(format_success_message("Git operations: PASS"))
        else:
            print(format_error_message("Git operations: FAIL"))

        print(format_info_message(f"Tests passed: {tests_passed}/{total_tests}"))

    def _optimize_audio(self):
        """Optimize audio recognition for current environment"""
        if not self.audio_processor._is_ready():
            print(format_error_message("Audio system not ready for optimization"))
            return

        self.audio_processor.optimize_for_environment()
        print(format_success_message("Audio optimization complete! Try voice commands now."))

    def _list_voice_commands(self):
        """List all available voice commands"""
        print(format_info_message("Available Voice Commands:"))
        print("=" * 40)

        voice_commands = self.command_parser.get_all_voice_commands()

        # Group commands by category
        categories = {
            'Repository': [],
            'Status': [],
            'Add/Stage': [],
            'Commit': [],
            'Pull': [],
            'Push': [],
            'Branch': [],
            'History': [],
            'Changes': [],
            'Exit': []
        }

        for voice_cmd, git_cmd in voice_commands.items():
            if git_cmd == "EXIT":
                categories['Exit'].append(voice_cmd)
            elif 'init' in git_cmd:
                categories['Repository'].append(voice_cmd)
            elif 'status' in git_cmd:
                categories['Status'].append(voice_cmd)
            elif 'add' in git_cmd:
                categories['Add/Stage'].append(voice_cmd)
            elif 'commit' in git_cmd:
                categories['Commit'].append(voice_cmd)
            elif 'pull' in git_cmd:
                categories['Pull'].append(voice_cmd)
            elif 'push' in git_cmd:
                categories['Push'].append(voice_cmd)
            elif 'branch' in git_cmd or 'checkout' in git_cmd:
                categories['Branch'].append(voice_cmd)
            elif 'log' in git_cmd:
                categories['History'].append(voice_cmd)
            elif 'diff' in git_cmd:
                categories['Changes'].append(voice_cmd)

        for category, commands in categories.items():
            if commands:
                print(f"\n{category}:")
                for cmd in sorted(commands):
                    git_result = voice_commands[cmd]
                    if git_result != "EXIT":
                        print(f"  • '{cmd}' → {git_result}")
                    else:
                        print(f"  • '{cmd}' → Exit application")

    def _get_input(self, prompt: str) -> str:
        """Get user input (with rich support if available)"""
        if self.console and RICH_AVAILABLE:
            return Prompt.ask(prompt)
        else:
            return input(prompt)
