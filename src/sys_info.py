import platform
import psutil
import subprocess
import os

# Windows constant to prevent console window flickering
CREATE_NO_WINDOW = 0x08000000

try:
    import wmi
    has_wmi = True
except ImportError:
    has_wmi = False

class SystemInfo:
    _cache = None

    @staticmethod
    def get_info(force_refresh=False):
        if SystemInfo._cache and not force_refresh:
            return SystemInfo._cache
            
        info = {
            'os': "Unknown",
            'cpu': "Unknown",
            'ram': "Unknown",
            'gpu': "Unknown",
            'directx': "DirectX 12",
            'opengl': "4.6",
            'vulkan': "1.3",
            'gameloop': "Not Detected",
            'storage': "0 GB"
        }
        
        try:
            # OS
            info['os'] = f"{platform.system()} {platform.release()}"
            
            # CPU
            try:
                if has_wmi:
                    c = wmi.WMI()
                    cpu_name = c.Win32_Processor()[0].Name
                else:
                    cpu_name = platform.processor()
            except:
                cpu_name = platform.processor()
            
            if not cpu_name or "Intel64" in cpu_name or "AMD64" in cpu_name:
                try:
                    cmd = "wmic cpu get name"
                    output = subprocess.check_output(cmd, shell=True, creationflags=CREATE_NO_WINDOW).decode().strip().split('\n')
                    if len(output) > 1:
                        cpu_name = output[1].strip()
                except:
                    pass
            
            info['cpu'] = cpu_name
            
            # RAM
            ram_gb = round(psutil.virtual_memory().total / (1024.0 ** 3), 1)
            info['ram'] = f"{ram_gb} GB"
            
            # Storage (Only once)
            try:
                total_disk = 0
                for part in psutil.disk_partitions():
                    if 'fixed' in part.opts:
                        try:
                            usage = psutil.disk_usage(part.mountpoint)
                            total_disk += usage.total
                        except: pass
                info['storage'] = f"{round(total_disk / (1024.0 ** 3), 0)} GB"
            except: pass

            # GPU
            try:
                if has_wmi:
                    c = wmi.WMI()
                    info['gpu'] = c.Win32_VideoController()[0].Name
                else:
                    cmd = "wmic path win32_videocontroller get name"
                    output = subprocess.check_output(cmd, shell=True, creationflags=CREATE_NO_WINDOW).decode().strip().split('\n')
                    if len(output) > 1:
                        info['gpu'] = output[1].strip()
            except: pass
            
            # Gameloop Check
            import winreg
            gl_found = False
            for access_flag, bit_label in [(winreg.KEY_WOW64_64KEY, "64-bit"), (winreg.KEY_WOW64_32KEY, "32-bit")]:
                for root_key in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                    try:
                        with winreg.OpenKey(root_key, r"SOFTWARE\Tencent\MobileGamePC\UI", 0, winreg.KEY_READ | access_flag) as key:
                            info['gameloop'] = bit_label
                            gl_found = True
                            break
                    except: continue
                if gl_found: break
            
            if not gl_found:
                # Fallback for old installations or custom paths
                gl_paths = [
                    r"C:\Program Files\TxGameAssistant",
                    r"D:\Program Files\TxGameAssistant",
                    r"E:\Program Files\TxGameAssistant",
                    r"F:\Program Files\TxGameAssistant"
                ]
                for path in gl_paths:
                    if os.path.exists(path):
                        info['gameloop'] = "Installed (Detected)"
                        break
                    
        except Exception as e:
            print(f"Error gathering system info: {e}")
            
        SystemInfo._cache = info
        return info

    @staticmethod
    def get_dynamic_usage():
        """Only returns usage percentages, avoiding heavy work."""
        try:
            return {
                'cpu': psutil.cpu_percent(),
                'ram': psutil.virtual_memory().percent
            }
        except:
            return {'cpu': 0, 'ram': 0}
