#!/usr/bin/env python3
"""
Voice Git Assistant - Main Entry Point
A command-line tool that lets you control Git using voice commands
"""

import sys
import argparse
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent))

try:
    from .cli import VoiceGitCLI
    from .utils import format_error_message, format_info_message
except ImportError:
    # Fallback for direct execution
    from cli import VoiceGitCLI
    from utils import format_error_message, format_info_message

def main():
    """Main entry point for Voice Git Assistant"""
    parser = argparse.ArgumentParser(
        description="Voice Git Assistant - Control Git with voice commands",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Start in text mode
  %(prog)s --voice           # Start in voice mode
  %(prog)s --debug           # Enable debug output
  %(prog)s --text            # Explicitly start in text mode

Voice Commands:
  "show status"              → git status
  "add all changes"          → git add .
  "commit changes"           → git commit -m "Voice commit"
  "push to origin"           → git push origin main
  "create branch dev"        → git checkout -b dev
        """
    )

    parser.add_argument(
        '--voice', '-v',
        action='store_true',
        help='Start in voice mode'
    )

    parser.add_argument(
        '--text', '-t',
        action='store_true',
        help='Start in text mode (default)'
    )

    parser.add_argument(
        '--debug', '-d',
        action='store_true',
        help='Enable debug output and logging'
    )

    parser.add_argument(
        '--repo-path', '-r',
        type=str,
        help='Path to Git repository (default: current directory)'
    )

    args = parser.parse_args()

    try:
        # Initialize the CLI
        cli = VoiceGitCLI()

        # Determine mode
        voice_mode = args.voice
        if args.text and args.voice:
            print(format_error_message("--voice and --text cannot be used together"))
            sys.exit(1)

        # Show welcome message
        print("=" * 50)
        print("🎤 Voice Git Assistant")
        print("=" * 50)

        if voice_mode:
            print(format_info_message("Starting in voice mode..."))
            print(format_info_message("Make sure your microphone is working!"))
        else:
            print(format_info_message("Starting in text mode..."))
            print(format_info_message("Type 'voice' to switch to voice mode"))

        print()

        # Run the CLI
        cli.run(voice_mode=voice_mode, debug_mode=args.debug)

    except KeyboardInterrupt:
        print("\n" + format_info_message("Application terminated by user"))
        sys.exit(0)
    except Exception as e:
        print(format_error_message(f"Application error: {e}"))
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
