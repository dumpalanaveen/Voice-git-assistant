"""
Git operations handler for Voice Git Assistant
Executes Git commands and handles results
"""

import subprocess
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

try:
    from .config import CONFIG
    from .utils import get_logger, format_success_message, format_error_message, format_info_message, is_git_repository
except ImportError:
    # Fallback for direct execution
    from config import CONFIG
    from utils import get_logger, format_success_message, format_error_message, format_info_message, is_git_repository

logger = get_logger(__name__)

class GitOperations:
    """Handles Git command execution and result processing"""

    def __init__(self, repo_path: Optional[Path] = None):
        """Initialize Git operations handler"""
        self.repo_path = repo_path or Path.cwd()
        self.timeout = CONFIG['git_timeout']

    def run_git_command(self, command: str, show_output: bool = True) -> Dict[str, Any]:
        """
        Run a Git command and return the result

        Args:
            command: Git command to execute (without 'git')
            show_output: Whether to display output to user

        Returns:
            Dictionary with execution results
        """
        full_command = f"git {command}"

        logger.info(f"Executing: {full_command}")

        try:
            # Check if we're in a Git repository
            if not is_git_repository(self.repo_path):
                error_msg = "Not in a Git repository. Run 'git init' first."
                if show_output:
                    print(format_error_message(error_msg))
                return {
                    'success': False,
                    'error': error_msg,
                    'command': full_command
                }

            # Execute the command
            start_time = time.time()
            result = subprocess.run(
                full_command.split(),
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            execution_time = time.time() - start_time

            success = result.returncode == 0

            # Prepare result
            git_result = {
                'success': success,
                'command': full_command,
                'return_code': result.returncode,
                'execution_time': execution_time,
                'stdout': result.stdout.strip(),
                'stderr': result.stderr.strip()
            }

            # Log result
            if success:
                logger.info(f"Command successful: {full_command}")
                if show_output and result.stdout.strip():
                    print(format_success_message("Command executed successfully"))
                    self._display_output(result.stdout)
            else:
                logger.warning(f"Command failed: {full_command} - {result.stderr}")
                if show_output:
                    print(format_error_message("Command failed"))
                    if result.stderr.strip():
                        self._display_output(result.stderr, error=True)

            return git_result

        except subprocess.TimeoutExpired:
            error_msg = f"Command timed out after {self.timeout} seconds"
            logger.error(error_msg)
            if show_output:
                print(format_error_message(error_msg))
            return {
                'success': False,
                'error': error_msg,
                'command': full_command
            }

        except FileNotFoundError:
            error_msg = "Git command not found. Please install Git."
            logger.error(error_msg)
            if show_output:
                print(format_error_message(error_msg))
            return {
                'success': False,
                'error': error_msg,
                'command': full_command
            }

        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(error_msg)
            if show_output:
                print(format_error_message(error_msg))
            return {
                'success': False,
                'error': error_msg,
                'command': full_command
            }

    def run_multiple_commands(self, commands: List[str], show_output: bool = True) -> List[Dict[str, Any]]:
        """
        Run multiple Git commands in sequence

        Args:
            commands: List of Git commands to execute
            show_output: Whether to display output

        Returns:
            List of command results
        """
        results = []

        for command in commands:
            result = self.run_git_command(command, show_output)

            # Stop on first failure for dependent commands
            if not result['success']:
                results.append(result)
                break

            results.append(result)

        return results

    def _display_output(self, output: str, error: bool = False):
        """Display command output to user"""
        if not output.strip():
            return

        # Split into lines and display
        lines = output.split('\n')
        max_lines = 20  # Limit output display

        for i, line in enumerate(lines):
            if i >= max_lines:
                print(format_info_message(f"... and {len(lines) - max_lines} more lines"))
                break

            if line.strip():
                if error:
                    print(f"   {line}")
                else:
                    print(f"   {line}")

    def get_repository_status(self) -> Dict[str, Any]:
        """Get comprehensive repository status"""
        status_result = self.run_git_command("status --porcelain", show_output=False)

        if not status_result['success']:
            return {'error': status_result.get('error', 'Could not get status')}

        # Parse porcelain output
        lines = status_result['stdout'].split('\n') if status_result['stdout'] else []
        changes = {
            'staged': [],
            'modified': [],
            'untracked': [],
            'deleted': []
        }

        for line in lines:
            if not line.strip():
                continue

            status = line[:2]
            filename = line[3:]

            if status[0] in 'MADRC':
                changes['staged'].append(filename)
            if status[1] in 'MADRC':
                changes['modified'].append(filename)
            elif status == '??':
                changes['untracked'].append(filename)
            elif status[1] == 'D':
                changes['deleted'].append(filename)

        return {
            'has_changes': len(lines) > 0,
            'changes': changes,
            'total_files': len(lines)
        }

    def get_current_branch(self) -> Optional[str]:
        """Get the current branch name"""
        result = self.run_git_command("rev-parse --abbrev-ref HEAD", show_output=False)

        if result['success'] and result['stdout']:
            return result['stdout'].strip()

        return None

    def is_dirty_repository(self) -> bool:
        """Check if repository has uncommitted changes"""
        status = self.get_repository_status()
        return status.get('has_changes', False)

    def can_commit(self) -> Tuple[bool, str]:
        """Check if repository can commit (has staged changes)"""
        status = self.get_repository_status()

        if not status.get('has_changes', False):
            return False, "No changes to commit"

        staged_count = len(status['changes'].get('staged', []))
        if staged_count == 0:
            return False, "No staged changes. Use 'add all' first"

        return True, f"Ready to commit {staged_count} staged files"

    def validate_command(self, command: str) -> Tuple[bool, str]:
        """Validate if a Git command is safe to run"""
        # Basic safety checks
        dangerous_commands = [
            'rm', 'reset --hard', 'clean -fd', 'push --force',
            'branch -D', 'rebase', 'merge --abort'
        ]

        command_lower = command.lower()

        for dangerous in dangerous_commands:
            if dangerous in command_lower:
                return False, f"Command '{dangerous}' is potentially destructive. Use with caution."

        return True, "Command appears safe"
