from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import QThread, pyqtSignal
import sys
import os
import psutil
from .app_functions import Game
from .gfx import GFX
from .other import Other
from .ui import Ui_MainWindow
from .sys_info import SystemInfo
from .advanced_settings import AdvancedSettings

class OptimizationWorker(QThread):
    status_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, window, task_type):
        super().__init__()
        self.window = window
        self.task_type = task_type

    def run(self):
        try:
            if self.task_type == "auto":
                self.status_signal.emit("Analyzing Hardware Components...")
                QtCore.QThread.msleep(800)
                self.status_signal.emit("Calculating Optimum Memory Allocation...")
                QtCore.QThread.msleep(600)
                self.status_signal.emit("Calibrating CPU Graphics Engine...")
                self.window.gameloop_settings()
                self.finished_signal.emit(True, "Hardware analyzed! Gameloop optimized successfully.")
            
            elif self.task_type == "pc":
                self.status_signal.emit("Tweaking System Multimedia Profiles...")
                QtCore.QThread.msleep(700)
                self.status_signal.emit("Optimizing GameLoop Registry Priority...")
                QtCore.QThread.msleep(600)
                self.status_signal.emit("Setting High Performance Power Plan...")
                
                if self.window.fix_fps_drops():
                    self.finished_signal.emit(True, "PC Stability tweaks applied successfully!")
                else:
                    self.finished_signal.emit(False, "Failed to apply some registry tweaks.")
        except Exception as e:
            self.finished_signal.emit(False, str(e))



