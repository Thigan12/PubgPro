import os
import shutil
import subprocess
import sys
import winreg
import re
import ctypes
import xml.etree.ElementTree as ET
from shutil import copy
from time import sleep

import GPUtil
import adbutils
import psutil
import pythoncom
import tempfile
import winshell
import wmi
from PyQt5.QtCore import QSettings
from win32api import EnumDisplayDevices, EnumDisplaySettings
from win32com.client import Dispatch
from . import setup_logger

# Windows constant to prevent console window flickering
CREATE_NO_WINDOW = 0x08000000


class Settings:
    def __init__(self):
        self.settings = QSettings("Thigan Apps", "Pubg Pro")
        self.REG_PATH = r'SOFTWARE\Tencent\MobileGamePC'
        self.pubg_versions = {
            "com.tencent.ig": "PUBG Mobile Global",
            "com.vng.pubgmobile": "PUBG Mobile VN",
            "com.rekoo.pubgm": "PUBG Mobile TW",
            "com.pubg.krmobile": "PUBG Mobile KR",
            "com.pubg.imobile": "Battlegrounds Mobile India"}
        self.logger = setup_logger('error_logger', 'error.log')

    @staticmethod
    def kill_adb():
        """
        Kills the ADB (Android Debug Bridge) process if it is currently running.
        """
        try:
            # Using taskkill with 2>nul to suppress "process not found" errors
            subprocess.run('taskkill /f /im adb.exe >nul 2>&1', shell=True, creationflags=CREATE_NO_WINDOW)
            return True
        except Exception:
            # We don't log this as an error because it's common for ADB to not be running
            return False
        except subprocess.CalledProcessError:
            return False

    # Get Script Run Location
    @staticmethod
    def resource_path(relative_path):
        base_path = getattr(sys, '_MEIPASS', os.path.abspath('.'))
        return os.path.join(base_path, relative_path)


class Registry(Settings):
    def get_reg(self, name):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_READ) as registry_key:
                value, regtype = winreg.QueryValueEx(registry_key, name)
                return value
        except FileNotFoundError:
            return None

    @staticmethod
    def get_local_reg(name, path="AppMarket"):
        """
        Get the value of a registry key in the local machine.
        """
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                rf'SOFTWARE\WOW6432Node\Tencent\MobileGamePC\{path}') as registry_key:
                value, regtype = winreg.QueryValueEx(registry_key, name)
                return value
        except OSError:
            return None

    def set_dword(self, name, value):
        """
        Set the value of a DWORD in the Windows registry.
        """
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.REG_PATH) as registry_key:
                winreg.SetValueEx(registry_key, name, 0, winreg.REG_DWORD, int(value))
            return True
        except (WindowsError, ValueError):
            return False

    def set_string(self, name, value):
        """
        Set the value of a String in the Windows registry.
        """
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.REG_PATH) as registry_key:
                winreg.SetValueEx(registry_key, name, 0, winreg.REG_SZ, str(value))
            return True
        except WindowsError:
            return False


