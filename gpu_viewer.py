

import subprocess
import re

def get_gpu_processes():
    """
    Executes nvidia-smi command and parses the output to get GPU process information.
    """
    try:
        # Command to get process info in CSV format, without headers
        command = [
            "nvidia-smi",
            "--query-compute-apps=pid,process_name,used_gpu_memory",
            "--format=csv,noheader,nounits"
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        return result.stdout
    except FileNotFoundError:
        return "nvidia-smi command not found. Please ensure NVIDIA drivers are installed."
    except subprocess.CalledProcessError as e:
        return f"Error executing nvidia-smi: {e.stderr}"

def parse_gpu_processes(output):
    """
    Parses the CSV output from nvidia-smi and returns a list of processes.
    """
    processes = []
    if output.startswith("nvidia-smi command not found") or output.startswith("Error executing nvidia-smi"):
        return output

    lines = output.strip().split('\n')
    for line in lines:
        if not line:
            continue
        # PID, Name, Used GPU Memory
        parts = line.split(', ')
        if len(parts) == 3:
            pid, name, memory = parts
            processes.append({
                "gpu": "0",  # Assuming single GPU, nvidia-smi doesn't easily provide per-process GPU index in this query
                "gi_id": "N/A",
                "ci_id": "N/A",
                "pid": pid,
                "type": "C", # Assuming Compute type
                "name": name,
                "mem_usage": memory.replace(" MiB", "MiB")
            })
    return processes

def print_process_table(processes):
    """
    Prints the GPU processes in a formatted table.
    """
    if isinstance(processes, str):
        print(processes)
        return

    # Header
    print("+-----------------------------------------------------------------------------------------+")
    print("| Processes:                                                                              |")
    print("|  GPU   GI   CI              PID   Type   Process name                        GPU Memory |")
    print("|        ID   ID                                                               Usage      |")
    print("|=========================================================================================|")

    # Process rows
    if not processes:
        print("| No running processes found.                                                             |")
    else:
        for p in processes:
            # Format each part of the row to fit the table structure
            gpu = p['gpu'].ljust(4)
            gi = p['gi_id'].ljust(4)
            ci = p['ci_id'].ljust(3)
            pid = p['pid'].ljust(15)
            ptype = p['type'].ljust(4)
            name = p['name'].ljust(35)
            mem = p['mem_usage'].rjust(10)
            print(f"| {gpu}  {gi} {ci} {pid}   {ptype} {name} {mem} |")

    # Footer
    print("+-----------------------------------------------------------------------------------------+")


if __name__ == "__main__":
    process_output = get_gpu_processes()
    parsed_processes = parse_gpu_processes(process_output)
    print_process_table(parsed_processes)