class Window(QtWidgets.QMainWindow, Game):
    def __init__(self, app_name, app_version):
        # Remove the default title bar
        super(Window, self).__init__()
        self.app_name = app_name
        self.app_version = app_version

        self.setWindowFlag(QtCore.Qt.WindowType.FramelessWindowHint)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.ui.appname_label.setText(f"{app_name} {app_version}")
        self.timer = None
        
        # Populate System Info (Home Page)
        self.populate_system_info()


        # Set up the GFX and Other objects
        self.GFX = GFX(self)
        self.Other = Other(self)
        self.Advanced = AdvancedSettings(self)
        from .android_optimizer import AndroidOptimizer
        self.AndroidOpt = AndroidOptimizer(self)

        # Warning System State
        self.pending_page_data = None
        self.ui.warning_overlay.accepted.connect(self.warning_accepted)
        self.ui.warning_overlay.declined.connect(self.warning_declined)

        # Initialize variables for dragging
        self.draggable = True
        self.drag_start_position = None

        # Connect the button signals
        self.ui.home_button.clicked.connect(lambda: self.buttonClicked(self.ui.home_button, self.ui.home_page))
        self.ui.gfx_button.clicked.connect(lambda: self.buttonClicked(self.ui.gfx_button, self.ui.gfx_page))
        self.ui.about_button.clicked.connect(lambda: self.buttonClicked(self.ui.about_button, self.ui.about_page))
        
        # No registry button connections needed
        self.ui.gameloop_button.clicked.connect(lambda: [self.buttonClicked(self.ui.gameloop_button, self.ui.gameloop_page), self.init_gameloop_settings_ui()])
        self.ui.advanced_button.clicked.connect(lambda: self.buttonClicked(self.ui.advanced_button, self.ui.advanced_page))
        self.ui.android_opt_button.clicked.connect(lambda: self.buttonClicked(self.ui.android_opt_button, self.ui.android_opt_page))
        self.ui.pc_tweaks_button.clicked.connect(lambda: self.buttonClicked(self.ui.pc_tweaks_button, self.ui.pc_tweaks_page))
        self.ui.additional_button.clicked.connect(lambda: self.buttonClicked(self.ui.additional_button, self.ui.additional_page))
        self.ui.refresh_app_top_btn.clicked.connect(self.refresh_ui)

        # Hide Advanced and Android Optimizer buttons as requested
        self.ui.advanced_button.hide()
        self.ui.android_opt_button.hide()
        
        # Gameloop Settings Page Logic
        self.ui.gl_apply_btn.clicked.connect(self.apply_gameloop_settings_ui)
        self.ui.gl_auto_opt_btn.clicked.connect(self.auto_optimize_gameloop)
        self.ui.gl_pc_opt_btn.clicked.connect(self.pc_optimize_gameloop)

        self.ui.close_btn.clicked.connect(lambda: self.close())
        self.ui.minimize_btn.clicked.connect(lambda: self.setWindowState(QtCore.Qt.WindowMinimized))
        
        # Set Default Page & Initialize Settings
        self.buttonClicked(self.ui.home_button, self.ui.home_page)
        self.init_gameloop_settings_ui()

    def buttonClicked(self, button, page):
        # 1. Intercept Advanced & Android Optimizer for Warning
        if page in [self.ui.advanced_page, self.ui.android_opt_page]:
            self.pending_page_data = (button, page)
            self.ui.warning_overlay.show_warning()
            return

        self._process_navigation(button, page)

    def _process_navigation(self, button, page):
        self.ui.home_button.setChecked(button == self.ui.home_button)
        self.ui.gfx_button.setChecked(button == self.ui.gfx_button)
        self.ui.about_button.setChecked(button == self.ui.about_button)
        self.ui.gameloop_button.setChecked(button == self.ui.gameloop_button)
        self.ui.advanced_button.setChecked(button == self.ui.advanced_button)
        self.ui.android_opt_button.setChecked(button == self.ui.android_opt_button)
        self.ui.pc_tweaks_button.setChecked(button == self.ui.pc_tweaks_button)

        self.ui.stackedWidget.setCurrentWidget(page)
        
        # Load specific page logic if needed
        if page == self.ui.gameloop_page:
            self.init_gameloop_settings_ui()

    def warning_accepted(self):
        if self.pending_page_data:
            btn, pg = self.pending_page_data
            self._process_navigation(btn, pg)
            self.pending_page_data = None

    def warning_declined(self):
        self.pending_page_data = None
        # Navigate back to Home
        self._process_navigation(self.ui.home_button, self.ui.home_page)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton and self.draggable:
            self.drag_start_position = event.globalPos()

    def mouseMoveEvent(self, event):
        if self.draggable and self.drag_start_position is not None:
            if event.buttons() & QtCore.Qt.LeftButton:
                self.move(self.pos() + event.globalPos() - self.drag_start_position)
                self.drag_start_position = event.globalPos()

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.drag_start_position = None

    def show_status_message(self, message, duration=5):
        if self.timer and self.timer.isActive():
            self.timer.stop()
        self.ui.appstatus_text_lable.setText(message)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(lambda: self.ui.appstatus_text_lable.setText(""))
        self.timer.setSingleShot(True)
        self.timer.start(duration * 1000)

    def show_loading(self, message):
        """Show the global loading overlay with a message."""
        if hasattr(self.ui, 'connection_overlay'):
            self.ui.connection_overlay.show_status(message)
            self.ui.connection_overlay.raise_()
        self.show_status_message(message, 10)

    def hide_loading(self, success=True, message="Complete", duration=1500):
        """Hide the global loading overlay with a final status."""
        if hasattr(self.ui, 'connection_overlay'):
            color = "#00ffcc" if success else "#ff4444"
            status_text = "SUCCESS!" if success else f"FAILED: {message}"
            self.ui.connection_overlay.show_status(status_text, loading=False, color=color)
            QtCore.QTimer.singleShot(duration, self.ui.connection_overlay.hide_overlay)
        
        self.show_status_message(message, 5)

    def populate_system_info(self):
        def update_stats():
            usage = SystemInfo.get_dynamic_usage()
            info = SystemInfo.get_info() # Uses cache
            
            # Update Traditional Labels
            self.ui.label_cpu.setText(f"{info['cpu']}\n(Usage: {usage['cpu']}%)")
            self.ui.label_ram.setText(f"{info['ram']}\n(Usage: {usage['ram']}%)")
            
            # Update Dynamic Gauges & Graphs
            if hasattr(self.ui, 'cpu_gauge'):
                self.ui.cpu_gauge.set_value(usage['cpu'])
                self.ui.cpu_graph.add_data(usage['cpu'])
                
            if hasattr(self.ui, 'ram_gauge'):
                self.ui.ram_gauge.set_value(usage['ram'])
                self.ui.ram_graph.add_data(usage['ram'])
            
        info = SystemInfo.get_info() # Initial heavy call (cached)
        self.ui.label_os.setText(info['os'])
        self.ui.label_gpu.setText(info['gpu'])
        self.ui.label_storage.setText(info['storage'])
        self.ui.label_gl.setText(info['gameloop'])
        self.ui.label_dx.setText(info['directx'])
        self.ui.label_other.setText(f"OpenGL {info['opengl']} / Vulkan {info['vulkan']}")
        
        # Periodic update for Usage stats
        update_stats()
        
        if not hasattr(self, 'stats_timer') or self.stats_timer is None:
            self.stats_timer = QtCore.QTimer()
            self.stats_timer.timeout.connect(update_stats)
            self.stats_timer.start(2000) # Update every 2 seconds

    def refresh_ui(self):
        """Refreshes the UI without restarting the application."""
        self.show_status_message("Refreshing application data...")
        
        # 1. Update Home Page Stats
        self.populate_system_info()
        
        # 2. Reload Gameloop Settings
        self.init_gameloop_settings_ui()
        
        # 3. If connected to ADB, reload GFX and Advanced Settings
        if self.is_adb_working:
            self.GFX.connect_gameloop_task_completed()
            
        self.show_status_message("Refresh Complete!", 3)

    def restart_application(self, *args):
        """Restarts the current application."""
        print("Restarting application...")
        # Restart the current process
        os.execl(sys.executable, sys.executable, *sys.argv)

    def auto_optimize_gameloop(self):
        """Automatically optimize Gameloop based on system hardware."""
        self.show_loading("Analyzing Hardware...")
        
        self.opt_worker = OptimizationWorker(self, "auto")
        self.opt_worker.status_signal.connect(self.show_loading)
        self.opt_worker.finished_signal.connect(self.finish_opt_overlay)
        self.opt_worker.start()

    def pc_optimize_gameloop(self):
        """Apply Windows system-level stability tweaks for better FPS."""
        self.show_loading("Starting PC Optimization...")
            
        self.opt_worker = OptimizationWorker(self, "pc")
        self.opt_worker.status_signal.connect(self.show_loading)
        self.opt_worker.finished_signal.connect(self.finish_opt_overlay)
        self.opt_worker.start()

    def update_opt_overlay(self, message):
        if hasattr(self.ui, 'connection_overlay'):
            self.ui.connection_overlay.show_status(message, color="#00ffcc")
        self.show_status_message(message, 3)

    def finish_opt_overlay(self, success, message):
        if hasattr(self.ui, 'connection_overlay'):
            color = "#00ffcc" if success else "#ff4444"
            status_text = "OPTIMIZATION COMPLETE!" if success else f"FAILED: {message}"
            self.ui.connection_overlay.show_status(status_text, loading=False, color=color)
            QtCore.QTimer.singleShot(1500, self.ui.connection_overlay.hide_overlay)
        
        if success:
            self.init_gameloop_settings_ui()
        self.show_status_message(message, 5)

    def apply_gameloop_settings_ui(self):
        """Gather values from UI and apply Gameloop settings."""
        engine = self.ui.gl_engine_combo.currentText()
        memory = self.ui.gl_memory_combo.currentText()
        cpu = self.ui.gl_cpu_combo.currentText()
        
        # Resolution now comes from input line (Typable)
        res_w = self.ui.gl_res_w_input.text()
        res_h = self.ui.gl_res_h_input.text()
        res = f"{res_w}x{res_h}" if res_w and res_h else ""
        
        dpi = self.ui.gl_dpi_combo.currentText()
        refresh = self.ui.gl_refresh_combo.currentText()
        model_name = self.ui.gl_model_input.text()
        model_type = self.ui.gl_type_input.text()
        quality = self.ui.gl_quality_combo.currentText()

        # Advanced Settings
        root = self.ui.gl_root_combo.currentText()
        aa = self.ui.gl_aa_combo.currentText()
        vsync = self.ui.gl_vsync_combo.currentText()
        render_opt = self.ui.gl_opt_combo.currentText()
        gpu_mode = self.ui.gl_gpu_combo.currentText()
        astc = self.ui.gl_astc_combo.currentText()
        
        try:
            self.apply_manual_gameloop_settings(engine, memory, cpu, res, dpi, model_name, model_type, refresh, quality, root, aa, vsync, render_opt, gpu_mode, astc)
            
            # Kill and Restart
            self.show_status_message("Closing Gameloop & saving changes...", 10)
            self.kill_gameloop()
            from time import sleep
            sleep(3.0) # Increased delay for clean state
            
            self.show_status_message("Relaunching Gameloop with new settings...", 10)
            if self.restart_gameloop():
                self.show_status_message("Settings applied and Gameloop restarted!", 7)
            else:
                self.show_status_message("Settings saved, but could not restart automatically. Please open Gameloop manually.", 7)
        except Exception as e:
            self.show_status_message(f"Error: {e}", 5)

    def init_gameloop_settings_ui(self):
        """Load current Gameloop settings from registry into the UI."""
        data = self.get_gameloop_settings_dict()
        
        # Engine
        etype = data.get("EngineType")
        smode = data.get("SmartMode")
        fdx = data.get("ForceDirectX")
        if smode == 1: self.ui.gl_engine_combo.setCurrentText("Auto")
        elif etype == 1: self.ui.gl_engine_combo.setCurrentText("OpenGL+")
        elif etype == 2: self.ui.gl_engine_combo.setCurrentText("DirectX+")
        elif etype == 4: self.ui.gl_engine_combo.setCurrentText("Vulkan")

        # Memory
        mem = data.get("VMMemorySizeInMB")
        if mem:
            mem_str = f"{mem}MB"
            index = self.ui.gl_memory_combo.findText(mem_str)
            if index >= 0: self.ui.gl_memory_combo.setCurrentIndex(index)
            else: self.ui.gl_memory_combo.setCurrentText("Auto")

        # CPU
        cpu = data.get("VMCpuCount")
        if cpu:
            cpu_str = f"{cpu} Core" if cpu == 1 else f"{cpu} Cores"
            index = self.ui.gl_cpu_combo.findText(cpu_str)
            if index >= 0: self.ui.gl_cpu_combo.setCurrentIndex(index)
            else: self.ui.gl_cpu_combo.setCurrentText("Auto")

        # Resolution
        w = data.get("VMResWidth")
        h = data.get("VMResHeight")
        if w and h:
            self.ui.gl_res_w_input.setText(str(w))
            self.ui.gl_res_h_input.setText(str(h))

        # DPI
        dpi = data.get("VMDPI")
        if dpi: self.ui.gl_dpi_combo.setCurrentText(str(dpi))

        # Refresh Rate
        fps = data.get("FPSLevel")
        if fps: self.ui.gl_refresh_combo.setCurrentText(f"{fps} Hz")

        # Model Info
        man = data.get("MobileManufacturer")
        mod = data.get("MobileModel")
        if man: self.ui.gl_model_input.setText(str(man))
        if mod: self.ui.gl_type_input.setText(str(mod))

        # Advanced
        q = data.get("RenderQuality")
        q_map = {0: "Auto", 1: "Smooth", 2: "Balanced", 3: "HD"}
        if q in q_map: self.ui.gl_quality_combo.setCurrentText(q_map[q])

        self.ui.gl_root_combo.setCurrentText("Enable" if data.get("RootRights") == 1 else "Disable")
        
        aa = data.get("AntiAliasing")
        aa_map = {0: "Close", 1: "Balanced", 2: "Ultra"}
        if aa in aa_map: self.ui.gl_aa_combo.setCurrentText(aa_map[aa])

        vs = data.get("VerticalSync")
        if vs is None: vs = data.get("VSyncEnabled")
        self.ui.gl_vsync_combo.setCurrentText("Enable" if vs == 1 else "Disable")

        self.ui.gl_opt_combo.setCurrentText("Enable" if data.get("RenderOptimizeEnabled") == 1 else "Disable")
        self.ui.gl_gpu_combo.setCurrentText("Enable" if data.get("IndependentGraphics") == 1 else "Disable")
        self.ui.gl_astc_combo.setCurrentText("Enable" if data.get("AstcTextureEnabled") == 1 else "Disable")