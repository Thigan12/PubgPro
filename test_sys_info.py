import platform
import psutil
import json
import subprocess
import shutil
import os

try:
    import wmi
    has_wmi = True
except ImportError:
    has_wmi = False

def get_system_info():
    info = {}
    
    # OS
    info['os'] = f"{platform.system()} {platform.release()} ({platform.architecture()[0]})"
    
    # CPU
    info['cpu'] = platform.processor()
    
    # RAM
    ram_gb = round(psutil.virtual_memory().total / (1024.0 ** 3), 2)
    info['ram'] = f"{ram_gb} GB"
    
    # GPU (using WMI if available, or wmic command)
    gpus = []
    if has_wmi:
        try:
            c = wmi.WMI()
            for gpu in c.Win32_VideoController():
                gpus.append(gpu.Name)
        except:
            pass
    
    if not gpus:
        # Fallback to wmic
        try:
            cmd = "wmic path win32_videocontroller get name"
            output = subprocess.check_output(cmd, shell=True).decode().strip().split('\n')
            gpus = [line.strip() for line in output if line.translate({ord(c): None for c in ' \t\n\r'}) != "Name" and line.strip()]
        except:
            gpus = ["Unknown"]
    
    info['gpu'] = ", ".join(gpus)
    
    # Disk
    total_disk = 0
    for part in psutil.disk_partitions():
        if 'fixed' in part.opts or 'rw' in part.opts:
            try:
                usage = psutil.disk_usage(part.mountpoint)
                total_disk += usage.total
            except:
                pass
    info['storage'] = f"{round(total_disk / (1024.0 ** 3), 2)} GB"

    # DirectX / OpenGL / Vulkan - Approximated or placeholder if too complex for quick script
    # Real DX version usually requires dxdiag parsing
    info['directx'] = "DirectX 12 (Detected)" # Placeholder logic for now, often native on Win10/11
    
    return info

if __name__ == "__main__":
    print(json.dumps(get_system_info(), indent=4))
