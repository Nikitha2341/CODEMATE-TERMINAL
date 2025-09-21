import os
import shutil
import subprocess
import sys
import psutil
import re
import time
import json
from datetime import datetime
import math
from pathlib import Path

# Global variables for terminal state
TERMINAL_HISTORY = []
TERMINAL_SETTINGS = {
    "theme": "default",
    "show_hidden": False,
    "time_format": "%Y-%m-%d %H:%M:%S"
}

def main():
    print("Welcome to CodeMate Python Terminal!")
    print("Type 'exit' to quit the terminal. Type 'help' for available commands.\n")
    
    # Load terminal settings if they exist
    load_settings()
    
    # Start in the user's home directory
    current_dir = os.path.expanduser("~")
    os.chdir(current_dir)
    
    while True:
        # Get the current working directory for the prompt
        try:
            cwd = os.getcwd()
        except FileNotFoundError:
            # Handle the case where the current directory was deleted
            cwd = "> "
        
        # Create the prompt with custom theme
        prompt = create_prompt(cwd)
        
        try:
            user_input = input(prompt).strip()
        except (KeyboardInterrupt, EOFError):
            print("\nUse 'exit' to quit the terminal.")
            continue
            
        # Skip if input is empty
        if not user_input:
            continue
            
        # Add to command history
        TERMINAL_HISTORY.append(user_input)
        if len(TERMINAL_HISTORY) > 100:  # Keep only last 100 commands
            TERMINAL_HISTORY.pop(0)
            
        # Check for AI natural language command
        if user_input.startswith('ai '):
            natural_language_query = user_input[3:]
            interpret_natural_language(natural_language_query)
            continue
            
        # Check for settings command
        if user_input.startswith('set '):
            handle_settings_command(user_input[4:])
            continue
            
        # Split the input into command and arguments
        parts = user_input.split()
        command = parts[0].lower()
        args = parts[1:]
        
        # Handle the exit command
        if command == 'exit':
            save_settings()
            print("Goodbye!")
            break
            
        # Handle help command
        if command == 'help':
            show_help()
            continue
            
        # Handle history command
        if command == 'history':
            show_history(args)
            continue
            
        # Handle theme command
        if command == 'theme':
            change_theme(args)
            continue
            
        # Handle search command
        if command == 'search':
            search_files(args)
            continue
            
        # Handle stats command
        if command == 'stats':
            show_directory_stats(args)
            continue
            
        # Handle time command
        if command == 'time':
            print(datetime.now().strftime(TERMINAL_SETTINGS["time_format"]))
            continue
            
        # Execute the command
        execute_command(command, args)

def create_prompt(cwd):
    """Create a customized prompt based on theme."""
    theme = TERMINAL_SETTINGS["theme"]
    
    if theme == "minimal":
        return f"{cwd}$ "
    elif theme == "dark":
        return f"\033[92muser\033[0m@\033[94mcodemate\033[0m:\033[96m{cwd}\033[0m$ "
    elif theme == "light":
        return f"\033[34muser\033[0m@\033[32mcodemate\033[0m:\033[35m{cwd}\033[0m$ "
    else:  # default theme
        return f"\033[92muser\033[0m@\033[94mcodemate-terminal\033[0m:\033[96m{cwd}\033[0m$ "

def execute_command(command, args):
    """Routes the command to the appropriate function."""
    try:
        if command == 'pwd':
            print(os.getcwd())
        elif command == 'cd':
            # 'cd' with no args should go to home directory
            path = args[0] if args else os.path.expanduser("~")
            os.chdir(path)
        elif command == 'ls':
            list_directory(args)
        elif command == 'mkdir':
            create_directory(args)
        elif command == 'rm':
            remove_file_or_dir(args)
        elif command == 'cp':
            copy_file(args)
        elif command == 'mv':
            move_file(args)
        elif command == 'cat':
            view_file(args)
        elif command == 'cpu':
            show_cpu_usage()
        elif command == 'mem':
            show_memory_usage()
        elif command == 'echo':
            print(' '.join(args))
        elif command == 'clear':
            os.system('cls' if os.name == 'nt' else 'clear')
        # Add more commands here
        else:
            # Try to run it as a system command
            run_system_command(command, args)
    except Exception as e:
        print(f"\033[91mError: {e}\033[0m")  # Print errors in red

