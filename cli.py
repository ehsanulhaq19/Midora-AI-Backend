#!/usr/bin/env python
"""
CLI script to run commands from app/commands directory.

Usage:
    python cli.py <command_name> [arguments]
    
Examples:
    python cli.py link_users_to_free_plan
    python cli.py <command_name>
"""

import sys
import importlib
import inspect
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def get_available_commands():
    """
    Get list of available commands from app/commands directory.
    
    Returns:
        dict: Dictionary mapping command names to their module paths
    """
    commands_dir = project_root / "app" / "commands"
    commands = {}
    
    # Commands in root commands directory
    for file in commands_dir.glob("*.py"):
        if file.name != "__init__.py":
            command_name = file.stem
            commands[command_name] = f"app.commands.{command_name}"
    
    return commands


def run_command(command_name: str, *args, **kwargs):
    """
    Run a command by name.
    
    Args:
        command_name: Name of the command to run
        *args: Positional arguments for the command
        **kwargs: Keyword arguments for the command
    """
    available_commands = get_available_commands()
    
    if command_name not in available_commands:
        print(f"Error: Command '{command_name}' not found.")
        print(f"\nAvailable commands:")
        for cmd in sorted(available_commands.keys()):
            print(f"  - {cmd}")
        sys.exit(1)
    
    try:
        module_path = available_commands[command_name]
        module = importlib.import_module(module_path)
        
        # Look for a function with the same name as the command
        command_func = getattr(module, command_name, None)
        
        if command_func is None:
            # Try to find any callable that's not a class or private
            for name, obj in inspect.getmembers(module):
                if (inspect.isfunction(obj) and 
                    not name.startswith('_') and
                    inspect.getmodule(obj) == module):
                    command_func = obj
                    break
        
        if command_func is None:
            print(f"Error: No executable function found in command '{command_name}'")
            sys.exit(1)
        
        # Run the command
        result = command_func(*args, **kwargs)
        
        if result:
            if isinstance(result, dict):
                if result.get("success"):
                    print(f"✓ Success: {result.get('message', 'Command completed successfully')}")
                else:
                    print(f"✗ Error: {result.get('message', 'Command failed')}")
            else:
                print(result)
        
        sys.exit(0 if (not result or (isinstance(result, dict) and result.get("success", True))) else 1)
        
    except ImportError as e:
        print(f"Error importing command '{command_name}': {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"Error running command '{command_name}': {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """
    Main CLI entry point.
    """
    if len(sys.argv) < 2:
        print("Usage: python cli.py <command_name> [arguments]")
        print("\nAvailable commands:")
        available_commands = get_available_commands()
        for cmd in sorted(available_commands.keys()):
            print(f"  - {cmd}")
        sys.exit(1)
    
    command_name = sys.argv[1]
    args = sys.argv[2:]
    
    run_command(command_name, *args)


if __name__ == "__main__":
    main()

