import time
import os
import sys

try:
    from pynvml import *
except ImportError:
    print("Error: pynvml library not found.")
    print("Please install it using: pip install pynvml")
    sys.exit(1)

try:
    from colorama import init, Fore, Style
except ImportError:
    print("Error: colorama library not found.")
    print("Please install it using: pip install colorama")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("Error: requests library not found.")
    print("Please install it using: pip install requests")
    sys.exit(1)

# Initialize colorama for colored output
init(autoreset=True)

def clear_screen():
    """Clears the terminal screen."""
    # Check OS and use appropriate clear command
    os.system('cls' if os.name == 'nt' else 'clear')

def move_cursor_to_top():
    """Move cursor to top of terminal without clearing."""
    print('\033[H', end='')
    sys.stdout.flush()  # Ensure cursor movement is immediate

def print_line(text=""):
    """Clear the current line and print new text."""
    print(f'\033[2K{text}')
    sys.stdout.flush()  # Force flush output to ensure it displays immediately

def hide_cursor():
    """Hide the cursor."""
    print('\033[?25l', end='')
    sys.stdout.flush()

def show_cursor():
    """Show the cursor."""
    print('\033[?25h', end='')
    sys.stdout.flush()

def cleanup_display():
    """Clean up the display when exiting."""
    # Move cursor to top
    print('\033[H', end='')
    # Clear entire screen
    print('\033[2J', end='')
    # Show cursor
    print('\033[?25h', end='')
    sys.stdout.flush()
    print("Monitor stopped. Terminal cleared.")

def format_bytes(size_bytes):
    """Converts bytes to a readable format (GB)."""
    if size_bytes == 0:
        return "0 B"
    # Using 1024**3 for GiB which is standard for memory reporting
    size_gb = size_bytes / (1024**3)
    return f"{size_gb:.2f} GB"

def create_bar(percentage, width=30):
    """Creates a simple text-based progress bar."""
    filled_width = int(width * percentage / 100)
    bar = '█' * filled_width + '-' * (width - filled_width)

    # Add color based on usage
    if percentage < 50:
        color = Fore.GREEN
    elif percentage < 80:
        color = Fore.YELLOW
    else:
        color = Fore.RED

    return f"[{color}{bar}{Style.RESET_ALL}] {percentage:.1f}%"

def check_ollama_status():
    """Check if Ollama is running and get active model info."""
    try:
        # Check if Ollama is running by trying to connect to the API with shorter timeout
        response = requests.get("http://localhost:11434/api/ps", timeout=0.5)
        if response.status_code == 200:
            data = response.json()
            models = data.get("models", [])
            
            if models:
                # Get all running models
                active_models = []
                for model in models:
                    model_name = model.get("name", "Unknown")
                    active_models.append(model_name)
                return True, active_models
            else:
                return True, []  # Ollama is running but no models loaded
        else:
            return False, []
    except (requests.exceptions.RequestException, requests.exceptions.Timeout):
        return False, []