def list_directory(args):
    """Implements the 'ls' command with enhanced formatting."""
    path = args[0] if args else '.'
    show_all = TERMINAL_SETTINGS["show_hidden"]
    
    try:
        items = os.listdir(path)
        if not show_all:
            items = [item for item in items if not item.startswith('.')]
            
        if not items:
            print("Directory is empty")
            return
            
        # Get terminal width
        terminal_width = shutil.get_terminal_size().columns
        
        # Calculate the maximum length of the items
        max_len = max(len(item) for item in items) + 2  # Padding
        
        # Calculate number of columns
        num_cols = max(1, terminal_width // max_len)
        # Calculate number of rows
        num_rows = math.ceil(len(items) / num_cols)
        
        # Create a matrix for columnar display
        matrix = [items[i:i+num_rows] for i in range(0, len(items), num_rows)]
        
        # Transpose the matrix for row-wise printing
        for row in range(num_rows):
            for col in range(len(matrix)):
                if row < len(matrix[col]):
                    item = matrix[col][row]
                    item_path = os.path.join(path, item)
                    display_name = item
                    
                    # Add trailing slash for directories
                    if os.path.isdir(item_path):
                        display_name = item + "/"
                        
                    # Apply colors based on file type
                    if os.path.isdir(item_path):
                        print(f"\033[94m{display_name:<{max_len}}\033[0m", end='')
                    elif os.access(item_path, os.X_OK):
                        print(f"\033[92m{display_name:<{max_len}}\033[0m", end='')
                    elif item.startswith('.'):
                        print(f"\033[90m{display_name:<{max_len}}\033[0m", end='')
                    else:
                        print(f"{display_name:<{max_len}}", end='')
            print()  # New line after each row
            
        # Show summary information
        print(f"\nTotal: {len(items)} items")
        
    except FileNotFoundError:
        print(f"\033[91mls: cannot access '{path}': No such file or directory\033[0m")
    except NotADirectoryError:
        print(f"\033[91mls: cannot access '{path}': Not a directory\033[0m")
    except PermissionError:
        print(f"\033[91mls: cannot open directory '{path}': Permission denied\033[0m")

def create_directory(args):
    """Implements the 'mkdir' command."""
    if not args:
        print("mkdir: missing operand")
        return
    for dir_name in args:
        try:
            os.makedirs(dir_name, exist_ok=True)
            print(f"Directory '{dir_name}' created successfully.")
        except Exception as e:
            print(f"\033[91mmkdir: cannot create directory '{dir_name}': {e}\033[0m")

def remove_file_or_dir(args):
    """Implements the 'rm' command."""
    if not args:
        print("rm: missing operand")
        return
        
    recursive = False
    targets = []
    
    # Parse arguments
    for arg in args:
        if arg == '-r' or arg == '-R':
            recursive = True
        else:
            targets.append(arg)
            
    if not targets:
        print("rm: missing operand")
        return
        
    for target in targets:
        try:
            if os.path.isfile(target):
                os.remove(target)
                print(f"Removed file '{target}'.")
            elif os.path.isdir(target):
                if recursive:
                    shutil.rmtree(target)
                    print(f"Removed directory '{target}' recursively.")
                else:
                    print(f"\033[91mrm: cannot remove '{target}': Is a directory (use -r flag)\033[0m")
            else:
                print(f"\033[91mrm: cannot remove '{target}': No such file or directory\033[0m")
        except Exception as e:
            print(f"\033[91mrm: cannot remove '{target}': {e}\033[0m")

def copy_file(args):
    """Implements the 'cp' command."""
    if len(args) < 2:
        print("cp: missing file operand")
        print("Usage: cp <source> <destination>")
        return
        
    source = args[0]
    destination = args[1]
    
    try:
        if os.path.isdir(source):
            if os.path.exists(destination):
                # Copy directory into destination
                dest_path = os.path.join(destination, os.path.basename(source))
                shutil.copytree(source, dest_path)
            else:
                # Copy directory to new location
                shutil.copytree(source, destination)
            print(f"Copied directory '{source}' to '{destination}'.")
        else:
            # It's a file
            shutil.copy2(source, destination)
            print(f"Copied file '{source}' to '{destination}'.")
    except Exception as e:
        print(f"\033[91mcp: error copying '{source}' to '{destination}': {e}\033[0m")

def move_file(args):
    """Implements the 'mv' command."""
    if len(args) < 2:
        print("mv: missing file operand")
        print("Usage: mv <source> <destination>")
        return
        
    source = args[0]
    destination = args[1]
    
    try:
        shutil.move(source, destination)
        print(f"Moved '{source}' to '{destination}'.")
    except Exception as e:
        print(f"\033[91mmv: error moving '{source}' to '{destination}': {e}\033[0m")

def view_file(args):
    """Implements the 'cat' command."""
    if not args:
        print("cat: missing operand")
        return
    for file_name in args:
        try:
            with open(file_name, 'r') as file:
                print(file.read())
        except FileNotFoundError:
            print(f"\033[91mcat: {file_name}: No such file or directory\033[0m")
        except IsADirectoryError:
            print(f"\033[91mcat: {file_name}: Is a directory\033[0m")
        except Exception as e:
            print(f"\033[91mcat: error reading '{file_name}': {e}\033[0m")

def show_cpu_usage():
    """Shows CPU usage."""
    try:
        usage = psutil.cpu_percent(interval=1)
        cores = psutil.cpu_count()
        freq = psutil.cpu_freq()
        
        print(f"CPU Usage: {usage}%")
        print(f"Cores: {cores}")
        if freq:
            print(f"Frequency: {freq.current:.2f} MHz")
            
        # Show a simple ASCII bar graph
        bar_length = 20
        filled_length = int(bar_length * usage / 100)
        bar = '█' * filled_length + '░' * (bar_length - filled_length)
        print(f"[{bar}] {usage:.1f}%")
        
    except Exception as e:
        print(f"\033[91mError getting CPU usage: {e}\033[0m")

def show_memory_usage():
    """Shows memory usage."""
    try:
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        print(f"Memory Usage: {mem.percent}%")
        print(f"Total: {mem.total / (1024**3):.2f} GB")
        print(f"Available: {mem.available / (1024**3):.2f} GB")
        print(f"Used: {mem.used / (1024**3):.2f} GB")
        
        # Show a simple ASCII bar graph
        bar_length = 20
        filled_length = int(bar_length * mem.percent / 100)
        bar = '█' * filled_length + '░' * (bar_length - filled_length)
        print(f"[{bar}] {mem.percent:.1f}%")
        
        print(f"\nSwap Usage: {swap.percent}%")
        print(f"Swap Total: {swap.total / (1024**3):.2f} GB")
        print(f"Swap Used: {swap.used / (1024**3):.2f} GB")
        
    except Exception as e:
        print(f"\033[91mError getting memory usage: {e}\033[0m")

def run_system_command(command, args):
    """Tries to run a command using the system's shell."""
    try:
        # Combine the command and its arguments into a list
        cmd_list = [command] + args
        # Run the command and capture the output
        result = subprocess.run(cmd_list, capture_output=True, text=True, timeout=30)
        
        # Print the output and error (if any)
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"\033[91m{result.stderr}\033[0m", end='')  # Print stderr in red
        if result.returncode != 0 and not result.stderr:
            print(f"Command '{command}' failed with exit code {result.returncode}")
            
    except FileNotFoundError:
        print(f"\033[91m{command}: command not found\033[0m")
    except subprocess.TimeoutExpired:
        print(f"\033[91mCommand '{command}' timed out.\033[0m")
    except Exception as e:
        print(f"\033[91mAn error occurred running '{command}': {e}\033[0m")

