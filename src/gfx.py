from PyQt5.QtCore import QThread, pyqtSignal, QObject
from PyQt5 import QtCore


class SubmitWorkerThread(QThread):
    task_completed = pyqtSignal()
    status_signal = pyqtSignal(str)

    def __init__(self, window, ui, gfx, settings_data):
        super(SubmitWorkerThread, self).__init__()
        self.app = window
        self.ui = ui
        self.gfx = gfx
        self.settings_data = settings_data

    def run(self):
        try:
            self.status_signal.emit("Working on Graphics Settings ...")

            if self.settings_data.get('quality'):
                self.app.set_graphics_quality(self.settings_data['quality'])

            if self.settings_data.get('fps'):
                self.app.set_fps(self.settings_data['fps'])

            if self.settings_data.get('styleId'):
                self.app.set_graphics_style(self.settings_data['styleId'])

            if self.settings_data.get('shadow'):
                self.app.set_shadow(self.settings_data['shadow'])

            if self.settings_data.get('aa'):
                self.app.set_antialiasing(self.settings_data['aa'])

            if self.settings_data.get('ps'):
                self.app.set_power_saving(self.settings_data['ps'])

            if self.settings_data.get('auto'):
                self.app.set_auto_adjust(self.settings_data['auto'])

            self.app.save_graphics_file()
            
            if self.app.push_active_shadow_file():
                if self.app.pubg_package == "com.pubg.krmobile" and self.settings_data.get('fullhd'):
                    self.app.kr_fullhd()
                else:
                    self.status_signal.emit("Settings applied! Starting game...")
                    self.app.start_app()
                self.status_signal.emit("GFX settings applied successfully.")
            else:
                self.status_signal.emit("Failed to apply settings. check ADB connection.")

            self.task_completed.emit()
        except Exception as e:
            print(f"CRASH PREVENTION (Submit Thread): {e}")
            self.status_signal.emit(f"Error: {str(e)}")
            self.task_completed.emit()


class ADBActivateWorker(QThread):
    finished = pyqtSignal(bool)
    status_signal = pyqtSignal(str)

    def __init__(self, app):
        super().__init__()
        self.app = app

    def run(self):
        try:
            self.status_signal.emit("Configuring Registry for ADB...")
            res = self.app.activate_adb()
            self.finished.emit(res)
        except Exception as e:
            print(f"ADB Activate Thread Error: {e}")
            self.finished.emit(False)


class ConnectWorkerThread(QThread):
    task_completed = pyqtSignal()
    status_signal = pyqtSignal(str, int)
    connection_finished = pyqtSignal(bool, str) # success, message
    version_select_signal = pyqtSignal(list)

    def __init__(self, window, ui):

        super(ConnectWorkerThread, self).__init__()
        self.app = window
        self.ui = ui

    def get_active_file(self, pubg_version):
        """ Get the active file for the given PUBG version """
        pubg_package = next(key for key, value in self.app.pubg_versions.items() if value == pubg_version)
        return self.app.get_graphics_file(pubg_package)

    def show_connection_error(self, message):
        self.connection_finished.emit(False, message)
        self.task_completed.emit()

    def run(self):
        try:
            self.status_signal.emit("Connecting to Gameloop...", 3)
            self.app.check_adb_status()

            if not self.app.adb_enabled:
                message = "Restart GameLoop and Try Again." if self.app.is_gameloop_running() else "GameLoop not working."
                self.show_connection_error(message)
                return

            if not self.app.is_gameloop_running():
                self.show_connection_error("GameLoop not working.")
                return

            self.app.check_adb_connection()

            if not self.app.is_adb_working:
                message = "Restart GameLoop and Try Again." if self.app.is_gameloop_running() else "Gameloop not working."
                self.show_connection_error(message)
                return

            self.app.pubg_version_found()
            
            # Additional safety check for PUBG_Found
            if not hasattr(self.app, 'PUBG_Found'):
                 self.app.PUBG_Found = []
                 
            num_found = len(self.app.PUBG_Found)

            if num_found == 0:
                self.status_signal.emit("You don't have any PUBG Mobile version installed", 5)
                self.task_completed.emit()
                return
            elif num_found > 1:
                self.version_select_signal.emit(self.app.PUBG_Found)
                self.status_signal.emit("Select version to use", 5)
                self.task_completed.emit()
                return

            self.status_signal.emit(f"Using version {self.app.PUBG_Found[0]}", 3)
            if self.get_active_file(self.app.PUBG_Found[0]):
                self.connection_finished.emit(True, "Connected")
            else:
                self.show_connection_error("Failed to read game settings. Try opening the game once first.")
            self.task_completed.emit()
        except Exception as e:
            print(f"CRASH PREVENTION (Connect Thread): {e}")
            self.show_connection_error(f"Connection Failed: {str(e)}")