def main():
    try:
        # Initialize NVML library
        nvmlInit()
        print("NVML Initialized.")

        # Get number of devices (GPUs)
        device_count = nvmlDeviceGetCount()
        if device_count == 0:
            print(Fore.RED + "Error: No NVIDIA GPU detected.")
            nvmlShutdown()
            sys.exit(1)

        # --- Get handle for the first GPU (index 0) ---
        # You could loop here if you have multiple GPUs and want to display all
        gpu_index = 0
        handle = nvmlDeviceGetHandleByIndex(gpu_index)
        gpu_name = nvmlDeviceGetName(handle) # Get GPU Name

        print(f"Monitoring GPU {gpu_index}: {gpu_name}")
        time.sleep(1.5) # Give user time to read initialization messages

        # Clear screen once and hide cursor for smooth updates
        clear_screen()
        hide_cursor()

        while True:
            move_cursor_to_top()
            print_line()

            # --- Get Memory Info ---
            mem_info = nvmlDeviceGetMemoryInfo(handle)
            total_mem = mem_info.total
            used_mem = mem_info.used
            free_mem = mem_info.free # Or calculate: total_mem - used_mem

            # --- Calculate Usage ---
            if total_mem == 0: # Avoid division by zero if total is somehow 0
                usage_percent = 0
            else:
                usage_percent = (used_mem / total_mem) * 100

            # --- Get Utilization Rates (Optional Bonus) ---
            try:
                utilization = nvmlDeviceGetUtilizationRates(handle)
                gpu_util = utilization.gpu
                mem_util = utilization.memory # Memory Controller Utilization
            except NVMLError as error:
                # Older GPUs/drivers might not support this
                gpu_util = "N/A"
                mem_util = "N/A"

            # --- Get Temperature (Optional Bonus) ---
            try:
                temp = nvmlDeviceGetTemperature(handle, NVML_TEMPERATURE_GPU)
                temp_str = f"{temp}°C"
            except NVMLError as error:
                temp_str = "N/A"

            # --- Get Power Usage (Optional Bonus) ---
            try:
                power_usage_mw = nvmlDeviceGetPowerUsage(handle)
                power_usage_w = power_usage_mw / 1000.0 # Convert milliwatts to watts
                power_str = f"{power_usage_w:.1f} W"
            except NVMLError as error:
                # Some GPUs/drivers might not support this or return errors under certain conditions
                power_str = "N/A"

            # --- Get Ollama Status ---
            ollama_active, ollama_models = check_ollama_status()

            # --- Display Information ---
            print_line(f"{Fore.CYAN}{Style.BRIGHT}--- GPU VRAM Monitor ---{Style.RESET_ALL}")
            print_line(f"GPU Model:     {Fore.MAGENTA}{gpu_name}{Style.RESET_ALL}")
            print_line("-" * 24) # Separator

            print_line(f"VRAM Usage:")
            print_line(f"  Used:        {Fore.YELLOW}{format_bytes(used_mem)}{Style.RESET_ALL}")
            print_line(f"  Free:        {Fore.GREEN}{format_bytes(free_mem)}{Style.RESET_ALL}")
            print_line(f"  Total:       {Fore.BLUE}{format_bytes(total_mem)}{Style.RESET_ALL}")
            print_line(f"  Usage Bar:   {create_bar(usage_percent)}")

            print_line("-" * 24) # Separator
            print_line(f"GPU Util:      {Fore.RED}{gpu_util}{'%' if isinstance(gpu_util, int) else ''}{Style.RESET_ALL}")
            print_line(f"Mem Ctrl Util: {Fore.RED}{mem_util}{'%' if isinstance(mem_util, int) else ''}{Style.RESET_ALL}")
            print_line(f"Temperature:   {Fore.RED}{temp_str}{Style.RESET_ALL}")
            print_line(f"Power Draw:    {Fore.RED}{power_str}{Style.RESET_ALL}")

            print_line("-" * 24) # Separator
            print_line(f"Ollama Active: {Fore.GREEN if ollama_active else Fore.RED}{'True' if ollama_active else 'False'}{Style.RESET_ALL}")
            if ollama_active and ollama_models:
                if len(ollama_models) == 1:
                    print_line(f"Ollama Model:  {Fore.MAGENTA}{ollama_models[0]}{Style.RESET_ALL}")
                else:
                    print_line(f"Ollama Models: {Fore.MAGENTA}{', '.join(ollama_models)}{Style.RESET_ALL}")
            elif ollama_active and not ollama_models:
                print_line(f"Ollama Model:  {Fore.YELLOW}No model loaded{Style.RESET_ALL}")
            else:
                # Clear the line even if we're not printing anything for Ollama models
                print_line("")

            print_line("")
            print_line("(Press Ctrl+C to exit)")
            
            # Clear any remaining lines that might have old content
            for _ in range(3):
                print_line("")

            # Ensure all output is flushed to terminal immediately
            sys.stdout.flush()

            # --- Wait before next update ---
            time.sleep(0.5) # Update every 0.5 seconds

    except NVMLError as error:
        print(f"{Fore.RED}NVML Error: {error}{Style.RESET_ALL}")
        print("Ensure NVIDIA drivers are installed and up-to-date.")
        print("Try running this script with administrator privileges.")
    except KeyboardInterrupt:
        print("\nExiting monitor...")
        show_cursor()  # Show cursor before exiting
        cleanup_display()
    finally:
        # Always try to shut down NVML cleanly
        show_cursor()  # Ensure cursor is visible
        cleanup_display()  # Clean up display
        try:
            nvmlShutdown()
            print("NVML Shutdown.")
        except NameError:
            pass # NVML was never initialized if nvmlInit failed early
        except NVMLError:
            pass # Ignore shutdown errors if already in an error state

if __name__ == "__main__":
    main()
