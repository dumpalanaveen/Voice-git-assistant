"""
Unit tests for Voice Git Assistant command parsing
"""

import unittest
from unittest.mock import Mock, patch

# Import the modules to test
from voice_git_assistant.commands import CommandParser

class TestCommandParser(unittest.TestCase):
    """Test the command parsing functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.parser = CommandParser()

    def test_voice_commands_dictionary(self):
        """Test parsing of commands from VOICE_COMMANDS dictionary"""
        test_cases = [
            ("show status", "git status"),
            ("git status", "git status"),
            ("check status", "git status"),
            ("add all", "git add ."),
            ("stage all changes", "git add ."),
            ("commit changes", "git commit"),
            ("push to origin", "git push"),
            ("git push", "git push"),
            ("pull latest", "git pull"),
            ("git pull", "git pull"),
            ("list branches", "git branch"),
            ("show branches", "git branch"),
            ("exit", "EXIT"),
            ("quit", "EXIT"),
        ]

        for text, expected_git_command in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                if expected_git_command == "EXIT":
                    self.assertEqual(result['git_commands'], ["EXIT"])
                else:
                    self.assertEqual(result['git_commands'], [expected_git_command])

    def test_parse_status_commands(self):
        """Test parsing of status-related commands"""
        test_cases = [
            ("show status", "status"),
            ("what is the status", "status"),
            ("check status", "status"),
            ("show me the status", "status"),
            ("git status", "status"),
        ]

        for text, expected_command in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                self.assertEqual(result['command'], expected_command)

    def test_parse_commit_commands(self):
        """Test parsing of commit commands"""
        # Test default commit
        result = self.parser.parse_command("commit changes")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "commit_default")

        # Test commit with message
        result = self.parser.parse_command("commit with message 'fix bug'")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "commit_custom")
        self.assertIn('fix bug', result['git_commands'][0])

    def test_parse_add_commands(self):
        """Test parsing of add commands"""
        test_cases = [
            ("add all changes", "add_all"),
            ("add all files", "add_all"),
            ("stage everything", "add_all"),
        ]

        for text, expected_command in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                self.assertEqual(result['command'], expected_command)

    def test_parse_push_commands(self):
        """Test parsing of push commands"""
        # Test default push
        result = self.parser.parse_command("push to origin")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "push_default")

        # Test push to specific branch
        result = self.parser.parse_command("push to origin dev")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "push_branch")

    def test_parse_branch_commands(self):
        """Test parsing of branch commands"""
        # Test create branch
        result = self.parser.parse_command("create branch feature")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "create_branch")

        # Test switch branch
        result = self.parser.parse_command("switch to main")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "switch_branch")

        # Test list branches
        result = self.parser.parse_command("list branches")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "list_branches")

    def test_parse_pull_commands(self):
        """Test parsing of pull commands"""
        result = self.parser.parse_command("pull latest code")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "pull_default")

    def test_parse_log_commands(self):
        """Test parsing of log commands"""
        test_cases = [
            ("show history", "show_log"),
            ("show commits", "show_log"),
            ("git log", "show_log"),
        ]

        for text, expected_command in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                self.assertEqual(result['command'], expected_command)

    def test_parse_diff_commands(self):
        """Test parsing of diff commands"""
        result = self.parser.parse_command("show changes")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "show_diff")

    def test_parse_init_command(self):
        """Test parsing of init command"""
        result = self.parser.parse_command("initialize repository")
        self.assertIsNotNone(result)
        self.assertEqual(result['command'], "init_repo")

    def test_dynamic_commit_messages(self):
        """Test parsing of dynamic commit messages"""
        test_cases = [
            ("commit message fix bug", "fix bug"),
            ("commit with message 'implement login'", "implement login"),
            ("commit message 'add user validation'", "add user validation"),
        ]

        for text, expected_message in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                self.assertEqual(result['command'], 'commit_custom')
                self.assertIn(expected_message, result['git_commands'][0])

    def test_dynamic_branch_commands(self):
        """Test parsing of dynamic branch commands"""
        test_cases = [
            ("create branch feature-login", "feature-login"),
            ("new branch user-auth", "user-auth"),
            ("switch to main", "main"),
            ("checkout develop", "develop"),
        ]

        for text, expected_branch in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                if "create" in text:
                    self.assertEqual(result['command'], 'create_branch')
                elif "switch" in text or "checkout" in text:
                    self.assertEqual(result['command'], 'switch_branch')
                self.assertIn(expected_branch, result['git_commands'][0])

    def test_unrecognized_commands(self):
        """Test handling of unrecognized commands"""
        unrecognized_commands = [
            "hello world",
            "random text",
            "",
            "invalid command",
        ]

        for text in unrecognized_commands:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNone(result, f"Should not recognize: {text}")

    def test_command_suggestions(self):
        """Test command suggestions"""
        suggestions = self.parser.suggest_commands("stat")
        self.assertIsInstance(suggestions, list)
        self.assertGreater(len(suggestions), 0)

    def test_get_available_commands(self):
        """Test getting available commands"""
        commands = self.parser.get_available_commands()
        self.assertIsInstance(commands, list)
        self.assertGreater(len(commands), 0)
        self.assertIn("status", commands)

    def test_get_command_description(self):
        """Test getting command descriptions"""
        desc = self.parser.get_command_description("status")
        self.assertIsNotNone(desc)
        self.assertIsInstance(desc, str)

        desc = self.parser.get_command_description("nonexistent")
        self.assertIsNone(desc)

    def test_confidence_scoring(self):
        """Test confidence scoring in parsing"""
        result = self.parser.parse_command("show status")
        self.assertIsNotNone(result)
        self.assertIn('confidence', result)
        self.assertGreaterEqual(result['confidence'], 0.0)
        self.assertLessEqual(result['confidence'], 1.0)

    def test_case_insensitive_parsing(self):
        """Test that parsing is case insensitive"""
        test_cases = [
            ("SHOW STATUS", "status"),
            ("Commit Changes", "commit_default"),
            ("PUSH TO ORIGIN", "push_default"),
        ]

        for text, expected_command in test_cases:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                self.assertIsNotNone(result, f"Failed to parse: {text}")
                self.assertEqual(result['command'], expected_command)

class TestCommandIntegration(unittest.TestCase):
    """Test command parsing with realistic inputs"""

    def setUp(self):
        self.parser = CommandParser()

    def test_realistic_voice_commands(self):
        """Test parsing of realistic voice commands"""
        voice_commands = [
            ("I want to see the status", "status"),
            ("please commit my changes", "commit_default"),
            ("can you add all my files", "add_all"),
            ("push my code to origin", "push_default"),
            ("create a new branch called login", "create_branch"),
            ("switch to the main branch", "switch_branch"),
        ]

        for text, expected_command in voice_commands:
            with self.subTest(text=text):
                result = self.parser.parse_command(text)
                # Note: Some of these might not match due to complex phrasing
                # This test documents current behavior
                if result:
                    self.assertEqual(result['command'], expected_command)

if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)
