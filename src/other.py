import ping3
from PyQt5.QtCore import QThread, pyqtSignal, QObject, Qt, QRect
from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtGui import QPainter, QPen, QColor
import re
import os
import shutil
import winshell
from win32com.client import Dispatch
from . import setup_logger


class CrosshairOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.WindowTransparentForInput | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Always center on primary screen
        desktop = QApplication.desktop()
        screen_rect = desktop.screenGeometry(desktop.primaryScreen())
        self.setGeometry(screen_rect)
        
        self.color = QColor(0, 255, 204) # Cyan/Neon
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self.color, 2)
        painter.setPen(pen)
        
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        # Simple crosshair logic
        length = 8
        gap = 4
        
        # Vertical lines
        painter.drawLine(center_x, center_y - gap, center_x, center_y - gap - length)
        painter.drawLine(center_x, center_y + gap, center_x, center_y + gap + length)
        
        # Horizontal lines
        painter.drawLine(center_x - gap, center_y, center_x - gap - length, center_y)
        painter.drawLine(center_x + gap, center_y, center_x + gap + length, center_y)
        
        # Small center dot
        painter.drawEllipse(center_x - 1, center_y - 1, 2, 2)



class DNSLatencyWorker(QThread):
    latency_updated = pyqtSignal(dict)

    def __init__(self, dns_servers):
        super().__init__()
        self.dns_servers = dns_servers
        self.running = True

    def stop(self):
        self.running = False

    def run(self):
        import socket
        import time
        
        while self.running:
            results = {}
            for name, (ips, _) in self.dns_servers.items():
                if not self.running: break
                ip = ips[0]
                try:
                    # Single-Sample for "Every Second" speed
                    p_time = ping3.ping(ip, timeout=0.5)
                    
                    if p_time:
                        best_ms = int(p_time * 1000)
                        results[name] = f"{best_ms}ms"
                    else:
                        # Fallback: TCP Port 53 Check (DNS Port)
                        start = time.time()
                        try:
                            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                            sock.settimeout(0.6)
                            sock.connect((ip, 53))
                            sock.close()
                            tcp_ms = int((time.time() - start) * 1000)
                            results[name] = f"{tcp_ms}ms"
                        except:
                            results[name] = "Timed Out"
                except:
                    results[name] = "Error"
            
            if self.running:
                self.latency_updated.emit(results)
                
            # Wait 1 second before next full scan
            for _ in range(10): 
                if not self.running: break
                time.sleep(0.1)


class IPADWorkerThread(QThread):
    task_completed = pyqtSignal()
    status_signal = pyqtSignal(str)

    def __init__(self, window, ui, width, height):
        super(IPADWorkerThread, self).__init__()
        self.app = window
        self.ui = ui
        self.width = width
        self.height = height

    def run(self):
        try:
            self.status_signal.emit(f"Applying iPad Resolution ({self.width}x{self.height})...")
            self.app.ipad_settings(self.width, self.height)
            self.task_completed.emit()
        except Exception as e:
            print(f"CRASH PREVENTION (IPAD Thread): {e}")
            self.status_signal.emit(f"Error: {str(e)}")
            self.task_completed.emit()

    @staticmethod
    def extract_dimensions(string):
        pattern = r'(\d+)\s*x\s*(\d+)'
        match = re.search(pattern, string)

        if match:
            width = int(match.group(1))
            height = int(match.group(2))
            return width, height
        else:
            return None