class GFX(QObject):

    def __init__(self, window):
        super(GFX, self).__init__()

        from .ui import Ui_MainWindow
        from .ui_functions import Window
        self.ui: Ui_MainWindow = window.ui
        self.app: Window = window

        self.call_app()

    def call_app(self):
        # Hide Labels and Buttons in UI
        self.ui.ResolutionkrFrame.hide()
        self.ui.PubgchooseFrame.hide()

        self.graphics_buttons_func()
        self.fps_buttons_func()
        self.style_buttons_func()
        self.shadow_buttons_func()
        self.aa_buttons_func()
        self.ps_buttons_func()
        self.auto_buttons_func()
        
        # Button connections
        self.ui.connect_gameloop_btn.clicked.connect(self.connect_gameloop_button_click)
        self.ui.connect_adv_btn.clicked.connect(self.connect_gameloop_button_click)
        self.ui.connect_opt_btn.clicked.connect(self.connect_gameloop_button_click)
        self.ui.submit_gfx_btn.clicked.connect(self.gfx_submit_button_click)
        self.ui.adb_activate_btn.clicked.connect(self.adb_activate_button_click)

        self.gfx_buttons(enabled=False)

    def adb_activate_button_click(self):
        """ Activate ADB Button On Click Function """
        self.ui.adb_activate_btn.setEnabled(False)
        self.ui.adb_activate_btn.setText("Activating...")
        self.ui.adb_spinner.start()
        
        self.adb_worker = ADBActivateWorker(self.app)
        self.adb_worker.status_signal.connect(self.app.show_status_message)
        self.adb_worker.finished.connect(self._adb_activation_finished)
        self.adb_worker.start()

    def _adb_activation_finished(self, success):
        self.ui.adb_spinner.stop()
        if success:
            self.app.show_status_message("ADB Activated! Please restart Gameloop.", 7)
            self.ui.adb_activate_btn.setText("ADB Activated")
            self.ui.adb_activate_btn.setEnabled(False)
        else:
            self.app.show_status_message("Failed to activate ADB.", 5)
            self.ui.adb_activate_btn.setEnabled(True)
            self.ui.adb_activate_btn.setText("Activate ADB")

    def gfx_submit_button_click(self):
        self.ui.submit_gfx_btn.setEnabled(False)
        
        settings_data = {
            'quality': next((b.text() for b in self.graphics_buttons if b.isChecked()), None),
            'fps': next((b.text() for b in self.fps_buttons if b.isChecked()), None),
            'styleId': next((b.property("styleId") for b in self.style_buttons if b.isChecked()), None),
            'shadow': next((b.text() for b in self.shadow_buttons if b.isChecked()), None),
            'aa': next((b.text() for b in self.aa_buttons if b.isChecked()), None),
            'ps': next((b.text() for b in self.ps_buttons if b.isChecked()), None),
            'auto': next((b.text() for b in self.auto_buttons if b.isChecked()), None),
            'fullhd': self.ui.resolution_btn.isChecked()
        }

        self.worker_submit = SubmitWorkerThread(self.app, self.ui, self, settings_data)
        self.worker_submit.status_signal.connect(self.app.show_status_message)
        self.worker_submit.task_completed.connect(self.submit_gfx_done)
        self.worker_submit.start()

    def submit_gfx_done(self):
        self.ui.submit_gfx_btn.setEnabled(True)
        if self.app.pubg_package == "com.pubg.krmobile" and self.ui.resolution_btn.isChecked():
            status_message = "Graphics settings applied, resolution set to 1080p."
        else:
            status_message = "Graphics settings applied successfully."
        self.app.show_status_message(status_message)

    def connect_gameloop_button_click(self, checked: bool):
        if checked:
            for btn in [self.ui.connect_gameloop_btn, self.ui.connect_adv_btn, self.ui.connect_opt_btn]:
                btn.setText("Connecting...")
                btn.setEnabled(False)
            
            # Show the new visual overlay
            self.ui.connection_overlay.show_status("Connecting to Gameloop...")
            
            self.ui.connect_spinner.start()
            self.ui.adv_spinner.start()
            self.ui.opt_spinner.start()
            self.worker = ConnectWorkerThread(self.app, self.ui)
            
            # Use explicit signal connection
            self.worker.status_signal.connect(lambda message, duration: self.update_overlay_status(message, duration))
            
            self.worker.connection_finished.connect(self.handle_connection_finished)
            self.worker.version_select_signal.connect(self.show_version_selection)
            self.worker.task_completed.connect(self.connect_gameloop_task_completed)
            self.worker.start()
        else:
            self.gfx_buttons(enabled=checked)
            if hasattr(self.ui, 'connection_overlay'):
                self.ui.connection_overlay.hide_overlay()
            self.ui.disable_shadow_btn.setChecked(False)
            self.ui.enable_shadow_btn.setChecked(False)
            self.ui.aa_close_btn.setChecked(False)
            self.ui.aa_2x_btn.setChecked(False)
            self.ui.aa_4x_btn.setChecked(False)
            self.ui.ps_close_btn.setChecked(False)
            self.ui.ps_open_btn.setChecked(False)
            self.ui.auto_close_btn.setChecked(False)
            self.ui.auto_open_btn.setChecked(False)
            self.ui.ResolutionkrFrame.hide()
            self.ui.PubgchooseFrame.hide()
            self.app.kill_adb()
            for btn in [self.ui.connect_gameloop_btn, self.ui.connect_adv_btn, self.ui.connect_opt_btn]:
                btn.setText("Connect to GameLoop")
                btn.setChecked(False)
                btn.setEnabled(True) # Re-enable buttons on disconnect
            self.app.show_status_message("Disconnected from GameLoop", 3)
            # Disable settings and advanced/opt features on disconnect
            self.gfx_buttons(enabled=False)
            if hasattr(self.app, 'Advanced'):
                self.app.Advanced.set_enabled(False)
            if hasattr(self.app, 'AndroidOpt'):
                self.app.AndroidOpt.set_enabled(False)

    def update_overlay_status(self, message, duration=0):
        if hasattr(self.ui, 'connection_overlay'):
            self.ui.connection_overlay.show_status(message)
        self.app.show_status_message(message, duration)

    def handle_connection_finished(self, success, message):
        self.ui.connect_spinner.stop()
        self.ui.adv_spinner.stop()
        self.ui.opt_spinner.stop()
        
        # Update overlay for final status
        if hasattr(self.ui, 'connection_overlay'):
            if success:
                self.ui.connection_overlay.show_status("CONNECTED!", loading=False, color="#00ffcc") # Premium Green
                QtCore.QTimer.singleShot(1000, self.ui.connection_overlay.hide_overlay)
            else:
                self.ui.connection_overlay.show_status(f"ERROR: {message}", loading=False, color="#ff4444") # Premium Red
                QtCore.QTimer.singleShot(2500, self.ui.connection_overlay.hide_overlay)

        for btn in [self.ui.connect_gameloop_btn, self.ui.connect_adv_btn, self.ui.connect_opt_btn]:
            btn.setChecked(success)
            btn.setEnabled(True)
            btn.setText(message if success else "Connect to Gameloop")
        
        if not success:
            self.app.show_status_message(f"{message} | Status: Not Connected", 7)
        else:
            self.app.show_status_message("Status: Connected", 7)

    def show_version_selection(self, versions):
        self.ui.pubgchoose_dropdown.clear()
        self.ui.pubgchoose_dropdown.addItems(versions)
        self.ui.pubgchoose_dropdown.setCurrentText(versions[0])
        self.ui.PubgchooseFrame.setVisible(True)
        
        # Disconnect previous if any to avoid multiple triggers
        try:
            self.ui.pubgchoose_btn.clicked.disconnect()
        except:
            pass
        self.ui.pubgchoose_btn.clicked.connect(self.use_pubg_version)

    def use_pubg_version(self):
        val = self.ui.pubgchoose_dropdown.currentText()
        if not val:
            return
            
        pubg_package = next(k for k, v in self.app.pubg_versions.items() if v == val)
        if self.app.get_graphics_file(pubg_package):
            for btn in [self.ui.connect_gameloop_btn, self.ui.connect_adv_btn, self.ui.connect_opt_btn]:
                btn.setText("Connected")
                btn.setChecked(True)
            self.app.show_status_message(f"Using version {val}", 3)
            self.ui.PubgchooseFrame.hide()
        else:
            self.app.show_status_message("Failed to read game settings. Open game once first.", 5)
            for btn in [self.ui.connect_gameloop_btn, self.ui.connect_adv_btn, self.ui.connect_opt_btn]:
                btn.setText("Connect to GameLoop")
                btn.setChecked(False)
        self.connect_gameloop_task_completed(checked=False)

    def connect_gameloop_task_completed(self, checked: bool = True):
        try:
            if not self.app.is_adb_working:
                self.ui.connect_gameloop_btn.setEnabled(True)
                self.ui.connect_adv_btn.setEnabled(True)
                return
            if checked:
                if len(self.app.PUBG_Found) > 1:
                    self.ui.pubgchoose_btn.clicked.connect(self.use_pubg_version)
                    return
            self.ui.connect_gameloop_btn.setEnabled(True)
            self.ui.connect_adv_btn.setEnabled(True)

            self.graphics_buttons = [
                self.ui.smooth_graphics_btn,
                self.ui.balanced_graphics_btn,
                self.ui.hd_graphics_btn,
                self.ui.hdr_graphics_btn,
                self.ui.ultrahd_graphics_btn,
            ]
            self.graphics_value = self.app.get_graphics_setting()

            for button in self.graphics_buttons:
                if self.graphics_value and button.text() == self.graphics_value:
                    button.setChecked(True)
                    break

            self.fps_buttons = [
                self.ui.low_fps_btn,
                self.ui.medium_fps_btn,
                self.ui.high_fps_btn,
                self.ui.ultra_fps_btn,
                self.ui.extreme_fps_btn,
                self.ui.fps90_fps_btn,
                self.ui.fps120_fps_btn
            ]
            self.fps_value = self.app.get_fps()

            for button in self.fps_buttons:
                if self.fps_value and button.text() == self.fps_value:
                    button.setChecked(True)
                    break

            self.style_buttons = [
                self.ui.classic_style_btn,
                self.ui.colorful_style_btn,
                self.ui.realistic_style_btn,
                self.ui.soft_style_btn,
                self.ui.movie_style_btn
            ]
            battle_style_dict = {
                b'\x01': "Classic",
                b'\x02': "Colorful",
                b'\x03': "Realistic",
                b'\x04': "Soft",
                b'\x06': "Movie"
            }

            for button, style_id in zip(self.style_buttons, battle_style_dict.values()):
                button.setProperty("styleId", style_id)

            self.style_value = self.app.get_graphics_style()

            for button in self.style_buttons:
                if self.style_value and self.style_value.lower() in button.objectName():
                    button.setChecked(True)
                    break

            self.shadow_buttons = [
                self.ui.disable_shadow_btn,
                self.ui.enable_shadow_btn
            ]
            self.shadow_value = self.app.get_shadow()

            for button in self.shadow_buttons:
                if self.shadow_value and button.text() == self.shadow_value:
                    button.setChecked(True)
                    break

            self.aa_buttons = [
                self.ui.aa_close_btn,
                self.ui.aa_2x_btn,
                self.ui.aa_4x_btn
            ]
            self.aa_value = self.app.get_antialiasing()
            for button in self.aa_buttons:
                if self.aa_value and button.text() == self.aa_value:
                    button.setChecked(True)
                    break

            self.ps_buttons = [
                self.ui.ps_close_btn,
                self.ui.ps_open_btn
            ]
            self.ps_value = self.app.get_power_saving()
            for button in self.ps_buttons:
                if self.ps_value and button.text() == self.ps_value:
                    button.setChecked(True)
                    break

            self.auto_buttons = [
                self.ui.auto_close_btn,
                self.ui.auto_open_btn
            ]
            self.auto_value = self.app.get_auto_adjust()
            for button in self.auto_buttons:
                if self.auto_value and button.text() == self.auto_value:
                    button.setChecked(True)
                    break

            if self.app.pubg_package == "com.pubg.krmobile":
                self.ui.ResolutionkrFrame.setVisible(True)
                self.ui.resolution_btn.setChecked(True)

            # Load Advanced Settings UI
            if hasattr(self.app, 'Advanced'):
                self.app.Advanced.load_settings()

            # Load Android Optimizer UI state
            if hasattr(self.app, 'AndroidOpt'):
                self.app.AndroidOpt.load_settings()

            self.gfx_buttons(enabled=True)
        except Exception as e:
            print(f"CRASH PREVENTION (UI Update): {e}")
            self.app.show_status_message("Error updated UI states, but connection successful.")
            self.ui.connect_gameloop_btn.setEnabled(True)
            self.gfx_buttons(enabled=True)

    def graphics_buttons_func(self):
        buttons = [
            self.ui.smooth_graphics_btn,
            self.ui.balanced_graphics_btn,
            self.ui.hd_graphics_btn,
            self.ui.hdr_graphics_btn,
            self.ui.ultrahd_graphics_btn
        ]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    def fps_buttons_func(self):
        buttons = [
            self.ui.low_fps_btn,
            self.ui.medium_fps_btn,
            self.ui.high_fps_btn,
            self.ui.ultra_fps_btn,
            self.ui.extreme_fps_btn,
            self.ui.fps90_fps_btn,
            self.ui.fps120_fps_btn
        ]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    def style_buttons_func(self):
        buttons = [
            self.ui.classic_style_btn,
            self.ui.colorful_style_btn,
            self.ui.realistic_style_btn,
            self.ui.soft_style_btn,
            self.ui.movie_style_btn
        ]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    @staticmethod
    def check_button_selected(buttons, clicked_button):
        for button in buttons:
            button.setChecked(button is clicked_button)

    def gfx_buttons(self, enabled: bool):
        buttons = [
            self.ui.smooth_graphics_btn,
            self.ui.balanced_graphics_btn,
            self.ui.hd_graphics_btn,
            self.ui.hdr_graphics_btn,
            self.ui.ultrahd_graphics_btn,
            self.ui.low_fps_btn,
            self.ui.medium_fps_btn,
            self.ui.high_fps_btn,
            self.ui.ultra_fps_btn,
            self.ui.extreme_fps_btn,
            self.ui.fps90_fps_btn,
            self.ui.fps120_fps_btn,
            self.ui.classic_style_btn,
            self.ui.colorful_style_btn,
            self.ui.realistic_style_btn,
            self.ui.soft_style_btn,
            self.ui.movie_style_btn,
            self.ui.disable_shadow_btn,
            self.ui.enable_shadow_btn,
            self.ui.aa_close_btn,
            self.ui.aa_2x_btn,
            self.ui.aa_4x_btn,
            self.ui.ps_close_btn,
            self.ui.ps_open_btn,
            self.ui.auto_close_btn,
            self.ui.auto_open_btn,
            self.ui.submit_gfx_btn
        ]

        for button in buttons:
            button.setEnabled(enabled)
            # Removed button.setChecked(enabled) to preserve user selection on disconnect

    def shadow_buttons_func(self):
        buttons = [self.ui.disable_shadow_btn, self.ui.enable_shadow_btn]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    def aa_buttons_func(self):
        buttons = [self.ui.aa_close_btn, self.ui.aa_2x_btn, self.ui.aa_4x_btn]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    def ps_buttons_func(self):
        buttons = [self.ui.ps_close_btn, self.ui.ps_open_btn]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))

    def auto_buttons_func(self):
        buttons = [self.ui.auto_close_btn, self.ui.auto_open_btn]
        for button in buttons:
            button.clicked.connect(lambda checked, btn=button: self.check_button_selected(buttons, btn))