def interpret_natural_language(query):
    """Interprets natural language commands."""
    query = query.lower()
    
    # Pattern matching for common commands
    if re.search(r'(list|show).*(file|directory|folder)', query):
        execute_command('ls', [])
    elif re.search(r'(current|where).*directory', query):
        execute_command('pwd', [])
    elif re.search(r'create|make.*(directory|folder)', query):
        # Extract directory name
        match = re.search(r'(?:directory|folder).*?(\w+)', query)
        if match:
            dir_name = match.group(1)
            execute_command('mkdir', [dir_name])
        else:
            print("Could not determine directory name. Usage: 'create a folder named test'")
    elif re.search(r'cpu.*usage|usage.*cpu', query):
        execute_command('cpu', [])
    elif re.search(r'memory.*usage|usage.*memory|ram', query):
        execute_command('mem', [])
    elif re.search(r'remove|delete.*(file|directory|folder)', query):
        # Extract target name
        match = re.search(r'(?:file|directory|folder).*?(\w+)', query)
        if match:
            target_name = match.group(1)
            execute_command('rm', [target_name])
        else:
            print("Could not determine what to remove. Usage: 'remove the file named test.txt'")
    elif re.search(r'current.*time|what.*time|time.*now', query):
        # Directly handle time instead of trying to execute a command
        print(datetime.now().strftime(TERMINAL_SETTINGS["time_format"]))
    elif re.search(r'search.*file', query):
        match = re.search(r'search.*file.*?(\w+)', query)
        if match:
            search_term = match.group(1)
            execute_command('search', [search_term])
        else:
            print("Could not determine search term. Usage: 'search for file containing python'")
    else:
        print("I didn't understand that command. Try being more specific.")
        print("Supported natural language commands:")
        print("  - 'list files in this directory'")
        print("  - 'show current directory'")
        print("  - 'create a folder named test'")
        print("  - 'show CPU usage'")
        print("  - 'show memory usage'")
        print("  - 'remove the file named test.txt'")
        print("  - 'what is the current time'")
        print("  - 'search for file containing python'")