class Optimizer(Registry):

    def temp_cleaner(self):
        """
        Cleans temporary files and directories.

        Returns:
            bool: True if the function successfully cleans the temporary files and directories.
        """
        base_path = getattr(sys, '_MEIPASS', os.path.abspath('.'))

        def clear_files(directory):
            try:
                for root, dirs, files in os.walk(directory):
                    for name in files:
                        os.remove(os.path.join(root, name))
                    for name in dirs:
                        shutil.rmtree(os.path.join(root, name))
            except Exception:
                pass

        try:
            for folder in os.listdir(tempfile.gettempdir()):
                folder_path = os.path.join(tempfile.gettempdir(), folder)
                if folder_path != base_path:
                    if os.path.isdir(folder_path):
                        shutil.rmtree(folder_path, ignore_errors=True)
                    else:
                        try:
                            os.remove(folder_path)
                        except Exception:
                            pass
        except Exception:
            pass

        clear_files(r"C:\Windows\Temp")
        clear_files(os.path.expandvars(r'%windir%\Prefetch'))
        gameloop_ui_path = self.get_local_reg('InstallPath', path='UI')
        clear_files(os.path.join(gameloop_ui_path, 'ShaderCache'))

        return True

    def gameloop_settings(self):
        """
        Generates the game loop settings based on the system's hardware specifications.
        """

        def make_scale(value, low=False):
            for version_key in self.pubg_versions.keys():
                content_scale_key = f"{version_key}_ContentScale"
                render_quality_key = f"{version_key}_RenderQuality"
                fps_level_key = f"{version_key}_FPSLevel"

                reg_content_scale = self.get_reg(content_scale_key)
                if reg_content_scale is not None:
                    self.set_dword(content_scale_key, value)

                reg_fps_level = self.get_reg(fps_level_key)
                if reg_fps_level is not None:
                    self.set_dword(fps_level_key, 0)

                reg_render_quality = self.get_reg(render_quality_key)
                if reg_render_quality is not None:
                    render_value = value
                    if low:
                        # value = 0
                        render_value = 2
                    elif value == 1:
                        render_value = 2
                    self.set_dword(render_quality_key, render_value)

        ram_value = round((int(75) * psutil.virtual_memory().total / (1024 ** 3)) / 100) * 1024
        ram_value = min(ram_value, (8 * 1024))

        cpu_value = round((int(75) * psutil.cpu_count(logical=False)) / 100)
        cpu_value = min(cpu_value, 8)

        dc = EnumDisplayDevices(None, 0, 0)
        settings = EnumDisplaySettings(dc.DeviceName, -1)
        refresh_rate = settings.DisplayFrequency
        self.set_dword("VSyncEnabled", 1 if refresh_rate < 89 else 0)

        gpu = GPUtil.getGPUs()[0] if GPUtil.getGPUs() else None
        if gpu:
            gpu_memory = int(gpu.memoryTotal / 1024)
            self.set_dword("SetGraphicsCard", 1)
            if gpu_memory < 4:
                self.set_dword("VMDPI", 240)
                self.set_dword("FxaaQuality", 0)

                if gpu_memory <= 2:
                    self.set_dword("LocalShaderCacheEnabled", 0)
                    self.set_dword("ShaderCacheEnabled", 0)
                    make_scale(1, low=True)
                else:
                    self.set_dword("LocalShaderCacheEnabled", 1)
                    self.set_dword("ShaderCacheEnabled", 1)
                    make_scale(1)

            elif gpu_memory < 8 and cpu_value <= 4:
                self.set_dword("LocalShaderCacheEnabled", 1)
                self.set_dword("ShaderCacheEnabled", 1)
                self.set_dword("VMDPI", 480)
                self.set_dword("FxaaQuality", 2 if cpu_value == 4 else 1)
                make_scale(1)
            else:
                self.set_dword("LocalShaderCacheEnabled", 1)
                self.set_dword("ShaderCacheEnabled", 1)
                self.set_dword("VMDPI", 480)
                self.set_dword("FxaaQuality", 2)
                make_scale(2)

            self.set_dword("GraphicsCardEnabled", 1)

        else:
            self.set_dword("GraphicsCardEnabled", 0)
            self.set_dword("LocalShaderCacheEnabled", 0)
            self.set_dword("ShaderCacheEnabled", 0)
            self.set_dword("VMDPI", 240)
            self.set_dword("FxaaQuality", 0)
            make_scale(1, low=True)

        self.set_dword("ForceDirectX", 1)
        self.set_dword("RenderOptimizeEnabled", 1)
        self.set_dword("AdbDisable", 0)
        self.set_dword("VMMemorySizeInMB", ram_value)
        self.set_dword("VMCpuCount", cpu_value)

    def apply_manual_gameloop_settings(self, engine, memory, cpu, resolution, dpi, model_name, model_type, refresh_rate, render_quality, root_mode, anti_aliasing, vsync, render_opt, independent_gpu, astc):
        """
        Applies manually selected Gameloop settings to the registry.
        """
        # Engine
        # 0: Auto, 1: OpenGL+, 2: DirectX+, 4: Vulkan
        if engine == "OpenGL+":
            self.set_dword("EngineType", 1) 
            self.set_dword("SmartMode", 0)
            self.set_dword("ForceDirectX", 0)
        elif engine == "DirectX+":
            self.set_dword("EngineType", 2)
            self.set_dword("SmartMode", 0)
            self.set_dword("ForceDirectX", 1)
        elif engine == "Vulkan":
            self.set_dword("EngineType", 4)
            self.set_dword("SmartMode", 0)
            self.set_dword("ForceDirectX", 0)
        else: # Auto
            self.set_dword("EngineType", 0)
            self.set_dword("SmartMode", 1)
        
        # Memory
        if memory != "Auto":
            mem_val = int(memory.replace("MB", ""))
            self.set_dword("VMMemorySizeInMB", mem_val)
        else:
             ram_value = round((int(50) * psutil.virtual_memory().total / (1024 ** 3)) / 100) * 1024
             self.set_dword("VMMemorySizeInMB", int(ram_value))

        # CPU
        if cpu != "Auto":
            cpu_val = int(cpu.split(" ")[0])
            self.set_dword("VMCpuCount", cpu_val)
        else:
             cpu_value = round((int(50) * psutil.cpu_count(logical=False)) / 100)
             self.set_dword("VMCpuCount", int(cpu_value))

        # Resolution (Handling Typable Input)
        if resolution and "x" in resolution.lower():
            try:
                width, height = map(int, resolution.lower().split("x"))
                self.set_dword("VMResWidth", width)
                self.set_dword("VMResHeight", height)
            except:
                pass 

        # DPI
        if dpi:
            self.set_dword("VMDPI", int(dpi))

        # Refresh Rate (FPSLevel)
        if refresh_rate:
            fps = int(refresh_rate.split(" ")[0])
            self.set_dword("FPSLevel", fps)

        # Render Quality
        quality_map = {"Auto": 0, "Smooth": 1, "Balanced": 2, "HD": 3}
        if render_quality in quality_map:
            self.set_dword("RenderQuality", quality_map[render_quality])

        # Model Info (MobileManufacturer / MobileModel)
        if model_name:
            self.set_string("MobileManufacturer", model_name)
        if model_type:
            self.set_string("MobileModel", model_type)

        # New: Root Mode
        if root_mode:
            self.set_dword("RootRights", 1 if root_mode == "Enable" else 0)

        # New: Anti-Aliasing
        aa_map = {"Close": 0, "Balanced": 1, "Ultra": 2}
        if anti_aliasing in aa_map:
            self.set_dword("AntiAliasing", aa_map[anti_aliasing])

        # New: VSync
        if vsync:
            self.set_dword("VSyncEnabled", 1 if vsync == "Enable" else 0)
            self.set_dword("VerticalSync", 1 if vsync == "Enable" else 0)

        # New: Render Optimization
        if render_opt:
            self.set_dword("RenderOptimizeEnabled", 1 if render_opt == "Enable" else 0)

        # New: Independent Graphics
        if independent_gpu:
            enabled = 1 if independent_gpu == "Enable" else 0
            self.set_dword("IndependentGraphics", enabled)
            self.set_dword("GraphicsCardEnabled", enabled)
            self.set_dword("SetGraphicsCard", enabled)

        # New: ASTC Texture
        if astc:
            self.set_dword("AstcTextureEnabled", 1 if astc == "Enable" else 0)

        return True

    def create_game_shortcut(self, game_name):
        """Wrapper for gen_game_icon to create a desktop shortcut."""
        if hasattr(self, 'gen_game_icon'):
            self.gen_game_icon(game_name)
        else:
            # Fallback if gen_game_icon is not available in the current context
            pass

    def kill_gameloop_processes(self):
        """Wrapper for kill_gameloop."""
        return self.kill_gameloop()

    def change_dns(self, dns1, dns2, dns_v6=None):
        """Wrapper for change_dns_servers with IPv6 support."""
        return self.change_dns_servers([dns1, dns2], dns_v6)

    def fix_fps_drops(self):
        """Perform advanced Windows registry tweaks to prevent FPS drops and stuttering."""
        try:
            # 1. System Responsiveness (0 = Best for gaming)
            self._write_reg_with_cmd(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", "0", "REG_DWORD")
            
            # 2. Network Throttling (Disabled for gaming)
            self._write_reg_with_cmd(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", "4294967295", "REG_DWORD")
            
            # 3. GameLoop Priority Setup
            self.optimize_gameloop_registry()
            
            # 4. Set High Performance Power Plan
            subprocess.run(["powercfg", "/setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            
            # 5. Disable Game DVR (Known to cause stutters)
            self._write_reg_with_cmd(r"HKEY_CURRENT_USER\System\GameConfigStore", "GameDVR_Enabled", "0", "REG_DWORD")
            
            return True
        except:
            return False

    def _write_reg_with_cmd(self, key, value_name, value, vtype="REG_DWORD"):
        """Safety helper for writing registry via system command."""
        try:
            subprocess.run(['reg', 'add', key, '/v', value_name, '/t', vtype, '/d', value, '/f'], 
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        except:
            pass

    def get_gameloop_settings_dict(self):
        """
        Reads current Gameloop settings from registry and returns a dictionary.
        """
        res = {}
        # Engines
        res["EngineType"] = self.get_reg("EngineType")
        if res["EngineType"] is None:
            res["EngineType"] = self.get_reg("EnigneType")
            
        res["SmartMode"] = self.get_reg("SmartMode")
        res["ForceDirectX"] = self.get_reg("ForceDirectX")
        res["VMMemorySizeInMB"] = self.get_reg("VMMemorySizeInMB")
        res["VMCpuCount"] = self.get_reg("VMCpuCount")
        res["VMResWidth"] = self.get_reg("VMResWidth")
        res["VMResHeight"] = self.get_reg("VMResHeight")
        res["VMDPI"] = self.get_reg("VMDPI")
        res["FPSLevel"] = self.get_reg("FPSLevel")
        res["RenderQuality"] = self.get_reg("RenderQuality")
        res["MobileManufacturer"] = self.get_reg("MobileManufacturer")
        res["MobileModel"] = self.get_reg("MobileModel")
        res["RootRights"] = self.get_reg("RootRights")
        res["AntiAliasing"] = self.get_reg("AntiAliasing")
        res["VerticalSync"] = self.get_reg("VerticalSync")
        if res["VerticalSync"] is None:
            res["VerticalSync"] = self.get_reg("VSyncEnabled")
        res["RenderOptimizeEnabled"] = self.get_reg("RenderOptimizeEnabled")
        res["IndependentGraphics"] = self.get_reg("IndependentGraphics")
        res["AstcTextureEnabled"] = self.get_reg("AstcTextureEnabled")
        
        return res

    def add_to_windows_defender_exclusion(self):
        """
        Adds the directory of the game loop to the Windows Defender exclusion list.
        """
        try:
            gameloop_path = os.path.dirname(self.get_local_reg("InstallPath"))
            command = ["powershell", "-Command", f"Add-MpPreference -ExclusionPath '{gameloop_path}' -Force"]
            subprocess.call(command, creationflags=CREATE_NO_WINDOW)
        except Exception:
            return False
        return True

    def optimize_gameloop_registry(self):
        try:
            install_path = self.get_local_reg("InstallPath", path="UI")
            registry_keys = [
                'AndroidEmulator.exe',
                'AndroidEmulatorEn.exe',
                'AndroidEmulatorEx.exe',
                'aow_exe.exe',
            ]
            base_key = r'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options'
            value_name = 'CpuPriorityClass'
            value_data = '3'

            for key in registry_keys:
                full_key = fr"{base_key}\{key}\PerfOptions"
                command = [
                    'reg', 'ADD', full_key,
                    '/v', value_name,
                    '/t', 'REG_DWORD',
                    '/d', value_data,
                    '/f'
                ]
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)

            registry_entries = [
                (
                    r'HKEY_CURRENT_USER\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers',
                    '~ DISABLEDXMAXIMIZEDWINDOWEDMODE HIGHDPIAWARE'
                ),
                (
                    r'HKEY_CURRENT_USER\SOFTWARE\Microsoft\DirectX\UserGpuPreferences',
                    'GpuPreference=2;'
                )
            ]

            commands = [
                [
                    'reg', 'ADD', registry_key,
                    '/v', fr'{install_path}\{exe_key}',
                    '/t', 'REG_SZ',
                    '/d', value,
                    '/f'
                ]
                for registry_key, value in registry_entries
                for exe_key in registry_keys
            ]

            for command in commands:
                subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        except Exception as e:
            self.logger.error(f"Exception occurred: {str(e)}", exc_info=True)

    def optimize_for_nvidia(self):
        def change_nvidia_profile():
            gameloop_ui_path = self.get_local_reg("InstallPath", path="UI").replace("\\", "/")

            tree = ET.parse(nvidia_profile_path, parser=ET.XMLParser(encoding='utf-16'))
            root = tree.getroot()

            profilename = root.find('.//ProfileName')
            executeables = root.find('.//Executeables')
            path_elem = executeables.find('string')

            path_elem.text = f"{gameloop_ui_path}/androidemulatoren.exe".lower()
            profilename.text = path_elem.text.replace('/', '\\')

            gpu = GPUtil.getGPUs()[0] if GPUtil.getGPUs() else None

            filter_setting = tree.find(".//ProfileSetting[SettingNameInfo='Enable FXAA']")
            if gpu and gpu.memoryTotal / 1024 < 3:
                filter_setting.find('SettingValue').text = '0'
            else:
                filter_setting.find('SettingValue').text = '1'

            tree.write(nvidia_profile_path, encoding='utf-16')

        try:
            nvidia_profile_path = self.resource_path("assets/pubgpro.nip")

            def is_gpu_nvidia() -> bool:
                try:
                    gpu_provider = wmi.WMI().Win32_VideoController()[0].AdapterCompatibility
                    return "NVIDIA" in gpu_provider
                except:
                    return False

            if is_gpu_nvidia():
                change_nvidia_profile()

                args = [
                    self.resource_path("assets/nvidiaProfileInspector.exe"),
                    nvidia_profile_path,
                    "-silent"
                ]
                subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=CREATE_NO_WINDOW)
        except Exception as e:
            self.logger.error(f"Exception occurred: {str(e)}", exc_info=True)

    @staticmethod
    def kill_gameloop():
        """
        Aggressively kills all processes and services related to Gameloop.
        Targets Chinese (Tencent Mobile Game Assistant) and International components.
        """
        # 1. Stop persistent Services first
        services = ["QMEmulatorService"]
        for service in services:
            subprocess.run(['net', 'stop', service, '/y'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['sc', 'stop', service], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)

        # 2. Comprehensive list of Gameloop / Tencent processes
        processes_to_kill = [
            'aow_exe.exe', 'AOWProc.exe', 'AndroidEmulatorEn.exe', 'AndroidEmulator.exe',
            'AndroidEmulatorEx.exe', 'TBSWebRenderer.exe', 'syzs_dl_svr.exe', 'AppMarket.exe',
            'QMEmulatorService.exe', 'RuntimeBroker.exe', 'GameLoader.exe', 'TSettingCenter.exe',
            'Auxillary.exe', 'TP3Helper.exe', 'tp3helper.dat', 'GameDownload.exe',
            'TencentBus.exe', 'Synergy.exe', 'Tencentdl.exe', 'UI.exe', 'TxGameAssistant.exe',
            'X64Renderer.exe', 'VBoxHeadless.exe', 'VirtualBox.exe', 'ProjectTitan.exe',
            'TencentLink.exe', 'TencentVideo.exe', 'TencentCommon.exe'
        ]

        processes_killed = 0

        # Kill by Name
        for process in processes_to_kill:
            result = subprocess.run(['taskkill', '/F', '/IM', process, '/T'], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            if result.returncode == 0:
                processes_killed += 1
        
        # Aggressive wildcard kill for Tencent related processes (Handle Chinese version names)
        # Using powershell to find any process with 'Tencent' or 'Gameloop' in its description
        try:
            cmd = "Get-Process | Where-Object { $_.MainWindowTitle -match '腾讯' -or $_.Name -match 'AndroidEmulator' -or $_.Name -match 'Tencent' } | Stop-Process -Force"
            subprocess.run(["powershell", "-Command", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
        except:
            pass

        return processes_killed >= 1

    def restart_gameloop(self):
        """
        Restarts Gameloop by launching AppMarket.exe from discovered paths.
        """
        try:
            # 1. Try path from Registry (AppMarket key)
            reg_path = self.get_local_reg("InstallPath", path="AppMarket")
            
            # 2. Try path from Registry (UI key) as fallback
            ui_path = self.get_local_reg("InstallPath", path="UI")
            alt_reg_path = None
            if ui_path:
                alt_reg_path = os.path.join(os.path.dirname(str(ui_path)), "AppMarket")

            # List of potential installation directories to search
            search_dirs = [
                reg_path,
                alt_reg_path,
                r"C:\Temp\TxGameAssistant\AppMarket",
                r"C:\Program Files\TxGameAssistant\AppMarket",
                r"D:\TxGameAssistant\AppMarket",
                r"E:\TxGameAssistant\AppMarket",
                r"F:\TxGameAssistant\AppMarket",
                r"D:\Program Files\TxGameAssistant\AppMarket",
                r"C:\Program Files (x86)\TxGameAssistant\AppMarket"
            ]

            for directory in search_dirs:
                if directory and os.path.isdir(str(directory)):
                    app_market = os.path.join(str(directory), "AppMarket.exe")
                    if os.path.exists(app_market):
                        # os.startfile is best for Windows GUI applications
                        os.startfile(app_market)
                        return True

            self.logger.warning("AppMarket.exe not found in any common locations.")
        except Exception as e:
            self.logger.error(f"Failed to restart Gameloop: {e}")
        return False

    def find_gameloop_path(self):
        """Discovers the Gameloop root installation directory."""
        # Check UI path from registry
        ui_path = self.get_local_reg('InstallPath', path='UI')
        if ui_path and os.path.exists(ui_path):
            return os.path.dirname(str(ui_path))
            
        # Common search paths
        search_roots = ["C:\\", "D:\\", "E:\\", "F:\\", "G:\\"]
        for root in search_roots:
            p = os.path.join(root, "TxGameAssistant")
            if os.path.exists(p):
                return p
        return None

    def purge_gameloop_logs(self):
        """Purges huge log files from Gameloop directories."""
        gl_path = self.find_gameloop_path()
        if not gl_path: 
            return False
            
        log_dirs = [
            os.path.join(gl_path, "AppMarket", "Logs"),
            os.path.join(gl_path, "ui", "Logs"),
            os.path.join(gl_path, "vdl", "Logs"),
            os.path.join(gl_path, "pdl", "Logs")
        ]
        
        for log_dir in log_dirs:
            if os.path.exists(log_dir):
                try:
                    shutil.rmtree(log_dir, ignore_errors=True)
                    os.makedirs(log_dir, exist_ok=True)
                except:
                    continue
        return True

    def set_emulator_priority_high(self):
        """Sets the priority of all Gameloop processes to High."""
        target_procs = ["AndroidEmulator.exe", "AndroidEmulatorEn.exe", "aow_exe.exe", "AndroidEmulatorEx.exe"]
        count = 0
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'] in target_procs:
                    proc.nice(psutil.HIGH_PRIORITY_CLASS)
                    count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return count > 0

    def unlock_ultimate_performance(self):
        """Unlocks and activates the Ultimate Performance power plan."""
        try:
            # Unlock the scheme
            cmd_unlock = "powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61"
            res = subprocess.run(cmd_unlock, shell=True, capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
            
            # Find the GUID of the Ultimate plan
            guid_match = re.search(r"GUID: ([\w-]+)", res.stdout)
            if guid_match:
                guid = guid_match.group(1)
                subprocess.run(f"powercfg /setactive {guid}", shell=True, creationflags=CREATE_NO_WINDOW)
                return True
            else:
                # If already exists, just set it active using the known GUID
                subprocess.run("powercfg /setactive e9a42b02-d5df-448d-aa00-03f14749eb61", shell=True, creationflags=CREATE_NO_WINDOW, stdout=subprocess.DEVNULL)
                return True
        except:
            return False

    def flush_dns_cache(self):
        """Flushes DNS cache and resets winsock for network stability."""
        try:
            subprocess.run(['ipconfig', '/flushdns'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['netsh', 'winsock', 'reset'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            return True
        except:
            return False


    @staticmethod
    def change_dns_servers(dns_servers_ipv4, dns_servers_ipv6=None):
        """
        Advanced DNS Changer:
        1. Language-independent adapter detection via PowerShell.
        2. Support for both IPv4 and IPv6 to prevent DNS leaks.
        3. Multi-layer application (PowerShell -> netsh -> WMI).
        """
        success = False
        try:
            # Prepare PowerShell script for robust application
            # We target all active (Up) and non-tunneling adapters
            ps_cmd = "$adapters = Get-NetAdapter | Where-Object { $_.Status -eq 'Up' -and $_.InterfaceDescription -notmatch 'Virtual' -and $_.InterfaceDescription -notmatch 'Tunnel' };"
            
            # IPv4 Application
            v4_list = ",".join([f"'{d}'" for d in dns_servers_ipv4])
            ps_cmd += f"foreach ($adapter in $adapters) {{ Set-DnsClientServerAddress -InterfaceIndex $adapter.InterfaceIndex -ServerAddresses ({v4_list}) -ErrorAction SilentlyContinue; }};"
            
            # IPv6 Application (If provided)
            if dns_servers_ipv6:
                v6_list = ",".join([f"'{d}'" for d in dns_servers_ipv6])
                ps_cmd += f"foreach ($adapter in $adapters) {{ Set-DnsClientServerAddress -InterfaceIndex $adapter.InterfaceIndex -ServerAddresses ({v6_list}) -ErrorAction SilentlyContinue; }};"
            
            subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, creationflags=CREATE_NO_WINDOW)
            success = True
        except Exception:
            pass

        # Fallback to Netsh (Legendary method for older Windows compatibility)
        try:
            # We get interfaces by Index to avoid language strings like "Connected/معصل/Connecté"
            output = subprocess.check_output(['netsh', 'interface', 'ipv4', 'show', 'interfaces'], encoding='cp437', creationflags=CREATE_NO_WINDOW)
            for line in output.splitlines():
                if "connected" in line.lower() or "connected" in line: # Fallback to common term
                    parts = line.split()
                    if len(parts) >= 4:
                        idx = parts[0]
                        subprocess.run(f'netsh interface ipv4 set dns name={idx} static {dns_servers_ipv4[0]}', shell=True, creationflags=CREATE_NO_WINDOW)
                        if len(dns_servers_ipv4) > 1:
                            subprocess.run(f'netsh interface ipv4 add dns name={idx} {dns_servers_ipv4[1]} index=2', shell=True, creationflags=CREATE_NO_WINDOW)
            success = True
        except:
            pass

        # Flush DNS
        subprocess.run(['ipconfig', '/flushdns'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True, creationflags=CREATE_NO_WINDOW)
        return success

    def ipad_layout_settings(self, reset=False):
        """
        Modify the layout of the XML file based on the edited values.

        Parameters:
            reset (bool): If True, the XML file will be reset to its original state by copying the backup file. If False, the layout will be modified based on the edited values.
        """
        appdata_folder = os.getenv('APPDATA')
        keymap_folder = os.path.join(appdata_folder, 'AndroidTbox')
        original_file = os.path.join(keymap_folder, 'TVM_100.xml')
        backup_file = os.path.join(keymap_folder, 'TVM_100.xml.pubgprobackup')

        def set_keymap_layout():
            """
            Modify the layout of the XML file based on the edited values.
            """

            def update_xml(ipad_keymap):
                with open(original_file, 'r', encoding='utf-8') as file:
                    xml_code = file.read()

                root = ET.fromstring(f'<root>{xml_code}</root>')
                for pubg_version in self.pubg_versions:
                    if root.find(f".//Item[@ApkName='{pubg_version}']") is not None:
                        for query, values in ipad_keymap.items():
                            for button_name, switches in values.items():
                                for switch_name, points in switches.items():
                                    item_elem = root.find(f".//Item[@ApkName='{pubg_version}'].//KeyMapMode[@Name='{query}']")
                                    if item_elem is not None:
                                        key_mapping_ex = item_elem.find(f'.//KeyMappingEx[@ItemName="{button_name}"]')
                                        key_mapping = item_elem.find(f'.//KeyMapping[@ItemName="{button_name}"]')
                                        if key_mapping_ex is not None:
                                            if key_mapping_ex.findall(f'.//SwitchOperation[@EnablePositionSwitch]'):
                                                old_x, old_x2 = None, None
                                                for (new_y1, new_y2), point_val in zip(points, key_mapping_ex.findall(
                                                        f'.//SwitchOperation[@Description="{switch_name}"]')):
                                                    texture, points = point_val.get(f'EnablePositionSwitch').split(":")
                                                    x1, y1, x2, y2 = points.split(",")
                                                    old_x = x1 if old_x is None else old_x
                                                    old_x2 = x2 if old_x2 is None else old_x2
                                                    point_val.set('EnablePositionSwitch',
                                                                  f'{texture}:{old_x},{new_y1},{old_x2},{new_y2}')
                                            else:
                                                for _ in key_mapping_ex.findall(
                                                        f'.//SwitchOperation[@EnableSwitch="{switch_name}"]'):
                                                    if len(key_mapping_ex.findall(".//Point") or key_mapping_ex.findall(
                                                            ".//DriveKey") or key_mapping_ex.findall(
                                                        ".//SwitchOperation")) < len(
                                                        points):
                                                        zz = key_mapping_ex.findall(".//Point")
                                                        for _ in range(len(points) - len(zz)):
                                                            zz.append(ET.Element("Point"))
                                                    else:
                                                        zz = key_mapping_ex.findall(".//Point")

                                                    for (x, y), point_val in zip(points, (
                                                            zz or key_mapping_ex.findall(
                                                        ".//DriveKey") or key_mapping_ex.findall(
                                                        f'.//SwitchOperation[@EnableSwitch="{switch_name}"]'))):
                                                        # if main_value is not None:
                                                        if button_name == "Click with Scroll Wheel" and switch_name == "Backpage":
                                                            key_mapping_ex.set('Click_X', str(float(x) + 0.1))
                                                            key_mapping_ex.set('Click_Y', str(y))

                                                        key_mapping_ex.set('Point_X', str(x))
                                                        key_mapping_ex.set('Point_Y', str(y))

                                                        if point_val.get('Point_X') is not None:
                                                            point_val.set('Point_X', str(x))
                                                            point_val.set('Point_Y', str(y))
                                        elif key_mapping is not None:
                                            try:
                                                x, y = points
                                            except ValueError:
                                                print(switch_name, points, "Wrong format")
                                                modified_xml_code = ET.tostring(root, encoding='utf-8').decode('utf-8')
                                                return modified_xml_code.replace("<root>", "").replace("</root>", "")
                                            if key_mapping.get('Point_X') is not None:
                                                key_mapping.set('Point_X', str(x))
                                                key_mapping.set('Point_Y', str(y))

                                            if isinstance(points, list):
                                                for (x, y), point_element in zip(points, key_mapping.findall(
                                                        f'.//SwitchOperation[@EnableSwitch="{switch_name}"]')):
                                                    point_element.set('Point_X', str(x))
                                                    point_element.set('Point_Y', str(y))
                                            else:
                                                for point_element in key_mapping.findall(
                                                        f'.//SwitchOperation[@EnableSwitch="{switch_name}"]'):
                                                    point_element.set('Point_X', str(x))
                                                    point_element.set('Point_Y', str(y))
                # print(ET.tostring(root, encoding='utf-8').decode('utf-8')[6:-7])
                with open(original_file, 'w', encoding='utf-8') as file:
                    file.write(ET.tostring(root, encoding='utf-8').decode('utf-8')[6:-7])

            ipad_keymap_values = {
                "Smart 720P": {
                    "B": {"Reload": [("0.537234", "0.880567"), ("0.406535", "0.880567")]},  # Main
                    "3": {"Jump": ("0.613222", "0.880567"), "GetOutCar": ("0.613222", "0.880567")},  # Main
                    "F3": {"SetUp": [("0.768997", "0.163968"), ("0.896657", "0.270243")]},
                    "F2": {"SetUp": [("0.781155", "0.144737"), ("0.960486", "0.270243")]},  # Main 2 >> 1
                    "Space": {"Jump": ("0.962006", "0.762146"), "Climb": ("0.962006", "0.762146"),
                              "Whistle": [("0.911094", "0.660931"), ("0.063070", "0.747976")],
                              "DriveMode1|DriveSpeed": ("0.063070", "0.747976"),
                              "DriveMode1|DriveSpeedPress": ("0.063070", "0.747976"),
                              "SwimUp": ("0.835106", "0.701417"), "SwimmingUp": ("0.835106", "0.701417"), },
                    "Shift": {"DriveMode1|DriveSpeed": ("0.076748", "0.555668"),
                              "DriveMode1|DriveSpeedPress": ("0.076748", "0.555668")},
                    "Right Click": {"Sniper": ("0.962006", "0.638664"), "Sniper2": ("0.962006", "0.638664"),
                                    "Reload": ("0.962006", "0.638664")},  # Main
                    "Z": {"Fall": ("0.942249", "0.949393"), "CancelFall": ("0.942249", "0.949393")},  # Main
                    "E": {"Sideways": ("0.221884", "0.522267"), "SidewaysCancel": ("0.221884", "0.522267"),
                          "Moto": ("0.806991", "0.637652"), "Moto2": ("0.806991", "0.637652")},  # Main
                    "Q": {"Sideways": ("0.141337", "0.520243"), "SidewaysCancel": ("0.141337", "0.520243"),
                          "Moto": ("0.713526", "0.635628"), "Moto2": ("0.713526", "0.635628")},
                    "Y": {"SetUp": [("0.794833", "0.161943"), ("0.753040", "0.161943"), ("0.844985", "0.157895")]},
                    "T": {"SetUp": [("0.780395", "0.092105"), ("0.732523", "0.092105"), ("0.847264", "0.097166")]},
                    "Alt": {"Eye": [("0.776596", "0.232794")]},
                    "Drive": {"DriveMode1": (("0.673252", "0.765182"), ("0.834347", "0.765182"),
                                             ("0.164894", "0.644737"), ("0.164894", "0.826923"))},  # ADWS
                    "F": {"Pickup|NineBlock": ("0.144377", "0.683198"), "Pickup|SixBlock": ("0.341945", "0.682186"),
                          "Pickup|XBtn": ("0.319909", "0.281377"), "Pickup": ("0.658055", "0.281377"),
                          "Pickup|SkyBoxFlag|XBtn": ("0.144377", "0.683198")},
                    "G": {"Pickup|NineBlock": ("0.303191", "0.683198"), "Pickup|SixBlock": ("0.484043", "0.682186"),
                          "Pickup|XBtn": ("0.319909", "0.354251"), "Pickup": ("0.658055", "0.354251"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.303191", "0.683198"),
                          "Whistle": ("0.954407", "0.771255"),
                          "OutCarShoot": ("0.954407", "0.683198"), "OutCarShoot2": ("0.954407", "0.771255")},
                    "H": {"Pickup|NineBlock": ("0.144377", "0.769231"), "Pickup|SixBlock": ("0.649696", "0.682186"),
                          "Pickup|XBtn": ("0.319909", "0.429150"), "Pickup": ("0.658055", "0.429150"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.144377", "0.769231")},
                    "Slide with Scroll Wheel": {"Pickup": [("0.658055", "0.374251")],
                                                "Pickup|XBtn": [("0.319909", "0.374251")],
                                                "Pickup|XBtn|SkyBoxFlag": [("0.319909", "0.723198")],
                                                "Pickup|SkyBoxFlag": [("0.658055", "0.723198")]},
                    "4": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "5": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "6": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "X": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "7": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "8": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "9": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                    "0": {"GrenadeArrowUp": [("0.863750", "0.926667"), ("0.202847", "0.863750")]},
                },
                "Smart 1080P": {
                    "B": {"Reload": [("0.542969", "0.910751"), ("0.437500", "0.910751")]},  # Main
                    "3": {"Jump": ("0.584347", "0.913793"), "GetOutCar": ("0.584347", "0.913793")},  # Main
                    "F3": {"SetUp": [("0.838146", "0.100406"), ("0.924012", "0.193712")]},
                    "F2": {"SetUp": [("0.838146", "0.100406"), ("0.971884", "0.193712")]},  # Main 2 >> 1
                    "Space": {"Jump": ("0.969605", "0.834686"), "Climb": ("0.969605", "0.834686"),
                              "Whistle": [("0.934650", "0.764706"), ("0.049392", "0.823529")],
                              "DriveMode1|DriveSpeed": ("0.049392", "0.823529"),
                              "DriveMode1|DriveSpeedPress": ("0.049392", "0.823529"),
                              "SwimUp": ("0.879518", "0.759036"), "SwimmingUp": ("0.879518", "0.759036"), },
                    "Shift": {"DriveMode1|DriveSpeed": ("0.053951", "0.683570"),
                              "DriveMode1|DriveSpeedPress": ("0.053951", "0.683570")},
                    "Right Click": {"Sniper": ("0.971125", "0.746450"), "Sniper2": ("0.971125", "0.746450"),
                                    "Reload": ("0.971125", "0.746450")},  # Main
                    "Z": {"Fall": ("0.961246", "0.967546"), "CancelFall": ("0.961246", "0.967546")},  # Main
                    "E": {"Sideways": ("0.155775", "0.658215"), "SidewaysCancel": ("0.155775", "0.658215"),
                          "Moto": ("0.857903", "0.738337"), "Moto2": ("0.857903", "0.738337")},  # Main
                    "Q": {"Sideways": ("0.101064", "0.656187"), "SidewaysCancel": ("0.101064", "0.656187"),
                          "Moto": ("0.791793", "0.736308"), "Moto2": ("0.791793", "0.736308")},
                    "Y": {"SetUp": [("0.852584", "0.118661"), ("0.823708", "0.118661"), ("0.892097", "0.108519")]},
                    "T": {"SetUp": [("0.841185", "0.064909"), ("0.809271", "0.064909"), ("0.888298", "0.073022")]},
                    "Alt": {"Eye": [("0.840426", "0.166329")]},
                    "Drive": {"DriveMode1": (("0.764438", "0.836714"), ("0.881459", "0.836714"),
                                             ("0.116261", "0.752535"), ("0.116261", "0.883367"))},  # ADWS
                    "F": {"Pickup|NineBlock": ("0.353906", "0.763889"), "Pickup|SixBlock": ("0.482031", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.199393"), "Pickup": ("0.721094", "0.199393"),
                          "Pickup|SkyBoxFlag|XBtn": ("0.353906", "0.763889")},
                    "G": {"Pickup|NineBlock": ("0.732812", "0.767206"), "Pickup|SixBlock": ("0.607812", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.251616"), "Pickup": ("0.721094", "0.251616"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.476563", "0.763889"),
                          "Whistle": ("0.966565", "0.835700"),
                          "OutCarShoot": ("0.965625", "0.839167"), "OutCarShoot2": ("0.965625", "0.839167")},
                    "H": {"Pickup|NineBlock": ("0.353906", "0.847761"), "Pickup|SixBlock": ("0.732031", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.303839"), "Pickup": ("0.721094", "0.303839"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.353906", "0.847761")},
                    "1": {"Jump": ("0.453906", "0.947333"), "Climb": ("0.453906", "0.947333"),
                          "GetOutCar": ("0.453906", "0.947333")},
                    "2": {"Jump": ("0.544531", "0.947333"), "Climb": ("0.544531", "0.947333"),
                          "GetOutCar": ("0.544531", "0.9472333")},
                    "Click with Scroll Wheel": {"Backpage": [("0.453906", "0.947333")]},
                    "Slide with Scroll Wheel": {"Pickup": [("0.739844", "0.199393")],
                                                "Pickup|XBtn": [("0.467187", "0.199393")]},
                    "4": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "5": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "6": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "X": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "7": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "8": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "9": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "0": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                },
                "Smart 2K": {
                    "B": {"Reload": [("0.542969", "0.910751"), ("0.437500", "0.910751")]},  # Main
                    "3": {"Jump": ("0.584347", "0.913793"), "GetOutCar": ("0.584347", "0.913793")},  # Main
                    "F3": {"SetUp": [("0.838146", "0.100406"), ("0.924012", "0.193712")]},
                    "F2": {"SetUp": [("0.838146", "0.100406"), ("0.971884", "0.193712")]},  # Main 2 >> 1
                    "Space": {"Jump": ("0.969605", "0.834686"), "Climb": ("0.969605", "0.834686"),
                              "Whistle": [("0.934650", "0.764706"), ("0.049392", "0.823529")],
                              "DriveMode1|DriveSpeed": ("0.049392", "0.823529"),
                              "DriveMode1|DriveSpeedPress": ("0.049392", "0.823529"),
                              "SwimUp": ("0.879518", "0.759036"), "SwimmingUp": ("0.879518", "0.759036"), },
                    "Shift": {"DriveMode1|DriveSpeed": ("0.053951", "0.683570"),
                              "DriveMode1|DriveSpeedPress": ("0.053951", "0.683570")},
                    "Right Click": {"Sniper": ("0.971125", "0.746450"), "Sniper2": ("0.971125", "0.746450"),
                                    "Reload": ("0.971125", "0.746450")},  # Main
                    "Z": {"Fall": ("0.961246", "0.967546"), "CancelFall": ("0.961246", "0.967546")},  # Main
                    "E": {"Sideways": ("0.155775", "0.658215"), "SidewaysCancel": ("0.155775", "0.658215"),
                          "Moto": ("0.857903", "0.738337"), "Moto2": ("0.857903", "0.738337")},  # Main
                    "Q": {"Sideways": ("0.101064", "0.656187"), "SidewaysCancel": ("0.101064", "0.656187"),
                          "Moto": ("0.791793", "0.736308"), "Moto2": ("0.791793", "0.736308")},
                    "Y": {"SetUp": [("0.852584", "0.118661"), ("0.823708", "0.118661"), ("0.892097", "0.108519")]},
                    "T": {"SetUp": [("0.841185", "0.064909"), ("0.809271", "0.064909"), ("0.888298", "0.073022")]},
                    "Alt": {"Eye": [("0.840426", "0.166329")]},
                    "Drive": {"DriveMode1": (("0.764438", "0.836714"), ("0.881459", "0.836714"),
                                             ("0.116261", "0.752535"), ("0.116261", "0.883367"))},  # ADWS
                    "F": {"Pickup|NineBlock": ("0.353906", "0.763889"), "Pickup|SixBlock": ("0.482031", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.199393"), "Pickup": ("0.721094", "0.199393"),
                          "Pickup|SkyBoxFlag|XBtn": ("0.353906", "0.763889")},
                    "G": {"Pickup|NineBlock": ("0.732812", "0.767206"), "Pickup|SixBlock": ("0.607812", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.251616"), "Pickup": ("0.721094", "0.251616"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.476563", "0.763889"),
                          "Whistle": ("0.966565", "0.835700"),
                          "OutCarShoot": ("0.965625", "0.839167"), "OutCarShoot2": ("0.965625", "0.839167")},
                    "H": {"Pickup|NineBlock": ("0.353906", "0.847761"), "Pickup|SixBlock": ("0.732031", "0.767206"),
                          "Pickup|XBtn": ("0.467187", "0.303839"), "Pickup": ("0.721094", "0.303839"),
                          "Pickup|XBtn|SkyBoxFlag": ("0.353906", "0.847761")},
                    "1": {"Jump": ("0.453906", "0.947333"), "Climb": ("0.453906", "0.947333"),
                          "GetOutCar": ("0.453906", "0.947333")},
                    "2": {"Jump": ("0.544531", "0.947333"), "Climb": ("0.544531", "0.947333"),
                          "GetOutCar": ("0.544531", "0.9472333")},
                    "Click with Scroll Wheel": {"Backpage": [("0.453906", "0.947333")]},
                    "Slide with Scroll Wheel": {"Pickup": [("0.739844", "0.199393")],
                                                "Pickup|XBtn": [("0.467187", "0.199393")]},
                    "4": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "5": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "6": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "X": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "7": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "8": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "9": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                    "0": {"GrenadeArrowUp": [("0.894750", "0.936667"), ("0.202847", "0.894750")]},
                }
            }


            update_xml(ipad_keymap_values)


        if reset:
            shutil.copy2(backup_file, original_file)
            os.remove(backup_file)
        else:
            if not os.path.exists(backup_file):
                shutil.copy2(original_file, backup_file)
            set_keymap_layout()


    def ipad_settings(self, width: int, height: int) -> None:
        """
        Update iPad settings with the given width and height.
        """
        _width = self.settings.value("VMResWidth")
        _height = self.settings.value("VMResHeight")

        if _width is None or _height is None:
            vm_res_width = self.get_reg("VMResWidth")
            vm_res_height = self.get_reg("VMResHeight")
            self.settings.setValue("VMResWidth", vm_res_width)
            self.settings.setValue("VMResHeight", vm_res_height)

        self.ipad_layout_settings()
        self.set_dword("VMResWidth", width)
        self.set_dword("VMResHeight", height)

    def reset_ipad(self):
        """
        Resets the resolution of the iPad to its default values.
        """
        width = self.settings.value("VMResWidth")
        height = self.settings.value("VMResHeight")

        if width is not None and height is not None:
            self.ipad_layout_settings(reset=True)
            self.ipad_settings(width, height)
            return width, height
        else:
            return 1280, 720

    def update_wasd_speed(self):
        """
        Update WASD speed to 10000 in all TVM_*.xml files for maximum responsiveness.
        """
        appdata_folder = os.getenv('APPDATA')
        keymap_folder = os.path.join(appdata_folder, 'AndroidTbox')
        
        if not os.path.exists(keymap_folder):
            self.logger.error(f"Keymap folder not found: {keymap_folder}")
            return False

        files_to_update = [f for f in os.listdir(keymap_folder) if f.startswith('TVM_') and f.endswith('.xml')]
        
        if not files_to_update:
            self.logger.error("No TVM_*.xml files found.")
            return False

        success_count = 0
        for xml_file in files_to_update:
            file_path = os.path.join(keymap_folder, xml_file)
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                    xml_code = file.read()

                # Clean up potential existing root wraps or weird chars
                if not xml_code.strip(): continue
                
                # The file content often lack a single root, so we wrap it
                try:
                    root = ET.fromstring(f'<root>{xml_code}</root>')
                except ET.ParseError:
                    self.logger.error(f"XML Parse Error in {xml_file}")
                    continue

                updated = False
                for keymappingex in root.findall(".//KeyMappingEx[@ItemName='WASD']"):
                    keymappingex.set('speed', '10000')
                    updated = True
                
                if updated:
                    # Convert back to string and remove <root> tags accurately
                    xml_string = ET.tostring(root, encoding='utf-8').decode('utf-8')
                    # Search for the content between the first <root> and last </root>
                    start_idx = xml_string.find('>') + 1
                    end_idx = xml_string.rfind('<')
                    xml_string = xml_string[start_idx:end_idx]
                    
                    with open(file_path, 'w', encoding='utf-8') as file:
                        file.write(xml_string)
                    success_count += 1
            except Exception as e:
                self.logger.error(f"Error updating {xml_file}: {str(e)}")

        return success_count > 0


    def set_keyboard_opt_state(self, state):
        """Keyboard Response (KeyboardDelay 0, KeyboardSpeed 31)"""
        try:
            delay = "0" if state else "1"
            speed = "31" if state else "31" # Default speed is usually high, but let's keep it consistent
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Keyboard', '/v', 'KeyboardDelay', '/t', 'REG_SZ', '/d', delay, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Keyboard', '/v', 'KeyboardSpeed', '/t', 'REG_SZ', '/d', speed, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_mouse_opt_state(self, state):
        """Mouse Precision (Disable Enhance Mouse Precision)"""
        try:
            speed = "1" if state else "1"
            th1 = "0" if state else "6"
            th2 = "0" if state else "10"
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseSpeed', '/t', 'REG_SZ', '/d', speed, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseThreshold1', '/t', 'REG_SZ', '/d', th1, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseThreshold2', '/t', 'REG_SZ', '/d', th2, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_accessibility_fix_state(self, state):
        """Disable Sticky/Toggle/Filter Keys"""
        try:
            val = "506" if state else "510" # 506 disables most accessibility shortcuts
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Accessibility\\StickyKeys', '/v', 'Flags', '/t', 'REG_SZ', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Accessibility\\KeyboardResponse', '/v', 'Flags', '/t', 'REG_SZ', '/d', "122" if state else "126", '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_mouse_queue_state(self, state):
        """Low Latency Mouse Buffer (DataQueueSize)"""
        try:
            val = "16" if state else "100"
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\mouclass\\Parameters', '/v', 'MouseDataQueueSize', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_kbd_queue_state(self, state):
        """Low Latency Keyboard Buffer (DataQueueSize)"""
        try:
            val = "16" if state else "100"
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\kbdclass\\Parameters', '/v', 'KeyboardDataQueueSize', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_usb_sleep_state(self, state):
        """Disable USB Selective Suspend (Prevents lag)"""
        try:
            val = "1" if state else "0"
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\USB', '/v', 'DisableSelectiveSuspend', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    # CPU Tweaks
    def set_core_parking_state(self, state):
        """Disable CPU Core Parking"""
        try:
            val = "0" if state else "1"
            # 0 = Unparked, 1 = Parked
            guid = "54533251-82be-4824-96c1-47b60b740d00" # Processor power management
            sub_guid = "0cc5b647-c1df-4637-891a-dec35c318583" # Processor performance core parking min cores
            subprocess.run(['powercfg', '/setacvalueindex', 'SCHEME_CURRENT', guid, sub_guid, '100' if state else '0'], creationflags=CREATE_NO_WINDOW)
            subprocess.run(['powercfg', '/setactive', 'SCHEME_CURRENT'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_cpu_idle_state(self, state):
        """Disable Processor Idle State"""
        try:
            # Setting Throttle states/idle to disabled
            val = "1" if state else "0"
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power\\PowerSettings\\54533251-82be-4824-96c1-47b60b740d00\\5d76a2ca-e8c0-402f-a133-2158492d58ad', '/v', 'Attributes', '/t', 'REG_DWORD', '/d', '2', '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    # Network Tweaks
    def set_nagle_state(self, state):
        """Disable Nagle's Algorithm (TcpNoDelay)"""
        try:
            key_path = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
                for i in range(1024):
                    try:
                        sub_key_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, sub_key_name, 0, winreg.KEY_SET_VALUE) as sub_key:
                            val = 1 if state else 0
                            winreg.SetValueEx(sub_key, "TcpAckFrequency", 0, winreg.REG_DWORD, val)
                            winreg.SetValueEx(sub_key, "TCPNoDelay", 0, winreg.REG_DWORD, val)
                    except EnvironmentError: break
            return True
        except: return False

    def set_net_throttling_state(self, state):
        """Disable Network Throttling Index"""
        try:
            val = "ffffffff" if state else "0000000a"
            subprocess.run(['reg', 'add', 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile', '/v', 'NetworkThrottlingIndex', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_cstates_state(self, state):
        """Disable CPU C-States (Frequency Stability)"""
        try:
            val = "1" if state else "0"
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power\\PowerSettings\\54533251-82be-4824-96c1-47b60b740d00\\ad408885-e884-4c10-996a-476534d7448d', '/v', 'Attributes', '/t', 'REG_DWORD', '/d', '2', '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_priority_separation_state(self, state):
        """Optimize Win32 Priority Separation for Gaming"""
        try:
            val = "26" if state else "2" # 26 (Hex 1A) is often cited as best for foreground performance
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\PriorityControl', '/v', 'Win32PrioritySeparation', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_max_port_state(self, state):
        """Increase Max User Port for Network Performance"""
        try:
            val = 65534 if state else 5000
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters', '/v', 'MaxUserPort', '/t', 'REG_DWORD', '/d', str(val), '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_tcp_chimney_state(self, state):
        """Disable TCP Chimney Offload"""
        try:
            val = "disabled" if state else "enabled"
            subprocess.run(['netsh', 'int', 'tcp', 'set', 'global', f'chimney={val}'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_wifi_scan_state(self, state):
        """Disable WiFi Background Scanning (Fixes Lag Spikes)"""
        try:
            # We iterate through all interfaces to disable autoconfig
            cmd = 'netsh wlan show interfaces'
            output = subprocess.check_output(cmd, creationflags=CREATE_NO_WINDOW).decode('utf-8', errors='ignore')
            interfaces = [line.split(':')[-1].strip() for line in output.split('\n') if ' Name' in line]
            
            val = "no" if state else "yes"
            for iface in interfaces:
                subprocess.run(['netsh', 'wlan', 'set', 'autoconfig', f'enabled={val}', f'interface={iface}'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_wifi_streaming_state(self, state):
        """Optimize WiFi for Streaming/Gaming (MMCSS)"""
        try:
            val = "1" if state else "0"
            # Set background priority for Multimedia Class Scheduler
            subprocess.run(['reg', 'add', 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile', '/v', 'NetworkThrottlingIndex', '/t', 'REG_DWORD', '/d', 'ffffffff' if state else '10', '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    # Advanced Ultra Response Engine Tweaks
    def set_hpet_state(self, state):
        """Disable HPET and Dynamic Ticks for zero-latency timing"""
        try:
            if state:
                subprocess.run(['bcdedit', '/set', 'useplatformclock', 'no'], creationflags=CREATE_NO_WINDOW)
                subprocess.run(['bcdedit', '/set', 'disabledynamictick', 'yes'], creationflags=CREATE_NO_WINDOW)
            else:
                subprocess.run(['bcdedit', '/deletevalue', 'useplatformclock'], creationflags=CREATE_NO_WINDOW)
                subprocess.run(['bcdedit', '/deletevalue', 'disabledynamictick'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_responsiveness_state(self, state):
        """Set System Responsiveness to 100% for Gaming (0% reserved)"""
        try:
            val = 0 if state else 20
            subprocess.run(['reg', 'add', 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile', '/v', 'SystemResponsiveness', '/t', 'REG_DWORD', '/d', str(val), '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_telemetry_state(self, state):
        """Disable Windows Telemetry and Background Data Collection"""
        try:
            services = ['DiagTrack', 'dmwappushservice', 'SysMain']
            for svc in services:
                if state:
                    subprocess.run(['sc', 'stop', svc], creationflags=CREATE_NO_WINDOW)
                    subprocess.run(['sc', 'config', svc, 'start=', 'disabled'], creationflags=CREATE_NO_WINDOW)
                else:
                    subprocess.run(['sc', 'config', svc, 'start=', 'auto'], creationflags=CREATE_NO_WINDOW)
                    subprocess.run(['sc', 'start', svc], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_fso_app_state(self, state):
        """Per-App FSO Override for Gameloop Emulator"""
        try:
            # Find Emulator Path
            emulator_path = self.get_local_reg('InstallPath', path='AppMarket')
            if not emulator_path: return False
            
            exes = [
                os.path.join(emulator_path, 'AppMarket.exe'),
                os.path.join(emulator_path, 'AppMarket', 'AndroidEmulatorEn.exe'),
                os.path.join(emulator_path, 'AppMarket', 'AowProc.exe')
            ]
            
            val = "~ DISABLEDXMAXIMIZEDWINDOWEDMODE"
            for exe in exes:
                if os.path.exists(exe):
                    if state:
                        subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows NT\\CurrentVersion\\AppCompatFlags\\Layers', '/v', exe, '/t', 'REG_SZ', '/d', val, '/f'], creationflags=CREATE_NO_WINDOW)
                    else:
                        subprocess.run(['reg', 'delete', 'HKCU\\Software\\Microsoft\\Windows NT\\CurrentVersion\\AppCompatFlags\\Layers', '/v', exe, '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_net_moderation_state(self, state):
        """Disable Network Interrupt Moderation for instant packet processing"""
        try:
            if state:
                subprocess.run(['netsh', 'int', 'tcp', 'set', 'global', 'rss=enabled'], creationflags=CREATE_NO_WINDOW)
                subprocess.run(['netsh', 'int', 'tcp', 'set', 'global', 'autotuninglevel=normal'], creationflags=CREATE_NO_WINDOW)
                subprocess.run(['netsh', 'int', 'tcp', 'set', 'global', 'ecncapability=disabled'], creationflags=CREATE_NO_WINDOW)
            else:
                subprocess.run(['netsh', 'int', 'tcp', 'set', 'global', 'autotuninglevel=disabled'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    # Power Plan Tweaks
    def apply_power_plan(self, plan_name):
        """Switch Windows Power Plan"""
        try:
            plans = {
                "Power Saver": "a1841308-3541-4fab-bc81-f71556f20b4a",
                "Balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
                "High Performance": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
                "Ultimate Performance": "e9a42b02-d5df-448d-aa00-03f14749eb61"
            }
            guid = plans.get(plan_name)
            if not guid: return False
            
            # For Ultimate Performance, it might not exist by default on some Windows versions
            if plan_name == "Ultimate Performance":
                # Attempt to create it if it doesn't exist
                subprocess.run(['powercfg', '-duplicatescheme', guid], creationflags=CREATE_NO_WINDOW)
                
            res = subprocess.run(['powercfg', '/setactive', guid], creationflags=CREATE_NO_WINDOW)
            return res.returncode == 0
        except Exception as e:
            self.logger.error(f"Error applying power plan: {e}")
            return False

    def optimize_system_input(self):
        """
        Optimizes Windows Registry for low-latency keyboard and mouse input.
        """
        try:
            # 1. Keyboard Response (KeyboardDelay 0, KeyboardSpeed 31)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Keyboard', '/v', 'KeyboardDelay', '/t', 'REG_SZ', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Keyboard', '/v', 'KeyboardSpeed', '/t', 'REG_SZ', '/d', '31', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            
            # 2. Mouse Precision (Disable Enhance Mouse Precision)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseSpeed', '/t', 'REG_SZ', '/d', '1', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseThreshold1', '/t', 'REG_SZ', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Control Panel\\Mouse', '/v', 'MouseThreshold2', '/t', 'REG_SZ', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            
            return True
        except Exception as e:
            self.logger.error(f"Error optimizing system input: {e}")
            return False

    def set_gamebar_state(self, state):
        """Enable/Disable Game Bar"""
        try:
            val = "0" if state else "1"
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\GameBar', '/v', 'UseNexusForGameBarInterface', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR', '/v', 'AppCaptureEnabled', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_fse_state(self, state):
        """Enable/Disable Global Fullscreen Optimization"""
        try:
            val = "2" if state else "0"
            subprocess.run(['reg', 'add', 'HKCU\\System\\GameConfigStore', '/v', 'GameDVR_FSEBehavior', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_transparency_state(self, state):
        """Enable/Disable Transparency Effects"""
        try:
            val = "0" if state else "1"
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize', '/v', 'EnableTransparency', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_focus_assist_state(self, state):
        """Enable/Disable Focus Assist settings for gaming"""
        try:
            val = "0" if state else "1"
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Notifications\\Settings', '/v', 'NOC_GLOBAL_SETTING_TOASTS_ENABLED', '/t', 'REG_DWORD', '/d', val, '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_hags_state(self, state):
        """Hardware-Accelerated GPU Scheduling (HAGS)"""
        try:
            val = 2 if state else 1
            subprocess.run(['reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers', '/v', 'HwSchMode', '/t', 'REG_DWORD', '/d', str(val), '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_mpo_state(self, state):
        """Disable Multi-Plane Overlay (MPO) to fix stuttering/flicker"""
        try:
            # Note: Requires HKLM access (Admin)
            if state:
                subprocess.run(['reg', 'add', 'HKLM\\SOFTWARE\\Microsoft\\Windows\\Dwm', '/v', 'OverlayTestMode', '/t', 'REG_DWORD', '/d', '5', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            else:
                subprocess.run(['reg', 'delete', 'HKLM\\SOFTWARE\\Microsoft\\Windows\\Dwm', '/v', 'OverlayTestMode', '/f'], creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def set_vrr_state(self, state):
        """Enable Variable Refresh Rate (VRR) optimizations"""
        try:
            val = 1 if state else 0
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences', '/v', 'DirectXUserGlobalSettings', '/t', 'REG_SZ', '/d', f"VRROptimization={val};", '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            return True
        except: return False

    def fix_monitor_latency(self):
        """
        Apply Windows tweaks to reduce monitor and display-related input lag.
        """
        try:
            # 1. Disable Game Bar (Known to cause latency/stutter)
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\GameBar', '/v', 'UseNexusForGameBarInterface', '/t', 'REG_DWORD', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR', '/v', 'AppCaptureEnabled', '/t', 'REG_DWORD', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            
            # 2. Global Fullscreen Optimization Disable
            subprocess.run(['reg', 'add', 'HKCU\\System\\GameConfigStore', '/v', 'GameDVR_FSEBehavior', '/t', 'REG_DWORD', '/d', '2', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            
            # 3. Disable Transparency Effects (Saves GPU cycles for the game)
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize', '/v', 'EnableTransparency', '/t', 'REG_DWORD', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)
            
            # 4. Set Response Time / Focus Assist to off
            subprocess.run(['reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Notifications\\Settings', '/v', 'NOC_GLOBAL_SETTING_TOASTS_ENABLED', '/t', 'REG_DWORD', '/d', '0', '/f'], check=True, creationflags=CREATE_NO_WINDOW)

            return True
        except Exception as e:
            self.logger.error(f"Error fixing monitor latency: {e}")
            return False

    def ram_boost(self):
        """
        Aggressively cleans system memory cache, flushes DNS and trims process working sets.
        """
        try:
            import ctypes
            import psutil
            import gc

            # 1. Flush DNS cache
            subprocess.run(['ipconfig', '/flushdns'], shell=True, capture_output=True, creationflags=CREATE_NO_WINDOW)
            
            # 2. Clear clipboard
            subprocess.run('echo off | clip', shell=True, capture_output=True, creationflags=CREATE_NO_WINDOW)
            
            # 3. Aggressive: Empty Working Set for all possible processes
            # This forces Windows to move unused memory to the 'standby' or 'free' list
            count = 0
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    # We skip critical system processes to avoid instability
                    if proc.info['name'].lower() in ["system", "idle", "csrss.exe", "wininit.exe"]:
                        continue
                        
                    handle = ctypes.windll.kernel32.OpenProcess(0x001F0FFF, False, proc.info['pid'])
                    if handle:
                        # EmptyWorkingSet from psapi.dll
                        ctypes.windll.psapi.EmptyWorkingSet(handle)
                        ctypes.windll.kernel32.CloseHandle(handle)
                        count += 1
                except:
                    pass

            # 4. Trigger Python garbage collection
            gc.collect()
            
            self.logger.info(f"RAM Boost completed. Trimmed {count} processes.")
            return True
        except Exception as e:
            self.logger.error(f"Error during aggressive RAM boost: {e}")
            return False

class Game(Optimizer):

    def __init__(self):
        super().__init__()
        self.is_adb_working = None
        
        # Auto-discover Gameloop Path on startup
        gl_path = self.find_gameloop_path()
        if gl_path:
            self.settings.setValue("GameloopPath", gl_path)

    def gen_game_icon(self, game_name):
        gameloop_market_path = self.get_local_reg("InstallPath") or r"C:\Program Files\TxGameAssistant\AppMarket"
        pythoncom.CoInitialize()
        desktop = winshell.desktop()

        version_id = next((key for key, value in self.pubg_versions.items() if value == game_name), None)
        path_icon = os.path.join(desktop, f"{game_name}.lnk")
        target = rf"{gameloop_market_path}\AppMarket.exe"

        icon = self.resource_path(fr"assets\icons\{version_id}.ico")
        copy(icon, fr"{gameloop_market_path}\{version_id}.ico")

        shortcut = Dispatch('WScript.Shell').CreateShortCut(path_icon)
        shortcut.Targetpath = target
        shortcut.Arguments = f"-startpkg {version_id}  -from DesktopLink"
        shortcut.Description = "Created by Thigan"
        shortcut.IconLocation = fr"{gameloop_market_path}\{version_id}.ico"
        shortcut.save()

    def get_adb_command(self):
        """Discovers the best adb command to use (PATH or Gameloop folder)."""
        adb_cmd = "adb"
        try:
            subprocess.run([adb_cmd, "version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            return adb_cmd
        except FileNotFoundError:
            gl_path = self.find_gameloop_path()
            if gl_path:
                possible_adb_paths = [
                    os.path.join(gl_path, "AppMarket", "adb.exe"),
                    os.path.join(gl_path, "ui", "adb.exe"),
                    os.path.join(gl_path, "vdl", "adb", "adb.exe"),
                    os.path.join(gl_path, "pdl", "adb", "adb.exe")
                ]
                for p in possible_adb_paths:
                    if os.path.exists(p):
                        return p
        return adb_cmd # Fallback to default string

    def activate_adb(self):
        """
        Forces ADB enablement in the registry and restarts the ADB server.
        Improved to search for Gameloop's own adb and force connections.
        """
        try:
            # 1. Kill current ADB processes
            self.kill_adb()
            
            # 2. Set Registry to Enable ADB (0 = Enabled)
            # Set in both HKCU (Main) and HKLM (Secondary/Global)
            self.set_dword("AdbDisable", 0)
            
            # 3. Find and Start Server
            adb_cmd = self.get_adb_command()
            subprocess.run([adb_cmd, "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            
            # 4. Force Connect to common ports immediately
            ports = [5555, 10086, 5557, 5559]
            for port in ports:
                subprocess.run([adb_cmd, "connect", f"127.0.0.1:{port}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to activate ADB: {e}")
            return False

    # --- Android Optimization Methods ---
    def _safe_adb_shell(self, cmd):
        if not hasattr(self, 'adb') or not self.adb:
            return "" # Return empty string instead of False for consistency
        try:
            res = self.adb.shell(cmd)
            return res.strip() if res else ""
        except Exception as e:
            self.logger.error(f"ADB Shell Error ({cmd}): {e}")
            return ""

    def android_set_animations(self, value=0):
        """Sets window, transition, and animator duration scales."""
        self._safe_adb_shell(f"settings put global window_animation_scale {value}")
        self._safe_adb_shell(f"settings put global transition_animation_scale {value}")
        self._safe_adb_shell(f"settings put global animator_duration_scale {value}")

    def android_get_animations(self):
        """Returns True if animations are disabled (scale 0)."""
        res = self._safe_adb_shell("settings get global window_animation_scale")
        return res == "0" or res == "0.0"

    def android_set_gpu_rendering(self, enabled=True):
        """Forces the use of GPU for 2D drawing."""
        val = 1 if enabled else 0
        self._safe_adb_shell(f"settings put global force_gpu_rendering {val}")
        self._safe_adb_shell(f"setprop debug.egl.hw {val}")

    def android_get_gpu_rendering(self):
        res = self._safe_adb_shell("settings get global force_gpu_rendering")
        return res == "1"

    def android_set_hw_overlays(self, enabled=False):
        """Disables hardware overlays (Always use GPU for screen compositing)."""
        val = 1 if enabled else 0
        self._safe_adb_shell(f"service call SurfaceFlinger 1008 i32 {val}")

    def android_get_hw_overlays(self):
        # This is harder to get, but we can check the setter's intended state
        # For now, we assume if animations are 0, user likely wants HW overlays disabled too
        return False # Default to disabled for safety

    def android_freeze_app(self, package):
        """Disables a specific Android package."""
        self._safe_adb_shell(f"pm disable-user --user 0 {package}")

    def android_is_app_frozen(self, package):
        res = self._safe_adb_shell(f"pm list packages -d {package}")
        return package in res

    def android_set_airplane_mode(self, enabled=True):
        """Toggles Airplane Mode via system settings."""
        val = 1 if enabled else 0
        self._safe_adb_shell(f"settings put global airplane_mode_on {val}")
        self._safe_adb_shell(f"am broadcast -a android.intent.action.AIRPLANE_MODE --ez state {'true' if enabled else 'false'}")

    def android_get_airplane_mode(self):
        res = self._safe_adb_shell("settings get global airplane_mode_on")
        return res == "1"

    def android_disable_location(self):
        """Disables all location-related services."""
        self._safe_adb_shell("settings put secure location_mode 0")
        self._safe_adb_shell("pm disable-user --user 0 com.android.location.fused")
        return True

    def android_disable_gms(self):
        """Disables heavy Google Play Services components."""
        # Note: Disabling GMS might break Google Login. User should be aware.
        self._safe_adb_shell("pm disable-user --user 0 com.google.android.gms")
        self._safe_adb_shell("pm disable-user --user 0 com.google.android.gsf")
        return True

    def android_get_sync(self):
        res = self._safe_adb_shell("settings get global auto_sync")
        return res == "1"

    def android_get_background_limit(self):
        # Getting background limit via service call is complex, skipping for now
        return 0

    def android_set_sync(self, enabled=False):
        """Disables master sync and background data."""
        val = 1 if enabled else 0
        self._safe_adb_shell(f"settings put global auto_sync {val}")

    def android_set_background_limit(self, limit=0):
        """Sets the maximum number of background processes."""
        # service call activity 51 i32 <LIMIT>
        self._safe_adb_shell(f"service call activity 51 i32 {limit}")

    def android_clear_caches(self):
        """Trims Android system caches with Deep Clean logic."""
        # 1. Standard System Cache Trim
        self._safe_adb_shell("pm trim-caches 999G")
        
        # 2. Deep Clean Game Data (MSF Junk & Logs)
        if hasattr(self, 'pubg_package') and self.pubg_package:
            # Tencent MSF Logs - usually huge
            self._safe_adb_shell(f"rm -rf /sdcard/tencent/msf/*")
            # Game Logs & Crashes
            self._safe_adb_shell(f"rm -rf /sdcard/Android/data/{self.pubg_package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Logs/*")
            # Crashes & ANR
            self._safe_adb_shell(f"rm -rf /sdcard/Android/data/{self.pubg_package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Crashes/*")
        
        # 3. System Temp & ANR
        self._safe_adb_shell("rm -rf /data/local/tmp/*")
        self._safe_adb_shell("rm -rf /data/anr/*")
        self._safe_adb_shell("rm -rf /data/tombstones/*")
        return True

    def android_clear_logs(self):
        """Flushes Android system logs (logcat) and shader caches."""
        self._safe_adb_shell("logcat -c")
        self._safe_adb_shell("logcat -b all -c")
        
        # Clear Shader Cache if possible (requires being outside the game)
        if hasattr(self, 'pubg_package') and self.pubg_package:
             self._safe_adb_shell(f"rm -rf /sdcard/Android/data/{self.pubg_package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Shaders/*")
        return True

    def android_lock_120fps(self):
        """Forces Android peak/min refresh rates to 120Hz."""
        self._safe_adb_shell("settings put system peak_refresh_rate 120.0")
        self._safe_adb_shell("settings put system min_refresh_rate 120.0")
        self._safe_adb_shell("setprop persist.sys.refresh60 0") # Disable any 60Hz lock
        return True

    def android_get_120fps_status(self):
        res = self._safe_adb_shell("settings get system peak_refresh_rate")
        return res == "120.0" or res == "120"

    def android_ram_boost(self):
        """Optimizes Low Memory Killer (LMK) and RAM allocation."""
        # Disable Low RAM mode if active
        self._safe_adb_shell("setprop ro.config.low_ram false")
        # Increase extra free bytes to prevent game stutters
        self._safe_adb_shell("setprop sys.sysctl.extra_free_kbytes 24576")
        # Ensure system doesn't kill primary game process
        self._safe_adb_shell("setprop ro.sys.fw.bg_apps_limit 32")
        return True

    def android_optimize_input(self):
        """Reduces touch and pointer latency."""
        self._safe_adb_shell("settings put secure touch_blocking_period 0")
        self._safe_adb_shell("setprop windowsmgr.max_events_per_sec 240")
        # Force hardware rendering for 2D elements
        self._safe_adb_shell("setprop debug.hwui.renderer skiavk") 
        return True

    def android_disable_throttling(self):
        """Disables thermal and power throttling monitors."""
        self._safe_adb_shell("setprop thermald.disable 1")
        self._safe_adb_shell("settings put global show_temperature_warning 0")
        self._safe_adb_shell("setprop debug.performance.tuning 1")
        return True

    def check_adb_status(self):
        adb_status = self.get_reg("AdbDisable")

        if adb_status == 0:
            self.adb_enabled = True
            return
        elif adb_status == 1:
            self.set_dword("AdbDisable", 0)
            self.adb_enabled = False
            return
        elif adb_status is None:
            # Key missing, likely valid content not set yet.
            # Default to Enabled (0) and try to write it.
            self.set_dword("AdbDisable", 0)
            self.adb_enabled = True
            return

        # If we got here, it's an unknown non-None value, treat as enabled to be safe or set to 0
        self.set_dword("AdbDisable", 0)
        self.adb_enabled = True

    @staticmethod
    def is_gameloop_running():
        running_process_list = subprocess.check_output(["tasklist"], creationflags=CREATE_NO_WINDOW)
        emulator_processes = [b"AndroidEmulatorEx.exe", b"AndroidEmulatorEn.exe", b"AndroidEmulator.exe"]
        return any(process in running_process_list for process in emulator_processes)

    def check_adb_connection(self, retry_count=0):
        if hasattr(self, 'adb') and self.adb and self.is_adb_working:
            try:
                self.adb.shell("ls /sdcard")
                return
            except: pass

        try:
            # 1. Discover ADB Command
            adb_cmd = self.get_adb_command()
            
            # Start Server if not running
            try:
                subprocess.run([adb_cmd, "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW)
            except Exception as e:
                self.logger.error(f"Error starting ADB server with {adb_cmd}: {e}")

            client = adbutils.AdbClient(host="127.0.0.1", port=5037)
            
            # 1. Check all standard Gameloop ADB ports
            ports_to_try = [5555, 10086, 5557, 5559, 5561, 5563, 5565, 5567, 5573]
            
            reg_port = self.get_reg("AdbPort")
            if reg_port:
                try: ports_to_try.insert(0, int(reg_port))
                except: pass

            for port in ports_to_try:
                try:
                    subprocess.run([adb_cmd, "connect", f"127.0.0.1:{port}"], 
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=0.5, creationflags=CREATE_NO_WINDOW)
                except: continue

            # 2. Get the list of all connected devices
            devices = client.device_list()
            target_device = next((d for d in devices if d.get_state() == "device" and (d.serial.startswith("127.0.0.1:") or d.serial.startswith("emulator-"))), None)
            
            if not target_device:
                raise Exception("No active Gameloop ADB device found.")

            self.adb = target_device

            # 3. Wait for boot completion (Fast Check)
            max_retries = 8
            current_try = 0
            booted = False
            
            while current_try < max_retries:
                try:
                    if self.adb.shell("getprop dev.bootcomplete").strip() == "1" or self.adb.shell("pm path android").strip():
                        booted = True
                        break
                except: pass
                current_try += 1
                sleep(1)
            
            if not booted:
                raise TimeoutError("Device unresponsive.")

            self.is_adb_working = True

        except Exception as e:
            self.logger.error(f"ADB Connection Attempt {retry_count} failed: {e}")
            self.is_adb_working = False
            if retry_count < 1:
                sleep(1)
                self.check_adb_connection(retry_count + 1)


    def pubg_version_found(self):
        """
        Checks if any version of PUBG is installed on the device.
        """
        try:
            # Safer boot check with timeout (already checked in connection, but double check)
            for _ in range(10):
                try:
                    if self.adb.shell("getprop dev.bootcomplete").strip():
                        break
                except:
                    pass
                sleep(0.5)

            self.PUBG_Found = []
            for package_name, version_name in self.pubg_versions.items():
                try:
                    res = self.adb.shell(f"pm list packages {package_name}")
                    if res and package_name in res:
                        self.PUBG_Found.append(version_name)
                except:
                    pass
        except Exception as e:
            self.logger.error(f"Error finding PUBG version: {e}")
            self.PUBG_Found = []

    def get_graphics_file(self, package: str):
        self.pubg_package = package
        active_savegames_path = f"/sdcard/Android/data/{package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/SaveGames/Active.sav"
        user_custom_path = f"/sdcard/Android/data/{package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Config/Android/UserCustom.ini"
        
        local_sav = self.resource_path('assets/old.pubgpro')
        local_ini = self.resource_path('assets/user.pubgpro')
        
        try:
            # 1. Pull Active.sav (Graphics/FPS)
            if os.path.exists(local_sav): os.remove(local_sav)
            self.adb.sync.pull(active_savegames_path, local_sav)
            
            if os.path.exists(local_sav):
                with open(local_sav, 'rb') as f:
                    self.active_sav_content = f.read()
                # Create working copy for Active.sav adjustments
                import shutil
                shutil.copy2(local_sav, self.resource_path('assets/new.pubgpro'))
            
            # 2. Pull UserCustom.ini (Advanced Settings)
            if os.path.exists(local_ini): os.remove(local_ini)
            try:
                self.adb.sync.pull(user_custom_path, local_ini)
            except:
                # Fallback to EnjoyCJZC.ini
                enjoy_path = f"/sdcard/Android/data/{package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Config/Android/EnjoyCJZC.ini"
                try: self.adb.sync.pull(enjoy_path, local_ini)
                except: pass

            return True
        except Exception as e:
            self.logger.error(f"Failed to sync configuration files: {e}")
            self.active_sav_content = b""
            return False

    def save_graphics_file(self):
        file_path = self.resource_path("assets/new.pubgpro")
        with open(file_path, 'wb') as file:
            file.write(self.active_sav_content)

    def set_fps(self, val: str) -> None:
        """
        Updates the Active.sav file with the new FPS value.
        """
        fps_mapping = {
            "Low": b"\x02",
            "Medium": b"\x03",
            "High": b"\x04",
            "Ultra": b"\x05",
            "Extreme": b"\x06",
            "Extreme+": b"\x07",
            "Ultra Extreme": b"\x08"
        }
        fps_value = fps_mapping.get(val)

        fps_properties = ["FPSLevel", "BattleFPS", "LobbyFPS"]
        if fps_value is not None:
            for prop in fps_properties:
                header = prop.encode(
                    'utf-8') + b'\x00\x0c\x00\x00\x00IntProperty\x00\x04\x00\x00\x00\x00\x00\x00\x00\x00'
                before, _, after = self.active_sav_content.partition(header)
                after = after[:1].replace(after[:1], fps_value) + after[1:]
                self.active_sav_content = before + _ + after

    def read_hex(self, name):
        """
        Reads the value of the specified property from the Active.sav file.
        """
        header = name.encode('utf-8') + b'\x00\x0c\x00\x00\x00IntProperty\x00\x04\x00\x00\x00\x00\x00\x00\x00\x00'
        _, _, content = self.active_sav_content.partition(header)
        return content[:1]

    def change_graphics_file(self, name, val):
        """
        Updates the Active.sav file with the new graphics setting value.
        """
        header = name.encode('utf-8') + b'\x00\x0c\x00\x00\x00IntProperty\x00\x04\x00\x00\x00\x00\x00\x00\x00\x00'
        a, b, c = self.active_sav_content.partition(header)
        c = val + c[1:]
        self.active_sav_content = a + b + c

    def get_graphics_setting(self):
        """
        Gets the graphics setting name from the hex value.
        """
        graphics_setting_hex = self.read_hex("BattleRenderQuality")
        graphics_setting_dict = {
            b'\x02': "Smooth",
            b'\x03': "Balanced",
            b'\x04': "HD",
            b'\x05': "HDR",
            b'\x06': "Ultra HD"
        }
        return graphics_setting_dict.get(graphics_setting_hex, None)

    def get_fps(self):
        """
        Gets the FPS value from the Active.sav file.
        """
        fps_hex = self.read_hex("BattleFPS")
        fps_dict = {
            b"\x02": "Low",
            b"\x03": "Medium",
            b"\x04": "High",
            b"\x05": "Ultra",
            b"\x06": "Extreme",
            b"\x07": "Extreme+",
            b"\x08": "Ultra Extreme",
        }
        return fps_dict.get(fps_hex, None)

    def get_shadow(self):
        """
        Gets the shadow value from the UserCustom.ini file.
        """
        shadow_name = "Disable"
        try:
            # Local file is pulled during check_connection sync or here
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B572A11181D160E280C1815100D0044"):
                        val_char = line[-1]
                        val = int(val_char) if val_char.isdigit() else 0
                        shadow_name = "Enable" if val == 1 else "Disable"
                        break
        except Exception as e:
            print(f"Error getting shadow: {e}")
        return shadow_name

    def set_shadow(self, value):
        """
        Sets the shadow value in the UserCustom.ini file.
        :param value: Shadow value to set ("Enable" or "Disable")
        """
        shadow_val = 1 if value == "Enable" else 0
        
        prefixes = [
            "+CVars=0B572A11181D160E280C1815100D0044",
            "+CVars=0B572C0A1C0B2A11181D160E2A0E100D1A1144"
        ]
        
        for prefix in prefixes:
            self._update_user_custom_property(prefix, shadow_val)
        
        return True

    def get_antialiasing(self):
        aa_name = "Disable"
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B572A11181D160E361D1A100C110C44"):
                        val_char = line[-1]
                        val = int(val_char) if val_char.isdigit() else 0
                        if val == 2: aa_name = "2x"
                        elif val == 4: aa_name = "4x"
                        else: aa_name = "Disable"
                        break
        except Exception as e:
            print(f"Error getting AA: {e}")
        return aa_name

    def set_antialiasing(self, value):
        val_map = {"Disable": 0, "2x": 2, "4x": 4}
        aa_val = val_map.get(value, 0)
        # Apply to multiple AA variants for better compatibility
        prefixes = [
            "+CVars=0B572A11181D160E361D1A100C110C44",
            "+CVars=0B572A11181D160E361D1A101C110C44"
        ]
        for pref in prefixes:
            self._update_user_custom_property(pref, aa_val)
        return True

    def get_power_saving(self):
        ps_name = "Disable"
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B5731111612101021110044"):
                        val_char = line[-1]
                        val = int(val_char) if val_char.isdigit() else 0
                        ps_name = "Open" if val == 1 else "Disable"
                        break
        except Exception as e:
            print(f"Error getting power saving: {e}")
        return ps_name

    def set_power_saving(self, value):
        ps_val = 1 if value == "Open" else 0
        return self._update_user_custom_property("+CVars=0B5731111612101021110044", ps_val)

    def get_auto_adjust(self):
        auto_name = "Disable"
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B572A11181D160E0C1C160E2111101E11281D111A110C1C110D1044"):
                        val_char = line[-1]
                        val = int(val_char) if val_char.isdigit() else 0
                        auto_name = "Open" if val == 1 else "Disable"
                        break
        except Exception as e:
            print(f"Error getting auto adjust: {e}")
        return auto_name

    def set_auto_adjust(self, value):
        auto_val = 1 if value == "Open" else 0
        return self._update_user_custom_property("+CVars=0B572A11181D160E0C1C160E2111101E11281D111A110C1C110D1044", auto_val)

    # --- ADVANCED SETTINGS ---
    def get_aim_assist(self):
        aim_status = "Disable"
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    if line.strip().startswith("+CVars=0B572A11181D160E2A1111101E0A0D44"):
                        val = line.strip()[-1]
                        if val == "1": aim_status = "Enable"
                        elif val == "2": aim_status = "Strong"
                        else: aim_status = "Disable"
                        break
        except: pass
        return aim_status

    def set_aim_assist(self, value):
        val = 0
        if value == "Enable": val = 1
        elif value == "Strong": val = 2
        
        # Primary and Variant Aim Assist hashes
        prefixes = [
            "+CVars=0B572A11181D160E2A1111101E0A0D44",          # AimAssist
            "+CVars=0B573B15161614280C1815100D0044",          # Variant AimAssist
            "+CVars=0B572A11181D160E2A1111101E0A0D2A1C160E0C1C110D44" # AimAssistLock
        ]
        
        for pref in prefixes:
            # For Strong mode, we force value 1 or 2 to all related locks
            self._update_user_custom_property(pref, val if "Lock" not in pref else (1 if val > 0 else 0))
        
        # Additional gameplay tweaks for better "feeling" of aim assist
        self._update_user_custom_property("+CVars=0B572A11181D160E361516161421111E14391C0E1444", 1) # AutoAim
        return True

    def get_tpp_view(self):
        val = 80
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B572A11181D160E3D1C1C113F101C112A111E151C44"):
                        # Extract the value part after the hash. 
                        # Use rsplit to handle potential extra trailing characters the game might add.
                        raw_val = line.split('44')[-1]
                        # Filter only digits
                        digits = "".join([c for c in raw_val if c.isdigit()])
                        if digits: val = int(digits)
                        break
        except: pass
        return val

    def set_tpp_view(self, value):
        """
        Sets the TPP View Angle (iPad View). 
        Applying to multiple hashes to ensure it works on Global/KR/VN.
        """
        prefixes = [
            "+CVars=0B572A11181D160E3D1C1C113F101C112A111E151C44", # TPP View Angle
            "+CVars=0B5722111E151C1C110B100D101C0B44",             # TPS Camera Distance
            "+CVars=0B572C0A1C0B2A11181D160E3D1C1C113F101C112A111E151C44" # Alternative
        ]
        for pref in prefixes:
            self._update_user_custom_property(pref, value)
        return True

    def get_sprint_sensitivity(self):
        val = 50
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B572A11181D160E3A2A0C10110D2A1C110B100D101A100D101C0B44"):
                        raw_val = line.split('44')[-1]
                        digits = "".join([c for c in raw_val if c.isdigit()])
                        if digits: val = int(digits)
                        break
        except: pass
        return val

    def set_sprint_sensitivity(self, value):
        # Multiple hashes for Sprint Sensitivity
        prefixes = [
            "+CVars=0B572A11181D160E3A2A0C10110D2A1C110B100D101A100D101C0B44",
            "+CVars=0B572C0A1C0B2A11181D160E3A2A0C10110D2A1C110B100D101A100D101C0B44"
        ]
        for pref in prefixes:
            self._update_user_custom_property(pref, value)
        return True

    def get_hit_effect(self):
        effect = "GREEN"
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    if line.strip().startswith("+CVars=0B573111161210103111002F1C151B1C1A0D44"):
                        val = line.strip()[-1]
                        if val == "1": effect = "GREEN"
                        elif val == "2": effect = "RED"
                        elif val == "3": effect = "YELLOW"
                        break
        except: pass
        return effect

    def set_hit_effect(self, value):
        val_map = {"GREEN": 1, "RED": 2, "YELLOW": 3}
        val = val_map.get(value, 1)
        return self._update_user_custom_property("+CVars=0B573111161210103111002F1C151B1C1A0D44", val)

    def get_hit_intensity(self):
        val = 100
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    line = line.strip()
                    if line.startswith("+CVars=0B573111161210103111002F1C151B1C1A0D2A1C110C1C0D44"):
                        raw_val = line.split('44')[-1]
                        digits = "".join([c for c in raw_val if c.isdigit()])
                        if digits: val = int(digits)
                        break
        except: pass
        return val

    def set_hit_intensity(self, value):
        # Hit Intensity tweaks
        prefixes = [
            "+CVars=0B573111161210103111002F1C151B1C1A0D2A1C110C1C0D44",
            "+CVars=0B571111161210103111002F1C151B1C1A0D2A1C110C1C0D44"
        ]
        for pref in prefixes:
            self._update_user_custom_property(pref, value)
        return True

    def set_sensitivity_override(self, gen_val, ads_val):
        self._update_user_custom_property("+CVars=0B572A11181D160E2A1111101E0A0D2A1C110B100D101A100D101C0B44", gen_val)
        self._update_user_custom_property("+CVars=0B572A11181D160E2A1111101E0A0D2A0D11422A1C110B100D101A100D101C0B44", ads_val)
        return True

    def get_gen_sensitivity(self):
        val = 100
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    if line.strip().startswith("+CVars=0B572A11181D160E2A1111101E0A0D2A1C110B100D101A100D101C0B44"):
                        val = int(line.strip().split('44')[-1])
                        break
        except: pass
        return val

    def get_ads_sensitivity(self):
        val = 100
        try:
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    if line.strip().startswith("+CVars=0B572A11181D160E2A1111101E0A0D2A0D11422A1C110B100D101A100D101C0B44"):
                        val = int(line.strip().split('44')[-1])
                        break
        except: pass
        return val

    def _update_user_custom_property(self, prefix, value):
        lines = []
        found = False
        try:
            # Typical Section Headers for different PUBG versions
            sections = ["[UserCustom DeviceProfile]", "[/Script/ShadowTrackerExtra.UserCustomSetting]", "[UserCustom]"]
            
            with open(self.resource_path(r"assets\user.pubgpro"), "r") as file:
                for line in file:
                    if line.strip().startswith(prefix):
                        line = f"{prefix}{value}\n"
                        found = True
                    lines.append(line)
            
            if not found:
                # Add to all likely sections for compatibility
                # Create a temporary list to avoid modifying `lines` while iterating over it
                # and to prevent exponential growth.
                temp_lines = list(lines) # Start with current lines
                for section in sections:
                    section_found_in_temp = False
                    for i, line in enumerate(temp_lines):
                        if section in line:
                            # Check if the prefix already exists under this section
                            # This is a simplified check, a more robust solution might parse the section content
                            # For now, we assume if the section is found, we can insert the new line after it
                            # if it's not already there.
                            if not any(l.strip().startswith(prefix) for l in temp_lines[i:]):
                                temp_lines.insert(i + 1, f"{prefix}{value}\n")
                            section_found_in_temp = True
                            break # Only add once per section
                    
                    if not section_found_in_temp:
                        # If section not found, append section and then the property
                        temp_lines.append(f"\n{section}\n")
                        temp_lines.append(f"{prefix}{value}\n")
                lines = temp_lines # Update lines with the modified content

            with open(self.resource_path(r"assets\user.pubgpro"), "w") as file:
                file.writelines(lines)
            return True
        except Exception as e:
            if hasattr(self, 'logger'):
                self.logger.error(f"Error updating UserCustom property {prefix}: {e}")
            return False

    def save_persistent_setting(self, key, value):
        """Saves a setting to local disk (registry/ini)."""
        settings = QSettings("Thigan Apps", "Pubg Pro")
        settings.setValue(f"persistent_{key}", value)

    def get_persistent_setting(self, key, default=None):
        """Loads a setting from local disk."""
        settings = QSettings("Thigan Apps", "Pubg Pro")
        val = settings.value(f"persistent_{key}", default)
        
        # Handle string booleans from QSettings
        if isinstance(val, str):
            if val.lower() == "true": return True
            if val.lower() == "false": return False
        return val

    def get_graphics_style(self):
        """
        Gets the graphics style name from the hex value.
        :return: name of the graphics style
        """
        battle_style_hex = self.read_hex("BattleRenderStyle")
        battle_style_dict = {
            b'\x01': "Classic",
            b'\x02': "Colorful",
            b'\x03': "Realistic",
            b'\x04': "Soft",
            b'\x06': "Movie"
        }

        return battle_style_dict.get(battle_style_hex, "Not Found, It Will Be Added In The Next Update")

    def set_graphics_style(self, style):
        """
        Sets the graphics style.
        """
        battle_style_dict = {
            "Classic": b'\x01',
            "Colorful": b'\x02',
            "Realistic": b'\x03',
            "Soft": b'\x04',
            "Movie": b'\x06'
        }
        battle_style = battle_style_dict.get(style, "Not Found, It Will Be Added In The Next Update")
        self.change_graphics_file("BattleRenderStyle", battle_style)

    def set_graphics_quality(self, quality):
        """
        Sets the graphics quality for different game modes.
        """
        graphics_setting_dict = {
            "Smooth": b'\x02',
            "Balanced": b'\x03',
            "HD": b'\x04',
            "HDR": b'\x05',
            "Ultra HD": b'\x06'
        }

        graphics_setting = graphics_setting_dict.get(quality, b'\x01')

        # Set the graphics quality
        graphics_files = ["ArtQuality", "LobbyRenderQuality", "BattleRenderQuality"]
        for value in graphics_files:
            self.change_graphics_file(value, graphics_setting)

    def push_active_shadow_file(self):
        """
        Pushes the modified Active.sav & Shadow file to the device and restarts the game.
        """
        if not self.is_adb_working or self.adb is None:
            return False

        try:
            self.adb.shell(f"am force-stop {self.pubg_package}")
            sleep(0.5)

            data_dir = f"/sdcard/Android/data/{self.pubg_package}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved"
            
            # Ensure destiny directories exist
            self.adb.shell(f"mkdir -p {data_dir}/SaveGames")
            self.adb.shell(f"mkdir -p {data_dir}/Config/Android")

            files = [
                (self.resource_path(r"assets\new.pubgpro"), f"{data_dir}/SaveGames/Active.sav"),
                (self.resource_path(r"assets\user.pubgpro"), f"{data_dir}/Config/Android/UserCustom.ini"),
                # Push to EnjoyCJZC.ini as well, which many modern versions use for iPad View & Aim Assist
                (self.resource_path(r"assets\user.pubgpro"), f"{data_dir}/Config/Android/EnjoyCJZC.ini")
            ]

            for src, dest in files:
                if os.path.exists(src):
                    # Redundant push to multiple locations to ensure it works
                    # 1. Standard location (Android folder)
                    self.adb.sync.push(src, dest)
                    
                    # 2. Parallel location (outside Android folder)
                    alt_dest = dest.replace("/Config/Android/", "/Config/")
                    if alt_dest != dest:
                        self.adb.shell(f"mkdir -p {os.path.dirname(alt_dest)}")
                        self.adb.sync.push(src, alt_dest)
                        self.adb.shell(f"chmod 444 {alt_dest}")

                    # Use 444 (Read-Only) for config files to prevent game overwrite
                    mode = "444" if ".ini" in dest.lower() else "777"
                    self.adb.shell(f"chmod {mode} {dest}")
                    sleep(0.1)
            
            return True
        except Exception as e:
            self.logger.error(f"Error pushing shadow files: {e}")
            return False

    def start_app(self):
        package = f"{self.pubg_package}/com.epicgames.ue4.SplashActivity"
        self.adb.shell(f"am start -n {package}")

    def kr_fullhd(self):
        def backup_folder(path):
            backup_path = path + '.pubgprobackup'

            output = self.adb.shell(f"[ -d {path} ] && echo 1 || echo 0").strip()
            backup_output = self.adb.shell(f"[ -d {backup_path} ] && echo 1 || echo 0").strip()
            if backup_output == '0' and output == '1':
                self.adb.shell(['mv', path, backup_path])
            elif backup_output == '1' and output == '1':
                self.adb.shell(['rm', '-r', path])

        def restore_folder(path):
            backup_path = path + '.pubgprobackup'
            backup_output = self.adb.shell(f"[ -d {backup_path} ] && echo 1 || echo 0").strip()
            if backup_output == '1':
                self.adb.shell(['mv', backup_path, path])

        data_path = f"/sdcard/Android/data/{self.pubg_package}"
        obb_path = f"/sdcard/Android/obb/{self.pubg_package}"
        user_custom_ini_path = f"{data_path}/files/UE4Game/ShadowTrackerExtra/ShadowTrackerExtra/Saved/Config/Android/UserCustom.ini"

        safe_path = "/sdcard/pubgpro_safe_folder"
        data_path_for_account = f"/data/data/{self.pubg_package}"

        self.adb.shell(f"mkdir -p {safe_path}")
        self.adb.shell(f"cp -r {data_path_for_account}/shared_prefs {safe_path}/shared_prefs")
        self.adb.shell(f"cp -r {data_path_for_account}/databases {safe_path}/databases")

        backup_folder(data_path)
        backup_folder(obb_path)

        self.adb.shell(['pm', 'clear', self.pubg_package])
        self.adb.shell(['pm', 'grant', self.pubg_package, 'android.permission.READ_EXTERNAL_STORAGE'])
        self.adb.shell(['pm', 'grant', self.pubg_package, 'android.permission.WRITE_EXTERNAL_STORAGE'])

        restore_folder(data_path)
        restore_folder(obb_path)

        # Push file after restore to ensure it's in the final location
        self.adb.push(self.resource_path(r'assets\pubgpro_kr.ini'), user_custom_ini_path)

        self.adb.shell(f"cp -r {safe_path}/shared_prefs {data_path_for_account}/shared_prefs")
        self.adb.shell(f"cp -r {safe_path}/databases {data_path_for_account}/databases")

        self.start_app()

        self.adb.shell(f"rm -r {safe_path}")

    def find_gameloop_path(self):
        """
        Automatically discover the root Gameloop installation path (TxGameAssistant).
        """
        try:
            # 1. Try Registry (UI InstallPath) - Typically "C:\Program Files\TxGameAssistant\ui"
            ui_path = self.get_local_reg("InstallPath", path="UI")
            if ui_path and os.path.isdir(str(ui_path)):
                parent = os.path.dirname(str(ui_path))
                # Verify it's the TxGameAssistant root by checking for ui or AppMarket
                if os.path.exists(os.path.join(parent, "ui")) or os.path.exists(os.path.join(parent, "AppMarket")):
                    return parent

            # 2. Try Registry (AppMarket InstallPath)
            market_reg = self.get_local_reg("InstallPath", path="AppMarket")
            if market_reg and os.path.isdir(str(market_reg)):
                parent = os.path.dirname(str(market_reg))
                return parent

            # 3. Common drive letters and default paths
            drives = ['C', 'D', 'E', 'F', 'G']
            sub_paths = [
                r"Program Files\TxGameAssistant",
                r"Program Files (x86)\TxGameAssistant",
                r"TxGameAssistant",
                r"Temp\TxGameAssistant"
            ]
            
            for drive in drives:
                for sub in sub_paths:
                    full_path = f"{drive}:\\{sub}"
                    if os.path.isdir(full_path):
                        if os.path.exists(os.path.join(full_path, "ui")) or \
                           os.path.exists(os.path.join(full_path, "AppMarket")):
                            return full_path

        except Exception as e:
            self.logger.error(f"Auto-find Gameloop path failed: {e}")
        
        return None