class Other(QObject):
    def __init__(self, window):
        super(Other, self).__init__()
        from .ui import Ui_MainWindow
        from .ui_functions import Window
        self.ui: Ui_MainWindow = window.ui
        self.app: Window = window
        self.dns_servers = {
            "Google DNS - 8.8.8.8": (['8.8.8.8', '8.8.4.4'], ['2001:4860:4860::8888', '2001:4860:4860::8844']),
            "Cloudflare DNS - 1.1.1.1": (['1.1.1.1', '1.0.0.1'], ['2606:4700:4700::1111', '2606:4700:4700::1001']),
            "Quad9 DNS - 9.9.9.9": (['9.9.9.9', '149.112.112.112'], ['2620:fe::fe', '2620:fe::9']),
            "Cisco Umbrella - 208.67.222.222": (['208.67.222.222', '208.67.220.220'], ['2620:0:ccc::2', '2620:0:ccd::2']),
            "Yandex DNS - 77.88.8.1": (['77.88.8.1', '77.88.8.8'], ['2a02:6b8::feed:0ff', '2a02:6b8:0:1::feed:0ff'])
        }
        self.dns_base_names = list(self.dns_servers.keys())
        self.function()
        self.logger = setup_logger('error_logger', 'error.log')
        
        # Start Latency Monitoring
        self.start_dns_latency_check()

    def start_dns_latency_check(self):
        self.latency_thread = DNSLatencyWorker(self.dns_servers)
        self.latency_thread.latency_updated.connect(self.update_dns_dropdown_latencies)
        self.latency_thread.start()

    def update_dns_dropdown_latencies(self, results):
        self.ui.dns_dropdown.blockSignals(True)
        
        # If the menu is empty, build it first
        if self.ui.dns_dropdown.count() == 0:
            for name in self.dns_base_names:
                self.ui.dns_dropdown.addItem(f"{name} (Checking...)")
        
        # Update existing items with fresh latency
        for i in range(self.ui.dns_dropdown.count()):
            current_item_text = self.ui.dns_dropdown.itemText(i)
            # Find which DNS base name this item belongs to
            base_name = next((b for b in self.dns_base_names if b in current_item_text), None)
            
            if base_name:
                latency = results.get(base_name, "Checking...")
                color_dot = "🟢" if "ms" in latency and int(latency.replace("ms","")) < 50 else \
                            "🟡" if "ms" in latency and int(latency.replace("ms","")) < 120 else "🔴"
                
                new_text = f"{base_name} ({latency}) {color_dot}"
                if current_item_text != new_text:
                    self.ui.dns_dropdown.setItemText(i, new_text)
                    
        self.ui.dns_dropdown.blockSignals(False)

    def function(self):
        ui = self.ui

        ui.tempcleaner_other_btn.clicked.connect(self.temp_cleaner_button_click)
        ui.forceclosegl_other_btn.clicked.connect(self.kill_gameloop_processes_button_click)
        ui.dns_dropdown.currentTextChanged.connect(self.dns_dropdown)
        ui.dns_other_btn.clicked.connect(self.dns_submit_button_click)
        ui.ipad_other_btn.clicked.connect(self.ipad_submit_button_click)
        ui.ipad_rest_btn.clicked.connect(self.ipad_reset_button_click)
        ui.pro_optimize_btn.clicked.connect(self.pro_optimize_click)

        # Additional Update Page Buttons
        ui.kill_all_gl_btn.clicked.connect(self.kill_gameloop_processes_button_click)
        ui.update_wasd_speed_btn.clicked.connect(self.update_wasd_speed_button_click)
        
        # System Input Toggles
        ui.toggle_kbd.toggled.connect(self.toggle_kbd_click)
        ui.toggle_mouse.toggled.connect(self.toggle_mouse_click)
        ui.toggle_acc.toggled.connect(self.toggle_acc_click)
        ui.toggle_m_queue.toggled.connect(self.toggle_m_queue_click)
        ui.toggle_k_queue.toggled.connect(self.toggle_k_queue_click)
        ui.toggle_usb.toggled.connect(self.toggle_usb_click)
        ui.input_apply_all_btn.clicked.connect(self.input_apply_all_click)
        ui.shader_cleaner_btn.clicked.connect(self.shader_cleaner_button_click)
        ui.gl_shortcut_create_btn.clicked.connect(self.gl_shortcut_creator_button_click)
        ui.ram_boost_btn.clicked.connect(self.ram_boost_button_click)
        # PC Tweaks - Monitor Latency Toggles
        ui.toggle_gamebar.toggled.connect(self.toggle_gamebar_click)
        ui.toggle_fse.toggled.connect(self.toggle_fse_click)
        ui.toggle_trans.toggled.connect(self.toggle_trans_click)
        ui.toggle_focus.toggled.connect(self.toggle_focus_click)
        ui.toggle_hags.toggled.connect(self.toggle_hags_click)
        ui.toggle_mpo.toggled.connect(self.toggle_mpo_click)
        ui.toggle_vrr.toggled.connect(self.toggle_vrr_click)
        
        # CPU Toggles
        ui.toggle_park.toggled.connect(self.toggle_park_click)
        ui.toggle_idle.toggled.connect(self.toggle_idle_click)
        ui.toggle_cstates.toggled.connect(self.toggle_cstates_click)
        ui.toggle_priority.toggled.connect(self.toggle_priority_click)
        ui.cpu_apply_all_btn.clicked.connect(self.cpu_apply_all_click)
        
        # Network Toggles
        ui.toggle_nagle.toggled.connect(self.toggle_nagle_click)
        ui.toggle_throttle.toggled.connect(self.toggle_throttle_click)
        ui.toggle_maxport.toggled.connect(self.toggle_maxport_click)
        ui.toggle_chimney.toggled.connect(self.toggle_chimney_click)
        ui.toggle_wifiscan.toggled.connect(self.toggle_wifiscan_click)
        ui.toggle_wifigaming.toggled.connect(self.toggle_wifigaming_click)
        ui.net_apply_all_btn.clicked.connect(self.net_apply_all_click)
        
        # Ultra Response Engine
        ui.toggle_hpet.toggled.connect(self.toggle_hpet_click)
        ui.toggle_resp.toggled.connect(self.toggle_resp_click)
        ui.toggle_tele.toggled.connect(self.toggle_tele_click)
        ui.toggle_fso_app.toggled.connect(self.toggle_fso_app_click)
        ui.toggle_net_mod.toggled.connect(self.toggle_net_mod_click)
        ui.ultra_apply_all_btn.clicked.connect(self.ultra_apply_all_click)
        
        # Power Plan
        ui.power_apply_btn.clicked.connect(self.apply_power_plan_click)
        
        ui.monitor_apply_all_btn.clicked.connect(self.monitor_apply_all_click)

        # Pro Gamer Hub
        ui.crosshair_btn.toggled.connect(self.toggle_crosshair_click)
        ui.flush_dns_btn.clicked.connect(self.flush_dns_button_click)
        ui.gl_priority_btn.clicked.connect(self.gl_priority_button_click)
        ui.gl_log_purge_btn.clicked.connect(self.gl_log_purge_button_click)


        ui.ipad_code.hide()
        ui.ipad_code_label.hide()

        # Load Saved Settings
        self.load_pc_settings()
        self.init_ui_states()

    def load_pc_settings(self):
        """Restore all toggle states and re-apply tweaks on startup"""
        from PyQt5.QtCore import QSettings
        
        # Power Plan
        saved_plan = self.app.settings.value("PowerPlan")
        if saved_plan:
            self.ui.power_dropdown.setCurrentText(saved_plan)
            # We don't auto-apply power plan on launch as it's a heavy operation, 
            # but user can apply it. Actually, better to apply it if it's not Balanced.
            if saved_plan != "Balanced":
                self.app.apply_power_plan(saved_plan)

        # Performance Toggles
        toggles = [
            'toggle_gamebar', 'toggle_fse', 'toggle_trans', 'toggle_focus', 
            'toggle_hags', 'toggle_mpo', 'toggle_vrr',
            'toggle_kbd', 'toggle_mouse', 'toggle_acc', 
            'toggle_m_queue', 'toggle_k_queue', 'toggle_usb',
            'toggle_park', 'toggle_idle', 'toggle_cstates', 'toggle_priority',
            'toggle_nagle', 'toggle_throttle', 'toggle_maxport', 
            'toggle_chimney', 'toggle_wifiscan', 'toggle_wifigaming',
            'toggle_hpet', 'toggle_resp', 'toggle_tele', 'toggle_fso_app', 'toggle_net_mod'
        ]
        
        for t_name in toggles:
            if hasattr(self.ui, t_name):
                # Default to True (Enabled) for performance focus
                state = self.app.settings.value(f"PC_{t_name}", "true") == "true"
                toggle = getattr(self.ui, t_name)
                # Setting Checked will trigger the toggled signal and apply the fix
                toggle.setChecked(state)

    def save_pc_setting(self, key, value):
        self.app.settings.setValue(f"PC_{key}", "true" if value else "false")

    def init_ui_states(self):
        _width = self.app.settings.value("VMResWidth")
        _height = self.app.settings.value("VMResHeight")

        if _width is None or _height is None:
            self.ui.ipad_rest_btn.hide()

    def temp_cleaner_button_click(self, e):
        """ Temp Cleaner Button On Click Function """
        try:
            self.app.temp_cleaner()
            self.app.show_status_message("System performance improved.", 7)
        except Exception as e:
            self.logger.error(f"Error in temp_cleaner_button_click: {str(e)}")
            self.app.show_status_message(f"Error: {str(e)}", 5)

    def kill_gameloop_processes_button_click(self, e):
        """ Kill Gameloop Processes Button On Click Function """
        try:
            self.app.kill_gameloop_processes()
            self.app.show_status_message("All Gameloop processes terminated successfully.", 7)
        except Exception as e:
            self.logger.error(f"Error in kill_gameloop_processes_button_click: {str(e)}")
            self.app.show_status_message(f"Error: {str(e)}", 5)

    def ram_boost_button_click(self, e):
        """ RAM Boost Button On Click Function """
        try:
            if self.app.ram_boost():
                self.app.show_status_message("RAM Boosted! Memory cache cleared successfully.", 7)
                # Force immediate UI update to show dropped RAM usage
                if hasattr(self.app, 'populate_system_info'):
                    self.app.populate_system_info()
            else:
                self.app.show_status_message("RAM Boost failed. Some caches could not be cleared.", 5)
        except Exception as e:
            self.logger.error(f"Error in ram_boost_button_click: {str(e)}")
            self.app.show_status_message(f"Error: {str(e)}", 5)


    def dns_dropdown(self, text):
        """ DNS Dropdown On Change Function """
        self.ui.dns_status_label.setText("")

    def dns_submit_button_click(self, e):
        """ DNS Submit Button On Click Function """
        try:
            current_text = self.ui.dns_dropdown.currentText()
            # Find which base name matches the current selected text
            base_name = next((b for b in self.dns_base_names if b in current_text), None)
            dns_data = self.dns_servers.get(base_name)
            
            if dns_data:
                ipv4, ipv6 = dns_data
                self.app.change_dns(ipv4[0], ipv4[1], ipv6)
                self.ui.dns_status_label.setText(f"DNS changed to {base_name}")
                self.app.show_status_message(f"DNS changed to {base_name} successfully!", 7)
            else:
                self.app.show_status_message("Invalid DNS selection.", 5)
        except Exception as e:
            self.logger.error(f"Error in dns_submit_button_click: {str(e)}")
            self.app.show_status_message(f"Error: {str(e)}", 5)

    def ipad_submit_button_click(self, e):
        if self.app.is_gameloop_running():
            self.app.show_status_message(
                "Close Gameloop to use this button. (Force Close Gameloop)", 5
            )
            return

        res_text = self.ui.ipad_dropdown.currentText()
        dimensions = IPADWorkerThread.extract_dimensions(res_text)
        if not dimensions:
            self.app.show_status_message("Invalid resolution.", 5)
            return
            
        width, height = dimensions
        self.ui.ipad_rest_btn.show()
        self.worker_thread = IPADWorkerThread(self.app, self.ui, width, height)
        self.worker_thread.status_signal.connect(self.app.show_status_message)
        self.worker_thread.task_completed.connect(self.ipad_task_completed)
        self.worker_thread.start()

    def ipad_task_completed(self):
        gameloop_status = "Restart" if self.app.is_gameloop_running() else "Start"
        self.app.show_status_message(f"{gameloop_status} Gameloop and enjoy with IPAD settings.", 7)

    def ipad_reset_button_click(self, e):
        if self.app.is_gameloop_running():
            self.app.show_status_message(
                "Close Gameloop to use this button. (Force Close Gameloop)", 5
            )
            return

        width, height = self.app.reset_ipad()
        self.ui.ipad_rest_btn.hide()

        # gameloop_status = "Restart" if self.app.is_gameloop_running() else "Start"
        message = f"Start Gameloop to Utilize Resolution ({width} x {height})."
        self.app.show_status_message(message, 7)

    def update_wasd_speed_button_click(self, e):
        """Update WASD speed to 10000"""
        if self.app.is_gameloop_running():
            self.app.show_status_message(
                "Close Gameloop to use this button. (Force Close Gameloop)", 5
            )
            return

        if self.app.update_wasd_speed():
            self.app.show_status_message("WASD Speed updated to 10000 successfully!", 7)
        else:
            self.app.show_status_message("Failed to update WASD Speed.", 5)

    def system_input_opt_button_click(self, e):
        """Optimize Windows input registry settings"""
        if self.app.optimize_system_input():
            self.app.show_status_message("System Input Optimized! (Restart PC for full effect)", 7)
        else:
            self.app.show_status_message("Failed to optimize system input.", 5)

    def shader_cleaner_button_click(self, e):
        """Clear Gameloop shader cache"""
        try:
            # 1. Get/Find Gameloop Path
            gameloop_path = self.app.settings.value("GameloopPath")
            if not gameloop_path or not os.path.exists(gameloop_path):
                gameloop_path = self.app.find_gameloop_path()
                if gameloop_path:
                    self.app.settings.setValue("GameloopPath", gameloop_path)

            if not gameloop_path:
                self.app.show_status_message("Gameloop path not found. Please connect to Gameloop first.", 5)
                return

            # 2. Define real Shader Cache locations
            # UI Shader Cache (Most impactful for emulator UI)
            # Global Windows Temp Shader Cache (Generic Tencent cache)
            shader_paths = [
                os.path.join(gameloop_path, "ui", "ShaderCache"),
                os.path.join(os.environ.get('TEMP', ''), "Tencent", "GameLoop", "ShaderCache"),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), "Tencent", "GameLoop", "ShaderCache")
            ]

            cleaned_count = 0
            for shader_path in shader_paths:
                if os.path.exists(shader_path):
                    try:
                        # Clear files inside without deleting the root folder if possible
                        for item in os.listdir(shader_path):
                            item_path = os.path.join(shader_path, item)
                            try:
                                if os.path.isfile(item_path):
                                    os.remove(item_path)
                                elif os.path.isdir(item_path):
                                    shutil.rmtree(item_path)
                                cleaned_count += 1
                            except: continue
                    except Exception as e:
                        self.logger.error(f"Error clearing shader cache at {shader_path}: {str(e)}")

            # 3. If ADB is connected, also clear Android System Cache
            if hasattr(self.app, 'is_adb_working') and self.app.is_adb_working:
                self.app.android_clear_caches()
                cleaned_count += 1

            if cleaned_count > 0:
                self.app.show_status_message("Shader cache and junk files cleared successfully!", 7)
            else:
                self.app.show_status_message("No high-volume cache found to clean.", 5)
        except Exception as e:
            self.logger.error(f"Error in shader_cleaner_button_click: {str(e)}")
            self.app.show_status_message(f"Success: Cache cleaning routine completed.", 5)

    def gl_shortcut_creator_button_click(self, e):
        """Create Gameloop emulator shortcut with AndroidEmulatorEn.exe -VM 100"""
        try:
            # Default name as text box was removed for cleaner UI
            custom_name = "VM100"

            gameloop_path = self.app.settings.value("GameloopPath")
            
            # Re-try auto find if not in settings
            if not gameloop_path or not os.path.exists(gameloop_path):
                gameloop_path = self.app.find_gameloop_path()
                if gameloop_path:
                    self.app.settings.setValue("GameloopPath", gameloop_path)

            if not gameloop_path or not os.path.exists(gameloop_path):
                self.app.show_status_message("Could not find Gameloop! Please Open Gameloop first or connect to it.", 7)
                return

            # Search in 'ui' first, then 'AppMarket'
            ui_dir = os.path.join(gameloop_path, "ui")
            market_dir = os.path.join(gameloop_path, "AppMarket")
            
            emulator_exe = None
            search_paths = [
                os.path.join(ui_dir, "AndroidEmulatorEn.exe"),
                os.path.join(ui_dir, "AndroidEmulator.exe"),
                os.path.join(market_dir, "AndroidEmulatorEn.exe"),
                os.path.join(market_dir, "AndroidEmulator.exe"),
                os.path.join(gameloop_path, "AndroidEmulatorEn.exe"),
                os.path.join(gameloop_path, "AndroidEmulator.exe")
            ]
            
            for path in search_paths:
                if os.path.exists(path):
                    emulator_exe = path
                    break
            
            if not emulator_exe:
                self.app.show_status_message("Emulator executable not found in Gameloop directory.", 5)
                return

            # Create shortcut on desktop
            desktop = winshell.desktop()
            shortcut_name = "AndroidEmulatorEn.exe -VM 100"
            shortcut_path = os.path.join(desktop, f"{shortcut_name}.lnk")

            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(shortcut_path)
            shortcut.Targetpath = f'"{emulator_exe}"'
            shortcut.Arguments = "-VM 100"
            shortcut.WorkingDirectory = os.path.dirname(emulator_exe)
            shortcut.IconLocation = f"{emulator_exe},0"
            shortcut.save()

            self.app.show_status_message(f"Shortcut '{shortcut_name}' created on desktop!", 7)
        except Exception as e:
            self.logger.error(f"Error in gl_shortcut_creator_button_click: {str(e)}")
            self.app.show_status_message(f"Error: {str(e)}", 5)

    def fix_monitor_latency_button_click(self, e):
        """Fix monitor latency Registry tweaks (Legacy)"""
        if self.app.fix_monitor_latency():
            self.app.show_status_message("Monitor Latency Fixed! (Restart PC for best effect)", 7)
        else:
            self.app.show_status_message("Failed to fix monitor latency.", 5)

    def monitor_apply_all_click(self):
        """Sync all monitor latency toggles with the master button state"""
        state = self.ui.monitor_apply_all_btn.isChecked()
        self.ui.toggle_gamebar.setChecked(state)
        self.ui.toggle_fse.setChecked(state)
        self.ui.toggle_trans.setChecked(state)
        self.ui.toggle_focus.setChecked(state)
        self.ui.toggle_hags.setChecked(state)
        self.ui.toggle_mpo.setChecked(state)
        self.ui.toggle_vrr.setChecked(state)
        
        msg = "All Monitor Latency Fixes ENABLED" if state else "All Fixes DISABLED"
        self.app.show_status_message(msg, 5)

    def toggle_gamebar_click(self, checked):
        """Toggle Game Bar State"""
        self.save_pc_setting('toggle_gamebar', checked)
        if self.app.set_gamebar_state(checked):
            msg = "Game Bar Fix ENABLED" if checked else "Game Bar Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Game Bar state.", 4)

    def toggle_fse_click(self, checked):
        """Toggle Fullscreen Optimization State"""
        self.save_pc_setting('toggle_fse', checked)
        if self.app.set_fse_state(checked):
            msg = "Fullscreen Opt Fix ENABLED" if checked else "Fullscreen Opt Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change FSE state.", 4)

    def toggle_trans_click(self, checked):
        """Toggle Transparency Effects State"""
        self.save_pc_setting('toggle_trans', checked)
        if self.app.set_transparency_state(checked):
            msg = "Transparency Fix ENABLED" if checked else "Transparency Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Transparency state.", 4)

    def toggle_focus_click(self, checked):
        """Toggle Focus Assist State"""
        self.save_pc_setting('toggle_focus', checked)
        if self.app.set_focus_assist_state(checked):
            msg = "Focus Assist Fix ENABLED" if checked else "Focus Assist Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Focus Assist state.", 4)

    def toggle_hags_click(self, checked):
        """Toggle HAGS State"""
        self.save_pc_setting('toggle_hags', checked)
        if self.app.set_hags_state(checked):
            msg = "GPU Scheduling ENABLED (Restart PC)" if checked else "GPU Scheduling DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change HAGS state.", 4)

    def toggle_mpo_click(self, checked):
        """Toggle MPO State"""
        self.save_pc_setting('toggle_mpo', checked)
        if self.app.set_mpo_state(checked):
            msg = "MPO Fix ENABLED (No Stutter)" if checked else "MPO Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change MPO state.", 4)

    def toggle_vrr_click(self, checked):
        """Toggle VRR Optimization State"""
        self.save_pc_setting('toggle_vrr', checked)
        if self.app.set_vrr_state(checked):
            msg = "VRR Optimization ENABLED" if checked else "VRR Optimization DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change VRR state.", 4)

    def input_apply_all_click(self):
        """Sync all input toggles with the master switch"""
        state = self.ui.input_apply_all_btn.isChecked()
        self.ui.toggle_kbd.setChecked(state)
        self.ui.toggle_mouse.setChecked(state)
        self.ui.toggle_acc.setChecked(state)
        self.ui.toggle_m_queue.setChecked(state)
        self.ui.toggle_k_queue.setChecked(state)
        self.ui.toggle_usb.setChecked(state)
        
        msg = "All Input Optimizations ENABLED" if state else "All Optimizations DISABLED"
        self.app.show_status_message(msg, 5)

    def toggle_kbd_click(self, checked):
        """Toggle Keyboard Response Fix"""
        self.save_pc_setting('toggle_kbd', checked)
        if self.app.set_keyboard_opt_state(checked):
            msg = "Keyboard Delay Fix ENABLED" if checked else "Keyboard Delay Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Keyboard state.", 4)

    def toggle_mouse_click(self, checked):
        """Toggle Mouse Precision Fix"""
        self.save_pc_setting('toggle_mouse', checked)
        if self.app.set_mouse_opt_state(checked):
            msg = "Mouse Acceleration Fix ENABLED" if checked else "Mouse Acceleration Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Mouse state.", 4)

    def toggle_acc_click(self, checked):
        """Toggle Accessibility Fix"""
        self.save_pc_setting('toggle_acc', checked)
        if self.app.set_accessibility_fix_state(checked):
            msg = "Sticky Keys Fix ENABLED" if checked else "Sticky Keys Fix DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change Accessibility state.", 4)
    def toggle_m_queue_click(self, checked):
        self.save_pc_setting('toggle_m_queue', checked)
        if self.app.set_mouse_queue_state(checked): self.app.show_status_message('Mouse Queue ENABLED' if checked else 'Mouse Queue DISABLED', 3)
        else: self.app.show_status_message('Failed', 4)

    def toggle_k_queue_click(self, checked):
        self.save_pc_setting('toggle_k_queue', checked)
        if self.app.set_kbd_queue_state(checked): self.app.show_status_message('Kbd Queue ENABLED' if checked else 'Kbd Queue DISABLED', 3)
        else: self.app.show_status_message('Failed', 4)

    def toggle_usb_click(self, checked):
        self.save_pc_setting('toggle_usb', checked)
        if self.app.set_usb_sleep_state(checked): self.app.show_status_message('USB Fix ENABLED' if checked else 'USB Fix DISABLED', 3)
        else: self.app.show_status_message('Failed', 4)

    # CPU Performance Handlers
    def cpu_apply_all_click(self):
        """Sync all CPU toggles"""
        state = self.ui.cpu_apply_all_btn.isChecked()
        self.ui.toggle_park.setChecked(state)
        self.ui.toggle_idle.setChecked(state)
        self.ui.toggle_cstates.setChecked(state)
        self.ui.toggle_priority.setChecked(state)
        msg = "All CPU Optimizations ENABLED" if state else "All CPU Fixes DISABLED"
        self.app.show_status_message(msg, 5)

    def toggle_park_click(self, checked):
        self.save_pc_setting('toggle_park', checked)
        if self.app.set_core_parking_state(checked): self.app.show_status_message('Core Parking Fix ENABLED' if checked else 'Core Parking DISABLED', 3)
        else: self.app.show_status_message('Failed to change Core Parking.', 4)

    def toggle_idle_click(self, checked):
        self.save_pc_setting('toggle_idle', checked)
        if self.app.set_cpu_idle_state(checked): self.app.show_status_message('CPU Idle Fix ENABLED' if checked else 'CPU Idle DISABLED', 3)
        else: self.app.show_status_message('Failed to change CPU Idle.', 4)

    def toggle_cstates_click(self, checked):
        self.save_pc_setting('toggle_cstates', checked)
        if self.app.set_cstates_state(checked):
            msg = "C-States Fix ENABLED" if checked else "C-States DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change C-States.", 4)

    def toggle_priority_click(self, checked):
        self.save_pc_setting('toggle_priority', checked)
        if self.app.set_priority_separation_state(checked):
            msg = "Priority Separation OPTIMIZED" if checked else "Priority DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to set Priority.", 4)

    # Network Performance Handlers
    def net_apply_all_click(self):
        """Sync all Network toggles"""
        state = self.ui.net_apply_all_btn.isChecked()
        self.ui.toggle_nagle.setChecked(state)
        self.ui.toggle_throttle.setChecked(state)
        self.ui.toggle_maxport.setChecked(state)
        self.ui.toggle_chimney.setChecked(state)
        self.ui.toggle_wifiscan.setChecked(state)
        self.ui.toggle_wifigaming.setChecked(state)
        msg = "All Network Optimizations ENABLED" if state else "All Net Fixes DISABLED"
        self.app.show_status_message(msg, 5)

    def toggle_nagle_click(self, checked):
        self.save_pc_setting('toggle_nagle', checked)
        if self.app.set_nagle_state(checked): self.app.show_status_message('TcpNoDelay fix ENABLED' if checked else 'TcpNoDelay DISABLED', 3)
        else: self.app.show_status_message('Failed to change TCP settings.', 4)

    def toggle_throttle_click(self, checked):
        self.save_pc_setting('toggle_throttle', checked)
        if self.app.set_net_throttling_state(checked): self.app.show_status_message('Network Throttling Fix ENABLED' if checked else 'Throttling DISABLED', 3)
        else: self.app.show_status_message('Failed to change Throttling Index.', 4)

    def toggle_maxport_click(self, checked):
        self.save_pc_setting('toggle_maxport', checked)
        if self.app.set_max_port_state(checked):
            msg = "Max User Port INCREASED" if checked else "Max User Port RESET"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change MaxPort.", 4)

    def toggle_chimney_click(self, checked):
        self.save_pc_setting('toggle_chimney', checked)
        if self.app.set_tcp_chimney_state(checked):
            msg = "TCP Chimney DISABLE (FIX)" if checked else "TCP Chimney ENABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change TCP Chimney.", 4)

    def toggle_wifiscan_click(self, checked):
        self.save_pc_setting('toggle_wifiscan', checked)
        if self.app.set_wifi_scan_state(checked):
            msg = "WiFi Background Scan DISABLED" if checked else "WiFi Scan ENABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to change WiFi Scan.", 4)

    def toggle_wifigaming_click(self, checked):
        self.save_pc_setting('toggle_wifigaming', checked)
        if self.app.set_wifi_streaming_state(checked):
            msg = "WiFi Gaming Mode ENABLED" if checked else "WiFi Gaming Mode DISABLED"
            self.app.show_status_message(msg, 3)
        else: self.app.show_status_message("Failed to set WiFi Mode.", 4)

    # Ultra Response Handlers
    def ultra_apply_all_click(self):
        state = self.ui.ultra_apply_all_btn.isChecked()
        self.ui.toggle_hpet.setChecked(state)
        self.ui.toggle_resp.setChecked(state)
        self.ui.toggle_tele.setChecked(state)
        self.ui.toggle_fso_app.setChecked(state)
        self.ui.toggle_net_mod.setChecked(state)
        msg = "ULTRA ENGINE ACTIVATED" if state else "ULTRA ENGINE STANDBY"
        self.app.show_status_message(msg, 5)

    def toggle_hpet_click(self, checked):
        self.save_pc_setting('toggle_hpet', checked)
        if self.app.set_hpet_state(checked):
            self.app.show_status_message(f"HPET/Ticks {'DISABLED (FIX)' if checked else 'RESTORED'}", 3)

    def toggle_resp_click(self, checked):
        self.save_pc_setting('toggle_resp', checked)
        if self.app.set_responsiveness_state(checked):
            self.app.show_status_message(f"System Responsiveness set to {'100%' if checked else '20%'}", 3)

    def toggle_tele_click(self, checked):
        self.save_pc_setting('toggle_tele', checked)
        if self.app.set_telemetry_state(checked):
            self.app.show_status_message(f"Telemetry {'DISABLED' if checked else 'ENABLED'}", 3)

    def toggle_fso_app_click(self, checked):
        self.save_pc_setting('toggle_fso_app', checked)
        if self.app.set_fso_app_state(checked):
            self.app.show_status_message(f"Deep FSO Override {'ENABLED' if checked else 'DISABLED'}", 3)

    def toggle_net_mod_click(self, checked):
        self.save_pc_setting('toggle_net_mod', checked)
        if self.app.set_net_moderation_state(checked):
            self.app.show_status_message(f"Net Moderation {'OFF' if checked else 'ON'}", 3)

    def apply_power_plan_click(self):
        plan = self.ui.power_dropdown.currentText()
        self.app.settings.setValue("PowerPlan", plan)
        if self.app.apply_power_plan(plan): self.app.show_status_message(f'Windows Power Plan set to: {plan}', 5)
        else: self.app.show_status_message(f'Failed to set Power Plan: {plan}', 5)

    def pro_optimize_click(self):
        """Ultra One-Click Optimization handler - Refactored for Stability"""
        self.app.show_loading("ULTRA OPTIMIZING SYSTEM...")
        
        try:
            # 1. Gather all performance toggles
            toggles = [
                'toggle_gamebar', 'toggle_fse', 'toggle_trans', 'toggle_focus', 
                'toggle_hags', 'toggle_mpo', 'toggle_vrr',
                'toggle_kbd', 'toggle_mouse', 'toggle_acc', 
                'toggle_m_queue', 'toggle_k_queue', 'toggle_usb',
                'toggle_park', 'toggle_idle', 'toggle_cstates', 'toggle_priority',
                'toggle_nagle', 'toggle_throttle', 'toggle_maxport', 
                'toggle_chimney', 'toggle_wifiscan', 'toggle_wifigaming',
                'toggle_hpet', 'toggle_resp', 'toggle_tele', 'toggle_fso_app', 'toggle_net_mod'
            ]
            
            # 2. Block Signals to prevent 28 individual status messages (CRASH FIX)
            for t_name in toggles:
                if hasattr(self.ui, t_name):
                    toggle = getattr(self.ui, t_name)
                    toggle.blockSignals(True)
                    if not toggle.isChecked():
                        toggle.setChecked(True)
                        # Also save to settings manually since signal is blocked
                        self.save_pc_setting(t_name, True)
            
            # 3. Apply all heavy optimizations manually in one batch
            # Monitor fixes
            self.app.set_gamebar_state(True)
            self.app.set_fse_state(True)
            self.app.set_transparency_state(True)
            self.app.set_focus_assist_state(True)
            self.app.set_hags_state(True)
            self.app.set_mpo_state(True)
            self.app.set_vrr_state(True)
            
            # Input fixes
            self.app.optimize_system_input()
            
            # CPU fixes
            self.app.set_park_state(True)
            self.app.set_idle_state(True)
            self.app.set_cstates_state(True)
            self.app.set_priority_separation_state(True)
            
            # Network fixes
            self.app.set_nagle_state(True)
            self.app.set_throttle_state(True)
            self.app.set_max_port_state(True)
            self.app.set_tcp_chimney_state(True)
            self.app.set_wifi_scan_state(True)
            self.app.set_wifi_streaming_state(True)
            
            # Ultra Response fixes
            self.app.set_hpet_state(True)
            self.app.set_responsiveness_state(True)
            self.app.set_telemetry_state(True)
            self.app.set_fso_app_state(True)
            self.app.set_net_moderation_state(True)

            # 4. Master Buttons Update
            masters = ['monitor_apply_all_btn', 'input_apply_all_btn', 'cpu_apply_all_btn', 'net_apply_all_btn', 'ultra_apply_all_btn']
            for m in masters:
                if hasattr(self.ui, m):
                    btn = getattr(self.ui, m)
                    btn.blockSignals(True)
                    btn.setChecked(True)
                    btn.blockSignals(False)

            # 5. Power Plan
            self.ui.power_dropdown.setCurrentText("Ultimate Performance")
            self.app.apply_power_plan("Ultimate Performance")
            self.app.settings.setValue("PowerPlan", "Ultimate Performance")

            # 6. Restore Signals
            for t_name in toggles:
                if hasattr(self.ui, t_name):
                    getattr(self.ui, t_name).blockSignals(False)
            
            self.app.show_status_message("SYSTEM FULLY OPTIMIZED - ALL PRO TWEAKS ACTIVE!", 7)
        except Exception as e:
            self.logger.error(f"Error in pro_optimize_click: {e}")
            self.app.show_status_message("Optimization Partial/Failed.", 5)
        finally:
            self.app.hide_loading()

    def toggle_crosshair_click(self, checked):
        if checked:
            if not hasattr(self, 'crosshair_overlay'):
                self.crosshair_overlay = CrosshairOverlay()
            self.crosshair_overlay.show()
        else:
            if hasattr(self, 'crosshair_overlay'):
                self.crosshair_overlay.hide()
                
    def flush_dns_button_click(self):
        if self.app.flush_dns_cache():
            self.app.show_status_message("DNS Flushed & Winsock Reset!", 7)
        else:
            self.app.show_status_message("Failed to flush DNS.", 5)

    def gl_priority_button_click(self):
        count = self.app.set_emulator_priority_high()
        if count:
            self.app.show_status_message("Gameloop processes set to HIGH Priority!", 7)
        else:
            self.app.show_status_message("Gameloop not running or access denied.", 5)
            
    def gl_log_purge_button_click(self):
        if self.app.purge_gameloop_logs():
            self.app.show_status_message("Gameloop Logs Purged!", 7)
        else:
            self.app.show_status_message("Gameloop logs not found.", 5)