def show_help():
    """Shows available commands."""
    print("Available commands:")
    print("  pwd                 - Print working directory")
    print("  cd [directory]      - Change directory")
    print("  ls [directory]      - List directory contents")
    print("  mkdir <dir>         - Create a directory")
    print("  rm [-r] <file/dir>  - Remove file or directory (-r for recursive)")
    print("  cp <source> <dest>  - Copy file or directory")
    print("  mv <source> <dest>  - Move file or directory")
    print("  cat <file>          - View file contents")
    print("  cpu                 - Show CPU usage with visual graph")
    print("  mem                 - Show memory usage with visual graph")
    print("  echo <text>         - Print text")
    print("  clear               - Clear the terminal")
    print("  time                - Show current time")
    print("  history [n]         - Show command history")
    print("  theme [name]        - Change terminal theme (minimal, dark, light)")
    print("  search <term>       - Search for files containing text")
    print("  stats [dir]         - Show directory statistics")
    print("  set <option> <value>- Change terminal settings")
    print("  ai <query>          - Natural language command")
    print("  exit                - Exit the terminal")
    print("  help                - Show this help")
    print("\nTerminal settings:")
    for key, value in TERMINAL_SETTINGS.items():
        print(f"  {key}: {value}")

def show_history(args):
    """Shows command history."""
    limit = 10
    if args and args[0].isdigit():
        limit = int(args[0])
        
    start_idx = max(0, len(TERMINAL_HISTORY) - limit)
    for i, cmd in enumerate(TERMINAL_HISTORY[start_idx:], start=start_idx+1):
        print(f"{i}: {cmd}")

def change_theme(args):
    """Changes the terminal theme."""
    if not args:
        print("Available themes: minimal, dark, light, default")
        return
        
    theme = args[0].lower()
    if theme in ["minimal", "dark", "light", "default"]:
        TERMINAL_SETTINGS["theme"] = theme
        print(f"Theme changed to {theme}")
    else:
        print("Invalid theme. Available themes: minimal, dark, light, default")

def search_files(args):
    """Searches for files containing text."""
    if not args:
        print("search: missing search term")
        print("Usage: search <text>")
        return
        
    search_term = args[0]
    found = False
    
    for root, dirs, files in os.walk('.'):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                with open(file_path, 'r', errors='ignore') as f:
                    if search_term in f.read():
                        print(f"Found in: {file_path}")
                        found = True
            except:
                continue
                
    if not found:
        print(f"No files containing '{search_term}' were found.")

def show_directory_stats(args):
    """Shows statistics about the current directory."""
    path = args[0] if args else '.'
    
    try:
        total_files = 0
        total_dirs = 0
        total_size = 0
        
        for root, dirs, files in os.walk(path):
            total_dirs += len(dirs)
            for file in files:
                total_files += 1
                file_path = os.path.join(root, file)
                try:
                    total_size += os.path.getsize(file_path)
                except:
                    pass
                    
        print(f"Directory: {path}")
        print(f"Files: {total_files}")
        print(f"Subdirectories: {total_dirs}")
        print(f"Total size: {total_size} bytes ({total_size/1024:.2f} KB)")
        
    except Exception as e:
        print(f"\033[91mError getting stats: {e}\033[0m")

def handle_settings_command(cmd):
    """Handles settings commands."""
    parts = cmd.split()
    if len(parts) < 2:
        print("set: missing arguments")
        print("Usage: set <option> <value>")
        print("Available options:", list(TERMINAL_SETTINGS.keys()))
        return
        
    option = parts[0]
    value = ' '.join(parts[1:])
    
    if option in TERMINAL_SETTINGS:
        # Special handling for boolean values
        if option == "show_hidden":
            if value.lower() in ["true", "yes", "1"]:
                TERMINAL_SETTINGS[option] = True
            elif value.lower() in ["false", "no", "0"]:
                TERMINAL_SETTINGS[option] = False
            else:
                print("Value must be true or false")
                return
        else:
            TERMINAL_SETTINGS[option] = value
            
        print(f"Set {option} to {TERMINAL_SETTINGS[option]}")
    else:
        print(f"Unknown setting: {option}")
        print("Available options:", list(TERMINAL_SETTINGS.keys()))

def load_settings():
    """Loads terminal settings from file."""
    settings_file = os.path.expanduser("~/.codemate_terminal.json")
    if os.path.exists(settings_file):
        try:
            with open(settings_file, 'r') as f:
                loaded_settings = json.load(f)
                TERMINAL_SETTINGS.update(loaded_settings)
        except:
            pass

def save_settings():
    """Saves terminal settings to file."""
    settings_file = os.path.expanduser("~/.codemate_terminal.json")
    try:
        with open(settings_file, 'w') as f:
            json.dump(TERMINAL_SETTINGS, f)
    except:
        pass

if __name__ == "__main__":
    main()